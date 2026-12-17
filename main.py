"""
main.py
Point d'entrée du backend Flask : recommandation d'offres d'emploi par analyse sémantique de CV (Master 2 IA).

Blueprints (tous sous /api) :
    routes             santé, secteurs, filtres, offres, dépôt de CV, lettres de motivation ; administration
                       et routes de l'ancien moteur (/match, /auth, /candidates) réservées au jeton X-Admin-Token
    recommend_routes   recommandation CV -> offres (pipeline unique : src/retrieval + LangGraph)
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from src.config import settings
from src.api.routes import api_bp
from src.api.recommend_routes import recommend_bp
from src.api.security import ADMIN_HEADER
from src.api.rate_limit import enforce

logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s : %(message)s")


def create_app() -> Flask:
    app = Flask(__name__)
    # Limite la taille des envois (CV) dès Flask, avant toute lecture du fichier
    app.config["MAX_CONTENT_LENGTH"] = settings.CV_UPLOAD_MAX_MB * 1024 * 1024

    # CORS limité aux origines déclarées (serveur de dev Vite). En Docker, Nginx sert le frontend et
    # l'API sur la même origine : le navigateur n'a alors pas besoin de CORS.
    CORS(
        app,
        resources={r"/api/*": {"origins": settings.cors_origins}},
        allow_headers=["Content-Type", "Accept", ADMIN_HEADER],
        methods=["GET", "POST", "DELETE", "OPTIONS"],
    )

    # Derrière Nginx (et Caddy en production) : l'adresse du client est lue dans X-Forwarded-For,
    # en ne faisant confiance qu'au nombre de proxys déclaré (sinon un client pourrait choisir son adresse).
    if settings.TRUSTED_PROXY_HOPS > 0:
        hops = settings.TRUSTED_PROXY_HOPS
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops)

    for bp in (api_bp, recommend_bp):
        app.register_blueprint(bp)

    @app.before_request
    def default_rate_limit():
        # Limite générale par IP ; les routes coûteuses ont en plus leur propre limite (@rate_limited)
        if request.path.startswith("/api/"):
            return enforce("default", settings.RATE_LIMIT_DEFAULT)
        return None

    @app.after_request
    def security_headers(response):
        # L'API ne renvoie que du JSON : rien ne doit être interprété, encadré ni mis en cache
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        if request.path.startswith("/api/"):
            # Les réponses contiennent des données personnelles (profil, lettres) : jamais en cache
            response.headers.setdefault("Cache-Control", "no-store")
        response.headers.pop("Server", None)
        return response

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({
            "app": "JobMatch - API de recommandation d'offres par analyse sémantique de CV",
            "version": "2.0.0",
            "status": "running",
            "endpoints": {
                "health": "/api/health",
                "recommend": "POST /api/recommend",
                "jobs": "/api/jobs",
                "search_vector": "POST /api/jobs/search-vector",
                "cover_letter": "POST /api/cover-letters/generate",
            },
        }), 200

    return app


app = create_app()


if __name__ == "__main__":
    print("=" * 70)
    print("JobMatch - backend Flask : http://127.0.0.1:5000  (santé : /api/health)")
    print("=" * 70)
    # use_reloader=False : sinon Flask redémarre quand ChromaDB écrit sur le disque
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

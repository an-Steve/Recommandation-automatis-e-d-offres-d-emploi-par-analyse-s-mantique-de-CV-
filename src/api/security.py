"""
src/api/security.py
Protection minimale de l'API :

- `require_admin` : les routes qui modifient la base ou lancent des calculs lourds (scraping, enrichissement,
  ré-indexation, export) exigent l'en-tête `X-Admin-Token` égal au réglage ADMIN_TOKEN.
  Si ADMIN_TOKEN est vide, ces routes restent ouvertes en développement (APP_ENV=development)
  et sont refusées partout ailleurs (docker, production) : on ne peut pas oublier de les fermer.
- `internal_error` : journalise l'exception complète côté serveur et renvoie au client un message générique,
  sans détail interne (chemins, requêtes SQL, noms de modèles).
"""

import hmac
import logging
from functools import wraps

from flask import jsonify, request

from src.config import settings

logger = logging.getLogger(__name__)

ADMIN_HEADER = "X-Admin-Token"


def admin_check():
    """None si l'appel est autorisé, sinon la réponse d'erreur à renvoyer."""
    expected = settings.ADMIN_TOKEN
    if not expected:
        if settings.APP_ENV == "development":
            return None
        return jsonify({"error": "Route d'administration désactivée : définir ADMIN_TOKEN côté serveur."}), 403
    given = request.headers.get(ADMIN_HEADER, "")
    if not hmac.compare_digest(given.encode(), expected.encode()):
        return jsonify({"error": f"Jeton d'administration manquant ou invalide (en-tête {ADMIN_HEADER})."}), 401
    return None


def require_admin(view):
    """Décorateur Flask : réserve la route aux appels qui présentent le jeton d'administration."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        refused = admin_check()
        if refused is not None:
            return refused
        return view(*args, **kwargs)
    return wrapper


def internal_error(exc: Exception, context: str = "Erreur interne"):
    """Réponse 500 sans fuite d'information ; le détail reste dans les journaux du serveur."""
    logger.exception(f"{context} : {exc}")
    return jsonify({"status": "error", "error": f"{context}. Consultez les journaux du serveur."}), 500

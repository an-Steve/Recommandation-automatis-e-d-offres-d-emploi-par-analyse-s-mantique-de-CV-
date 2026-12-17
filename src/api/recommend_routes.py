"""
src/api/recommend_routes.py
Endpoints de recommandation d'offres pour un CV (mode synchrone : la réponse arrive quand tout est calculé).

    POST /api/recommend                             CV (PDF/DOCX) -> Top K d'offres expliquées, enregistrées en base
    GET  /api/candidates/<id>/recommendations       relit les recommandations déjà calculées

POST /api/recommend, formulaire multipart :
    cv                        fichier PDF ou DOCX (obligatoire)
    desired_contract_types    CDI, CDD, Freelance, Stage, Alternance... (plusieurs choix : répété ou séparé par des virgules)
    sources                   wttj, hellowork, indeed, linkedin (plusieurs choix ; facultatif : tous les sites)
    regions                   france, ile-de-france, bretagne... (plusieurs choix ; facultatif ; voir GET /api/filters)
    top_k                     nombre d'offres, 1 à 10 (défaut 5)
    save_cv_text              « true » pour conserver le texte du CV en base (défaut : non, données personnelles)
    async                     « true » : répond tout de suite 202 avec un job_id ; suivre l'avancement avec
                              GET /api/recommend/jobs/<job_id> (status, label, progress, puis result ou error)

Exemple :
    curl -X POST http://127.0.0.1:5000/api/recommend -F "cv=@mon_cv.pdf" -F "desired_contract_types=CDI,Stage"
"""

import logging
import secrets
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Blueprint, jsonify, request

from src.config import settings
from src.api.recommend_jobs import JobStore, QueueFull
from src.api.rate_limit import rate_limited
from src.api.uploads import UploadRejected, check_cv_upload
from src.database.sql_models import CVUser, Evaluation, Offre
from src.retrieval.recommender import RecommendationPipeline, UnreadableCVError
from src.utils.job_filters import CONTRACT_KEYWORDS, normalize, parse_regions, parse_sources

logger = logging.getLogger(__name__)

recommend_bp = Blueprint("recommend", __name__, url_prefix="/api")

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
DEFAULT_TOP_K = 5
MAX_TOP_K = 10
TRUE_VALUES = {"1", "true", "yes", "oui"}

jobs = JobStore()  # tâches du mode asynchrone (async=true)
_pipeline: Optional[RecommendationPipeline] = None
_pipeline_lock = threading.Lock()


def get_pipeline() -> RecommendationPipeline:
    """Pipeline partagé, créé à la première requête (Docling, reranker et index BM25 ne sont chargés qu'une fois)."""
    global _pipeline
    with _pipeline_lock:
        if _pipeline is None:
            _pipeline = RecommendationPipeline()
        return _pipeline


def set_pipeline(pipeline: Optional[RecommendationPipeline]) -> None:
    """Remplace le pipeline (tests) ou le réinitialise avec None."""
    global _pipeline
    with _pipeline_lock:
        _pipeline = pipeline


_graph = None
_graph_for = None


def get_runner():
    """Ce qui traite le CV : le graphe LangGraph (réglage RECOMMEND_USE_GRAPH, activé par défaut) construit sur le
    pipeline partagé, sinon le pipeline linéaire. Un faux pipeline injecté par les tests est utilisé tel quel."""
    global _graph, _graph_for
    pipeline = get_pipeline()
    if not settings.RECOMMEND_USE_GRAPH or not isinstance(pipeline, RecommendationPipeline):
        return pipeline
    with _pipeline_lock:
        if _graph is None or _graph_for is not pipeline:
            from src.agents.recommend_graph import RecommendationGraph
            _graph, _graph_for = RecommendationGraph(pipeline), pipeline
        return _graph


def _session():
    """Session SQL ouverte à la demande : importer db_session ouvre un moteur, ce qu'on évite à l'import du module."""
    from src.database.db_session import SessionLocal
    return SessionLocal()


@recommend_bp.app_errorhandler(413)
def file_too_large(_):
    return jsonify({"error": "Fichier trop volumineux"}), 413


def parse_contracts(values: List[str]) -> List[str]:
    """['CDI,Stage', 'cdi'] -> ['CDI', 'Stage'] : séparation par virgule, sans doublon ni valeur vide, casse et accents
    ramenés au nom proposé par GET /api/filters. Lève ValueError pour un contrat inconnu (comme sites et lieux)."""
    known = {normalize(name): name for name in CONTRACT_KEYWORDS}
    contracts, unknown = [], []
    for value in values:
        for item in value.split(","):
            item = item.strip()
            if not item:
                continue
            name = known.get(normalize(item))
            if name is None:
                unknown.append(item)
            elif name not in contracts:
                contracts.append(name)
    if unknown:
        raise ValueError(f"Contrat inconnu : {', '.join(unknown)} (attendu : {', '.join(CONTRACT_KEYWORDS)})")
    return contracts


def save_recommendations(db, cv_id: str, profile, rows: List[Dict[str, Any]], markdown: Optional[str] = None) -> Dict[str, str]:
    """Enregistre le candidat et ses évaluations (les anciennes évaluations de ce CV sont remplacées).
    Retourne {offre_id: source_url} pour les offres présentes en base. Un offre_id inconnu de PostgreSQL est
    ignoré : la clé étrangère de `evaluations` ferait sinon échouer toute l'insertion."""
    offres = {o.id: o for o in db.query(Offre).filter(Offre.id.in_([r["offre_id"] for r in rows])).all()}

    raw_email = (profile.email or "").strip().lower()
    email = raw_email if raw_email else f"{cv_id}@local.jobmatch"

    # Le dossier est retrouvé par son identifiant (aléatoire, une analyse = un dossier), jamais par l'e-mail lu dans le CV :
    # sinon un CV portant l'adresse d'une autre personne écraserait ses données.
    cv = db.get(CVUser, cv_id)
    if cv is None:
        if db.query(CVUser.id).filter(CVUser.email == email).first() is not None:
            email = f"{cv_id}@local.jobmatch"  # e-mail déjà pris par un autre dossier (colonne unique)
        cv = CVUser(id=cv_id, email=email)
        db.add(cv)
    effective_user_id = cv.id
    cv.full_name = profile.full_name or "Candidat"
    if cv.email != email and db.query(CVUser.id).filter(CVUser.email == email, CVUser.id != cv.id).first() is None:
        cv.email = email
    cv.desired_contract_types = profile.desired_contract_types or []
    cv.parcours_academique = profile.parcours_academique or 0
    cv.total_experience_years = profile.total_experience_years or 0.0
    cv.competences = profile.competences or []
    if markdown is not None:
        cv.raw_markdown = markdown

    db.query(Evaluation).filter(Evaluation.user_id == effective_user_id).delete(synchronize_session=False)
    for row in rows:
        if row["offre_id"] in offres:
            db.add(Evaluation(user_id=effective_user_id, **row))
    db.commit()
    return {job_id: o.source_url or "" for job_id, o in offres.items()}


def format_offer(row: Dict[str, Any], meta: Dict[str, Any], source_url: str = "") -> Dict[str, Any]:
    """Une offre recommandée telle que renvoyée par l'API."""
    return {
        "offre_id": row["offre_id"],
        "final_score": row["final_score"],
        "poste": meta.get("poste"),
        "company": meta.get("company"),
        "location": meta.get("location"),
        "type_de_contrat": meta.get("type_de_contrat"),
        "secteur": meta.get("secteur"),
        "source": meta.get("source"),
        "source_url": source_url,
        "other_locations": meta.get("other_locations") or [],  # même annonce publiée ailleurs (campus, agences)
        "scores": {
            "dense": row.get("dense_score"),
            "bm25": row.get("bm25_score"),
            "reranker": row.get("reranker_score"),
        },
        "matched_skills": row.get("matched_skills") or [],
        "missing_skills": row.get("missing_skills") or [],
        "justification": row.get("justification"),
        "conseils_candidature": row.get("conseils_candidature"),
    }


@recommend_bp.route("/recommend", methods=["POST"])
@rate_limited("RATE_LIMIT_RECOMMEND")
def recommend():
    """CV (PDF/DOCX) -> Top K d'offres expliquées. Peut prendre plusieurs dizaines de secondes (LLM local)."""
    upload = request.files.get("cv")
    if upload is None or not upload.filename:
        return jsonify({"error": "Le fichier 'cv' est requis (multipart/form-data)"}), 400
    try:
        top_k = int(request.form.get("top_k", DEFAULT_TOP_K))
    except ValueError:
        return jsonify({"error": "'top_k' doit être un entier"}), 400
    if not 1 <= top_k <= MAX_TOP_K:
        return jsonify({"error": f"'top_k' doit être compris entre 1 et {MAX_TOP_K}"}), 400
    content = upload.read()
    try:
        suffix = check_cv_upload(content, upload.filename, ALLOWED_EXTENSIONS)
    except UploadRejected as e:
        return jsonify({"error": str(e)}), e.status

    try:
        sources = parse_sources(request.form.getlist("sources"))
        regions = parse_regions(request.form.getlist("regions"))
        contracts = parse_contracts(request.form.getlist("desired_contract_types"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    save_text = request.form.get("save_cv_text", "").strip().lower() in TRUE_VALUES
    # Identifiant aléatoire (96 bits) : connu seulement de la personne qui a envoyé le CV. Une empreinte du
    # fichier serait recalculable par toute personne qui possède le même CV (lecture ou effacement du dossier).
    cv_id = f"cand_{secrets.token_hex(12)}"

    overrides: Dict[str, Any] = {}
    # Corrections du profil saisies dans l'interface : texte libre, donc longueur et nombre bornés
    if request.form.get("override_domain", "").strip():
        overrides["domain"] = request.form.get("override_domain", "").strip()[:100]
    if request.form.get("override_target_role", "").strip():
        overrides["target_role"] = request.form.get("override_target_role", "").strip()[:150]
    raw_skills = request.form.get("override_competences", "").strip()[:3000]
    if raw_skills:
        overrides["competences"] = [s.strip()[:80] for s in raw_skills.split(",") if s.strip()][:60]

    if request.form.get("async", "").strip().lower() in TRUE_VALUES:
        # Mode asynchrone : le CV est écrit dans un dossier temporaire que le thread supprimera, réponse immédiate
        try:
            job = jobs.create()
        except QueueFull:
            return jsonify({"error": "Le serveur traite déjà de nombreux CV. Réessayez dans quelques minutes."}), 503, \
                {"Retry-After": "120"}
        tmp = tempfile.mkdtemp(prefix="cv_job_")
        cv_path = Path(tmp) / f"cv{suffix}"
        cv_path.write_bytes(content)
        jobs.executor.submit(_run_job, job, tmp, cv_path, contracts, top_k, sources, regions, cv_id, save_text, overrides)
        return jsonify({"job_id": job.id, "status": job.status, "status_url": f"/api/recommend/jobs/{job.id}"}), 202

    # Nom fixe dans un dossier temporaire : le nom envoyé par le client n'est jamais utilisé comme chemin
    with tempfile.TemporaryDirectory() as tmp:
        cv_path = Path(tmp) / f"cv{suffix}"
        cv_path.write_bytes(content)
        try:
            result = get_runner().run(cv_path, contracts, top_k, sources=sources, regions=regions, overrides=overrides)
        except UnreadableCVError as e:
            return jsonify({"error": str(e)}), 422
        except Exception:
            logger.exception("Échec du pipeline de recommandation")
            return jsonify({"error": "Échec du traitement du CV"}), 500

    return jsonify(build_payload(result, cv_id, save_text)), 200


def build_payload(result, cv_id: str, save_text: bool) -> Dict[str, Any]:
    """Enregistre le résultat en base puis le met en forme pour l'API (partagé par le mode synchrone et asynchrone)."""
    # L'enregistrement ne doit pas faire perdre un résultat déjà calculé : en cas d'échec, on répond avec persisted=false
    source_urls: Dict[str, str] = {}
    persisted = False
    db = None
    try:
        db = _session()
        source_urls = save_recommendations(
            db, cv_id, result.profile, [o["evaluation"] for o in result.offers],
            result.markdown if save_text else None,
        )
        persisted = True
    except Exception:
        logger.exception("Enregistrement des recommandations impossible")
        if db is not None:
            db.rollback()
    finally:
        if db is not None:
            db.close()

    return {
        "cv_user_id": cv_id,
        "persisted": persisted,
        "filters": result.filters,
        "notes": getattr(result, "notes", []),
        "profile": result.profile.model_dump(),
        "recommendations": [
            format_offer(o["evaluation"], o["metadata"], source_urls.get(o["evaluation"]["offre_id"], ""))
            for o in result.offers
        ],
    }


def _run_job(job, tmp: str, cv_path: Path, contracts, top_k, sources, regions, cv_id: str, save_text: bool, overrides=None) -> None:
    """Exécuté dans le thread de tâches : traite le CV en publiant l'avancement réel, puis range le résultat."""
    try:
        jobs.update(job, status="running", stage="parse")
        runner = get_runner()
        if hasattr(runner, "stream"):  # graphe LangGraph : un événement par nœud
            result = None
            for event in runner.stream(cv_path, contracts, top_k, sources=sources, regions=regions, overrides=overrides):
                if event["node"] == "done":
                    result = event["result"]
                else:
                    jobs.advance(job, event["node"])
        else:  # pipeline linéaire ou faux pipeline de test : pas d'étapes intermédiaires
            result = runner.run(cv_path, contracts, top_k, sources=sources, regions=regions, overrides=overrides)
        jobs.update(job, status="done", progress=1.0, result=build_payload(result, cv_id, save_text))
    except UnreadableCVError as e:
        jobs.update(job, status="error", error=str(e), error_status=422)
    except Exception:
        logger.exception("Échec du pipeline de recommandation (tâche %s)", job.id)
        jobs.update(job, status="error", error="Échec du traitement du CV", error_status=500)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@recommend_bp.route("/recommend/jobs/<job_id>", methods=["GET"])
def get_recommend_job(job_id: str):
    """Avancement d'une recommandation lancée avec async=true : status, étape en cours, progress (0 à 1),
    puis `result` (même JSON que le mode synchrone) ou `error`."""
    job = jobs.get(job_id)
    if job is None:
        return jsonify({"error": "Tâche introuvable ou expirée"}), 404
    return jsonify(job.to_dict()), 200


def start_warm_up() -> None:
    """Précharge les modèles en arrière-plan (réglage PRELOAD_MODELS) : le premier CV n'attend plus leur chargement."""
    if not settings.PRELOAD_MODELS:
        return

    def work():
        pipeline = get_pipeline()
        if hasattr(pipeline, "warm_up"):
            pipeline.warm_up()

    threading.Thread(target=work, name="warm-up", daemon=True).start()


@recommend_bp.route("/candidates/<cv_id>/recommendations", methods=["GET"])
def get_recommendations(cv_id: str):
    """Relit les recommandations déjà enregistrées pour un candidat, sans recalcul."""
    db = _session()
    try:
        cv = db.get(CVUser, cv_id)
        if cv is None:
            return jsonify({"error": "Candidat non trouvé"}), 404
        pairs = (
            db.query(Evaluation, Offre)
            .join(Offre, Evaluation.offre_id == Offre.id)
            .filter(Evaluation.user_id == cv_id)
            .order_by(Evaluation.final_score.desc())
            .all()
        )
        recommendations = [
            format_offer(
                {
                    "offre_id": ev.offre_id, "final_score": ev.final_score, "dense_score": ev.dense_score,
                    "bm25_score": ev.bm25_score, "reranker_score": ev.reranker_score,
                    "matched_skills": ev.matched_skills, "missing_skills": ev.missing_skills,
                    "justification": ev.justification, "conseils_candidature": ev.conseils_candidature,
                },
                {
                    "poste": offre.poste, "company": offre.company, "location": offre.location,
                    "type_de_contrat": offre.type_de_contrat, "secteur": offre.secteur, "source": offre.source,
                },
                offre.source_url or "",
            )
            for ev, offre in pairs
        ]
        return jsonify({
            "cv_user_id": cv_id,
            "profile": {
                "full_name": cv.full_name, "email": cv.email,
                "parcours_academique": cv.parcours_academique,
                "total_experience_years": float(cv.total_experience_years or 0),
                "competences": cv.competences or [], "desired_contract_types": cv.desired_contract_types or [],
            },
            "recommendations": recommendations,
        }), 200
    finally:
        db.close()


@recommend_bp.route("/candidates/<cv_id>", methods=["DELETE"])
@rate_limited("RATE_LIMIT_UPLOAD")
def delete_candidate_data(cv_id: str):
    """Droit à l'effacement (RGPD art. 17) : supprime le profil, les recommandations et les lettres de ce CV.
    L'identifiant n'est connu que de la personne qui a envoyé le CV (il est renvoyé dans la réponse)."""
    from src.database.retention import delete_candidate
    db = _session()
    try:
        if not delete_candidate(db, cv_id):
            return jsonify({"error": "Aucune donnée pour cet identifiant (déjà supprimée ou expirée)."}), 404
        return jsonify({"status": "deleted", "cv_user_id": cv_id}), 200
    except Exception:
        db.rollback()
        logger.exception("Échec de l'effacement des données d'un candidat")
        return jsonify({"error": "Échec de la suppression. Réessayez plus tard."}), 500
    finally:
        db.close()

"""
src/api/routes.py
Endpoints REST Flask pour le système universel de recommandation de recrutement (Master 2 IA).
Connecte PostgreSQL, ChromaDB, Ollama, le scraping quotidien multi-secteurs et l'enrichissement IA.
"""

import logging
import math
import secrets
import uuid
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from sqlalchemy import func

from werkzeug.security import generate_password_hash, check_password_hash
from src.config import settings
# Protections ajoutées (voir docs/SECURITE.md) : jeton d'administration, limitation de débit, contrôle des fichiers
from src.api.security import admin_check, require_admin, internal_error
from src.api.rate_limit import rate_limited
from src.api.uploads import UploadRejected, check_cv_upload
from src.utils.hardware_profiler import get_hardware_profile
from src.utils.gpu_manager import GPUModelManager
from src.database.db_session import SessionLocal
from src.database.sql_models import Offre, User, Evaluation, CVUser, LettreMotivation
from src.database.vector_store import get_offres_collection, count_indexed_jobs
from src.parsers.job_enricher import JobEnricher
from src.parsers.docling_parser import CVParsingError, extract_cv_text, extract_basic_profile
from src.agents.cover_letter import CoverLetterGenerator, JobContext, TONES, LANGUAGES
from src.utils.ollama_client import OllamaClient
# DailyJobScraper : importé à la demande (_daily_scraper), pour ne pas charger jobspy au démarrage
from src.scrapers.sector_mapping import SECTOR_TAXONOMY, list_supported_sectors
from src.utils.job_filters import (
    CONTRACT_KEYWORDS, SOURCES, contract_matches, location_matches,
    region_options, region_of, split_multi, parse_sources, parse_regions
)

logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__, url_prefix="/api")


# ------------------------------------------------------------------------------
# 1. Diagnostic Système & Healthcheck
# ------------------------------------------------------------------------------
@api_bp.route("/health", methods=["GET"])
def healthcheck():
    """Vérifie l'état opérationnel de PostgreSQL, ChromaDB et Ollama."""
    db = SessionLocal()
    pg_status = False
    total_jobs_sql = 0
    sources_summary = {}
    secteurs_summary = {}
    try:
        total_jobs_sql = db.query(Offre).count()
        # Répartition par source
        rows_src = db.query(Offre.source, func.count(Offre.id)).group_by(Offre.source).all()
        sources_summary = {str(r[0]): r[1] for r in rows_src}
        # Répartition par secteur
        rows_sec = db.query(Offre.secteur, func.count(Offre.id)).group_by(Offre.secteur).all()
        secteurs_summary = {str(r[0]): r[1] for r in rows_sec}
        pg_status = True
    except Exception as e:
        logger.error(f"Erreur PostgreSQL: {e}")
    finally:
        db.close()

    chroma_status = False
    chroma_count = 0
    try:
        chroma_count = count_indexed_jobs()
        chroma_status = True
    except Exception as e:
        logger.error(f"Erreur ChromaDB: {e}")

    public = {
        "status": "ok" if (pg_status and chroma_status) else "degraded",
        "database": {
            "postgres": pg_status,
            "total_offres_sql": total_jobs_sql,
            "repartition_sources": sources_summary,
            "repartition_secteurs": secteurs_summary,
        },
        "vector_store": {"chroma": chroma_status, "total_vectors": chroma_count},
    }
    # Détails techniques (environnement, modèles, URL internes, matériel) : administration seulement,
    # pour ne pas aider un attaquant à cibler des versions précises (OWASP A02, mauvaise configuration).
    if admin_check() is not None:
        return jsonify(public), 200

    ollama_client = OllamaClient()
    ollama_status = ollama_client.is_available()
    ollama_models = ollama_client.list_models() if ollama_status else []

    return jsonify({
        "status": "ok" if (pg_status and chroma_status) else "degraded",
        "environment": settings.APP_ENV,
        "database": {
            "postgres": pg_status,
            "total_offres_sql": total_jobs_sql,
            "repartition_sources": sources_summary,
            "repartition_secteurs": secteurs_summary,
        },
        "vector_store": {
            "chroma": chroma_status,
            "collection": settings.CHROMA_COLLECTION_OFFRES,
            "total_vectors": chroma_count,
            "embedding_model": settings.EMBEDDING_MODEL_NAME,
        },
        "ollama": {
            "connected": ollama_status,
            "base_url": settings.OLLAMA_BASE_URL,
            "models_available": ollama_models,
        },
        "hardware": {
            **get_hardware_profile().to_dict(),
            "vram": GPUModelManager.get_vram_stats(),
        }
    }), 200


# ------------------------------------------------------------------------------
# 2. Taxonomie des Secteurs Supportés
# ------------------------------------------------------------------------------
@api_bp.route("/sectors", methods=["GET"])
def get_supported_sectors():
    """Retourne la liste des 8 secteurs universels supportés et leurs configurations."""
    return jsonify({
        "total_sectors": len(SECTOR_TAXONOMY),
        "sectors": SECTOR_TAXONOMY
    }), 200


@api_bp.route("/filters", methods=["GET"])
def get_filter_options():
    """
    Choix proposés dans l'interface pour filtrer les offres (sites, contrats, lieux) avec le nombre d'offres de chacun.
    """
    # Filtres déjà choisis (facultatifs) : chaque compteur tient compte des autres filtres.
    secteur = (request.args.get("secteur") or "").strip().lower()
    secteur = None if secteur in ("", "all", "tous") else secteur
    def _arg(name):  # valeur du paramètre, ou liste vide s'il est absent / « all »
        value = (request.args.get(name) or "").strip()
        return [] if value.lower() in ("", "all", "tous") else [value]

    sources_sel = [s.lower() for s in split_multi(_arg("source"))]
    contracts_sel = split_multi(_arg("contract"))
    try:
        regions_sel = parse_regions(_arg("region"))
    except ValueError:
        regions_sel = []

    db = SessionLocal()
    try:
        rows = db.query(Offre.source, Offre.type_de_contrat, Offre.location, Offre.secteur).all()
    finally:
        db.close()

    def keep(row, *, source=True, contract=True, region=True):
        if secteur and (row[3] or "").lower() != secteur:
            return False
        if source and sources_sel and (row[0] or "").lower() not in sources_sel:
            return False
        if contract and not contract_matches(row[1], contracts_sel):
            return False
        if region and not location_matches(row[2], regions_sel):
            return False
        return True

    sources = [{"value": key, "label": label,
                "count": sum(1 for r in rows if keep(r, source=False) and (r[0] or "").lower() == key)}
               for key, label in SOURCES.items()]
    contracts = [{"value": name,
                  "count": sum(1 for r in rows if keep(r, contract=False) and contract_matches(r[1], [name]))}
                 for name in CONTRACT_KEYWORDS]
    regions = [{**option,
                "count": sum(1 for r in rows if keep(r, region=False) and location_matches(r[2], [option["value"]]))}
               for option in region_options()]
    return jsonify({
        "total_offres": sum(1 for r in rows if keep(r)),
        "total_base": len(rows),
        "sources": [s for s in sources if s["count"] or s["value"] != "adzuna"],
        "contracts": contracts,
        "regions": regions,
        "non_localisees": sum(1 for r in rows if keep(r, region=False) and region_of(r[2]) is None),
    }), 200


# ------------------------------------------------------------------------------
# 3. Gestion des Offres d'Emploi
# ------------------------------------------------------------------------------
def _daily_scraper():
    """Import tardif : les bibliothèques de scraping (jobspy, jobscraper) ne sont chargées que si on collecte."""
    from src.scrapers.daily_scraper import DailyJobScraper
    return DailyJobScraper()


@api_bp.route("/jobs", methods=["GET"])
def list_jobs():
    """
    Retourne la liste paginée des offres avec filtres optionnels :
    ?source=indeed|adzuna|linkedin
    ?secteur=it_data|sante_medical|...
    ?date_posted=2026-10-13
    ?limit=20
    ?offset=0
    ?contract=CDI
    """
    source = request.args.get("source")
    secteur = request.args.get("secteur")
    date_posted = request.args.get("date_posted")
    contract = request.args.get("contract")
    region = request.args.get("region")
    limit = request.args.get("limit", default=20, type=int)
    offset = request.args.get("offset", default=0, type=int)

    db = SessionLocal()
    try:
        query = db.query(Offre)
        if source and source != "all":
            sources_list = [s.strip().lower() for s in source.split(",") if s.strip()]
            if len(sources_list) == 1:
                query = query.filter(Offre.source == sources_list[0])
            elif len(sources_list) > 1:
                query = query.filter(Offre.source.in_(sources_list))
        if secteur and secteur != "all":
            query = query.filter(Offre.secteur == secteur.lower())
        if date_posted:
            query = query.filter(Offre.date_posted == date_posted)
        # Contrat et lieu : mêmes règles que /filters (ex. « Paris, France » est en Île-de-France).
        contracts_sel = [] if not contract or contract == "all" else split_multi([contract])
        try:
            regions_sel = [] if not region or region == "all" else parse_regions([region])
        except ValueError:
            return jsonify({"error": f"Lieu inconnu : {region}"}), 400

        ordered = query.order_by(Offre.created_at.desc())
        if contracts_sel or regions_sel:
            matching = [o for o in ordered.all()
                        if contract_matches(o.type_de_contrat, contracts_sel) and location_matches(o.location, regions_sel)]
            total_count = len(matching)
            offres = matching[offset:offset + limit]
        else:
            total_count = query.count()
            offres = ordered.offset(offset).limit(limit).all()

        results = []
        for o in offres:
            results.append({
                "id": o.id,
                "poste": o.poste,
                "company": o.company,
                "location": o.location,
                "source": o.source,
                "secteur": o.secteur,
                "date_posted": str(o.date_posted) if o.date_posted else None,
                "type_de_contrat": o.type_de_contrat,
                "niveau_etude_min": o.niveau_etude_min,
                "min_experience_years": float(o.min_experience_years),
                "competences_necessaires": o.competences_necessaires,
                "is_indexed": o.is_indexed,
                "source_url": o.source_url,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            })

        return jsonify({
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "jobs": results
        }), 200
    finally:
        db.close()


@api_bp.route("/jobs/<job_id>", methods=["GET"])
def get_job_detail(job_id: str):
    """Retourne la fiche détaillée d'une offre d'emploi."""
    db = SessionLocal()
    try:
        offre = db.query(Offre).filter(Offre.id == job_id).first()
        if not offre:
            return jsonify({"error": "Offre non trouvée"}), 404

        return jsonify({
            "id": offre.id,
            "poste": offre.poste,
            "company": offre.company,
            "location": offre.location,
            "source": offre.source,
            "secteur": offre.secteur,
            "date_posted": str(offre.date_posted) if offre.date_posted else None,
            "type_de_contrat": offre.type_de_contrat,
            "niveau_etude_min": offre.niveau_etude_min,
            "min_experience_years": float(offre.min_experience_years),
            "competences_necessaires": offre.competences_necessaires,
            "description": offre.description,
            "mission": offre.mission,
            "source_url": offre.source_url,
            "is_indexed": offre.is_indexed,
            "created_at": offre.created_at.isoformat() if offre.created_at else None,
        }), 200
    finally:
        db.close()


# ------------------------------------------------------------------------------
# 4. Scraping Quotidien par Date & par Secteur (Multi-Platform)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/scrape-daily", methods=["POST"])
@require_admin
def scrape_daily_jobs():
    """
    Déclenche le scraping quotidien des offres du jour (ou d'une date spécifique)
    avec filtrage sectoriel et limites sécurisées par plateforme.

    JSON Body:
    {
      "date": "2026-10-13",             (optionnel, défaut: aujourd'hui)
      "secteur": "it_data",             (optionnel: it_data, sante_medical, btp_construction... ou 'all')
      "sources": ["wttj", "hellowork"], (optionnel: wttj, hellowork, indeed, linkedin, adzuna)
      "limit_per_source": 10,           (optionnel, plafonné par SCRAPE_LIMIT_PER_SOURCE)
      "location": "France"              (optionnel)
    }
    Sans "date", la collecte est incrémentale : offres publiées depuis la dernière mise à jour du secteur.
    """
    data = request.get_json() or {}
    date_str = data.get("date")
    sector_code = data.get("secteur", "it_data")
    sources = data.get("sources", ["wttj", "hellowork", "indeed", "linkedin"])
    limit_per_source = _scrape_limit(data.get("limit_per_source"))
    location = data.get("location", "France")
    since_hours = None if date_str else _hours_since_last_update(sector_code)
    auto_enrich = data.get("auto_enrich", data.get("auto_enrich_adzuna", True))
    enrich_limit = data.get("enrich_limit", 0)  # 0 = enrichissement illimité (100% des offres collectées)

    try:
        daily_scraper = _daily_scraper()
        result = daily_scraper.run_daily_pipeline(
            target_date_str=date_str,
            sector_code=sector_code,
            sources=sources,
            limit_per_source=limit_per_source,
            location=location,
            auto_enrich=auto_enrich,
            enrich_limit=enrich_limit,
            since_hours=since_hours,
        )
        return jsonify(result), 200
    except Exception as e:
        return internal_error(e, "Erreur lors du scraping quotidien")


def _scrape_limit(requested) -> int:
    """Nombre d'offres par site : celui demandé, jamais au-delà du plafond du serveur."""
    ceiling = settings.SCRAPE_LIMIT_PER_SOURCE
    try:
        value = int(requested)
    except (TypeError, ValueError):
        return ceiling
    return max(1, min(value, ceiling))


def _hours_since_last_update(sector_code: str) -> int:
    """Heures écoulées depuis l'ajout de la dernière offre du secteur (tous secteurs pour « all »),
    bornées entre 24 h et SCRAPE_MAX_DAYS_BACK jours (base vide : on remonte du maximum)."""
    max_hours = settings.SCRAPE_MAX_DAYS_BACK * 24
    db = SessionLocal()
    try:
        query = db.query(func.max(Offre.created_at))
        if str(sector_code).strip().lower() not in ("all", "tous", "*"):
            query = query.filter(Offre.secteur == sector_code)
        last = query.scalar()
    except Exception:
        logger.exception("Date de la dernière mise à jour illisible : fenêtre maximale utilisée")
        last = None
    finally:
        db.close()
    if last is None:
        return max_hours
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    elapsed = (datetime.now(timezone.utc) - last).total_seconds() / 3600
    return int(min(max_hours, max(24, math.ceil(elapsed))))


# ------------------------------------------------------------------------------
# 5. Recherche Sémantique & Vectorielle avec Routage Sectoriel (ChromaDB)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/search-vector", methods=["POST"])
@rate_limited("RATE_LIMIT_SEARCH")
def search_vector():
    """
    Recherche sémantique dense dans ChromaDB avec pré-filtrage sectoriel HNSW.
    JSON Body: {"query": "Data Scientist NLP", "top_k": 5, "secteur": "it_data", "source": "indeed"}
    """
    data = request.get_json() or {}
    query_text = data.get("query")
    if not query_text:
        return jsonify({"error": "Le champ 'query' est requis"}), 400

    top_k = data.get("top_k", 5)
    source_filter = data.get("source")
    sector_filter = data.get("secteur")

    collection = get_offres_collection()

    # Construction du filtre composite ChromaDB
    conditions = []
    if source_filter and source_filter != "all":
        conditions.append({"source": source_filter.lower()})
    if sector_filter and sector_filter != "all":
        conditions.append({"secteur": sector_filter.lower()})

    where_meta = None
    if len(conditions) == 1:
        where_meta = conditions[0]
    elif len(conditions) > 1:
        where_meta = {"$and": conditions}

    # ChromaDB délègue automatiquement l'embedding à Ollama (all-minilm)
    results = collection.query(
        query_texts=[query_text],
        n_results=top_k,
        where=where_meta
    )

    formatted_results = []
    if results and results.get("ids") and len(results["ids"][0]) > 0:
        ids = results["ids"][0]
        distances = results["distances"][0] if results.get("distances") else [0.0] * len(ids)
        metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(ids)

        db = SessionLocal()
        try:
            for job_id, dist, meta in zip(ids, distances, metadatas):
                sim = round(max(0.0, 1.0 - dist), 4)
                offre_sql = db.query(Offre).filter(Offre.id == job_id).first()
                formatted_results.append({
                    "job_id": job_id,
                    "similarity": sim,
                    "poste": offre_sql.poste if offre_sql else meta.get("poste"),
                    "company": offre_sql.company if offre_sql else meta.get("company"),
                    "location": offre_sql.location if offre_sql else meta.get("location"),
                    "source": offre_sql.source if offre_sql else meta.get("source", "unknown"),
                    "secteur": offre_sql.secteur if offre_sql else meta.get("secteur", "it_data"),
                    "competences": offre_sql.competences_necessaires if offre_sql else [],
                    "niveau_etude_min": offre_sql.niveau_etude_min if offre_sql else 0,
                    "source_url": offre_sql.source_url if offre_sql else "",
                })
        finally:
            db.close()

    return jsonify({
        "query": query_text,
        "secteur_filtre": sector_filter or "tous",
        "count": len(formatted_results),
        "results": formatted_results
    }), 200


# ------------------------------------------------------------------------------
# 6. Enrichissement IA d'une Offre (Worker LLM Llama 3.2 Few-Shot Compact)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/enrich/<job_id>", methods=["POST"])
@require_admin
def enrich_single_job(job_id: str):
    """Déclenche l'enrichissement LLM (Llama 3.2 Few-Shot Compact) sur une offre spécifique."""
    db = SessionLocal()
    try:
        offre = db.query(Offre).filter(Offre.id == job_id).first()
        if not offre:
            return jsonify({"error": "Offre non trouvée"}), 404

        enricher = JobEnricher()
        enricher.enrich_offre_instance(offre)
        db.commit()

        return jsonify({
            "success": True,
            "job_id": offre.id,
            "poste": offre.poste,
            "secteur": offre.secteur,
            "competences_necessaires": offre.competences_necessaires,
            "niveau_etude_min": offre.niveau_etude_min,
            "min_experience_years": float(offre.min_experience_years)
        }), 200
    except Exception as e:
        db.rollback()
        return internal_error(e, f"Erreur lors de l'enrichissement de l'offre {job_id}")
    finally:
        db.close()


# ------------------------------------------------------------------------------
# 7. Ré-indexation Globale dans ChromaDB (Texte Nettoyé)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/reindex", methods=["POST"])
@require_admin
def reindex_vector_store():
    """Ré-indexe toutes les offres de PostgreSQL dans ChromaDB avec les textes assainis."""
    try:
        from src.pipeline.job_indexer import JobIndexer
        indexer = JobIndexer(batch_size=5)
        total = indexer.reindex_all_jobs()
        return jsonify({
            "status": "success",
            "message": f"{total} offres ré-indexées avec succès dans ChromaDB.",
            "total_indexed": total
        }), 200
    except Exception as e:
        return internal_error(e, "Erreur ré-indexation ChromaDB")


# ------------------------------------------------------------------------------
# 7b. Exportation des Données ChromaDB (Audit Qualité)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/export-chroma", methods=["GET"])
@require_admin
def export_chroma_store():
    """Exporte les documents canoniques et métadonnées indexés dans ChromaDB."""
    try:
        from src.database.vector_store import get_offres_collection
        collection = get_offres_collection()
        total_count = collection.count()
        if total_count == 0:
            return jsonify({
                "status": "warning",
                "message": "ChromaDB est actuellement vide.",
                "total_count": 0,
                "items": []
            }), 200

        data = collection.get(include=["documents", "metadatas"])
        items = [
            {
                "id": job_id,
                "metadata": meta,
                "canonical_document": doc
            }
            for job_id, doc, meta in zip(data["ids"], data["documents"], data["metadatas"])
        ]

        return jsonify({
            "status": "success",
            "total_count": total_count,
            "exported_count": len(items),
            "items": items
        }), 200
    except Exception as e:
        return internal_error(e, "Erreur export ChromaDB")


# ------------------------------------------------------------------------------
# 8. Enrichissement par Lot des Offres en Attente (Indeed, LinkedIn, Adzuna)
# ------------------------------------------------------------------------------
@api_bp.route("/jobs/enrich-pending", methods=["POST"])
@require_admin
def enrich_pending_jobs():
    """Enrichit par lot les offres dont les compétences ne sont pas encore renseignées avec protection CPU."""
    data = request.get_json() or {}
    limit = data.get("limit", 5)
    batch_size = data.get("batch_size", 5)
    cooldown = float(data.get("cooldown", 5.0))
    sleep_per_job = float(data.get("sleep_per_job", 1.0))

    from src.parsers.job_enricher import JobEnricher
    from tqdm import tqdm
    import time

    db = SessionLocal()
    try:
        query = db.query(Offre).filter(
            (Offre.competences_necessaires == []) | (Offre.competences_necessaires == None)
        ).order_by(Offre.created_at.desc())

        if limit and limit > 0:
            query = query.limit(limit)

        jobs = query.all()
        if not jobs:
            return jsonify({
                "status": "ok",
                "message": "Toutes les offres sont déjà enrichies.",
                "enriched_count": 0,
                "jobs": []
            }), 200

        enricher = JobEnricher()
        enriched_results = []
        pbar = tqdm(jobs, desc="🧠 Enrichissement Lot", unit="offre")

        for idx, o in enumerate(pbar):
            comp_name = f"[{o.source.upper()}] {(o.company or 'Inconnue')[:10]}"
            pbar.set_postfix_str(f"Extraction {comp_name}...")
            try:
                enricher.enrich_offre_instance(o)
                db.commit()
                enriched_results.append({
                    "id": o.id,
                    "poste": o.poste,
                    "company": o.company,
                    "source": o.source,
                    "competences": o.competences_necessaires,
                    "niveau_etude_min": o.niveau_etude_min,
                    "min_experience_years": float(o.min_experience_years)
                })
                pbar.set_postfix_str(f"OK {comp_name} ({len(o.competences_necessaires)} skills)")
                time.sleep(sleep_per_job)
            except Exception as err:
                db.rollback()
                logger.warning(f"Erreur enrichissement {o.id}: {err}")

            # Cooldown thermique CPU après chaque lot de 'batch_size'
            if (idx + 1) % batch_size == 0 and (idx + 1) < len(jobs):
                pbar.set_postfix_str(f"❄️ Cooldown CPU ({cooldown}s)...")
                time.sleep(cooldown)

        # Indexation ciblée UNIQUEMENT des offres qui viennent d'être enrichies
        if enriched_results:
            from src.pipeline.job_indexer import JobIndexer
            indexer = JobIndexer(batch_size=batch_size)
            indexer.index_jobs_by_ids([r["id"] for r in enriched_results])

        return jsonify({
            "status": "success",
            "enriched_count": len(enriched_results),
            "jobs": enriched_results
        }), 200
    except Exception as e:
        return internal_error(e, "Erreur enrichissement par lot")
    finally:
        db.close()


# ------------------------------------------------------------------------------
# 8. Phase 4 : Endpoints Recommandation & Matching Hybride (UI / Frontend)
# ------------------------------------------------------------------------------
_HYBRID_ENGINE = None
_CV_ENRICHER = None

def _get_engine():
    global _HYBRID_ENGINE
    if _HYBRID_ENGINE is None:
        from src.matching.hybrid_engine import HybridEngine
        _HYBRID_ENGINE = HybridEngine()
    return _HYBRID_ENGINE

def _get_enricher():
    global _CV_ENRICHER
    if _CV_ENRICHER is None:
        from src.parsers.cv_enricher import CvEnricher
        _CV_ENRICHER = CvEnricher()
    return _CV_ENRICHER


@api_bp.route("/candidates", methods=["GET"])
@require_admin
def list_candidates():
    """
    Retourne la liste des 66 profils candidats pré-parsés du dataset.
    Permet une sélection instantanée dans l'interface sans ré-uploader de PDF.
    """
    import json
    from pathlib import Path
    json_dir = Path("data/processed/cvs/json")
    if not json_dir.exists():
        return jsonify({"candidates": []}), 200

    candidates_summary = []
    for f in sorted(json_dir.glob("*.json")):
        try:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            candidates_summary.append({
                "id": data.get("id", f.stem),
                "nom": data.get("nom", "Candidat"),
                "poste_cible": data.get("poste_cible") or data.get("domaine_cible") or "Non spécifié",
                "type_contrat_cible": data.get("type_contrat_cible") or "Indifférent",
                "secteur_cible": data.get("secteur_cible") or "Transverse",
                "niveau_etude_max": data.get("niveau_etude_max", 0),
                "skills_count": len(data.get("hard_skills", [])),
                "top_skills": data.get("hard_skills", [])[:5]
            })
        except Exception as e:
            logger.warning(f"Impossible de lire le profil {f}: {e}")

    return jsonify({
        "status": "success",
        "total": len(candidates_summary),
        "candidates": candidates_summary
    }), 200


@api_bp.route("/candidates/<candidate_id>", methods=["GET"])
@require_admin
def get_candidate_details(candidate_id):
    """Retourne l'intégralité du profil structuré d'un candidat par son ID (JSON ou PostgreSQL)."""
    import json
    from pathlib import Path
    json_file = Path("data/processed/cvs/json") / f"{candidate_id}.json"
    if json_file.exists():
        with open(json_file, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return jsonify({"status": "success", "candidate": data}), 200

    db = SessionLocal()
    try:
        cv = db.query(CVUser).filter(CVUser.id == candidate_id).first()
        if not cv:
            return jsonify({"status": "error", "message": f"Candidat '{candidate_id}' introuvable"}), 404
        return jsonify(_serialize_candidate(cv, preview_chars=3000)), 200
    finally:
        db.close()


@api_bp.route("/match/candidate/<candidate_id>", methods=["POST"])
@require_admin
def match_existing_candidate(candidate_id):
    """
    Exécute le matching hybride pour un candidat déjà parsé dans la base JSON.
    Retourne les Top-5 recommandations en < 50 ms.
    """
    import json
    from pathlib import Path
    from src.parsers.candidate_profile import CandidateProfile

    json_file = Path("data/processed/cvs/json") / f"{candidate_id}.json"
    if not json_file.exists():
        return jsonify({"status": "error", "message": f"Candidat '{candidate_id}' introuvable"}), 404

    try:
        with open(json_file, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        candidate = CandidateProfile(**data)

        engine = _get_engine()
        top_k = request.args.get("top_k", default=5, type=int)
        result = engine.recommend_jobs_for_candidate(candidate, top_k=top_k)

        return jsonify({
            "status": "success",
            "candidate": candidate.model_dump(),
            "result": result.model_dump()
        }), 200
    except Exception as e:
        logger.error(f"Erreur matching candidat {candidate_id}: {e}")
        return jsonify({"status": "error", "error": str(e)}), 500


@api_bp.route("/match/upload", methods=["POST"])
@require_admin
def match_uploaded_cv():
    """
    Endpoint principal pour l'UI : Ingestion d'un nouveau CV PDF via Drag & Drop.
    1. Parse le PDF (Docling + GLiNER) en profil CandidateProfile.
    2. Exécute le matching hybride (Filtres, ChromaDB, bm25s, FlashRank).
    3. Retourne le profil extrait et les Top recommandations avec Skill Gaps.
    """
    import os
    from werkzeug.utils import secure_filename
    from pathlib import Path

    if "file" not in request.files:
        return jsonify({"status": "error", "message": "Aucun fichier transmis dans la requête"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"status": "error", "message": "Nom de fichier vide"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"status": "error", "message": "Seuls les fichiers PDF sont acceptés"}), 400

    upload_dir = Path("data/uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = secure_filename(file.filename)
    saved_path = upload_dir / filename
    file.save(str(saved_path))

    try:
        enricher = _get_enricher()
        candidate = enricher.enrich_cv_from_pdf(saved_path)

        engine = _get_engine()
        top_k = request.args.get("top_k", default=5, type=int)
        result = engine.recommend_jobs_for_candidate(candidate, top_k=top_k)

        return jsonify({
            "status": "success",
            "candidate": candidate.model_dump(),
            "result": result.model_dump()
        }), 200
    except Exception as e:
        logger.error(f"Erreur traitement CV uploadé: {e}")
        return jsonify({"status": "error", "error": str(e)}), 500


@api_bp.route("/cv/parse", methods=["POST"])
@require_admin
def parse_uploaded_cv():
    """
    Parse un CV PDF (Docling + GLiNER) et retourne le profil structuré sans lancer le matching.
    Permet la visualisation pas-à-pas des données extraites avant de lancer le matching.
    """
    import os
    from werkzeug.utils import secure_filename
    from pathlib import Path

    if "file" not in request.files:
        return jsonify({"status": "error", "message": "Aucun fichier transmis dans la requête"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"status": "error", "message": "Nom de fichier vide"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"status": "error", "message": "Seuls les fichiers PDF sont acceptés"}), 400

    upload_dir = Path("data/uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = secure_filename(file.filename)
    saved_path = upload_dir / filename
    file.save(str(saved_path))

    try:
        enricher = _get_enricher()
        candidate = enricher.enrich_cv_from_pdf(saved_path)

        return jsonify({
            "status": "success",
            "candidate": candidate.model_dump()
        }), 200
    except Exception as e:
        logger.error(f"Erreur parsing CV uploadé: {e}")
        return jsonify({"status": "error", "error": str(e)}), 500


@api_bp.route("/match/profile", methods=["POST"])
@require_admin
def match_profile_object():
    """
    Exécute le matching hybride pour un profil candidat fourni en JSON (après validation par l'utilisateur).
    """
    from src.parsers.candidate_profile import CandidateProfile

    body = request.get_json(force=True, silent=True) or {}
    cand_data = body.get("candidate")
    if not cand_data:
        return jsonify({"status": "error", "message": "Le champ 'candidate' est requis"}), 400

    try:
        candidate = CandidateProfile(**cand_data)
        engine = _get_engine()
        top_k = request.args.get("top_k", default=8, type=int)
        result = engine.recommend_jobs_for_candidate(candidate, top_k=top_k)

        return jsonify({
            "status": "success",
            "result": result.model_dump()
        }), 200
    except Exception as e:
        logger.error(f"Erreur matching profil candidat: {e}")
        return jsonify({"status": "error", "error": str(e)}), 500


@api_bp.route("/match/explain", methods=["POST"])
@require_admin
def explain_job_match():
    """
    Génère à la demande l'explication conversationnelle détaillée par le SLM local Qwen 2.5.
    """
    from src.parsers.candidate_profile import CandidateProfile
    from src.matching.schemas import JobRecommendation
    from src.matching.explainer import MatchExplainer

    body = request.get_json(force=True, silent=True) or {}
    cand_data = body.get("candidate")
    rec_data = body.get("recommendation")

    if not cand_data or not rec_data:
        return jsonify({"status": "error", "message": "Données 'candidate' et 'recommendation' requises"}), 400

    try:
        candidate = CandidateProfile(**cand_data)
        rec = JobRecommendation(**rec_data)
        llm_text = MatchExplainer.generate_llm_explanation(candidate, rec, max_tokens=120)

        return jsonify({
            "status": "success",
            "job_id": rec.job_id,
            "explanation": llm_text
        }), 200
    except Exception as e:
        logger.error(f"Erreur explicabilité LLM: {e}")
        return jsonify({"status": "error", "error": str(e)}), 500


# ------------------------------------------------------------------------------
# 8. Authentification & Gestion des Comptes Utilisateurs (Table `users`)
# ------------------------------------------------------------------------------
@api_bp.route("/auth/register", methods=["POST"])
@require_admin
def auth_register():
    """
    Crée un nouveau compte utilisateur dans la table PostgreSQL `users`.
    """
    body = request.get_json(force=True, silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    full_name = (body.get("full_name") or body.get("name") or "").strip()
    target_contract = body.get("target_contract") or "Alternance"
    target_role = body.get("target_role") or "Data & IA"

    if not email or "@" not in email:
        return jsonify({"status": "error", "message": "Adresse email invalide"}), 400
    if len(password) < 4:
        return jsonify({"status": "error", "message": "Le mot de passe doit comporter au moins 4 caractères"}), 400
    if not full_name:
        full_name = email.split("@")[0].capitalize()

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            return jsonify({"status": "error", "message": "Cette adresse email est déjà enregistrée"}), 409

        hashed_pwd = generate_password_hash(password)
        new_user = User(
            email=email,
            password_hash=hashed_pwd,
            full_name=full_name,
            role="candidat",
            desired_contract_types=[target_contract] if target_contract else ["Alternance"],
            target_role=target_role
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return jsonify({
            "status": "success",
            "message": "Compte créé avec succès",
            "user": {
                "id": new_user.id,
                "email": new_user.email,
                "name": new_user.full_name,
                "role": new_user.role,
                "contract": target_contract,
                "target_role": target_role
            }
        }), 201
    except Exception as e:
        db.rollback()
        logger.error(f"Erreur inscription utilisateur: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/auth/login", methods=["POST"])
@require_admin
def auth_login():
    """
    Vérifie les identifiants et connecte l'utilisateur depuis la table `users`.
    """
    body = request.get_json(force=True, silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    if not email or not password:
        return jsonify({"status": "error", "message": "Email et mot de passe requis"}), 400

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user or not user.password_hash or not check_password_hash(user.password_hash, password):
            return jsonify({"status": "error", "message": "Email ou mot de passe incorrect"}), 401

        contract = user.desired_contract_types[0] if user.desired_contract_types else "Alternance"
        return jsonify({
            "status": "success",
            "message": "Connexion réussie",
            "user": {
                "id": user.id,
                "email": user.email,
                "name": user.full_name,
                "role": user.role,
                "contract": contract,
                "target_role": user.target_role or "Data & IA"
            }
        }), 200
    except Exception as e:
        logger.error(f"Erreur connexion utilisateur: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/auth/demo-users", methods=["GET"])
@require_admin
def auth_demo_users():
    """
    Retourne la liste des comptes de test initialisés dans PostgreSQL.
    """
    demo_list = [
        {
            "name": "Evrard Ahounou",
            "email": "evrard.ahounou@master2-ia.fr",
            "contract": "Alternance",
            "role": "Alternant M2 IA & Data Engineering",
            "candidateId": "cv_ahounou_evrard_1772658820"
        },
        {
            "name": "Sami Benali",
            "email": "sami.benali@master2-ia.fr",
            "contract": "CDI",
            "role": "Data Scientist NLP / LLM",
            "candidateId": "cv_sami_benali_1772658821"
        }
    ]

    # Assure que les utilisateurs de démonstration sont insérés dans PostgreSQL
    db = SessionLocal()
    try:
        for d in demo_list:
            u = db.query(User).filter(User.email == d["email"]).first()
            if not u:
                pwd = generate_password_hash("demo1234")
                new_u = User(
                    email=d["email"],
                    password_hash=pwd,
                    full_name=d["name"],
                    role="candidat",
                    desired_contract_types=[d["contract"]],
                    target_role=d["role"]
                )
                db.add(new_u)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning(f"Erreur initialisation comptes démo: {e}")
    finally:
        db.close()

    return jsonify({"status": "success", "demo_users": demo_list}), 200


# ------------------------------------------------------------------------------
# 9. Candidats : Insertion du CV (PDF / DOCX / TXT) & Lettres de Motivation (Qwen 2.5)
# ------------------------------------------------------------------------------
def _serialize_candidate(cv: CVUser, preview_chars: int = 600) -> dict:
    raw = cv.raw_markdown or ""
    return {
        "id": cv.id,
        "full_name": cv.full_name,
        "email": cv.email,
        "parcours_academique": cv.parcours_academique,
        "competences": cv.competences or [],
        "cv_text_length": len(raw),
        "cv_preview": raw[:preview_chars],
        "created_at": cv.created_at.isoformat() if cv.created_at else None,
    }


UPLOAD_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


@api_bp.route("/candidates/upload", methods=["POST"])
@rate_limited("RATE_LIMIT_UPLOAD")
def upload_candidate_cv():
    """
    Insère un CV candidat (multipart/form-data) et le stocke dans 'users'.
    Champs : file (PDF/DOCX/TXT/MD, requis), full_name (optionnel), email (optionnel).
    """
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Aucun fichier CV fourni (champ 'file')."}), 400

    content = file.read()
    try:
        check_cv_upload(content, file.filename, UPLOAD_EXTENSIONS)
    except UploadRejected as e:
        return jsonify({"error": str(e)}), e.status

    try:
        try:
            cv_text = extract_cv_text(content, file.filename, use_docling=False)
        except CVParsingError:
            cv_text = extract_cv_text(content, file.filename, use_docling=True)
    except CVParsingError as e:
        return jsonify({"error": str(e)}), 422

    profile = extract_basic_profile(cv_text)
    full_name = (request.form.get("full_name") or "").strip() or profile.full_name
    # Identifiant aléatoire et imprévisible : il donne accès aux lettres de ce CV et permet de l'effacer
    cand_id = f"cand_{secrets.token_hex(12)}"
    raw_email = (request.form.get("email") or "").strip() or profile.email
    email = raw_email.lower() if raw_email else f"{cand_id}@local.jobmatch"

    db = SessionLocal()
    try:
        # Jamais de fusion avec un dossier existant d'après l'e-mail : un CV portant l'adresse d'une autre personne
        # écraserait son dossier et donnerait accès à son identifiant. Chaque dépôt crée un dossier distinct.
        if db.query(CVUser.id).filter(CVUser.email == email).first() is not None:
            email = f"{cand_id}@local.jobmatch"  # colonne unique ; la lettre relit l'e-mail dans le CV
        cv = CVUser(
            id=cand_id,
            full_name=full_name[:255],
            email=email,
            desired_contract_types=[],
            parcours_academique=profile.parcours_academique,
            competences=[],
            raw_markdown=cv_text,
        )
        db.add(cv)
        db.commit()
        db.refresh(cv)

        payload = _serialize_candidate(cv)
        payload["phone"] = profile.phone
        return jsonify(payload), 201
    except Exception as e:
        db.rollback()
        return internal_error(e, "Erreur enregistrement CV")
    finally:
        db.close()


def _serialize_letter(lettre: LettreMotivation) -> dict:
    return {
        "id": lettre.id,
        "cv_id": lettre.cv_user_id,
        "job_id": lettre.offre_id,
        "poste": lettre.poste,
        "company": lettre.company,
        "letter": lettre.contenu,
        "matched_skills": lettre.matched_skills or [],
        "tone": lettre.tone,
        "language": lettre.language,
        "model": lettre.model,
        "created_at": lettre.created_at.isoformat() if lettre.created_at else None,
    }


@api_bp.route("/cover-letters/generate", methods=["POST"])
@rate_limited("RATE_LIMIT_COVER_LETTER")
def generate_cover_letter():
    """
    Génère une lettre de motivation personnalisée via le SLM local Qwen 2.5 (sans Ollama).
    Corps JSON :
      - cv_id (str) ou cv_text (str)
      - job_id (str) ou job (dict) ou job_text (str)
      - tone ('formel' | 'dynamique' | 'concis'), language ('fr' | 'en')
      - extra_instructions (str, optionnel), save (bool, défaut True)
    """
    data = request.get_json(force=True, silent=True) or {}
    cv_id = data.get("cv_id")
    job_id = data.get("job_id")
    tone = data.get("tone", "formel")
    language = data.get("language", "fr")
    save = bool(data.get("save", True))

    if tone not in TONES:
        return jsonify({"error": f"Ton invalide. Valeurs possibles : {list(TONES)}"}), 400
    if language not in LANGUAGES:
        return jsonify({"error": f"Langue invalide. Valeurs possibles : {list(LANGUAGES)}"}), 400

    db = SessionLocal()
    try:
        cv = None
        if cv_id:
            cv = db.query(CVUser).filter(CVUser.id == cv_id).first()
            if not cv:
                return jsonify({"error": "Candidat non trouvé"}), 404
            cv_text = cv.raw_markdown or ""
        else:
            cv_text = (data.get("cv_text") or "").strip()
        if not cv_text:
            return jsonify({"error": "Fournissez 'cv_id' (CV inséré) ou 'cv_text'."}), 400

        offre_texte = None
        if job_id:
            offre = db.query(Offre).filter(Offre.id == job_id).first()
            if offre:
                job = JobContext.from_offre(offre)
            elif isinstance(data.get("job"), dict):
                job = JobContext.from_dict(data["job"])
                offre_texte = job.description or None
                job_id = None
            else:
                return jsonify({"error": "Offre non trouvée"}), 404
        elif isinstance(data.get("job"), dict):
            job = JobContext.from_dict(data["job"])
            offre_texte = job.description or None
        elif data.get("job_text"):
            job = JobContext.from_dict({
                "poste": data.get("poste"),
                "company": data.get("company"),
                "job_text": data["job_text"],
            })
            offre_texte = data["job_text"]
        else:
            return jsonify({"error": "Fournissez 'job_id', 'job' ou 'job_text'."}), 400

        profile = extract_basic_profile(cv_text)
        candidate_name = (data.get("candidate_name") or (cv.full_name if cv else None) or profile.full_name)
        if candidate_name == "Candidat":
            candidate_name = None

        raw_email = (cv.email if cv else None) or profile.email
        if raw_email and raw_email.endswith("@local.jobmatch"):
            raw_email = profile.email

        try:
            result = CoverLetterGenerator().generate(
                cv_text=cv_text,
                job=job,
                candidate_name=candidate_name,
                email=raw_email,
                phone=profile.phone,
                tone=tone,
                language=language,
                extra_instructions=data.get("extra_instructions"),
            )
        except RuntimeError as e:
            logger.exception(f"Erreur génération lettre de motivation ({settings.COVER_LETTER_MODEL_NAME}) : {e}")
            return jsonify({
                "error": "La génération locale de la lettre de motivation a échoué.",
                "model": settings.COVER_LETTER_MODEL_NAME,
            }), 503

        response = result.model_dump()
        response.update({"cv_id": cv.id if cv else None, "job_id": job_id, "poste": job.poste, "company": job.company})

        if save and cv:
            try:
                lettre = LettreMotivation(
                    cv_user_id=cv.id,
                    offre_id=job_id,
                    poste=job.poste[:255],
                    company=job.company[:255],
                    offre_texte=offre_texte,
                    contenu=result.letter,
                    matched_skills=result.matched_skills,
                    tone=result.tone,
                    language=result.language,
                    model=result.model,
                )
                db.add(lettre)
                db.commit()
                response["letter_id"] = lettre.id
            except Exception as db_err:
                db.rollback()
                logger.warning(f"Lettre générée mais non sauvegardée en BDD : {db_err}")

        return jsonify(response), 200
    except Exception as e:
        db.rollback()
        return internal_error(e, "Erreur génération lettre de motivation")
    finally:
        db.close()


@api_bp.route("/candidates/<cv_id>/cover-letters", methods=["GET"])
@require_admin
def list_candidate_cover_letters(cv_id: str):
    """Historique des lettres de motivation générées pour un candidat."""
    db = SessionLocal()
    try:
        lettres = (
            db.query(LettreMotivation)
            .filter(LettreMotivation.cv_user_id == cv_id)
            .order_by(LettreMotivation.created_at.desc())
            .all()
        )
        return jsonify({"cv_id": cv_id, "count": len(lettres), "letters": [_serialize_letter(l) for l in lettres]}), 200
    finally:
        db.close()


@api_bp.route("/cover-letters/<int:letter_id>", methods=["GET"])
@require_admin
def get_cover_letter(letter_id: int):
    """Retourne une lettre de motivation sauvegardée."""
    db = SessionLocal()
    try:
        lettre = db.query(LettreMotivation).filter(LettreMotivation.id == letter_id).first()
        if not lettre:
            return jsonify({"error": "Lettre non trouvée"}), 404
        return jsonify(_serialize_letter(lettre)), 200
    finally:
        db.close()


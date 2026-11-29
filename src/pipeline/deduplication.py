"""
src/pipeline/deduplication.py
Gestion de l'empreinte unique des offres et filtrage des doublons SQL.
"""

import re
import hashlib
import unicodedata
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from src.database.sql_models import Offre


def clean_text_for_hash(text: str) -> str:
    """Nettoie une chaîne pour rendre le hash insensible aux accents, à la casse et aux espaces."""
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", text)
    no_accents = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return re.sub(r"[^a-zA-Z0-9]", "", no_accents).lower()


FINGERPRINT_CHARS = 200  # début de la description pris en compte (assez court pour rester stable d'un jour à l'autre)


def compute_job_hash(company: str, poste: str, location: str, source: str = "", description: str = "") -> str:
    """
    Calcule un identifiant unique déterministe (MD5 sur 12 caractères).
    Format : job_a1b2c3d4e5f6

    Sans `source` ni `description`, on retrouve l'ancien identifiant (entreprise + poste + lieu), ce qui permet de
    reconnaître les offres déjà en base. Avec eux, deux annonces distinctes du même poste, au même endroit et dans la
    même entreprise ne fusionnent plus si elles viennent de sites différents ou ont un texte différent.
    La date n'entre pas dans le hash : HelloWork ne donne que la date de collecte, ce qui recréerait les offres chaque jour.
    """
    norm_company = clean_text_for_hash(company)
    norm_poste = clean_text_for_hash(poste)
    norm_location = clean_text_for_hash(location)

    raw_signature = f"{norm_company}_{norm_poste}_{norm_location}"
    norm_source = clean_text_for_hash(source)
    fingerprint = clean_text_for_hash(description)[:FINGERPRINT_CHARS]
    if norm_source or fingerprint:
        raw_signature += f"_{norm_source}_{fingerprint}"
    md5_digest = hashlib.md5(raw_signature.encode("utf-8")).hexdigest()[:12]
    return f"job_{md5_digest}"


def filter_existing_jobs(
    jobs: List[Dict[str, Any]],
    db: Session
) -> Tuple[List[Dict[str, Any]], int]:
    """
    Filtre les offres déjà présentes dans la table PostgreSQL 'offres'
    en une seule requête groupée (SELECT WHERE id IN (...)).
    """
    if not jobs:
        return [], 0

    # 1. Attribue le hash si non présent. L'ancien hash (entreprise + poste + lieu) est gardé à part : les offres
    #    enregistrées avant le changement de formule gardent leur ancien identifiant en base.
    legacy_ids: Dict[str, str] = {}
    for job in jobs:
        if "id" not in job or not job["id"]:
            company, poste, location = job.get("company", ""), job.get("poste", ""), job.get("location", "")
            job["id"] = compute_job_hash(company, poste, location, job.get("source", ""), job.get("description", ""))
            legacy_ids[job["id"]] = compute_job_hash(company, poste, location)

    # 2. Vérification d'existence groupée dans PostgreSQL (nouveaux et anciens identifiants)
    candidate_ids = [j["id"] for j in jobs] + list(legacy_ids.values())
    existing_records = db.query(Offre.id, Offre.source).filter(Offre.id.in_(candidate_ids)).all()
    existing_ids = {rec[0] for rec in existing_records}
    source_of = {rec[0]: (rec[1] or "").lower() for rec in existing_records}

    # 3. Élimination des doublons. Une offre à l'ancien identifiant ne compte comme doublon que si elle vient du même site.
    new_jobs = []
    seen_in_batch = set()

    for job in jobs:
        jid = job["id"]
        legacy = legacy_ids.get(jid)
        legacy_duplicate = (legacy in existing_ids and source_of[legacy] == str(job.get("source", "")).lower())
        if jid in existing_ids or legacy_duplicate or jid in seen_in_batch:
            continue
        seen_in_batch.add(jid)
        new_jobs.append(job)

    duplicates_count = len(jobs) - len(new_jobs)
    return new_jobs, duplicates_count

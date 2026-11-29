"""
src/retrieval/offer_filters.py
Nettoyage des candidats entre la recherche et le reranker :
  - écarte les alternances et stages quand le candidat n'en cherche pas ;
  - regroupe la même annonce publiée plusieurs fois (une par campus, par agence...).

Les fonctions travaillent sur les candidats du retriever : {"job_id", "document", "metadata", ...}.
"""

import re
import unicodedata
from typing import Any, Dict, List, Set, Tuple

# Un candidat qui n'indique aucun contrat et a au moins cette expérience ne cherche pas d'alternance ni de stage
SENIOR_EXPERIENCE_YEARS = 2

WORK_STUDY_RE = re.compile(r"\b(alternan\w*|apprenti\w*|contrat (?:de )?pro\w*|stagiaire|stage|internship|intern)\b")
WANTED_WORK_STUDY_RE = re.compile(r"alternan|apprenti|stage|intern|contrat pro")
GENDER_MENTION_RE = re.compile(r"\b(?:h\s*/\s*f(?:\s*/\s*x)?|f\s*/\s*h(?:\s*/\s*x)?|m\s*/\s*f|f\s*/\s*m)\b")
DOCUMENT_PREFIX_CHARS = 400  # début de la description : identique d'un campus à l'autre pour une même annonce


def _norm(text: Any) -> str:
    """Minuscules, sans accents ni ponctuation superflue."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9/ ]+", " ", text)).strip()


def is_work_study(metadata: Dict[str, Any]) -> bool:
    """Alternance, apprentissage ou stage d'après l'intitulé et le type de contrat annoncés."""
    return bool(WORK_STUDY_RE.search(_norm(f"{metadata.get('poste', '')} {metadata.get('type_de_contrat', '')}")))


def wants_work_study(profile) -> bool:
    """Le candidat cherche-t-il une alternance ou un stage ? Oui s'il l'a demandé ; s'il n'a choisi aucun contrat,
    seulement quand il est débutant. Un candidat qui demande « CDI » n'en veut pas, quelle que soit son expérience."""
    wanted = [_norm(c) for c in (getattr(profile, "desired_contract_types", None) or [])]
    if wanted:
        return any(WANTED_WORK_STUDY_RE.search(c) for c in wanted)
    return (getattr(profile, "total_experience_years", 0) or 0) < SENIOR_EXPERIENCE_YEARS


def filter_work_study(candidates: List[Dict[str, Any]], profile) -> List[Dict[str, Any]]:
    """Retire les alternances et stages, sauf si le candidat en cherche."""
    if wants_work_study(profile):
        return list(candidates)
    return [c for c in candidates if not is_work_study(c.get("metadata") or {})]


def _title_key(metadata: Dict[str, Any]) -> str:
    title = GENDER_MENTION_RE.sub(" ", _norm(metadata.get("poste")))
    return re.sub(r"\s+", " ", title).strip()


def _company_key(metadata: Dict[str, Any]) -> str:
    """Entreprise sans les mots de lieu : « CBS Paris » et « CBS Tours » (lieux Paris, Tours) deviennent « cbs »."""
    place_words: Set[str] = set(_norm(metadata.get("location")).replace("/", " ").split())
    words = [w for w in _norm(metadata.get("company")).split() if w not in place_words]
    return " ".join(words)


def _dedup_keys(candidate: Dict[str, Any]) -> List[Tuple[str, str]]:
    meta = candidate.get("metadata") or {}
    keys = []
    title, company = _title_key(meta), _company_key(meta)
    if title and company:
        keys.append(("title", f"{title}|{company}"))
    prefix = _norm(candidate.get("document"))[:DOCUMENT_PREFIX_CHARS]
    if len(prefix) >= DOCUMENT_PREFIX_CHARS:  # une description trop courte ne prouve rien
        keys.append(("text", prefix))
    return keys


def group_duplicates(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Garde la première occurrence (la mieux classée) de chaque annonce. Deux offres sont la même annonce si elles
    ont le même intitulé chez la même entreprise (lieux mis à part), ou la même description.
    L'offre gardée reçoit dans ses métadonnées `other_locations` (lieux des copies retirées) et `duplicates_merged`."""
    kept: List[Dict[str, Any]] = []
    owner: Dict[Tuple[str, str], int] = {}  # clé -> position de l'offre gardée
    for cand in candidates:
        keys = _dedup_keys(cand)
        index = next((owner[k] for k in keys if k in owner), None)
        if index is None:
            kept.append({**cand, "metadata": dict(cand.get("metadata") or {})})
            index = len(kept) - 1
        else:
            meta = kept[index]["metadata"]
            location = (cand.get("metadata") or {}).get("location")
            others = meta.setdefault("other_locations", [])
            if location and location != meta.get("location") and location not in others:
                others.append(location)
            meta["duplicates_merged"] = meta.get("duplicates_merged", 0) + 1
        for k in keys:
            owner.setdefault(k, index)
    return kept

"""
src/retrieval/scoring.py
Score final calibré (0 à 100) d'une recommandation et sélection du Top-K après scoring complet.

Méthode en deux temps :
1. Pertinence sémantique = sigmoïde(logit / T) avec T = 1.4 (évite la saturation à 100 % tout en
   préservant des scores lisibles pour un recruteur / candidat).
2. Alignement compétences, expérience et diplôme :
   - 0 compétence en commun alors que l'offre en liste : forte pénalité (x0.62) pour écarter les faux positifs.
   - >= 1 compétence en commun : facteur de couverture progressif (0.84 -> 1.12) qui valorise les
     vrais positifs (multiples compétences techniques exactes en commun).
   - Écart expérience / diplôme : pénalités douces identiques (jusqu'à -40 % / -30 %).
"""

import math
from typing import Any, Dict, List, Optional

TEMPERATURE = 1.4
MAX_EXPERIENCE_PENALTY = 0.40
DIPLOMA_PENALTY_PER_LEVEL = 0.10
MAX_DIPLOMA_PENALTY = 0.30
_EPS = 1e-7


def to_logit(probability: float) -> float:
    """Inverse de la sigmoïde (bornée pour éviter l'infini quand le score vaut 0 ou 1)."""
    p = min(max(float(probability), _EPS), 1.0 - _EPS)
    return math.log(p / (1.0 - p))


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


def relevance(offer: Dict[str, Any]) -> Optional[float]:
    """Pertinence 0 à 1 d'après le logit du reranker, ou None si l'offre n'a pas été reclassée."""
    logit = offer.get("rerank_logit")
    if logit is None:
        score = offer.get("rerank_score")
        if score is None:
            return None
        logit = to_logit(score)
    return sigmoid(float(logit) / TEMPERATURE)


def penalty_factor(
    matched: List[str],
    missing: List[str],
    required_diploma: int,
    candidate_diploma: int,
    required_experience: float,
    candidate_experience: float,
) -> float:
    """Facteur d'alignement global (compétences, expérience, diplôme) appliqué à la pertinence."""
    factor = 1.0
    listed = len(matched) + len(missing)
    if listed > 0:
        if len(matched) == 0:
            # Aucune compétence technique en commun -> forte pénalité anti-faux-positifs
            factor *= 0.62
        else:
            coverage = len(matched) / listed
            # Valorise la couverture réelle + le volume de compétences matchées (plafonné à 1.12)
            skill_factor = min(1.12, 0.84 + (0.26 * coverage) + (0.025 * min(len(matched), 5)))
            factor *= skill_factor
    else:
        # Offre sans compétences listées : léger retrait par rapport aux offres vérifiées
        factor *= 0.86

    if required_experience > 0 and 0 < candidate_experience < required_experience:
        factor *= 1.0 - MAX_EXPERIENCE_PENALTY * (1.0 - candidate_experience / required_experience)
    if required_diploma > 0 and 0 < candidate_diploma < required_diploma:
        factor *= 1.0 - min(
            MAX_DIPLOMA_PENALTY, DIPLOMA_PENALTY_PER_LEVEL * (required_diploma - candidate_diploma)
        )
    return factor


def final_score(
    offer: Dict[str, Any],
    matched: List[str],
    missing: List[str],
    required_diploma: int,
    candidate_diploma: int,
    required_experience: float,
    candidate_experience: float,
) -> int:
    """Score entier de 0 à 98 ; 0 si l'offre n'a pas de score de reranker."""
    base = relevance(offer)
    if base is None:
        return 0
    factor = penalty_factor(
        matched,
        missing,
        required_diploma,
        candidate_diploma,
        required_experience,
        candidate_experience,
    )
    return max(0, min(98, round(100 * base * factor)))


def select_top_by_final_score(
    profile: Any,
    reranked_offers: List[Dict[str, Any]],
    top_k: int = 5,
    cv_text: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Calcule le score final (avec matched_skills / missing_skills / expérience / diplôme)
    sur TOUT le pool reranké, trie par score final décroissant, puis retourne les top_k vrais meilleurs.
    """
    if not reranked_offers or top_k <= 0:
        return []

    from src.retrieval.explainer import compare_skills, job_experience, job_skills

    cand_skills = list(getattr(profile, "competences", []) or [])
    cand_diploma = int(getattr(profile, "parcours_academique", 0) or 0)
    cand_xp = float(getattr(profile, "total_experience_years", 0.0) or 0.0)

    scored = []
    for offer in reranked_offers:
        doc = offer.get("document") or ""
        meta = offer.get("metadata") or {}
        matched, missing = compare_skills(cand_skills, job_skills(doc), cv_text or "")
        req_diploma = int(meta.get("niveau_etude_min") or 0)
        req_xp = job_experience(doc)
        sc = final_score(offer, matched, missing, req_diploma, cand_diploma, req_xp, cand_xp)
        scored.append((sc, len(matched), float(offer.get("rerank_score") or 0.0), offer))

    scored.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    return [t[3] for t in scored[:top_k]]

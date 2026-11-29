"""
src/retrieval/scoring.py
Score final (0 à 100) d'une recommandation.

Problème : le cross-encoder bge-reranker-v2-m3 donne des scores très tranchés. Après la sigmoïde, presque toutes
les bonnes offres sont à 0,99 ou plus, donc 100/100 : le score ne départage plus rien et ne tient pas compte des
écarts réels (10 ans d'expérience demandés pour 5 au CV).

Méthode, en deux temps, sans données annotées :
1. Pertinence = sigmoïde(logit / T). On repart du logit brut et on le divise par une température T > 1, ce qui
   étale les scores : logit 0 -> 50, logit 3 -> 73, logit 7 -> 91, logit 10 -> 97.
2. Pénalités douces, calculées à partir des mêmes faits que ceux donnés au LLM (donc vérifiables) :
   - compétences listées par l'offre que le CV ne mentionne pas : jusqu'à -15 %
   - expérience demandée supérieure à celle du candidat : jusqu'à -40 %
   - diplôme demandé supérieur à celui du candidat : -10 % par niveau d'écart, jusqu'à -30 %
   Un diplôme ou une expérience inconnus (0) ne sont jamais pénalisés.

Les constantes ci-dessous sont un point de départ raisonnable, pas une calibration statistique : quand le jeu de
test annoté existera, la température et les poids se régleront dessus (régression logistique sur le logit).
"""

import math
from typing import Any, Dict, List, Optional

TEMPERATURE = 3.0
MAX_SKILL_PENALTY = 0.15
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


def penalty_factor(matched: List[str], missing: List[str], required_diploma: int, candidate_diploma: int,
                   required_experience: float, candidate_experience: float) -> float:
    """Produit des facteurs (entre 0 et 1) appliqués à la pertinence."""
    factor = 1.0
    listed = len(matched) + len(missing)
    if listed:
        factor *= 1.0 - MAX_SKILL_PENALTY * len(missing) / listed
    if required_experience > 0 and 0 < candidate_experience < required_experience:
        factor *= 1.0 - MAX_EXPERIENCE_PENALTY * (1.0 - candidate_experience / required_experience)
    if required_diploma > 0 and 0 < candidate_diploma < required_diploma:
        factor *= 1.0 - min(MAX_DIPLOMA_PENALTY, DIPLOMA_PENALTY_PER_LEVEL * (required_diploma - candidate_diploma))
    return factor


def final_score(offer: Dict[str, Any], matched: List[str], missing: List[str], required_diploma: int,
                candidate_diploma: int, required_experience: float, candidate_experience: float) -> int:
    """Score entier de 0 à 100 ; 0 si l'offre n'a pas de score de reranker."""
    base = relevance(offer)
    if base is None:
        return 0
    factor = penalty_factor(matched, missing, required_diploma, candidate_diploma,
                            required_experience, candidate_experience)
    return max(0, min(100, round(100 * base * factor)))

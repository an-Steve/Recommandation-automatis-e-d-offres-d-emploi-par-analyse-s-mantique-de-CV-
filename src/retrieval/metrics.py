"""
src/retrieval/metrics.py
Métriques de classement pour l'évaluation hors ligne (scripts/evaluate_ranking.py).

Les jugements sont gradués : 0 = hors sujet, 1 = partiellement pertinent, 2 = pertinent, 3 = idéal.
Une offre non jugée compte comme 0 (convention TREC). Une offre est « pertinente » pour MRR et P@k à partir de 2.
"""

import math
from typing import Dict, List, Sequence

RELEVANT_GRADE = 2


def dcg(grades: Sequence[float]) -> float:
    """DCG à gain exponentiel : somme de (2^g - 1) / log2(rang + 1)."""
    return sum((2 ** g - 1) / math.log2(rank + 1) for rank, g in enumerate(grades, start=1))


def ndcg_at_k(ranked_ids: List[str], judgments: Dict[str, int], k: int = 5) -> float:
    """nDCG@k : DCG du classement obtenu divisé par celui du classement idéal des offres jugées."""
    gains = [judgments.get(job_id, 0) for job_id in ranked_ids[:k]]
    ideal = sorted(judgments.values(), reverse=True)[:k]
    best = dcg(ideal)
    return dcg(gains) / best if best > 0 else 0.0


def reciprocal_rank(ranked_ids: List[str], judgments: Dict[str, int], threshold: int = RELEVANT_GRADE) -> float:
    """1 / rang de la première offre pertinente (0 si aucune)."""
    for rank, job_id in enumerate(ranked_ids, start=1):
        if judgments.get(job_id, 0) >= threshold:
            return 1.0 / rank
    return 0.0


def precision_at_k(ranked_ids: List[str], judgments: Dict[str, int], k: int = 5,
                   threshold: int = RELEVANT_GRADE) -> float:
    """Part des k premières offres jugées pertinentes."""
    top = ranked_ids[:k]
    return sum(judgments.get(job_id, 0) >= threshold for job_id in top) / k if k else 0.0


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0

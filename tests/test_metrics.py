"""
tests/test_metrics.py
Métriques de classement de l'évaluation hors ligne.
"""

import pytest

from src.retrieval.metrics import dcg, mean, ndcg_at_k, precision_at_k, reciprocal_rank

JUDGED = {"a": 3, "b": 2, "c": 0, "d": 1}


def test_ideal_ranking_has_ndcg_one():
    assert ndcg_at_k(["a", "b", "d", "c"], JUDGED, k=4) == pytest.approx(1.0)


def test_worse_ranking_has_lower_ndcg_and_unjudged_counts_zero():
    good = ndcg_at_k(["a", "b", "x"], JUDGED, k=3)
    bad = ndcg_at_k(["x", "c", "a"], JUDGED, k=3)
    assert 0 < bad < good <= 1


def test_ndcg_without_relevant_judgments_is_zero():
    assert ndcg_at_k(["a"], {"a": 0}, k=5) == 0.0


def test_dcg_uses_exponential_gain_and_log_discount():
    assert dcg([3, 0, 1]) == pytest.approx(7 + 0 + 1 / 2)


def test_reciprocal_rank_uses_grade_threshold():
    assert reciprocal_rank(["d", "c", "b"], JUDGED) == pytest.approx(1 / 3)   # « d » (1) n'est pas pertinent
    assert reciprocal_rank(["c", "d"], JUDGED) == 0.0


def test_precision_at_k():
    assert precision_at_k(["a", "c", "b", "x", "d"], JUDGED, k=5) == pytest.approx(2 / 5)


def test_mean_of_empty_is_zero():
    assert mean([]) == 0.0 and mean([1, 2]) == 1.5

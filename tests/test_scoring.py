"""
tests/test_scoring.py
Tests unitaires du score final calibré (logit étalé + pénalités fondées sur les faits).
Lancer : python -m pytest tests/test_scoring.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import math

import pytest

from src.retrieval.scoring import TEMPERATURE, final_score, penalty_factor, relevance, sigmoid, to_logit

NO_FACTS = dict(matched=["A"], missing=[], required_diploma=0, candidate_diploma=0,
                required_experience=0, candidate_experience=0)


def score(rerank_score=None, logit=None, **facts):
    offer = {}
    if rerank_score is not None:
        offer["rerank_score"] = rerank_score
    if logit is not None:
        offer["rerank_logit"] = logit
    return final_score(offer, **{**NO_FACTS, **facts})


def test_logit_roundtrip_and_bounds():
    assert to_logit(0.5) == 0
    assert sigmoid(to_logit(0.8)) == pytest.approx(0.8)
    assert to_logit(1.0) < 20 and to_logit(0.0) > -20  # pas d'infini


def test_saturated_reranker_scores_are_spread_out():
    # la température T étale les logits élevés : la pertinence reste croissante et n'atteint jamais 1
    rel = [relevance({"rerank_logit": x}) for x in (5, 7, 9, 12)]
    assert rel == sorted(rel) and len(set(rel)) == 4 and max(rel) < 1
    scores = [score(logit=x, matched=[], missing=[]) for x in (2, 3, 4, 5)]
    assert scores == sorted(scores) and len(set(scores)) == 4 and max(scores) <= 98


def test_known_values_without_penalties():
    assert relevance({"rerank_logit": 0}) == 0.5
    assert relevance({"rerank_logit": TEMPERATURE * math.log(3)}) == pytest.approx(0.75)
    # offre sans compétences listées : léger retrait fixe (x0.86)
    assert score(logit=0, matched=[], missing=[]) == round(100 * 0.5 * 0.86)


def test_logit_is_preferred_over_rounded_score_and_score_is_fallback():
    assert score(rerank_score=0.99, logit=0) == score(logit=0)
    assert score(rerank_score=0.5) == score(logit=0)


def test_no_rerank_score_gives_zero():
    assert score() == 0 and relevance({}) is None


def test_missing_skills_penalty_is_bounded():
    full = score(logit=2, matched=["A", "B"], missing=[])
    half = score(logit=2, matched=["A"], missing=["B"])
    none = score(logit=2, matched=[], missing=["A", "B"])
    assert full > half > none
    assert none >= round(full * 0.55)  # aucune compétence commune : forte pénalité (x0.62), mais bornée


def test_experience_gap_lowers_score_and_unknown_is_not_penalised():
    base = score(logit=6)
    assert score(logit=6, required_experience=10, candidate_experience=5) < base
    assert score(logit=6, required_experience=10, candidate_experience=0) == base   # expérience inconnue
    assert score(logit=6, required_experience=2, candidate_experience=5) == base    # candidat au-dessus


def test_diploma_gap_lowers_score_and_unknown_is_not_penalised():
    base = score(logit=2)
    one = score(logit=2, required_diploma=5, candidate_diploma=4)
    two = score(logit=2, required_diploma=5, candidate_diploma=3)
    assert base > one > two
    assert score(logit=2, required_diploma=5, candidate_diploma=0) == base          # niveau inconnu
    assert score(logit=2, required_diploma=3, candidate_diploma=5) == base


def test_penalties_are_multiplicative_and_never_negative():
    factor = penalty_factor([], ["A", "B"], 8, 2, 20, 0.5)
    assert 0 < factor < 0.6
    assert score(logit=-20, matched=[], missing=["A"], required_experience=30, candidate_experience=1) >= 0


def test_thales_case_strong_match_but_double_experience_requirement_no_longer_scores_100():
    # cas réel : reranker saturé, 10 ans demandés pour 5 au CV -> l'offre ne peut plus atteindre le plafond
    no_gap = score(rerank_score=0.999, matched=["Python"], missing=[])
    gap = score(rerank_score=0.999, matched=["Python"], missing=[], required_experience=10, candidate_experience=5)
    assert no_gap == 98 and gap < 90 and no_gap - gap >= 8

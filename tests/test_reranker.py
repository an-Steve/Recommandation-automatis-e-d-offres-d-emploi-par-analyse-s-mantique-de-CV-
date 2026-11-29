"""
tests/test_reranker.py
Tests unitaires du reranker (faux cross-encoder : le modèle de 2 Go n'est jamais chargé).
Lancer : python -m pytest tests/test_reranker.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.reranker import Reranker, build_rerank_query


class FakeModel:
    def __init__(self, scores):
        self.scores, self.pairs = scores, None

    def predict(self, pairs):
        self.pairs = list(pairs)
        return self.scores


PROFILE = CandidateProfile(
    target_role="Data Scientist", competences=["Python", "SQL"], parcours_academique=5,
    total_experience_years=2, location="Paris", spoken_languages=["Anglais"], soft_skills=["rigueur"],
)


def candidates(n=3):
    return [{"job_id": str(i), "document": f"doc {i}", "rrf_score": 0.1} for i in range(n)]


def test_query_contains_full_profile():
    q = build_rerank_query(PROFILE)
    for part in ("Data Scientist", "Python, SQL", "Bac+5", "2 an(s)", "Paris", "Anglais", "rigueur"):
        assert part in q
    assert "[INTITULÉ" not in q  # pas le gabarit des offres


def test_query_handles_empty_profile():
    q = build_rerank_query(CandidateProfile())
    assert "non précis" in q and "Localisation" not in q and "Langues" not in q


def test_rerank_sorts_by_score_and_truncates():
    model = FakeModel([0.2, 0.9, 0.5])
    out = Reranker(model=model).rerank(PROFILE, candidates(), top_k=2)
    assert [c["job_id"] for c in out] == ["1", "2"]
    assert [c["rerank_score"] for c in out] == [0.9, 0.5]


def test_rerank_pairs_use_query_and_document():
    model = FakeModel([0.1, 0.2, 0.3])
    Reranker(model=model).rerank(PROFILE, candidates())
    assert model.pairs[0] == (build_rerank_query(PROFILE), "doc 0")
    assert len(model.pairs) == 3


def test_rerank_keeps_retriever_scores_and_does_not_mutate_input():
    cands = candidates()
    out = Reranker(model=FakeModel([0.1, 0.2, 0.3])).rerank(PROFILE, cands)
    assert out[0]["rrf_score"] == 0.1
    assert all("rerank_score" not in c for c in cands)


def test_rerank_score_is_rounded_float():
    out = Reranker(model=FakeModel([0.123456789, 0.1, 0.2])).rerank(PROFILE, candidates(), top_k=1)
    assert out[0]["rerank_score"] == 0.2
    out = Reranker(model=FakeModel([0.123456789])).rerank(PROFILE, candidates(1))
    assert out[0]["rerank_score"] == 0.1235


def test_rerank_guards():
    model = FakeModel([])
    r = Reranker(model=model)
    assert r.rerank(PROFILE, []) == []
    assert r.rerank(PROFILE, candidates(), top_k=0) == []
    assert model.pairs is None  # le modèle n'est pas appelé


def test_rerank_missing_document_does_not_crash():
    out = Reranker(model=FakeModel([0.5])).rerank(PROFILE, [{"job_id": "x"}])
    assert out[0]["job_id"] == "x"

"""
tests/test_recommender.py
Tests unitaires du pipeline CV -> recommandations (les 5 composants sont remplacés par de faux objets).
Lancer : python -m pytest tests/test_recommender.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.recommender import (
    FILTERED_RETRIEVAL_TOP_K, RETRIEVAL_TOP_K, RecommendationPipeline, UnreadableCVError,
)

LONG_MD = "# Ana\n" + "contenu du cv " * 10


class FakeParser:
    def __init__(self, markdown=LONG_MD):
        self.markdown = markdown

    def parse(self, path):
        return self.markdown


class FakeExtractor:
    def extract(self, markdown):
        # comme le vrai : desired_contract_types est toujours vidé par extract()
        return CandidateProfile(full_name="Ana", competences=["Python"], desired_contract_types=[])


class FakeRetriever:
    def __init__(self):
        self.profile, self.top_k = None, None

    def search(self, profile, top_k):
        self.profile, self.top_k = profile, top_k
        return [
            {"job_id": "j1", "metadata": {"poste": "Dev", "company": "A", "type_de_contrat": "CDI", "source": "wttj",
                                          "location": "Paris, Île-de-France, France"}},
            {"job_id": "j2", "metadata": {"poste": "Data", "company": "B", "type_de_contrat": "Stage", "source": "indeed",
                                          "location": "Lyon, France"}},
        ]


class FakeReranker:
    def __init__(self):
        self.top_k = None

    def rerank(self, profile, candidates, top_k):
        self.top_k = top_k
        return candidates[:top_k]


class FakeExplainer:
    def __init__(self):
        self.cv_text = None

    def explain_all(self, profile, offers, cv_text):
        self.cv_text = cv_text
        return [{"offre_id": o["job_id"], "final_score": 50} for o in offers]


def make(parser=None):
    parts = dict(parser=parser or FakeParser(), extractor=FakeExtractor(), retriever=FakeRetriever(),
                 reranker=FakeReranker(), explainer=FakeExplainer())
    return RecommendationPipeline(**parts), parts


def test_run_chains_all_steps_and_merges_metadata():
    pipeline, parts = make()
    result = pipeline.run("cv.pdf", top_k=2)
    assert result.markdown == LONG_MD and result.profile.full_name == "Ana"
    assert [o["evaluation"]["offre_id"] for o in result.offers] == ["j1", "j2"]
    assert [o["metadata"]["poste"] for o in result.offers] == ["Dev", "Data"]


def test_contract_choice_is_applied_after_extraction_and_cleaned():
    pipeline, parts = make()
    result = pipeline.run("cv.pdf", [" CDI ", "", "Stage"])
    assert result.profile.desired_contract_types == ["CDI", "Stage"]
    # Chroma ne filtre pas le contrat (égalité exacte) : la recherche est large, le filtre se fait ensuite
    assert parts["retriever"].profile.desired_contract_types == []


def test_no_contract_means_empty_list():
    pipeline, _ = make()
    assert pipeline.run("cv.pdf").profile.desired_contract_types == []


def test_top_k_and_candidate_pool_sizes():
    pipeline, parts = make()
    pipeline.run("cv.pdf", top_k=1)
    assert parts["retriever"].top_k == RETRIEVAL_TOP_K and parts["reranker"].top_k == 1


def test_wider_search_when_a_filter_is_active():
    pipeline, parts = make()
    pipeline.run("cv.pdf", sources=["wttj"])
    assert parts["retriever"].top_k == FILTERED_RETRIEVAL_TOP_K


def ids(result):
    return [o["evaluation"]["offre_id"] for o in result.offers]


def test_multi_contract_choice_keeps_matching_offers():
    pipeline, _ = make()
    assert ids(pipeline.run("cv.pdf", ["CDI", "Stage"])) == ["j1", "j2"]
    assert ids(pipeline.run("cv.pdf", ["CDI"])) == ["j1"]


def test_source_filter_is_multi_choice():
    pipeline, _ = make()
    assert ids(pipeline.run("cv.pdf", sources=["indeed"])) == ["j2"]
    assert ids(pipeline.run("cv.pdf", sources=["indeed", "wttj"])) == ["j1", "j2"]


def test_region_filter_is_multi_choice_and_france_accepts_everything_in_france():
    pipeline, _ = make()
    assert ids(pipeline.run("cv.pdf", regions=["ile-de-france"])) == ["j1"]
    assert ids(pipeline.run("cv.pdf", regions=["ile-de-france", "auvergne-rhone-alpes"])) == ["j1", "j2"]
    assert ids(pipeline.run("cv.pdf", regions=["france"])) == ["j1", "j2"]


def test_filters_are_combined_and_echoed_in_result():
    pipeline, _ = make()
    result = pipeline.run("cv.pdf", ["CDI"], sources=["wttj"], regions=["ile-de-france"])
    assert ids(result) == ["j1"]
    assert result.filters == {"sources": ["wttj"], "contracts": ["CDI"], "regions": ["ile-de-france"]}


def test_no_match_returns_no_offers_without_calling_reranker_or_explainer():
    pipeline, parts = make()
    result = pipeline.run("cv.pdf", sources=["linkedin"])
    assert result.offers == [] and parts["reranker"].top_k is None and parts["explainer"].cv_text is None


def test_work_study_and_duplicates_are_removed_before_reranking():
    class MixedRetriever(FakeRetriever):
        def search(self, profile, top_k):
            meta = lambda poste, company, loc: {"poste": poste, "company": company, "location": loc, "type_de_contrat": "CDI"}
            return [
                {"job_id": "alt", "metadata": meta("Alternant Marketing", "CBS Paris", "Paris")},
                {"job_id": "r1", "metadata": meta("Responsable Marketing", "Efrei", "Villejuif")},
                {"job_id": "r2", "metadata": meta("Responsable Marketing", "Efrei", "Lyon")},
                {"job_id": "ds", "metadata": meta("Data Scientist", "Atos", "Paris")},
            ]

    pipeline, parts = make()
    pipeline.retriever = MixedRetriever()
    result = pipeline.run("cv.pdf", ["CDI"], top_k=10)
    assert [o["evaluation"]["offre_id"] for o in result.offers] == ["r1", "ds"]
    assert result.offers[0]["metadata"]["other_locations"] == ["Lyon"]


def test_explainer_receives_full_cv_text():
    pipeline, parts = make()
    pipeline.run("cv.pdf")
    assert parts["explainer"].cv_text == LONG_MD


def test_unreadable_cv_raises_before_any_llm_call():
    pipeline, parts = make(parser=FakeParser("  "))
    with pytest.raises(UnreadableCVError):
        pipeline.run("scan.pdf")
    assert parts["retriever"].profile is None


def test_unreadable_error_is_a_value_error():
    assert issubclass(UnreadableCVError, ValueError)


def test_offers_are_sorted_by_final_score_with_stable_ties():
    class ScoredExplainer(FakeExplainer):
        def explain_all(self, profile, offers, cv_text):
            scores = {"j1": 60, "j2": 80}
            return [{"offre_id": o["job_id"], "final_score": scores[o["job_id"]]} for o in offers]

    pipeline, parts = make()
    pipeline.explainer = ScoredExplainer()
    assert [o["evaluation"]["offre_id"] for o in pipeline.run("cv.pdf", top_k=2).offers] == ["j2", "j1"]


def test_sort_by_final_score_keeps_reranker_order_on_ties():
    from src.retrieval.recommender import sort_by_final_score
    offers = [{"evaluation": {"offre_id": i, "final_score": s}} for i, s in [("a", 70), ("b", 70), ("c", 90)]]
    assert [o["evaluation"]["offre_id"] for o in sort_by_final_score(offers)] == ["c", "a", "b"]

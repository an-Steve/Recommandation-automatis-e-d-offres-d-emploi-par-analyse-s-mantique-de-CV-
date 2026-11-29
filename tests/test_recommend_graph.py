"""
tests/test_recommend_graph.py
Tests unitaires du graphe LangGraph (composants remplacés par de faux objets, sans Ollama ni modèle).
Lancer : python -m pytest tests/test_recommend_graph.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.agents.recommend_graph import (
    MIN_RESULTS, WIDE_RETRIEVAL_TOP_K, RecommendationGraph, unsupported_skills,
)
from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.explainer import Explainer, Explanation
from src.retrieval.recommender import RecommendationPipeline, UnreadableCVError

LONG_MD = "# Ana\n" + "contenu du cv " * 10


def offer(i, skills="Python, SQL"):
    return {"job_id": f"j{i}", "document": f"[COMPÉTENCES TECHNIQUES CLÉS] : {skills}\n",
            "metadata": {"poste": f"Poste {i}", "company": f"Ent{i}", "type_de_contrat": "CDI", "source": "wttj",
                         "location": "Paris, Île-de-France, France"}}


class FakeParser:
    def __init__(self, markdown=LONG_MD):
        self.markdown = markdown

    def parse(self, path):
        return self.markdown


class FakeExtractor:
    def extract(self, markdown):
        return CandidateProfile(full_name="Ana", competences=["Python"])


class FakeRetriever:
    """Renvoie `small` offres avec la réserve normale, `big` avec la réserve élargie."""

    def __init__(self, small=2, big=8):
        self.small, self.big, self.calls = small, big, []

    def search(self, profile, top_k):
        self.calls.append(top_k)
        n = self.big if top_k == WIDE_RETRIEVAL_TOP_K else self.small
        return [offer(i) for i in range(n)]


class FakeReranker:
    def rerank(self, profile, candidates, top_k):
        return candidates[:top_k]


class ScriptedLLM:
    """Faux client Ollama : renvoie les explications dans l'ordre, la dernière se répète."""

    def __init__(self, *texts):
        self.texts, self.calls = list(texts), 0

    def generate_structured(self, **kwargs):
        text = self.texts[min(self.calls, len(self.texts) - 1)]
        self.calls += 1
        return Explanation(justification=text, conseils="Postulez.")


def make(retriever=None, llm=None, parser=None):
    parts = dict(parser=parser or FakeParser(), extractor=FakeExtractor(), retriever=retriever or FakeRetriever(big=8),
                 reranker=FakeReranker(), explainer=Explainer(client=llm or ScriptedLLM("Bon profil Python.")))
    return RecommendationGraph(RecommendationPipeline(**parts)), parts


def test_run_returns_same_shape_as_pipeline():
    graph, _ = make()
    result = graph.run("cv.pdf", ["CDI"], top_k=3)
    assert result.markdown == LONG_MD and result.profile.desired_contract_types == ["CDI"]
    assert len(result.offers) == 3 and result.offers[0]["metadata"]["poste"] == "Poste 0"
    assert result.filters == {"sources": [], "contracts": ["CDI"], "regions": []}


def test_few_results_trigger_one_wider_search():
    graph, parts = make(FakeRetriever(small=2, big=8))
    result = graph.run("cv.pdf", top_k=5)
    assert parts["retriever"].calls == [parts["retriever"].calls[0], WIDE_RETRIEVAL_TOP_K]
    assert len(result.offers) == 5


def test_enough_results_do_not_widen():
    graph, parts = make(FakeRetriever(small=MIN_RESULTS))
    graph.run("cv.pdf")
    assert len(parts["retriever"].calls) == 1


def test_widening_happens_only_once_and_user_filters_are_kept():
    graph, parts = make(FakeRetriever(small=1, big=1))
    result = graph.run("cv.pdf", sources=["wttj"], regions=["ile-de-france"])
    assert len(parts["retriever"].calls) == 2
    assert result.filters["sources"] == ["wttj"] and result.filters["regions"] == ["ile-de-france"]


def test_no_match_ends_without_rerank_or_explanation():
    llm = ScriptedLLM("x")
    graph, _ = make(llm=llm)
    result = graph.run("cv.pdf", sources=["linkedin"])
    assert result.offers == [] and llm.calls == 0


def test_unreadable_cv_raises():
    graph, parts = make(parser=FakeParser(" "))
    with pytest.raises(UnreadableCVError):
        graph.run("scan.pdf")
    assert parts["retriever"].calls == []


def test_hallucinated_skill_is_regenerated_then_kept_if_clean():
    llm = ScriptedLLM("Maîtrise Kubernetes et Python.", "Bon profil Python.")
    graph, _ = make(FakeRetriever(small=MIN_RESULTS), llm)
    # le vocabulaire contient « Kubernetes » car une autre offre le demande
    graph.pipeline.retriever.search = lambda p, top_k: [offer(0), offer(1, "Kubernetes")] + [offer(i) for i in range(2, 6)]
    row = graph.run("cv.pdf", top_k=1).offers[0]["evaluation"]
    assert "Kubernetes" not in row["justification"] and llm.calls == 2


def test_hallucination_persisting_falls_back_to_deterministic_text():
    llm = ScriptedLLM("Expert Kubernetes.")
    graph, _ = make(llm=llm)
    graph.pipeline.retriever.search = lambda p, top_k: [offer(0), offer(1, "Kubernetes")] + [offer(i) for i in range(2, 6)]
    row = graph.run("cv.pdf", top_k=1).offers[0]["evaluation"]
    assert "Kubernetes" not in row["justification"] and "Python" in row["justification"]


def test_stream_emits_each_node_then_result():
    graph, _ = make()
    events = list(graph.stream("cv.pdf", top_k=2))
    nodes = [e["node"] for e in events]
    assert nodes[:3] == ["parse", "extract", "retrieve"] and "widen" in nodes
    assert nodes[-4:] == ["rerank", "explain", "validate", "done"]
    assert len(events[-1]["result"].offers) == 2


def test_unsupported_skills_uses_whole_words_and_allowed_list():
    vocab = ["Java", "JavaScript", "Python"]
    assert unsupported_skills("Connaît JavaScript", ["Java"], vocab) == ["JavaScript"]
    assert unsupported_skills("Connaît Python", ["python"], vocab) == []


def test_target_role_and_offer_title_are_not_flagged_as_invented_skills():
    vocab = ["Data Scientist", "Machine Learning", "Kubernetes"]
    text = "Ce poste de Data Scientist correspond à votre objectif Machine Learning Engineer, mais Kubernetes manque."
    context = "Machine Learning Engineer Data Scientist F/H Acme"
    assert unsupported_skills(text, [], vocab, context) == ["Kubernetes"]


def test_title_mentions_do_not_trigger_regeneration():
    llm = ScriptedLLM("Excellent poste de Data Scientist pour votre profil Python.")
    graph, _ = make(llm=llm)
    graph.pipeline.retriever.search = lambda p, top_k: [
        {**offer(i, "Python, Data Scientist"), "metadata": {**offer(i)["metadata"], "poste": "Data Scientist H/F"}}
        for i in range(6)]
    result = graph.run("cv.pdf", top_k=1)
    assert llm.calls == 1 and result.notes == []


def test_graph_result_is_sorted_by_final_score():
    class PenalisingExplainer(Explainer):
        def explain_all(self, profile, offers, cv_text):
            scores = {"j0": 60, "j1": 90, "j2": 75}
            return [{"offre_id": o["job_id"], "final_score": scores[o["job_id"]], "justification": "x",
                     "conseils_candidature": "y", "matched_skills": [], "missing_skills": []} for o in offers]

    graph, _ = make(FakeRetriever(small=3, big=3))
    graph.pipeline.explainer = PenalisingExplainer(client=ScriptedLLM("x"))
    result = graph.run("cv.pdf", top_k=3)
    assert [o["evaluation"]["offre_id"] for o in result.offers] == ["j1", "j2", "j0"]

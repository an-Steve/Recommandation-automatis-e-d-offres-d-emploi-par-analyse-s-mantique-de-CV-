"""
tests/test_profile_cache.py
Cache disque des profils candidats, et préchauffage du pipeline.
Lancer : python -m pytest tests/test_profile_cache.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.parsers.profile_cache import CachedProfileExtractor
from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.recommender import RecommendationPipeline


class CountingExtractor:
    model = "m1"

    def __init__(self, profile=None):
        self.calls = 0
        self.profile = profile or CandidateProfile(full_name="Ana", competences=["Python"], target_role="Data")

    def extract(self, markdown):
        self.calls += 1
        return self.profile.model_copy(deep=True)


def test_same_cv_is_extracted_once(tmp_path):
    inner = CountingExtractor()
    cached = CachedProfileExtractor(inner, tmp_path)
    first, second = cached.extract("# CV"), cached.extract("# CV")
    assert inner.calls == 1 and first == second and second.full_name == "Ana"


def test_cache_survives_a_new_instance(tmp_path):
    CachedProfileExtractor(CountingExtractor(), tmp_path).extract("# CV")
    inner = CountingExtractor()
    CachedProfileExtractor(inner, tmp_path).extract("# CV")
    assert inner.calls == 0


def test_different_cv_or_model_is_a_different_entry(tmp_path):
    inner = CountingExtractor()
    CachedProfileExtractor(inner, tmp_path, model_tag="a").extract("# CV 1")
    CachedProfileExtractor(inner, tmp_path, model_tag="a").extract("# CV 2")
    CachedProfileExtractor(inner, tmp_path, model_tag="b").extract("# CV 1")
    assert inner.calls == 3


def test_user_choices_set_after_extraction_do_not_leak_into_the_cache(tmp_path):
    cached = CachedProfileExtractor(CountingExtractor(), tmp_path)
    profile = cached.extract("# CV")
    profile.desired_contract_types = ["CDI"]       # comme le fait le pipeline juste après
    assert cached.extract("# CV").desired_contract_types == []


def test_partial_profile_without_skills_is_not_cached(tmp_path):
    inner = CountingExtractor(CandidateProfile(full_name="Ana"))  # le LLM n'a rien lu
    cached = CachedProfileExtractor(inner, tmp_path)
    cached.extract("# CV")
    cached.extract("# CV")
    assert inner.calls == 2


def test_corrupted_cache_file_is_recomputed(tmp_path):
    inner = CountingExtractor()
    cached = CachedProfileExtractor(inner, tmp_path)
    cached.extract("# CV")
    next(tmp_path.glob("*.json")).write_text("{ pas du json", encoding="utf-8")
    assert cached.extract("# CV").full_name == "Ana" and inner.calls == 2


def test_other_attributes_are_delegated_to_the_extractor(tmp_path):
    assert CachedProfileExtractor(CountingExtractor(), tmp_path).model == "m1"


# ---------- préchauffage ----------

class Boom:
    def __getattr__(self, name):
        raise RuntimeError("indisponible")


class Recorder:
    def __init__(self):
        self.searched = None
        self.model = "ok"

    def _get_converter(self):
        self.converter = True

    def search(self, profile, top_k):
        self.searched = top_k
        return []


def test_warm_up_runs_every_step_and_survives_a_failing_one(monkeypatch):
    rec = Recorder()
    monkeypatch.setattr(RecommendationPipeline, "_warm_llm", staticmethod(lambda: (_ for _ in ()).throw(OSError("pas d'Ollama"))))
    pipeline = RecommendationPipeline(parser=rec, extractor=object(), retriever=rec, reranker=rec, explainer=object())
    pipeline.warm_up()  # ne lève pas, malgré l'échec du LLM
    assert rec.converter and rec.searched == 1


def test_warm_up_continues_after_a_failure_in_an_early_step():
    rec = Recorder()
    pipeline = RecommendationPipeline(parser=Boom(), extractor=object(), retriever=rec, reranker=Boom(), explainer=object())
    pipeline.warm_up()
    assert rec.searched == 1

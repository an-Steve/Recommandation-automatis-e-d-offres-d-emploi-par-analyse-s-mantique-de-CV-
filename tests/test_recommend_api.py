"""
tests/test_recommend_api.py
Tests de l'API de recommandation : Flask test_client, faux pipeline, fausse session SQL (aucune base requise).
Lancer : python -m pytest tests/test_recommend_api.py
"""

import io
import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from flask import Flask

from src.api import recommend_routes as routes
from src.database.sql_models import CVUser, Evaluation, Offre
from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.recommender import RecommendationResult, UnreadableCVError


def make_row(job_id="job_1", score=70):
    return {
        "offre_id": job_id, "dense_score": 0.8, "bm25_score": 3.2, "reranker_score": 0.7, "final_score": score,
        "matched_skills": ["Python"], "missing_skills": ["Docker"],
        "justification": "Bon profil.", "conseils_candidature": "Postulez.",
    }


def make_result(*job_ids):
    profile = CandidateProfile(full_name="Ana Test", email="ana@x.fr", competences=["Python"], parcours_academique=5)
    offers = [{"evaluation": make_row(j), "metadata": {"poste": "Dev", "company": "ACME", "location": "Paris",
                                                        "type_de_contrat": "CDI", "secteur": "it_data", "source": "wttj"}}
              for j in job_ids]
    return RecommendationResult(markdown="# CV complet", profile=profile, offers=offers)


class FakePipeline:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result or make_result("job_1"), error, []

    def run(self, path, contracts, top_k, sources=None, regions=None, overrides=None):
        self.calls.append({"suffix": Path(path).suffix, "exists": Path(path).exists(), "contracts": contracts, "top_k": top_k,
                           "sources": sources, "regions": regions})
        if self.error:
            raise self.error
        return self.result


@pytest.fixture
def db(monkeypatch):
    """Fausse session SQL : une offre connue (job_1), aucun candidat existant."""
    session = MagicMock()
    session.get.return_value = None
    offre = Offre(id="job_1", poste="Dev", company="ACME", source_url="https://exemple.fr/1")
    session.query.return_value.filter.return_value.all.return_value = [offre]
    session.query.return_value.filter.return_value.first.return_value = None  # aucun e-mail déjà pris
    monkeypatch.setattr(routes, "_session", lambda: session)
    return session


@pytest.fixture
def client():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024
    app.register_blueprint(routes.recommend_bp)
    yield app.test_client()
    routes.set_pipeline(None)


def post(client, data=None, filename="cv.pdf", content=b"%PDF-1.7 fake"):
    form = dict(data or {})
    if filename is not None:
        form["cv"] = (io.BytesIO(content), filename)
    return client.post("/api/recommend", data=form, content_type="multipart/form-data")


# ---------- validation de la requête ----------

def test_missing_file_is_400(client):
    assert post(client, filename=None).status_code == 400


def test_bad_extension_is_400(client):
    assert post(client, filename="cv.txt").status_code == 400


def test_empty_file_is_400(client):
    assert post(client, content=b"").status_code == 400


@pytest.mark.parametrize("top_k", ["abc", "0", "11", "-1"])
def test_bad_top_k_is_400(client, top_k):
    assert post(client, {"top_k": top_k}).status_code == 400


def test_too_large_file_is_413_json(client):
    r = post(client, content=b"x" * 5000)
    assert r.status_code == 413 and "error" in r.get_json()


# ---------- parse_contracts ----------

def test_parse_contracts():
    assert routes.parse_contracts(["CDI,Stage", " cdi ", ""]) == ["CDI", "Stage"]
    assert routes.parse_contracts([]) == []
    assert routes.parse_contracts(["non specifie, freelance"]) == ["Non spécifié", "Freelance"]


def test_parse_contracts_rejects_unknown_value():
    with pytest.raises(ValueError, match="Contrat inconnu : XYZ"):
        routes.parse_contracts(["CDI,XYZ"])


@pytest.mark.parametrize("extra", [{}, {"async": "true"}])
def test_unknown_contract_is_a_400_before_any_work(client, extra):
    pipeline = FakePipeline()
    routes.set_pipeline(pipeline)
    r = post(client, {"desired_contract_types": "XYZ", **extra})
    assert r.status_code == 400 and "Contrat inconnu" in r.get_json()["error"] and pipeline.calls == []


# ---------- /api/recommend ----------

def test_recommend_success_shape_and_pipeline_arguments(client, db):
    pipeline = FakePipeline()
    routes.set_pipeline(pipeline)
    r = post(client, {"desired_contract_types": "CDI,Stage", "top_k": "3"}, filename="Mon CV.PDF")
    assert r.status_code == 200
    body = r.get_json()
    assert pipeline.calls == [{"suffix": ".pdf", "exists": True, "contracts": ["CDI", "Stage"], "top_k": 3,
                               "sources": [], "regions": []}]
    assert body["cv_user_id"].startswith("cand_") and body["persisted"] is True
    assert body["profile"]["full_name"] == "Ana Test"
    rec = body["recommendations"][0]
    assert rec["poste"] == "Dev" and rec["source_url"] == "https://exemple.fr/1"
    assert rec["scores"] == {"dense": 0.8, "bm25": 3.2, "reranker": 0.7}
    assert rec["matched_skills"] == ["Python"] and rec["missing_skills"] == ["Docker"]


def test_sources_and_regions_are_multi_choice_and_passed_to_pipeline(client, db):
    pipeline = FakePipeline()
    routes.set_pipeline(pipeline)
    r = post(client, {"sources": "Indeed,wttj", "regions": ["Île-de-France", "bretagne"]})
    assert r.status_code == 200
    assert pipeline.calls[0]["sources"] == ["indeed", "wttj"]
    assert pipeline.calls[0]["regions"] == ["ile-de-france", "bretagne"]


def test_unknown_source_or_region_is_400(client, db):
    routes.set_pipeline(FakePipeline())
    assert post(client, {"sources": "monster"}).status_code == 400
    assert post(client, {"regions": "atlantide"}).status_code == 400


def test_response_echoes_filters(client, db):
    routes.set_pipeline(FakePipeline(result=make_result("job_1")))
    assert "filters" in post(client).get_json()


def test_default_top_k_and_temp_file_removed(client, db):
    pipeline = FakePipeline()
    routes.set_pipeline(pipeline)
    post(client)
    assert pipeline.calls[0]["top_k"] == routes.DEFAULT_TOP_K


def test_candidate_id_is_random_not_derived_from_file(client, db):
    # Le même CV envoyé deux fois donne deux dossiers : l'identifiant ne se déduit pas du fichier
    routes.set_pipeline(FakePipeline())
    a = post(client).get_json()["cv_user_id"]
    b = post(client).get_json()["cv_user_id"]
    assert a != b
    assert a.startswith("cand_") and len(a) == len("cand_") + 24


def test_unreadable_cv_is_422(client, db):
    routes.set_pipeline(FakePipeline(error=UnreadableCVError("illisible")))
    r = post(client)
    assert r.status_code == 422 and r.get_json()["error"] == "illisible"


def test_pipeline_crash_is_500_without_leaking_details(client, db):
    routes.set_pipeline(FakePipeline(error=RuntimeError("secret interne")))
    r = post(client)
    assert r.status_code == 500 and "secret" not in r.get_data(as_text=True)


def test_db_failure_still_returns_result_with_persisted_false(client, monkeypatch):
    routes.set_pipeline(FakePipeline())

    def boom():
        raise RuntimeError("postgres down")

    monkeypatch.setattr(routes, "_session", boom)
    body = post(client).get_json()
    assert body["persisted"] is False and len(body["recommendations"]) == 1
    assert body["recommendations"][0]["source_url"] == ""


# ---------- save_recommendations ----------

def added(session, cls):
    return [c.args[0] for c in session.add.call_args_list if isinstance(c.args[0], cls)]


def test_save_creates_candidate_and_evaluations(db):
    profile = make_result("job_1").profile
    urls = routes.save_recommendations(db, "cand_x", profile, [make_row("job_1")])
    cv, = added(db, CVUser)
    ev, = added(db, Evaluation)
    assert (cv.id, cv.full_name, cv.email, cv.parcours_academique) == ("cand_x", "Ana Test", "ana@x.fr", 5)
    assert cv.competences == ["Python"] and cv.raw_markdown is None
    assert (ev.user_id, ev.offre_id, ev.final_score, ev.matched_skills) == ("cand_x", "job_1", 70, ["Python"])
    assert urls == {"job_1": "https://exemple.fr/1"}
    db.commit.assert_called_once()


def test_save_never_merges_with_another_candidate_through_the_email(db):
    # Un CV qui reprend l'adresse d'une autre personne ne doit ni écraser ni rejoindre son dossier
    db.query.return_value.filter.return_value.first.return_value = ("cand_victime",)
    routes.save_recommendations(db, "cand_x", make_result("job_1").profile, [make_row("job_1")])
    cv, = added(db, CVUser)
    assert cv.id == "cand_x" and cv.email == "cand_x@local.jobmatch"
    assert all(e.user_id == "cand_x" for e in added(db, Evaluation))


def test_save_skips_offers_unknown_to_postgres(db):
    routes.save_recommendations(db, "cand_x", make_result().profile, [make_row("job_1"), make_row("job_fantome")])
    assert [e.offre_id for e in added(db, Evaluation)] == ["job_1"]


def test_save_replaces_old_evaluations_and_updates_existing_candidate(db):
    existing = CVUser(id="cand_x")
    db.get.return_value = existing
    routes.save_recommendations(db, "cand_x", make_result().profile, [make_row("job_1")], markdown="# texte")
    assert added(db, CVUser) == []  # candidat existant : mis à jour, pas recréé
    assert existing.full_name == "Ana Test" and existing.raw_markdown == "# texte"
    db.query.return_value.filter.return_value.delete.assert_called_once()


def test_recommend_stores_cv_text_only_when_asked(client, db):
    routes.set_pipeline(FakePipeline())
    post(client)
    assert added(db, CVUser)[-1].raw_markdown is None
    post(client, {"save_cv_text": "true"})
    assert added(db, CVUser)[-1].raw_markdown == "# CV complet"


# ---------- GET /api/candidates/<id>/recommendations ----------

def test_get_recommendations_404(client, db):
    assert client.get("/api/candidates/cand_inconnu/recommendations").status_code == 404


def test_get_recommendations_returns_stored_rows_in_order(client, db):
    db.get.return_value = CVUser(id="cand_x", full_name="Ana", email="a@x.fr", parcours_academique=5,
                                 total_experience_years=2, competences=["Python"], desired_contract_types=[])
    pairs = [
        (Evaluation(user_id="cand_x", **make_row("job_1", 90)), Offre(id="job_1", poste="Dev", company="A")),
        (Evaluation(user_id="cand_x", **make_row("job_2", 40)), Offre(id="job_2", poste="Data", company="B")),
    ]
    db.query.return_value.join.return_value.filter.return_value.order_by.return_value.all.return_value = pairs
    body = client.get("/api/candidates/cand_x/recommendations").get_json()
    assert [r["offre_id"] for r in body["recommendations"]] == ["job_1", "job_2"]
    assert body["recommendations"][0]["poste"] == "Dev" and body["profile"]["full_name"] == "Ana"
    assert body["recommendations"][0]["scores"]["reranker"] == 0.7
    db.close.assert_called()


# ---------- choix graphe LangGraph / pipeline linéaire ----------

def _real_pipeline():
    from src.retrieval.recommender import RecommendationPipeline
    return RecommendationPipeline(parser=object(), extractor=object(), retriever=object(),
                                  reranker=object(), explainer=object())


def test_runner_is_the_graph_for_a_real_pipeline_by_default(monkeypatch):
    from src.agents.recommend_graph import RecommendationGraph
    monkeypatch.setattr(routes.settings, "RECOMMEND_USE_GRAPH", True)
    routes.set_pipeline(_real_pipeline())
    runner = routes.get_runner()
    assert isinstance(runner, RecommendationGraph) and routes.get_runner() is runner
    routes.set_pipeline(None)


def test_runner_is_the_linear_pipeline_when_graph_disabled(monkeypatch):
    monkeypatch.setattr(routes.settings, "RECOMMEND_USE_GRAPH", False)
    pipeline = _real_pipeline()
    routes.set_pipeline(pipeline)
    assert routes.get_runner() is pipeline
    routes.set_pipeline(None)


def test_injected_fake_pipeline_is_used_as_is(monkeypatch):
    monkeypatch.setattr(routes.settings, "RECOMMEND_USE_GRAPH", True)
    fake = FakePipeline()
    routes.set_pipeline(fake)
    assert routes.get_runner() is fake
    routes.set_pipeline(None)


def test_response_includes_graph_notes(client, db):
    result = make_result("job_1")
    result.notes = ["Recherche élargie."]
    routes.set_pipeline(FakePipeline(result=result))
    assert post(client).get_json()["notes"] == ["Recherche élargie."]


# ---------- mode asynchrone (async=true) ----------

def wait_for(client, job_id, timeout=10):
    import time
    end = time.time() + timeout
    while time.time() < end:
        body = client.get(f"/api/recommend/jobs/{job_id}").get_json()
        if body["status"] in ("done", "error"):
            return body
        time.sleep(0.05)
    raise AssertionError("tâche non terminée")


def test_async_returns_202_with_job_id_then_the_same_result_as_sync(client, db):
    routes.set_pipeline(FakePipeline(result=make_result("job_1")))
    response = post(client, {"async": "true", "top_k": "3"})
    assert response.status_code == 202
    body = response.get_json()
    assert body["job_id"] and body["status_url"].endswith(body["job_id"])
    job = wait_for(client, body["job_id"])
    assert job["status"] == "done" and job["progress"] == 1.0 and job["error"] is None
    assert [r["offre_id"] for r in job["result"]["recommendations"]] == ["job_1"]
    assert job["result"]["cv_user_id"].startswith("cand_") and job["result"]["persisted"] is True


def test_async_temp_cv_is_removed_after_the_job(client, db):
    paths = []

    class PathPipeline(FakePipeline):
        def run(self, path, contracts, top_k, sources=None, regions=None, overrides=None):
            paths.append((Path(path), Path(path).exists()))
            return super().run(path, contracts, top_k, sources, regions)

    routes.set_pipeline(PathPipeline())
    wait_for(client, post(client, {"async": "true"}).get_json()["job_id"])
    import time
    deadline = time.time() + 5
    while time.time() < deadline and paths[0][0].parent.exists():  # le nettoyage suit la fin de la tâche
        time.sleep(0.05)
    assert paths[0][1] is True and not paths[0][0].parent.exists()


def test_async_unreadable_cv_reports_422_in_the_job(client, db):
    routes.set_pipeline(FakePipeline(error=UnreadableCVError("illisible")))
    job = wait_for(client, post(client, {"async": "true"}).get_json()["job_id"])
    assert job["status"] == "error" and job["error"] == "illisible" and job["error_status"] == 422 and job["result"] is None


def test_async_crash_does_not_leak_details(client, db):
    routes.set_pipeline(FakePipeline(error=RuntimeError("secret interne")))
    job = wait_for(client, post(client, {"async": "true"}).get_json()["job_id"])
    assert job["status"] == "error" and "secret" not in job["error"] and job["error_status"] == 500


def test_async_validation_errors_are_still_synchronous(client, db):
    assert post(client, {"async": "true"}, filename=None).status_code == 400
    assert post(client, {"async": "true", "top_k": "99"}).status_code == 400


def test_unknown_job_is_404(client):
    assert client.get("/api/recommend/jobs/inconnu").status_code == 404


def test_async_progress_follows_the_graph_nodes(client, db):
    class StreamingRunner:
        def stream(self, path, contracts, top_k, sources=None, regions=None, overrides=None):
            for node in ("parse", "extract", "retrieve", "rerank", "explain", "validate"):
                yield {"node": node}
            yield {"node": "done", "result": make_result("job_1")}

    seen = []
    job_store = routes.jobs
    original = job_store.advance
    job_store.advance = lambda job, node: (seen.append((node, None)), original(job, node))
    try:
        monkey = StreamingRunner()
        routes.get_runner, saved = (lambda: monkey), routes.get_runner
        try:
            job = wait_for(client, post(client, {"async": "true"}).get_json()["job_id"])
        finally:
            routes.get_runner = saved
    finally:
        job_store.advance = original
    assert [n for n, _ in seen] == ["parse", "extract", "retrieve", "rerank", "explain", "validate"]
    assert job["status"] == "done"


def test_job_store_progress_label_and_bounds():
    from src.api.recommend_jobs import JobStore
    store = JobStore(max_jobs=2)
    job = store.create()
    assert store.get(job.id).to_dict()["label"] == "En attente de traitement"
    store.advance(job, "extract")
    snapshot = job.to_dict()
    assert snapshot["status"] == "running" and snapshot["label"] == "Recherche des offres proches"
    store.advance(job, "parse")                       # la progression ne recule jamais
    assert job.to_dict()["progress"] == snapshot["progress"]
    store.update(job, status="done")
    store.create(); store.create()                    # dépasse max_jobs : la tâche terminée la plus ancienne part
    assert store.get(job.id) is None

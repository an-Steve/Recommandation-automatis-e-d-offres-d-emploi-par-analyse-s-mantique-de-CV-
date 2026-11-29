"""
tests/test_explainer.py
Tests unitaires de l'agent d'explicabilité (LLM remplacé par un faux client).
Lancer : python -m pytest tests/test_explainer.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.explainer import Explainer, Explanation, compare_skills, job_experience, job_skills

EVALUATION_COLUMNS = {
    "offre_id", "dense_score", "bm25_score", "reranker_score", "final_score",
    "matched_skills", "missing_skills", "justification", "conseils_candidature",
}


def make_doc(skills="Python, Docker", diploma="Bac+5", exp="2.0 an(s)"):
    return (
        "[INTITULÉ DU POSTE] : Dev\n"
        f"[COMPÉTENCES TECHNIQUES CLÉS] : {skills}\n"
        f"[NIVEAU D'ÉTUDES & EXPÉRIENCE] : Diplôme {diploma} | Expérience minimale {exp}"
    )


def make_offer(doc=None, niveau=5, **extra):
    return {
        "job_id": "job_1", "document": doc or make_doc(), "rerank_score": 0.5,
        "cosine_similarity": 0.8, "bm25_score": 3.2,
        "metadata": {"poste": "Dev", "company": "ACME", "type_de_contrat": "CDI", "location": "Paris", "niveau_etude_min": niveau},
        **extra,
    }


class FakeClient:
    def __init__(self, result=None):
        self.result, self.prompts = result, []

    def generate_structured(self, **kwargs):
        self.prompts.append(kwargs["prompt"])
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


PROFILE = CandidateProfile(competences=["Python"], parcours_academique=5, total_experience_years=3, target_role="Data")


# ---------- extraction depuis le document canonique ----------

def test_job_skills_parsing():
    assert job_skills(make_doc("Python, Docker , SQL")) == ["Python", "Docker", "SQL"]
    assert job_skills(make_doc("Non spécifié")) == []
    assert job_skills("pas de ligne de compétences") == []


def test_job_experience_parsing():
    assert job_experience(make_doc(exp="2.5 an(s)")) == 2.5
    assert job_experience(make_doc(exp="Débutant / Non spécifié")) == 0.0


# ---------- compare_skills ----------

def test_compare_skills_whole_word_only():
    matched, missing = compare_skills(["React", "Python"], ["R", "Python", "React"])
    assert matched == ["Python", "React"] and missing == ["R"]  # « R » n'est pas dans « React »


def test_compare_skills_special_characters_and_case():
    matched, missing = compare_skills(["c++", "C#"], ["C++", "C#", "Java"])
    assert matched == ["C++", "C#"] and missing == ["Java"]


def test_compare_skills_uses_cv_text_when_given():
    assert compare_skills(["Python"], ["Python", "Docker"]) == (["Python"], ["Docker"])
    assert compare_skills(["Python"], ["Python", "Docker"], "Projet : déploiement avec Docker") == (["Python", "Docker"], [])


# ---------- faits envoyés au LLM ----------

def test_facts_wording_depends_on_cv_text():
    ex = Explainer(client=FakeClient(Explanation(justification="ok")))
    ex.explain(PROFILE, make_offer())
    assert "absentes de la liste de compétences du candidat" in ex.client.prompts[-1]
    ex.explain(PROFILE, make_offer(), "texte du CV")
    assert "que le CV ne mentionne pas" in ex.client.prompts[-1]


def test_unknown_diploma_and_experience_are_not_judged():
    ex = Explainer(client=FakeClient(Explanation(justification="ok")))
    ex.explain(CandidateProfile(competences=["Python"]), make_offer())
    prompt = ex.client.prompts[-1]
    assert "insuffisant" not in prompt and "Bac+0" not in prompt
    assert "n'a pas pu être déterminé" in prompt and "n'est pas renseignée" in prompt


def test_known_diploma_sufficient_or_not():
    ex = Explainer(client=FakeClient(Explanation(justification="ok")))
    ex.explain(CandidateProfile(parcours_academique=3), make_offer(niveau=5))
    assert "Bac+3 (insuffisant)" in ex.client.prompts[-1]
    ex.explain(CandidateProfile(parcours_academique=5), make_offer(niveau=5))
    assert "(suffisant)" in ex.client.prompts[-1]


def test_no_diploma_fact_when_offer_requires_none():
    ex = Explainer(client=FakeClient(Explanation(justification="ok")))
    ex.explain(PROFILE, make_offer(niveau=0, doc=make_doc(exp="Débutant / Non spécifié")))
    assert "Diplôme demandé" not in ex.client.prompts[-1] and "Expérience demandée" not in ex.client.prompts[-1]


# ---------- explain ----------

def test_explain_row_matches_evaluations_columns():
    row = Explainer(client=FakeClient(Explanation(justification=" Bon profil. ", conseils=" Postulez. "))).explain(PROFILE, make_offer())
    assert set(row) == EVALUATION_COLUMNS
    assert row["offre_id"] == "job_1"
    assert (row["dense_score"], row["bm25_score"], row["reranker_score"]) == (0.8, 3.2, 0.5)
    assert row["final_score"] == 46  # pertinence 50 (logit 0) x pénalité compétences : 1 manquante sur 2 = -7,5 %
    assert row["matched_skills"] == ["Python"] and row["missing_skills"] == ["Docker"]
    assert row["justification"] == "Bon profil." and row["conseils_candidature"] == "Postulez."


def test_explain_falls_back_without_llm():
    row = Explainer(client=FakeClient(RuntimeError("ollama down"))).explain(PROFILE, make_offer())
    assert "Python" in row["justification"]
    assert "Docker" in row["conseils_candidature"]


def test_explain_falls_back_on_empty_justification():
    row = Explainer(client=FakeClient(Explanation(justification="  "))).explain(PROFILE, make_offer())
    assert row["justification"].startswith("Compétences en commun")


def test_explain_without_rerank_score_gives_zero():
    offer = make_offer()
    del offer["rerank_score"]
    row = Explainer(client=FakeClient(Explanation(justification="ok"))).explain(PROFILE, offer)
    assert row["final_score"] == 0 and row["reranker_score"] is None


def test_explain_all_passes_cv_text_to_every_offer():
    client = FakeClient(Explanation(justification="ok"))
    rows = Explainer(client=client).explain_all(PROFILE, [make_offer(), make_offer()], "Docker dans le CV")
    assert len(rows) == 2 and all(r["missing_skills"] == [] for r in rows)

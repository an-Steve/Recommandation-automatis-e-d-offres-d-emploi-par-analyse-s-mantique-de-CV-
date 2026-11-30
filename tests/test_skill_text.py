"""
tests/test_skill_text.py
Alias de compétences, qualités comportementales, doublons ; coupure de mot de GLiNER ; comparaison dans l'explainer.
Lancer : python -m pytest tests/test_skill_text.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.gliner_extractor import GlinerSkillExtractor
from src.retrieval.explainer import compare_skills
from src.utils.skill_text import fold, is_soft_skill, mentions, unique, variants


def test_fold_removes_accents_and_case():
    assert fold("  Écoute Active ") == "ecoute active"


@pytest.mark.parametrize("a, b", [("JS", "JavaScript"), ("Postgres", "PostgreSQL"), ("sklearn", "scikit-learn"),
                                  ("ML", "Machine Learning"), ("k8s", "Kubernetes"), ("PowerBI", "Power BI")])
def test_aliases_are_equivalent(a, b):
    assert fold(b) in variants(a) and fold(a) in variants(b)


def test_unknown_skill_has_only_itself_as_variant():
    assert variants("Terraform") == ["terraform"]


@pytest.mark.parametrize("skill", ["Rigueur", "Aisance relationnelle", "Rigueur analytique", "esprit de synthèse",
                                   "Esprit d'équipe", "écoute active", "Sens du contact"])
def test_soft_skills_are_detected(skill):
    assert is_soft_skill(skill)


@pytest.mark.parametrize("skill", ["Python", "Docker", "Machine Learning", "Databricks", "Gestion de projet", "SQL"])
def test_technical_skills_are_not_soft(skill):
    assert not is_soft_skill(skill)


def test_mentions_uses_whole_words_and_aliases():
    assert mentions("je code en javascript", "JS")
    assert not mentions("java uniquement", "JavaScript")
    assert not mentions("react natif", "R")


def test_unique_ignores_case_and_accents_and_keeps_first_form():
    assert unique(["Aisance relationnelle", "aisance relationnelle", "Écoute", "ecoute", "SQL"]) == \
           ["Aisance relationnelle", "Écoute", "SQL"]


# ---------- compare_skills ----------

def test_compare_skills_understands_aliases_in_profile_and_cv_text():
    assert compare_skills(["JavaScript"], ["JS", "Docker"]) == (["JS"], ["Docker"])
    matched, missing = compare_skills([], ["PostgreSQL", "Kubernetes"], "Base Postgres et déploiement sur k8s")
    assert matched == ["PostgreSQL", "Kubernetes"] and missing == []


def test_compare_skills_drops_soft_skills_and_case_duplicates():
    matched, missing = compare_skills(["Python"], ["Python", "Rigueur analytique", "Aisance relationnelle",
                                                     "aisance relationnelle", "Spark", "spark"])
    assert matched == ["Python"] and missing == ["Spark"]


def test_compare_skills_accent_insensitive():
    assert compare_skills(["Data visualisation", "Réseaux"], ["reseaux"]) == (["reseaux"], [])


# ---------- GLiNER : coupure sur une limite de mot ----------

class FakeGliner:
    def __init__(self):
        self.seen = None

    def predict_entities(self, text, labels, threshold):
        self.seen = text
        return []


def make_extractor():
    extractor = GlinerSkillExtractor.__new__(GlinerSkillExtractor)
    extractor.model = FakeGliner()
    return extractor


def test_long_text_is_cut_on_a_word_boundary():
    extractor = make_extractor()
    text = "mot " * 20 + "Scikit-learn et la suite"
    cut_at = text.index("Scikit-learn") + 5  # coupe « Scikit-learn » au milieu : « Scikit »
    extractor.extract_skills(text, "it_data", max_chars=cut_at)
    assert extractor.model.seen.endswith("mot") and "Scik" not in extractor.model.seen


def test_text_cut_exactly_at_a_word_end_is_kept_whole():
    extractor = make_extractor()
    text = "alpha beta gamma delta"
    extractor.extract_skills(text, "it_data", max_chars=len("alpha beta gamma"))
    assert extractor.model.seen == "alpha beta gamma"


def test_short_text_is_untouched():
    extractor = make_extractor()
    extractor.extract_skills("Python et Docker au quotidien", "it_data", max_chars=1400)
    assert extractor.model.seen == "Python et Docker au quotidien"


# ---------- texte condensé envoyé à GLiNER : jamais de mot coupé ----------

def test_cut_at_word_never_splits_a_word():
    from src.parsers.job_enricher import cut_at_word
    text = "Maîtrise de Python, Scikit-learn et rigueur dans le travail"
    for limit in range(len("Maîtrise"), len(text)):  # sous la longueur du premier mot, aucune coupure propre n'existe
        cut = cut_at_word(text, limit)
        assert len(cut) <= limit
        assert all(word in text.split() for word in cut.split()), (limit, cut)


def test_cut_at_word_keeps_short_text_and_single_long_word():
    from src.parsers.job_enricher import cut_at_word
    assert cut_at_word("  court  ", 50) == "court"
    assert cut_at_word("anticonstitutionnellement", 10) == "anticonsti"   # un seul mot : pas d'autre choix


def test_condensed_text_does_not_cut_inside_a_skill():
    from src.parsers.job_enricher import build_condensed_text_for_extraction
    mission = "x " * 224 + "rigueur"              # le mot « rigueur » commence à 448 : l'ancienne coupure à 450 donnait « rigu »
    text = build_condensed_text_for_extraction("Dev", "Profil Scikit-learn", mission)
    assert "rigu" not in text.replace("rigueur", "")

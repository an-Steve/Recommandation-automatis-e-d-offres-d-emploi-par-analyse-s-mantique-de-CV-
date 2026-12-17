"""
tests/test_profile_extractor.py
Tests unitaires de l'extraction du profil candidat (LLM remplacé par de faux clients).
Lancer : python -m pytest tests/test_profile_extractor.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.profile_extractor import (
    CandidateProfile,
    ProfileExtractor,
    _experience_years,
    _keep_verbatim,
    _section,
    _split_items,
    EXPERIENCE_END_RE,
    EXPERIENCE_HEADING_RE,
)


def exp(*lines):
    """Markdown minimal avec une section expérience."""
    return "# Moi\n## Expérience\n" + "\n".join(lines) + "\n## Formation\nMaster\n"


class FakeClient:
    def __init__(self, *profiles):
        self.profiles, self.calls = list(profiles), 0

    def generate_structured(self, **kwargs):
        self.calls += 1
        item = self.profiles.pop(0) if len(self.profiles) > 1 else self.profiles[0]
        if isinstance(item, Exception):
            raise item
        return item


# ---------- CandidateProfile (validateurs) ----------

def test_profile_accepts_accented_key():
    assert CandidateProfile.model_validate({"compétences": ["Python"]}).competences == ["Python"]


def test_profile_tolerates_null_string_and_non_text():
    p = CandidateProfile.model_validate(
        {"competences": "Python; SQL\nDocker", "soft_skills": None, "spoken_languages": [1, None, " Anglais "]}
    )
    assert p.competences == ["Python", "SQL", "Docker"]
    assert p.soft_skills == []
    assert p.spoken_languages == ["1", "Anglais"]


def test_profile_experience_coerced_to_non_negative_float():
    assert CandidateProfile(total_experience_years="3,5x").total_experience_years == 0.0
    assert CandidateProfile(total_experience_years=-2).total_experience_years == 0.0
    assert CandidateProfile(total_experience_years="2.5").total_experience_years == 2.5


# ---------- _experience_years ----------
# Calcul au mois près : une année seule va de janvier à décembre inclus (« 2015 - 2017 » = 36 mois = 3 ans),
# et « Présent » / « Aujourd'hui » s'arrête au mois en cours.


def _years_until_today(year: int, month: int = 1) -> float:
    today = date.today()
    return round(((today.year * 12 + today.month) - (year * 12 + month) + 1) / 12.0, 1)


def test_experience_simple_period():
    assert _experience_years(exp("Dev 2015 - 2017")) == 3.0


def test_experience_overlapping_periods_counted_once():
    assert _experience_years(exp("A 2015-2018", "B 2016-2019")) == 5.0  # 2015 à 2019 inclus


def test_experience_two_digit_end_year():
    assert _experience_years(exp("Dev 2013-17")) == 5.0


def test_experience_month_formats():
    assert _experience_years(exp("Dev 03/2018 – mars 2020")) == 2.1  # mars 2018 à mars 2020 inclus : 25 mois


def test_experience_present_uses_current_year():
    start = date.today().year - 3
    assert _experience_years(exp(f"Dev {start} - Présent")) == _years_until_today(start)


def test_experience_same_year_counts_one_year():
    assert _experience_years(exp("Dev 2018-2018")) == 1.0


@pytest.mark.xfail(reason="bug du nouveau calcul (main 5836df1) : un poste placé après un « Job d'été » n'est plus "
                          "compté du tout (résultat None au lieu de 3 ans) ; à corriger dans profile_extractor.py",
                   strict=True)
def test_experience_ignores_student_jobs():
    assert _experience_years(exp("Job d'été 2015 - 2016", "Dev 2018 - 2020")) == 3.0


def test_experience_none_without_period_or_section():
    assert _experience_years(exp("Dev chez X")) is None
    assert _experience_years("# CV\nPas de section") is None


def test_experience_ignores_periods_outside_experience_section():
    md = "# Moi\n## Formation\nMaster 2015 - 2017\n## Expérience\nDev 2018 - 2019\n"
    assert _experience_years(md) == 2.0  # 2018 et 2019 ; le Master 2015-2017 n est pas compté


# ---------- _section / _split_items / _keep_verbatim ----------

def test_section_stops_at_next_matching_heading():
    md = "## Expérience\nA\n### Poste\nB\n## Formation\nC"
    body = _section(md, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    assert "A" in body and "B" in body and "C" not in body


def test_section_missing_returns_empty():
    assert _section("# Rien", EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE) == ""


# CV très graphique : titres en majuscules sans « # », pictogramme lu comme une lettre, intitulés de poste en « ## »
GRAPHIC_CV = (
    "<!-- image -->\n\ne EXPÉRIENCES\n\n"
    "## RESPONSABLE PROJETS MARKETING @CNP-ASSURANCES\n\nSeptembre 2018 - Aujourd'hui\n\n- Étude de marché\n\n"
    "## RESPONSABLE MARKETING DIGITAL @MARKESS\n\nAvril 2015 - Août 2018\n\n- SEO\n\n"
    "<!-- image -->\n\n## MASTER E-COMMERCE &amp; CYBERSÉCURITÉ\n\n2012-2014\n\n"
    "LICENCE MANAGEMENT DES NTIC @IUT\n\n2010-2011\n"
)


def test_section_finds_plain_uppercase_heading_with_pictogram():
    body = _section(GRAPHIC_CV, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    assert "Septembre 2018" in body and "Avril 2015" in body


def test_job_title_containing_projet_does_not_end_experience_section():
    body = _section(GRAPHIC_CV, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    assert "Étude de marché" in body and "SEO" in body  # « RESPONSABLE PROJETS MARKETING » n'a pas coupé la section


def test_degree_heading_ends_experience_section_when_formation_title_is_an_image():
    body = _section(GRAPHIC_CV, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    assert "2012-2014" not in body and "2010-2011" not in body


def test_experience_years_on_graphic_cv_excludes_education_periods():
    # Avril 2015 - Août 2018 puis Septembre 2018 - Aujourd'hui : une seule période continue depuis avril 2015
    assert _experience_years(GRAPHIC_CV) == _years_until_today(2015, 4)


def test_split_items_strips_category_and_keeps_parenthesis_commas():
    assert _split_items(["Langages : Python, C++"]) == ["Python", "C++"]
    assert _split_items(["Machine Learning (XGB,RdForest), SQL"]) == ["Machine Learning (XGB,RdForest)", "SQL"]


def test_keep_verbatim_uses_word_boundaries():
    text = "python, sql, algorithmes, go-lang"
    assert _keep_verbatim(["R", "C", "Python", "SQL"], text) == ["Python", "SQL"]


def test_keep_verbatim_dedups_case_insensitively_and_handles_symbols():
    assert _keep_verbatim(["C++", "c++", "C#"], "expert c++ et c#") == ["C++", "C#"]


# ---------- ProfileExtractor.extract ----------
# use_gliner=False : ces tests vérifient le chemin LLM (faux client). Sans cela, leur résultat dépendrait de la
# présence du modèle GLiNER sur la machine (absent en CI, présent dans le conteneur).

CV = (
    "# Ana Test\nana.test@mail.fr | 06 12 34 56 78 | Nanterre\n"
    "## Expérience\n### Ingénieur Data\n2021 - 2023\n"
    "## Formation\nMaster 2 Informatique\n"
    "## Compétences\nPython, SQL, Docker et un peu de Pandas\n"
)


def test_extract_empty_cv_raises():
    with pytest.raises(ValueError):
        ProfileExtractor(use_gliner=False, client=FakeClient(CandidateProfile())).extract("   ")


def test_extract_drops_hallucinated_name_and_location():
    llm = CandidateProfile(full_name="Jean Inventé", location="Lyon")
    p = ProfileExtractor(use_gliner=False, client=FakeClient(llm)).extract(CV)
    assert p.full_name == "" and p.location != "Lyon"  # « Lyon » inventé : écarté
    assert p.location == "Nanterre"  # la ville réellement écrite dans le CV est retrouvée


def test_extract_keeps_llm_experience_when_no_period():
    llm = CandidateProfile(total_experience_years=4)
    p = ProfileExtractor(use_gliner=False, client=FakeClient(llm)).extract("# Ana\n## Compétences\nPython")
    assert p.total_experience_years == 4.0


def test_extract_job_title_is_not_a_diploma_without_education_section():
    md = "# Ana\n## Expérience\nIngénieur Data 2021 - 2023\n## Compétences\nPython, SQL, Docker, Pandas, NumPy"
    p = ProfileExtractor(use_gliner=False, client=FakeClient(CandidateProfile())).extract(md)
    assert p.parcours_academique == 0


def test_extract_retries_once_then_succeeds():
    client = FakeClient(RuntimeError("boom"), CandidateProfile(full_name="Ana Test"))
    p = ProfileExtractor(use_gliner=False, client=client).extract("# Ana Test\nPas de compétences ici")
    assert p.full_name == "Ana Test" and client.calls == 2


def test_extract_degrades_to_partial_profile_when_llm_down():
    client = FakeClient(RuntimeError("ollama down"))
    p = ProfileExtractor(use_gliner=False, client=client).extract(CV)
    assert p.email == "ana.test@mail.fr"
    assert p.parcours_academique == 5
    assert p.total_experience_years == 3.0  # 2021 - 2023 inclus
    assert p.competences == [] and p.full_name == ""

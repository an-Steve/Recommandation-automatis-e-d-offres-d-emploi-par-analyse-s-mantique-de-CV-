"""
tests/test_offer_filters.py
Tests du filtrage des alternances/stages et du regroupement des annonces en double.
Lancer : python -m pytest tests/test_offer_filters.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.offer_filters import filter_work_study, group_duplicates, is_work_study, wants_work_study


def cand(job_id, poste="Dev Python", company="ACME", location="Paris", contract="CDI", document=""):
    return {"job_id": job_id, "document": document,
            "metadata": {"poste": poste, "company": company, "location": location, "type_de_contrat": contract}}


def profile(experience=5.0, contracts=()):
    return CandidateProfile(total_experience_years=experience, desired_contract_types=list(contracts))


# ---------- is_work_study ----------

@pytest.mark.parametrize("poste,contract", [
    ("Alternant - Responsable Marketing Digital H/F", "CDI"),
    ("Responsable marketing", "Alternance"),
    ("Stagiaire en Ressources Humaines H/F", "CDI"),
    ("Stage Data Analyst", ""),
    ("Apprenti développeur", ""),
    ("Contrat de professionnalisation - Comptable", ""),
])
def test_work_study_detected(poste, contract):
    assert is_work_study({"poste": poste, "type_de_contrat": contract})


@pytest.mark.parametrize("poste", ["Responsable Marketing Digital", "Développeur Python", "Stagnation analyst", "Alternateur"])
def test_regular_jobs_not_detected(poste):
    assert not is_work_study({"poste": poste, "type_de_contrat": "CDI"})


# ---------- wants_work_study / filter_work_study ----------

def test_cdi_candidate_does_not_want_work_study_even_junior():
    assert not wants_work_study(profile(experience=0, contracts=["CDI"]))


def test_explicit_alternance_or_stage_is_wanted():
    assert wants_work_study(profile(contracts=["CDI", "Alternance"]))
    assert wants_work_study(profile(contracts=["Stage"]))


def test_without_choice_only_beginners_get_work_study():
    assert wants_work_study(profile(experience=0.5))
    assert not wants_work_study(profile(experience=12))


def test_filter_removes_work_study_for_senior_cdi_candidate():
    offers = [cand("a", "Alternant Marketing"), cand("b", "Responsable Marketing"), cand("c", "Stagiaire RH")]
    assert [c["job_id"] for c in filter_work_study(offers, profile(12, ["CDI"]))] == ["b"]


def test_filter_keeps_everything_when_candidate_wants_it():
    offers = [cand("a", "Alternant Marketing"), cand("b", "Responsable Marketing")]
    assert len(filter_work_study(offers, profile(0, ["Alternance"]))) == 2


# ---------- group_duplicates ----------

def test_same_title_and_company_differing_only_by_place_is_merged():
    offers = [
        cand("a", "Alternant - Responsable Marketing Digital H/F", "CBS Paris", "Paris, France"),
        cand("b", "Alternant - Responsable Marketing Digital H/F", "CBS Tours", "Tours, France"),
        cand("c", "Alternant - Responsable Marketing Digital H/F", "CBS Angers", "Angers"),
        cand("d", "Data Scientist", "Atos", "Lyon"),
    ]
    merged = group_duplicates(offers)
    assert [c["job_id"] for c in merged] == ["a", "d"]
    assert merged[0]["metadata"]["other_locations"] == ["Tours, France", "Angers"]
    assert merged[0]["metadata"]["duplicates_merged"] == 2
    assert "other_locations" not in merged[1]["metadata"]


def test_gender_mention_and_case_do_not_hide_a_duplicate():
    offers = [cand("a", "Chef de projet (H/F)", "ACME"), cand("b", "CHEF DE PROJET F/H/X", "acme")]
    assert [c["job_id"] for c in group_duplicates(offers)] == ["a"]


def test_same_description_is_merged_even_with_different_title():
    text = "Rejoignez notre équipe marketing pour piloter les campagnes digitales. " * 10
    offers = [cand("a", "Responsable marketing", "Groupe X", document=text),
              cand("b", "Marketing manager", "Groupe X Lyon", document=text)]
    assert [c["job_id"] for c in group_duplicates(offers)] == ["a"]


def test_short_descriptions_are_not_used_as_proof_of_duplication():
    offers = [cand("a", "Dev A", "X", document="court"), cand("b", "Dev B", "Y", document="court")]
    assert len(group_duplicates(offers)) == 2


def test_different_companies_with_same_title_are_kept():
    offers = [cand("a", "Data Scientist", "Atos"), cand("b", "Data Scientist", "Capgemini")]
    assert len(group_duplicates(offers)) == 2


def test_first_ranked_offer_is_the_one_kept_and_input_is_not_mutated():
    offers = [cand("a", "Dev", "ACME", "Paris"), cand("b", "Dev", "ACME", "Lyon")]
    merged = group_duplicates(offers)
    assert merged[0]["job_id"] == "a"
    assert "other_locations" not in offers[0]["metadata"]  # l'entrée n'est pas modifiée


def test_same_location_duplicate_is_counted_but_not_listed_as_other_location():
    merged = group_duplicates([cand("a", "Dev", "ACME", "Paris"), cand("b", "Dev", "ACME", "Paris")])
    assert merged[0]["metadata"]["other_locations"] == [] and merged[0]["metadata"]["duplicates_merged"] == 1

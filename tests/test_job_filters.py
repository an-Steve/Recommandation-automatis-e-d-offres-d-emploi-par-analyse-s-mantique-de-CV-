"""
tests/test_job_filters.py
Tests des filtres à choix multiples : sites, contrats, régions.
Lancer : python -m pytest tests/test_job_filters.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.utils.job_filters import (
    contract_matches, is_in_france, location_matches, metadata_matches, parse_regions, parse_sources,
    region_of, region_options, split_multi, tag_location,
)


# ---------- split_multi / sources ----------

def test_split_multi_accepts_repeated_and_comma_separated_values_without_duplicates():
    assert split_multi(["CDI,Stage", " cdi ", "", "Alternance"]) == ["CDI", "Stage", "Alternance"]
    assert split_multi(None) == []


def test_parse_sources_lowercases_and_rejects_unknown():
    assert parse_sources(["Indeed,WTTJ"]) == ["indeed", "wttj"]
    assert parse_sources([]) == []
    with pytest.raises(ValueError):
        parse_sources(["monster"])


# ---------- contrats ----------

def test_cdd_and_freelance_both_find_the_combined_stored_value():
    assert contract_matches("CDD / Freelance", ["CDD"])
    assert contract_matches("CDD / Freelance", ["Freelance"])
    assert not contract_matches("CDI", ["CDD"])


def test_contract_multi_choice_is_an_or():
    assert contract_matches("Stage", ["CDI", "Stage"])
    assert contract_matches("CDI", ["CDI", "Stage"])
    assert not contract_matches("Temps partiel", ["CDI", "Stage"])


def test_no_choice_matches_everything_and_unknown_choice_is_searched_as_text():
    assert contract_matches("n'importe quoi", [])
    assert contract_matches("Intérim", ["interim"])
    assert contract_matches("Non spécifié", ["non specifie"])
    assert not contract_matches(None, ["CDI"])


# ---------- régions : déduction depuis le texte libre ----------

@pytest.mark.parametrize("location,region", [
    ("Paris, Île-de-France, France", "ile-de-france"),   # nom de région
    ("Paris, A8, France", "ile-de-france"),               # code de région d'Indeed
    ("Cagnes-sur-Mer, B8, France", "provence-alpes-cote-d-azur"),
    ("Toulouse, O, France", "occitanie"),
    ("Greater Paris Metropolitan Region", "ile-de-france"),
    ("Greater Bordeaux Metropolitan Area", "nouvelle-aquitaine"),
    ("Paris, France", "ile-de-france"),                   # ville connue
    ("Villejuif, France", "ile-de-france"),
    ("75008 Paris", "ile-de-france"),                     # code postal
    ("Nanterre (92)", "ile-de-france"),                   # département
    ("97400 Saint-Denis", "outre-mer"),                   # DROM : 97x
    ("Fort-de-France, Martinique", "outre-mer"),
    ("Lyon, Auvergne-Rhône-Alpes, France", "auvergne-rhone-alpes"),
    ("Rouen, Normandy", "normandie"),
    ("Île-de-France", "ile-de-france"),
])
def test_region_is_deduced_from_free_text(location, region):
    assert region_of(location) == region


@pytest.mark.parametrize("location", ["France", "Télétravail, France", "Ville Inconnue, France", "", None])
def test_region_is_none_when_it_cannot_be_determined(location):
    assert region_of(location) is None


def test_a_region_code_is_not_read_in_the_first_position():
    assert region_of("O") is None and region_of("N") is None


def test_is_in_france():
    assert is_in_france("France") and is_in_france("Télétravail, France") and is_in_france("Paris, A8, France")
    assert not is_in_france("London, United Kingdom") and not is_in_france("United States")
    assert not is_in_france("Palo Alto, United States")


# ---------- choix de lieu : France + régions, multi-choix ----------

def test_france_choice_accepts_all_french_locations_including_unlocated():
    for place in ["France", "Paris, A8, France", "Télétravail, France", "Ville Inconnue, France"]:
        assert location_matches(place, ["france"])
    assert not location_matches("London, United Kingdom", ["france"])


def test_specific_region_excludes_unlocated_and_other_regions():
    assert location_matches("Paris, A8, France", ["ile-de-france"])
    assert not location_matches("France", ["ile-de-france"])
    assert not location_matches("Lyon, France", ["ile-de-france"])


def test_multi_region_choice_is_an_or_and_empty_choice_matches_everything():
    assert location_matches("Lyon, France", ["ile-de-france", "auvergne-rhone-alpes"])
    assert location_matches("anything", [])
    assert location_matches("Paris, France", ["france", "bretagne"])  # « france » couvre tout


def test_parse_regions_accepts_keys_labels_and_aliases():
    assert parse_regions(["Île-de-France", "france", "Bretagne,brittany"]) == ["ile-de-france", "france", "bretagne"]
    assert parse_regions(["PACA"]) == ["provence-alpes-cote-d-azur"]
    with pytest.raises(ValueError):
        parse_regions(["atlantide"])


def test_region_options_start_with_france_and_cover_all_regions():
    options = region_options()
    assert options[0] == {"value": "france", "label": "France"}
    assert {"value": "ile-de-france", "label": "Île-de-France"} in options and len(options) == 15


# ---------- rattachement d'un lieu à la région cherchée ----------

@pytest.mark.parametrize("location,label,expected", [
    ("Ploufragan, France", "Bretagne", "Ploufragan, Bretagne, France"),   # ville inconnue de la liste
    ("France", "Bretagne", "Bretagne, France"),                           # HelloWork : seulement « France »
    ("Rennes, A2, France", "Bretagne", "Rennes, A2, France"),             # région déjà connue : inchangé
    ("Paris, France", "Île-de-France", "Paris, France"),                  # ville connue : inchangé
    ("Ploufragan, France", "France", "Ploufragan, France"),               # recherche sur toute la France : inchangé
    ("", "Bretagne", "Bretagne, France"),
    (None, "Bretagne", "Bretagne, France"),
])
def test_tag_location(location, label, expected):
    assert tag_location(location, label) == expected


def test_a_tagged_location_is_found_by_the_region_filter():
    assert region_of(tag_location("Ploufragan, France", "Bretagne")) == "bretagne"
    assert location_matches(tag_location("France", "Bretagne"), ["bretagne"])


# ---------- métadonnées d'une offre ----------

def test_metadata_matches_combines_site_contract_and_region():
    meta = {"source": "wttj", "type_de_contrat": "CDI", "location": "Paris, Île-de-France, France"}
    assert metadata_matches(meta, ["wttj"], ["CDI"], ["ile-de-france"])
    assert metadata_matches(meta)  # aucun filtre
    assert not metadata_matches(meta, ["indeed"], ["CDI"], ["ile-de-france"])
    assert not metadata_matches(meta, ["wttj"], ["CDD"], ["ile-de-france"])
    assert not metadata_matches(meta, ["wttj"], ["CDI"], ["bretagne"])

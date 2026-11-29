"""
tests/test_daily_scraper_regions.py
Collecte multi-lieux : une collecte par lieu, rapports additionnés (aucun site n'est interrogé).
Lancer : python -m pytest tests/test_daily_scraper_regions.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scrapers.daily_scraper import DailyJobScraper


def report(brutes, nouvelles, doublons=0, **par_site):
    return {"status": "success", "statistiques": {
        "total_collecte_brute": brutes, "nouvelles_offres_sql": nouvelles, "doublons_ignores": doublons,
        "offres_enrichies_gliner": nouvelles, "vecteurs_indexes_chroma": nouvelles, "par_plateforme": par_site}}


def scraper_with_fake_collect(monkeypatch, reports_by_location):
    """Une instance sans connecteurs ; les collectes simples (sans `regions`) sont remplacées par un faux."""
    original = DailyJobScraper.run_daily_pipeline
    calls = []

    def fake(self, **kwargs):
        if kwargs.get("regions"):
            return original(self, **kwargs)
        calls.append({"location": kwargs["location"], "query": kwargs.get("query"), "sources": kwargs.get("sources")})
        return reports_by_location[kwargs["location"]]

    monkeypatch.setattr(DailyJobScraper, "run_daily_pipeline", fake)
    return DailyJobScraper.__new__(DailyJobScraper), calls


def test_one_collection_per_region_with_the_region_name_as_location(monkeypatch):
    scraper, calls = scraper_with_fake_collect(monkeypatch, {
        "Île-de-France": report(10, 8, wttj=5, indeed=5),
        "Bretagne": report(6, 6, wttj=3, indeed=3),
    })
    scraper.run_daily_pipeline(sector_code="it_data", sources=["wttj", "indeed"], query="data scientist",
                               regions=["ile-de-france", "bretagne"])
    assert [c["location"] for c in calls] == ["Île-de-France", "Bretagne"]
    assert all(c["query"] == "data scientist" and c["sources"] == ["wttj", "indeed"] for c in calls)


def test_france_choice_searches_the_whole_country(monkeypatch):
    scraper, calls = scraper_with_fake_collect(monkeypatch, {"France": report(4, 4, wttj=4)})
    scraper.run_daily_pipeline(sector_code="it_data", regions=["france"])
    assert [c["location"] for c in calls] == ["France"]


def test_reports_are_added_up_in_the_single_collection_format(monkeypatch):
    scraper, _ = scraper_with_fake_collect(monkeypatch, {
        "Île-de-France": report(10, 8, 2, wttj=5, indeed=5),
        "Bretagne": report(6, 6, 0, wttj=3, indeed=3),
    })
    result = scraper.run_daily_pipeline(sector_code="it_data", regions=["ile-de-france", "bretagne"])
    assert result["statistiques"] == {
        "total_collecte_brute": 16, "nouvelles_offres_sql": 14, "doublons_ignores": 2,
        "offres_enrichies_gliner": 14, "vecteurs_indexes_chroma": 14, "par_plateforme": {"wttj": 8, "indeed": 8},
    }
    assert result["lieux"] == ["ile-de-france", "bretagne"] and len(result["details_par_lieu"]) == 2


def test_duplicate_regions_are_collected_once(monkeypatch):
    scraper, calls = scraper_with_fake_collect(monkeypatch, {"Bretagne": report(1, 1, wttj=1)})
    scraper.run_daily_pipeline(sector_code="it_data", regions=["bretagne", "bretagne"])
    assert len(calls) == 1

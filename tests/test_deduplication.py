"""
tests/test_deduplication.py
Tests unitaires du hash de déduplication et du filtre des offres déjà en base (session SQL simulée).
Lancer : python -m pytest tests/test_deduplication.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.deduplication import compute_job_hash, filter_existing_jobs


class FakeDB:
    """Imite db.query(Offre.id, Offre.source).filter(...).all() sur des lignes (id, source)."""

    def __init__(self, rows):
        self.rows = rows

    def query(self, *_):
        return self

    def filter(self, *_):
        return self

    def all(self):
        return self.rows


BASE = dict(company="Acme", poste="Data Scientist", location="Paris")


def job(source="indeed", description="Mission data science", **over):
    return {**BASE, "source": source, "description": description, **over}


def test_legacy_hash_unchanged_without_source_and_description():
    assert compute_job_hash("Acme", "Data Scientist", "Paris") == compute_job_hash("ACME", "data  scientist", "paris")
    assert compute_job_hash("Acme", "Data Scientist", "Paris") == "job_" + compute_job_hash("Acme", "Data Scientist", "Paris")[4:]


def test_source_changes_hash():
    assert compute_job_hash(**BASE, source="indeed") != compute_job_hash(**BASE, source="linkedin")


def test_description_changes_hash_but_only_its_beginning_counts():
    a = compute_job_hash(**BASE, source="indeed", description="Poste A " + "x" * 500)
    b = compute_job_hash(**BASE, source="indeed", description="Poste B " + "x" * 500)
    c = compute_job_hash(**BASE, source="indeed", description="Poste A " + "x" * 200 + " fin différente")
    assert a != b and a == c


def test_hash_is_case_and_accent_insensitive():
    assert compute_job_hash("Société", "Développeur", "Paris", "WTTJ", "Équipe") == \
           compute_job_hash("societe", "developpeur", "PARIS", "wttj", "equipe")


def test_distinct_postings_same_title_company_city_are_both_kept():
    jobs = [job(description="Poste orienté NLP"), job(description="Poste orienté vision")]
    new, dup = filter_existing_jobs(jobs, FakeDB([]))
    assert len(new) == 2 and dup == 0


def test_same_posting_twice_in_batch_is_merged():
    new, dup = filter_existing_jobs([job(), job()], FakeDB([]))
    assert len(new) == 1 and dup == 1


def test_existing_offer_with_new_hash_is_skipped():
    existing = compute_job_hash(**BASE, source="indeed", description="Mission data science")
    new, dup = filter_existing_jobs([job()], FakeDB([(existing, "indeed")]))
    assert new == [] and dup == 1


def test_offer_stored_with_legacy_id_is_recognised_when_source_matches():
    legacy = compute_job_hash(**BASE)
    new, dup = filter_existing_jobs([job(source="indeed")], FakeDB([(legacy, "indeed")]))
    assert new == [] and dup == 1


def test_legacy_id_from_another_site_does_not_hide_a_new_offer():
    legacy = compute_job_hash(**BASE)
    new, dup = filter_existing_jobs([job(source="linkedin")], FakeDB([(legacy, "indeed")]))
    assert len(new) == 1 and dup == 0


def test_preset_id_is_kept():
    new, _ = filter_existing_jobs([job(id="job_custom")], FakeDB([]))
    assert new[0]["id"] == "job_custom"

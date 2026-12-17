"""
tests/test_api_security.py
Contrôle d'accès de l'API : routes d'administration et anciennes routes du groupe protégées par X-Admin-Token,
CORS limité aux origines déclarées et erreurs 500 sans détail interne.
Lancer : python -m pytest tests/test_api_security.py
"""

import pytest

from src.config import settings

ADMIN_ROUTES = [
    ("POST", "/api/jobs/scrape-daily"),
    ("POST", "/api/jobs/enrich/abc"),
    ("POST", "/api/jobs/reindex"),
    ("GET", "/api/jobs/export-chroma"),
    ("POST", "/api/jobs/enrich-pending"),
]

# Routes de l'ancien moteur et des comptes : gardées dans le code, mais plus ouvertes aux visiteurs
LEGACY_ROUTES = [
    ("GET", "/api/candidates"),            # listait tous les CV
    ("GET", "/api/candidates/cand_123"),
    ("POST", "/api/match/upload"),
    ("POST", "/api/match/explain"),
    ("POST", "/api/cv/parse"),
    ("POST", "/api/auth/login"),
    ("GET", "/api/auth/demo-users"),       # créait des comptes au mot de passe connu
    ("GET", "/api/cover-letters/1"),       # identifiant séquentiel : énumérable
    ("GET", "/api/candidates/cand_x/cover-letters"),
]


@pytest.fixture
def client(monkeypatch):
    from main import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.mark.parametrize("method,path", ADMIN_ROUTES)
def test_admin_routes_refused_outside_development_without_token(client, monkeypatch, method, path):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "")
    assert client.open(path, method=method, json={}).status_code == 403


@pytest.mark.parametrize("method,path", ADMIN_ROUTES)
def test_admin_routes_require_the_right_token(client, monkeypatch, method, path):
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "s3cret")
    assert client.open(path, method=method, json={}).status_code == 401
    assert client.open(path, method=method, json={}, headers={"X-Admin-Token": "mauvais"}).status_code == 401


def test_valid_token_reaches_the_route(client, monkeypatch):
    import src.api.routes as jobs_routes

    class FakeScraper:
        def run_daily_pipeline(self, **kwargs):
            return {"status": "success", "secteur": kwargs["sector_code"]}

    monkeypatch.setattr(settings, "ADMIN_TOKEN", "s3cret")
    monkeypatch.setattr(jobs_routes, "_daily_scraper", FakeScraper)
    res = client.post("/api/jobs/scrape-daily", json={"secteur": "it_data"}, headers={"X-Admin-Token": "s3cret"})
    assert res.status_code == 200 and res.get_json()["secteur"] == "it_data"


def test_scrape_limit_and_window_are_set_by_server(client, monkeypatch):
    """L'interface n'envoie plus de nombre d'offres : le serveur applique son plafond et la collecte
    incrémentale (depuis la dernière mise à jour) ; un nombre trop grand est ramené au plafond."""
    import src.api.routes as jobs_routes

    calls = []

    class FakeScraper:
        def run_daily_pipeline(self, **kwargs):
            calls.append(kwargs)
            return {"status": "success"}

    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "")
    monkeypatch.setattr(settings, "SCRAPE_LIMIT_PER_SOURCE", 20)
    monkeypatch.setattr(jobs_routes, "_daily_scraper", FakeScraper)
    monkeypatch.setattr(jobs_routes, "_hours_since_last_update", lambda sector: 72)

    client.post("/api/jobs/scrape-daily", json={"secteur": "it_data"})
    client.post("/api/jobs/scrape-daily", json={"secteur": "it_data", "limit_per_source": 500})
    client.post("/api/jobs/scrape-daily", json={"secteur": "it_data", "limit_per_source": 5, "date": "2026-12-01"})

    assert [c["limit_per_source"] for c in calls] == [20, 20, 5]
    assert [c["since_hours"] for c in calls] == [72, 72, None]  # une date explicite garde l'ancien comportement


def test_hours_since_last_update_is_bounded(monkeypatch):
    """Base vide ou illisible : on remonte du maximum autorisé (SCRAPE_MAX_DAYS_BACK)."""
    import src.api.routes as jobs_routes

    monkeypatch.setattr(settings, "SCRAPE_MAX_DAYS_BACK", 7)

    class BrokenSession:
        def query(self, *args):
            raise RuntimeError("base indisponible")

        def close(self):
            pass

    monkeypatch.setattr(jobs_routes, "SessionLocal", BrokenSession)
    assert jobs_routes._hours_since_last_update("it_data") == 7 * 24


def test_errors_do_not_leak_internal_details(client, monkeypatch):
    import src.api.routes as jobs_routes

    class BrokenScraper:
        def run_daily_pipeline(self, **kwargs):
            raise RuntimeError("password=hunter2 at /srv/secret/path")

    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "")
    monkeypatch.setattr(jobs_routes, "_daily_scraper", BrokenScraper)
    res = client.post("/api/jobs/scrape-daily", json={})
    assert res.status_code == 500
    assert "hunter2" not in res.get_data(as_text=True)


@pytest.mark.parametrize("method,path", LEGACY_ROUTES)
def test_legacy_routes_require_admin_token(client, monkeypatch, method, path):
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "s3cret")
    assert client.open(path, method=method, json={}).status_code == 401
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "")
    assert client.open(path, method=method, json={}).status_code == 403


def test_cors_only_for_declared_origins(client):
    allowed = settings.cors_origins[0]
    ok = client.get("/", headers={"Origin": allowed})
    assert "Access-Control-Allow-Origin" not in ok.headers  # CORS limité à /api/*
    api_ok = client.options("/api/sectors", headers={"Origin": allowed, "Access-Control-Request-Method": "GET"})
    assert api_ok.headers.get("Access-Control-Allow-Origin") == allowed
    api_ko = client.options("/api/sectors", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "Access-Control-Allow-Origin" not in api_ko.headers

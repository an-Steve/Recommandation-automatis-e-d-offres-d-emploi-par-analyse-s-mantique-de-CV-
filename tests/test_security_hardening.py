"""
tests/test_security_hardening.py
Protections ajoutées pour la mise en ligne : limitation de débit, contrôle des fichiers, file d'attente bornée,
en-têtes HTTP, adresse IP derrière proxy, effacement et purge des données personnelles.
Lancer : python -m pytest tests/test_security_hardening.py
"""

import io
import os
import time
import zipfile

import pytest

from src.api.rate_limit import RateLimiter, limiter, parse_limits
from src.api.recommend_jobs import JobStore, QueueFull
from src.api.uploads import UploadRejected, check_cv_upload
from src.config import settings

PDF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n"
DOCS = {".pdf", ".docx"}


def make_docx(extra: dict = None, document: bytes = b"<w:document/>") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", document)
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buf.getvalue()


@pytest.fixture
def app_client(monkeypatch):
    def build(**overrides):
        for key, value in overrides.items():
            monkeypatch.setattr(settings, key, value)
        from main import create_app
        return create_app().test_client()
    return build


# ---------------------------------------------------------------- limitation de débit

def test_parse_limits():
    assert parse_limits("5/minute;30/hour") == [(5, 60), (30, 3600)]
    assert parse_limits("2/seconds") == [(2, 1)]
    with pytest.raises(ValueError):
        parse_limits("cinq par minute")


def test_sliding_window_blocks_then_releases():
    now = [1000.0]
    rl = RateLimiter(clock=lambda: now[0])
    assert [rl.check("s", "ip", "2/minute") for _ in range(2)] == [0, 0]
    wait = rl.check("s", "ip", "2/minute")
    assert 0 < wait <= 61
    assert rl.check("s", "autre_ip", "2/minute") == 0     # compteur propre à chaque adresse
    now[0] += 61
    assert rl.check("s", "ip", "2/minute") == 0


def test_every_rule_of_a_spec_is_applied():
    now = [0.0]
    rl = RateLimiter(clock=lambda: now[0])
    for _ in range(3):
        assert rl.check("s", "ip", "10/minute;3/hour") == 0
        now[0] += 120
    assert rl.check("s", "ip", "10/minute;3/hour") > 0      # limite horaire atteinte


def test_api_answers_429_with_retry_after(app_client):
    client = app_client(RATE_LIMIT_ENABLED=True, RATE_LIMIT_DEFAULT="2/minute")
    assert client.get("/api/sectors").status_code == 200
    assert client.get("/api/sectors").status_code == 200
    res = client.get("/api/sectors")
    assert res.status_code == 429 and int(res.headers["Retry-After"]) > 0


def test_recommend_has_its_own_stricter_limit(app_client):
    client = app_client(RATE_LIMIT_ENABLED=True, RATE_LIMIT_RECOMMEND="1/minute")
    first = client.post("/api/recommend", data={}, content_type="multipart/form-data")
    second = client.post("/api/recommend", data={}, content_type="multipart/form-data")
    assert first.status_code == 400 and second.status_code == 429  # le refus compte aussi : pas d'essais gratuits


def test_client_ip_comes_from_trusted_proxy_only(app_client):
    # Sans proxy de confiance, un X-Forwarded-For inventé ne permet pas de changer de compteur
    client = app_client(RATE_LIMIT_ENABLED=True, RATE_LIMIT_DEFAULT="1/minute", TRUSTED_PROXY_HOPS=0)
    assert client.get("/api/sectors", headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert client.get("/api/sectors", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 429
    limiter.reset()
    # Derrière un proxy (Nginx), l'adresse transmise par ce proxy est bien celle du client
    client = app_client(RATE_LIMIT_ENABLED=True, RATE_LIMIT_DEFAULT="1/minute", TRUSTED_PROXY_HOPS=1)
    assert client.get("/api/sectors", headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert client.get("/api/sectors", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200


# ---------------------------------------------------------------- contrôle des fichiers

def test_valid_pdf_and_docx_are_accepted():
    assert check_cv_upload(PDF, "Mon CV.PDF", DOCS) == ".pdf"
    assert check_cv_upload(make_docx(), "cv.docx", DOCS) == ".docx"


@pytest.mark.parametrize("content,name", [
    (b"MZ\x90\x00 programme renomme", "cv.pdf"),        # exécutable déguisé en PDF
    (b"<html><script>alert(1)</script>", "cv.pdf"),
    (PDF, "cv.exe"),                                      # extension hors liste blanche
    (PDF, "cv.docx"),                                     # PDF déguisé en DOCX
    (b"PK\x03\x04pas vraiment un zip", "cv.docx"),
    (b"", "cv.pdf"),
])
def test_disguised_or_broken_files_are_rejected(content, name):
    with pytest.raises(UploadRejected):
        check_cv_upload(content, name, DOCS)


def test_zip_without_word_document_is_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("evil.sh", "rm -rf /")
    with pytest.raises(UploadRejected):
        check_cv_upload(buf.getvalue(), "cv.docx", DOCS)


def test_zip_bomb_docx_is_rejected():
    bomb = make_docx(document=b"0" * (60 * 1024 * 1024))   # 60 Mo de zéros, quelques dizaines de Ko compressés
    assert len(bomb) < 1024 * 1024
    with pytest.raises(UploadRejected, match="décompressée"):
        check_cv_upload(bomb, "cv.docx", DOCS)


def test_oversized_file_is_413():
    with pytest.raises(UploadRejected) as exc:
        check_cv_upload(PDF + b"0" * (settings.CV_UPLOAD_MAX_MB * 1024 * 1024), "cv.pdf", DOCS)
    assert exc.value.status == 413


def test_recommend_rejects_disguised_file_before_any_processing(app_client, monkeypatch):
    import src.api.recommend_routes as routes

    class MustNotRun:
        def run(self, *a, **k):
            raise AssertionError("le pipeline ne doit pas lire un fichier refusé")

    monkeypatch.setattr(routes, "get_runner", lambda: MustNotRun())
    client = app_client()
    res = client.post("/api/recommend", data={"cv": (io.BytesIO(b"MZ fake"), "cv.pdf")},
                      content_type="multipart/form-data")
    assert res.status_code == 400 and "PDF" in res.get_json()["error"]


# ---------------------------------------------------------------- file d'attente et identifiants

def test_pending_queue_is_bounded_and_job_ids_are_unguessable():
    store = JobStore(max_pending=2)
    a, b = store.create(), store.create()
    with pytest.raises(QueueFull):
        store.create()
    store.update(a, status="done")
    store.create()                                            # une place s'est libérée
    assert len(a.id) >= 20 and a.id != b.id


# ---------------------------------------------------------------- en-têtes et informations exposées

def test_api_security_headers(app_client):
    res = app_client().get("/api/sectors")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in res.headers["Content-Security-Policy"]
    assert "Server" not in res.headers


def test_health_hides_technical_details_from_visitors(app_client, monkeypatch):
    import src.api.routes as system_routes
    monkeypatch.setattr(system_routes, "count_indexed_jobs", lambda: 3)

    class NoOllama:
        def is_available(self):
            return False

        def list_models(self):
            return []

    monkeypatch.setattr(system_routes, "OllamaClient", NoOllama)
    client = app_client(APP_ENV="production", ADMIN_TOKEN="s3cret")
    public = client.get("/api/health").get_json()
    assert "hardware" not in public and "ollama" not in public and "environment" not in public
    assert public["vector_store"]["total_vectors"] == 3
    monkeypatch.setattr(system_routes, "get_hardware_profile", lambda: type("H", (), {"to_dict": lambda self: {}})())
    monkeypatch.setattr(system_routes.GPUModelManager, "get_vram_stats", staticmethod(lambda: {}))
    admin = client.get("/api/health", headers={"X-Admin-Token": "s3cret"}).get_json()
    assert "hardware" in admin and "ollama" in admin


def test_cover_letter_listing_routes_are_admin_only(app_client, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "s3cret")
    client = app_client()
    assert client.get("/api/cover-letters/1").status_code == 401           # identifiant séquentiel : énumérable
    assert client.get("/api/candidates/cand_x/cover-letters").status_code == 401


# ---------------------------------------------------------------- effacement et purge (RGPD)

def test_delete_route_erases_candidate(app_client, monkeypatch):
    import src.api.recommend_routes as routes
    import src.database.retention as retention

    deleted = []
    monkeypatch.setattr(routes, "_session", lambda: type("S", (), {"close": lambda self: None})())
    monkeypatch.setattr(retention, "delete_candidate", lambda db, cv_id: deleted.append(cv_id) or cv_id == "cand_ok")
    client = app_client()
    assert client.delete("/api/candidates/cand_ok").status_code == 200
    assert client.delete("/api/candidates/inconnu").status_code == 404
    assert deleted == ["cand_ok", "inconnu"]


def test_profile_cache_purge_removes_only_old_files(tmp_path):
    from src.database.retention import purge_profile_cache
    old, recent = tmp_path / "old.json", tmp_path / "recent.json"
    old.write_text("{}")
    recent.write_text("{}")
    forty_days_ago = time.time() - 40 * 86400
    os.utime(old, (forty_days_ago, forty_days_ago))
    assert purge_profile_cache(days=30, cache_dir=tmp_path) == 1
    assert not old.exists() and recent.exists()

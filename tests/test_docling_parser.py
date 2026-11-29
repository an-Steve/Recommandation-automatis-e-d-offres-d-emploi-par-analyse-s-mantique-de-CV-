"""
tests/test_docling_parser.py
Tests unitaires du parseur de CV (sans Docling réel : le convertisseur est remplacé par un faux).
Lancer : python -m pytest tests/test_docling_parser.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.docling_parser import MIN_TEXT_CHARS, DoclingCVParser

LONG_TEXT = "# CV\n" + "contenu " * 30


class FakeDocument:
    def __init__(self, text):
        self.document = self
        self._text = text

    def export_to_markdown(self):
        return self._text


class FakeConverter:
    """Renvoie `text` et enregistre chaque conversion."""

    def __init__(self, text, calls, label):
        self.text, self.calls, self.label = text, calls, label

    def convert(self, path):
        self.calls.append(self.label)
        return FakeDocument(self.text)


@pytest.fixture
def calls(monkeypatch):
    """Installe de faux convertisseurs : sans OCR (texte long) et avec OCR."""
    recorded = []
    monkeypatch.setattr(
        DoclingCVParser,
        "_CONVERTERS",
        {False: FakeConverter(LONG_TEXT, recorded, "plain"), True: FakeConverter(LONG_TEXT, recorded, "ocr")},
    )
    return recorded


@pytest.fixture
def pdf(tmp_path):
    f = tmp_path / "cv.pdf"
    f.write_bytes(b"%PDF fake")
    return f


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        DoclingCVParser(cache_dir=None).parse(tmp_path / "absent.pdf")


def test_unsupported_extension_raises(tmp_path):
    f = tmp_path / "cv.txt"
    f.write_text("hello")
    with pytest.raises(ValueError):
        DoclingCVParser(cache_dir=None).parse(f)


def test_parse_returns_markdown_and_caches(tmp_path, pdf, calls):
    parser = DoclingCVParser(cache_dir=tmp_path / "cache")
    assert parser.parse(pdf) == LONG_TEXT
    assert parser.parse(pdf) == LONG_TEXT
    assert calls == ["plain"]  # la seconde lecture vient du cache
    assert len(list((tmp_path / "cache").glob("*.md"))) == 1


def test_cache_key_depends_on_content(tmp_path, pdf, calls):
    parser = DoclingCVParser(cache_dir=tmp_path / "cache")
    parser.parse(pdf)
    pdf.write_bytes(b"%PDF autre contenu")
    parser.parse(pdf)
    assert calls == ["plain", "plain"]


def test_no_leftover_tmp_files(tmp_path, pdf, calls):
    DoclingCVParser(cache_dir=tmp_path / "cache").parse(pdf)
    assert not list((tmp_path / "cache").glob("*.tmp"))


def test_docx_cache_has_no_ocr_suffix(tmp_path, calls):
    docx = tmp_path / "cv.docx"
    docx.write_bytes(b"docx")
    DoclingCVParser(cache_dir=tmp_path / "cache", ocr=True).parse(docx)
    assert [f.name for f in (tmp_path / "cache").iterdir() if "_ocr" in f.name] == []


def test_pdf_with_ocr_uses_ocr_suffix(tmp_path, pdf, calls):
    DoclingCVParser(cache_dir=tmp_path / "cache", ocr=True).parse(pdf)
    assert [f.name for f in (tmp_path / "cache").iterdir()][0].endswith("_ocr.md")
    assert calls == ["ocr"]


def test_scanned_pdf_falls_back_to_ocr_then_uses_ocr_cache(tmp_path, pdf, monkeypatch):
    recorded = []
    monkeypatch.setattr(
        DoclingCVParser,
        "_CONVERTERS",
        {False: FakeConverter("", recorded, "plain"), True: FakeConverter(LONG_TEXT, recorded, "ocr")},
    )
    parser = DoclingCVParser(cache_dir=tmp_path / "cache")
    assert parser.parse(pdf) == LONG_TEXT
    assert recorded == ["plain", "ocr"]
    assert parser.parse(pdf) == LONG_TEXT
    assert recorded == ["plain", "ocr"]  # le cache OCR évite toute nouvelle conversion


GRAPHIC_TEXT = "<!-- image -->\n\n<!-- image -->\n\n## POSTE @SOCIETE\n\n" + "contenu " * 30


def test_needs_ocr_rules():
    assert DoclingCVParser._needs_ocr("")  # scan
    assert DoclingCVParser._needs_ocr(GRAPHIC_TEXT)  # en-tête en image : ni e-mail ni nom dans le texte
    assert not DoclingCVParser._needs_ocr(GRAPHIC_TEXT + " ana@x.fr")  # coordonnées lisibles : pas d'OCR
    assert not DoclingCVParser._needs_ocr("<!-- image -->\n" + "contenu " * 30)  # une seule image : logo
    assert not DoclingCVParser._needs_ocr(LONG_TEXT)


def test_graphic_cv_is_reprocessed_with_ocr_and_ocr_result_is_cached(tmp_path, pdf, monkeypatch):
    recorded = []
    ocr_text = LONG_TEXT + " nom et coordonnées lus par l'OCR" + "\nana@x.fr"
    monkeypatch.setattr(
        DoclingCVParser,
        "_CONVERTERS",
        {False: FakeConverter(GRAPHIC_TEXT, recorded, "plain"), True: FakeConverter(ocr_text, recorded, "ocr")},
    )
    parser = DoclingCVParser(cache_dir=tmp_path / "cache")
    assert parser.parse(pdf) == ocr_text
    assert parser.parse(pdf) == ocr_text  # 2e appel : cache OCR, pas le résultat sans OCR
    assert recorded == ["plain", "ocr"]


def test_graphic_cv_keeps_plain_result_when_ocr_fails(tmp_path, pdf, monkeypatch):
    class Broken:
        def convert(self, path):
            raise RuntimeError("pas d'OCR")

    monkeypatch.setattr(DoclingCVParser, "_CONVERTERS", {False: FakeConverter(GRAPHIC_TEXT, [], "plain"), True: Broken()})
    assert DoclingCVParser(cache_dir=tmp_path / "cache").parse(pdf) == GRAPHIC_TEXT


def test_auto_ocr_can_be_disabled_and_poor_result_not_cached(tmp_path, pdf, monkeypatch):
    recorded = []
    monkeypatch.setattr(
        DoclingCVParser, "_CONVERTERS", {False: FakeConverter("x" * (MIN_TEXT_CHARS - 1), recorded, "plain")}
    )
    parser = DoclingCVParser(cache_dir=tmp_path / "cache", auto_ocr=False)
    assert parser.parse(pdf) == "x" * (MIN_TEXT_CHARS - 1)
    assert recorded == ["plain"]
    assert not list((tmp_path / "cache").glob("*.md"))


def test_ocr_failure_keeps_plain_result(tmp_path, pdf, monkeypatch):
    class Broken:
        def convert(self, path):
            raise RuntimeError("pas d'OCR")

    monkeypatch.setattr(DoclingCVParser, "_CONVERTERS", {False: FakeConverter("", [], "plain"), True: Broken()})
    assert DoclingCVParser(cache_dir=tmp_path / "cache").parse(pdf) == ""


def test_parse_folder_skips_unreadable_and_unsupported(tmp_path, calls):
    folder = tmp_path / "cvs"
    folder.mkdir()
    (folder / "a.pdf").write_bytes(b"a")
    (folder / "notes.txt").write_text("ignore")
    results = DoclingCVParser(cache_dir=None).parse_folder(folder)
    assert list(results) == ["a.pdf"]

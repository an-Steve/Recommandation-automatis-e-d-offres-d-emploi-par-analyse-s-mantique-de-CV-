"""
tests/test_docling_parser.py
Test de validation du parseur documentaire de CVs (Docling IBM + Fallback PyPDF).
"""

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parsers.docling_parser import CvDocumentParser


@pytest.mark.integration
def test_docling_parser_sample():
    parser = CvDocumentParser()
    raw_cvs_dir = ROOT / "data" / "raw_cvs"
    pdf_files = list(raw_cvs_dir.glob("*.pdf"))
    if not pdf_files:
        pytest.skip(f"Aucun CV PDF dans {raw_cvs_dir} (données personnelles, non versionnées)")

    # Test sur les 3 premiers CVs
    samples = pdf_files[:3]
    for pdf_path in samples:
        t0 = time.perf_counter()
        result = parser.parse_pdf(pdf_path)
        duration_ms = (time.perf_counter() - t0) * 1000

        print(f"\n==================================================")
        print(f"📄 Fichier : {result['file_name']} ({duration_ms:.1f} ms)")
        print(f"⚙️ Moteur utilisé : {result['parser_used']}")
        print(f"📞 Contacts : {result['contact_info']}")
        print(f"📑 Sections identifiées :")
        for sec, content in result["sections"].items():
            if content.strip():
                snippet = content[:90].replace("\n", " ")
                print(f"   • [{sec.upper()}] ({len(content)} chars) : {snippet}...")

        # Assertions de robustesse
        assert result["raw_markdown"], "Le Markdown extrait ne doit pas être vide"
        assert len(result["raw_markdown"]) > 100, "Le Markdown extrait est anormalement court"
        assert "contact_info" in result
        assert "sections" in result


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    test_docling_parser_sample()

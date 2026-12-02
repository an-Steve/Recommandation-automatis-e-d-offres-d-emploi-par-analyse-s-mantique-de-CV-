"""
src/parsers/docling_parser.py
Ingestion documentaire des CVs candidats (PDF, DOCX, TXT/MD) vers du texte Markdown exploitable.

Stratégie en cascade :
1. Docling (IBM Research) si installé : restaure l'ordre de lecture des CVs multi-colonnes.
2. Repli léger : pypdf (PDF) / python-docx (DOCX) / décodage UTF-8 (TXT, MD).
Extrait également un profil minimal déterministe (nom, email, téléphone, niveau Bac+X).
"""

import io
import logging
import re
import tempfile
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from src.parsers.gliner_extractor import JobRequirementsHeuristic

logger = logging.getLogger(__name__)

SUPPORTED_CV_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MIN_CV_TEXT_LENGTH = 50


class CVParsingError(ValueError):
    """Levée lorsque le CV est illisible, vide ou dans un format non supporté."""


class BasicCandidateProfile(BaseModel):
    """Profil minimal extrait sans LLM (0 hallucination) pour alimenter la table cv_users."""
    full_name: str = Field(default="Candidat")
    email: Optional[str] = None
    phone: Optional[str] = None
    parcours_academique: int = Field(default=0, description="Niveau Bac+X le plus élevé détecté (0 si inconnu)")


def _extract_with_docling(content: bytes, suffix: str) -> Optional[str]:
    try:
        from docling.document_converter import DocumentConverter
    except ImportError:
        return None

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        result = DocumentConverter().convert(tmp_path)
        return result.document.export_to_markdown()
    except Exception as e:
        logger.warning(f"⚠️ Échec Docling ({e}), repli sur l'extracteur léger.")
        return None
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


def _extract_pdf_with_pypdf(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    return "\n\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx(content: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(content))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def normalize_cv_text(text: str) -> str:
    """Supprime les espaces parasites et lignes vides multiples issus de l'extraction PDF."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_cv_text(content: bytes, filename: str, use_docling: bool = True) -> str:
    """
    Convertit le fichier CV brut en texte (Markdown si Docling est disponible).

    :raises CVParsingError: format non supporté, fichier vide ou texte non extractible (CV scanné).
    """
    suffix = Path(filename or "").suffix.lower()
    if suffix not in SUPPORTED_CV_EXTENSIONS:
        raise CVParsingError(
            f"Format '{suffix or 'inconnu'}' non supporté. Formats acceptés : {', '.join(sorted(SUPPORTED_CV_EXTENSIONS))}"
        )
    if not content:
        raise CVParsingError("Le fichier CV est vide.")

    text: Optional[str] = None
    if use_docling and suffix in {".pdf", ".docx"}:
        text = _extract_with_docling(content, suffix)

    if not text:
        try:
            if suffix == ".pdf":
                text = _extract_pdf_with_pypdf(content)
            elif suffix == ".docx":
                text = _extract_docx(content)
            else:
                text = content.decode("utf-8", errors="ignore")
        except Exception as e:
            raise CVParsingError(f"Impossible de lire le fichier CV : {e}") from e

    text = normalize_cv_text(text or "")
    if len(text) < MIN_CV_TEXT_LENGTH:
        raise CVParsingError(
            "Texte du CV trop court ou illisible (CV scanné en image ?). "
            "Installez Docling pour l'OCR ou fournissez un PDF texte."
        )
    return text


_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE_RE = re.compile(r"(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}")
_NAME_STOPWORDS = re.compile(
    r"(?i)\b(cv|curriculum|vitae|resume|profil|contact|email|e-mail|t[ée]l|adresse|linkedin|github)\b"
)


def _collapse_spaced_letters(line: str) -> str:
    """'I b t i s s a m Z A I D' (titre à lettres espacées) -> 'Ibtissam ZAID'."""
    if re.fullmatch(r"(?:\S ){3,}\S", line):
        joined = line.replace(" ", "")
        return re.sub(r"(?<=[a-zà-ÿ])(?=[A-ZÀ-Ý])", " ", joined)
    return line


def extract_basic_profile(cv_text: str) -> BasicCandidateProfile:
    """Extraction déterministe des informations d'identité et du niveau d'études."""
    email_match = _EMAIL_RE.search(cv_text)
    phone_match = _PHONE_RE.search(cv_text)

    full_name = "Candidat"
    for raw_line in cv_text.splitlines()[:12]:
        line = _collapse_spaced_letters(raw_line.strip(" #*-|\t"))
        words = line.split()
        if (
            2 <= len(words) <= 4
            and not any(ch.isdigit() for ch in line)
            and "@" not in line
            and not _NAME_STOPWORDS.search(line)
            and all(w[0].isalpha() for w in words)
        ):
            full_name = line
            break

    return BasicCandidateProfile(
        full_name=full_name,
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0) if phone_match else None,
        parcours_academique=JobRequirementsHeuristic.extract_diploma(cv_text),
    )

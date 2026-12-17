"""
src/api/uploads.py
Contrôle des fichiers CV envoyés, avant toute lecture par Docling / pypdf / python-docx.

Suit le « File Upload Cheat Sheet » de l'OWASP :
- liste blanche d'extensions ;
- signature réelle du contenu (« magic bytes ») : l'extension ne prouve rien ;
- un DOCX est une archive ZIP : on vérifie sa structure et on refuse les « bombes ZIP »
  (taille décompressée ou taux de compression anormaux) ;
- taille maximale (CV_UPLOAD_MAX_MB, aussi imposée par Flask, Nginx et Caddy) ;
- le fichier n'est jamais servi tel quel et n'est écrit que dans un dossier temporaire, sous un nom choisi
  par le serveur (jamais celui de l'utilisateur).
"""

import io
import zipfile
from pathlib import Path

from src.config import settings

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"
DOCX_MAX_UNCOMPRESSED = 50 * 1024 * 1024
DOCX_MAX_ENTRIES = 2000
DOCX_MAX_RATIO = 100
TEXT_EXTENSIONS = {".txt", ".md"}


class UploadRejected(ValueError):
    """Fichier refusé ; le message est destiné à l'utilisateur."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def check_cv_upload(content: bytes, filename: str, allowed_extensions) -> str:
    """Valide le fichier et renvoie son extension normalisée (".pdf", ".docx"...). Lève UploadRejected sinon."""
    suffix = Path(filename or "").suffix.lower()
    if suffix not in allowed_extensions:
        raise UploadRejected(f"Format non supporté '{suffix or '?'}' (attendu : {', '.join(sorted(allowed_extensions))})")
    if not content:
        raise UploadRejected("Fichier vide.")
    if len(content) > settings.CV_UPLOAD_MAX_MB * 1024 * 1024:
        raise UploadRejected(f"Fichier trop volumineux (max {settings.CV_UPLOAD_MAX_MB} Mo).", status=413)

    if suffix == ".pdf":
        # Certains générateurs ajoutent quelques octets avant l'en-tête : la norme tolère 1 Ko
        if PDF_MAGIC not in content[:1024]:
            raise UploadRejected("Ce fichier n'est pas un PDF valide.")
    elif suffix == ".docx":
        _check_docx(content)
    elif suffix in TEXT_EXTENSIONS:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            raise UploadRejected("Le fichier texte doit être encodé en UTF-8.")
    return suffix


def _check_docx(content: bytes) -> None:
    if not content.startswith(ZIP_MAGIC):
        raise UploadRejected("Ce fichier n'est pas un document Word (.docx) valide.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            names = {e.filename for e in entries}
            if "word/document.xml" not in names or "[Content_Types].xml" not in names:
                raise UploadRejected("Ce fichier n'est pas un document Word (.docx) valide.")
            if len(entries) > DOCX_MAX_ENTRIES:
                raise UploadRejected("Document Word anormal (trop d'éléments internes).")
            total = sum(e.file_size for e in entries)
            packed = max(1, sum(e.compress_size for e in entries))
            if total > DOCX_MAX_UNCOMPRESSED or total / packed > DOCX_MAX_RATIO:
                raise UploadRejected("Document Word anormal (taille décompressée excessive).")
    except zipfile.BadZipFile:
        raise UploadRejected("Ce fichier n'est pas un document Word (.docx) valide.")

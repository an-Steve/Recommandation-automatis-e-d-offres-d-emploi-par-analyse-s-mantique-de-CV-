"""
src/parsers/docling_parser.py
Conversion d'un CV (PDF ou DOCX) en Markdown hiérarchique via Docling.
Docling analyse la mise en page (colonnes, titres, listes, tableaux) et restitue le texte
dans le bon ordre de lecture, ce que pypdf ou pdfminer ne savent pas faire.

Optimisations :
- le convertisseur (modèles de mise en page) n'est chargé qu'une fois, à la première conversion ;
- l'OCR est désactivé par défaut (un CV numérique contient déjà son texte) : option ocr=True pour un scan ;
- cache disque par hash SHA-256 du fichier : un CV déjà converti n'est jamais retraité.

Usage :
    python src/parsers/docling_parser.py mon_cv.pdf
    python src/parsers/docling_parser.py dossier_de_cvs/ --out data/processed/cv_markdown
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import hashlib
import logging
import os
import re
import threading
from typing import Dict, Optional

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}
DEFAULT_CACHE_DIR = ROOT_DIR / "data" / "processed" / "cv_markdown"
MIN_TEXT_CHARS = 50  # en dessous, le CV est probablement un scan : relancer avec ocr=True


class DoclingCVParser:
    """Convertit des CV en Markdown avec cache disque. Le modèle Docling est chargé une seule fois."""

    _CONVERTERS: Dict[bool, object] = {}  # un convertisseur par réglage OCR
    _LOCK = threading.Lock()              # deux requêtes simultanées ne chargent pas Docling deux fois

    def __init__(self, cache_dir: Optional[Path] = DEFAULT_CACHE_DIR, ocr: bool = False, auto_ocr: bool = True):
        """auto_ocr : si un PDF ne donne presque aucun texte (scan), le retraiter une fois avec l'OCR."""
        self.ocr = ocr
        self.auto_ocr = auto_ocr
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_converter(self):
        """Charge paresseusement le convertisseur Docling (import et modèles coûteux)."""
        with DoclingCVParser._LOCK:
            if self.ocr not in DoclingCVParser._CONVERTERS:
                from docling.datamodel.base_models import InputFormat
                from docling.datamodel.pipeline_options import PdfPipelineOptions
                from docling.document_converter import DocumentConverter, PdfFormatOption

                logger.info(f"⏳ Chargement de Docling (OCR={'oui' if self.ocr else 'non'})...")
                options = PdfPipelineOptions(do_ocr=self.ocr)
                DoclingCVParser._CONVERTERS[self.ocr] = DocumentConverter(
                    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
                )
            return DoclingCVParser._CONVERTERS[self.ocr]

    def _cache_file(self, path: Path) -> Optional[Path]:
        """Chemin du cache : hash du contenu + réglage OCR (le résultat diffère selon l'OCR, mais seulement pour un PDF)."""
        if not self.cache_dir:
            return None
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        ocr_suffix = "_ocr" if self.ocr and path.suffix.lower() == ".pdf" else ""
        return self.cache_dir / f"{digest}{ocr_suffix}.md"

    @staticmethod
    def _write_cache(cache_file: Path, markdown: str) -> None:
        """Écriture atomique : un crash en cours d'écriture ne laisse pas de fichier tronqué dans le cache."""
        tmp = cache_file.with_name(f"{cache_file.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(markdown, encoding="utf-8")
        os.replace(tmp, cache_file)

    def parse(self, file_path) -> str:
        """Retourne le Markdown d'un CV (PDF ou DOCX), depuis le cache si déjà converti."""
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"CV introuvable : {path}")
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Format non supporté '{path.suffix}' (attendu : PDF ou DOCX)")

        cache_file = self._cache_file(path)
        if cache_file and cache_file.exists():
            return cache_file.read_text(encoding="utf-8")

        if self.auto_ocr and not self.ocr and self.cache_dir and path.suffix.lower() == ".pdf":
            # Scan déjà traité avec OCR : inutile de refaire la conversion sans OCR, qui échouerait à nouveau
            ocr_cache = DoclingCVParser(cache_dir=self.cache_dir, ocr=True, auto_ocr=False)._cache_file(path)
            if ocr_cache and ocr_cache.exists():
                return ocr_cache.read_text(encoding="utf-8")

        markdown = self._get_converter().convert(str(path)).document.export_to_markdown()

        if self.auto_ocr and not self.ocr and path.suffix.lower() == ".pdf" and self._needs_ocr(markdown):
            logger.info(f"🔎 Texte absent ou en partie sous forme d'images dans '{path.name}' : nouvel essai avec OCR.")
            try:
                ocr_markdown = DoclingCVParser(cache_dir=self.cache_dir, ocr=True, auto_ocr=False).parse(path)
                if self._text_len(ocr_markdown) >= self._text_len(markdown):
                    return ocr_markdown  # le plain n'est pas mis en cache : le prochain appel relira le cache OCR
            except Exception as e:  # moteur OCR absent ou en échec : on garde le résultat sans OCR
                logger.warning(f"⚠️ OCR impossible pour '{path.name}' : {e}")

        if len(markdown.strip()) < MIN_TEXT_CHARS:
            logger.warning(f"⚠️ Très peu de texte extrait de '{path.name}' : CV scanné ? Essayez ocr=True.")
        elif cache_file:  # on ne met en cache qu'un résultat exploitable
            self._write_cache(cache_file, markdown)
        return markdown

    @staticmethod
    def _text_len(markdown: str) -> int:
        """Longueur du texte réel, sans les marqueurs d'images."""
        return len(markdown.replace("<!-- image -->", "").strip())

    @staticmethod
    def _needs_ocr(markdown: str) -> bool:
        """Scan (presque aucun texte), ou CV graphique dont l'en-tête est une image : ni nom ni e-mail dans le texte,
        mais plusieurs images. L'OCR lit alors les coordonnées, que la conversion simple laisse en `<!-- image -->`."""
        if len(markdown.strip()) < MIN_TEXT_CHARS:
            return True
        has_email = re.search(r"[\w.+-]+@[\w-]+\.\w+", markdown) is not None  # « @CNP-ASSURANCES » n'en est pas un
        return not has_email and markdown.count("<!-- image -->") >= 2

    def parse_folder(self, folder) -> Dict[str, str]:
        """Convertit tous les CV d'un dossier. Un CV illisible est signalé puis ignoré."""
        results: Dict[str, str] = {}
        for path in sorted(Path(folder).iterdir()):
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            try:
                results[path.name] = self.parse(path)
            except Exception as e:
                logger.error(f"Échec sur '{path.name}' : {e}")
        return results


if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    cli = argparse.ArgumentParser(description="Conversion de CV (PDF/DOCX) en Markdown avec Docling")
    cli.add_argument("source", help="Fichier CV ou dossier de CV")
    cli.add_argument("--out", help="Dossier où écrire les fichiers .md (sinon affichage console)")
    cli.add_argument("--ocr", action="store_true", help="Activer l'OCR (CV scannés, plus lent)")
    args = cli.parse_args()

    parser = DoclingCVParser(ocr=args.ocr)
    source = Path(args.source)
    converted = parser.parse_folder(source) if source.is_dir() else {source.name: parser.parse(source)}

    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, md in converted.items():
            (out_dir / f"{Path(name).stem}.md").write_text(md, encoding="utf-8")
        print(f"{len(converted)} CV converti(s) dans {out_dir}")
    else:
        for name, md in converted.items():
            print(f"{'=' * 70}\n{name}\n{'=' * 70}\n{md}")

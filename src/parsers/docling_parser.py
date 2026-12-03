"""
src/parsers/docling_parser.py
Parseur de CVs PDF haute fidélité basé sur Docling (IBM Research).
Reconstruit l'ordre de lecture des CVs multi-colonnes en Markdown hiérarchisé,
segmente intelligemment les sections clés (Expériences, Formations, Compétences)
et extrait de manière déterministe les coordonnées de contact.
Dispose d'un fallback automatique sur PyPDF en cas de document protégé ou corrompu.
"""

import re
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Tuple

from pypdf import PdfReader
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from src.utils.hardware_profiler import get_hardware_profile
from src.utils.gpu_manager import GPUModelManager

logger = logging.getLogger(__name__)


# Motifs Regex bilingues (FR / EN) pour la segmentation robuste des sections du CV
SECTION_PATTERNS = {
    "profil": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:profil|objectif|à\s+propos|a\s+propos|résumé|resume|qui\s+suis[- ]je|présentation|presentation|about\s*me|summary|overview|objective)",
        re.IGNORECASE
    ),
    "experiences": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:exp[eé]riences?|parcours\s*professionnels?|emplois?|stages?|missions?|activit[eé]s?\s*professionnelles?|work\s*experiences?|employment|work\s*&\s*projects|internships?|career)",
        re.IGNORECASE
    ),
    "formations": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:formations?|dipl[oô]mes?|[eé]tudes|cursus|scolarit[eé]|education|certifications?|academic\s*background|degrees?)",
        re.IGNORECASE
    ),
    "competences": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:comp[eé]tences?|hard[- ]skills?|skills?|technologies?|outils?|savoir[- ]faire|connaissances?|expertise|technical\s*skills?)",
        re.IGNORECASE
    ),
    "soft_skills": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:soft\s*[-_ ]*\s*skills?|savoir[- ]être|qualit[eé]s?(?:\s+humaines|\s+personnelles)?|personal\s*skills?)",
        re.IGNORECASE
    ),
    "langues": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:langues?|linguistique|languages?)",
        re.IGNORECASE
    ),
    "interets": re.compile(
        r"(?:^|\n)#{1,4}\s*.*?(?:centres?\s*d['’]?\s*int[eé]r[eè]ts?|loisirs?|hobbies|activit[eé]s?\s*extra|b[eé]n[eé]volat|divers|interests?)",
        re.IGNORECASE
    )
}

# Extraction d'identifiants et contacts (FR + International)
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b")
PHONE_REGEX = re.compile(r"(?:(?:\+|00)\d{1,3}[\s.-]*)?(?:0\s*[1-9]|\b[1-9])(?:[\s.-]*\d{2}){4}\b")
LINKEDIN_REGEX = re.compile(r"linkedin\.com/in/([a-zA-Z0-9_\-]+)", re.IGNORECASE)
POSTAL_CODE_REGEX = re.compile(r"\b(\d{5})\s+([A-ZÀ-ÿa-z\s-]+)\b")


class CvDocumentParser:
    """
    Parseur documentaire unifié pour CVs PDF.
    Gère la mise en page multi-colonnes via Docling et sécurise le flux via PyPDF.
    """

    _CONVERTER_INSTANCE = None

    def __init__(self):
        if CvDocumentParser._CONVERTER_INSTANCE is None:
            logger.info("⏳ Initialisation du moteur Docling (Layout Model Caching)...")
            hw = get_hardware_profile()
            options = PdfPipelineOptions()
            options.do_ocr = False  # Les CVs PDF textuels n'ont pas besoin d'OCR lourd
            options.do_table_structure = False  # Évite le téléchargement lourd de TableFormer (~1 Go)
            try:
                from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
                acc_device = AcceleratorDevice.CUDA if hw.device == "cuda" else AcceleratorDevice.CPU
                options.accelerator_options = AcceleratorOptions(device=acc_device)
                logger.info(f"⚡ Docling configuré sur {acc_device.value.upper()} (tier={hw.tier}).")
            except Exception as exc:
                logger.debug(f"AcceleratorOptions Docling non disponible ({exc}).")

            CvDocumentParser._CONVERTER_INSTANCE = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(pipeline_options=options)
                }
            )
            logger.info("✅ Moteur Docling prêt pour le parsing de CVs.")
        self.converter = CvDocumentParser._CONVERTER_INSTANCE

    def parse_pdf(self, pdf_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Convertit un fichier CV PDF en Markdown hiérarchisé et segmente ses blocs fonctionnels.

        :param pdf_path: Chemin vers le fichier PDF
        :return: Dictionnaire contenant le texte Markdown, les sections segmentées et les métadonnées
        """
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"Le fichier CV '{path}' n'existe pas.")

        logger.info(f"📄 Analyse du CV : {path.name}...")
        parser_used = "Docling (IBM Layout)"
        raw_markdown = ""
        page_count = 1

        # 1. Tentative d'extraction structurée via Docling (avec verrou & nettoyage VRAM)
        try:
            with GPUModelManager.exclusive_gpu_slot("docling"):
                conv_result = self.converter.convert(path)
            raw_markdown = conv_result.document.export_to_markdown()
            page_count = len(conv_result.document.pages) if hasattr(conv_result.document, "pages") else 1
        except Exception as err:
            logger.warning(f"⚠️ Erreur Docling sur {path.name} ({err}). Bascule sur le fallback PyPDF...")
            parser_used = "PyPDF (Fallback dégradé)"
            raw_markdown, page_count = self._fallback_pypdf(path)

        # Nettoyage cosmétique du Markdown (retrait des balises d'images parasites <!-- image -->)
        clean_md = re.sub(r"<!--\s*image\s*-->", "", raw_markdown)
        clean_md = re.sub(r"\n{3,}", "\n\n", clean_md).strip()

        # Normalisation du lettrage espacé (Kerning) typique des titres de CV graphiques
        clean_md = self._unspace_kerning(clean_md)

        # Fallback Adaptatif OCR : Si le texte extrait est quasi-nul (< 50 chars), le CV est un scan image pur
        if len(clean_md.strip()) < 50:
            logger.info(f"📸 Document scanné / image détecté sur {path.name}. Bascule sur l'OCR adaptatif RapidOCR...")
            ocr_text, ocr_pages = self._fallback_rapidocr(path)
            if len(ocr_text.strip()) > 30:
                parser_used = "RapidOCR (Scan Image Fallback)"
                raw_markdown = ocr_text
                page_count = ocr_pages
                clean_md = self._unspace_kerning(raw_markdown)

        # 2. Extraction des coordonnées et métadonnées de contact
        contact_info = self._extract_contacts(clean_md)

        # 3. Découpage fonctionnel des sections du CV
        sections = self._split_sections(clean_md)

        return {
            "file_name": path.name,
            "file_path": str(path.resolve()),
            "parser_used": parser_used,
            "page_count": page_count,
            "raw_markdown": clean_md,
            "contact_info": contact_info,
            "sections": sections,
        }

    def _unspace_kerning(self, text: str) -> str:
        """
        Détecte et fusionne le lettrage espacé (Kerning) typique des titres de CV graphiques
        Exemples : 'C O M P É T E N C E S' -> 'COMPÉTENCES', 'E X P É R I E N C E' -> 'EXPÉRIENCE'.
        """
        # 1. Remplacement des suites de lettres majuscules espacées
        def _unspace_caps(match):
            return match.group(0).replace(" ", "")

        # Détecte 3 lettres majuscules ou plus séparées par un espace
        cleaned = re.sub(r"\b(?:[A-ZÀ-ÿ]\s+){2,}[A-ZÀ-ÿ]\b", _unspace_caps, text)

        # 2. Nettoyage spécifique de mots parasites découpés (ex: 'Adaptabi l ité' -> 'Adaptabilité')
        cleaned = re.sub(r"(\w+)\s+l\s+(ité|ite|e|a|ier)", r"\1l\2", cleaned, flags=re.IGNORECASE)
        return cleaned

    def _fallback_rapidocr(self, path: Path) -> Tuple[str, int]:
        """Extraction OCR via RapidOCR (ONNX Runtime) pour les CVs scannés / images pures."""
        try:
            import pypdfium2 as pdfium
            from rapidocr import RapidOCR

            pdf = pdfium.PdfDocument(str(path))
            ocr = RapidOCR()
            lines = []
            for page in pdf:
                img = page.render(scale=2).to_pil()
                out = ocr(img)
                if out and out.txts:
                    lines.extend(out.txts)

            ocr_text = "\n\n".join(lines)
            return ocr_text, len(pdf)
        except Exception as e:
            logger.error(f"❌ Échec RapidOCR sur {path}: {e}")
            return "", 0

    def _fallback_pypdf(self, path: Path) -> Tuple[str, int]:
        """Extraction brute via PyPDF en cas de défaillance de Docling."""
        try:
            reader = PdfReader(str(path))
            pages_text = []
            for idx, page in enumerate(reader.pages):
                txt = page.extract_text() or ""
                pages_text.append(f"## Page {idx + 1}\n\n{txt}")
            return "\n\n".join(pages_text), len(reader.pages)
        except Exception as e:
            logger.error(f"❌ Échec total PyPDF sur {path}: {e}")
            return f"# Erreur de lecture\nImpossible d'extraire le texte de {path.name}.", 0

    def _extract_contacts(self, text: str) -> Dict[str, Optional[str]]:
        """Extrait l'email, le téléphone, le profil LinkedIn et la localisation."""
        # Nettoyage préventif des emails contenant des espaces parasites (ex: 'Thomasperset01@gmai l .com')
        normalized_for_email = re.sub(
            r"([a-zA-Z0-9._%+-]+)\s*@\s*([a-zA-Z0-9\s.-]+?)\s*\.\s*([a-zA-Z]{2,7})",
            lambda m: m.group(1).replace(" ", "") + "@" + m.group(2).replace(" ", "") + "." + m.group(3),
            text
        )

        email = None
        email_match = EMAIL_REGEX.search(normalized_for_email)
        if email_match:
            email = email_match.group(0)

        phone = None
        phone_match = PHONE_REGEX.search(text)
        if phone_match:
            phone = re.sub(r"[\s.-]", "", phone_match.group(0))

        linkedin = None
        linkedin_match = LINKEDIN_REGEX.search(text)
        if linkedin_match:
            linkedin = f"https://linkedin.com/in/{linkedin_match.group(1)}"

        location = None
        postal_match = POSTAL_CODE_REGEX.search(text)
        if postal_match:
            city = postal_match.group(2).split("\n")[0].strip()
            city = re.sub(r"(?i)\b(linkedin|permis|tel|tél|email|mail)\b.*", "", city).strip(" ,.-")
            location = f"{city} ({postal_match.group(1)})" if city else postal_match.group(1)

        return {
            "email": email,
            "telephone": phone,
            "linkedin": linkedin,
            "location": location,
        }

    def _split_sections(self, text: str) -> Dict[str, str]:
        """
        Découpe intelligemment le Markdown en blocs de sections thématiques
        en repérant les titres de sections standard français.
        """
        sections: Dict[str, str] = {
            "profil": "",
            "experiences": "",
            "formations": "",
            "competences": "",
            "soft_skills": "",
            "langues": "",
            "interets": "",
            "reste": ""
        }

        # Repérage de toutes les correspondances de titres avec leur position
        matches = []
        for sec_name, pattern in SECTION_PATTERNS.items():
            for m in pattern.finditer(text):
                matches.append((m.start(), m.end(), sec_name, m.group(0)))

        # Tri par ordre d'apparition dans le document
        matches.sort(key=lambda x: x[0])

        if not matches:
            # Si aucun titre standard n'a été reconnu, tout est stocké dans 'reste'
            sections["reste"] = text
            return sections

        # Bloc initial avant le premier titre (souvent le profil / en-tête / objectif)
        first_start = matches[0][0]
        if first_start > 0:
            header_block = text[:first_start].strip()
            sections["profil"] = header_block

        # Remplissage de chaque section entre deux titres consécutifs
        for i, (start, end, sec_name, _) in enumerate(matches):
            next_start = matches[i + 1][0] if i + 1 < len(matches) else len(text)
            content = text[end:next_start].strip()
            if sections[sec_name]:
                sections[sec_name] += "\n\n" + content
            else:
                sections[sec_name] = content

        return sections


# ==============================================================================
# Utilitaires d'ingestion multi-formats (PDF, DOCX, TXT/MD) & profil minimal
# ==============================================================================
import io
import tempfile
from pydantic import BaseModel, Field

SUPPORTED_CV_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MIN_CV_TEXT_LENGTH = 50


class CVParsingError(ValueError):
    """Levée lorsque le CV est illisible, vide ou dans un format non supporté."""


class BasicCandidateProfile(BaseModel):
    """Profil minimal extrait sans LLM (0 hallucination) pour alimenter la table users."""
    full_name: str = Field(default="Candidat")
    email: Optional[str] = None
    phone: Optional[str] = None
    parcours_academique: int = Field(default=0, description="Niveau Bac+X le plus élevé détecté (0 si inconnu)")


def _extract_with_docling(content: bytes, suffix: str) -> Optional[str]:
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        converter = CvDocumentParser._CONVERTER_INSTANCE
        if converter is None:
            converter = CvDocumentParser().converter
        result = converter.convert(tmp_path)
        return result.document.export_to_markdown()
    except Exception as e:
        logger.warning(f"⚠️ Échec Docling ({e}), repli sur l'extracteur léger.")
        return None
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


def _extract_pdf_with_pypdf(content: bytes) -> str:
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
    Convertit un fichier CV brut (PDF, DOCX, TXT, MD) en texte exploitable.

    :raises CVParsingError: format non supporté, fichier vide ou texte non extractible.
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
            "Fournissez un PDF texte, un DOCX ou un fichier texte."
        )
    return text


_BASIC_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_BASIC_PHONE_RE = re.compile(r"(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}")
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
    from src.parsers.gliner_extractor import JobRequirementsHeuristic

    email_match = _BASIC_EMAIL_RE.search(cv_text)
    phone_match = _BASIC_PHONE_RE.search(cv_text)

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


class DoclingCVParser:
    """
    Adaptateur léger de parsing CV (PDF, DOCX, TXT, MD) retournant directement le Markdown brut.
    Compatible avec RecommendationPipeline, RecommendGraph et les modules de retrieval.
    """

    def __init__(self):
        self._doc_parser: Optional[CvDocumentParser] = None

    def _get_converter(self):
        if self._doc_parser is None:
            self._doc_parser = CvDocumentParser()
        return self._doc_parser.converter

    def parse(self, cv_path: Union[str, Path]) -> str:
        path = Path(cv_path)
        if not path.exists():
            raise FileNotFoundError(f"Le fichier CV '{path}' n'existe pas.")
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            if self._doc_parser is None:
                self._doc_parser = CvDocumentParser()
            parsed = self._doc_parser.parse_pdf(path)
            return normalize_cv_text(parsed.get("raw_markdown") or "")
        content = path.read_bytes()
        return extract_cv_text(content, path.name, use_docling=True)

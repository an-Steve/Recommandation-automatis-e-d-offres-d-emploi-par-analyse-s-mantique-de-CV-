"""
src/parsers/profile_extractor.py
Extraction du profil structuré d'un candidat (CandidateProfile) à partir du Markdown d'un CV.

Principe : le LLM local (Ollama) ne fait que ce que le code déterministe ne sait pas faire
(nom, poste visé, compétences, langues, années d'expérience). Tout le reste est calculé sans LLM :
- email et téléphone : regex ;
- niveau d'études : même heuristique Bac+X que pour les offres (échelle identique, donc comparable) ;
- anti-hallucination : un nom, une compétence ou une langue renvoyé par le LLM est gardé
  seulement s'il apparaît mot pour mot dans le CV (même règle « verbatim » que GLiNER pour les offres).

Usage :
    python src/parsers/profile_extractor.py mon_cv.pdf
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import re
import logging
from datetime import date
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field, field_validator, model_validator

from src.parsers.gliner_extractor import JobRequirementsHeuristic
from src.utils.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

MAX_CV_CHARS = 6000  # au-delà, le contexte du petit LLM local est saturé

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?:\+33|0033|0)\s?[1-9](?:[\s.-]?\d{2}){4}")
HEADING_RE = re.compile(r"^#{1,6}\s*(.+)$", re.MULTILINE)
EDUCATION_HEADING_RE = re.compile(r"formation|[eé]ducation|[eé]tudes|dipl[oô]mes?|parcours acad", re.IGNORECASE)
OTHER_HEADING_RE = re.compile(
    r"exp[eé]rience|comp[eé]tence|langue|projet|loisir|centre|contact|certification|stage", re.IGNORECASE
)
SKILLS_HEADING_RE = re.compile(r"comp[eé]tences?|skills|outils|technologies", re.IGNORECASE)
SKILLS_END_RE = re.compile(
    r"exp[eé]rience|formation|[eé]ducation|projet|langue|loisir|centre|contact|certification", re.IGNORECASE
)


EXPERIENCE_HEADING_RE = re.compile(r"exp[eé]rience|parcours pro", re.IGNORECASE)
# Un titre qui commence par un nom de diplôme ferme aussi la section : dans les CV très graphiques, le titre
# « FORMATION » est une image, et les diplômes suivent directement les expériences.
EXPERIENCE_END_RE = re.compile(
    r"formation|projet|comp[eé]tence|langue|loisir|centre|certification|contact"
    r"|^(?:master|licence|bts|dut|doctorat|mba|dipl[oô]me)\b",
    re.IGNORECASE,
)
STUDENT_JOB_RE = re.compile(r"[eé]tudiant|job d'[eé]t[eé]|saisonnier", re.IGNORECASE)
# « 2021 - 2023 », « 2013-17 », « 03/2021 – mars 2023 », « 2024 - Présent »
PERIOD_RE = re.compile(
    r"(?<!\d)(?:\d{1,2}/)?((?:19|20)\d{2})\s*[-–—]\s*(?:\d{1,2}/|[A-Za-zéûÉ]+\.?\s+)?"
    r"((?:19|20)\d{2}|\d{2}(?!\d)|pr[eé]sent|aujourd|actuel|ce jour|en cours)",
    re.IGNORECASE,
)


class CandidateProfile(BaseModel):
    """Profil candidat. Les champs `competences` et `parcours_academique` ont la même forme que ceux des offres."""

    full_name: str = ""
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    target_role: str = Field("", description="Intitulé du poste visé ou titre principal du CV")
    total_experience_years: float = Field(0.0, description="Années d'expérience professionnelle cumulées")
    parcours_academique: int = Field(0, description="Niveau d'études : 0 inconnu, 2 à 5 = Bac+2 à Bac+5, 8 = doctorat")
    competences: List[str] = Field(default_factory=list, description="Compétences techniques et métiers")
    soft_skills: List[str] = Field(default_factory=list, description="Compétences comportementales")
    spoken_languages: List[str] = Field(default_factory=list)
    desired_contract_types: List[str] = Field(default_factory=list, description="Renseigné par l'utilisateur (filtre), pas lu dans le CV")

    @model_validator(mode="before")
    @classmethod
    def _accept_accented_key(cls, data):
        """Le LLM écrit parfois « compétences » avec accent : sans cette règle, la liste serait ignorée."""
        if isinstance(data, dict) and "compétences" in data:
            data.setdefault("competences", data.pop("compétences"))
        return data

    @field_validator("competences", "soft_skills", "spoken_languages", "desired_contract_types", mode="before")
    @classmethod
    def _as_str_list(cls, v):
        """Tolère null, une chaîne seule, ou des éléments non textuels renvoyés par le LLM."""
        if v is None:
            return []
        if isinstance(v, str):
            v = [x for x in re.split(r"[,;\n]", v)]
        return [str(x).strip() for x in v if x is not None and str(x).strip()]

    @field_validator("total_experience_years", mode="before")
    @classmethod
    def _as_float(cls, v):
        try:
            return max(0.0, float(v))
        except (TypeError, ValueError):
            return 0.0

    @field_validator("full_name", "target_role", mode="before")
    @classmethod
    def _as_str(cls, v):
        return "" if v is None else str(v).strip()


SYSTEM_PROMPT = (
    "Tu extrais des informations d'un CV. Réponds uniquement par un objet JSON avec exactement ces clés : "
    "full_name (texte), target_role (texte), location (texte ou null), "
    "total_experience_years (nombre), competences (liste de textes), "
    "soft_skills (liste de textes), spoken_languages (liste de textes). "
    "Recopie les noms, compétences et langues tels qu'ils sont écrits dans le CV. "
    "Chaque compétence est un élément séparé (un seul outil, langage ou domaine), sans titre de catégorie. "
    "competences : tout outil, langage, méthode ou domaine technique. "
    "soft_skills : uniquement des qualités personnelles (autonomie, rigueur, esprit d'équipe...). "
    "location : la ville de résidence, souvent dans l'adresse (ex. « Nanterre (92000) » donne « Nanterre »). "
    "N'invente rien : si une information est absente, mets null, 0 ou une liste vide."
)


SECTION_WORDS_RE = re.compile(
    r"exp[eé]rience|parcours|formation|[eé]ducation|[eé]tudes|dipl[oô]me|comp[eé]tence|skills|outils|"
    r"langue|projet|loisir|centre|contact|certification|stage",
    re.IGNORECASE,
)
# Titre de section écrit en majuscules sans « # », parfois précédé d'un pictogramme lu comme une lettre ou un
# chiffre (« e EXPÉRIENCES », « 0 FORMATION ») : fréquent dans les CV très graphiques.
PLAIN_HEADING_RE = re.compile(r"^(?:\S\s+)?([A-ZÉÈÀÂÊÎÔÛÇ][A-ZÉÈÀÂÊÎÔÛÇ' &/-]{3,35})[ \t]*$", re.MULTILINE)


def _is_section_title(title: str) -> bool:
    """Un vrai titre de section est court. « RESPONSABLE PROJETS MARKETING @CNP-ASSURANCES » est un intitulé de
    poste : il contient « projet » mais ne ferme pas la section expérience."""
    return len(title) <= 40 and "@" not in title and len(title.split()) <= 4


def _headings(markdown: str) -> List[Tuple[int, int, str]]:
    """(début, fin, titre) de chaque titre, dans l'ordre : titres Markdown et titres de section en majuscules."""
    found = [(m.start(), m.end(), m.group(1)) for m in HEADING_RE.finditer(markdown)]
    for m in PLAIN_HEADING_RE.finditer(markdown):
        if SECTION_WORDS_RE.search(m.group(1)):
            found.append((m.start(), m.end(), m.group(1)))
    return sorted(found)


def _section(markdown: str, start_re: re.Pattern, end_re: re.Pattern) -> str:
    """Texte d'une section : du titre qui correspond à start_re jusqu'au prochain titre de section qui correspond à end_re."""
    headings = _headings(markdown)
    for i, (_, h_end, title) in enumerate(headings):
        if _is_section_title(title) and start_re.search(title):
            end = len(markdown)
            for n_start, _, n_title in headings[i + 1:]:
                if _is_section_title(n_title) and end_re.search(n_title):
                    end = n_start
                    break
            return markdown[h_end:end]
    return ""


SKILLS_SYSTEM_PROMPT = (
    "Tu reçois la section « compétences » d'un CV. Réponds uniquement par un objet JSON avec la clé "
    "competences (sans accent, liste de textes). Chaque outil, langage, méthode ou domaine technique est un élément séparé, "
    "sans titre de catégorie. N'en oublie aucun et n'invente rien."
)


def _experience_years(markdown: str) -> Optional[float]:
    """Années d'expérience calculées sur les périodes datées de la section expérience.
    Règles : les périodes qui se chevauchent ne sont comptées qu'une fois ; les jobs étudiants ou saisonniers
    sont ignorés ; une année seule (« 2021 ») n'a pas de durée et n'est pas comptée.
    Retourne None s'il n'y a pas de période exploitable (on garde alors l'estimation du LLM)."""
    section = _section(markdown, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    this_year = date.today().year
    spans = []
    for line in section.splitlines():
        if STUDENT_JOB_RE.search(line):
            continue
        for m in PERIOD_RE.finditer(line):
            start, end = int(m.group(1)), m.group(2).lower()
            if end[0].isdigit():
                end = int(end)
                if end < 100:  # « 2013-17 »
                    end += start // 100 * 100
            else:  # « présent », « actuel »...
                end = this_year
            if 1970 <= start <= end <= this_year:
                spans.append((start, max(end, start + 1)))  # « 2017-2018 » compte au moins 1 an

    total, covered_until = 0, None  # union des périodes
    for start, end in sorted(spans):
        if covered_until is None or start > covered_until:
            total += end - start
            covered_until = end
        elif end > covered_until:
            total += end - covered_until
            covered_until = end
    return float(total) if spans else None


def _split_items(items: List[str]) -> List[str]:
    """Si le LLM renvoie une ligne entière (« Langages : Python, C++ »), retire le titre et sépare les éléments.
    Les virgules à l'intérieur de parenthèses (« Machine Learning (XGB,RdForest) ») ne sont pas des séparateurs."""
    pieces = []
    for item in items:
        item = re.sub(r"^[^:,]{1,50}:\s*", "", item)
        pieces.extend(p.strip() for p in re.split(r",(?![^()]*\))", item) if p.strip())
    return pieces


def _keep_verbatim(items: List[str], text_lower: str) -> List[str]:
    """Garde les éléments présents mot pour mot dans le CV, sans doublon, ordre conservé.
    Frontière de mot : « R », « C » ou « Go » ne sont pas validés par n'importe quelle lettre du texte."""
    seen, kept = set(), []
    for item in items:
        key = item.lower()
        if key not in seen and re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text_lower):
            seen.add(key)
            kept.append(item)
    return kept


class ProfileExtractor:
    """Transforme le Markdown d'un CV en CandidateProfile en combinant GLiNER (haute performance, 150ms) et LLM/Règles."""

    def __init__(self, client: Optional[OllamaClient] = None, model: Optional[str] = None, use_gliner: bool = True):
        self.client = client or OllamaClient()
        self.model = model  # None = LLM_EXTRACTION_MODEL du fichier .env
        self.use_gliner = use_gliner
        self._gliner = None

    def _get_gliner(self):
        if self._gliner is None:
            try:
                from src.parsers.gliner_extractor import GlinerSkillExtractor, DEFAULT_MODEL_NAME
                self._gliner = GlinerSkillExtractor.get_instance(DEFAULT_MODEL_NAME)
            except Exception as e:
                logger.warning(f"GLiNER non disponible ({e}), repli sur LLM.")
                self.use_gliner = False
        return self._gliner

    def _ask(self, prompt: str, system_prompt: str, retries: int = 1) -> Optional[CandidateProfile]:
        """Appel LLM avec `retries` nouvelle(s) tentative(s) ; None si toutes échouent (Ollama arrêté, JSON invalide...)."""
        for attempt in range(retries + 1):
            try:
                return self.client.generate_structured(
                    prompt=prompt,
                    schema=CandidateProfile,
                    system_prompt=system_prompt,
                    model=self.model,
                    num_ctx=4096,
                    num_predict=1024,  # une longue liste de compétences ne doit pas être coupée
                )
            except Exception as e:
                logger.warning(f"⚠️ Extraction LLM échouée (tentative {attempt + 1}/{retries + 1}) : {e}")
        return None

    def _extract_name_and_role_heuristics(self, text: str) -> Tuple[str, str]:
        """Extrait le nom et le poste visé depuis les premières lignes du document (en ignorant les titres de sections)."""
        lines = [line.strip("#* \t\r") for line in text.split("\n") if line.strip()]
        name, role = "", ""
        section_noise = (
            "curriculum", "resume", "profil", "coordonnées", "coordonnees", "contact",
            "email", "@", "expérience", "experience", "formation", "compétence",
            "competence", "éducation", "education", "langue", "loisir", "intérêt",
            "interet", "projet", "certification", "linkedin", "github", "http",
        )
        for line in lines[:14]:
            lower = line.lower()
            if _is_section_title(line) or any(k in lower for k in section_noise):
                continue
            if not name and len(line.split()) in (2, 3, 4) and len(line) < 40 and not any(c in line for c in ":;/|"):
                name = line
                continue
            if not role and line and 4 <= len(line) < 75 and not any(c in line for c in "@"):
                role = line
                break
        return name, role

    def extract(self, markdown: str) -> CandidateProfile:
        text = markdown.strip()
        if not text:
            raise ValueError("CV vide : rien à extraire.")
        text_lower = text.lower()

        profile = CandidateProfile()

        # 1. Extraction rapide GLiNER (Recommandée : instantané ~150ms, sans dépendance Ollama)
        if self.use_gliner:
            gliner = self._get_gliner()
            if gliner is not None:
                try:
                    # Découpage en fenêtres de ~1000 caractères (évite la troncature DeBERTa 384 tokens)
                    chunk_size, step = 1000, 850
                    chunks = [text[i : i + chunk_size] for i in range(0, min(len(text), 6500), step)] or [text]
                    seen_skills = set()
                    extracted_skills = []
                    for chunk in chunks:
                        skills_raw = gliner.extract_skills(chunk, threshold=0.35, max_chars=chunk_size)
                        items = list(skills_raw.keys()) if isinstance(skills_raw, dict) else list(skills_raw or [])
                        for sk in items:
                            key = sk.strip().lower()
                            if key and key not in seen_skills:
                                seen_skills.add(key)
                                extracted_skills.append(sk.strip())
                    profile.competences = extracted_skills
                    
                    # Détection heuristique du nom et du poste
                    h_name, h_role = self._extract_name_and_role_heuristics(text)
                    profile.full_name = h_name
                    profile.target_role = h_role
                    logger.info(f"⚡ Extraction GLiNER réussie ({len(profile.competences)} compétences extraites en millisecondes).")
                except Exception as e:
                    logger.warning(f"Erreur extraction GLiNER ({e}), repli sur LLM.")

        # 2. Si compétences non extraites par GLiNER, repli sur le LLM Ollama
        if not profile.competences:
            prompt = f"Date du jour : {date.today().isoformat()}\n\nCV :\n{text[:MAX_CV_CHARS]}"
            llm_prof = self._ask(prompt, SYSTEM_PROMPT)
            if llm_prof is not None:
                profile = llm_prof
            else:
                logger.warning("⚠️ LLM indisponible : utilisation de l'extraction heuristique pure.")

        # 3. Garde-fou anti-hallucination : uniquement du texte présent dans le CV
        profile.competences = _keep_verbatim(_split_items(profile.competences), text_lower)
        profile.soft_skills = _keep_verbatim(_split_items(profile.soft_skills), text_lower)
        profile.spoken_languages = _keep_verbatim(profile.spoken_languages, text_lower)
        if profile.full_name and profile.full_name.lower() not in text_lower:
            profile.full_name = ""
        if profile.location and profile.location.lower() not in text_lower:
            profile.location = None

        # 4. Ce que le code déduit seul, sans LLM
        email = EMAIL_RE.search(text)
        phone = PHONE_RE.search(text)
        profile.email = email.group(0) if email else profile.email
        profile.phone = phone.group(0).strip() if phone else profile.phone
        education = _section(text, EDUCATION_HEADING_RE, OTHER_HEADING_RE)
        if not education:
            education = text.replace(_section(text, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE), "")
        profile.parcours_academique = JobRequirementsHeuristic.extract_diploma(education)
        years = _experience_years(text)
        if years is not None:
            profile.total_experience_years = years
        profile.desired_contract_types = []  # choix du candidat dans l'interface, jamais déduit du CV

        return profile


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/parsers/profile_extractor.py <cv.pdf|cv.docx|cv.md> [modèle Ollama]")

    source = Path(sys.argv[1])
    if source.suffix.lower() == ".md":
        cv_markdown = source.read_text(encoding="utf-8")
    else:
        from src.parsers.docling_parser import DoclingCVParser
        cv_markdown = DoclingCVParser().parse(source)

    extractor = ProfileExtractor(model=sys.argv[2] if len(sys.argv) > 2 else None)
    print(extractor.extract(cv_markdown).model_dump_json(indent=2))

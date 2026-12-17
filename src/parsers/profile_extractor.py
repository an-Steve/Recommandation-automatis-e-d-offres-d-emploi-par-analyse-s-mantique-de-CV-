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
from typing import Dict, List, Optional, Tuple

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
LANG_HEADING_RE = re.compile(r"^langues?", re.IGNORECASE)
CERT_HEADING_RE = re.compile(r"^certifications?", re.IGNORECASE)
OTHER_EXP_KEYWORDS_RE = re.compile(
    r"pr[eé]parateur\s+de\s+commandes|int[eé]rim(?:aire)?|manutention|caissier|vendeur|livreur|serveur|restauration|magasinier|cariste|h[oô]te(?:sse)?",
    re.IGNORECASE,
)
CONTRACT_IN_CV_RE = re.compile(
    r"\b(CDI|CDD|Alternance|Apprentissage|Contrat\s+(?:de\s+)?professionnalisation|Contrat\s+d['’]apprentissage|Stage|Freelance)\b",
    re.IGNORECASE,
)
CONTRACT_INTENT_RE = re.compile(
    r"(?:recherche(?:\s+(?:un|une|d['’]))?|souhaite(?:\s+(?:un|une))?|disponible\s+pour\s+(?:un|une)|en\s+quête\s+d['’](?:un|une)|poste\s+(?:en|de)|contrat\s+(?:en|de))\s*"
    r"(CDI|CDD|Alternance|Apprentissage|Stage|Freelance)\b",
    re.IGNORECASE,
)
LOCATION_LINE_RE = re.compile(
    r"\b(Paris(?:\s*,\s*[ÎI]le-de-France)?|Lyon|Marseille|Toulouse|Bordeaux|Lille|Nantes|Nice|Strasbourg|Montpellier|Rennes|Grenoble|Nanterre|[ÎI]le-de-France)\b",
    re.IGNORECASE,
)
LANG_LEVEL_RE = re.compile(
    r"(Français|Fran[çc]ais|Anglais|Espagnol|Allemand|Italien|Portugais|Arabe|Tamoul|Chinois|Mandarin|Japonais|Russe)"
    r"\s*(?:[:\-–(]\s*([A-C][12]|Natif|Langue\s+maternelle|Courant|Bilingue|Interm[eé]diaire|Notions|Scolaire)\s*\)?)?",
    re.IGNORECASE,
)
VOLUNTEER_RE = re.compile(r"b[eé]n[eé]vol|associatif|association|volontariat|humanitaire", re.IGNORECASE)
EDUCATION_LINE_RE = re.compile(
    r"\b(?:bac\s*\+?\s*\d|sti2d|baccalaur[eé]at|licence|master|but\b|dut\b|bts\b|doctorat|mba|dipl[oô]me|[eé]cole d'ing[eé]nieur|universit[eé]|lyc[eé]e)\b",
    re.IGNORECASE,
)
ALTERNANCE_RE = re.compile(r"alternance|apprenti(?:ssage)?|contrat\s+pro", re.IGNORECASE)
STAGE_RE = re.compile(r"\bstage\b|stagiaire|\bintern(?:ship)?\b", re.IGNORECASE)

MONTH_MAP = {
    "janv": 1, "janvier": 1, "jan": 1,
    "fev": 2, "fevr": 2, "fév": 2, "févr": 2, "fevrier": 2, "février": 2, "feb": 2,
    "mar": 3, "mars": 3,
    "avr": 4, "avril": 4, "apr": 4,
    "mai": 5, "may": 5,
    "juin": 6, "jun": 6,
    "juil": 7, "juillet": 7, "jul": 7,
    "aout": 8, "août": 8, "aug": 8,
    "sept": 9, "septembre": 9, "sep": 9,
    "oct": 10, "octobre": 10,
    "nov": 11, "novembre": 11,
    "dec": 12, "déc": 12, "decembre": 12, "décembre": 12,
}

# « 2021 - 2023 », « 2013-17 », « 03/2021 – mars 2023 », « Oct. 2026 - Sept. 2027 », « 2024 - Présent »
PERIOD_RE = re.compile(
    r"(?<!\d)(?:(?P<sm>\d{1,2})/|(?P<sm_name>[A-Za-zéûÉÛ]+)\.?\s+)?(?P<sy>(?:19|20)\d{2})"
    r"\s*[-–—]\s*"
    r"(?:(?P<em>\d{1,2})/|(?P<em_name>[A-Za-zéûÉÛ]+)\.?\s+)?(?P<ey>(?:19|20)\d{2}|\d{2}(?!\d)|pr[eé]sent|aujourd(?:'hui)?|actuel(?:le)?|ce\s+jour|en\s+cours)",
    re.IGNORECASE,
)

DIPLOMA_OR_CERT_IN_SKILLS_RE = re.compile(
    r"^(?:sti2d|bac(?:\s*\+?\s*\d)?|baccalaur[eé]at|brevet|toeic|toefl|ielts|ket|pet|fce|cae|voltaire|pix)$",
    re.IGNORECASE,
)
CERTIFICATION_RE = re.compile(
    r"\b(?:TOEIC|TOEFL|IELTS|KET|PET|FCE|CAE|Projet\s+Voltaire|Voltaire|PIX|AWS\s+Certified[^,\n;]*|Azure\s+Fundamentals|AZ-\d{3}|CCNA)\b(?:\s*\([^)]+\)|\s+\d{3,4})?",
    re.IGNORECASE,
)
STUDENT_JOB_RE = re.compile(r"[eé]tudiant|job d'[eé]t[eé]|saisonnier", re.IGNORECASE)
AVAILABILITY_EXT_RE = re.compile(
    r"(?:"
    r"disponibilit[eé]\s*[:\-–]?\s*[^\n,|;]{2,40}"
    r"|dispo(?:nible)?\s*[:\-–]?\s*[^\n,|;]{2,40}"
    r"|d[eè]s\s+(?:maintenant|que\s+possible|imm[eé]diatement|(?:janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)(?:\s+\d{4})?)"
    r"|[aà]\s+partir\s+d[e'u]\s*[^\n,|;]{3,40}"
    r"|(?:pour|rentr[eé]e)\s+(?:janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)\s+\d{4}"
    r")",
    re.IGNORECASE,
)
ROLE_LABEL_RE = re.compile(
    r"^(?:poste\s+(?:vis[eé]|recherch[eé])|titre\s+du\s+poste|objectif(?:\s+professionnel)?|profil)\s*[:\-–]\s*(.+)$",
    re.IGNORECASE,
)
ROLE_KEYWORD_RE = re.compile(
    r"\b(?:d[eé]veloppeur|ing[eé]nieur|data\s+(?:scientist|analyst|engineer)|alternant|stagiaire|"
    r"consultant|chef\s+de\s+projet|product\s+(?:owner|manager)|architecte|technicien|"
    r"developer|engineer|scientist|analyst|devops|full[\s-]?stack|back[\s-]?end|front[\s-]?end|"
    r"administrateur|designer|scrum\s+master)\b",
    re.IGNORECASE,
)


class CandidateProfile(BaseModel):
    """Profil candidat. Les champs `competences` et `parcours_academique` ont la même forme que ceux des offres."""

    full_name: str = ""
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    domain: Optional[str] = None
    target_role: str = Field("", description="Intitulé du poste visé ou titre principal du CV")
    cv_contract_type: Optional[str] = None
    availability_date: Optional[str] = None
    education_detail: Optional[str] = None
    education_in_progress: bool = False
    experience_breakdown: Dict[str, float] = Field(default_factory=dict)
    other_experiences: List[str] = Field(default_factory=list)
    total_experience_years: float = Field(0.0, description="Années d'expérience professionnelle cumulées")
    parcours_academique: int = Field(0, description="Niveau d'études : 0 inconnu, 2 à 5 = Bac+2 à Bac+5, 8 = doctorat")
    competences: List[str] = Field(default_factory=list, description="Compétences techniques et métiers")
    soft_skills: List[str] = Field(default_factory=list, description="Compétences comportementales")
    spoken_languages: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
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


def _parse_month(num_str: Optional[str], name_str: Optional[str], default_month: int) -> int:
    if num_str and num_str.isdigit():
        m = int(num_str)
        if 1 <= m <= 12:
            return m
    if name_str:
        key = name_str.strip().lower().rstrip(".")
        for prefix, m in MONTH_MAP.items():
            if key.startswith(prefix):
                return m
    return default_month


def _experience_details(markdown: str) -> Tuple[Optional[float], Dict[str, float], List[str]]:
    """Calcule les années d'expérience tech réelles (en mois) et la répartition alternance / stages / emplois.
    Sépare les autres expériences non-tech (intérim, préparateur de commandes...).
    Ignore les études, le bénévolat, les jobs étudiants et les mois futurs non commencés."""
    section = _section(markdown, EXPERIENCE_HEADING_RE, EXPERIENCE_END_RE)
    if not section:
        return None, {}, []

    today = date.today()
    today_ym = today.year * 12 + today.month

    all_spans: List[Tuple[int, int]] = []
    buckets: Dict[str, List[Tuple[int, int]]] = {"alternance": [], "stages": [], "emplois": []}
    other_exps: List[str] = []

    current_bucket = "emplois"
    current_ignore = False
    current_is_other = False

    for line in section.splitlines():
        stripped = line.strip("#*•- \t\r")
        if not stripped:
            continue

        # Détecter si cette ligne ouvre un nouveau poste / contexte
        has_period = bool(PERIOD_RE.search(stripped))
        if VOLUNTEER_RE.search(stripped) or STUDENT_JOB_RE.search(stripped) or EDUCATION_LINE_RE.search(stripped):
            current_ignore = True
            current_is_other = False
            if not has_period:
                continue
        elif OTHER_EXP_KEYWORDS_RE.search(stripped):
            current_ignore = False
            current_is_other = True
            if stripped not in other_exps:
                other_exps.append(stripped)
        elif not has_period and len(stripped) <= 100 and not stripped.startswith(("-", "•")):
            # Nouveau titre de poste sans date sur la même ligne
            current_ignore = False
            current_is_other = False
            if ALTERNANCE_RE.search(stripped):
                current_bucket = "alternance"
            elif STAGE_RE.search(stripped):
                current_bucket = "stages"
            else:
                current_bucket = "emplois"
            continue

        if current_ignore or current_is_other:
            continue

        if ALTERNANCE_RE.search(stripped):
            bucket = "alternance"
        elif STAGE_RE.search(stripped):
            bucket = "stages"
        else:
            bucket = current_bucket

        matches = list(PERIOD_RE.finditer(stripped))
        for m in matches:
            sy = int(m.group("sy"))
            sm = _parse_month(m.group("sm"), m.group("sm_name"), 1)
            ey_raw = m.group("ey").lower()
            if ey_raw[0].isdigit():
                ey = int(ey_raw)
                if ey < 100:
                    ey += (sy // 100) * 100
                em = _parse_month(m.group("em"), m.group("em_name"), 12)
            else:
                ey, em = today.year, today.month

            start_ym = sy * 12 + sm
            end_ym = min(ey * 12 + em, today_ym)
            if sy < 1970 or start_ym > today_ym or end_ym < start_ym:
                continue

            span = (start_ym, end_ym + 1)
            all_spans.append(span)
            buckets[bucket].append(span)

    if not all_spans:
        return None, {}, other_exps

    def _union_months(spans: List[Tuple[int, int]]) -> int:
        total_m, covered = 0, None
        for s, e in sorted(spans):
            if covered is None or s > covered:
                total_m += e - s
                covered = e
            elif e > covered:
                total_m += e - covered
                covered = e
        return total_m

    total_years = round(_union_months(all_spans) / 12.0, 1)
    breakdown = {
        k: round(_union_months(v) / 12.0, 1)
        for k, v in buckets.items()
        if v
    }
    return total_years, breakdown, other_exps


def _experience_years(markdown: str) -> Optional[float]:
    years, _, _ = _experience_details(markdown)
    return years


def _is_non_role_line(line: str) -> bool:
    """Rejette les lignes qui ne sont pas un intitulé de métier (dates, disponibilité, téléphone, URL...)."""
    if not line:
        return True
    if PERIOD_RE.search(line) or EMAIL_RE.search(line) or PHONE_RE.search(line):
        return True
    lower = line.lower()
    if any(k in lower for k in ("http", "www.", "disponib", "à partir d", "a partir d", "mobilité", "permis ")):
        return True
    if sum(c.isalpha() for c in line) < 4:
        return True
    return False


def _extract_education_info(education_text: str) -> Tuple[Optional[str], bool]:
    today_year = date.today().year
    in_progress = False
    best_line = None
    for line in education_text.splitlines():
        clean = line.strip("#*•- \t\r")
        if 6 <= len(clean) <= 140 and EDUCATION_LINE_RE.search(clean):
            if best_line is None:
                best_line = clean
            if "en cours" in clean.lower() or re.search(rf"\b(?:{today_year}|{today_year + 1})\b", clean):
                in_progress = True
    return best_line, in_progress


def _extract_certifications(text: str) -> List[str]:
    seen, found = set(), []
    cert_section = _section(text, CERT_HEADING_RE, OTHER_HEADING_RE)
    if cert_section:
        for line in cert_section.splitlines():
            clean = line.strip("#*•- \t\r")
            if 2 <= len(clean) <= 100:
                key = clean.lower()
                if key not in seen:
                    seen.add(key)
                    found.append(clean)
    for m in CERTIFICATION_RE.finditer(text):
        val = m.group(0).strip()
        key = val.lower()
        if key not in seen and not any(key in existing for existing in seen):
            seen.add(key)
            found.append(val)
    return found


def _extract_languages(text: str) -> List[str]:
    lang_section = _section(text, LANG_HEADING_RE, OTHER_HEADING_RE) or text
    seen, found = set(), []
    for m in LANG_LEVEL_RE.finditer(lang_section):
        lang = m.group(1).strip().capitalize()
        level = m.group(2).strip() if m.group(2) else None
        key = lang.lower()
        if key not in seen:
            seen.add(key)
            found.append(f"{lang} ({level})" if level else lang)
    return found


def _extract_location(text: str) -> Optional[str]:
    header = "\n".join(text.splitlines()[:18])
    m = LOCATION_LINE_RE.search(header)
    if m:
        return m.group(0).strip()
    return None


def _normalize_contract_label(raw: str) -> str:
    low = raw.lower()
    if "alternance" in low or "apprentissage" in low or "professionnalisation" in low:
        return "Alternance"
    if "stage" in low:
        return "Stage"
    if "freelance" in low:
        return "Freelance"
    return raw.upper()


def _extract_availability_and_contract(text: str) -> Tuple[Optional[str], Optional[str]]:
    header = "\n".join(text.splitlines()[:40])
    avail_m = AVAILABILITY_EXT_RE.search(header) or AVAILABILITY_EXT_RE.search(text)
    avail = avail_m.group(0).strip(" .:-|") if avail_m else None
    contract_m = CONTRACT_IN_CV_RE.search(header) or CONTRACT_INTENT_RE.search(text)
    contract = _normalize_contract_label(contract_m.group(1)) if contract_m else None
    return avail, contract


def _infer_domain(target_role: str, competences: List[str], text: str) -> Optional[str]:
    combined = f"{target_role} {' '.join(competences)} {text[:3000]}".lower()
    if re.search(
        r"\b(?:ia|ml|nlp|llm|rag|data\s+scienc\w*|data\s+analyst\w*|data\s+engineer\w*)\b"
        r"|intelligence\s+artificielle|machine\s+learning|deep\s+learning",
        combined,
    ):
        return "Data & Intelligence Artificielle"
    if re.search(
        r"\b(?:d[eé]veloppeu\w*|software|full[\s-]?stack|back[\s-]?end|front[\s-]?end|web|react|angular|vue|python|java|typescript|javascript)\b"
        r"|d[eé]veloppement\s+logiciel|informatique",
        combined,
    ):
        return "Développement logiciel & Web"
    if re.search(
        r"cybers[eé]curit[eé]|\b(?:devops|cloud|docker|kubernetes|aws|azure|gcp|r[eé]seaux?|syst[eè]mes?)\b",
        combined,
    ):
        return "Systèmes, Réseaux & Cloud"
    if re.search(r"\b(?:finance|comptabilit[eé]|audit|contr[oô]le\s+de\s+gestion|banque)\b", combined):
        return "Finance & Gestion"
    if re.search(r"\b(?:marketing|communication|seo|sea|growth|community\s+manager)\b", combined):
        return "Marketing & Communication"
    if re.search(r"\b(?:rh|ressources\s+humaines|recrutement|talent\s+acquisition)\b", combined):
        return "Ressources Humaines"
    return None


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
            "curriculum", "resume", "coordonnées", "coordonnees", "contact",
            "email", "@", "expérience", "experience", "formation", "compétence",
            "competence", "éducation", "education", "langue", "loisir", "intérêt",
            "interet", "projet", "certification", "linkedin", "github", "http",
        )
        for line in lines[:25]:
            lower = line.lower()
            label_match = ROLE_LABEL_RE.match(line)
            if label_match:
                candidate_role = label_match.group(1).split("|")[0].strip(" -–:")
                if 4 <= len(candidate_role) < 85 and not _is_non_role_line(candidate_role):
                    role = role or candidate_role
                    continue
            if _is_section_title(line) or any(k in lower for k in section_noise):
                continue
            if not name and len(line.split()) in (2, 3, 4) and len(line) < 40 and not any(c in line for c in ":;/|"):
                name = line
                continue
            if not role:
                candidate = line.split("|")[0].strip()
                if 4 <= len(candidate) < 85 and not _is_non_role_line(candidate):
                    role = candidate
                    if name:
                        break
        if not role:
            for line in lines[:35]:
                if _is_section_title(line) or PERIOD_RE.search(line):
                    continue
                candidate = line.split("|")[0].strip(" -–:")
                if 4 <= len(candidate) < 85 and ROLE_KEYWORD_RE.search(candidate) and not _is_non_role_line(candidate):
                    role = candidate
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
        profile.competences = [
            s for s in _keep_verbatim(_split_items(profile.competences), text_lower)
            if not DIPLOMA_OR_CERT_IN_SKILLS_RE.match(s)
        ]
        profile.soft_skills = _keep_verbatim(_split_items(profile.soft_skills), text_lower)
        profile.spoken_languages = _keep_verbatim(profile.spoken_languages, text_lower)
        if _is_non_role_line(profile.target_role):
            profile.target_role = ""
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
        edu_detail, edu_in_progress = _extract_education_info(education)
        profile.education_detail = edu_detail
        profile.education_in_progress = edu_in_progress
        profile.certifications = _extract_certifications(text)
        if not profile.spoken_languages:
            profile.spoken_languages = _extract_languages(text)
        if not profile.location:
            profile.location = _extract_location(text)
        avail, cv_contract = _extract_availability_and_contract(text)
        profile.availability_date = avail
        profile.cv_contract_type = cv_contract
        profile.domain = _infer_domain(profile.target_role, profile.competences, text)
        years, breakdown, other_exps = _experience_details(text)
        if years is not None:
            profile.total_experience_years = years
            profile.experience_breakdown = breakdown
        profile.other_experiences = other_exps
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

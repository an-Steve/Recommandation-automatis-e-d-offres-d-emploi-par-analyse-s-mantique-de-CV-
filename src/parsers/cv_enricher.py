"""
src/parsers/cv_enricher.py
Orchestrateur du parsing et de l'enrichissement de CVs pour la Phase 2.
Intègre :
1. Extraction Docling (Mise en page, Markdown, sections)
2. Sauvegarde sur disque de la couche Bronze/Silver (data/processed/cvs/markdown)
3. Extraction d'entités Zero-Shot via GLiNER (Compétences techniques et qualités)
4. Heuristiques d'expérience et diplôme (Bac+X, durées d'expériences)
5. Modélisation et validation Pydantic (CandidateProfile)
6. Sauvegarde et mise en cache disque (data/processed/cvs/json)
"""

import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Union, Dict, Any, List, Tuple

from src.parsers.candidate_profile import CandidateProfile
from src.parsers.docling_parser import CvDocumentParser
from src.parsers.gliner_extractor import (
    GlinerSkillExtractor,
    JobRequirementsHeuristic,
    DEFAULT_MODEL_NAME
)

logger = logging.getLogger(__name__)

# Répertoires de destination standardisés (Architecture Bronze / Silver)
PROCESSED_BASE_DIR = Path("data/processed/cvs")
MARKDOWN_DIR = PROCESSED_BASE_DIR / "markdown"
JSON_DIR = PROCESSED_BASE_DIR / "json"


def _sanitize_slug(text: str) -> str:
    """Génère un identifiant / slug propre et utilisable comme nom de fichier."""
    slug = re.sub(r"[^\w\-_]", "_", text.lower())
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "candidat_inconnu"


class CvEnricher:
    """
    Enrichisseur de profil candidat combinant analyse documentaire et NLP d'extraction.
    Gère la persistance sur disque et le rechargement depuis le cache JSON pour des performances optimales.
    """

    def __init__(
        self,
        doc_parser: Optional[CvDocumentParser] = None,
        skill_extractor: Optional[GlinerSkillExtractor] = None,
        output_markdown_dir: Path = MARKDOWN_DIR,
        output_json_dir: Path = JSON_DIR
    ):
        self.doc_parser = doc_parser or CvDocumentParser()
        self.skill_extractor = skill_extractor or GlinerSkillExtractor.get_instance(DEFAULT_MODEL_NAME)
        self.md_dir = Path(output_markdown_dir)
        self.json_dir = Path(output_json_dir)

        # Garantir l'existence des répertoires de stockage sur disque
        self.md_dir.mkdir(parents=True, exist_ok=True)
        self.json_dir.mkdir(parents=True, exist_ok=True)

    def process_cv_file(
        self,
        pdf_path: Union[str, Path],
        secteur: Optional[str] = None,
        force_reprocess: bool = False
    ) -> CandidateProfile:
        """
        Traite un fichier CV PDF complet :
        1. Vérifie le cache local (data/processed/cvs/json/<slug>.json).
        2. Extrait le texte via Docling et persiste le Markdown sur disque.
        3. Extrait les entités via GLiNER et calcule l'expérience et le diplôme.
        4. Valide le schéma CandidateProfile et l'enregistre en JSON.

        :param pdf_path: Chemin du fichier CV PDF
        :param secteur: Secteur d'activité ciblé
        :param force_reprocess: Si True, force le ré-échantillonnage complet sans cache
        :return: Instance CandidateProfile validée
        """
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"Le fichier CV '{path}' n'existe pas.")

        candidate_id = _sanitize_slug(path.stem)
        cache_json_file = self.json_dir / f"{candidate_id}.json"
        cache_md_file = self.md_dir / f"{candidate_id}.md"

        # 1. Vérification du cache disque
        if not force_reprocess and cache_json_file.exists():
            logger.info(f"⚡ Chargement depuis le cache disque : {cache_json_file.name}")
            try:
                with open(cache_json_file, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                return CandidateProfile(**cached_data)
            except Exception as e:
                logger.warning(f"Impossible de lire le cache {cache_json_file} ({e}), ré-exécution...")

        logger.info(f"🚀 Traitement complet du CV : {path.name}...")

        # 2. Conversion documentaire Docling
        parsed_doc = self.doc_parser.parse_pdf(path)
        clean_markdown = parsed_doc["raw_markdown"]
        sections = parsed_doc["sections"]
        contacts = parsed_doc["contact_info"]

        # Sauvegarde de la couche Markdown sur disque
        try:
            with open(cache_md_file, "w", encoding="utf-8") as f:
                f.write(clean_markdown)
            logger.info(f"💾 Markdown sauvegardé : {cache_md_file}")
        except Exception as e:
            logger.warning(f"Erreur lors de la sauvegarde Markdown ({e})")

        # 3. Extraction heuristique des métadonnées candidates (Nom, Poste visé, Domaine, Contrat)
        nom = self._extract_candidate_name(path.stem, clean_markdown)
        poste_cible, domaine_cible, type_contrat = self._extract_objective_and_contract(clean_markdown, sections)

        # 4. Détection du niveau de diplôme et des années d'expérience
        diplome = self._detect_diploma(sections, clean_markdown)
        experience_years = self._calculate_experience_years(sections, clean_markdown)

        # 5. Extraction GLiNER des compétences techniques et qualités
        text_for_skills = self._prepare_text_for_gliner(sections, clean_markdown)
        extracted_skills = self.skill_extractor.extract_skills(
            text=text_for_skills,
            secteur=secteur,
            threshold=0.38,
            max_chars=2500
        )

        # Séparation rigoureuse hard / soft skills
        hard_skills, soft_skills = self._split_hard_soft(
            extracted_skills,
            soft_section_text=sections.get("soft_skills", "")
        )
        all_skills = sorted(list(set(hard_skills + soft_skills)))

        # 6. Synthèse du parcours
        resume_parcours = sections.get("experiences") or sections.get("profil") or clean_markdown[:800]

        # 7. Création et validation Pydantic
        profile = CandidateProfile(
            id=candidate_id,
            nom=nom,
            email=contacts.get("email"),
            telephone=contacts.get("telephone"),
            linkedin=contacts.get("linkedin"),
            location=contacts.get("location"),
            poste_cible=poste_cible,
            domaine_cible=domaine_cible,
            type_contrat_cible=type_contrat,
            secteur_cible=secteur,
            niveau_etude_max=diplome,
            annees_experience_totale=experience_years,
            hard_skills=hard_skills,
            soft_skills=soft_skills,
            competences_totales=all_skills,
            sections_brutes=sections,
            resume_parcours=resume_parcours,
            source_file=path.name
        )

        # 8. Sauvegarde du profil JSON sur disque (Couche Silver)
        try:
            with open(cache_json_file, "w", encoding="utf-8") as f:
                f.write(profile.model_dump_json(indent=2))
            logger.info(f"💾 Profil JSON sauvegardé : {cache_json_file}")
        except Exception as e:
            logger.warning(f"Erreur lors de la sauvegarde JSON ({e})")

        return profile

    def _extract_candidate_name(self, file_stem: str, markdown: str) -> Optional[str]:
        """Extrait le nom du candidat soit depuis le nom du fichier soit depuis le haut du document."""
        # Souvent formaté 'CV_NomPrenom' ou 'Nom_Prenom'
        clean_stem = re.sub(r"(?i)^cv[-_]?", "", file_stem).replace("_", " ").strip()
        # Séparation CamelCase si présent (ex: AhounouEvrard -> Ahounou Evrard)
        spaced_stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", clean_stem)
        if spaced_stem and len(spaced_stem) >= 3:
            return spaced_stem

        # Recherche de la première ligne Markdown non vide
        lines = [line.strip("#* \t\n") for line in markdown.split("\n") if line.strip()]
        if lines:
            first_line = lines[0]
            if len(first_line.split()) in (2, 3, 4) and not any(k in first_line.lower() for k in ["curriculum", "resume", "cv", "profil"]):
                return first_line
        return spaced_stem or None

    def _detect_target_contract(self, markdown: str) -> str:
        """Détecte le type de contrat souhaité par le candidat (Alternance, Stage, CDI, CDD ou Indifférent)."""
        lower = markdown.lower()[:2500]
        if re.search(r"\b(?:alternan(?:ce|t)|apprentissage|contrat\s+pro(?:fessionnalisation)?)\b", lower):
            return "Alternance"
        if re.search(r"\b(?:stage|stagiaire|internship|intern)\b", lower):
            return "Stage"
        if re.search(r"\b(?:cdi|durée\s+indéterminée|full[- ]time)\b", lower):
            return "CDI"
        if re.search(r"\b(?:cdd|durée\s+déterminée)\b", lower):
            return "CDD"
        return "Indifférent"

    def _extract_objective_and_contract(self, markdown: str, sections: Dict[str, str]) -> Tuple[str, Optional[str], str]:
        """
        Extrait avec précision le couple [Contrat + Domaine / Métier] explicité par le candidat.
        Exemples :
          - 'Recherche d'alternance en administration systèmes & réseaux'
            -> poste: 'Alternance en administration systèmes & réseaux', domaine: 'administration systèmes & réseaux', contrat: 'Alternance'
          - 'Alternance en cybersécurité'
            -> poste: 'Alternance en cybersécurité', domaine: 'cybersécurité', contrat: 'Alternance'
          - 'CDI en réseau et télécoms'
            -> poste: 'CDI en réseau et télécoms', domaine: 'réseau et télécoms', contrat: 'CDI'
          - 'Web Developer'
            -> poste: 'Web Developer', domaine: 'Web Developer', contrat: 'Indifférent'
        """
        lines = [line.strip() for line in markdown.split("\n") if line.strip()]
        ignore_words = {
            "contact", "contactez", "coordonnées", "coordonnees", "curriculum", "resume", "cv",
            "adresse", "téléphone", "telephone", "mail", "email", "permis", "mobilité", "mobilite",
            "véhicule", "vehicule", "france", "algeria", "algérie", "github", "linkedin", "portfolio"
        }

        def _is_junk(text: str) -> bool:
            lower = text.lower()
            if any(ign in lower for ign in ignore_words):
                return True
            if "@" in text or "http" in lower or "www." in lower or ".com" in lower:
                return True
            digits_only = re.sub(r"[^\d]", "", text)
            if len(digits_only) >= 8:
                return True
            if len(re.sub(r"[^\w]", "", text)) < 4:
                return True
            return False

        # Pattern 1 : Recherche explicite de couple [CONTRAT] + [DOMAINE / MÉTIER]
        pat_contrat_domaine = re.compile(
            r"(?:(?:recherche|à\s+la\s+recherche|en\s+recherche)\s+(?:d['’]|un[e]?\s+)?)?"
            r"\b(alternance|alternant[e]?|apprentissage|stage|stagiaire|cdi|cdd)\b"
            r"(?:\s+(?:en|dans\s+(?:le\s+domaine\s+de\s+|les\s+)?|d['’]|comme|de|pour)\s+|\s*[-:]\s*|\s+)(.+)",
            re.IGNORECASE
        )

        # Pattern 2 : [DOMAINE / MÉTIER] + en + [CONTRAT]
        pat_domaine_contrat = re.compile(
            r"^(.+?)\s+(?:en\s+|\((?:en\s+)?)(cdi|cdd|alternance|apprentissage|stage)\)?$",
            re.IGNORECASE
        )

        def _clean_field(val: str) -> str:
            val = re.sub(r"(?i)\s+(?:dès|a\s+partir\s+de|à\s+partir\s+de|pour\s+une\s+durée\s+de|durée\s+de|pour\s+\d+)\b.*$", "", val)
            val = re.sub(r"(?i)\s+de\s+fin\s+d['’]études\s+en\s+", " en ", val)
            val = re.sub(r"(?i)\s+de\s+\d+\s+mois\s+en\s+", " en ", val)
            return val.strip(" -:.,\n")

        # 1. Parcours des lignes prioritaires pour trouver la formulation explicite
        for raw_line in lines:
            clean_line = raw_line.strip("#* \t\n")
            if _is_junk(clean_line) or raw_line.startswith(("-", "*", "•")):
                continue

            trimmed = _clean_field(clean_line)

            # Test Pattern 1 (ex: 'Alternance en cybersécurité' ou 'Recherche stage en informatique')
            m1 = pat_contrat_domaine.search(trimmed)
            if m1:
                contrat_raw = m1.group(1).lower()
                contrat = self._detect_target_contract(contrat_raw)
                domaine = _clean_field(m1.group(2))
                if len(domaine) >= 3 and not _is_junk(domaine):
                    prefix = f"{contrat} en " if not domaine.lower().startswith("en ") else f"{contrat} "
                    poste = f"{prefix}{domaine}"
                    return poste[:80], domaine[:80], contrat

            # Test Pattern 2 (ex: 'Développeur Python en CDI')
            m2 = pat_domaine_contrat.search(trimmed)
            if m2:
                domaine = _clean_field(m2.group(1))
                contrat = self._detect_target_contract(m2.group(2))
                if len(domaine) >= 3 and not _is_junk(domaine):
                    return f"{domaine} ({contrat})"[:80], domaine[:80], contrat

        # 2. Repli : Titre métier sans contrat explicite dans la même ligne
        job_keywords = [
            "ingénieur", "ingenieur", "engineer", "développeur", "developpeur", "developer",
            "data", "consultant", "architecte", "architect", "analyste", "analyst",
            "manager", "chef de projet", "lead", "administrateur", "technicien", "technician",
            "spécialiste", "specialist", "avocat", "juriste", "comptable", "auditeur"
        ]

        found_domaine = None
        for raw_line in lines:
            clean_line = raw_line.strip("#* \t\n")
            if _is_junk(clean_line) or raw_line.startswith(("-", "*", "•")):
                continue
            lower = clean_line.lower()
            if any(term in lower for term in job_keywords):
                found_domaine = _clean_field(clean_line)[:80]
                break

        # Contrat global détecté dans l'en-tête du document
        global_contract = self._detect_target_contract(markdown)

        if found_domaine:
            if global_contract != "Indifférent":
                return f"{global_contract} - {found_domaine}"[:80], found_domaine, global_contract
            return found_domaine, found_domaine, "Indifférent"

        return "Candidat Spécialisé", None, global_contract

    def _detect_diploma(self, sections: Dict[str, str], full_text: str = "") -> int:
        """Détecte le diplôme le plus élevé dans les formations, le profil ou l'ensemble du document."""
        text_formation = f"{sections.get('formations', '')}\n{sections.get('profil', '')}"
        diploma = JobRequirementsHeuristic.extract_diploma(text_formation)
        if diploma == 0 and sections.get("experiences"):
            diploma = JobRequirementsHeuristic.extract_diploma(sections["experiences"])
        if diploma == 0 and full_text:
            diploma = JobRequirementsHeuristic.extract_diploma(full_text)
        return diploma

    def _calculate_experience_years(self, sections: Dict[str, str], full_text: str = "") -> float:
        """
        Calcule de manière robuste les années d'expérience :
        1. Vérifie si une mention explicite 'X ans d'expérience' existe.
        2. Sinon calcule la somme des plages d'années (ex: 2020-2023 -> 3 ans).
        """
        exp_text = f"{sections.get('experiences', '')}\n{sections.get('reste', '')}"
        if not exp_text.strip() and full_text:
            exp_text = full_text

        # 1. Mention explicite
        direct_exp = JobRequirementsHeuristic.extract_experience(exp_text)
        if direct_exp > 0:
            return direct_exp

        # 2. Détection de plages d'années (ex: 2019 - 2022 ou 2021 à aujourd'hui)
        current_year = datetime.now().year
        year_ranges = re.findall(
            r"\b(20\d{2}|19\d{2})\s*(?:[-–—àa/]|jusqu['’]à)\s*(20\d{2}|19\d{2}|présent|actuel|aujourd['’]hui|en cours)\b",
            exp_text,
            re.IGNORECASE
        )

        total_years = 0.0
        covered_periods = []

        for start_str, end_str in year_ranges:
            try:
                start_yr = int(start_str)
                if any(w in end_str.lower() for w in ["présent", "actuel", "aujourd", "en cours"]):
                    end_yr = current_year
                else:
                    end_yr = int(end_str)

                if end_yr >= start_yr and (end_yr - start_yr) <= 30:
                    diff = max(0.5, float(end_yr - start_yr))
                    covered_periods.append(diff)
            except ValueError:
                continue

        if covered_periods:
            total_years = sum(covered_periods)
            return round(min(total_years, 35.0), 1)

        # 3. Détection d'années uniques mentionnées dans les expériences
        single_years = [int(y) for y in re.findall(r"\b(20\d{2})\b", exp_text)]
        if len(single_years) >= 2:
            span = max(single_years) - min(single_years)
            if 0 < span <= 20:
                return float(span)

        return 0.0

    def _prepare_text_for_gliner(self, sections: Dict[str, str], full_text: str) -> str:
        """Sélectionne les portions de texte les plus riches pour l'extraction de compétences."""
        parts = []
        if sections.get("competences"):
            parts.append(sections["competences"])
        if sections.get("soft_skills"):
            parts.append(sections["soft_skills"])
        if sections.get("experiences"):
            parts.append(sections["experiences"][:1200])
        if sections.get("profil"):
            parts.append(sections["profil"][:800])

        if parts:
            return "\n\n".join(parts)
        return full_text[:2500]

    def _split_hard_soft(self, skills: List[str], soft_section_text: str = "") -> (List[str], List[str]):
        """Distingue les compétences techniques (Hard) des savoir-être (Soft)."""
        soft_keywords = {
            "autonomie", "autonome", "rigueur", "rigoureux", "communication", "écoute",
            "esprit d'équipe", "travail en équipe", "gestion du stress", "organisation",
            "adaptabilité", "adaptable", "curiosité", "curieux", "leadership", "empathie",
            "patience", "créativité", "créatif", "aisance relationnelle", "sens relationnel",
            "pédagogie", "vulgarisation", "force de proposition", "dynamisme", "proactif",
            "résolution de problèmes", "esprit critique", "stratégie", "sens du service"
        }
        hard, soft = [], []
        soft_section_lower = (soft_section_text or "").lower()

        # 1. Récupération explicite des puces dans la section soft_skills
        if soft_section_text:
            for line in soft_section_text.split("\n"):
                clean_line = re.sub(r"^[-*•]\s*", "", line.strip()).strip()
                if clean_line and 3 <= len(clean_line) <= 35 and not clean_line.startswith("#"):
                    soft.append(clean_line)

        # 2. Tri des compétences extraites par GLiNER
        for s in skills:
            s_lower = s.lower()
            if any(k in s_lower for k in soft_keywords) or (soft_section_lower and s_lower in soft_section_lower):
                soft.append(s)
            else:
                hard.append(s)

        return sorted(list(set(hard))), sorted(list(set(soft)))

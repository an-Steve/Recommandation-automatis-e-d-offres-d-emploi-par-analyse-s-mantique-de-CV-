"""
src/matching/skill_matcher.py
Module de calcul du recouvrement des compétences et d'extraction des Skill Gaps (Phase 3 - Étape 2).
Inspiré des meilleures pratiques ATS (Resume-Matcher) :
1. Normalisation insensible à la casse et aux accents.
2. Dictionnaire d'alias et synonymes techniques fréquents (k8s <-> kubernetes, sklearn <-> scikit-learn).
3. Détection déterministe des compétences acquises (Forces) et manquantes (Skill Gaps).
4. Calcul des scores de Rappel (Coverage) et de Similarité de Jaccard.
"""

import logging
import unicodedata
from typing import List, Dict, Any, Set, Tuple, Optional

logger = logging.getLogger(__name__)

def _normalize_skill(s: str) -> str:
    """Normalise une chaîne de compétence (minuscules, sans accents, sans espaces superflus)."""
    if not s:
        return ""
    nfkd = unicodedata.normalize("NFKD", s)
    no_accent = "".join(c for c in nfkd if not unicodedata.combining(c)).lower().strip()
    # Remplacement des tirets ou underscores par des espaces standards
    cleaned = no_accent.replace("-", " ").replace("_", " ")
    return " ".join(cleaned.split())


# Dictionnaire bidirectionnel des équivalences et synonymes techniques courants
SKILL_ALIASES = {
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "py": "python",
    "python": "python",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "postgre": "postgresql",
    "sklearn": "scikit learn",
    "scikit learn": "scikit learn",
    "tf": "tensorflow",
    "tensorflow": "tensorflow",
    "nlp": "traitement automatique du langage",
    "llm": "large language models",
    "generative ai": "ia generative",
    "ia generative": "ia generative",
    "genai": "ia generative",
    "ci cd": "cicd",
    "cicd": "cicd",
    "react": "reactjs",
    "reactjs": "reactjs",
    "vue": "vuejs",
    "vuejs": "vuejs",
    "angular": "angularjs",
    "aws": "amazon web services",
    "gcp": "google cloud platform",
    "azure": "microsoft azure",
}


class SkillMatcher:
    """
    Évaluateur d'adéquation des compétences techniques et extracteur de lacunes (Skill Gaps).
    """

    @classmethod
    def canonical_skill_name(cls, skill: str) -> str:
        """Retourne la clé canonique unifiée d'une compétence en résolvant les alias."""
        norm = _normalize_skill(skill)
        return SKILL_ALIASES.get(norm, norm)

    @classmethod
    def match_skills(
        cls,
        candidate_skills: List[str],
        job_skills: List[str],
        weight_coverage: float = 0.7,
        weight_jaccard: float = 0.3
    ) -> Dict[str, Any]:
        """
        Compare les compétences du candidat avec celles exigées par l'offre.
        
        Args:
            candidate_skills: Liste des compétences du candidat (GLiNER / profil).
            job_skills: Liste des compétences requises de l'offre (PostgreSQL / ChromaDB).
            weight_coverage: Poids accordé au taux de couverture des compétences requises (Recall).
            weight_jaccard: Poids accordé à l'indice de Jaccard global.
            
        Returns:
            Dict contenant:
            - matched_skills: Liste des compétences en commun.
            - missing_skills (Skill Gaps): Compétences exigées par l'offre mais absentes du CV.
            - extra_skills: Compétences bonus maîtrisées par le candidat.
            - coverage_rate: Pourcentage de couverture des compétences de l'offre (Recall).
            - jaccard_index: Indice d'intersection de Jaccard.
            - skill_score: Score global normalisé entre 0.0 et 1.0.
        """
        # Mappings canoniques : {cle_canonique: libelle_original}
        cand_map = {cls.canonical_skill_name(s): s for s in candidate_skills if s and s.strip()}
        job_map = {cls.canonical_skill_name(s): s for s in job_skills if s and s.strip()}

        cand_keys = set(cand_map.keys())
        job_keys = set(job_map.keys())

        # Intersection et différences ensemblistes
        common_keys = cand_keys.intersection(job_keys)
        missing_keys = job_keys.difference(cand_keys)
        extra_keys = cand_keys.difference(job_keys)

        # Restitution des libellés lisibles originaux
        matched_skills = sorted([job_map[k] for k in common_keys])
        missing_skills = sorted([job_map[k] for k in missing_keys])
        extra_skills = sorted([cand_map[k] for k in extra_keys])

        # Calcul du Taux de Couverture (Recall) : quelle part des compétences de l'offre le candidat possède-t-il ?
        if len(job_keys) > 0:
            coverage_rate = len(common_keys) / len(job_keys)
        else:
            # Si l'offre n'a pas listé de compétences strictes, couverture neutre à 1.0
            coverage_rate = 1.0

        # Calcul de l'Indice de Jaccard : |A ∩ B| / |A ∪ B|
        union_keys = cand_keys.union(job_keys)
        if len(union_keys) > 0:
            jaccard_index = len(common_keys) / len(union_keys)
        else:
            jaccard_index = 1.0

        # Score composite de compétences
        skill_score = (weight_coverage * coverage_rate) + (weight_jaccard * jaccard_index)
        skill_score = round(min(1.0, max(0.0, skill_score)), 4)

        return {
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "extra_skills": extra_skills,
            "total_candidate_skills": len(candidate_skills),
            "total_required_skills": len(job_skills),
            "matched_count": len(matched_skills),
            "missing_count": len(missing_skills),
            "coverage_rate": round(coverage_rate, 4),
            "jaccard_index": round(jaccard_index, 4),
            "skill_score": skill_score
        }

"""
src/matching/skill_matcher.py
Module de calcul du recouvrement des compétences et d'extraction des Skill Gaps (Phase 3 - Étape 2).
Améliorations :
1. Normalisation insensible à la casse et aux accents + dictionnaire d'alias.
2. Pondération IDF (Inverse Document Frequency) : les compétences rares/discriminantes
   (ex: PyTorch, LangChain, ONNX Runtime) pèsent plus que les compétences génériques (Git, Linux).
3. Soft Skill Matching sémantique (similarité cosinus FastEmbed avec cache mémoire)
   pour reconnaître les équivalences proches absentes du dictionnaire d'alias.
"""

import logging
import math
import unicodedata
from collections import Counter
from typing import List, Dict, Any, Optional

import numpy as np

logger = logging.getLogger(__name__)


def _normalize_skill(s: str) -> str:
    """Normalise une chaîne de compétence (minuscules, sans accents, sans espaces superflus)."""
    if not s:
        return ""
    nfkd = unicodedata.normalize("NFKD", s)
    no_accent = "".join(c for c in nfkd if not unicodedata.combining(c)).lower().strip()
    cleaned = no_accent.replace("-", " ").replace("_", " ")
    return " ".join(cleaned.split())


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
    "llms": "large language models",
    "generative ai": "ia generative",
    "ia generative": "ia generative",
    "genai": "ia generative",
    "ml": "machine learning",
    "dl": "deep learning",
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
    "hf": "hugging face",
    "huggingface": "hugging face",
}


class SkillMatcher:
    """
    Évaluateur d'adéquation des compétences techniques et extracteur de lacunes (Skill Gaps)
    avec pondération IDF et Soft Skill Matching sémantique.
    """

    _SKILL_EMB_CACHE: Dict[str, np.ndarray] = {}

    @classmethod
    def canonical_skill_name(cls, skill: str) -> str:
        """Retourne la clé canonique unifiée d'une compétence en résolvant les alias."""
        norm = _normalize_skill(skill)
        return SKILL_ALIASES.get(norm, norm)

    @classmethod
    def compute_idf_weights(cls, corpus_skills: List[List[str]]) -> Dict[str, float]:
        """
        Calcule le poids IDF de chaque compétence canonique sur le corpus d'offres :
        idf(s) = log((N + 1) / (df(s) + 1)) + 1.0
        """
        n_docs = len(corpus_skills)
        if n_docs == 0:
            return {}

        df: Counter = Counter()
        for skills in corpus_skills:
            unique_keys = {cls.canonical_skill_name(s) for s in skills if s and s.strip()}
            for k in unique_keys:
                df[k] += 1

        return {
            k: round(math.log((n_docs + 1.0) / (count + 1.0)) + 1.0, 4)
            for k, count in df.items()
        }

    @classmethod
    def _get_skill_embeddings(cls, keys: List[str]) -> Dict[str, np.ndarray]:
        """Embed uniquement les compétences non encore en cache via FastEmbed."""
        missing = [k for k in keys if k not in cls._SKILL_EMB_CACHE]
        if missing:
            try:
                from src.database.vector_store import get_embedding_function

                emb_fn = get_embedding_function()
                if emb_fn is not None:
                    vecs = emb_fn(missing)
                    for k, v in zip(missing, vecs):
                        arr = np.asarray(v, dtype=np.float32)
                        norm = np.linalg.norm(arr)
                        if norm > 0:
                            arr = arr / norm
                        cls._SKILL_EMB_CACHE[k] = arr
            except Exception as exc:
                logger.debug("Soft skill embedding indisponible (%s).", exc)
        return {k: cls._SKILL_EMB_CACHE[k] for k in keys if k in cls._SKILL_EMB_CACHE}

    @classmethod
    def match_skills(
        cls,
        candidate_skills: List[str],
        job_skills: List[str],
        weight_coverage: float = 0.75,
        weight_jaccard: float = 0.25,
        idf_weights: Optional[Dict[str, float]] = None,
        use_soft_matching: bool = True,
        soft_threshold: float = 0.80,
    ) -> Dict[str, Any]:
        """
        Compare les compétences du candidat avec celles exigées par l'offre
        (exact + alias + soft semantic matching + pondération IDF).
        """
        cand_map = {cls.canonical_skill_name(s): s for s in candidate_skills if s and s.strip()}
        job_map = {cls.canonical_skill_name(s): s for s in job_skills if s and s.strip()}

        cand_keys = set(cand_map.keys())
        job_keys = set(job_map.keys())

        common_keys = cand_keys.intersection(job_keys)
        remaining_missing = job_keys.difference(cand_keys)
        remaining_extra = cand_keys.difference(job_keys)

        # Soft Skill Matching sémantique sur les compétences non matchées exactement
        soft_matches: Dict[str, float] = {}
        if use_soft_matching and remaining_missing and cand_keys:
            all_keys = list(remaining_missing.union(cand_keys))
            emb_map = cls._get_skill_embeddings(all_keys)
            cand_vecs = [emb_map[k] for k in cand_keys if k in emb_map]
            if cand_vecs:
                cand_mat = np.stack(cand_vecs, axis=0)
                for mk in list(remaining_missing):
                    if mk in emb_map:
                        sims = cand_mat @ emb_map[mk]
                        best_sim = float(np.max(sims))
                        if best_sim >= soft_threshold:
                            soft_matches[mk] = best_sim

        matched_skills = sorted([job_map[k] for k in common_keys])
        soft_matched_skills = sorted([job_map[k] for k in soft_matches.keys()])
        missing_skills = sorted([job_map[k] for k in remaining_missing if k not in soft_matches])
        extra_skills = sorted([cand_map[k] for k in remaining_extra])

        # Calcul du Taux de Couverture pondéré par IDF
        weights = idf_weights or {}
        if len(job_keys) > 0:
            total_job_weight = sum(weights.get(k, 1.0) for k in job_keys)
            matched_weight = sum(weights.get(k, 1.0) for k in common_keys)
            soft_weight = sum(weights.get(k, 1.0) * (sim * 0.80) for k, sim in soft_matches.items())
            coverage_rate = min(1.0, (matched_weight + soft_weight) / max(1e-6, total_job_weight))
        else:
            coverage_rate = 0.65  # Neutre modéré si l'offre ne liste aucune compétence

        # Indice de Jaccard pondéré
        union_keys = cand_keys.union(job_keys)
        if len(union_keys) > 0:
            effective_common = len(common_keys) + 0.7 * len(soft_matches)
            jaccard_index = min(1.0, effective_common / len(union_keys))
        else:
            jaccard_index = 0.65

        skill_score = (weight_coverage * coverage_rate) + (weight_jaccard * jaccard_index)
        skill_score = round(min(1.0, max(0.0, skill_score)), 4)

        return {
            "matched_skills": matched_skills + [f"{s} (~)" for s in soft_matched_skills],
            "soft_matched_skills": soft_matched_skills,
            "missing_skills": missing_skills,
            "extra_skills": extra_skills,
            "total_candidate_skills": len(candidate_skills),
            "total_required_skills": len(job_skills),
            "matched_count": len(matched_skills) + len(soft_matched_skills),
            "missing_count": len(missing_skills),
            "coverage_rate": round(coverage_rate, 4),
            "jaccard_index": round(jaccard_index, 4),
            "skill_score": skill_score,
        }

"""
src/retrieval/reranker.py
Reranking des candidats du retriever hybride par un cross-encoder (BAAI/bge-reranker-v2-m3).

Le retriever compare le CV et chaque offre séparément (bi-encoder, BM25) : rapide mais approximatif.
Le cross-encoder lit le couple (profil, offre) ensemble et donne un score de pertinence bien plus fin ;
trop lent pour toute la base, il ne traite donc que le Top 30 du retriever pour en garder le Top 5.

- Le modèle (~2 Go) n'est chargé qu'au premier appel, puis réutilisé.
- Le nom du modèle et le device (CPU/CUDA) viennent de src/config.py.
- Le score du modèle (`rerank_score`, entre 0 et 1 : sentence-transformers applique une sigmoïde) est conservé
  à côté des scores du retriever (étude d'ablation). Il sert à classer ; ce n'est pas un pourcentage calibré :
  ce modèle donne souvent des scores très tranchés (proches de 0 ou de 1). Le logit brut (`rerank_logit`) est
  gardé aussi : le score affiché à l'utilisateur est calculé à partir de lui dans scoring.py.
- Longueur max par couple : 512 tokens sur CPU, 1024 sur GPU (paramètre `max_length` pour la fixer).

Usage :
    python src/retrieval/reranker.py mon_cv.pdf
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import logging
from typing import Any, Dict, List, Optional

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.scoring import to_logit

logger = logging.getLogger(__name__)

MAX_LENGTH_CPU = 512   # tokens par couple (profil + offre) : compromis vitesse/qualité sur CPU
MAX_LENGTH_GPU = 1024  # sur GPU, on lit plus de l'offre (missions, profil recherché en fin de document)


def build_rerank_query(profile: CandidateProfile) -> str:
    """Requête du cross-encoder : le profil complet en texte lisible.
    Contrairement à la requête dense (calquée sur le gabarit des offres), elle ajoute la localisation, les langues
    et les soft skills, que le cross-encoder sait exploiter en lisant le couple (profil, offre) ensemble."""
    diploma = f"Bac+{profile.parcours_academique}" if profile.parcours_academique > 0 else "non précisé"
    exp = f"{profile.total_experience_years:g} an(s)" if profile.total_experience_years > 0 else "débutant ou non précisé"
    parts = [
        f"Candidat recherchant un poste de {profile.target_role or 'non précisé'}.",
        f"Compétences : {', '.join(profile.competences) or 'non précisées'}.",
        f"Niveau d'études : {diploma}. Expérience : {exp}.",
    ]
    if profile.location:
        parts.append(f"Localisation : {profile.location}.")
    if profile.spoken_languages:
        parts.append(f"Langues : {', '.join(profile.spoken_languages)}.")
    if profile.soft_skills:
        parts.append(f"Qualités : {', '.join(profile.soft_skills)}.")
    return " ".join(parts)


class Reranker:
    """Reclasse des offres par pertinence vis-à-vis d'un profil avec FlashRank (ONNX léger) ou un cross-encoder."""

    def __init__(self, model=None, model_name: Optional[str] = None, max_length: Optional[int] = None, use_flashrank: bool = True):
        self._model = model          # injectable (tests) ; sinon chargé à la demande
        self._model_name = model_name
        self._max_length = max_length  # None = 1024 sur GPU, 512 sur CPU
        # Sur GPU (RTX 4060 / gpu_mid+), on privilégie le Cross-Encoder multilingue BGE-v2-m3 (FR/EN)
        try:
            from src.utils.hardware_profiler import get_hardware_profile
            hw = get_hardware_profile()
            if hw.device == "cuda" and hw.tier in ("gpu_mid", "gpu_high"):
                self._use_flashrank = False
                if not self._model_name:
                    self._model_name = "BAAI/bge-reranker-v2-m3"
            else:
                self._use_flashrank = use_flashrank
        except Exception:
            self._use_flashrank = use_flashrank
        self._flashrank_client = None

    @property
    def model(self):
        if self._model is None:  # import et chargement tardifs : torch et 2 Go de poids
            from sentence_transformers import CrossEncoder
            from src.config import settings

            from src.utils.hardware_profiler import get_hardware_profile
            hw = get_hardware_profile()
            name = self._model_name or settings.RERANKER_MODEL_NAME
            max_length = self._max_length or (MAX_LENGTH_GPU if hw.device == "cuda" else MAX_LENGTH_CPU)
            logger.info(f"⏳ Chargement du reranker {name} ({hw.device}, dtype={hw.torch_dtype_name}, max_length={max_length})...")
            self._model = CrossEncoder(
                name,
                max_length=max_length,
                device=hw.device,
                automodel_args={"torch_dtype": hw.torch_dtype} if hw.device == "cuda" else None,
            )
        return self._model

    def _get_flashrank(self):
        if self._flashrank_client is None:
            try:
                from flashrank import Ranker
                logger.info("⚡ Utilisation du reranker haute performance FlashRank (ONNX CPU rapide)...")
                self._flashrank_client = Ranker(model_name="ms-marco-MiniLM-L-12-v2", cache_dir="models")
            except Exception as e:
                logger.warning(f"FlashRank non disponible ({e}), repli sur CrossEncoder classique.")
                self._use_flashrank = False
        return self._flashrank_client

    def rerank(self, profile: CandidateProfile, candidates: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
        """Retourne les `top_k` meilleurs candidats triés par `rerank_score` décroissant (entre 0 et 1)."""
        if not candidates or top_k <= 0:
            return []
        query = build_rerank_query(profile)

        # 1. Option haute performance FlashRank ONNX
        if self._use_flashrank and self._model is None:
            ranker = self._get_flashrank()
            if ranker is not None:
                try:
                    from flashrank import RerankRequest
                    passages = [{"id": i, "text": c.get("document") or ""} for i, c in enumerate(candidates)]
                    req = RerankRequest(query=query, passages=passages)
                    results = ranker.rerank(req)
                    
                    # Reconstruction ordonnée des candidats avec scores
                    ranked_candidates = []
                    for r in results[:top_k]:
                        orig_cand = candidates[r["id"]]
                        score = float(r["score"])
                        ranked_candidates.append({
                            **orig_cand,
                            "rerank_score": round(score, 4),
                            "rerank_logit": round(to_logit(score), 3)
                        })
                    return ranked_candidates
                except Exception as e:
                    logger.warning(f"Erreur lors du reranking FlashRank ({e}), bascule sur CrossEncoder.")

        # 2. Repli sur CrossEncoder PyTorch standard
        scores = self.model.predict([(query, c.get("document") or "") for c in candidates])
        ranked = sorted(zip(scores, candidates), key=lambda pair: pair[0], reverse=True)[:top_k]
        # rerank_logit : score avant sigmoïde, qui ne sature pas ; sert au calcul du score final (scoring.py)
        return [{**c, "rerank_score": round(float(s), 4), "rerank_logit": round(to_logit(s), 3)} for s, c in ranked]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/retrieval/reranker.py <cv.pdf|cv.docx> [modèle Ollama]")

    from src.parsers.docling_parser import DoclingCVParser
    from src.parsers.profile_extractor import ProfileExtractor
    from src.retrieval.hybrid_retriever import HybridRetriever

    cv_profile = ProfileExtractor(model=sys.argv[2] if len(sys.argv) > 2 else None).extract(
        DoclingCVParser().parse(sys.argv[1])
    )
    print(f"Profil : {cv_profile.full_name} | {cv_profile.target_role} | Bac+{cv_profile.parcours_academique}")
    candidates = HybridRetriever().search(cv_profile, top_k=30)
    for i, r in enumerate(Reranker().rerank(cv_profile, candidates, top_k=5), start=1):
        m = r["metadata"]
        print(f"{i}. rerank={r['rerank_score']:.3f} | rrf={r['rrf_score']:.4f} | "
              f"{m.get('poste')} - {m.get('company')} ({m.get('type_de_contrat')})")

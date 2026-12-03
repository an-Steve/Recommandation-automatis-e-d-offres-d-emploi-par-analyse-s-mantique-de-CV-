"""
src/matching/reranker.py
Re-ranking hybride auto-adaptatif :
- Sur GPU (tier gpu_mid / gpu_high) : Cross-Encoder multilingue FR/EN `BAAI/bge-reranker-v2-m3`
  en FP16/BF16 avec calibration sigmoïde [0.0, 1.0] et fallback anti-OOM.
- Sur CPU / GPU léger : FlashRank ONNX C++ (`ms-marco-TinyBERT-L-2-v2`, ~4 Mo, ~10-15 ms).
"""

import logging
import math
import os
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.config import settings
from src.utils.hardware_profiler import get_hardware_profile
from src.utils.gpu_manager import GPUModelManager

logger = logging.getLogger(__name__)

MULTILINGUAL_GPU_RERANKER = "BAAI/bge-reranker-v2-m3"


def _sigmoid(x: float) -> float:
    """Calibre un logit brut de Cross-Encoder en probabilité [0.0, 1.0]."""
    try:
        return 1.0 / (1.0 + math.exp(-float(x)))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


class FastCrossEncoderReranker:
    """
    Re-ranker auto-adaptatif :
    - GPU (RTX 4060 / 8 Go+) : BAAI/bge-reranker-v2-m3 (multilingue FR/EN, haute précision).
    - CPU / fallback : FlashRank ONNX C++ (ms-marco-TinyBERT-L-2-v2).
    """

    _INSTANCE = None

    def __init__(
        self,
        model_name: str = "ms-marco-TinyBERT-L-2-v2",
        cache_dir: Optional[Path] = None,
        max_length: int = 512,
    ):
        self.model_name = model_name
        self.cache_dir = str(cache_dir or (Path(settings.MODELS_DIR) / "flashrank").resolve())
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        self.max_length = max_length

        self.backend_name = "flashrank_cpu"
        self.gpu_cross_encoder = None
        self.ranker = None

        hw = get_hardware_profile()
        force_cpu = os.getenv("RERANKER_FORCE_CPU", "0").strip().lower() in ("1", "true", "yes")

        if not force_cpu and hw.device == "cuda" and hw.tier in ("gpu_mid", "gpu_high"):
            try:
                from sentence_transformers import CrossEncoder

                gpu_model = os.getenv("GPU_RERANKER_MODEL_NAME", MULTILINGUAL_GPU_RERANKER)
                logger.info(
                    f"⚡ Initialisation du Cross-Encoder multilingue GPU ({gpu_model}) | dtype={hw.torch_dtype_name}..."
                )
                t0 = time.time()
                self.gpu_cross_encoder = CrossEncoder(
                    gpu_model,
                    device="cuda",
                    max_length=max_length,
                    automodel_args={"torch_dtype": hw.torch_dtype},
                )
                self.backend_name = f"bge_gpu ({gpu_model})"
                logger.info(f"✅ Cross-Encoder multilingue GPU prêt en {(time.time() - t0):.2f} s.")
            except Exception as exc:
                logger.warning(f"⚠️ Échec chargement Cross-Encoder GPU ({exc}) -> repli FlashRank CPU.")
                self.gpu_cross_encoder = None

        if self.gpu_cross_encoder is None:
            self._init_flashrank()

    def _init_flashrank(self) -> None:
        if self.ranker is not None:
            return
        from flashrank import Ranker

        logger.info(f"⚡ Initialisation du re-ranker FlashRank ONNX ({self.model_name})...")
        t0 = time.time()
        self.ranker = Ranker(
            model_name=self.model_name,
            cache_dir=self.cache_dir,
            max_length=self.max_length,
        )
        self.backend_name = f"flashrank_cpu ({self.model_name})"
        logger.info(f"✅ FlashRank prêt en {(time.time() - t0) * 1000:.1f} ms.")

    @classmethod
    def get_instance(cls) -> "FastCrossEncoderReranker":
        """Singleton pour éviter de recharger les poids."""
        if cls._INSTANCE is None:
            cls._INSTANCE = cls()
        return cls._INSTANCE

    def _rerank_flashrank(
        self,
        query: str,
        passages: List[Dict[str, Any]],
        top_k: int,
    ) -> List[Dict[str, Any]]:
        from flashrank import RerankRequest

        self._init_flashrank()
        formatted_passages = [
            {
                "id": str(p.get("job_id") or p.get("id")),
                "text": str(p.get("text") or p.get("document") or p.get("poste", ""))[:1200],
                "meta": p,
            }
            for p in passages
        ]
        rerank_req = RerankRequest(query=query, passages=formatted_passages)
        raw_results = self.ranker.rerank(rerank_req)

        reranked_results: List[Dict[str, Any]] = []
        for res in raw_results[:top_k]:
            original_meta = res.get("meta", {})
            score = float(res.get("score", 0.0))
            enriched = dict(original_meta)
            enriched["cross_encoder_score"] = round(min(1.0, max(0.0, score)), 4)
            enriched["reranker_backend"] = self.backend_name
            reranked_results.append(enriched)
        return reranked_results

    def _rerank_gpu_bge(
        self,
        query: str,
        passages: List[Dict[str, Any]],
        top_k: int,
    ) -> List[Dict[str, Any]]:
        import torch

        pairs = [
            (query[:1200], str(p.get("text") or p.get("document") or p.get("poste", ""))[:1200])
            for p in passages
        ]
        with torch.inference_mode():
            raw_logits = self.gpu_cross_encoder.predict(pairs, batch_size=16, show_progress_bar=False)

        scored = []
        for p, logit in zip(passages, raw_logits):
            prob = _sigmoid(float(logit))
            enriched = dict(p)
            enriched["cross_encoder_score"] = round(min(1.0, max(0.0, prob)), 4)
            enriched["reranker_backend"] = self.backend_name
            scored.append(enriched)

        scored.sort(key=lambda x: x["cross_encoder_score"], reverse=True)
        return scored[:top_k]

    def rerank(
        self,
        query: str,
        passages: List[Dict[str, Any]],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Réordonne une liste de passages (offres) par pertinence sémantique fine.
        """
        if not passages or not query.strip():
            return []

        t0 = time.time()
        if self.gpu_cross_encoder is not None:
            results = GPUModelManager.run_with_cuda_fallback(
                lambda: self._rerank_gpu_bge(query, passages, top_k),
                lambda: self._rerank_flashrank(query, passages, top_k),
                task_name="bge_reranker",
            )
        else:
            results = self._rerank_flashrank(query, passages, top_k)

        latency_ms = (time.time() - t0) * 1000
        logger.debug(
            f"⚡ Re-ranking [{self.backend_name}] de {len(passages)} offres effectué en {latency_ms:.2f} ms."
        )
        return results

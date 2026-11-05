"""
src/matching/reranker.py
Re-ranking haute performance par Cross-Encoder distillé via FlashRank (ONNX Runtime C++).
Poids modèle : ~4 Mo (ms-marco-TinyBERT-L-2-v2).
Zéro dépendance PyTorch lourde, exécution CPU en ~10-15 ms pour 20 offres.
"""

import logging
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

from flashrank import Ranker, RerankRequest
from src.config import settings

logger = logging.getLogger(__name__)


class FastCrossEncoderReranker:
    """
    Re-ranker ultra-rapide basé sur FlashRank (ONNX C++).
    Mesure l'attention croisée fine entre la requête candidat et les descriptions de poste.
    """
    _INSTANCE = None

    def __init__(
        self,
        model_name: str = "ms-marco-TinyBERT-L-2-v2",
        cache_dir: Optional[Path] = None,
        max_length: int = 512
    ):
        self.model_name = model_name
        self.cache_dir = str(cache_dir or (Path(settings.MODELS_DIR) / "flashrank").resolve())
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"⚡ Initialisation du re-ranker FlashRank ONNX ({model_name})...")
        t0 = time.time()
        self.ranker = Ranker(
            model_name=self.model_name,
            cache_dir=self.cache_dir,
            max_length=max_length
        )
        logger.info(f"✅ FlashRank prêt en {(time.time() - t0) * 1000:.1f} ms.")

    @classmethod
    def get_instance(cls) -> "FastCrossEncoderReranker":
        """Singleton pour éviter de recharger les poids ONNX."""
        if cls._INSTANCE is None:
            cls._INSTANCE = cls()
        return cls._INSTANCE

    def rerank(
        self,
        query: str,
        passages: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Réordonne une liste de passages (offres) par pertinence sémantique fine.
        
        Args:
            query: Texte représentatif du profil candidat (titre, domaine, compétences).
            passages: Liste de dictionnaires contenant au moins 'id' et 'text'.
            top_k: Nombre maximal d'offres à conserver après re-ranking.
            
        Returns:
            Liste ordonnée de dictionnaires enrichis du champ 'cross_encoder_score' [0.0, 1.0].
        """
        if not passages or not query.strip():
            return []

        # Construction de la requête FlashRank
        # FlashRank attend une liste d'objets avec clés 'id' et 'text'
        formatted_passages = []
        for p in passages:
            formatted_passages.append({
                "id": str(p.get("job_id") or p.get("id")),
                "text": str(p.get("text") or p.get("document") or p.get("poste", ""))[:1200],
                "meta": p
            })

        rerank_req = RerankRequest(query=query, passages=formatted_passages)
        
        t0 = time.time()
        raw_results = self.ranker.rerank(rerank_req)
        latency_ms = (time.time() - t0) * 1000

        logger.debug(f"⚡ Re-ranking FlashRank de {len(passages)} offres effectué en {latency_ms:.2f} ms.")

        # Reconstitution des objets avec leur score de re-ranking
        reranked_results: List[Dict[str, Any]] = []
        for res in raw_results[:top_k]:
            original_meta = res.get("meta", {})
            score = float(res.get("score", 0.0))
            
            # Injection du score de cross-attention
            enriched = dict(original_meta)
            enriched["cross_encoder_score"] = round(min(1.0, max(0.0, score)), 4)
            reranked_results.append(enriched)

        return reranked_results

"""
src/matching/rrf_fusion.py
Fusion mathématique de classements multi-sources par Reciprocal Rank Fusion (RRF).
Standard industriel (Elasticsearch, Vespa, Azure AI Search) garantissant :
1. L'invariance aux échelles de scores hétérogènes (Cosinus [-1, 1], BM25 [0, +inf], Jaccard [0, 1]).
2. La neutralité vis-à-vis des valeurs aberrantes (outliers).
3. Une latence CPU négligeable (< 2 ms) et une mémoire quasi-nulle.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Constante de lissage standard en Recherche d'Information (Cormack et al., 2009)
DEFAULT_RRF_K = 60


class ReciprocalRankFusion:
    """
    Moteur de fusion des classements (RRF) combinant canaux dense, sparse et compétences.
    """

    @classmethod
    def fuse_rankings(
        cls,
        ranked_lists: Dict[str, List[str]],
        channel_weights: Optional[Dict[str, float]] = None,
        k: int = DEFAULT_RRF_K,
        top_k: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Fusionne plusieurs listes ordonnées d'identifiants (job_ids) via la formule RRF.
        
        Args:
            ranked_lists: Dictionnaire {nom_canal: [job_id_1, job_id_2, ...]}.
                          Ex: {"dense": [...], "sparse": [...], "skills": [...]}
            channel_weights: Poids optionnels par canal (défaut: 1.0 pour chaque canal).
            k: Constante d'amortissement RRF (défaut: 60).
            top_k: Nombre d'éléments finaux à retourner.
            
        Returns:
            Liste ordonnée de dictionnaires :
            [{
                "job_id": str,
                "rrf_score": float,        # Score brut RRF
                "normalized_score": float, # Score normalisé [0.0, 1.0]
                "rank": int,               # Rang final après fusion
                "channel_ranks": dict      # {canal: rang_dans_le_canal}
            }, ...]
        """
        if not ranked_lists:
            return []

        weights = channel_weights or {channel: 1.0 for channel in ranked_lists.keys()}

        # Calcul du score RRF théorique maximal (si un item est #1 sur tous les canaux actifs)
        max_theoretical_rrf = sum(
            weights.get(ch, 1.0) / (k + 1)
            for ch in ranked_lists.keys()
        )

        scores: Dict[str, float] = {}
        channel_positions: Dict[str, Dict[str, int]] = {}

        for channel, items in ranked_lists.items():
            ch_weight = weights.get(channel, 1.0)
            for rank_0, job_id in enumerate(items):
                rank_1 = rank_0 + 1  # 1-based rank
                
                # Formule RRF standard : w / (k + rank)
                rrf_contrib = ch_weight / (k + rank_1)
                scores[job_id] = scores.get(job_id, 0.0) + rrf_contrib

                if job_id not in channel_positions:
                    channel_positions[job_id] = {}
                channel_positions[job_id][channel] = rank_1

        # Tri décroissant selon le score RRF
        sorted_job_ids = sorted(scores.keys(), key=lambda jid: scores[jid], reverse=True)

        results: List[Dict[str, Any]] = []
        for rank_final, job_id in enumerate(sorted_job_ids[:top_k], 1):
            raw_score = scores[job_id]
            norm_score = min(1.0, raw_score / max_theoretical_rrf) if max_theoretical_rrf > 0 else 0.0

            results.append({
                "job_id": job_id,
                "rrf_score": round(raw_score, 6),
                "normalized_score": round(norm_score, 4),
                "rank": rank_final,
                "channel_ranks": channel_positions.get(job_id, {})
            })

        return results

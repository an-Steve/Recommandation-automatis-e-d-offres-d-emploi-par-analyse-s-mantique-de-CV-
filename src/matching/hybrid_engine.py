"""
src/matching/hybrid_engine.py
Orchestrateur central du Moteur de Matching Hybride (Phase 3 - Étage 3).
Unifie les 4 niveaux de l'entonnoir de recommandation :
1. Filtres d'éligibilité déterministes (Contrat + Secteur).
2. Double récupération : Dense (ChromaDB Cosinus 768d) + Sparse (bm25s).
3. Recouvrement des compétences (Jaccard + Recall) & Détection des Skill Gaps.
4. Fusion mathématique Reciprocal Rank Fusion (RRF).
5. Re-ranking par Cross-Encoder distillé FlashRank ONNX (4 Mo).

Conçu pour une exécution en < 50 ms sur CPU, avec 0 hallucination.
"""

import logging
import time
from typing import List, Dict, Any, Optional, Set

from src.parsers.candidate_profile import CandidateProfile
from src.pipeline.cv_indexer import CvIndexer
from src.database.vector_store import get_offres_collection, query_similar_jobs
from src.database.db_session import SessionLocal
from src.database.sql_models import Offre
from src.matching.filters import EligibilityFilter
from src.matching.bm25_index import JobBM25Index
from src.matching.skill_matcher import SkillMatcher
from src.matching.rrf_fusion import ReciprocalRankFusion
from src.matching.reranker import FastCrossEncoderReranker
from src.matching.schemas import JobRecommendation, RecommendationResult

logger = logging.getLogger(__name__)



def _compute_experience_alignment(poste: str, req_xp: float, cand_xp: float):
    """
    Évalue l'adéquation expérience / séniorité (score [0.15, 1.0] + statut).
    Détecte les titres Senior/Lead/Staff même si min_experience_years n'est pas renseigné.
    """
    title_low = (poste or "").lower()
    implied_xp = 0.0
    if any(kw in title_low for kw in ("principal", "staff", "head of", "directeur", "vp ")):
        implied_xp = 6.0
    elif any(kw in title_low for kw in ("senior", "sénior", "lead", "architect", "architecte", "manager")):
        implied_xp = 4.5
    elif any(kw in title_low for kw in ("confirmé", "confirme", "experimente", "expérimenté")):
        implied_xp = 3.0

    effective_req = max(float(req_xp or 0.0), implied_xp)
    cand = float(cand_xp or 0.0)

    if effective_req <= 0.0 or cand >= effective_req:
        return 1.0, "conforme"
    gap = effective_req - cand
    if gap <= 1.5:
        return 0.82, "acceptable"
    score = max(0.15, round(1.0 - (0.22 * gap), 4))
    return score, "ecart"


class HybridEngine:
    """
    Moteur unifié de recommandation et d'appariement candidat/offres.
    """

    def __init__(
        self,
        bm25_index: Optional[JobBM25Index] = None,
        reranker: Optional[FastCrossEncoderReranker] = None,
        preload_db_offers: bool = True
    ):
        logger.info("🚀 Démarrage du moteur de matching hybride...")
        t0 = time.time()

        self.cv_indexer = CvIndexer()
        self.bm25 = bm25_index or JobBM25Index()
        if not self.bm25.is_built():
            self.bm25.build_from_postgres()
        else:
            self.bm25.load()

        self.reranker = reranker or FastCrossEncoderReranker.get_instance()
        self.offres_collection = get_offres_collection()

        # Cache en mémoire des métadonnées complètes des 829 offres pour latence 0 ms
        self.offers_lookup: Dict[str, Dict[str, Any]] = {}
        if preload_db_offers:
            self._preload_active_offers()

        logger.info(f"✅ Moteur hybride initialisé avec succès en {(time.time() - t0) * 1000:.1f} ms.")

    def _preload_active_offers(self) -> None:
        """Charge en mémoire les métadonnées détaillées des offres PostgreSQL."""
        db = SessionLocal()
        try:
            offres = db.query(Offre).filter(Offre.is_active == True).all()
            for o in offres:
                self.offers_lookup[o.id] = {
                    "id": o.id,
                    "poste": o.poste,
                    "company": o.company,
                    "location": o.location or "France",
                    "type_de_contrat": o.type_de_contrat,
                    "secteur": o.secteur or "it_data",
                    "source_url": o.source_url or "",
                    "source": o.source or "unknown",
                    "niveau_etude_min": int(o.niveau_etude_min or 0),
                    "min_experience_years": float(o.min_experience_years or 0.0),
                    "competences_necessaires": o.competences_necessaires or [],
                    "mission": o.mission or "",
                    "description": o.description or "",
                }
            logger.info(f"📦 {len(self.offers_lookup)} offres chargées en cache mémoire.")
        finally:
            db.close()

    def recommend_jobs_for_candidate(
        self,
        candidate: CandidateProfile,
        top_k: int = 5,
        candidate_vector: Optional[List[float]] = None
    ) -> RecommendationResult:
        """
        Génère les meilleures recommandations d'emploi pour un profil candidat.
        
        Args:
            candidate: Profil normalisé CandidateProfile.
            top_k: Nombre final d'offres à recommander (défaut: 5).
            candidate_vector: Vecteur 768d précalculé (optionnel, calculé à la volée si omis).
            
        Returns:
            RecommendationResult prêt pour affichage UI et audit scientifique.
        """
        t_start = time.time()

        # Préparation du pool d'offres pour le filtrage
        all_offers_list = list(self.offers_lookup.values())

        # ==============================================================================
        # ÉTAGE 1 : FILTRES D'ÉLIGIBILITÉ (Contrat + Secteur)
        # ==============================================================================
        eligible_offers, filter_meta = EligibilityFilter.filter_offers(
            offers=all_offers_list,
            type_contrat_cible=candidate.type_contrat_cible,
            secteur_cible=candidate.secteur_cible,
            domaine_cible=candidate.domaine_cible,
            min_results_threshold=3,
            strict_contract=True
        )

        eligible_job_ids: Set[str] = {o["id"] for o in eligible_offers}
        total_eligible = len(eligible_job_ids)

        if total_eligible == 0:
            return RecommendationResult(
                candidate_id=candidate.id,
                candidate_name=candidate.nom,
                poste_cible=candidate.poste_cible,
                domaine_cible=candidate.domaine_cible,
                type_contrat_cible=candidate.type_contrat_cible,
                secteur_cible=candidate.secteur_cible,
                total_eligible_offers=0,
                execution_latency_ms=round((time.time() - t_start) * 1000, 2),
                recommendations=[]
            )

        # Requête textuelle lexicale combinant intitulé visé, domaine et compétences clés
        candidate_query_text = (
            f"{candidate.poste_cible or ''} {candidate.domaine_cible or ''} "
            f"{' '.join(candidate.hard_skills[:15])}"
        ).strip()

        # ==============================================================================
        # ÉTAGE 2A : DENSE RETRIEVAL (ChromaDB Cosinus 768d)
        # ==============================================================================
        if candidate_vector is None:
            candidate_vector = self.cv_indexer.generate_candidate_embedding(candidate)

        # On requête ChromaDB pour obtenir le Top-50 le plus proche
        dense_results = query_similar_jobs(query_embedding=candidate_vector, n_results=min(80, len(all_offers_list)))
        
        dense_ranking: List[str] = []
        dense_scores_map: Dict[str, float] = {}
        for item in dense_results:
            jid = item["job_id"]
            if jid in eligible_job_ids:
                dense_ranking.append(jid)
                dense_scores_map[jid] = item.get("cosine_similarity", 0.0)

        # ==============================================================================
        # ÉTAGE 2B : SPARSE RETRIEVAL (bm25s via matrices creuses)
        # ==============================================================================
        sparse_results = self.bm25.search(
            query=candidate_query_text,
            top_k=min(50, total_eligible),
            eligible_job_ids=eligible_job_ids
        )

        sparse_ranking: List[str] = []
        sparse_scores_map: Dict[str, float] = {}
        for item in sparse_results:
            jid = item["job_id"]
            sparse_ranking.append(jid)
            sparse_scores_map[jid] = item.get("bm25_score", 0.0)

        # ==============================================================================
        # ÉTAGE 3 : RECOUVREMENT DES COMPÉTENCES (Jaccard + Recall) & SKILL GAPS
        # ==============================================================================
        # Ensemble des offres candidates récoltées par Dense ou Sparse
        candidate_pool_ids = list(dict.fromkeys(dense_ranking[:30] + sparse_ranking[:30]))
        if not candidate_pool_ids:
            candidate_pool_ids = list(eligible_job_ids)[:20]

        corpus_skills = [
            o.get("competences_necessaires", []) for o in self.offers_lookup.values()
        ]
        idf_weights = SkillMatcher.compute_idf_weights(corpus_skills)

        skill_matches_map: Dict[str, Dict[str, Any]] = {}
        for jid in candidate_pool_ids:
            job_data = self.offers_lookup.get(jid, {})
            req_skills = job_data.get("competences_necessaires", [])
            match_res = SkillMatcher.match_skills(
                candidate_skills=candidate.hard_skills,
                job_skills=req_skills,
                idf_weights=idf_weights,
                use_soft_matching=True,
            )
            skill_matches_map[jid] = match_res

        # Classement par score de compétences
        skills_ranking = sorted(
            candidate_pool_ids,
            key=lambda jid: skill_matches_map[jid]["skill_score"],
            reverse=True
        )

        # ==============================================================================
        # ÉTAGE 4 : FUSION RRF (Reciprocal Rank Fusion)
        # ==============================================================================
        rrf_fused = ReciprocalRankFusion.fuse_rankings(
            ranked_lists={
                "dense": dense_ranking,
                "sparse": sparse_ranking,
                "skills": skills_ranking
            },
            channel_weights={"dense": 1.0, "sparse": 0.9, "skills": 0.8},
            k=60,
            top_k=20
        )

        rrf_map: Dict[str, float] = {r["job_id"]: r["normalized_score"] for r in rrf_fused}
        top_20_ids = [r["job_id"] for r in rrf_fused]

        # ==============================================================================
        # ÉTAGE 5 : RE-RANKING CROSS-ENCODER (FlashRank ONNX 4 Mo)
        # ==============================================================================
        passages_to_rerank = []
        for jid in top_20_ids:
            job_data = self.offers_lookup.get(jid, {})
            passage_text = (
                f"{job_data.get('poste', '')} - {job_data.get('company', '')}\n"
                f"Missions: {job_data.get('mission', '')[:500]}\n"
                f"Compétences: {', '.join(job_data.get('competences_necessaires', []))}"
            )
            passages_to_rerank.append({
                "job_id": jid,
                "text": passage_text,
                "data": job_data
            })

        # Re-ranking de TOUT le pool Top-20 avant calcul du score calibré et tri final
        reranked_passages = self.reranker.rerank(
            query=candidate_query_text,
            passages=passages_to_rerank,
            top_k=len(passages_to_rerank)
        )

        # ==============================================================================
        # ASSEMBLAGE DU RÉSULTAT FINAL (Stage 2 : Convex Combination Calibrée + Séniorité)
        # ==============================================================================
        scored_recs: List[JobRecommendation] = []
        for item in reranked_passages:
            jid = item["job_id"]
            job_data = item["data"]
            sk_info = skill_matches_map.get(jid, {})

            score_rrf = rrf_map.get(jid, 0.5)
            score_cross = float(item.get("cross_encoder_score", 0.5))
            score_skill = float(sk_info.get("skill_score", 0.5))
            score_dense = float(dense_scores_map.get(jid, 0.5))
            score_sparse = float(sparse_scores_map.get(jid, 0.0))

            # Adéquation expérience & séniorité (détecte Senior/Lead dans le titre)
            req_xp = job_data.get("min_experience_years", 0.0)
            cand_xp = candidate.annees_experience_totale
            score_exp, xp_status = _compute_experience_alignment(
                job_data.get("poste", ""), req_xp, cand_xp
            )

            # Formule Stage 2 calibrée sur signaux absolus (RRF sert uniquement au Stage 1 Recall)
            final_composite = (
                (0.45 * score_cross) +
                (0.30 * score_skill) +
                (0.15 * score_dense) +
                (0.10 * score_exp)
            )
            if xp_status == "ecart":
                final_composite *= (0.85 + 0.15 * score_exp)
            final_composite = round(min(1.0, max(0.0, final_composite)), 4)

            rec = JobRecommendation(
                job_id=jid,
                poste=job_data.get("poste", ""),
                company=job_data.get("company", ""),
                location=job_data.get("location", "France"),
                type_de_contrat=job_data.get("type_de_contrat", ""),
                secteur=job_data.get("secteur", ""),
                source_url=job_data.get("source_url") or "",
                source=job_data.get("source") or "",
                final_score=final_composite,
                match_percentage=round(final_composite * 100, 1),
                rank=0,
                channel_scores={
                    "dense_cosine": round(score_dense, 4),
                    "sparse_bm25": round(score_sparse, 4),
                    "skills_score": round(score_skill, 4),
                    "rrf_score": round(score_rrf, 4),
                    "cross_encoder_score": round(score_cross, 4),
                    "experience_score": round(score_exp, 4),
                },
                matched_skills=sk_info.get("matched_skills", []),
                missing_skills=sk_info.get("missing_skills", []),
                extra_skills=sk_info.get("extra_skills", []),
                skill_coverage_rate=sk_info.get("coverage_rate", 0.0),
                niveau_etude_min=job_data.get("niveau_etude_min", 0),
                experience_status=xp_status
            )
            scored_recs.append(rec)

        scored_recs.sort(key=lambda r: r.final_score, reverse=True)
        recommendations: List[JobRecommendation] = []
        for rank_idx, rec in enumerate(scored_recs[:top_k], 1):
            rec.rank = rank_idx
            recommendations.append(rec)

        duration_ms = round((time.time() - t_start) * 1000, 2)

        return RecommendationResult(
            candidate_id=candidate.id,
            candidate_name=candidate.nom,
            poste_cible=candidate.poste_cible,
            domaine_cible=candidate.domaine_cible,
            type_contrat_cible=candidate.type_contrat_cible,
            secteur_cible=candidate.secteur_cible,
            total_eligible_offers=total_eligible,
            execution_latency_ms=duration_ms,
            recommendations=recommendations
        )

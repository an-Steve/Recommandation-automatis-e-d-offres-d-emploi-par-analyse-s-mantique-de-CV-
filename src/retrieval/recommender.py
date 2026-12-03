"""
src/retrieval/recommender.py
Pipeline complet CV -> recommandations, sans Flask ni base SQL :
Docling -> profil (LLM + règles) -> recherche hybride (Top 50) -> sans alternances ni doublons -> reranker (Top K)
-> explications.

Les modèles lourds (Docling, reranker, index BM25) vivent dans cet objet : on le crée une seule fois
et on le réutilise pour toutes les requêtes. Un verrou sérialise les appels, car Docling, le reranker
et le LLM local supportent mal plusieurs requêtes en parallèle.

Usage :
    python src/retrieval/recommender.py mon_cv.pdf [CDI,Stage]
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import logging
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.config import settings
from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.offer_filters import filter_work_study, group_duplicates
from src.utils.job_filters import metadata_matches

logger = logging.getLogger(__name__)

MIN_CV_CHARS = 50       # en dessous, le CV est illisible (scan sans OCR, fichier vide)
RETRIEVAL_TOP_K = 50    # candidats gardés par le retriever : le filtrage des alternances et doublons en retire une partie
FILTERED_RETRIEVAL_TOP_K = 150  # avec un filtre de site, contrat ou lieu, on cherche plus large avant de filtrer
def _default_rerank_pool() -> int:
    try:
        from src.utils.hardware_profiler import get_hardware_profile
        hw = get_hardware_profile()
        if hw.device == "cuda" and hw.tier in ("gpu_mid", "gpu_high"):
            return max(int(settings.RERANK_POOL), 60)
    except Exception:
        pass
    return int(settings.RERANK_POOL)


RERANK_POOL = _default_rerank_pool()  # 60 sur GPU (RTX 4060+), 20 sur CPU


def sort_by_final_score(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Trie sur place du meilleur au moins bon score affiché. Le reranker classe sur la pertinence seule : les
    pénalités du score final (expérience, diplôme, compétences) peuvent inverser deux offres proches. Tri stable :
    à score égal, l'ordre du reranker est conservé."""
    offers.sort(key=lambda o: o["evaluation"].get("final_score") or 0, reverse=True)
    return offers


class UnreadableCVError(ValueError):
    """Le CV ne contient pas assez de texte exploitable."""


@dataclass
class RecommendationResult:
    markdown: str
    profile: CandidateProfile
    # Une entrée par offre recommandée : {"evaluation": <ligne table evaluations>, "metadata": <métadonnées Chroma>}
    offers: List[Dict[str, Any]] = field(default_factory=list)
    filters: Dict[str, List[str]] = field(default_factory=dict)  # sites, contrats et lieux demandés
    notes: List[str] = field(default_factory=list)  # décisions du graphe (recherche élargie, explication corrigée)


class RecommendationPipeline:
    """Enchaîne les 5 modules. Les composants sont injectables (tests) ; sinon créés avec leurs réglages par défaut."""

    def __init__(self, parser=None, extractor=None, retriever=None, reranker=None, explainer=None):
        # Les constructeurs sont légers : les modèles ne se chargent qu'au premier appel
        if parser is None:
            from src.parsers.docling_parser import DoclingCVParser
            parser = DoclingCVParser()
        if extractor is None:
            from src.parsers.profile_extractor import ProfileExtractor
            extractor = ProfileExtractor()
            if settings.PROFILE_CACHE_ENABLED:
                from src.parsers.profile_cache import CachedProfileExtractor
                extractor = CachedProfileExtractor(extractor, model_tag=settings.LLM_EXTRACTION_MODEL)
        if retriever is None:
            from src.retrieval.hybrid_retriever import HybridRetriever
            retriever = HybridRetriever()
        if reranker is None:
            from src.retrieval.reranker import Reranker
            reranker = Reranker()
        if explainer is None:
            from src.retrieval.explainer import Explainer
            explainer = Explainer()
        self.parser, self.extractor, self.retriever = parser, extractor, retriever
        self.reranker, self.explainer = reranker, explainer
        self._lock = threading.Lock()

    def warm_up(self) -> None:
        """Charge à l'avance ce que le premier CV chargerait (Docling, reranker, modèle d'embedding, index BM25, LLM).
        Chaque étape est isolée : un échec est journalisé et n'empêche pas les suivantes ni le serveur de démarrer."""
        steps = [
            ("Docling", lambda: self.parser._get_converter()),
            ("reranker", lambda: self.reranker.model),
            ("recherche (embedding + BM25)", lambda: self.retriever.search(CandidateProfile(target_role="data"), top_k=1)),
            ("LLM Ollama", self._warm_llm),
        ]
        with self._lock:
            for name, step in steps:
                try:
                    step()
                    logger.info(f"Préchauffage : {name} prêt.")
                except Exception as e:
                    logger.warning(f"Préchauffage de {name} impossible : {e}")

    @staticmethod
    def _warm_llm() -> None:
        """Aucun préchauffage Ollama requis : l'extraction utilise GLiNER ONNX en local."""
        return None

    def run(self, cv_path, desired_contract_types: Optional[List[str]] = None, top_k: int = 5,
            sources: Optional[List[str]] = None, regions: Optional[List[str]] = None) -> RecommendationResult:
        """Traite un CV (PDF ou DOCX) et retourne les `top_k` meilleures offres expliquées.
        desired_contract_types, sources (sites) et regions (« france » ou régions) acceptent plusieurs choix ;
        une liste vide ne filtre rien."""
        with self._lock:
            markdown = self.parser.parse(cv_path)
            if len(markdown.strip()) < MIN_CV_CHARS:
                raise UnreadableCVError("Le CV ne contient pas assez de texte exploitable (scan illisible ?).")

            profile = self.extractor.extract(markdown)
            # Choix du candidat dans l'interface (extract() le laisse volontairement vide)
            profile.desired_contract_types = [c.strip() for c in (desired_contract_types or []) if c and c.strip()]
            sources, regions = list(sources or []), list(regions or [])

            # Le contrat n'est pas filtré par Chroma (égalité exacte : « CDD » ne trouverait pas « CDD / Freelance ») :
            # la recherche est large, puis on filtre site, contrat et lieu sur les métadonnées.
            filtered = bool(sources or regions or profile.desired_contract_types)
            search_profile = profile.model_copy(update={"desired_contract_types": []})
            candidates = self.retriever.search(
                search_profile, top_k=FILTERED_RETRIEVAL_TOP_K if filtered else RETRIEVAL_TOP_K)
            candidates = [c for c in candidates if metadata_matches(
                c.get("metadata") or {}, sources, profile.desired_contract_types, regions)]
            # Avant le reranker (le plus lent) : moins d'offres à lire, et des places libérées pour de vraies offres
            candidates = group_duplicates(filter_work_study(candidates, profile))[:RERANK_POOL]
            from src.retrieval.scoring import select_top_by_final_score
            reranked = self.reranker.rerank(profile, candidates, top_k=len(candidates)) if candidates else []
            top = select_top_by_final_score(profile, reranked, top_k=top_k, cv_text=markdown) if reranked else []
            rows = self.explainer.explain_all(profile, top, markdown) if top else []

        metadata_by_id = {o["job_id"]: o["metadata"] for o in top}
        offers = [{"evaluation": row, "metadata": metadata_by_id.get(row["offre_id"], {})} for row in rows]
        sort_by_final_score(offers)
        filters = {"sources": sources, "contracts": profile.desired_contract_types, "regions": regions}
        return RecommendationResult(markdown=markdown, profile=profile, offers=offers, filters=filters)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/retrieval/recommender.py <cv.pdf|cv.docx> [CDI,Stage]")

    contracts = sys.argv[2].split(",") if len(sys.argv) > 2 else []
    result = RecommendationPipeline().run(sys.argv[1], contracts)
    print(f"Profil : {result.profile.full_name} | {result.profile.target_role} | Bac+{result.profile.parcours_academique}")
    for item in result.offers:
        row, meta = item["evaluation"], item["metadata"]
        print(f"\n{row['final_score']}/100 | {meta.get('poste')} - {meta.get('company')} ({meta.get('type_de_contrat')})")
        print(f"  {row['justification']}")

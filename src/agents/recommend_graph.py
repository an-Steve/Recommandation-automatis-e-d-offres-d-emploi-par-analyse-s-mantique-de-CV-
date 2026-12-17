"""
src/agents/recommend_graph.py
Orchestration LangGraph du pipeline CV -> recommandations.

Les modules existants (Docling, extraction, recherche hybride, reranker, explicabilité) ne changent pas :
le graphe les appelle comme des nœuds et ajoute deux décisions que l'enchaînement linéaire n'a pas.

    parse -> extract -> retrieve --(trop peu d'offres)--> widen -> retrieve ...
                            |
                            +--> rerank -> explain -> validate -> FIN

- widen    : si les filtres (site, contrat, lieu) laissent trop peu d'offres, la recherche est relancée une fois
             avec une réserve de candidats plus large (les filtres de l'utilisateur ne sont jamais relâchés).
- validate : le texte du LLM ne doit citer aucune compétence absente des faits calculés ; sinon une reprise,
             puis le texte de repli sans LLM.

`RecommendationGraph.run()` renvoie le même `RecommendationResult` que `RecommendationPipeline.run()`.
`RecommendationGraph.stream()` émet un événement par nœud, pour afficher une progression.

Usage :
    python src/agents/recommend_graph.py mon_cv.pdf [CDI,Stage]
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import logging
import re
from typing import Any, Dict, Iterator, List, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.explainer import job_skills
from src.retrieval.offer_filters import filter_work_study, group_duplicates
from src.retrieval.recommender import (
    FILTERED_RETRIEVAL_TOP_K, MIN_CV_CHARS, RERANK_POOL, RETRIEVAL_TOP_K,
    RecommendationPipeline, RecommendationResult, UnreadableCVError, sort_by_final_score,
)
from src.utils.job_filters import metadata_matches
from src.utils.skill_text import is_soft_skill

logger = logging.getLogger(__name__)

MIN_RESULTS = 5          # en dessous, on élargit la recherche (une fois)
WIDE_RETRIEVAL_TOP_K = 400
MAX_EXPLAIN_RETRIES = 1


class GraphState(TypedDict, total=False):
    # Entrées
    cv_path: str
    desired_contract_types: List[str]
    top_k: int
    sources: List[str]
    regions: List[str]
    overrides: Dict[str, Any]
    # Valeurs intermédiaires
    markdown: str
    profile: CandidateProfile
    candidates: List[Dict[str, Any]]
    widened: bool
    top: List[Dict[str, Any]]
    rows: List[Dict[str, Any]]
    notes: List[str]


def _mentions(text: str, skill: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(skill.lower())}(?!\w)", text.lower()))


def unsupported_skills(text: str, allowed: List[str], vocabulary: List[str], context: str = "") -> List[str]:
    """Compétences du vocabulaire citées dans `text` alors qu'elles ne figurent pas dans `allowed`.
    `context` = textes donnés au LLM parmi les faits (poste visé, titre de l'offre) : les citer n'est pas inventer."""
    allowed_lower = {a.lower() for a in allowed}
    return sorted({v for v in vocabulary if v and v.lower() not in allowed_lower
                   and _mentions(text, v) and not _mentions(context, v)})


class RecommendationGraph:
    """Graphe LangGraph construit sur les composants d'un `RecommendationPipeline` (injectable pour les tests)."""

    def __init__(self, pipeline: Optional[RecommendationPipeline] = None):
        self.pipeline = pipeline or RecommendationPipeline()
        self.graph = self._build()

    # ------------------------------------------------------------------ nœuds
    def _parse(self, state: GraphState) -> GraphState:
        markdown = self.pipeline.parser.parse(state["cv_path"])
        if len(markdown.strip()) < MIN_CV_CHARS:
            raise UnreadableCVError("Le CV ne contient pas assez de texte exploitable (scan illisible ?).")
        return {"markdown": markdown, "notes": []}

    def _extract(self, state: GraphState) -> GraphState:
        profile = self.pipeline.extractor.extract(state["markdown"])
        # Choix du candidat dans l'interface (extract() le laisse volontairement vide)
        profile.desired_contract_types = [c.strip() for c in state.get("desired_contract_types", []) if c and c.strip()]
        overrides = state.get("overrides") or {}
        if overrides.get("domain"):
            profile.domain = str(overrides["domain"]).strip()
        if overrides.get("target_role"):
            profile.target_role = str(overrides["target_role"]).strip()
        if isinstance(overrides.get("competences"), list) and overrides["competences"]:
            profile.competences = [str(s).strip() for s in overrides["competences"] if str(s).strip()]
        return {"profile": profile}

    def _filtered(self, state: GraphState) -> bool:
        return bool(state.get("sources") or state.get("regions") or state["profile"].desired_contract_types)

    def _retrieve(self, state: GraphState) -> GraphState:
        profile = state["profile"]
        if state.get("widened"):
            top_k = WIDE_RETRIEVAL_TOP_K
        else:
            top_k = FILTERED_RETRIEVAL_TOP_K if self._filtered(state) else RETRIEVAL_TOP_K
        # Le contrat est imposé en filtre Python : Chroma ne sait pas faire « CDD » = « CDD / Freelance »
        search_profile = profile.model_copy(update={"desired_contract_types": []})
        candidates = self.pipeline.retriever.search(search_profile, top_k=top_k)
        candidates = [c for c in candidates if metadata_matches(
            c.get("metadata") or {}, state.get("sources", []), profile.desired_contract_types, state.get("regions", []))]
        candidates = group_duplicates(filter_work_study(candidates, profile))
        return {"candidates": candidates[:RERANK_POOL]}

    def _widen(self, state: GraphState) -> GraphState:
        note = (f"Peu d'offres ({len(state['candidates'])}) avec ces filtres : recherche élargie "
                f"à {WIDE_RETRIEVAL_TOP_K} candidats.")
        logger.info(note)
        return {"widened": True, "notes": [*state.get("notes", []), note]}

    def _rerank(self, state: GraphState) -> GraphState:
        from src.retrieval.scoring import select_top_by_final_score
        candidates = state["candidates"]
        if not candidates:
            return {"top": []}
        reranked = self.pipeline.reranker.rerank(state["profile"], candidates, top_k=len(candidates))
        top = select_top_by_final_score(
            state["profile"], reranked, top_k=state["top_k"], cv_text=state.get("markdown", "")
        )
        return {"top": top}

    def _explain(self, state: GraphState) -> GraphState:
        return {"rows": self.pipeline.explainer.explain_all(state["profile"], state["top"], state["markdown"])}

    def _validate(self, state: GraphState) -> GraphState:
        """Écarte les textes du LLM qui citent une compétence que ni le CV ni l'offre ne mentionnent."""
        explainer, profile, notes = self.pipeline.explainer, state["profile"], list(state.get("notes", []))
        if not hasattr(explainer, "explain") or not hasattr(explainer, "_fallback"):
            return {}
        offers = {o["job_id"]: o for o in state["top"]}
        # Vocabulaire = compétences de tout le lot de candidats : une compétence d'une autre offre ne doit pas fuiter
        vocabulary = sorted({s for o in state["candidates"] for s in job_skills(o["document"])} | set(profile.competences))
        vocabulary = [s for s in vocabulary if not is_soft_skill(s)]  # les qualités ne sont pas des compétences à prouver
        rows = []
        for row in state["rows"]:
            offer = offers[row["offre_id"]]
            allowed = [*profile.competences, *job_skills(offer["document"])]
            meta = offer.get("metadata") or {}
            context = f"{profile.target_role} {meta.get('poste', '')} {meta.get('company', '')}"
            for attempt in range(MAX_EXPLAIN_RETRIES + 1):
                bad = unsupported_skills(f"{row['justification']} {row['conseils_candidature']}", allowed, vocabulary, context)
                if not bad:
                    break
                if attempt < MAX_EXPLAIN_RETRIES:
                    notes.append(f"{row['offre_id']} : compétences non fondées {bad}, explication régénérée.")
                    row = explainer.explain(profile, offer, state["markdown"])
                else:
                    notes.append(f"{row['offre_id']} : compétences non fondées {bad}, texte de repli utilisé.")
                    fallback = explainer._fallback(row["matched_skills"], row["missing_skills"])
                    row = {**row, "justification": fallback.justification, "conseils_candidature": fallback.conseils}
            rows.append(row)
        return {"rows": rows, "notes": notes}

    # ------------------------------------------------------------------ routage
    def _after_retrieve(self, state: GraphState) -> str:
        if len(state["candidates"]) < MIN_RESULTS and not state.get("widened"):
            return "widen"
        return "rerank" if state["candidates"] else END

    def _build(self):
        g = StateGraph(GraphState)
        for name, fn in [("parse", self._parse), ("extract", self._extract), ("retrieve", self._retrieve),
                         ("widen", self._widen), ("rerank", self._rerank), ("explain", self._explain),
                         ("validate", self._validate)]:
            g.add_node(name, fn)
        g.add_edge(START, "parse")
        g.add_edge("parse", "extract")
        g.add_edge("extract", "retrieve")
        g.add_conditional_edges("retrieve", self._after_retrieve, {"widen": "widen", "rerank": "rerank", END: END})
        g.add_edge("widen", "retrieve")
        g.add_edge("rerank", "explain")
        g.add_edge("explain", "validate")
        g.add_edge("validate", END)
        return g.compile()

    # ------------------------------------------------------------------ API publique
    def _initial_state(self, cv_path, desired_contract_types, top_k, sources, regions, overrides=None) -> GraphState:
        return {"cv_path": str(cv_path), "desired_contract_types": list(desired_contract_types or []),
                "top_k": top_k, "sources": list(sources or []), "regions": list(regions or []),
                "overrides": dict(overrides or {})}

    @staticmethod
    def _to_result(state: GraphState) -> RecommendationResult:
        profile, top = state["profile"], state.get("top", [])
        metadata_by_id = {o["job_id"]: o["metadata"] for o in top}
        offers = [{"evaluation": row, "metadata": metadata_by_id.get(row["offre_id"], {})}
                  for row in state.get("rows", [])]
        sort_by_final_score(offers)
        filters = {"sources": state.get("sources", []), "contracts": profile.desired_contract_types,
                   "regions": state.get("regions", [])}
        return RecommendationResult(markdown=state["markdown"], profile=profile, offers=offers, filters=filters,
                                    notes=state.get("notes", []))

    def run(self, cv_path, desired_contract_types: Optional[List[str]] = None, top_k: int = 5,
            sources: Optional[List[str]] = None, regions: Optional[List[str]] = None,
            overrides: Optional[Dict[str, Any]] = None) -> RecommendationResult:
        """Même signature et même résultat que `RecommendationPipeline.run`. Les appels sont sérialisés."""
        state = self._initial_state(cv_path, desired_contract_types, top_k, sources, regions, overrides)
        with self.pipeline._lock:
            final = self.graph.invoke(state)
        return self._to_result(final)

    def stream(self, cv_path, desired_contract_types: Optional[List[str]] = None, top_k: int = 5,
               sources: Optional[List[str]] = None, regions: Optional[List[str]] = None,
               overrides: Optional[Dict[str, Any]] = None) -> Iterator[Dict[str, Any]]:
        """Émet {"node": nom} après chaque nœud, puis {"node": "done", "result": RecommendationResult}."""
        state = self._initial_state(cv_path, desired_contract_types, top_k, sources, regions, overrides)
        with self.pipeline._lock:
            for update in self.graph.stream(state, stream_mode="updates"):
                for node, delta in update.items():
                    state.update(delta)
                    yield {"node": node}
        yield {"node": "done", "result": self._to_result(state)}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/agents/recommend_graph.py <cv.pdf|cv.docx> [CDI,Stage]")

    contracts = sys.argv[2].split(",") if len(sys.argv) > 2 else []
    for event in RecommendationGraph().stream(sys.argv[1], contracts):
        if event["node"] != "done":
            print(f"étape terminée : {event['node']}")
            continue
        result = event["result"]
        print(f"Profil : {result.profile.full_name} | {result.profile.target_role} | Bac+{result.profile.parcours_academique}")
        for item in result.offers:
            row, meta = item["evaluation"], item["metadata"]
            print(f"\n{row['final_score']}/100 | {meta.get('poste')} - {meta.get('company')} ({meta.get('type_de_contrat')})")
            print(f"  {row['justification']}")

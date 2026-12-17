"""
src/retrieval/hybrid_retriever.py
Recherche hybride CV -> offres : pré-filtre sur métadonnées, puis recherche dense (ChromaDB)
et lexicale (BM25), fusionnées par Reciprocal Rank Fusion (RRF). Retourne le Top K pour le reranker.

    RRF(d) = alpha / (k + rang_dense(d)) + (1 - alpha) / (k + rang_bm25(d))     k = 60, alpha = 0,50 (RRF_ALPHA)

- Dense : la requête reprend le gabarit canonique des offres (job_indexer.build_canonical_job_document)
  pour que la similarité cosinus compare des textes de même forme.
- BM25 : retrouve les mots exacts (« Docker », « PyTorch ») que l'embedding peut diluer. L'index est
  construit une fois à partir des documents déjà présents dans ChromaDB, sans second stockage.
- Les scores dense et BM25 sont conservés dans le résultat (table `evaluations`, étude d'ablation).

Usage :
    python src/retrieval/hybrid_retriever.py mon_cv.pdf
"""

import sys
from pathlib import Path

# Résolution de la racine du projet pour exécution directe
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import re
import hashlib
import logging
import unicodedata
from typing import Any, Dict, List, Optional

from rank_bm25 import BM25Okapi

from src.parsers.profile_extractor import CandidateProfile

logger = logging.getLogger(__name__)

RRF_K = 60
RRF_ALPHA = 0.50      # poids du dense dans la fusion
CANDIDATES = 100      # candidats gardés par méthode avant fusion


TOKEN_RE = re.compile(r"\w+(?:\+\+|#)?")  # garde « c++ » et « c# » au lieu de les réduire à « c »


def _normalize_token(token: str) -> str:
    """Pluriel simple retiré (« développeurs » -> « développeur ») ; les mots courts (« sql », « bus ») sont laissés."""
    return token[:-1] if len(token) > 4 and token.endswith("s") else token


def tokenize(text: str) -> List[str]:
    """Mots en minuscules, sans accents (« données » = « donnees »), pluriel simple retiré.
    Même fonction pour les offres et la requête : les deux côtés restent comparables."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [_normalize_token(t) for t in TOKEN_RE.findall(text)]


def build_dense_query(profile: CandidateProfile) -> str:
    """Texte de requête au même gabarit que le document canonique d'une offre."""
    diploma = f"Bac+{profile.parcours_academique}" if profile.parcours_academique > 0 else "Non spécifié"
    exp = f"{profile.total_experience_years:.1f} an(s)" if profile.total_experience_years > 0 else "Débutant / Non spécifié"
    skills = ", ".join(profile.competences) or "Non spécifié"
    return "\n".join([
        f"[INTITULÉ DU POSTE] : {profile.target_role}",
        f"[COMPÉTENCES TECHNIQUES CLÉS] : {skills}",
        f"[NIVEAU D'ÉTUDES & EXPÉRIENCE] : Diplôme {diploma} | Expérience minimale {exp}",
    ])


def build_filter(profile: CandidateProfile) -> Optional[Dict[str, Any]]:
    """Pré-filtre strict : on n'écarte que les offres exigeant plus d'études ou un autre contrat."""
    conditions = []
    if profile.parcours_academique > 0:
        conditions.append({"niveau_etude_min": {"$lte": profile.parcours_academique}})
    if profile.desired_contract_types:
        conditions.append({"type_de_contrat": {"$in": profile.desired_contract_types}})
    if not conditions:
        return None
    return conditions[0] if len(conditions) == 1 else {"$and": conditions}


class HybridRetriever:
    """Recherche hybride dense + BM25 sur la collection ChromaDB des offres."""

    def __init__(self, collection=None, alpha: float = RRF_ALPHA):
        self._collection = collection
        self.alpha = alpha
        self._bm25: Optional[BM25Okapi] = None
        self._bm25_ids: List[str] = []
        self._bm25_signature: Optional[str] = None

    def invalidate_bm25(self) -> None:
        """Force la reconstruction de l'index BM25 au prochain appel (après une mise à jour du contenu des offres)."""
        self._bm25_signature = None

    @property
    def collection(self):
        if self._collection is None:  # import tardif : pas de connexion Chroma tant qu'on n'en a pas besoin
            from src.database.vector_store import get_offres_collection
            self._collection = get_offres_collection()
        return self._collection

    def _bm25_index(self) -> Optional[BM25Okapi]:
        """Construit l'index BM25 une fois, le reconstruit si l'ensemble des offres a changé.
        La signature porte sur les identifiants (pas seulement leur nombre) : remplacer des offres par d'autres
        en gardant le même total est détecté. Une modification de texte sur un même identifiant ne l'est pas :
        appeler invalidate_bm25() dans ce cas."""
        ids = self.collection.get(include=[])["ids"]
        signature = hashlib.md5("\n".join(sorted(ids)).encode()).hexdigest()
        if signature != self._bm25_signature:
            data = self.collection.get(include=["documents"])
            self._bm25_ids = data["ids"]
            self._bm25 = BM25Okapi([tokenize(d) for d in data["documents"]]) if data["ids"] else None
            self._bm25_signature = signature
        return self._bm25

    def search(self, profile: CandidateProfile, top_k: int = 30) -> List[Dict[str, Any]]:
        """Retourne les `top_k` meilleures offres, triées par score RRF décroissant."""
        where = build_filter(profile)
        total = self.collection.count()
        if total == 0:
            logger.warning("⚠️ Collection d'offres vide : rien à rechercher.")
            return []

        # 1. Dense : classement par similarité cosinus
        dense = self.collection.query(
            query_texts=[build_dense_query(profile)],
            n_results=min(CANDIDATES, total),  # Chroma râle si on demande plus de résultats que d'éléments
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        dense_hits = {
            job_id: {"cosine": round(1.0 - dist, 4), "document": doc, "metadata": meta}
            for job_id, dist, doc, meta in zip(
                dense["ids"][0], dense["distances"][0], dense["documents"][0], dense["metadatas"][0]
            )
        }

        # 2. Lexical : BM25 sur le titre visé et les compétences, limité aux offres autorisées par le filtre
        bm25_hits: Dict[str, float] = {}
        bm25 = self._bm25_index()
        query_tokens = tokenize(" ".join([profile.target_role] + profile.competences))
        if bm25 and query_tokens:
            allowed = set(self.collection.get(where=where, include=[])["ids"]) if where else None
            scored = zip(self._bm25_ids, bm25.get_scores(query_tokens))
            ranked = sorted(
                ((s, i) for i, s in scored if s > 0 and (allowed is None or i in allowed)), reverse=True
            )[:CANDIDATES]
            bm25_hits = {job_id: float(score) for score, job_id in ranked}

        # 3. Fusion RRF (les dictionnaires conservent l'ordre de classement)
        fused: Dict[str, float] = {}
        for rank, job_id in enumerate(dense_hits, start=1):
            fused[job_id] = fused.get(job_id, 0.0) + self.alpha / (RRF_K + rank)
        for rank, job_id in enumerate(bm25_hits, start=1):
            fused[job_id] = fused.get(job_id, 0.0) + (1 - self.alpha) / (RRF_K + rank)
        best_ids = sorted(fused, key=fused.get, reverse=True)[:top_k]

        # Les offres trouvées seulement par BM25 n'ont pas encore leur texte : une seule requête pour les compléter
        missing = [i for i in best_ids if i not in dense_hits]
        extra = {}
        if missing:
            got = self.collection.get(ids=missing, include=["documents", "metadatas"])
            extra = {i: (d, m) for i, d, m in zip(got["ids"], got["documents"], got["metadatas"])}

        results = []
        for job_id in best_ids:
            hit = dense_hits.get(job_id)
            document, metadata = (hit["document"], hit["metadata"]) if hit else extra[job_id]
            results.append({
                "job_id": job_id,
                "rrf_score": round(fused[job_id], 6),
                "cosine_similarity": hit["cosine"] if hit else None,
                "bm25_score": round(bm25_hits[job_id], 4) if job_id in bm25_hits else None,
                "document": document,
                "metadata": metadata,
            })
        return results


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    if len(sys.argv) < 2:
        sys.exit("Usage : python src/retrieval/hybrid_retriever.py <cv.pdf|cv.docx> [modèle Ollama]")

    from src.parsers.docling_parser import DoclingCVParser
    from src.parsers.profile_extractor import ProfileExtractor

    cv_profile = ProfileExtractor(model=sys.argv[2] if len(sys.argv) > 2 else None).extract(
        DoclingCVParser().parse(sys.argv[1])
    )
    print(f"Profil : {cv_profile.full_name} | {cv_profile.target_role} | Bac+{cv_profile.parcours_academique}")
    for i, r in enumerate(HybridRetriever().search(cv_profile, top_k=10), start=1):
        m = r["metadata"]
        print(f"{i:>2}. {r['rrf_score']:.4f} | cos={r['cosine_similarity']} bm25={r['bm25_score']} | "
              f"{m.get('poste')} - {m.get('company')} ({m.get('type_de_contrat')})")

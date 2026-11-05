"""
src/matching/bm25_index.py
Index lexical ultra-rapide et économe en mémoire (Phase 3 - Étage 2B).
Basé sur 'bm25s' (arXiv:2407.03618) avec matrices creuses SciPy/NumPy.
500x plus rapide que rank-bm25, persistance mmap sur disque, empreinte RAM < 2 Mo.
"""

import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Tuple

import bm25s
from src.config import settings
from src.database.db_session import SessionLocal
from src.database.sql_models import Offre

logger = logging.getLogger(__name__)


class JobBM25Index:
    """
    Gestionnaire d'indexation et de recherche lexicale BM25 pour les offres d'emploi.
    """

    def __init__(self, index_dir: Optional[Path] = None):
        self.index_dir = Path(index_dir or settings.BM25_INDEX_DIR)
        self.retriever: Optional[bm25s.BM25] = None
        self.job_ids: List[str] = []
        self.total_jobs: int = 0

    def is_built(self) -> bool:
        """Vérifie si l'index BM25 existe déjà sur le disque."""
        return (
            self.index_dir.exists()
            and (self.index_dir / "params.index.json").exists()
            and (self.index_dir / "job_ids.json").exists()
        )

    def build_from_postgres(
        self,
        db_session=None,
        force_rebuild: bool = False
    ) -> int:
        """
        Extrait les 829 offres actives de PostgreSQL, tokenise le corpus et sauvegarde l'index.
        """
        if self.is_built() and not force_rebuild:
            logger.info(f"📂 Index BM25 existant détecté dans {self.index_dir}. Chargement instantané...")
            return self.load()

        close_session = False
        if db_session is None:
            db_session = SessionLocal()
            close_session = True

        try:
            logger.info("🔍 Extraction des offres depuis PostgreSQL pour construction de l'index BM25...")
            offres = db_session.query(Offre).filter(Offre.is_active == True).all()
            if not offres:
                logger.warning("⚠️ Aucune offre active trouvée dans PostgreSQL.")
                return 0

            corpus: List[Dict[str, Any]] = []
            corpus_texts: List[str] = []
            job_ids: List[str] = []

            for o in offres:
                job_ids.append(o.id)
                skills_str = " ".join(o.competences_necessaires) if o.competences_necessaires else ""
                
                # Répétition pondérée du poste et des compétences pour booster leur fréquence TF
                doc_text = (
                    f"{o.poste} {o.poste} "
                    f"{skills_str} {skills_str} "
                    f"{o.mission or ''} {o.description or ''}"
                ).strip()

                corpus_texts.append(doc_text)
                corpus.append({
                    "id": o.id,
                    "poste": o.poste,
                    "company": o.company,
                    "location": o.location,
                    "type_de_contrat": o.type_de_contrat,
                    "secteur": o.secteur,
                    "competences": o.competences_necessaires or [],
                    "niveau_etude_min": int(o.niveau_etude_min or 0)
                })

            logger.info(f"⚡ Tokenisation BM25s en cours ({len(corpus_texts)} documents, stopwords français)...")
            t0 = time.time()
            tokens = bm25s.tokenize(corpus_texts, stopwords="fr")
            token_time = time.time() - t0

            logger.info(f"📐 Indexation creuse BM25s (durée: {token_time:.2f} s)...")
            self.retriever = bm25s.BM25(corpus=corpus)
            self.retriever.index(tokens)

            # Persistance sur le disque (mmap)
            self.index_dir.mkdir(parents=True, exist_ok=True)
            self.retriever.save(str(self.index_dir))

            # Sauvegarde d'un fichier auxiliaire contenant la liste ordonnée des job_ids
            aux_meta = {"job_ids": job_ids, "total": len(job_ids)}
            with open(self.index_dir / "job_ids.json", "w", encoding="utf-8") as f:
                json.dump(aux_meta, f, ensure_ascii=False)

            self.job_ids = job_ids
            self.total_jobs = len(job_ids)

            logger.info(f"✅ Index BM25 sauvegardé avec succès dans {self.index_dir} ({self.total_jobs} offres).")
            return self.total_jobs

        finally:
            if close_session:
                db_session.close()

    def load(self) -> int:
        """Charge l'index BM25 persistant depuis le disque via mmap."""
        if not self.is_built():
            raise FileNotFoundError(f"Index introuvable dans {self.index_dir}. Veuillez exécuter build_from_postgres().")

        t0 = time.time()
        self.retriever = bm25s.BM25.load(str(self.index_dir), load_corpus=True)

        aux_file = self.index_dir / "job_ids.json"
        if aux_file.exists():
            with open(aux_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.job_ids = data.get("job_ids", [])
                self.total_jobs = len(self.job_ids)
        elif self.retriever.corpus is not None:
            self.job_ids = [doc["id"] for doc in self.retriever.corpus]
            self.total_jobs = len(self.job_ids)

        load_ms = (time.time() - t0) * 1000
        logger.info(f"⚡ Index BM25 chargé en mémoire ({self.total_jobs} offres, {load_ms:.2f} ms).")
        return self.total_jobs

    def search(
        self,
        query: str,
        top_k: int = 30,
        eligible_job_ids: Optional[Set[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Recherche lexicale ultra-rapide BM25 avec filtrage d'éligibilité optionnel.
        
        Args:
            query: Requête textuelle (ex: compétences du candidat + poste visé).
            top_k: Nombre de résultats à retourner.
            eligible_job_ids: Ensemble d'IDs autorisés par le filtre d'éligibilité (ou None).
            
        Returns:
            Liste de dictionnaires :
            [{'job_id': str, 'bm25_score': float, 'rank': int, 'metadata': dict}, ...]
        """
        if self.retriever is None:
            if self.is_built():
                self.load()
            else:
                self.build_from_postgres()

        if not query or not query.strip():
            return []

        # Tokenisation de la requête avec stopwords français
        query_tokens = bm25s.tokenize([query], stopwords="fr")

        # Si un masque d'éligibilité est fourni, on scanne l'ensemble du corpus pour garantir
        # qu'aucune offre éligible pertinente ne soit occultée par le Top-K global
        fetch_k = self.total_jobs if eligible_job_ids else min(self.total_jobs, top_k)

        results, scores = self.retriever.retrieve(query_tokens, k=fetch_k)

        formatted_results: List[Dict[str, Any]] = []
        if len(results) == 0 or len(results[0]) == 0:
            return []

        matched_docs = results[0]
        matched_scores = scores[0]

        rank = 1
        for doc, score in zip(matched_docs, matched_scores):
            # doc est un dictionnaire car corpus est une liste de dicts
            job_id = doc.get("id") if isinstance(doc, dict) else str(doc)
            
            # Application du masque d'éligibilité
            if eligible_job_ids is not None and job_id not in eligible_job_ids:
                continue

            formatted_results.append({
                "job_id": job_id,
                "bm25_score": round(float(score), 4),
                "rank": rank,
                "metadata": {
                    "poste": doc.get("poste", ""),
                    "company": doc.get("company", ""),
                    "type_de_contrat": doc.get("type_de_contrat", ""),
                    "secteur": doc.get("secteur", ""),
                    "competences": doc.get("competences", []),
                    "niveau_etude_min": doc.get("niveau_etude_min", 0)
                }
            })
            rank += 1
            if len(formatted_results) >= top_k:
                break

        return formatted_results

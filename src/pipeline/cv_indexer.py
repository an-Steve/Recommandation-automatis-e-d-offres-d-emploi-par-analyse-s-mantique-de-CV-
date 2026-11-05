"""
src/pipeline/cv_indexer.py
Worker d'Indexation Vectorielle des Candidats pour la Phase 2 (Étape 3).
Projette les profils candidats dans l'espace vectoriel symétrique (768 dimensions)
via FastEmbed ONNX C++ (nomic-ai/nomic-embed-text-v1.5) et les indexe dans ChromaDB.
"""

import sys
import json
import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import settings
from src.parsers.candidate_profile import CandidateProfile
from src.database.vector_store import (
    get_candidats_collection,
    FastEmbedEmbeddingFunction,
    get_embedding_function
)

logger = logging.getLogger(__name__)


class CvIndexer:
    """
    Gestionnaire d'indexation vectorielle dense pour les profils candidats.
    Garantit la symétrie de projection avec les offres d'emploi (nomic-embed-text-v1.5).
    """

    _EMBED_MODEL = None

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL_NAME
        if CvIndexer._EMBED_MODEL is None:
            from fastembed import TextEmbedding
            logger.info(f"⏳ Initialisation FastEmbed ONNX pour CVs ({self.model_name})...")
            CvIndexer._EMBED_MODEL = TextEmbedding(
                model_name=self.model_name,
                cache_dir=str(settings.fastembed_cache_dir)
            )
            logger.info("✅ FastEmbed ONNX prêt pour la vectorisation de CVs.")
        self.embed_model = CvIndexer._EMBED_MODEL
        self.collection = get_candidats_collection()

    def generate_candidate_embedding(self, profile: CandidateProfile) -> List[float]:
        """
        Calcule le vecteur dense (768d) du profil candidat à partir de sa représentation canonique.

        :param profile: Profil candidat normalisé (CandidateProfile)
        :return: Liste de 768 floats (vecteur unitaire)
        """
        canonical_text = profile.to_canonical_embedding_text()
        # FastEmbed retourne un générateur numpy, conversion en list[float]
        embedding_generator = self.embed_model.embed([canonical_text])
        vector = list(next(embedding_generator))
        return [float(x) for x in vector]

    def index_candidate(self, profile: CandidateProfile) -> None:
        """
        Vectorise et indexe un profil candidat unique dans la collection ChromaDB 'candidats'.
        
        :param profile: Profil candidat validé
        """
        vector = self.generate_candidate_embedding(profile)
        canonical_doc = profile.to_canonical_embedding_text()

        # Construction des métadonnées requêtables (types primitifs supportés par ChromaDB)
        metadata = {
            "candidate_id": profile.id,
            "nom": profile.nom or "",
            "email": profile.email or "",
            "telephone": profile.telephone or "",
            "poste_cible": profile.poste_cible or "",
            "domaine_cible": profile.domaine_cible or "",
            "type_contrat_cible": profile.type_contrat_cible or "Indifférent",
            "secteur_cible": profile.secteur_cible or "",
            "niveau_etude_max": int(profile.niveau_etude_max or 0),
            "annees_experience_totale": float(profile.annees_experience_totale or 0.0),
            "hard_skills": ", ".join(profile.hard_skills),
            "soft_skills": ", ".join(profile.soft_skills),
            "source_file": profile.source_file or ""
        }

        self.collection.upsert(
            ids=[profile.id],
            embeddings=[vector],
            documents=[canonical_doc],
            metadatas=[metadata]
        )
        logger.info(f"✅ Candidat '{profile.nom}' ({profile.id}) indexé dans ChromaDB.")

    def index_all_json_candidates(
        self,
        json_dir: Union[str, Path] = Path("data/processed/cvs/json"),
        batch_size: int = 16
    ) -> Dict[str, Any]:
        """
        Indexe par lots l'ensemble des profils JSON candidats présents dans json_dir.
        
        :param json_dir: Chemin vers le dossier contenant les fichiers .json
        :param batch_size: Taille des lots pour l'inférence vectorielle ONNX
        :return: Dictionnaire des métriques d'indexation
        """
        target_dir = Path(json_dir)
        if not target_dir.exists():
            raise FileNotFoundError(f"Le dossier '{target_dir}' n'existe pas.")

        json_files = sorted(list(target_dir.glob("*.json")))
        total_files = len(json_files)

        if total_files == 0:
            logger.warning(f"Aucun fichier JSON candidat trouvé dans {target_dir}.")
            return {"total": 0, "indexed": 0, "duration": 0.0}

        logger.info(f"🚀 Indexation vectorielle par lots de {total_files} candidats...")
        start_time = time.time()

        ids_batch: List[str] = []
        texts_batch: List[str] = []
        metas_batch: List[Dict[str, Any]] = []

        total_indexed = 0

        for p in json_files:
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                profile = CandidateProfile(**data)

                canonical_doc = profile.to_canonical_embedding_text()
                metadata = {
                    "candidate_id": profile.id,
                    "nom": profile.nom or "",
                    "email": profile.email or "",
                    "telephone": profile.telephone or "",
                    "poste_cible": profile.poste_cible or "",
                    "domaine_cible": profile.domaine_cible or "",
                    "type_contrat_cible": profile.type_contrat_cible or "Indifférent",
                    "secteur_cible": profile.secteur_cible or "",
                    "niveau_etude_max": int(profile.niveau_etude_max or 0),
                    "annees_experience_totale": float(profile.annees_experience_totale or 0.0),
                    "hard_skills": ", ".join(profile.hard_skills),
                    "soft_skills": ", ".join(profile.soft_skills),
                    "source_file": profile.source_file or ""
                }

                ids_batch.append(profile.id)
                texts_batch.append(canonical_doc)
                metas_batch.append(metadata)

                # Si le lot atteint batch_size, calcul d'embedding vectoriel groupé
                if len(texts_batch) >= batch_size:
                    self._flush_batch(ids_batch, texts_batch, metas_batch)
                    total_indexed += len(ids_batch)
                    ids_batch, texts_batch, metas_batch = [], [], []

            except Exception as e:
                logger.error(f"❌ Erreur lors du chargement de {p.name}: {e}")

        # Traitement du reliquat
        if ids_batch:
            self._flush_batch(ids_batch, texts_batch, metas_batch)
            total_indexed += len(ids_batch)

        elapsed = time.time() - start_time
        return {
            "total_files": total_files,
            "total_indexed": total_indexed,
            "duration_seconds": round(elapsed, 2),
            "collection_count": self.collection.count(),
            "avg_latency_ms": round((elapsed / max(total_indexed, 1)) * 1000, 2)
        }

    def _flush_batch(
        self,
        ids: List[str],
        texts: List[str],
        metadatas: List[Dict[str, Any]]
    ) -> None:
        """Calcule les vecteurs en batch via FastEmbed ONNX et les insère dans ChromaDB."""
        # Inférence vectorielle groupée (SIMD / C++ multi-threadé)
        embeddings_gen = self.embed_model.embed(texts)
        embeddings = [[float(v) for v in vec] for vec in embeddings_gen]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

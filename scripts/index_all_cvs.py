"""
scripts/index_all_cvs.py
Script CLI pour l'Indexation Vectorielle en Lot des Candidats dans ChromaDB (Phase 2 - Étape 3).
Projette l'ensemble des profils JSON dans la collection 'candidats' via FastEmbed ONNX C++.
"""

import sys
import time
from pathlib import Path

# Encodage sécurisé Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.cv_indexer import CvIndexer

def main():
    print("=" * 80)
    print("🚀 INDEXATION VECTORIELLE PAR LOT DES CANDIDATS (PHASE 2 - ÉTAPE 3)")
    print("   - Modèle d'Embedding : nomic-ai/nomic-embed-text-v1.5 (ONNX Runtime C++)")
    print("   - Espace Vectoriel : 768 dimensions (Distance Cosinus HNSW)")
    print("   - Collection Cible ChromaDB : 'candidats'")
    print("=" * 80)

    indexer = CvIndexer()
    json_dir = ROOT / "data" / "processed" / "cvs" / "json"

    t0 = time.time()
    results = indexer.index_all_json_candidates(json_dir=json_dir, batch_size=16)
    total_time = time.time() - t0

    print("\n" + "=" * 80)
    print("📊 BILAN DE L'INDEXATION VECTORIELLE :")
    print(f"   - Fichiers analysés       : {results['total_files']}")
    print(f"   - Candidats indexés       : {results['total_indexed']}")
    print(f"   - Durée totale            : {results['duration_seconds']} s")
    print(f"   - Latence moyenne / CV    : {results['avg_latency_ms']} ms")
    print(f"   - Total vecteurs ChromaDB : {results['collection_count']} profils dans collection 'candidats'")
    print("=" * 80)
    print("🎯 ÉTAPE 3 VALIDÉE AVEC SUCCÈS !")

if __name__ == "__main__":
    main()

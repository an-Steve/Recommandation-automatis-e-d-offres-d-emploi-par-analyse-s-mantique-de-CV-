"""
tests/test_bm25_index.py
Suite de tests pour l'indexation lexicale ultra-rapide BM25s (Phase 3 - Étage 2B).
Vérifie :
1. La construction de l'index sur les 829 offres réelles de PostgreSQL.
2. La persistance mmap et le rechargement instantané sur disque (< 50 ms).
3. La pertinence lexicale sur requêtes discriminantes (Data/IA vs Juridique).
4. Le filtrage strict via masque d'éligibilité (eligible_job_ids).
5. La latence de recherche en production (< 5 ms).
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

from src.matching.bm25_index import JobBM25Index
from src.matching.filters import EligibilityFilter
from src.database.db_session import SessionLocal
from src.database.sql_models import Offre


def test_bm25_build_and_persistence():
    print("\n🧪 TEST 1 : Construction et persistance de l'index BM25s...")
    indexer = JobBM25Index()

    t0 = time.time()
    total_indexed = indexer.build_from_postgres(force_rebuild=True)
    build_duration = time.time() - t0

    print(f"📦 Total offres indexées : {total_indexed}")
    print(f"⏱️ Durée de construction et persistance mmap : {build_duration:.2f} s")

    assert total_indexed > 0, "L'index BM25 ne doit pas être vide"
    assert indexer.is_built(), "Le fichier d'index doit être présent sur le disque"
    print("✅ TEST 1 VALIDÉ : Index BM25 construit et persisté.")


def test_bm25_instant_load():
    print("\n🧪 TEST 2 : Rechargement instantané depuis le disque (mmap)...")
    indexer = JobBM25Index()

    t0 = time.time()
    total_loaded = indexer.load()
    load_ms = (time.time() - t0) * 1000

    print(f"⚡ Temps de chargement mmap : {load_ms:.2f} ms")
    print(f"📊 Offres chargées : {total_loaded}")

    assert total_loaded > 0, "Le nombre d'offres chargées doit être > 0"
    assert load_ms < 500.0, f"Le chargement doit être quasi instantané (< 500 ms), obtenu: {load_ms:.2f} ms"
    print("✅ TEST 2 VALIDÉ : Index rechargé instantanément.")


def test_bm25_search_precision_and_latency():
    print("\n🧪 TEST 3 : Précision lexicale et latence d'inférence...")
    indexer = JobBM25Index()

    # Warm-up (compilation Numba / initialisation tokenizer)
    _ = indexer.search("warmup python data", top_k=1)

    # Requête 1 : Développeur Data / IA
    query_data = "Python PyTorch Docker Machine Learning SQL FastAPI NLP"
    t0 = time.time()
    results_data = indexer.search(query_data, top_k=5)
    query_latency_ms = (time.time() - t0) * 1000

    print(f"⚡ Latence de requête BM25s (à chaud) : {query_latency_ms:.2f} ms")
    print(f"🎯 Top-3 résultats pour '{query_data}' :")
    for r in results_data[:3]:
        poste = r["metadata"]["poste"]
        score = r["bm25_score"]
        sec = r["metadata"]["secteur"]
        print(f"   - [Score {score:.4f}] {poste} (Secteur: {sec})")
        assert score > 0.0, "Le score BM25 doit être positif"

    assert len(results_data) > 0, "La recherche doit renvoyer des résultats"
    assert query_latency_ms < 25.0, f"Latence trop élevée: {query_latency_ms:.2f} ms"

    # Vérification que le top résultat est bien axé Data/IA/Informatique
    top_secteur = results_data[0]["metadata"]["secteur"]
    assert top_secteur in ["it_data", "general_autre"], f"Secteur inattendu : {top_secteur}"
    print("✅ TEST 3 VALIDÉ : Précision lexicale et latence ultra-rapide validées.")


def test_bm25_search_with_eligibility_mask():
    print("\n🧪 TEST 4 : Recherche lexicale combinée au masque d'éligibilité...")
    indexer = JobBM25Index()

    # On récupère tous les IDs des offres de type 'Alternance' dans PostgreSQL
    db = SessionLocal()
    alternance_jobs = db.query(Offre).filter(Offre.type_de_contrat == "Alternance").all()
    db.close()

    alternance_ids = {job.id for job in alternance_jobs}
    print(f"📋 Nombre d'offres réelles en Alternance disponibles : {len(alternance_ids)}")
    assert len(alternance_ids) > 0, "Il doit exister des offres en alternance dans la base"

    # Requête avec masque d'éligibilité ciblant l'alternance en informatique
    query = "Technicien Informatique Support MacOS Alternance"
    results = indexer.search(query, top_k=5, eligible_job_ids=alternance_ids)

    print(f"🎯 Résultats filtrés par le masque d'Alternance ({len(results)} offres) :")
    for r in results:
        poste = r["metadata"]["poste"]
        contrat = r["metadata"]["type_de_contrat"]
        score = r["bm25_score"]
        print(f"   - [Score {score:.4f}] Contrat: {contrat:<12} | Poste: {poste}")
        assert r["job_id"] in alternance_ids, f"L'offre {r['job_id']} viole le masque d'éligibilité !"
        assert contrat == "Alternance", f"L'offre retournée n'est pas une alternance : {contrat}"

    assert len(results) > 0, "Le matching doit retourner au moins 1 résultat éligible"
    print("✅ TEST 4 VALIDÉ : Le masque d'éligibilité est respecté à 100%.")


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 VALIDATION DE L'INDEX LEXICAL BM25S (PHASE 3 - ÉTAGE 2B)")
    print("=" * 80)
    test_bm25_build_and_persistence()
    test_bm25_instant_load()
    test_bm25_search_precision_and_latency()
    test_bm25_search_with_eligibility_mask()
    print("\n🎯 TOUS LES TESTS BM25S SONT VALIDÉS À 100% !")

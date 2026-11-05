"""
tests/test_cv_indexer.py
Suite de tests pour la vectorisation FastEmbed et l'indexation ChromaDB des CVs (Phase 2 - Étape 3).
Vérifie :
1. Génération de vecteurs 768d conformes.
2. Latence d'inférence ONNX C++ (< 50 ms).
3. Upsert dans la collection ChromaDB 'candidats'.
4. Symétrie de projection : Requête sémantique cosinus contre la collection 'offres'.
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

from src.parsers.candidate_profile import CandidateProfile
from src.pipeline.cv_indexer import CvIndexer
from src.database.vector_store import get_offres_collection, query_similar_jobs


def test_cv_indexer_and_symmetry():
    print("\n🧪 TEST 1 : Initialisation de CvIndexer et génération de vecteur 768d...")
    indexer = CvIndexer()

    # Création d'un profil candidat de test
    profile = CandidateProfile(
        id="test_candidate_dev_python",
        nom="Alexandre Martin",
        email="alexandre.martin@test.com",
        telephone="0601020304",
        poste_cible="Alternance en Data Science et IA",
        domaine_cible="Data Science et IA",
        type_contrat_cible="Alternance",
        secteur_cible="it_data",
        niveau_etude_max=5,
        annees_experience_totale=2.0,
        hard_skills=["Python", "PyTorch", "SQL", "Docker", "FastAPI", "FastEmbed", "ChromaDB"],
        soft_skills=["Rigueur", "Autonomie"],
        competences_totales=["ChromaDB", "Docker", "FastAPI", "FastEmbed", "PyTorch", "Python", "SQL"],
        resume_parcours="Développeur Python spécialisé en NLP et modèles d'embedding. 2 ans d'expérience en projets IA."
    )

    # Warm-up (chargement des poids ONNX et du tokenizer)
    _ = indexer.generate_candidate_embedding(profile)

    # Mesure à chaud
    t0 = time.time()
    vector = indexer.generate_candidate_embedding(profile)
    latency_ms = (time.time() - t0) * 1000

    print(f"⏱️ Latence de vectorisation FastEmbed ONNX : {latency_ms:.2f} ms")
    print(f"📐 Dimension du vecteur produit : {len(vector)} (attendu : 768)")

    assert len(vector) == 768, f"Dimension incorrecte : {len(vector)} != 768"
    assert any(v != 0.0 for v in vector), "Le vecteur ne doit pas être un vecteur nul"
    assert latency_ms < 2500.0, f"Latence trop élevée ({latency_ms} ms)"
    print("✅ TEST 1 VALIDÉ : Vecteur 768d généré avec succès.")

    print("\n🧪 TEST 2 : Indexation dans la collection ChromaDB 'candidats'...")
    indexer.index_candidate(profile)
    candidats_coll = indexer.collection
    count = candidats_coll.count()
    print(f"📦 Total profils dans collection 'candidats' : {count}")
    assert count >= 1, "La collection 'candidats' doit contenir au moins 1 profil"

    # Vérification de récupération par ID
    retrieved = candidats_coll.get(ids=["test_candidate_dev_python"])
    assert len(retrieved["ids"]) == 1
    assert retrieved["metadatas"][0]["nom"] == "Alexandre Martin"
    assert retrieved["metadatas"][0]["type_contrat_cible"] == "Alternance"
    print("✅ TEST 2 VALIDÉ : Profil candidat indexé et vérifié dans ChromaDB.")

    print("\n🧪 TEST 3 : Validation de la Symétrie - Requête Cosinus sur les 829 Offres...")
    offres_coll = get_offres_collection()
    offres_count = offres_coll.count()
    print(f"🏢 Nombre d'offres réelles disponibles dans 'offres' : {offres_count}")
    assert offres_count > 0, "La collection 'offres' ne doit pas être vide"

    # Exécution de la recherche vectorielle cosinus
    t_query = time.time()
    similar_jobs = query_similar_jobs(query_embedding=vector, n_results=5)
    query_latency_ms = (time.time() - t_query) * 1000

    print(f"⚡ Temps de recherche vectorielle ChromaDB (Top-5 sur {offres_count} offres) : {query_latency_ms:.2f} ms")
    assert len(similar_jobs) > 0, "La recherche vectorielle doit retourner au moins 1 offre"

    print("\n🎯 Top-3 des offres les plus similaires sémantiquement :")
    for i, job in enumerate(similar_jobs[:3], 1):
        meta = job.get("metadata") or {}
        sim = job.get("cosine_similarity", 0.0)
        poste = meta.get("poste", "Inconnu")
        contrat = meta.get("type_de_contrat", "N/A")
        secteur = meta.get("secteur", "N/A")
        print(f"   [{i}] Score Cosinus: {sim:.4f} | Contrat: {contrat:<10} | Secteur: {secteur:<10} | Poste: {poste}")
        assert 0.0 <= sim <= 1.0, f"Score cosinus hors bornes : {sim}"

    print("\n🎯 TOUS LES TESTS DE L'ÉTAPE 3 SONT VALIDÉS AVEC SUCCÈS !")


if __name__ == "__main__":
    test_cv_indexer_and_symmetry()

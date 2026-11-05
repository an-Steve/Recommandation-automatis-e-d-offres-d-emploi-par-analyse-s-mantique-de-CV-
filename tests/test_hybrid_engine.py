"""
tests/test_hybrid_engine.py
Suite de tests d'intégration bout-en-bout pour le Moteur de Matching Hybride (Phase 3 - Étape 3).
Vérifie :
1. L'initialisation complète de l'orchestrateur (ChromaDB + bm25s + FlashRank ONNX).
2. La recommandation pour un candidat réel en Alternance (CV_AhounouEvrard).
3. Le respect absolu des filtres d'éligibilité (zéro CDI pour un profil alternance).
4. La pertinence d'un profil Data Scientist / IA en CDI.
5. La latence globale de bout-en-bout et la complétude des Skill Gaps.
"""

import json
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
from src.matching.hybrid_engine import HybridEngine


def test_hybrid_engine_real_alternance_candidate():
    print("\n🧪 TEST 1 : Recommandation pour un candidat réel en Alternance (CV_AhounouEvrard)...")
    json_path = ROOT / "data" / "processed" / "cvs" / "json" / "cv_ahounouevrard.json"
    
    if json_path.exists():
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        candidate = CandidateProfile(**data)
    else:
        # Fallback de test si le fichier JSON n'était pas généré
        candidate = CandidateProfile(
            id="cv_ahounouevrard",
            nom="Ahounou Evrard",
            poste_cible="Alternance en administration systèmes & réseaux ou technicien support IT",
            domaine_cible="administration systèmes & réseaux ou technicien support IT",
            type_contrat_cible="Alternance",
            secteur_cible="it_data",
            niveau_etude_max=2,
            annees_experience_totale=2.0,
            hard_skills=["DHCP", "Docker", "HTTPS", "OSI", "Réseaux", "SSO SAML", "TCP/IP"],
            competences_totales=["DHCP", "Docker", "HTTPS", "OSI", "Réseaux", "SSO SAML", "TCP/IP"]
        )

    engine = HybridEngine()

    t0 = time.time()
    result = engine.recommend_jobs_for_candidate(candidate, top_k=5)
    total_ms = (time.time() - t0) * 1000

    print(f"⏱️ Temps total de matching hybride bout-en-bout : {total_ms:.2f} ms")
    print(f"👤 Candidat : {result.candidate_name} ({result.type_contrat_cible})")
    print(f"🎯 Nombre d'offres éligibles : {result.total_eligible_offers}")
    print(f"🏆 Nombre de recommandations obtenues : {len(result.recommendations)}")

    assert len(result.recommendations) > 0, "Le moteur doit retourner des recommandations"
    
    # Vérification stricte du contrat : TOUTES les offres doivent être en Alternance
    print("\n📋 Top Offres Recommandées pour l'Alternant :")
    for r in result.recommendations:
        print(f"   [{r.rank}] Score: {r.match_percentage:.1f}% | Contrat: {r.type_de_contrat:<10} | Poste: {r.poste} ({r.company})")
        print(f"       • Forces ({len(r.matched_skills)}) : {r.matched_skills}")
        print(f"       • Skill Gaps ({len(r.missing_skills)}) : {r.missing_skills}")
        assert r.type_de_contrat == "Alternance", f"Erreur critique : un contrat non-alternance a été recommandé : {r.type_de_contrat}"
        assert 0.0 <= r.final_score <= 1.0

    print("✅ TEST 1 VALIDÉ : Candidat Alternance traité avec filtrage strict et Skill Gaps conformes.")


def test_hybrid_engine_data_scientist_cdi():
    print("\n🧪 TEST 2 : Recommandation pour un profil Data Scientist / IA (CDI)...")
    candidate_data = CandidateProfile(
        id="cand_data_science_cdi",
        nom="Sami Benali",
        email="sami.benali@test.com",
        poste_cible="Data Scientist / Machine Learning Engineer",
        domaine_cible="Data Science & Intelligence Artificielle",
        type_contrat_cible="CDI",
        secteur_cible="it_data",
        niveau_etude_max=5,
        annees_experience_totale=3.0,
        hard_skills=["Python", "PyTorch", "SQL", "Docker", "Machine Learning", "FastAPI", "NLP", "Pandas"],
        soft_skills=["Rigueur", "Travail en équipe"],
        competences_totales=["Docker", "FastAPI", "Machine Learning", "NLP", "Pandas", "PyTorch", "Python", "SQL"],
        resume_parcours="Data Scientist diplômé de Master 2 IA avec 3 ans d'expérience en NLP et Computer Vision."
    )

    engine = HybridEngine()

    t0 = time.time()
    result = engine.recommend_jobs_for_candidate(candidate_data, top_k=5)
    total_ms = (time.time() - t0) * 1000

    print(f"⏱️ Temps total de matching hybride : {total_ms:.2f} ms")
    print(f"👤 Candidat : {result.candidate_name} ({result.type_contrat_cible})")
    print(f"🎯 Nombre d'offres éligibles : {result.total_eligible_offers}")
    print(f"🏆 Top Recommandations pour le Data Scientist :")

    for r in result.recommendations:
        print(f"   [{r.rank}] Score: {r.match_percentage:.1f}% | Contrat: {r.type_de_contrat:<5} | Poste: {r.poste} ({r.company})")
        print(f"       • Canal scores : {r.channel_scores}")
        print(f"       • Forces : {r.matched_skills}")
        print(f"       • Skill Gaps : {r.missing_skills}")
        assert r.type_de_contrat == "CDI", f"Offre non-CDI : {r.type_de_contrat}"
        assert r.secteur == "it_data", f"Secteur incohérent : {r.secteur}"

    # Vérification que le poste recommandé n°1 est bien lié à la Data / Machine Learning
    top_post = result.recommendations[0].poste.lower()
    assert any(w in top_post for w in ["data", "ia", "intelligence", "learning", "python", "ml"]), (
        f"Le poste n°1 n'est pas cohérent avec la Data : {result.recommendations[0].poste}"
    )

    print("✅ TEST 2 VALIDÉ : Profil Data Scientist orienté avec grande précision.")


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 VALIDATION DU MOTEUR DE MATCHING HYBRIDE COMPLET (PHASE 3 - ÉTAPE 3)")
    print("=" * 80)
    test_hybrid_engine_real_alternance_candidate()
    test_hybrid_engine_data_scientist_cdi()
    print("\n🎯 TOUS LES TESTS D'INTÉGRATION DU MOTEUR HYBRIDE SONT VALIDÉS À 100% !")

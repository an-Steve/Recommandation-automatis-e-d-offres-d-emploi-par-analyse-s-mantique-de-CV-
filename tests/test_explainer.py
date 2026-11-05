"""
tests/test_explainer.py
Suite de tests pour le Module d'Explicabilité et d'Audit RH (Phase 3 - Étape 4).
Vérifie :
1. La génération d'une analyse rédigée en langage naturel par le SLM local Qwen 2.5.
2. La détection et le traitement des Skill Gaps dans le rapport.
3. La génération du rapport complet en Markdown prêt pour l'interface UI.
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
from src.matching.schemas import JobRecommendation, RecommendationResult
from src.matching.explainer import MatchExplainer


def test_llm_explanation_generation():
    print("\n🧪 TEST 1 : Génération de l'audit conversationnel par le SLM Qwen 2.5...")
    candidate = CandidateProfile(
        id="test_cand_ml",
        nom="Sami Benali",
        poste_cible="Data Scientist",
        domaine_cible="Intelligence Artificielle & Machine Learning",
        type_contrat_cible="CDI",
        secteur_cible="it_data",
        niveau_etude_max=5,
        annees_experience_totale=3.0,
        hard_skills=["Python", "PyTorch", "SQL", "Docker", "Machine Learning"],
        competences_totales=["Docker", "Machine Learning", "PyTorch", "Python", "SQL"]
    )

    rec = JobRecommendation(
        job_id="job_test_ds_01",
        poste="Data Scientist – IA & Machine Learning",
        company="Free-Work",
        location="Paris (75008)",
        type_de_contrat="CDI",
        secteur="it_data",
        final_score=0.775,
        match_percentage=77.5,
        rank=1,
        channel_scores={
            "dense_cosine": 0.893,
            "sparse_bm25": 24.68,
            "skills_score": 0.35,
            "rrf_score": 0.961,
            "cross_encoder_score": 0.996
        },
        matched_skills=["Docker", "Machine Learning", "Python", "SQL"],
        missing_skills=["Airflow", "Kafka", "Kubernetes", "Spark"],
        extra_skills=["PyTorch"],
        skill_coverage_rate=0.50,
        niveau_etude_min=5,
        experience_status="conforme"
    )

    t0 = time.time()
    explanation = MatchExplainer.generate_llm_explanation(candidate, rec, max_tokens=100)
    duration_s = time.time() - t0

    print(f"⏱️ Durée de génération SLM : {duration_s:.2f} s")
    print(f"🤖 Texte généré par le LLM :\n{explanation}")

    assert explanation and len(explanation) > 30, "L'explication générée ne doit pas être vide"
    # Vérification que le texte fait référence au contexte (data, compétences ou profil)
    text_lower = explanation.lower()
    assert any(term in text_lower for term in ["data", "profil", "compétence", "python", "matching", "adéquation", "machine learning", "formation", "projet"]), (
        f"Le texte généré manque de pertinence contextuelle : {explanation}"
    )
    print("✅ TEST 1 VALIDÉ : Explication rédigée avec succès par le SLM.")


def test_full_markdown_report():
    print("\n🧪 TEST 2 : Génération du rapport d'audit Markdown complet...")
    candidate = CandidateProfile(
        id="test_cand_ml",
        nom="Sami Benali",
        poste_cible="Data Scientist",
        type_contrat_cible="CDI",
        secteur_cible="it_data",
        niveau_etude_max=5,
        annees_experience_totale=3.0,
        hard_skills=["Python", "PyTorch", "SQL", "Docker"]
    )

    rec = JobRecommendation(
        job_id="job_test_ds_01",
        poste="Data Scientist",
        company="Free-Work",
        location="Paris",
        type_de_contrat="CDI",
        secteur="it_data",
        final_score=0.775,
        match_percentage=77.5,
        rank=1,
        channel_scores={"dense_cosine": 0.89},
        matched_skills=["Python", "SQL"],
        missing_skills=["Kafka"],
        extra_skills=["Docker"]
    )

    res = RecommendationResult(
        candidate_id="test_cand_ml",
        candidate_name="Sami Benali",
        poste_cible="Data Scientist",
        type_contrat_cible="CDI",
        secteur_cible="it_data",
        total_eligible_offers=15,
        execution_latency_ms=45.2,
        recommendations=[rec]
    )

    # On teste la génération du rapport sans re-générer de token LLM pour rapidité
    report = MatchExplainer.generate_full_report(res, candidate, generate_llm_top_n=0)
    print("📝 Aperçu du rapport Markdown généré (premières lignes) :")
    print("\n".join(report.splitlines()[:12]))

    assert "# 🎯 Rapport d'Audit & Recommandation d'Emploi pour Sami Benali" in report
    assert "Data Scientist — **Free-Work** (Score : 77.5%)" in report
    assert "Forces validées" in report
    assert "Skill Gaps" in report
    print("✅ TEST 2 VALIDÉ : Rapport Markdown structuré et complet.")


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 VALIDATION DU MODULE D'EXPLICABILITÉ LLM (PHASE 3 - ÉTAPE 4)")
    print("=" * 80)
    test_llm_explanation_generation()
    test_full_markdown_report()
    print("\n🎯 TOUS LES TESTS D'EXPLICABILITÉ SONT VALIDÉS À 100% !")

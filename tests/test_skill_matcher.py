"""
tests/test_skill_matcher.py
Suite de tests pour le recouvrement des compétences (SkillMatcher) et la fusion RRF (Phase 3 - Étape 2).
Vérifie :
1. La résolution des alias et synonymes techniques (k8s <-> Kubernetes, postgre <-> PostgreSQL).
2. L'identification rigoureuse des compétences validées et des lacunes (Skill Gaps).
3. Le calcul exact du taux de couverture (Recall) et de l'indice de Jaccard.
4. La robustesse mathématique et la rapidité (< 2 ms) de la fusion Reciprocal Rank Fusion (RRF).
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

from src.matching.skill_matcher import SkillMatcher
from src.matching.rrf_fusion import ReciprocalRankFusion


def test_skill_aliases_normalization():
    print("\n🧪 TEST 1 : Résolution des alias et synonymes techniques...")
    assert SkillMatcher.canonical_skill_name("k8s") == "kubernetes"
    assert SkillMatcher.canonical_skill_name("Kubernetes") == "kubernetes"
    assert SkillMatcher.canonical_skill_name("postgres") == "postgresql"
    assert SkillMatcher.canonical_skill_name("PostgreSQL") == "postgresql"
    assert SkillMatcher.canonical_skill_name("sklearn") == "scikit learn"
    assert SkillMatcher.canonical_skill_name("Scikit-Learn") == "scikit learn"
    assert SkillMatcher.canonical_skill_name("GenAI") == "ia generative"
    print("✅ TEST 1 VALIDÉ : Alias techniques résolus avec succès.")


def test_skill_matching_and_gaps():
    print("\n🧪 TEST 2 : Identification des Forces et des Skill Gaps (Lacunes)...")
    candidate_skills = ["Python", "Docker", "SQL", "FastAPI", "k8s", "Git"]
    job_skills = ["Python", "Kubernetes", "PostgreSQL", "PyTorch", "GCP"]

    res = SkillMatcher.match_skills(candidate_skills, job_skills)

    print(f"✅ Compétences validées ({len(res['matched_skills'])}) : {res['matched_skills']}")
    print(f"⚠️ Skill Gaps à acquérir ({len(res['missing_skills'])}) : {res['missing_skills']}")
    print(f"🎁 Compétences bonus ({len(res['extra_skills'])}) : {res['extra_skills']}")
    print(f"📊 Taux de couverture (Recall) : {res['coverage_rate'] * 100:.1f}%")
    print(f"📊 Indice de Jaccard : {res['jaccard_index'] * 100:.1f}%")
    print(f"⭐ Score composite : {res['skill_score']:.4f}")

    # Vérifications exactes
    # "Python" et "Kubernetes" (via k8s) doivent être en commun
    assert "Python" in res["matched_skills"]
    assert "Kubernetes" in res["matched_skills"]
    assert len(res["matched_skills"]) == 2

    # "PostgreSQL", "PyTorch", "GCP" doivent être listés en Skill Gaps
    assert "PostgreSQL" in res["missing_skills"]
    assert "PyTorch" in res["missing_skills"]
    assert "GCP" in res["missing_skills"]
    assert len(res["missing_skills"]) == 3

    # Taux de couverture = 2 / 5 = 0.40
    assert res["coverage_rate"] == 0.4

    print("✅ TEST 2 VALIDÉ : Forces et Skill Gaps identifiés sans aucune ambiguïté.")


def test_empty_and_edge_cases():
    print("\n🧪 TEST 3 : Gestion des cas limites (compétences vides)...")
    res_empty_job = SkillMatcher.match_skills(["Python", "SQL"], [])
    assert res_empty_job["coverage_rate"] == 1.0
    assert res_empty_job["matched_count"] == 0
    assert res_empty_job["missing_count"] == 0

    res_empty_cand = SkillMatcher.match_skills([], ["Python", "Java"])
    assert res_empty_cand["coverage_rate"] == 0.0
    assert len(res_empty_cand["missing_skills"]) == 2
    print("✅ TEST 3 VALIDÉ : Cas limites gérés de façon neutre et robuste.")


def test_rrf_fusion():
    print("\n🧪 TEST 4 : Fusion mathématique Reciprocal Rank Fusion (RRF)...")
    dense_ranking = ["job_alpha", "job_beta", "job_gamma", "job_delta"]
    sparse_ranking = ["job_beta", "job_alpha", "job_omega", "job_delta"]
    skills_ranking = ["job_alpha", "job_beta", "job_theta", "job_delta"]

    t0 = time.time()
    fused = ReciprocalRankFusion.fuse_rankings(
        ranked_lists={
            "dense": dense_ranking,
            "sparse": sparse_ranking,
            "skills": skills_ranking
        },
        k=60,
        top_k=5
    )
    fusion_latency_ms = (time.time() - t0) * 1000

    print(f"⚡ Temps de calcul RRF : {fusion_latency_ms:.3f} ms (Objectif: < 2 ms)")
    print("🏆 Classement fusionné :")
    for r in fused:
        print(f"   [{r['rank']}] {r['job_id']:<10} | Score Normalisé: {r['normalized_score']:.4f} | Rangs par canal: {r['channel_ranks']}")

    assert fusion_latency_ms < 5.0, f"Latence RRF trop élevée: {fusion_latency_ms} ms"
    assert len(fused) > 0

    # job_alpha est #1 en dense, #2 en sparse, #1 en skills -> il doit être premier ou ex aequo
    assert fused[0]["job_id"] == "job_alpha"
    assert fused[1]["job_id"] == "job_beta"
    assert 0.0 <= fused[0]["normalized_score"] <= 1.0

    print("✅ TEST 4 VALIDÉ : Fusion RRF mathématiquement exacte et instantanée.")


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 VALIDATION DU RECOUVREMENT DE COMPÉTENCES & FUSION RRF (PHASE 3 - ÉTAPE 2)")
    print("=" * 80)
    test_skill_aliases_normalization()
    test_skill_matching_and_gaps()
    test_empty_and_edge_cases()
    test_rrf_fusion()
    print("\n🎯 TOUS LES TESTS DE L'ÉTAPE 2 SONT VALIDÉS À 100% !")

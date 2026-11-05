"""
scripts/run_matching_demo.py
Script CLI interactif de Démonstration du Moteur de Matching Hybride (Phase 3 - Étape 4).
Permet de tester la recommandation sur un CV réel du dataset ou un profil donné :
1. Extraction ou chargement du profil candidat (CandidateProfile).
2. Appariement hybride en 4 étages (Filtres, ChromaDB, bm25s, FlashRank).
3. Génération de l'audit explicatif conversationnel par le SLM local Qwen 2.5.
4. Affichage visuel riche en terminal et sauvegarde du rapport Markdown.
"""

import argparse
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
from src.matching.explainer import MatchExplainer


def run_demo(cv_name: str = "cv_ahounouevrard", top_k: int = 5):
    print("=" * 80)
    print("🚀 DÉMONSTRATION DU MOTEUR DE MATCHING HYBRIDE & AUDIT LLM CONVERSATIONNEL")
    print("   - Double Récupération : FastEmbed ONNX 768d + bm25s (NumPy/SciPy)")
    print("   - Fusion Mathématique : Reciprocal Rank Fusion (RRF)")
    print("   - Re-Ranking Cross-Encoder : FlashRank ONNX distillé (3.26 Mo)")
    print("   - Explicabilité XAI : SLM Local Qwen/Qwen2.5-0.5B-Instruct (100% Hors-Ligne)")
    print("=" * 80)

    # Résolution du fichier JSON candidat
    json_dir = ROOT / "data" / "processed" / "cvs" / "json"
    target_file = json_dir / f"{cv_name}.json"
    if not target_file.exists():
        # Recherche par correspondance partielle
        matches = list(json_dir.glob(f"*{cv_name}*.json"))
        if matches:
            target_file = matches[0]
        else:
            print(f"❌ Aucun profil candidat trouvé correspondant à '{cv_name}' dans {json_dir}")
            return

    with open(target_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    candidate = CandidateProfile(**data)

    print(f"\n👤 PROFIL DU CANDIDAT ANALYSÉ :")
    print(f"   • Nom                  : {candidate.nom}")
    print(f"   • Intitulé ciblé       : {candidate.poste_cible or candidate.domaine_cible}")
    print(f"   • Contrat souhaité     : {candidate.type_contrat_cible or 'Indifférent'}")
    print(f"   • Secteur métier       : {candidate.secteur_cible or 'Non spécifié'}")
    print(f"   • Compétences clés     : {', '.join(candidate.hard_skills[:8])}")
    print(f"   • Niveau de formation  : Bac+{candidate.niveau_etude_max}")
    print(f"   • Expérience cumulée   : {candidate.annees_experience_totale} an(s)")

    # Exécution du matching hybride
    print("\n⚡ Exécution du Matching Hybride sur les 829 offres d'emploi...")
    t0 = time.time()
    engine = HybridEngine()
    result = engine.recommend_jobs_for_candidate(candidate, top_k=top_k)
    matching_time = time.time() - t0

    print(f"✅ Matching terminé en {matching_time * 1000:.1f} ms !")
    print(f"📦 Offres éligibles après filtrage : {result.total_eligible_offers}")
    print(f"🏆 Top-{len(result.recommendations)} des offres sélectionnées :")

    for rec in result.recommendations:
        print(f"\n   [{rec.rank}] {rec.poste} — {rec.company}")
        print(f"       • Score Global       : {rec.match_percentage:.1f}% (Rang RRF: {rec.channel_scores.get('rrf_score', 0):.4f})")
        print(f"       • Contrat & Lieu     : {rec.type_de_contrat} à {rec.location}")
        print(f"       • Similarité Dense   : {rec.channel_scores.get('dense_cosine', 0):.4f} | BM25: {rec.channel_scores.get('sparse_bm25', 0):.2f}")
        print(f"       • Cross-Encoder      : {rec.channel_scores.get('cross_encoder_score', 0):.4f}")
        print(f"       • Forces ({len(rec.matched_skills)}) : {rec.matched_skills}")
        print(f"       • Skill Gaps ({len(rec.missing_skills)}) : {rec.missing_skills}")

    # Génération du rapport d'explicabilité complet
    print("\n" + "=" * 80)
    print("🤖 GÉNÉRATION DE L'AUDIT RH PAR LE LLM LOCAL (QWEN 2.5 0.5B)...")
    print("=" * 80)
    t_llm = time.time()
    markdown_report = MatchExplainer.generate_full_report(result, candidate, generate_llm_top_n=1)
    llm_duration = time.time() - t_llm
    print(f"⏱️ Rapport rédigé par le LLM en {llm_duration:.2f} s.")

    # Sauvegarde sur disque
    out_dir = ROOT / "data" / "processed" / "recommendations"
    out_dir.mkdir(parents=True, exist_ok=True)
    report_file = out_dir / f"audit_{candidate.id}.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(markdown_report)

    print(f"📄 Rapport d'audit Markdown sauvegardé : {report_file}")
    print("\n" + "=" * 80)
    print("🎯 DÉMONSTRATION COMPLÈTE DE LA PHASE 3 ACHEVÉE AVEC SUCCÈS !")
    print("=" * 80)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Démonstration du Moteur de Matching Hybride.")
    parser.add_argument("--cv", type=str, default="cv_ahounouevrard", help="Nom ou ID du fichier CV JSON (sans extension).")
    parser.add_argument("--top_k", type=int, default=3, help="Nombre d'offres à recommander (défaut: 3).")
    args = parser.parse_args()

    run_demo(cv_name=args.cv, top_k=args.top_k)

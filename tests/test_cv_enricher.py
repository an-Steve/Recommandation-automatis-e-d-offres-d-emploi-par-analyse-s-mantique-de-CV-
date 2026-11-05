"""
tests/test_cv_enricher.py
Test unitaire et fonctionnel de la couche d'enrichissement et mise en cache des CVs.
Valide :
1. Extraction Docling + GLiNER + Pydantic.
2. Écriture physique sur disque (couche Markdown & JSON).
3. Rechargement instantané depuis le cache JSON.
4. Génération du texte canonique pour l'embedding vectoriel.
"""

import sys
import time
from pathlib import Path

# Fix encodage console Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parsers.cv_enricher import CvEnricher, MARKDOWN_DIR, JSON_DIR
from src.parsers.candidate_profile import CandidateProfile


def test_cv_enrichment_and_caching():
    raw_cvs_dir = ROOT / "data" / "raw_cvs"
    pdf_files = sorted(list(raw_cvs_dir.glob("*.pdf")))
    assert len(pdf_files) > 0, f"Aucun CV PDF trouvé dans {raw_cvs_dir}"

    test_pdf = pdf_files[0]
    print(f"\n🧪 TEST 1 : Enrichissement initial du CV ({test_pdf.name})...")

    enricher = CvEnricher()

    # 1. Premier passage : calcul complet (Docling + GLiNER)
    t0 = time.time()
    profile = enricher.process_cv_file(test_pdf, secteur="it_data", force_reprocess=True)
    duration_cold = time.time() - t0

    print(f"⏱️ Temps de traitement à froid (Docling + GLiNER) : {duration_cold:.2f} s")
    print(f"   - ID Candidat : {profile.id}")
    print(f"   - Nom identifié : {profile.nom}")
    print(f"   - Contact : Email={profile.email} | Tél={profile.telephone} | Ville={profile.location}")
    print(f"   - Intitulé cible : {profile.poste_cible}")
    print(f"   - Diplôme Bac+ : {profile.niveau_etude_max}")
    print(f"   - Expérience estimée : {profile.annees_experience_totale} an(s)")
    print(f"   - Hard Skills ({len(profile.hard_skills)}) : {profile.hard_skills[:8]}")
    print(f"   - Soft Skills ({len(profile.soft_skills)}) : {profile.soft_skills[:5]}")

    # Vérifications des fichiers physiques sur le disque
    expected_md = MARKDOWN_DIR / f"{profile.id}.md"
    expected_json = JSON_DIR / f"{profile.id}.json"

    assert expected_md.exists(), f"Fichier Markdown introuvable : {expected_md}"
    assert expected_json.exists(), f"Fichier JSON introuvable : {expected_json}"
    assert expected_md.stat().st_size > 50, "Le fichier Markdown généré est anormalement vide"
    assert expected_json.stat().st_size > 50, "Le fichier JSON généré est anormalement vide"
    print(f"✅ Fichiers vérifiés sur le disque :\n   📄 {expected_md}\n   🧬 {expected_json}")

    # 2. Deuxième passage : rechargement via cache disque (doit être < 0.05 seconde)
    print("\n🧪 TEST 2 : Vérification du rechargement instantané via Cache Disque...")
    t1 = time.time()
    cached_profile = enricher.process_cv_file(test_pdf, secteur="it_data", force_reprocess=False)
    duration_cached = time.time() - t1

    print(f"⚡ Temps de chargement depuis le cache disque : {duration_cached:.4f} s (Accélération x{duration_cold / max(duration_cached, 0.0001):.0f})")
    assert cached_profile.id == profile.id
    assert cached_profile.email == profile.email
    assert cached_profile.competences_totales == profile.competences_totales
    assert duration_cached < 0.20, "Le cache disque devrait répondre en moins de 200 ms !"

    # 3. Test de la représentation canonique pour ChromaDB
    print("\n🧪 TEST 3 : Représentation textuelle canonique d'embedding...")
    canonical_text = cached_profile.to_canonical_embedding_text()
    assert "[INTITULÉ VISÉ]" in canonical_text
    assert "[COMPÉTENCES TECHNIQUES CLÉS]" in canonical_text
    assert "[NIVEAU D'ÉTUDES & EXPÉRIENCE]" in canonical_text
    print("📝 Aperçu du texte canonique :")
    for line in canonical_text.split("\n")[:4]:
        print(f"   {line}")

    print("\n🎯 TOUS LES TESTS SONT VALIDES AVEC SUCCÈS !")


if __name__ == "__main__":
    test_cv_enrichment_and_caching()

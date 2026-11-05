"""
scripts/batch_parse_cvs.py
Traitement par lot (Batch Processing) des CVs PDF pour la Phase 2.
Convertit les CVs bruts de data/raw_cvs/ en Markdown (IBM Docling) et profils candidats JSON (GLiNER + Pydantic).
Gère la reprise sur incident (skip si déjà présent dans le cache) et fournit un reporting complet.
"""

import sys
import time
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Any

# Encodage sécurisé pour la console Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parsers.cv_enricher import CvEnricher, MARKDOWN_DIR, JSON_DIR
from src.parsers.candidate_profile import CandidateProfile

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")


def run_batch_parsing(
    source_dir: Path,
    secteur: str = None,
    limit: int = 0,
    force: bool = False
) -> Dict[str, Any]:
    """
    Exécute le traitement en lot sur l'ensemble des fichiers PDF présents dans source_dir.
    """
    if not source_dir.exists():
        print(f"❌ Le dossier source '{source_dir}' n'existe pas.")
        return {}

    pdf_files = sorted(list(source_dir.glob("*.pdf")))
    total_files = len(pdf_files)

    if total_files == 0:
        print(f"⚠️ Aucun fichier PDF trouvé dans '{source_dir}'.")
        return {}

    if limit > 0:
        pdf_files = pdf_files[:limit]

    to_process_count = len(pdf_files)

    mode_str = f"Spécifique ({secteur})" if secteur else "Universel (Zero-Shot tous types de métiers)"
    print("=" * 80)
    print(f"🚀 PIPELINE DE PARSING PAR LOT DE CVS (PHASE 2)")
    print(f"   - Dossier source : {source_dir.resolve()}")
    print(f"   - Total CVs détectés : {total_files}")
    print(f"   - CVs à traiter dans ce run : {to_process_count}")
    print(f"   - Mode d'extraction : {mode_str}")
    print(f"   - Forcer le re-calcul (--force) : {force}")
    print(f"   - Sortie Markdown : {MARKDOWN_DIR}")
    print(f"   - Sortie JSON : {JSON_DIR}")
    print("=" * 80)

    enricher = CvEnricher()

    stats = {
        "total": to_process_count,
        "processed_new": 0,
        "loaded_from_cache": 0,
        "errors": 0,
        "error_details": [],
        "total_skills_extracted": 0,
    }

    start_global = time.time()

    for idx, pdf_path in enumerate(pdf_files, 1):
        file_stem = pdf_path.stem
        expected_json = JSON_DIR / f"{enricher._sanitize_slug(file_stem) if hasattr(enricher, '_sanitize_slug') else file_stem.lower()}.json"
        
        # Aperçu console
        progress_prefix = f"[{idx:02d}/{to_process_count:02d}] {pdf_path.name[:35]:<35}"

        # Détection rapide d'existence de cache avant calcul
        is_cached = not force and (JSON_DIR / f"{pdf_path.stem.lower()}.json").exists()

        t_start = time.time()
        try:
            profile: CandidateProfile = enricher.process_cv_file(
                pdf_path=pdf_path,
                secteur=secteur,
                force_reprocess=force
            )
            elapsed = time.time() - t_start

            # Détection si c'était en cache ou nouvellement calculé
            if elapsed < 0.20:
                stats["loaded_from_cache"] += 1
                status_icon = "⚡ [CACHE]"
            else:
                stats["processed_new"] += 1
                status_icon = "✨ [NOUVEAU]"

            skills_count = len(profile.competences_totales)
            stats["total_skills_extracted"] += skills_count

            diplome_str = f"Bac+{profile.niveau_etude_max}" if profile.niveau_etude_max else "Bac+0"
            exp_str = f"{profile.annees_experience_totale:.1f}a"
            contrat_str = profile.type_contrat_cible[:10]
            print(f"{progress_prefix} {status_icon} ({elapsed:5.2f}s) | {diplome_str:<5} | {contrat_str:<10} | Exp: {exp_str:<4} | Skills: {skills_count:2d} | Cible: {str(profile.poste_cible)[:35]}")

        except Exception as err:
            elapsed = time.time() - t_start
            stats["errors"] += 1
            stats["error_details"].append((pdf_path.name, str(err)))
            print(f"{progress_prefix} ❌ [ERREUR] ({elapsed:5.2f}s) : {err}")

    total_duration = time.time() - start_global

    print("\n" + "=" * 80)
    print("📊 BILAN DU TRAITEMENT PAR LOT :")
    print(f"   - Durée totale : {total_duration:.2f} s ({total_duration / 60:.2f} min)")
    print(f"   - CVs traités à neuf (Docling + GLiNER) : {stats['processed_new']}")
    print(f"   - CVs chargés instantanément du cache   : {stats['loaded_from_cache']}")
    print(f"   - CVs en échec                          : {stats['errors']}")
    print(f"   - Total compétences extraites           : {stats['total_skills_extracted']}")

    if stats["errors"] > 0:
        print("\n⚠️ Détail des erreurs rencontrées :")
        for fname, err in stats["error_details"]:
            print(f"   - {fname} : {err}")

    print("=" * 80)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Batch Parsing des CVs PDF (Phase 2)")
    parser.add_argument(
        "--source-dir",
        type=str,
        default="data/raw_cvs",
        help="Répertoire contenant les fichiers PDF de CVs bruts (défaut: data/raw_cvs)"
    )
    parser.add_argument(
        "--secteur",
        type=str,
        default=None,
        help="Secteur cible optionnel (défaut: None = Mode Universel Zero-Shot tous métiers)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Nombre maximal de CVs à traiter (0 = tous les CVs)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Forcer le re-calcul complet de tous les CVs même s'ils existent dans data/processed/cvs/json"
    )

    args = parser.parse_args()
    source_path = ROOT / args.source_dir if not Path(args.source_dir).is_absolute() else Path(args.source_dir)

    run_batch_parsing(
        source_dir=source_path,
        secteur=args.secteur,
        limit=args.limit,
        force=args.force
    )


if __name__ == "__main__":
    main()

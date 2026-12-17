#!/usr/bin/env python3
"""
scripts/scrape_all_sectors.py
Orchestrateur CLI de scraping multi-secteurs haute capacité :
  - Passe 1 : 8 secteurs x 3 sources fiables (wttj, hellowork, indeed), découpé par
    (secteur, source) pour éviter tout timeout HTTP et viser ~500-600 offres/secteur.
  - Passe 2 : LinkedIn totalement dissocié en fin de run, avec protections anti-429
    (plafond 5 offres/secteur, délai configurable avec compte à rebours, arrêt auto
    dès détection de blocage).

Exemples :
  # Run complet (cible ~540 offres/secteur sur WTTJ+HelloWork+Indeed, puis LinkedIn protégé)
  python scripts/scrape_all_sectors.py

  # Run rapide de test (15 offres/source, sans LinkedIn)
  python scripts/scrape_all_sectors.py --limit-per-source 15 --no-linkedin

  # Uniquement LinkedIn protégé (1 secteur toutes les 2 min)
  python scripts/scrape_all_sectors.py --linkedin-only --linkedin-limit 5 --linkedin-delay 120
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, List, Optional

ALL_SECTORS: List[str] = [
    "it_data",
    "sante_medical",
    "btp_construction",
    "commerce_marketing",
    "finance_gestion",
    "industrie_ingenierie",
    "rh_juridique",
    "general_autre",
]

FAST_SOURCES: List[str] = ["wttj", "hellowork", "indeed"]

try:
    from rich.console import Console
    from rich.progress import (
        BarColumn,
        MofNCompleteColumn,
        Progress,
        SpinnerColumn,
        TextColumn,
        TimeElapsedColumn,
        TimeRemainingColumn,
    )
    from rich.table import Table

    HAS_RICH = True
except ImportError:
    HAS_RICH = False


@dataclass
class SectorSummary:
    secteur: str
    scraped: int = 0
    inserted: int = 0
    duplicates: int = 0
    enriched: int = 0
    indexed: int = 0
    errors: int = 0
    duration_s: float = 0.0
    notes: List[str] = field(default_factory=list)


def _post_scrape(
    api_url: str,
    secteur: str,
    source: str,
    limit: int,
    auto_enrich: bool,
    timeout: int,
) -> Dict:
    endpoint = f"{api_url.rstrip('/')}/api/jobs/scrape-daily"
    payload = json.dumps(
        {
            "secteur": secteur,
            "limit_per_source": limit,
            "sources": [source],
            "auto_enrich": auto_enrich,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        # Route d'administration : jeton lu dans l'environnement (ADMIN_TOKEN, déjà présent dans le conteneur)
        headers={"Content-Type": "application/json", "X-Admin-Token": os.environ.get("ADMIN_TOKEN", "")},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_health(api_url: str) -> Optional[Dict]:
    try:
        with urllib.request.urlopen(f"{api_url.rstrip('/')}/api/health", timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _print_summary_table(
    summaries: Dict[str, SectorSummary],
    title: str,
    console: Optional["Console"] = None,
) -> None:
    if HAS_RICH and console is not None:
        table = Table(title=title, show_lines=False)
        table.add_column("Secteur", style="cyan", no_wrap=True)
        table.add_column("Collectées", justify="right")
        table.add_column("Insérées", justify="right", style="green")
        table.add_column("Doublons", justify="right", style="yellow")
        table.add_column("Enrichies", justify="right")
        table.add_column("Indexées", justify="right", style="magenta")
        table.add_column("Erreurs", justify="right", style="red")
        table.add_column("Durée", justify="right")

        tot = SectorSummary(secteur="TOTAL")
        for s in summaries.values():
            table.add_row(
                s.secteur,
                str(s.scraped),
                str(s.inserted),
                str(s.duplicates),
                str(s.enriched),
                str(s.indexed),
                str(s.errors),
                f"{s.duration_s:.1f}s",
            )
            tot.scraped += s.scraped
            tot.inserted += s.inserted
            tot.duplicates += s.duplicates
            tot.enriched += s.enriched
            tot.indexed += s.indexed
            tot.errors += s.errors
            tot.duration_s += s.duration_s

        table.add_section()
        table.add_row(
            f"[bold]{tot.secteur}[/bold]",
            f"[bold]{tot.scraped}[/bold]",
            f"[bold]{tot.inserted}[/bold]",
            f"[bold]{tot.duplicates}[/bold]",
            f"[bold]{tot.enriched}[/bold]",
            f"[bold]{tot.indexed}[/bold]",
            f"[bold]{tot.errors}[/bold]",
            f"[bold]{tot.duration_s:.1f}s[/bold]",
        )
        console.print(table)
    else:
        print(f"\n=== {title} ===")
        for s in summaries.values():
            print(
                f"  {s.secteur:22s} | scraped={s.scraped:4d} | inserted={s.inserted:4d} "
                f"| dup={s.duplicates:4d} | indexed={s.indexed:4d} | err={s.errors} | {s.duration_s:.1f}s"
            )


def _accumulate(summary: SectorSummary, data: Dict, elapsed: float) -> tuple[int, int]:
    stats = data.get("statistiques")
    if isinstance(stats, dict):
        scraped = int(stats.get("total_collecte_brute", 0))
        inserted = int(stats.get("nouvelles_offres_sql", 0))
        summary.scraped += scraped
        summary.inserted += inserted
        summary.duplicates += int(stats.get("doublons_ignores", 0))
        summary.enriched += int(stats.get("offres_enrichies_gliner", 0))
        summary.indexed += int(stats.get("vecteurs_indexes_chroma", 0))
        summary.duration_s += elapsed
        return scraped, inserted

    # Fallback ancien format (details.scrape_stats)
    details = data.get("details") or {}
    sc = details.get("scrape_stats") or {}
    en = details.get("enrich_stats") or {}
    ix = details.get("index_stats") or {}

    scraped = int(sc.get("total_scraped", 0))
    inserted = int(sc.get("inserted", 0))
    summary.scraped += scraped
    summary.inserted += inserted
    summary.duplicates += int(sc.get("skipped_duplicates", 0))
    summary.enriched += int(en.get("processed", 0))
    summary.indexed += int(ix.get("indexed", 0))
    summary.errors += int(sc.get("errors", 0)) + int(en.get("errors", 0))
    summary.duration_s += elapsed
    return scraped, inserted


def run_pass(
    api_url: str,
    sectors: List[str],
    sources: List[str],
    limit_per_source: int,
    auto_enrich: bool,
    timeout: int,
    pass_label: str,
    delay_between_calls: float = 0.0,
    stop_on_consecutive_empty: int = 0,
    console: Optional["Console"] = None,
) -> Dict[str, SectorSummary]:
    summaries = {s: SectorSummary(secteur=s) for s in sectors}
    tasks = [(s, src) for s in sectors for src in sources]
    consecutive_empty = 0

    def _log(msg: str) -> None:
        if HAS_RICH and console is not None:
            console.log(msg)
        else:
            print(msg, flush=True)

    if HAS_RICH and console is not None:
        progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(bar_width=32),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=console,
        )
    else:
        progress = None

    try:
        if progress is not None:
            progress.start()
            task_id = progress.add_task(pass_label, total=len(tasks))
        else:
            task_id = None

        for idx, (secteur, source) in enumerate(tasks, 1):
            label = f"{pass_label} | {secteur} [{source}] (limit={limit_per_source})"
            if progress is not None and task_id is not None:
                progress.update(task_id, description=label)
            else:
                print(f"[{idx}/{len(tasks)}] {label}...", flush=True)

            t0 = time.perf_counter()
            try:
                resp = _post_scrape(
                    api_url=api_url,
                    secteur=secteur,
                    source=source,
                    limit=limit_per_source,
                    auto_enrich=auto_enrich,
                    timeout=timeout,
                )
                elapsed = time.perf_counter() - t0
                scraped, inserted = _accumulate(summaries[secteur], resp, elapsed)
                _log(
                    f"[green]OK[/green] {secteur} [{source}] -> "
                    f"+{inserted} insérées ({scraped} collectées) en {elapsed:.1f}s"
                    if HAS_RICH
                    else f"OK {secteur} [{source}] -> +{inserted} insérées ({scraped} collectées) en {elapsed:.1f}s"
                )
                if scraped == 0:
                    consecutive_empty += 1
                else:
                    consecutive_empty = 0
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, Exception) as exc:
                elapsed = time.perf_counter() - t0
                summaries[secteur].errors += 1
                summaries[secteur].duration_s += elapsed
                summaries[secteur].notes.append(f"{source}: {exc}")
                consecutive_empty += 1
                _log(
                    f"[red]ERR[/red] {secteur} [{source}] ({elapsed:.1f}s) : {exc}"
                    if HAS_RICH
                    else f"ERR {secteur} [{source}] ({elapsed:.1f}s) : {exc}"
                )

            if progress is not None and task_id is not None:
                progress.advance(task_id, 1)

            if stop_on_consecutive_empty > 0 and consecutive_empty >= stop_on_consecutive_empty:
                _log(
                    f"[yellow]Arrêt anticipé de '{pass_label}' : {consecutive_empty} appels vides consécutifs "
                    "(Circuit Breaker / rate-limit probable).[/yellow]"
                    if HAS_RICH
                    else f"Arrêt anticipé de '{pass_label}' ({consecutive_empty} appels vides consécutifs)."
                )
                break

            if delay_between_calls > 0 and idx < len(tasks):
                for remaining in range(int(delay_between_calls), 0, -1):
                    if progress is not None and task_id is not None:
                        progress.update(
                            task_id,
                            description=f"{pass_label} | Pause anti-429 ({remaining}s restantes)...",
                        )
                    time.sleep(1)
    except KeyboardInterrupt:
        _log("\nInterruption manuelle (Ctrl+C) — conservation des offres déjà collectées.")
    finally:
        if progress is not None:
            progress.stop()

    return summaries


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Orchestrateur CLI multi-secteurs avec barre de progression et LinkedIn dissocié."
    )
    parser.add_argument(
        "--api-url",
        default="http://localhost:5001",
        help="URL du backend Flask (défaut: http://localhost:5001)",
    )
    parser.add_argument(
        "--sectors",
        nargs="+",
        default=ALL_SECTORS,
        choices=ALL_SECTORS,
        help="Liste des secteurs à scraper (défaut: les 8 secteurs)",
    )
    parser.add_argument(
        "--sources",
        nargs="+",
        default=FAST_SOURCES,
        choices=["wttj", "hellowork", "indeed"],
        help="Sources rapides de la Passe 1 (défaut: wttj hellowork indeed)",
    )
    parser.add_argument(
        "--limit-per-source",
        type=int,
        default=180,
        help="Offres ciblées par source en Passe 1 (défaut: 180 -> 3x180 = 540 offres/secteur)",
    )
    parser.add_argument(
        "--no-enrich",
        action="store_true",
        help="Désactive auto_enrich pendant le scraping (pour lancer batch_enrich_jobs.py après)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=580,
        help="Timeout HTTP par appel (secteur, source) en secondes (défaut: 580)",
    )
    parser.add_argument(
        "--no-linkedin",
        action="store_true",
        help="Ne pas exécuter la Passe 2 LinkedIn",
    )
    parser.add_argument(
        "--linkedin-only",
        action="store_true",
        help="Exécuter UNIQUEMENT la Passe 2 LinkedIn protégée",
    )
    parser.add_argument(
        "--linkedin-limit",
        type=int,
        default=5,
        help="Plafond strict LinkedIn par secteur (défaut: 5)",
    )
    parser.add_argument(
        "--linkedin-delay",
        type=int,
        default=90,
        help="Pause en secondes entre chaque secteur LinkedIn (défaut: 90s)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    console = Console() if HAS_RICH else None
    auto_enrich = not args.no_enrich

    health_before = _get_health(args.api_url)
    if health_before is None:
        print(f"ERREUR : Backend injoignable sur {args.api_url}/api/health. Lance ./scripts/start.sh d'abord.")
        return 1

    sql_before = health_before.get("database", {}).get("total_offres_sql", 0)
    vec_before = health_before.get("vector_store", {}).get("total_vectors", 0)
    tier = health_before.get("hardware", {}).get("tier", "unknown")
    msg_start = (
        f"Backend prêt ({args.api_url}) | tier={tier} | État initial : "
        f"{sql_before} offres SQL / {vec_before} vecteurs ChromaDB"
    )
    if console:
        console.rule("[bold green]Orchestrateur Multi-Secteurs Projet CV")
        console.print(msg_start)
    else:
        print(msg_start)

    # PASSE 1 : Sources rapides (WTTJ, HelloWork, Indeed)
    if not args.linkedin_only:
        s1 = run_pass(
            api_url=args.api_url,
            sectors=args.sectors,
            sources=args.sources,
            limit_per_source=args.limit_per_source,
            auto_enrich=auto_enrich,
            timeout=args.timeout,
            pass_label="Passe 1 (Rapide)",
            delay_between_calls=1.0,
            console=console,
        )
        _print_summary_table(s1, "Bilan Passe 1 (WTTJ / HelloWork / Indeed)", console)

    # PASSE 2 : LinkedIn totalement dissocié & protégé anti-429
    if not args.no_linkedin:
        if console:
            console.rule("[bold yellow]Passe 2 — LinkedIn Protégé (Circuit Breaker + Pause anti-429)")
        s2 = run_pass(
            api_url=args.api_url,
            sectors=args.sectors,
            sources=["linkedin"],
            limit_per_source=min(args.linkedin_limit, 5),
            auto_enrich=auto_enrich,
            timeout=args.timeout,
            pass_label="Passe 2 (LinkedIn)",
            delay_between_calls=float(args.linkedin_delay),
            stop_on_consecutive_empty=2,
            console=console,
        )
        _print_summary_table(s2, "Bilan Passe 2 (LinkedIn)", console)

    health_after = _get_health(args.api_url)
    if health_after:
        sql_after = health_after.get("database", {}).get("total_offres_sql", 0)
        vec_after = health_after.get("vector_store", {}).get("total_vectors", 0)
        end_msg = (
            f"État final : {sql_after} offres SQL (+{sql_after - sql_before}) / "
            f"{vec_after} vecteurs ChromaDB (+{vec_after - vec_before})"
        )
        if console:
            console.print(f"\n[bold green]{end_msg}[/bold green]")
        else:
            print(f"\n{end_msg}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

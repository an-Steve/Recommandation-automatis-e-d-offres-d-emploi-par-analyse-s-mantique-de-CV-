"""
scripts/evaluate_ranking.py
Évaluation hors ligne du classement et étude d'ablation sur un jeu de CV annotés.

Configurations comparées (mêmes offres, même profil) :
    dense          ChromaDB seul (RRF alpha = 1)
    bm25           BM25 seul (alpha = 0)
    hybride        fusion RRF (alpha = 0,50, réglage de production)
    hybride+rerank hybride puis BGE-Reranker-v2-m3, trié par score du reranker
    complet        pipeline de production : reranker + score final (compétences, expérience, diplôme)

Deux étapes :

1. Construire le pool à annoter (union des 10 premiers de chaque configuration, ordre mélangé pour ne pas
   influencer l'annotateur) :
       python scripts/evaluate_ranking.py --annotations evaluation/annotations.json --export-pool evaluation/pool.csv
   Chaque annotateur remplit la colonne `grade` (0 à 3) sans savoir quelle configuration a proposé l'offre,
   puis on reporte les notes dans annotations.json (champ "judgments").

2. Mesurer :
       python scripts/evaluate_ranking.py --annotations evaluation/annotations.json [--k 5] [--out evaluation/resultats.md]

Format d'annotation : voir evaluation/annotations.example.json et evaluation/README.md.
"""

import argparse
import csv
import json
import random
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.metrics import mean, ndcg_at_k, precision_at_k, reciprocal_rank

POOL_DEPTH = 10
RETRIEVAL_DEPTH = 60  # comme RERANK_POOL en production


def load_profile(case: Dict[str, Any]) -> CandidateProfile:
    """Profil saisi à la main ("profile") ou extrait d'un CV ("cv_path") avec le pipeline de production."""
    if case.get("profile"):
        return CandidateProfile(**case["profile"])
    from src.parsers.docling_parser import DoclingCVParser
    from src.parsers.profile_extractor import ProfileExtractor
    return ProfileExtractor().extract(DoclingCVParser().parse(str(ROOT_DIR / case["cv_path"])))


def build_systems() -> Dict[str, Callable[[CandidateProfile], List[str]]]:
    from src.retrieval.hybrid_retriever import HybridRetriever
    from src.retrieval.reranker import Reranker
    from src.retrieval.scoring import select_top_by_final_score

    dense, bm25, hybrid = HybridRetriever(alpha=1.0), HybridRetriever(alpha=0.0), HybridRetriever()
    # Les trois partagent la même collection Chroma (et donc un seul chargement du modèle d'embedding)
    bm25._collection = dense.collection
    hybrid._collection = dense.collection
    reranker = Reranker()

    def ids(offers):
        return [o["job_id"] for o in offers]

    def reranked(p):
        pool = hybrid.search(p, top_k=RETRIEVAL_DEPTH)
        return reranker.rerank(p, pool, top_k=len(pool)) if pool else []

    return {
        "dense": lambda p: ids(dense.search(p, top_k=RETRIEVAL_DEPTH)),
        "bm25": lambda p: ids(bm25.search(p, top_k=RETRIEVAL_DEPTH)),
        "hybride": lambda p: ids(hybrid.search(p, top_k=RETRIEVAL_DEPTH)),
        "hybride+rerank": lambda p: ids(reranked(p)),
        "complet": lambda p: ids(select_top_by_final_score(p, reranked(p), top_k=RETRIEVAL_DEPTH)),
    }


def export_pool(cases: List[Dict[str, Any]], systems, path: Path, seed: int = 0) -> None:
    from src.database.vector_store import get_offres_collection
    collection = get_offres_collection()
    rows = []
    for case in cases:
        profile = load_profile(case)
        pooled = {job_id for run in systems.values() for job_id in run(profile)[:POOL_DEPTH]}
        pooled = sorted(pooled)
        random.Random(seed).shuffle(pooled)
        metas = collection.get(ids=pooled, include=["metadatas"])
        by_id = dict(zip(metas["ids"], metas["metadatas"]))
        for job_id in pooled:
            m = by_id.get(job_id) or {}
            rows.append({"cv_id": case["id"], "job_id": job_id, "poste": m.get("poste", ""),
                         "company": m.get("company", ""), "contrat": m.get("type_de_contrat", ""),
                         "grade": case.get("judgments", {}).get(job_id, "")})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["cv_id", "job_id", "grade"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} couples CV/offre à annoter -> {path}")


def evaluate(cases: List[Dict[str, Any]], systems, k: int) -> Dict[str, Dict[str, float]]:
    per_system: Dict[str, Dict[str, List[float]]] = {name: {"ndcg": [], "mrr": [], "p": []} for name in systems}
    for case in cases:
        judgments = {j: int(g) for j, g in case.get("judgments", {}).items()}
        if not judgments:
            print(f"[ignoré] {case['id']} : aucune offre annotée")
            continue
        profile = load_profile(case)
        for name, run in systems.items():
            ranked = run(profile)
            per_system[name]["ndcg"].append(ndcg_at_k(ranked, judgments, k))
            per_system[name]["mrr"].append(reciprocal_rank(ranked, judgments))
            per_system[name]["p"].append(precision_at_k(ranked, judgments, k))
    return {name: {metric: mean(vals) for metric, vals in m.items()} | {"n": len(m["ndcg"])}
            for name, m in per_system.items()}


def to_markdown(results: Dict[str, Dict[str, float]], k: int) -> str:
    lines = [f"| Configuration | nDCG@{k} | MRR | P@{k} | CV évalués |", "|---|:---:|:---:|:---:|:---:|"]
    for name, r in results.items():
        lines.append(f"| {name} | {r['ndcg']:.3f} | {r['mrr']:.3f} | {r['p']:.3f} | {r['n']} |")
    return "\n".join(lines)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--export-pool", type=Path, help="écrit le CSV des offres à annoter, sans calculer de score")
    parser.add_argument("--out", type=Path, help="enregistre aussi le tableau Markdown des résultats")
    args = parser.parse_args()

    cases = json.loads(args.annotations.read_text(encoding="utf-8"))["cases"]
    systems = build_systems()
    if args.export_pool:
        export_pool(cases, systems, args.export_pool)
        return
    table = to_markdown(evaluate(cases, systems, args.k), args.k)
    print(table)
    if args.out:
        args.out.write_text(table + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

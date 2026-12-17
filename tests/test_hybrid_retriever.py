"""
tests/test_hybrid_retriever.py
Tests unitaires de la recherche hybride (fausse collection Chroma, vrai BM25 et vrai RRF).
Lancer : python -m pytest tests/test_hybrid_retriever.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.parsers.profile_extractor import CandidateProfile
from src.retrieval.hybrid_retriever import (
    CANDIDATES,
    RRF_K,
    HybridRetriever,
    build_dense_query,
    build_filter,
    tokenize,
)


class FakeCollection:
    """Collection Chroma minimale : `docs` {id: (texte, métadonnées)}, `dense_order` = classement de la requête dense."""

    def __init__(self, docs, dense_order=None):
        self.docs = docs
        self.dense_order = dense_order or list(docs)
        self.last_n_results = None

    def count(self):
        return len(self.docs)

    def _match(self, job_id, where):
        if not where:
            return True
        conds = where["$and"] if "$and" in where else [where]
        meta = self.docs[job_id][1]
        for cond in conds:
            (field, op), = cond.items()
            (operator, value), = op.items()
            if operator == "$lte" and not meta.get(field, 0) <= value:
                return False
            if operator == "$in" and meta.get(field) not in value:
                return False
        return True

    def get(self, ids=None, where=None, include=()):
        keys = ids if ids is not None else [i for i in self.docs if self._match(i, where)]
        out = {"ids": list(keys)}
        if "documents" in include:
            out["documents"] = [self.docs[i][0] for i in keys]
        if "metadatas" in include:
            out["metadatas"] = [self.docs[i][1] for i in keys]
        return out

    def query(self, query_texts, n_results, where=None, include=()):
        self.last_n_results = n_results
        assert n_results <= len(self.docs)
        keys = [i for i in self.dense_order if self._match(i, where)][:n_results]
        return {
            "ids": [keys],
            "distances": [[round(0.1 * (r + 1), 4) for r in range(len(keys))]],
            "documents": [[self.docs[i][0] for i in keys]],
            "metadatas": [[self.docs[i][1] for i in keys]],
        }


def corpus():
    return {
        "a": ("ingenieur donnees python machine learning", {"niveau_etude_min": 5, "type_de_contrat": "CDI"}),
        "b": ("developpeur java spring microservices", {"niveau_etude_min": 3, "type_de_contrat": "CDI"}),
        "c": ("chef de projet moa agile", {"niveau_etude_min": 0, "type_de_contrat": "CDD"}),
        "d": ("analyste bi sql tableau", {"niveau_etude_min": 3, "type_de_contrat": "Stage"}),
        "e": ("technicien reseau cisco", {"niveau_etude_min": 2, "type_de_contrat": "CDI"}),
    }


PROFILE = CandidateProfile(target_role="Ingénieur Données", competences=["Python", "Machine Learning"], parcours_academique=5)


# ---------- tokenize ----------

def test_tokenize_strips_accents_plurals_and_keeps_symbols():
    assert tokenize("Développeurs Données C++ C# SQL") == ["developpeur", "donnee", "c++", "c#", "sql"]


def test_tokenize_same_for_accented_and_plain():
    assert tokenize("données") == tokenize("donnees")


# ---------- requête et filtre ----------

def test_dense_query_follows_canonical_template():
    q = build_dense_query(PROFILE)
    assert "[INTITULÉ DU POSTE] : Ingénieur Données" in q
    assert "[COMPÉTENCES TECHNIQUES CLÉS] : Python, Machine Learning" in q
    assert "Diplôme Bac+5" in q and "Débutant / Non spécifié" in q


def test_dense_query_unknown_values():
    q = build_dense_query(CandidateProfile())
    assert "Non spécifié" in q


def test_build_filter_variants():
    assert build_filter(CandidateProfile()) is None
    assert build_filter(CandidateProfile(parcours_academique=3)) == {"niveau_etude_min": {"$lte": 3}}
    assert build_filter(CandidateProfile(desired_contract_types=["CDI"])) == {"type_de_contrat": {"$in": ["CDI"]}}
    both = build_filter(CandidateProfile(parcours_academique=3, desired_contract_types=["CDI"]))
    assert both == {"$and": [{"niveau_etude_min": {"$lte": 3}}, {"type_de_contrat": {"$in": ["CDI"]}}]}


# ---------- search ----------

def test_search_empty_collection_returns_empty():
    assert HybridRetriever(collection=FakeCollection({})).search(PROFILE) == []


def test_search_caps_n_results_to_collection_size():
    col = FakeCollection(corpus())
    HybridRetriever(collection=col).search(PROFILE)
    assert col.last_n_results == len(col.docs) < CANDIDATES


def test_search_result_shape_and_ordering():
    results = HybridRetriever(collection=FakeCollection(corpus(), dense_order=list("abcde"))).search(PROFILE, top_k=3)
    assert len(results) == 3
    assert results[0]["job_id"] == "a"  # premier en dense ET seul à matcher en BM25
    assert [r["rrf_score"] for r in results] == sorted((r["rrf_score"] for r in results), reverse=True)
    assert {"job_id", "rrf_score", "cosine_similarity", "bm25_score", "document", "metadata"} <= set(results[0])


def test_rrf_score_is_exact_for_doc_first_in_both_rankings():
    r = HybridRetriever(collection=FakeCollection(corpus(), dense_order=list("abcde")), alpha=0.65).search(PROFILE)[0]
    assert r["rrf_score"] == pytest.approx(0.65 / (RRF_K + 1) + 0.35 / (RRF_K + 1), abs=1e-6)
    assert r["cosine_similarity"] == pytest.approx(0.9)
    assert r["bm25_score"] > 0


def test_alpha_one_ignores_bm25_contribution():
    docs = corpus()
    # « d » est dernier en dense mais seul à contenir le mot de la requête
    profile = CandidateProfile(target_role="analyste", competences=["tableau"])
    dense_only = HybridRetriever(collection=FakeCollection(docs, dense_order=list("abced")), alpha=1.0).search(profile)
    assert [r["job_id"] for r in dense_only][:5] == list("abced")
    hybrid = HybridRetriever(collection=FakeCollection(docs, dense_order=list("abced")), alpha=0.5).search(profile)
    assert hybrid[0]["job_id"] == "d"  # BM25 le fait remonter en tête


def test_bm25_only_hit_gets_text_and_no_cosine():
    docs = corpus()
    col = FakeCollection(docs, dense_order=["a", "b"])  # « d » n'est jamais renvoyé par le dense
    profile = CandidateProfile(target_role="analyste bi", competences=["sql", "tableau"])
    by_id = {r["job_id"]: r for r in HybridRetriever(collection=col).search(profile, top_k=5)}
    assert by_id["d"]["cosine_similarity"] is None
    assert by_id["d"]["bm25_score"] > 0
    assert by_id["d"]["document"] == docs["d"][0] and by_id["d"]["metadata"] == docs["d"][1]
    assert by_id["a"]["bm25_score"] is None  # trouvé seulement par le dense


def test_filter_applies_to_both_branches():
    col = FakeCollection(corpus())
    profile = CandidateProfile(target_role="technicien reseau", competences=["cisco"], parcours_academique=1)
    # « e » exige Bac+2 : écarté par le pré-filtre même si BM25 le trouve
    assert "e" not in {r["job_id"] for r in HybridRetriever(collection=col).search(profile)}


def test_contract_filter():
    profile = CandidateProfile(target_role="projet", competences=["agile"], desired_contract_types=["CDD"])
    results = HybridRetriever(collection=FakeCollection(corpus())).search(profile)
    assert {r["job_id"] for r in results} == {"c"}


# ---------- index BM25 ----------

def test_bm25_index_rebuilt_when_ids_change_with_same_count():
    col = FakeCollection(corpus())
    retriever = HybridRetriever(collection=col)
    retriever.search(PROFILE)
    first = retriever._bm25_signature
    col.docs.pop("e")
    col.docs["f"] = ("nouveau document python", {"niveau_etude_min": 0, "type_de_contrat": "CDI"})
    col.dense_order = list(col.docs)
    retriever.search(PROFILE)  # même nombre d'offres, identifiants différents
    assert retriever._bm25_signature != first
    assert "f" in retriever._bm25_ids


def test_bm25_index_reused_when_unchanged_and_invalidate_works():
    retriever = HybridRetriever(collection=FakeCollection(corpus()))
    retriever.search(PROFILE)
    index = retriever._bm25
    retriever.search(PROFILE)
    assert retriever._bm25 is index
    retriever.invalidate_bm25()
    retriever.search(PROFILE)
    assert retriever._bm25 is not index

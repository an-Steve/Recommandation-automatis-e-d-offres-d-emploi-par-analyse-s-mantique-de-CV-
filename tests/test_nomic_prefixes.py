"""
tests/test_nomic_prefixes.py
Tests unitaires des préfixes de tâche nomic dans la fonction d'embedding (faux modèle FastEmbed, sans téléchargement).
Lancer : python -m pytest tests/test_nomic_prefixes.py
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.config import settings

# vector_store ouvre un client Chroma à l'import : on le pointe vers un dossier temporaire, pas vers data/chromadb
settings.CHROMA_PERSIST_DIR = tempfile.mkdtemp(prefix="chroma_test_")

from src.database.vector_store import (  # noqa: E402
    NOMIC_DOCUMENT_PREFIX,
    NOMIC_QUERY_PREFIX,
    FastEmbedEmbeddingFunction,
)


class FakeModel:
    def __init__(self):
        self.received = []

    def embed(self, texts):
        self.received = list(texts)
        return [[float(len(t)), 0.0] for t in self.received]


@pytest.fixture
def model(monkeypatch):
    fake = FakeModel()
    monkeypatch.setattr(FastEmbedEmbeddingFunction, "_MODEL", fake)
    return fake


def test_documents_get_document_prefix(model):
    FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")(["offre A", "offre B"])
    assert model.received == [f"{NOMIC_DOCUMENT_PREFIX}offre A", f"{NOMIC_DOCUMENT_PREFIX}offre B"]


def test_queries_get_query_prefix(model):
    fn = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")
    fn.embed_query(["profil candidat"])
    assert model.received == [f"{NOMIC_QUERY_PREFIX}profil candidat"]


def test_embed_query_accepts_single_string(model):
    out = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5").embed_query("profil")
    assert model.received == [f"{NOMIC_QUERY_PREFIX}profil"] and len(out) == 1


def test_prefixes_differ_between_documents_and_queries(model):
    fn = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")
    # même texte, vecteurs différents (le faux modèle encode la longueur du texte préfixé)
    assert fn._embed(["x"], fn.document_prefix) != fn._embed(["x"], fn.query_prefix)


def test_non_nomic_model_gets_no_prefix(model):
    fn = FastEmbedEmbeddingFunction("BAAI/bge-small-en-v1.5")
    fn(["doc"])
    assert model.received == ["doc"]
    fn.embed_query(["q"])
    assert model.received == ["q"]


def test_prefixes_can_be_disabled_by_setting(model, monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_USE_PREFIXES", False)
    fn = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")
    fn(["doc"])
    assert model.received == ["doc"]
    fn.embed_query(["q"])
    assert model.received == ["q"]


def test_output_is_plain_float_lists(model):
    fn = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")
    out = fn._embed(["a"], fn.document_prefix)  # (__call__ est enveloppé par Chroma, qui convertit en tableaux numpy)
    assert isinstance(out, list) and isinstance(out[0], list) and all(isinstance(v, float) for v in out[0])


def test_chroma_uses_embed_query_for_query_texts(model, tmp_path):
    """Vérifie le point clé : collection.query(query_texts=...) passe bien par embed_query (préfixe requête)."""
    import chromadb

    fn = FastEmbedEmbeddingFunction("nomic-ai/nomic-embed-text-v1.5")
    collection = chromadb.PersistentClient(path=str(tmp_path)).get_or_create_collection(
        name="test_offres", embedding_function=fn, metadata={"hnsw:space": "cosine"}
    )
    collection.upsert(ids=["1"], documents=["offre data"])
    assert model.received == [f"{NOMIC_DOCUMENT_PREFIX}offre data"]
    collection.query(query_texts=["profil data"], n_results=1)
    assert model.received == [f"{NOMIC_QUERY_PREFIX}profil data"]

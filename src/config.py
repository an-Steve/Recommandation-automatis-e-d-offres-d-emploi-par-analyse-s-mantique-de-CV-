import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # 1. Configuration Générale
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Sécurité de l'API (voir src/api/security.py)
    # Jeton exigé (en-tête X-Admin-Token) par les routes d'administration : scraping, enrichissement, ré-indexation.
    ADMIN_TOKEN: str = ""
    # Origines autorisées à appeler l'API depuis un navigateur, séparées par des virgules.
    # En Docker, le frontend passe par le proxy Nginx (même origine) : seul le serveur de dev Vite est utile ici.
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Nombre de proxys de confiance devant Flask : 0 en local (python main.py), 1 en Docker (Nginx),
    # 2 en production (Caddy + Nginx). docker-compose.yml et docker-compose.prod.yml le fixent.
    # Sert à retrouver la vraie adresse IP du client pour la limitation de débit. Ne pas surestimer : un client
    # pourrait alors choisir son adresse en envoyant lui-même un en-tête X-Forwarded-For.
    TRUSTED_PROXY_HOPS: int = 0
    # Limitation de débit par adresse IP (format « nombre/période », période : second, minute, hour, day)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "300/minute"
    RATE_LIMIT_RECOMMEND: str = "5/minute;30/hour"
    RATE_LIMIT_COVER_LETTER: str = "5/minute;20/hour"
    RATE_LIMIT_UPLOAD: str = "10/minute;60/hour"
    RATE_LIMIT_SEARCH: str = "60/minute"
    # Analyses asynchrones en attente au maximum (au-delà : 503, « serveur occupé »)
    MAX_PENDING_RECOMMENDATIONS: int = 10

    # Données personnelles (RGPD) : durée de conservation des CV, profils, recommandations et lettres
    DATA_RETENTION_DAYS: int = 30

    # Collecte d'offres (POST /api/jobs/scrape-daily) : fixée par le serveur, pas par l'interface.
    # Plafond d'offres par site et par collecte (limite la durée et le risque de blocage par les sites).
    SCRAPE_LIMIT_PER_SOURCE: int = 20
    # Collecte incrémentale : offres publiées depuis la dernière mise à jour, sans remonter au-delà de N jours
    SCRAPE_MAX_DAYS_BACK: int = 7

    # 2. Base de Données PostgreSQL
    DATABASE_URL: str = ""

    # 3. Base Vectorielle ChromaDB (l'index BM25 est reconstruit en mémoire depuis ChromaDB)
    CHROMA_PERSIST_DIR: str = "./data/chromadb"
    CHROMA_COLLECTION_OFFRES: str = "offres"
    CHROMA_COLLECTION_CANDIDATS: str = "candidats"  # ancien moteur (src/matching)
    BM25_INDEX_DIR: str = "./data/indices/bm25_offres"  # ancien moteur (src/matching, routes /api/match/*)

    # 4. Modèles IA, Embeddings & Matériel (Dossier local models/ exclu de Git)
    MODELS_DIR: str = "./models"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    EMBEDDING_PROVIDER: str = "fastembed"  # FastEmbed ONNX C++ local
    EMBEDDING_MODEL_NAME: str = "nomic-ai/nomic-embed-text-v1.5"
    EXTRACTION_MODEL_NAME: str = "urchade/gliner_multi-v2.1"  # GLiNER Zero-Shot ONNX
    COVER_LETTER_MODEL_NAME: str = "Qwen/Qwen2.5-0.5B-Instruct"  # SLM Qwen local (lettres de motivation)
    EXPLANATION_MODEL_NAME: str = "Qwen/Qwen2.5-0.5B-Instruct"  # SLM Qwen local (src/matching/explainer.py)
    # Threads PyTorch pendant la génération sur CPU : au-delà de 4, ils se gênent (mesuré : 2,6 tokens/s avec les
    # 16 cœurs logiques contre 6,4 avec 4).
    COVER_LETTER_CPU_THREADS: int = 4
    RERANKER_MODEL_NAME: str = "BAAI/bge-reranker-v2-m3"  # Cross-Encoder multilingue FR/EN (CPU & GPU)
    # Modèle Ollama du repli LLM (extraction de profil quand GLiNER ne trouve rien, enrichissement d'offres).
    # Doit être un nom de modèle Ollama (`ollama pull llama3.2:1b`), pas un modèle Hugging Face.
    LLM_EXTRACTION_MODEL: str = "llama3.2:1b"
    CV_UPLOAD_MAX_MB: int = 10
    FORCE_DEVICE: Optional[str] = None
    HARDWARE_PROFILE: str = "auto"
    GPU_SWAP_ENABLED: bool = True

    # Paramètres d'orchestration LangGraph & Recommandations
    RECOMMEND_USE_GRAPH: bool = True
    RERANK_POOL: int = 60
    # Désactivé par défaut (RGPD) : le cache garde sur disque le profil extrait (e-mail, téléphone...), que
    # « Supprimer mes données » ne peut pas retrouver (clé = empreinte du texte du CV, non conservé).
    # Avec GLiNER, l'extraction ne prend que quelques secondes : le cache n'est utile qu'avec le repli LLM (Ollama).
    PROFILE_CACHE_ENABLED: bool = False
    PRELOAD_MODELS: bool = False

    # 5. Scrapers (Clés d'APIs)
    FRANCE_TRAVAIL_CLIENT_ID: str = ""
    FRANCE_TRAVAIL_CLIENT_SECRET: str = ""
    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""

    # Chargement automatique du fichier .env
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def fastembed_cache_dir(self) -> Path:
        """Dossier local dans le projet pour les poids FastEmbed ONNX."""
        p = (BASE_DIR / self.MODELS_DIR / "fastembed").resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def huggingface_cache_dir(self) -> Path:
        """Dossier local dans le projet pour les poids Hugging Face (GLiNER, etc.)."""
        p = (BASE_DIR / self.MODELS_DIR / "huggingface").resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cors_origins(self) -> list:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def device(self) -> str:
        """Détecte CUDA GPU si présent, sinon bascule sur le CPU."""
        if self.FORCE_DEVICE:
            return self.FORCE_DEVICE.lower()
        import torch  # import tardif : charger torch prend plusieurs secondes
        return "cuda" if torch.cuda.is_available() else "cpu"


# Instance unique accessible partout
settings = Settings()

# Synchronise l'environnement Hugging Face avec le dossier models local du projet
os.environ.setdefault("HF_HOME", str(settings.huggingface_cache_dir))

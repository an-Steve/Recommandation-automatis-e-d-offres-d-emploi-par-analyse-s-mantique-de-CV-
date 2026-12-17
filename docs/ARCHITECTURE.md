# Architecture de JobMatch (version finale)

Ce document décrit le code tel qu'il est livré. La conception initiale (phase 0) reste disponible dans
[`archive/ARCHITECTURE_conception_initiale.md`](archive/ARCHITECTURE_conception_initiale.md).

## 1. Vue d'ensemble

```mermaid
flowchart LR
    subgraph Collecte["Collecte (hors ligne, quotidienne)"]
        S[Scrapers<br/>WTTJ, HelloWork, Indeed, LinkedIn] --> N[Normalisation<br/>+ déduplication]
        N --> E[Enrichissement<br/>GLiNER zero-shot]
        E --> PG[(PostgreSQL<br/>offres)]
        E --> CH[(ChromaDB<br/>nomic-embed 768d)]
    end

    subgraph Reco["Recommandation (en ligne, POST /api/recommend)"]
        CV[CV PDF/DOCX] --> P[Docling<br/>parse]
        P --> X[Profil<br/>GLiNER + règles, repli Ollama]
        X --> R[Recherche hybride<br/>dense + BM25, fusion RRF]
        R --> RR[Reranker<br/>BGE-Reranker-v2-m3]
        RR --> SC[Score calibré<br/>compétences, expérience, diplôme]
        SC --> EX[Explications<br/>LLM vérifié par les faits]
    end

    CH --> R
    PG --> EX
    EX --> UI[React / Streamlit]
    UI --> LM[Lettre de motivation<br/>Qwen 2.5 0.5B local]
```

## 2. Un seul pipeline de recommandation

Le projet a contenu deux moteurs concurrents (`src/matching`, puis `src/retrieval`). La version finale ne garde
que **`src/retrieval`**, orchestré par **LangGraph** (`src/agents/recommend_graph.py`) :

```
parse -> extract -> retrieve --(moins de 5 offres après filtres)--> widen -> retrieve
                         |
                         +--> rerank -> explain -> validate -> FIN
```

| Étape | Module | Choix et paramètres |
|---|---|---|
| parse | `parsers/docling_parser.py` | Docling (mise en page fidèle), repli pypdf / python-docx |
| extract | `parsers/profile_extractor.py` | GLiNER zero-shot ; repli LLM Ollama (`LLM_EXTRACTION_MODEL`) ; garde-fou : toute compétence doit apparaître **mot pour mot** dans le CV |
| retrieve | `retrieval/hybrid_retriever.py` | ChromaDB (cosinus) + BM25 (`rank_bm25`), fusion RRF `k = 60`, `alpha = 0,50` ; 90 candidats (150 avec filtres, 400 si élargissement) |
| filtres | `retrieval/offer_filters.py` | retrait des alternances non demandées et des doublons |
| rerank | `retrieval/reranker.py` | cross-encoder `BAAI/bge-reranker-v2-m3` sur les 60 meilleurs (`RERANK_POOL`) |
| score | `retrieval/scoring.py` | `sigmoïde(logit / 1,4)` × facteur d'alignement (compétences, expérience, diplôme), plafonné à 98 |
| explain / validate | `retrieval/explainer.py` | le texte du LLM ne peut citer que des compétences calculées ; sinon une reprise, puis un texte sans LLM |

Le Top-K est choisi **après** le score complet (`select_top_by_final_score`), pas sur le seul score du reranker.

## 3. API Flask

| Blueprint | Routes | Accès |
|---|---|---|
| `routes` | `GET /api/health`, `/api/sectors`, `/api/filters` | public |
| `routes` | `GET /api/jobs`, `/api/jobs/<id>`, `POST /api/jobs/search-vector` | public |
| `routes` | `POST /api/jobs/scrape-daily`, `/jobs/enrich/<id>`, `/jobs/enrich-pending`, `/jobs/reindex`, `GET /jobs/export-chroma` | **en-tête `X-Admin-Token`** |
| `routes` | `POST /api/candidates/upload`, `/api/cover-letters/generate` | public, débit limité |
| `routes` | `/api/candidates`, `/api/match/*`, `/api/cv/parse`, `/api/auth/*`, lettres par numéro (ancien moteur, non utilisées par l'interface) | **en-tête `X-Admin-Token`** |
| `recommend_routes` | `POST /api/recommend` (sync ou `async=true`), `GET /api/recommend/jobs/<id>`, `GET /api/candidates/<id>/recommendations`, `DELETE /api/candidates/<id>` (effacement RGPD) | public, débit limité |

Sécurité (`src/api/security.py`) :

- `ADMIN_TOKEN` vide : routes d'administration ouvertes en développement seulement, **refusées** ailleurs.
- Les erreurs 500 renvoient un message générique ; le détail ne va que dans les journaux.
- CORS limité à `CORS_ORIGINS` (serveur Vite). En Docker, Nginx sert frontend et API sur la même origine.
- Il n'existe plus de route qui liste les CV ou les lettres ; les identifiants sont aléatoires.
- Limitation de débit par IP, contrôle des fichiers envoyés, en-têtes HTTP, purge à 30 jours :
  voir [SECURITE.md](SECURITE.md).
- Pour une démo privée, ajouter l'authentification Caddy (`docker-compose.auth.yml`).

## 4. Arborescence

```
├── main.py                    # create_app() : enregistre les 4 blueprints
├── src/
│   ├── config.py              # réglages (.env), dont ADMIN_TOKEN et CORS_ORIGINS
│   ├── api/                   # routes, recommend_routes, security, rate_limit, uploads
│   ├── agents/                # recommend_graph (LangGraph), cover_letter (Qwen local)
│   ├── retrieval/             # pipeline de recommandation (unique)
│   ├── parsers/               # Docling, profil candidat, GLiNER, enrichissement d'offres
│   ├── pipeline/              # normalisation, déduplication, indexation des offres
│   ├── scrapers/              # sources d'offres et collecte quotidienne
│   ├── database/              # SQLAlchemy, ChromaDB, migrations ponctuelles
│   ├── ui/                    # interface Streamlit (même API que le frontend React)
│   └── utils/                 # filtres, profil matériel, GPU, client Ollama
├── frontend/                  # React + Vite : Recommandations, Offres, Mise à jour
├── scripts/                   # collecte, benchmarks, évaluation (evaluate_ranking.py)
│   └── manual_checks/         # vérifications manuelles qui appellent de vrais services
├── tests/                     # pytest (unitaires) ; -m integration pour les tests avec modèles / données
├── evaluation/                # jeu d'annotations pour l'évaluation du classement
└── docs/                      # documentation à jour ; docs/archive : historique du projet
```

## 5. Évaluation

`scripts/evaluate_ranking.py` calcule nDCG@5, MRR et Précision@5 sur un jeu de CV annotés
(`evaluation/annotations.example.json`) et compare quatre configurations (dense seul, BM25 seul, hybride,
hybride + reranker). Voir [`../evaluation/README.md`](../evaluation/README.md).

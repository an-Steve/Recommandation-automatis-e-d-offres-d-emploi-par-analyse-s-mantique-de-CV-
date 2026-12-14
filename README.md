# <u>Recommandation Sémantique d'Offres d'Emploi par Analyse de CV</u>

> **Projet Master 2 Intelligence Artificielle - Université Paris 8**  

Ce projet implémente un système complet de matching sémantique et explicable entre des CVs de candidats (PDF) et des offres d'emploi collectées sur le marché.
Ce document est le **guide complet d'installation et d'exécution** destiné aux membres de l'équipe pour reproduire intégralement la **Phase 0 (Setup & Socle)** et la **Phase 1 (Scraping, Nettoyage, Enrichissement Zero-Shot & Double Indexation Haute Performance CPU)**.

> **ACCÈS AU SITE WEB :** [https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/](https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/)

##  Membres du projet :

| Nom et prénom |
|---|
| <u>ANTON NELCON Steve</u> &nbsp; \| &nbsp; <u>LIMACHE Adrien</u> &nbsp; \| &nbsp; <u>MOULAI HACENE Rania</u> &nbsp; \| &nbsp; <u>ZAID Ibtissam</u> &nbsp; \| &nbsp; <u>ZHENG Caroline</u> |

## 1. Architecture Globale (Phase 0 & 1) 
> Réalisé en octobre 2026 - Optimisé CPU & C++ en novembre 2026

```mermaid
flowchart TD
    subgraph SOURCES["Sources d'Offres d'Emploi Multi-Plateformes"]
        IND["Indeed (JobSpy)"]
        LNK["LinkedIn (JobSpy)"]
        WTTJ["Welcome to the Jungle\n(API Algolia)"]
        HW["HelloWork\n(JSON-LD enrichi)"]
        ADZ["Adzuna (Optionnel/Déprécié)"]
    end

    subgraph BACKEND["Backend Flask (main.py :5000)"]
        API["Routes REST (/api/jobs/*)"]
        DEDUP["Déduplication MD5 (deduplication.py)"]
        
        subgraph CASCADE["Pipeline Normaliseur en Cascade 2 Niveaux (JobTextSanitizer)"]
            T1["Niveau 1 : Regex Déterministe\n(Ancres structurelles : Missions / Profil)"]
            T2["Niveau 2 : spaCy NLP Syntaxique\n(fr_core_news_sm : Verbes d'action & infinitifs)"]
            FALL["Fallback Honnête Anti-Hallucination\n('Non spécifié dans l'annonce')"]
            T1 -->|Échec ancre| T2 -->|0 action trouvée| FALL
        end
        
        subgraph EXTRACT["Extraction de Compétences & Critères (0 Hallucination)"]
            GLIN["GLiNER Zero-Shot (gliner_multi-v2.1)\nOntologie Dynamique 8 Secteurs\n(Hard & Soft Skills Verbatim)"]
            HEUR["Heuristique Déterministe Regex\n(Niveau Bac+X & Années d'Expérience)"]
        end
        
        CANON["Gabarit Canonique Structuré\n(clean_job_text_for_embedding)"]
    end

    subgraph STORAGE["Socle de Stockage Découplé & Moteur In-Process"]
        PG[("PostgreSQL 16 (projet_cv_db)\nTable relationnelle 'offres'")]
        CHROMA[("ChromaDB Persistant\nCollection dense 'offres' (Cosine)")]
        FASTEMBED["FastEmbed ONNX C++ (In-Process)\nnomic-ai/nomic-embed-text-v1.5 (768d)\n~500 ms/doc (0 timeout HTTP)"]
        OLLAMA["Ollama Runtime (localhost:11434)\nllama3.2:1b (Synthèse & Matching LLM)"]
    end

    subgraph AUDIT["Évaluation & Robustesse (.agents/skills)"]
        AUDITOR["Pipeline Auditor (scripts/audit_pipeline_robustness.py)\nMRR, Top-K, Tokens DeBERTa, Joignabilité URLs"]
    end

    SOURCES --> API
    API --> DEDUP --> CASCADE --> PG
    PG --> EXTRACT
    GLIN --> CANON
    HEUR --> CANON
    CANON --> FASTEMBED --> CHROMA
    PG -.-> AUDITOR
    CHROMA -.-> AUDITOR
```

> **Explication de l'architecture :**
>
> • **Architecture du pipeline** :
> Ce projet collecte des offres d'emploi depuis plusieurs grandes plateformes françaises et internationales, les nettoie, les enrichit grâce à une IA locale déterministe (GLiNER), puis les indexe pour permettre une recherche sémantique ultra-rapide sur CPU.
>
> • **Sources d'offres d'emploi** :
> Les annonces proviennent désormais de 4 sources majeures : **Indeed** et **LinkedIn** via JobSpy, **Welcome to the Jungle (WTTJ)** via l'API Algolia publique, et **HelloWork** via extraction de balises structurées JSON-LD (`JobPosting`). L'API Adzuna (dont les descriptions étaient tronquées à 400 caractères) a été remplacée par ce mix plus qualitatif.
>
> • **Backend Flask (`main.py`, port 5000)** :
> 1. **Déduplication** (`deduplication.py`) : un hash MD5 déterministe identifie les doublons pour ne conserver qu'une seule version de chaque annonce.
> 2. **Normalisation en cascade** (`JobTextSanitizer`) : dissociation rigoureuse entre `description` et `mission` via Regex + spaCy NLP syntaxique.
> 3. **Stockage relationnel** : enregistrement des offres brutes et nettoyées dans PostgreSQL.
> 4. **Enrichissement Zero-Shot 0 hallucination** (`gliner_extractor.py`) : le modèle **GLiNER multi-v2.1** extrait les compétences techniques et comportementales (Hard & Soft Skills) verbatim selon une ontologie de 8 secteurs d'activité, complété par une heuristique regex pour le diplôme (Bac+X) et l'expérience.
> 5. **Gabarit canonique & Indexation ONNX C++** (`job_indexer.py`) : vectorisation directe en mémoire via **FastEmbed C++** (`nomic-ai/nomic-embed-text-v1.5`, 768 dimensions), garantissant une similarité cosinus optimale avec les futurs profils CV.
>
> • **Socle de stockage découplé** :
> - **PostgreSQL 16** (base `projet_cv_db`, table `offres`) : stockage relationnel, filtres booléens, audit qualité.
> - **ChromaDB** (collection `offres`, distance cosinus) : base vectorielle persistante.
> - **FastEmbed ONNX Runtime** : moteur C++ in-process remplaçant les requêtes HTTP, divisant le temps de calcul par 50 sans saturer la RAM.
> - **Ollama** (`localhost:11434`) : runtime LLM local dédié aux synthèses et explications (Phase 2 & 3).

---

## 2. Prérequis Système Obligatoires

Avant de commencer l'installation, assurez-vous d'avoir installé sur votre machine :

| Logo | Outil | Version requise | Rôle |
| :---: | :--- | :--- | :--- |
| <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" width="35" alt="Python"> | **Python** | **3.11.x** | Compatibilité garantie avec PyTorch, FastEmbed, ONNX Runtime et Docling. |
| <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/postgresql/postgresql-original.svg" width="35" alt="PostgreSQL"> | **PostgreSQL** | **16.x** + pgAdmin 4 | Base de données relationnelle (`projet_cv_db`). |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/ollama.svg" width="35" alt="Ollama"> | **Ollama** | Dernière version | Inférence des modèles LLM de génération (Llama 3.2). |
| <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/git/git-original.svg" width="35" alt="Git"> | **Git** | **2.x+** | Gestion de versions du projet. |

| Technologie | Technologie | Technologie |
| :---: | :---: | :---: |
| Python 3.11 | Flask 3.0+ | PostgreSQL 16 |
| FastEmbed (ONNX C++) | ChromaDB (Vector Store) | GLiNER Zero-Shot |
| spaCy (NLP Syntaxique) | SQLAlchemy 2.0+ | Pydantic v2 |
| JobSpy & JobScraper | WTTJ (Algolia) & HelloWork (JSON-LD) | Docling (Phase 2) |

---

## 3. Guide d'Installation Pas-à-Pas (Phase 0 & 1)

### Étape 1 : Cloner le dépôt et se placer sur la branche

```powershell
git clone -b phase1_scrappe_offre <URL_DU_REPO_GITHUB>
cd Projet_CV
```

### Étape 2 : Créer et activer l'environnement virtuel Python 3.11

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Étape 3 : Installer les dépendances du projet & les scrapers

```powershell
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
pip install git+https://github.com/zeffut/jobscraper.git
```

### Étape 3.bis : Télécharger le modèle linguistique spaCy

Le pipeline normaliseur utilise le modèle français compact de spaCy pour l'extraction syntaxique des verbes d'action :
```powershell
python -m spacy download fr_core_news_sm
```

### Étape 3.ter : Initialiser le dossier local des modèles NLP (`models/`)

Pour inspecter les modèles directement dans VS Code tout en protégeant le dépôt GitHub grâce au `.gitignore` :
```powershell
python scripts/sync_models_local.py
```
> [!NOTE]
> Ce script synchronise ou télécharge les poids ONNX de FastEmbed (`nomic-ai/nomic-embed-text-v1.5`) et GLiNER dans le dossier `./models/` de votre projet. Les fichiers binaires volumineux sont automatiquement exclus de Git via `.gitignore`.

### Étape 4 : Démarrer et configurer Ollama (pour les LLM)

1. Assurez-vous qu'Ollama est démarré sur votre machine.
2. Téléchargez le modèle LLM pour la Phase 2 :
   ```powershell
   ollama pull llama3.2:1b
   ```

### Étape 5 : Configurer les variables d'environnement (`.env`)

Copiez le modèle `.env.example` vers `.env` et adaptez vos identifiants :
```powershell
Copy-Item .env.example .env
```

Vérifiez les paramètres clés dans votre `.env` :
```env
DATABASE_URL="postgresql://postgres:VOTRE_MOT_DE_PASSE@127.0.0.1:5432/projet_cv_db"
MODELS_DIR="./models"
EMBEDDING_PROVIDER="fastembed"
EMBEDDING_MODEL_NAME="nomic-ai/nomic-embed-text-v1.5"
OLLAMA_BASE_URL="http://localhost:11434"
LLM_EXTRACTION_MODEL="llama3.2:1b"
```

---

## 4. Initialisation Automatisée du Socle de Données

Lancez le script d'initialisation du socle :
```powershell
python src/database/init_db.py
```
* **PostgreSQL** : Crée la base de données `projet_cv_db` si nécessaire et génère les tables relationnelles (`offres`, `cv_users`, `evaluations`).
* **ChromaDB** : Initialise la collection vectorielle persistante `offres` avec métrique de similarité cosinus.
* **FastEmbed** : Vérifie la présence du moteur C++ ONNX local.

---

## 5. Exécution des Pipelines Opérationnels (Phase 1)

### 1. Démarrer le Serveur Backend Flask
Dans un terminal dédié :
```powershell
python main.py
```
* Le serveur écoute sur `http://127.0.0.1:5000`.
* Test de santé : `Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/health"`

---

### 2. Collecte Quotidienne & Normalisation Multi-Sources
Déclenchez la collecte sur l'ensemble des 4 plateformes pour tous les secteurs (ou un secteur ciblé) :
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/jobs/scrape-daily" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"secteur": "all", "limit_per_source": 10, "sources": ["wttj", "hellowork", "indeed", "linkedin"]}'
```

* **Paramètres de la requête** :
  * `secteur` : `"all"` pour balayer automatiquement les 8 secteurs d'activité de l'ontologie, ou le code d'un secteur unique (`"it_data"`, `"sante_medical"`, `"btp_construction"`, `"commerce_marketing"`, `"finance_gestion"`, `"industrie_ingenierie"`, `"rh_juridique"`, `"general_autre"`).
  * `limit_per_source` : Nombre d'offres ciblées par source et par secteur (ex: `10`). Pour `all`, 10 offres $\times$ 8 secteurs = **80 offres max par plateforme**.
  * `sources` : Liste des plateformes à interroger : `["wttj", "hellowork", "indeed", "linkedin"]` (l'ancienne source `"adzuna"` reste supportée optionnellement).
  * `auto_enrich` : `true` (par défaut) pour enchaîner immédiatement la déduplication MD5, l'extraction Zero-Shot GLiNER et l'indexation ChromaDB.

---

### 3. Scripts de Maintenance & Migration de Données

#### A. Migration Rétroactive des Descriptions et Missions Dupliquées :
```powershell
# Simulation préalable :
python scripts/migrate_split_missions.py --dry-run

# Exécution réelle :
python scripts/migrate_split_missions.py
```

#### B. Normalisation des Contrats & Éradication des Hallucinations :
```powershell
# Simulation préalable :
python scripts/migrate_contracts_and_skills.py --dry-run

# Exécution réelle :
python scripts/migrate_contracts_and_skills.py
```

---

### 4. Enrichissement Zero-Shot par Lots (GLiNER Multi-Secteurs)
Pour extraire les compétences verbatim sans aucune hallucination et détecter le niveau d'études/expérience :
```powershell
python src/pipeline/batch_enrich_jobs.py
```
* **Caractéristiques** : Inférence locale Zero-Shot sur 8 secteurs, classification par spans stricts, 0 token LLM consommé.

---

### 5. Indexation Vectorielle Haute Performance (FastEmbed ONNX C++)
Pour vectoriser et indexer les offres enrichies dans ChromaDB par lots ultra-rapides :
```powershell
python src/pipeline/job_indexer.py
```
* **Performance** : ~500 ms par offre sur CPU (contre 25 à 30 secondes via Ollama HTTP).
* Zéro timeout réseau, synchronisation automatique de l'état `is_indexed = True` dans PostgreSQL.

---

### 6. Tester la Recherche Sémantique Vectorielle
Vous pouvez tester directement la recherche sémantique via le script de test :
```powershell
python tests/test_fastembed_vector_store.py
```

Ou via l'API REST Flask :
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/jobs/search-vector" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"query": "Data Scientist Python Machine Learning PyTorch Bac+5", "n_results": 3}'
```

---

### 7. Audit de Robustesse du Pipeline & Métriques NLP / Vectorielles (Skill Gemini CLI)

Un outil complet de benchmark et d'audit a été développé pour évaluer de bout en bout l'intégrité des données, la joignabilité réelle des annonces et les performances IA :
```powershell
python scripts/audit_pipeline_robustness.py --csv data-1793867529460.csv --output RAPPORT_AUDIT_PIPELINE.md
```

* **Indicateurs mesurés automatiquement** :
  1. **Complétude du Dataset** : Vérification du taux de remplissage de 100% des colonnes et de l'isolation missions vs descriptions sur les 829 offres.
  2. **Joignabilité URLs en direct** : Envoi de requêtes HTTP réelles sur un échantillon représentatif d'annonces (Indeed, LinkedIn, WTTJ, HelloWork) avec mesure de la latence réseau.
  3. **Profilage GLiNER** : Temps d'inférence (ms/offre), comptage réel des tokens DeBERTa pour valider le respect du plafond de 384 tokens (0% de troncature), score de confiance moyen et répartition Hard Skills vs Soft Skills.
  4. **Recherche Vectorielle ChromaDB** : Évaluation du **MRR (Mean Reciprocal Rank)**, de la **Top-1 / Top-3 / Top-5 Accuracy** sectorielle et de la latence cosinus sur des requêtes métiers.
  5. **Score Global de Robustesse** : Note de synthèse sur 100 points enregistrée dans [`RAPPORT_AUDIT_PIPELINE.md`](./RAPPORT_AUDIT_PIPELINE.md).
* **Skill Gemini CLI / Antigravity** : La définition du skill est disponible dans [`.agents/skills/pipeline-auditor/SKILL.md`](./.agents/skills/pipeline-auditor/SKILL.md).

---

## 6. Structure Complète du Code Source

```
Projet_CV/
├── main.py                             # Point d'entrée du serveur Backend Flask (:5000)
├── requirements.txt                     # Dépendances Python (FastEmbed, GLiNER, ChromaDB...)
├── .env.example                         # Modèle de variables d'environnement
├── .gitignore                           # Fichiers exclus du versionnement Git (models/, data/, .env...)
├── README.md                            # Ce guide complet d'installation et de référence
├── RAPPORT_AUDIT_PIPELINE.md            # Rapport d'audit de robustesse et benchmark de performance
│
├── .agents/                             # Configuration des extensions & compétences Gemini CLI / Antigravity
│   └── skills/
│       └── pipeline-auditor/
│           └── SKILL.md                 # Skill d'audit automatisé et d'intégrité du pipeline
│
├── models/                              # Modèles NLP locaux (exclus de Git, visibles dans VS Code)
│   ├── .gitkeep                         # Maintient le dossier dans le dépôt sans les poids
│   ├── fastembed/                       # Modèles ONNX C++ (nomic-embed-text-v1.5)
│   └── huggingface/                     # Poids GLiNER Zero-Shot multi-v2.1
│
├── docs/                                # Documentation technique et rapports d'architecture
│   ├── ARCHITECTURE.md                  # Schémas d'architecture globale et flux de données
│   ├── CANONICAL_VECTORIZATION_SPEC.md  # Spécification du gabarit canonique pour ChromaDB
│   ├── FLASK_BACKEND_SPEC.md            # Spécification de l'API REST Flask
│   ├── GLINER_IMPLEMENTATION_GUIDE.md   # Guide exhaustif de l'extracteur GLiNER Zero-Shot
│   ├── EXPLICATION_PIPELINE_PHASE1.md   # Guide pédagogique complet du pipeline Phase 1
│   ├── EXPLICATION_OPTIMISATION_VECTORISATION.md # Analyse de l'optimisation ChromaDB & CPU
│   ├── RAPPORT_ANALYSE_DESCRIPTION_VS_MISSION.md # Audit des doublons description / mission
│   ├── RAPPORT_STRATEGIE_EXTRACTION_MISSIONS_ET_ANTI_HALLUCINATION.md # Conception cascade 2 niveaux
│   ├── phase0.md                        # Documentation historique Phase 0 (Setup)
│   └── phase1.md                        # Documentation historique Phase 1 (Ingestion)
│
├── scripts/                             # Scripts de maintenance, migration et utilitaires
│   ├── audit_pipeline_robustness.py     # Moteur d'évaluation, test d'URLs en direct & MRR ChromaDB
│   ├── sync_models_local.py             # Synchronisation locale des modèles NLP dans ./models/
│   ├── migrate_split_missions.py        # Migration de découpage 'description' vs 'mission'
│   ├── migrate_contracts_and_skills.py  # Normalisation contrats composites & nettoyage compétences
│   └── test_spacy_split_preview.py      # Prévisualisation visuelle du normaliseur spaCy
│
├── src/
│   ├── config.py                        # Configuration Pydantic Settings & gestion du dossier models/
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py                    # Endpoints REST (/api/jobs/*, /api/health)
│   ├── database/
│   │   ├── db_session.py                # Session & Engine SQLAlchemy (PostgreSQL)
│   │   ├── sql_models.py                # Modèles relationnels (Offre, CVUser, Evaluation)
│   │   ├── vector_store.py              # Intégration FastEmbed ONNX C++ & ChromaDB
│   │   └── export_chroma.py             # Script d'export JSON pour audit qualité
│   ├── parsers/
│   │   ├── gliner_extractor.py          # Extracteur Zero-Shot GLiNER multi-secteurs (Hard & Soft Skills)
│   │   ├── job_enricher.py              # Façade d'enrichissement unifiée & condensation ciblée
│   │   └── docling_parser.py            # [Phase 2] Parseur de CVs PDF (Docling IBM)
│   ├── pipeline/
│   │   ├── deduplication.py             # Hachage MD5 et détection de doublons
│   │   ├── job_normalizer.py            # Normaliseur cascade 2 niveaux (Regex + spaCy NLP)
│   │   ├── job_indexer.py               # Constructeur canonique & indexeur vectoriel par lots
│   │   └── batch_enrich_jobs.py         # Worker batch d'enrichissement GLiNER
│   ├── scrapers/
│   │   ├── jobscraper_connector.py      # Connecteur unifié Welcome to the Jungle (Algolia) & HelloWork (JSON-LD)
│   │   ├── jobspy_scraper.py            # Scraper Indeed & LinkedIn via JobSpy
│   │   ├── daily_scraper.py             # Orchestrateur de collecte multi-sources (WTTJ, HelloWork, Indeed, LinkedIn)
│   │   └── sector_mapping.py            # Ontologie des 8 secteurs et requêtes ciblées
│   └── utils/
│       └── ollama_client.py             # Client HTTP Ollama résilient
│
├── tests/
│   ├── test_fastembed_vector_store.py   # Test unitaire et benchmark similarité cosinus FastEmbed
│   ├── test_gliner_multisector.py       # Benchmark multi-secteurs & anti-hallucination GLiNER
│   └── ...                              # Autres suites de tests unitaires
│
└── data/                                # Données locales (ignorées par Git)
    ├── chromadb/                        # Données persistantes ChromaDB
    └── chroma_dump.json                 # Export JSON d'audit des offres vectorisées
```

---

# Suite : Phase 2 & 3 (Analyse du CV, Recommandation explicable, Orchestration LangGraph)

> Cette partie prolonge le guide Phase 0 / 1 ci-dessus. Les étapes d'installation (sections 2 à 4) restent identiques : la base `projet_cv_db`, la collection ChromaDB `offres` et les offres enrichies par GLiNER doivent exister avant de lancer les commandes ci-dessous. Le code de la Phase 2 & 3 se trouve sur la branche qui porte ce README : à l'étape 1 de la section 3, clonez cette branche (`git clone -b <nom_de_la_branche> <URL>`) et non `phase1_scrappe_offre` si elles diffèrent.

## 7. Architecture de la Recommandation (Phase 2 & 3)

Le CV du candidat (PDF ou DOCX) traverse un graphe **LangGraph** (`src/agents/recommend_graph.py`) dont chaque nœud encapsule un module existant :

```mermaid
flowchart LR
    CV["CV (PDF / DOCX)"] --> P["parse\nDocling → Markdown"]
    P --> E["extract\nProfil : LLM Ollama + règles regex"]
    E --> R["retrieve\nRecherche hybride\nChromaDB dense + BM25 (RRF)"]
    R -->|moins de 5 résultats| W["widen\nÉlargit le rappel (top 400)"]
    W --> RR
    R -->|assez de résultats| RR["rerank\nCross-encoder bge-reranker-v2-m3"]
    RR --> X["explain\nFaits calculés par le code,\nphrase rédigée par le LLM"]
    X --> V["validate\nRetire les compétences inventées"]
    V --> OUT["Offres triées par final_score\n+ sauvegarde PostgreSQL (evaluations)"]
```

| Nœud | Rôle | Module |
| :--- | :--- | :--- |
| `parse` | Conversion PDF/DOCX en Markdown, OCR en secours | `src/parsers/docling_parser.py` |
| `extract` | Profil structuré (compétences, diplôme, expérience, rôle visé). Les valeurs doivent apparaître mot pour mot dans le CV | `src/parsers/profile_extractor.py` |
| `retrieve` | Fusion RRF (k=60, α=0.65) entre la recherche dense (ChromaDB) et BM25, puis filtres (sources, contrats, régions, exclusion de l'alternance, regroupement des doublons) | `src/retrieval/hybrid_retriever.py`, `offer_filters.py` |
| `widen` | Une seule boucle : si moins de 5 offres restent après filtrage, relance avec un rappel élargi | `src/agents/recommend_graph.py` |
| `rerank` | Réordonne le pool de candidats avec un cross-encoder | `src/retrieval/reranker.py` |
| `explain` | Le code calcule compétences communes / manquantes, écarts de diplôme et d'expérience ; le LLM ne fait que la rédaction (texte de repli si le LLM échoue) | `src/retrieval/explainer.py` |
| `validate` | Anti-hallucination : une compétence citée dans l'explication mais absente du CV, de l'offre et du vocabulaire des candidats est retirée, avec une nouvelle tentative | `src/agents/recommend_graph.py` |

Le graphe est branché sur l'API ; l'ancien pipeline linéaire (`RecommendationPipeline` dans `src/retrieval/recommender.py`) reste disponible comme solution de repli (`RECOMMEND_USE_GRAPH=false`).

### Score affiché (`final_score`, sur 100)

`src/retrieval/scoring.py` : `sigmoïde(logit du reranker / 3)` multiplié par des pénalités, puis mis sur 100.

| Écart constaté | Pénalité maximale |
| :--- | :---: |
| Compétences manquantes | 15 % |
| Expérience insuffisante | 40 % |
| Diplôme inférieur (10 % par niveau) | 30 % |

Une valeur inconnue (offre sans diplôme ou sans expérience indiqués) n'est jamais pénalisée. Les résultats sont triés par `final_score` décroissant. Les constantes sont heuristiques : elles seront à ajuster sur un jeu de CV annotés (voir section 12).

### Comparaison de compétences (`src/utils/skill_text.py`)

* Alias reconnus comme équivalents : JS / JavaScript, Postgres / PostgreSQL, sklearn / scikit-learn, ML / Machine Learning, k8s / Kubernetes, PowerBI / Power BI...
* Comparaison insensible à la casse et aux accents, doublons supprimés.
* Les qualités comportementales (rigueur, aisance relationnelle...) ne sont pas listées parmi les compétences « manquantes ».

## 8. Lancer la Recommandation

### Avant de commencer : liste de contrôle

1. **PostgreSQL** démarré, `.env` créé (étape 5), `python src/database/init_db.py` exécuté (section 4).
2. **Ollama** démarré, avec le modèle de `LLM_EXTRACTION_MODEL` (`ollama list` doit le montrer ; sinon `ollama pull llama3.2:1b`).
3. **Une base d'offres enrichie et indexée.** Une installation neuve est vide : sans offres, aucune recommandation n'est possible. Lancez une collecte (section 5, étape 2, avec `auto_enrich` à `true`) et vérifiez que `total_vectors` de `http://127.0.0.1:5000/api/health` n'est pas à 0.
4. **Connexion Internet au premier lancement** : Docling et le reranker `BAAI/bge-reranker-v2-m3` (environ 2 Go) se téléchargent automatiquement lors du premier préchauffage ou de la première analyse.
5. **Patience au démarrage** : avec `PRELOAD_MODELS=true`, le serveur charge ses modèles pendant environ une minute (plus longue au tout premier lancement à cause des téléchargements). Pendant ce temps, `/api/health` et la première analyse répondent lentement.

Version de Python : 3.11 est la version visée ; la chaîne complète a aussi été essayée en 3.12.

### Via l'interface Streamlit

```powershell
# Terminal 1 : le serveur Flask
python main.py

# Terminal 2 : l'interface
cd src/ui
streamlit run app_streamlit.py
```

L'interface appelle l'API sur `http://127.0.0.1:5000/api` (modifiable avec la variable d'environnement `JOBMATCH_API_URL`). Trois pages : **Recommandations** (dépôt du CV, filtres, barre de progression réelle), **Offres**, **Mise à jour** (collecte et enrichissement).

### Via l'API REST

| Route | Rôle |
| :--- | :--- |
| `POST /api/recommend` | Analyse d'un CV (formulaire multipart, champ `cv`) |
| `GET /api/recommend/jobs/<job_id>` | Suivi d'une analyse asynchrone |
| `GET /api/candidates/<cv_id>/recommendations` | Relecture des recommandations déjà enregistrées |
| `GET /api/filters` | Valeurs disponibles pour les filtres (sources, régions, contrats) |

Paramètres de `POST /api/recommend` : `cv` (obligatoire), `top_k`, `sources`, `regions`, `desired_contract_types` (champs répétables ; valeurs de `GET /api/filters`, un contrat inconnu donne une erreur 400), `save_cv_text` (`true` pour conserver le texte du CV en base), `async`.

Mode synchrone (la réponse arrive à la fin, plusieurs minutes sur CPU) :
```powershell
curl.exe -X POST http://127.0.0.1:5000/api/recommend -F "cv=@mon_cv.pdf" -F "desired_contract_types=CDI" -F "top_k=5"
```

Mode asynchrone avec progression (réponse immédiate `202` + `job_id`) :
```powershell
curl.exe -X POST http://127.0.0.1:5000/api/recommend -F "cv=@mon_cv.pdf" -F "async=true"
curl.exe http://127.0.0.1:5000/api/recommend/jobs/<job_id>
```
Le suivi renvoie `status` (`queued`, `running`, `done`, `error`), `label` (étape en cours), `progress` (0 à 1), puis `result` ou `error`. Les analyses sont conservées en mémoire (1 h, 50 maximum, un seul traitement à la fois) : elles sont perdues si le serveur redémarre.

### En ligne de commande (sans serveur)

```powershell
python src/agents/recommend_graph.py mon_cv.pdf CDI,Stage   # graphe complet
python src/retrieval/reranker.py mon_cv.pdf                 # retrieval + rerank seuls
```

## 9. Réglages ajoutés (`src/config.py`, surchargeables dans `.env`)

| Variable | Défaut | Effet |
| :--- | :---: | :--- |
| `RECOMMEND_USE_GRAPH` | `true` | `false` : utilise le pipeline linéaire d'origine |
| `RERANK_POOL` | `20` | Nombre de candidats passés au cross-encoder (la valeur de 30 initiale a été réduite pour la latence, sans validation chiffrée) |
| `PROFILE_CACHE_ENABLED` | `true` | Un même CV n'est analysé qu'une fois (cache disque dans `data/processed/profiles/`) |
| `PRELOAD_MODELS` | `true` | Charge Docling, le reranker, l'index BM25 et le LLM au démarrage du serveur |
| `EMBEDDING_USE_PREFIXES` | `true` | Préfixes `search_document:` / `search_query:` de nomic-embed-text |
| `LLM_EXTRACTION_MODEL` | `llama3.2:1b` | Modèle Ollama pour l'extraction du profil et les explications |

> Le fichier `.env.example` (étape 5) contient les clés obligatoires et ces réglages facultatifs en commentaire : `Copy-Item .env.example .env`, puis remplacez le mot de passe PostgreSQL.

## 10. Performances mesurées (CPU, LLM local, un CV synthétique)

| Scénario | Durée |
| :--- | :---: |
| Préchauffage au démarrage du serveur (une fois) | ≈ 60 s |
| Première analyse via l'API asynchrone | ≈ 172 s |
| Même CV analysé une seconde fois (profil en cache) | ≈ 110 s |
| Graphe synchrone, modèles chargés | ≈ 350 s |

Ces chiffres dépendent fortement de la machine ; la majeure partie du temps est celle du LLM local.

## 11. Correctifs de qualité apportés aux données de la Phase 1

* **Hash de déduplication** (`src/pipeline/deduplication.py`) : calculé sur entreprise + poste + lieu, avec en plus la source et 200 caractères de la description lorsqu'elle est fournie. La date n'entre plus dans le hash. Les anciens identifiants restent reconnus pour une même source.
* **Compétences tronquées** (« Sciki » au lieu de « Scikit-learn ») : le texte condensé envoyé à GLiNER était coupé au milieu d'un mot. `cut_at_word` (`src/parsers/job_enricher.py`) coupe désormais sur une limite de mot. Sept offres déjà en base ont été ré-enrichies et réindexées ; les compétences tronquées ont été retirées, non reconstruites.
* **Diplôme et expérience** (`src/parsers/gliner_extractor.py`) : « BUT » reconnu en majuscules seulement, « master 1 » géré, intitulé du poste exclu de la détection du diplôme.

## 12. Tests, limites connues et travail restant

```powershell
python -m pytest tests/test_recommend_graph.py tests/test_recommend_api.py tests/test_recommender.py tests/test_scoring.py tests/test_skill_text.py tests/test_profile_cache.py tests/test_deduplication.py tests/test_explainer.py tests/test_hybrid_retriever.py tests/test_reranker.py tests/test_profile_extractor.py tests/test_docling_parser.py tests/test_offer_filters.py tests/test_job_filters.py tests/test_nomic_prefixes.py tests/test_prompt_strategies.py tests/test_daily_scraper_regions.py
```
Ces dix-sept fichiers passent (283 tests, environ 20 s). Les autres fichiers de `tests/` (scrapers, base de données, indexation) demandent des services externes ou la base PostgreSQL.

**Limites connues**

* Un seul CV synthétique a été essayé de bout en bout, aucun jeu de CV réels annotés n'existe encore : les constantes du score et `RERANK_POOL` ne sont pas validées par des métriques.
* Quelques expressions longues qui ne sont pas des compétences (par ex. « frameworks Data Science réutilisables ») passent encore le filtre.
* Les explications générées par `llama3.2:1b` restent de qualité moyenne.
* Les tâches asynchrones sont perdues au redémarrage du serveur.
* L'interface Streamlit a été vérifiée syntaxiquement mais pas lancée dans un navigateur.

**Reste à faire**

1. Constituer un jeu de CV annotés, mesurer (MRR, nDCG, précision@k) et calibrer `final_score` par régression logistique.
2. Comparer les variantes (avec/sans reranker, `RERANK_POOL`, modèle LLM) dans une ablation.
3. Mettre à jour `docs/ARCHITECTURE.md` et `docs/FLASK_BACKEND_SPEC.md` pour la Phase 2 & 3.

## 13. Fichiers ajoutés ou étendus par la Phase 2 & 3

```
src/
├── agents/
│   └── recommend_graph.py      # Graphe LangGraph (parse → extract → retrieve → widen → rerank → explain → validate)
├── api/
│   ├── recommend_routes.py     # POST /api/recommend (sync / async), suivi des tâches, relecture des recommandations
│   └── recommend_jobs.py       # File des analyses asynchrones (JobStore, progression par étape)
├── parsers/
│   ├── docling_parser.py       # CV PDF/DOCX → Markdown (Docling, OCR en secours)
│   ├── profile_extractor.py    # Profil candidat (LLM + règles, garde-fous « mot pour mot »)
│   └── profile_cache.py        # Cache disque des profils
├── retrieval/
│   ├── hybrid_retriever.py     # Dense (ChromaDB) + BM25, fusion RRF
│   ├── offer_filters.py        # Filtres sources / contrats / régions, alternance, doublons
│   ├── reranker.py             # Cross-encoder bge-reranker-v2-m3
│   ├── explainer.py            # Comparaison des compétences et explication
│   ├── scoring.py              # Calibration du final_score
│   └── recommender.py          # Pipeline linéaire de repli + préchauffage
├── utils/
│   ├── job_filters.py          # Filtres partagés
│   └── skill_text.py           # Alias, soft skills, doublons, accents
└── ui/
    ├── app_streamlit.py        # Point d'entrée Streamlit
    ├── api_client.py           # Client HTTP de l'API
    ├── components.py           # Composants (barre de progression)
    └── app_pages/              # recommandations.py, offres.py, mise_a_jour.py
```

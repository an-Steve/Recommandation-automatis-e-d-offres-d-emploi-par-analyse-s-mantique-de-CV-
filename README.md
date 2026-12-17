<div align="center">

# Recommandation Automatisée d'Offres d'Emploi par Analyse Sémantique de CV

**Projet Master 2 Intelligence Artificielle — Université Paris 8**

[![Site Web](https://img.shields.io/badge/Démo%20en%20ligne-Accéder%20au%20site%20web-2ea44f?style=for-the-badge&logo=googlechrome&logoColor=white)](https://cv-reco.spaincentral.cloudapp.azure.com/)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose%20v2-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![React](https://img.shields.io/badge/Frontend-React%20%2B%20Nginx-61DAFB?style=for-the-badge&logo=react&logoColor=black)](./frontend)

</div>

### Membres du projet

| Équipe Master 2 IA — Université Paris 8 |
| :---: |
| **ANTON NELCON Steve** &nbsp;•&nbsp; **LIMACHE Adrien** &nbsp;•&nbsp; **MOULAI HACENE Rania** &nbsp;•&nbsp; **ZAID Ibtissam** &nbsp;•&nbsp; **ZHENG Caroline** |

---

### Sommaire

1. [Présentation du projet](#présentation-du-projet)
2. [Aperçu du Site Web (`JobMatch`)](#aperçu-du-site-web-jobmatch)
3. [Validation & Résultats du Matching](#validation--résultats-du-matching)
4. [Déploiement sur Azure (Production)](#déploiement-sur-azure-production)
5. [Tableau des Outils Utilisés](#tableau-des-outils-utilisés)
6. [Architecture Globale (`main`)](#1-architecture-globale-main)
7. [Prérequis Système Obligatoires](#2-prérequis-système-obligatoires)
8. [Installation & Lancement (WSL2 / Ubuntu)](#3-installation--lancement-wsl2--ubuntu)
9. [Commandes de Scraping](#4-commandes-de-scraping-scriptsscrape_all_sectorspy)
10. [Commandes Quotidiennes & Dépannage](#5-commandes-quotidiennes--dépannage)
11. [Principaux Endpoints API](#6-principaux-endpoints-api)
12. [Benchmarks & Documentation Technique](#7-benchmarks--documentation-technique)
13. [Structure du Projet (`main`)](#8-structure-du-projet-main)
14. [Organisation du Projet & Schéma Conceptuel](#9-organisation-du-projet--schéma-conceptuel)
15. [Aperçu de l'application — Version Streamlit](#10-aperçu-de-lapplication--version-streamlit)
16. [Graphiques](#graphiques)
17. [Contact & Liens Utiles](#contact--liens-utiles)

---

## Présentation du projet

La recherche d'emploi peut rapidement devenir un processus long et fastidieux. Les candidats doivent parcourir de nombreuses plateformes de recrutement, consulter des dizaines d'annonces et comparer manuellement les compétences recherchées avec leur propre profil. Cette démarche ne garantit pas toujours de trouver des offres réellement adaptées à leur parcours, leurs expériences et leurs compétences.

Face à cette problématique, nous avons développé une **application intelligente de recommandation automatisée d'offres d'emploi**, basée sur l'analyse sémantique des CV.

L'objectif du projet est de **simplifier et d'automatiser la recherche d'emploi** en proposant une solution capable d'analyser un CV au format PDF, d'en extraire les informations pertinentes et de les confronter à un ensemble d'offres collectées sur plusieurs plateformes de recrutement.

Grâce à des techniques de traitement automatique du langage naturel (NLP), de recherche hybride et de reranking, l'application identifie, évalue et classe les offres selon leur pertinence par rapport au profil du candidat.

La solution propose également une explication des recommandations et la génération de lettres de motivation personnalisées.

**L'ambition est de transformer une recherche d'emploi traditionnellement manuelle en un processus automatisé, intelligent, explicable et adapté à chaque candidat.**

> **ACCÈS AU SITE WEB :** [https://cv-reco.spaincentral.cloudapp.azure.com/](https://cv-reco.spaincentral.cloudapp.azure.com/)
> — accès protégé par un mot de passe (données personnelles), communiqué sur demande à l'équipe.

---

## Aperçu du Site Web (`JobMatch`)

L'interface web déployée sur Azure (**React + Nginx**) propose trois espaces principaux accessibles depuis la barre de navigation : **Recommandations**, **Offres** et **Mise à jour**.

<table>
  <tr valign="top">
    <td align="center" width="33%">
      <h4>1. Recommandations</h4>
      <a href="https://cv-reco.spaincentral.cloudapp.azure.com/">
        <img src="./docs/images/site_accueil.png" alt="Onglet Recommandations - Dépôt de CV" width="100%" />
      </a>
      <p align="justify">Dépôt de CV (PDF/DOCX), filtres par contrat, lieu, sites et nombre d'offres.</p>
    </td>
    <td align="center" width="33%">
      <h4>2. Offres</h4>
      <a href="https://cv-reco.spaincentral.cloudapp.azure.com/">
        <img src="./docs/images/site_offres.png" alt="Onglet Offres - Base de 1 284 offres" width="100%" />
      </a>
      <p align="justify">Exploration des 1 284 offres indexées avec filtres domaine, lieu, contrat et recherche sémantique.</p>
    </td>
    <td align="center" width="33%">
      <h4>3. Mise à jour</h4>
      <a href="https://cv-reco.spaincentral.cloudapp.azure.com/">
        <img src="./docs/images/site_mise_a_jour.png" alt="Onglet Mise à jour - Collecte multi-sources" width="100%" />
      </a>
      <p align="justify">Lancement de la collecte multi-sources à la demande par secteur, source et lieu.</p>
    </td>
  </tr>
</table>

### Parcours utilisateur sur le site

```mermaid
flowchart LR
    A["1. Dépôt du CV\n(PDF ou DOCX)"] --> B["2. Filtres\n(Contrats, Lieu, Sites, Top-K)"]
    B --> C["3. Analyse sémantique\n(Docling + GLiNER + Hybride + Reranker)"]
    C --> D["4. Offres recommandées\n(Score calibré & Explicabilité)"]
    D --> E["5. Lettre de motivation\n(Génération personnalisée)"]

    subgraph NAV["Navigation JobMatch"]
        T1["Recommandations\n(Analyse CV & Matching)"]
        T2["Offres\n(Exploration du corpus)"]
        T3["Mise à jour\n(Collecte multi-sources)"]
    end
```

---

## Validation & Résultats du Matching

Pour vérifier que le moteur atteint bien son objectif (classer en tête les offres réellement adaptées au profil du candidat et rétrograder les offres hors-cible comme les postes *Senior* pour un profil junior/confirmé), le pipeline a été évalué sur un profil type (**Data Scientist / Ingénieur IA — Bac+5 — 2 ans d'expérience**) dans [`notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb`](./notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb).

| Version du Moteur | `nDCG@5` | `MRR` (Top Match) | Rang de l'offre *Senior* (profil 2 ans XP) |
| :--- | :---: | :---: | :---: |
| **v1 (Avant)** — `RRF 40% + TinyBERT EN` | `0.7103` | `0.5000` | **#1** *(faux positif)* |
| **v2 (Après)** — `BGE-Reranker-v2-m3 + IDF + Séniorité` | **`1.0000`** | **`1.0000`** | **#5** *(correctement rétrogradée)* |

> **Portée de ce résultat.** Il porte sur **un seul profil** et une poignée d'offres annotées à la main : il montre
> que la correction de séniorité fonctionne sur le cas qui l'a motivée, pas que le système est parfait.
> Le protocole d'évaluation complet (10 à 20 CV annotés à l'aveugle, ablation dense / BM25 / hybride / reranker /
> score final) est fourni dans [`evaluation/`](./evaluation/README.md) avec `scripts/evaluate_ranking.py`.

---

## Déploiement sur Azure (Production)

> Guide pas à pas (local et Azure) : [docs/DEPLOIEMENT_AZURE.md](docs/DEPLOIEMENT_AZURE.md)

L'application est déployée sur **Microsoft Azure** (région `spaincentral`), accès protégé par mot de passe, via la stack Docker Compose (`Frontend React + Nginx` + `Backend Flask/Gunicorn` + `PostgreSQL 16` + `ChromaDB`).

- **URL du site web :** [https://cv-reco.spaincentral.cloudapp.azure.com/](https://cv-reco.spaincentral.cloudapp.azure.com/)
- **Endpoint de santé en direct :** [https://cv-reco.spaincentral.cloudapp.azure.com/api/health](https://cv-reco.spaincentral.cloudapp.azure.com/api/health)

### Se connecter au site en ligne

| Élément | Valeur |
| :--- | :--- |
| **Adresse** | [https://cv-reco.spaincentral.cloudapp.azure.com/](https://cv-reco.spaincentral.cloudapp.azure.com/) |
| **Nom d'utilisateur** | `cvreco` |
| **Mot de passe** | communiqué en privé par l'équipe (jamais publié dans ce dépôt) |
| **Jeton d'administration** | communiqué en privé : seulement pour l'onglet *Mise à jour* (collecte des offres) |

Le navigateur demande l'identifiant et le mot de passe à la première visite (protection Caddy, en HTTPS).
Le mot de passe et le jeton sont rangés dans le fichier `.env` de la VM, qui n'est pas versionné : le serveur
ne garde du mot de passe que son empreinte (bcrypt). Un membre de l'équipe ayant la clé SSH de la VM peut lire le
jeton avec `ssh -i <clé> azureuser@cv-reco.spaincentral.cloudapp.azure.com "grep ^ADMIN_TOKEN= ~/projet_cv/.env"`.

### Utiliser le site

1. **Recommandations** : déposer un CV (PDF ou DOCX, 10 Mo maximum), choisir les filtres (contrat, lieu, sites,
   nombre d'offres) puis lancer l'analyse. Compter 1 à 3 minutes sur la VM : la page affiche l'avancement.
2. Dans les résultats, chaque offre a un score et une explication ; le bouton **Rédiger une lettre** génère une
   lettre de motivation adaptée à l'offre (environ 1 à 2 minutes), modifiable puis téléchargeable en PDF.
3. **Offres** : parcourir et filtrer toutes les offres collectées.
4. **Mise à jour** : lancer une nouvelle collecte d'offres. Le site demande alors le jeton d'administration
   (gardé seulement jusqu'à la fermeture de l'onglet).
5. Le CV et les résultats sont effacés automatiquement après 30 jours ; le bouton **Supprimer mes données** les
   efface tout de suite.

### État vérifié de l'instance Azure (`/api/health`, 17 décembre 2026)

| Composant | Configuration / État mesuré |
| :--- | :--- |
| **Statut global** | `ok` (`environment: docker`) |
| **Profil matériel auto-détecté** | `cpu_low` — 2 vCPU (`x86_64`), `7,7 Go` RAM, sans GPU (`HardwareProfiler`) |
| **Moteurs IA actifs** | `FastEmbed ONNX CPU` (`nomic-ai/nomic-embed-text-v1.5`, 768d) + `Qwen/Qwen2.5-0.5B-Instruct` (lettres) ; Ollama non utilisé sur la VM |
| **PostgreSQL & ChromaDB** | **235 offres** en base SQL (secteur `it_data`), dont **111 vecteurs** indexés dans ChromaDB |
| **Sources en production** | `Welcome to the Jungle` (88) • `Indeed` (78) • `HelloWork` (66) • `LinkedIn` (3) |

> Pour un visiteur, `/api/health` ne renvoie que l'état de la base et des offres : le profil matériel, les modèles
> et les adresses internes ne s'affichent qu'avec l'en-tête `X-Admin-Token` (voir [docs/SECURITE.md](docs/SECURITE.md)).

---

## Tableau des Outils Utilisés

| Catégorie | Outil / Technologie | Rôle dans le projet |
| :--- | :--- | :--- |
| **Frontend** | **React** + **Nginx** | Interface web (`JobMatch`) servie sur `:8080` avec proxy `/api` |
| **Backend & API** | **Python 3.11**, **Flask**, **Gunicorn**, **Pydantic** | API REST (`/api/recommend`, `/api/jobs/*`, `/api/health`) et configuration |
| **Orchestration IA** | **LangGraph** | Graphe d'exécution du pipeline de recommandation (`recommend_graph.py`) |
| **Parsing de CV** | **Docling (IBM Layout)** | Extraction structurée du texte des CV PDF / DOCX (CPU & CUDA) |
| **NLP & Extraction NER** | **GLiNER (`gliner_multi-v2.1`)**, **spaCy (`fr_core_news_sm`)** | Extraction Zero-Shot des compétences (8 secteurs) et normalisation syntaxique |
| **Embeddings & Recherche** | **FastEmbed ONNX (`nomic-embed-text-v1.5`)**, **BM25Okapi** | Vectorisation 768d et recherche hybride dense + lexicale (RRF 50/50) |
| **Reranking** | **BAAI/bge-reranker-v2-m3** (GPU) / **FlashRank** (CPU) | Réordonnancement sémantique multilingue FR/EN des offres candidates |
| **Génération & Explicabilité** | **Qwen2.5-0.5B-Instruct** *(Transformers in-process)* | Explications des recommandations et génération de lettres de motivation |
| **Stockage & Bases** | **PostgreSQL 16** (**SQLAlchemy 2.0**), **ChromaDB** | Stockage relationnel (`offres`, métadonnées) et base vectorielle (Cosinus) |
| **Collecte (Scraping)** | **JobSpy** (Indeed, LinkedIn), **API Algolia** (WTTJ), **JSON-LD** (HelloWork) | Collecte multi-sources automatisée sur 8 secteurs avec Circuit Breaker anti-429 |
| **Infra & Déploiement** | **Docker**, **Docker Compose v2**, **CUDA 12.4**, **Microsoft Azure** | Conteneurisation CPU/GPU auto-adaptative et hébergement en production |

---

## 1. Architecture Globale (`main`)

```mermaid
flowchart TD
    subgraph UI["Frontend Web (React + Nginx :8080)"]
        WEB["Upload CV PDF, Filtres, Top Offres Explicables & Lettres de Motivation"]
    end

    subgraph SCRAPE["Collecte Multi-Sources & 8 Secteurs (scripts/scrape_all_sectors.py)"]
        WTTJ["Welcome to the Jungle (Algolia)"]
        HW["HelloWork (JSON-LD)"]
        IND["Indeed (JobSpy)"]
        LNK["LinkedIn (JobSpy + Circuit Breaker anti-429)"]
    end

    subgraph BACKEND["Backend Flask + Gunicorn (:5001 -> :5000)"]
        HWPROF["HardwareProfiler (6 profils auto CPU/MPS/CUDA) & GPUModelManager (Verrou VRAM + Swapping + Anti-OOM)"]

        subgraph INGEST["Pipeline d'Ingestion"]
            NORM["Déduplication MD5 + Normalisation Regex/spaCy (fr_core_news_sm)"]
            GLIN_J["Enrichissement GLiNER (gliner_multi-v2.1, CUDA FP16 ou ONNX CPU)"]
        end

        subgraph GRAPH["Pipeline de Recommandation LangGraph (src/agents/recommend_graph.py)"]
            DOC["1. Parsing CV PDF (Docling IBM Layout, CUDA/CPU)"]
            PROF["2. Extraction Profil CV (GLiNER chunké, cache disque facultatif)"]
            RET["3. Recherche Hybride (ChromaDB FastEmbed + BM25Okapi, RRF 50/50)"]
            RER["4. Reranker Auto-Adaptatif (BGE-Reranker-v2-m3 GPU / FlashRank CPU)"]
            SCR["5. Scoring Calibré & Sélection Top-K (scoring.py : T=1.4, Compétences, XP, Diplôme)"]
            EXP["6. Explicabilité & Lettres (Qwen2.5-0.5B-Instruct in-process Transformers)"]
        end
    end

    subgraph STORAGE["Socle de Données Persistant (Volumes Docker)"]
        PG[("PostgreSQL 16 (projet_cv_db)\noffres, users, evaluations, lettres_motivation")]
        CHROMA[("ChromaDB (collection 'offres', Cosinus)\nFastEmbed nomic-embed-text-v1.5 (768d)")]
    end

    WEB <-->|"/api/*"| GRAPH
    SCRAPE --> NORM --> GLIN_J --> PG
    GLIN_J --> CHROMA
    PG <--> RET
    CHROMA <--> RET
    DOC --> PROF --> RET --> RER --> SCR --> EXP
```

### Points clés de l'architecture
- **Auto-adaptatif CPU / GPU (`src/utils/hardware_profiler.py` & `gpu_manager.py`)** :
  - Sur **GPU NVIDIA (ex. RTX 4060 8 Go)** : active automatiquement CUDA 12.4, `GLiNER` FP16, `Docling` CUDA, **`BAAI/bge-reranker-v2-m3`** (BF16/FP16 multilingue FR/EN, pool de 60 offres), et swapping RAM ↔ VRAM thread-safe avec fallback anti-OOM.
  - Sur **CPU / Mac** : bascule automatiquement sur `docker-compose.yml` (ONNX CPU + `FlashRank` TinyBERT/MiniLM, pool de 20 offres).
- **Zéro serveur LLM externe** : tout tourne in-process (`FastEmbed`, `GLiNER`, `Docling`, `CrossEncoder`, `Qwen2.5-0.5B-Instruct`).
- **Scraping multi-mots-clés scalable** : les 8 secteurs utilisent automatiquement leurs `jobspy_keywords` métier (`src/scrapers/sector_mapping.py`) ; LinkedIn est isolé derrière un **Circuit Breaker anti-429** (cooldown 20 min, plafond 5 offres, jitter aléatoire).

---

## 2. Prérequis Système Obligatoires

| Outil | Version requise | Rôle |
| :--- | :--- | :--- |
| **Docker & Docker Compose** | **v2+ (Obligatoire)** | Exécution complète de la stack (PostgreSQL 16, Backend Flask CPU/CUDA, Frontend React/Nginx). |
| **Ubuntu / WSL2** | **Ubuntu 22.04 / 24.04** | Environnement recommandé (sur Windows 11 : cloner dans le filesystem Linux WSL2 `~/projet_cv`, jamais dans `/mnt/c`). |
| **Git** | **2.x+** | Gestion de versions. |
| **NVIDIA Container Toolkit** *(Optionnel)* | Dernière version | Uniquement si vous avez un GPU NVIDIA (pilote NVIDIA Windows à jour + `nvidia-container-toolkit` dans WSL2/Ubuntu). |

> **Conseil WSL2 (Windows) sur PC 8 Go de RAM** : créez `C:\Users\<vous>\.wslconfig` pour éviter tout freeze mémoire lors des gros scrapings :
> ```ini
> [wsl2]
> memory=5GB
> swap=12GB
> processors=8
>
> [experimental]
> autoMemoryReclaim=gradual
> ```

---

## 3. Installation & Lancement (WSL2 / Ubuntu)

### Étape 1 : Cloner `main` et configurer `.env`
```bash
git clone https://github.com/an-Steve/Recommandation-automatis-e-d-offres-d-emploi-par-analyse-s-mantique-de-CV-.git projet_cv
cd projet_cv

cp .env.example .env && chmod 600 .env
# Mot de passe PostgreSQL aléatoire, propre à votre machine (lettres et chiffres uniquement)
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
# Dossier des modèles appartenant à l'utilisateur du conteneur (uid 1000), sans chmod 777
mkdir -p models && sudo chown -R 1000:1000 models
```

### Étape 2 : Construire et démarrer le projet (1 seule commande)
```bash
# Détecte automatiquement GPU NVIDIA CUDA (docker-compose.gpu.yml) ou démarre en CPU (docker-compose.yml)
./scripts/start.sh --build
```

| Service | Adresse locale | Description |
| :--- | :--- | :--- |
| **Interface Web** | `http://localhost:8080` | Application React servie par Nginx (proxy `/api`) |
| **API Backend & Santé** | `http://localhost:5001/api/health` | État PostgreSQL, ChromaDB, profil matériel détecté et VRAM en direct |
| **PostgreSQL 16** | `localhost:5433` | Base `projet_cv_db` (user `cv_app`) |

### Étape 3 : Initialiser PostgreSQL & ChromaDB
```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml exec -T backend python src/database/init_db.py
```
*(En mode CPU seul, omettez `-f docker-compose.gpu.yml`.)*

---

## 4. Commandes de Scraping (`scripts/scrape_all_sectors.py`)

L'orchestrateur CLI `scripts/scrape_all_sectors.py` découpe la collecte par `(secteur, source)` sur les **8 secteurs** (`it_data`, `sante_medical`, `btp_construction`, `commerce_marketing`, `finance_gestion`, `industrie_ingenierie`, `rh_juridique`, `general_autre`), avec barre de progression `rich`, tableau récapitulatif et **LinkedIn dissocié en Passe 2 protégée** :

```bash
# 1. Collecte complète équilibrée (~1 200 offres sur les 8 secteurs, puis LinkedIn protégé)
python3 scripts/scrape_all_sectors.py --limit-per-source 50

# 2. Collecte rapide d'un secteur ciblé (sans LinkedIn)
python3 scripts/scrape_all_sectors.py --sectors it_data --limit-per-source 40 --no-linkedin

# 3. Gros volume (~3 500–4 000 offres) sans charger les modèles pendant la collecte, puis enrichissement + indexation batch :
python3 scripts/scrape_all_sectors.py --limit-per-source 180 --no-enrich --no-linkedin
docker compose -f docker-compose.yml -f docker-compose.gpu.yml exec -T backend python src/pipeline/batch_enrich_jobs.py
docker compose -f docker-compose.yml -f docker-compose.gpu.yml exec -T backend python src/pipeline/job_indexer.py
docker compose -f docker-compose.yml -f docker-compose.gpu.yml restart backend   # recharge l'index BM25 en mémoire

# 4. Collecte LinkedIn seule (plafond 5 offres/secteur + pause 2 min entre secteurs + arrêt auto sur HTTP 429)
python3 scripts/scrape_all_sectors.py --linkedin-only --linkedin-limit 5 --linkedin-delay 120
```

---

## 5. Commandes Quotidiennes & Dépannage

```bash
# Démarrer sans rebuild
./scripts/start.sh

# Forcer le mode CPU même sur une machine avec GPU NVIDIA
FORCE_CPU=1 ./scripts/start.sh

# Vérifier la santé globale, le nombre d'offres SQL/ChromaDB et la VRAM
curl -s http://localhost:5001/api/health | python3 -m json.tool

# Suivre les logs du backend en direct
docker compose -f docker-compose.yml -f docker-compose.gpu.yml logs -f backend

# En cas de 502 Bad Gateway sur :8080 après un rebuild du backend (cache DNS Nginx)
docker compose -f docker-compose.yml -f docker-compose.gpu.yml restart frontend

# Arrêter les conteneurs (conserve PostgreSQL et ChromaDB)
docker compose -f docker-compose.yml -f docker-compose.gpu.yml down

# Réinitialiser complètement les volumes (PostgreSQL + ChromaDB)
docker compose -f docker-compose.yml -f docker-compose.gpu.yml down -v
```

---

## 6. Principaux Endpoints API

| Méthode | Endpoint | Rôle |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Santé PostgreSQL, ChromaDB, profil matériel (`tier`, `device`, `vram`) |
| `GET` | `/api/filters` | Contrats, régions et sources disponibles pour le frontend |
| `POST` | `/api/recommend` | Upload CV PDF (`cv`) → profil extrait + Top-K offres scorées et expliquées (sync ou `async=true`) |
| `GET` | `/api/recommend/jobs/<job_id>` | Suivi temps réel et résultat d'une analyse asynchrone |
| `POST` | `/api/candidates/upload` | Dépôt d'un CV (pour la lettre de motivation) |
| `POST` | `/api/cover-letters/generate` | Génération d'une lettre de motivation ciblée via `Qwen2.5` local |
| `GET` | `/api/jobs` · `/api/jobs/<id>` | Liste filtrée et détail des offres |
| `POST` | `/api/jobs/search-vector` | Recherche sémantique directe dans ChromaDB |
| `POST` | `/api/jobs/scrape-daily` | 🔒 Scraping multi-sources / multi-secteurs |
| `POST` | `/api/jobs/reindex` · `/api/jobs/enrich-pending` · `/api/jobs/enrich/<id>` | 🔒 Ré-indexation et enrichissement |
| — | `/api/candidates` · `/api/match/*` · `/api/cv/parse` · `/api/auth/*` · `/api/cover-letters/<numéro>` | 🔒 Ancien moteur et comptes (non utilisés par l'interface actuelle) |

🔒 Routes d'administration : en-tête `X-Admin-Token` égal à `ADMIN_TOKEN` (fichier `.env`). Sans `ADMIN_TOKEN`,
elles ne sont ouvertes qu'en développement (`APP_ENV=development`). Dans l'interface, l'onglet *Mise à jour*
demande le jeton au premier refus. Détails : [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md#3-api-flask).

---

## 7. Benchmarks & Documentation Technique

- **Architecture de la version finale** : [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
- **Évaluation & ablation** : [`evaluation/README.md`](./evaluation/README.md)
- **Architecture auto-adaptative CPU/GPU** : [`docs/archive/PLAN_IMPLEMENTATION_OPTIMISATION_CUDA_RTX4060.md`](./docs/archive/PLAN_IMPLEMENTATION_OPTIMISATION_CUDA_RTX4060.md)
- **Tests** : `python -m pytest -m "not integration"` (lancés aussi par GitHub Actions, voir `.github/workflows/ci.yml`)
- **Notebook de benchmark Soutenance M2** *(CPU Ryzen 7 5800X vs RTX 4060 CUDA, budget VRAM 8 Go, métriques `nDCG@5` & `MRR` Avant/Après)* : [`notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb`](./notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb)
- **Guide Docker détaillé** : [`README_DOCKER.md`](./README_DOCKER.md)

---

## 8. Structure du Projet (`main`)

```text
projet_cv/
├── main.py                                   # Point d'entrée Backend Flask (:5000)
├── requirements.txt                          # Dépendances Python
├── Dockerfile.backend                        # Image Docker Backend CPU (Python 3.11)
├── Dockerfile.backend.gpu                    # Image Docker Backend CUDA 12.4 (PyTorch + ONNX GPU)
├── docker-compose.yml                        # Stack complète CPU (postgres + backend + frontend)
├── docker-compose.gpu.yml                    # Override GPU NVIDIA (utilisé par scripts/start.sh)
├── .env.example                              # Modèle de variables d'environnement
├── frontend/                                 # Interface React + Nginx (:8080)
├── notebooks/
│   └── benchmark_cuda_et_scoring_avant_apres.ipynb  # Benchmarks soutenance M2
├── scripts/
│   ├── start.sh                              # Lanceur universel auto-adaptatif CPU/GPU
│   ├── scrape_all_sectors.py                 # Orchestrateur CLI multi-secteurs + LinkedIn protégé
│   ├── sync_models_local.py                  # Pré-téléchargement des poids dans ./models/
│   ├── audit_pipeline_robustness.py          # Audit qualité & métriques NLP/vectorielles
│   ├── evaluate_ranking.py                   # Évaluation nDCG/MRR & ablation sur CV annotés
│   └── manual_checks/                        # Vérifications manuelles contre de vrais services
├── src/
│   ├── config.py                             # Configuration Pydantic Settings
│   ├── agents/
│   │   ├── recommend_graph.py                # Graphe LangGraph de recommandation CV
│   │   └── cover_letter.py                   # Génération locale de lettres de motivation (Qwen2.5)
│   ├── api/
│   │   ├── security.py                       # Jeton d'administration, erreurs sans fuite d'information
│   │   ├── routes.py                         # /api/health, /api/jobs/*, CV & lettres ; administration 🔒
│   │   └── recommend_routes.py               # Endpoints recommandation (/api/recommend*)
│   ├── database/
│   │   ├── db_session.py / sql_models.py     # PostgreSQL 16 (SQLAlchemy 2.0)
│   │   ├── init_db.py                        # Initialisation PostgreSQL + ChromaDB
│   │   └── vector_store.py                   # ChromaDB + FastEmbed ONNX (CUDA/CPU)
│   ├── parsers/
│   │   ├── docling_parser.py                 # Parsing CV PDF multi-colonnes (Docling CUDA/CPU)
│   │   ├── gliner_extractor.py               # NER Zero-Shot multi-secteurs (GLiNER FP16/ONNX)
│   │   ├── profile_extractor.py              # Extraction profil CV chunkée + heuristiques
│   │   └── profile_cache.py                  # Cache disque atomique des profils CV
│   ├── pipeline/
│   │   ├── deduplication.py / job_normalizer.py  # Déduplication MD5 + Regex/spaCy
│   │   ├── batch_enrich_jobs.py              # Enrichissement batch GLiNER
│   │   └── job_indexer.py                    # Vectorisation canonique ChromaDB
│   ├── retrieval/
│   │   ├── hybrid_retriever.py               # Recherche hybride ChromaDB + BM25 (RRF 50/50)
│   │   ├── reranker.py                       # BGE-Reranker-v2-m3 (GPU) / FlashRank (CPU)
│   │   ├── scoring.py                        # Calibration scores (T=1.4) & sélection Top-K
│   │   ├── explainer.py                      # Explicabilité factuelle & Qwen2.5
│   │   ├── metrics.py                        # nDCG@k, MRR, P@k (évaluation hors ligne)
│   │   └── recommender.py                    # Pipeline unique de recommandation
│   ├── scrapers/
│   │   ├── daily_scraper.py                  # Collecte multi-sources & multi-keywords
│   │   ├── jobscraper_connector.py           # WTTJ (Algolia) & HelloWork (JSON-LD)
│   │   ├── jobspy_scraper.py                 # Indeed & LinkedIn (Circuit Breaker anti-429)
│   │   └── sector_mapping.py                 # Ontologie & mots-clés des 8 secteurs
│   └── utils/
│       ├── hardware_profiler.py              # Détection auto 6 profils (CPU/MPS/CUDA)
│       └── gpu_manager.py                    # Verrou VRAM thread-safe, swapping & anti-OOM
├── evaluation/                               # Protocole et format d'annotation pour l'évaluation
├── tests/                                    # pytest (unitaires ; -m integration pour modèles/données)
├── docs/                                     # Architecture à jour ; docs/archive : historique du projet
└── models/                                   # Poids locaux ONNX / HuggingFace (ignorés par Git)
```

---

## 9. Organisation du Projet & Schéma Conceptuel

Le schéma suivant présente l'architecture conceptuelle générale de notre solution de recommandation automatisée d'offres d'emploi par analyse sémantique de CV. Il met en évidence les différentes phases de développement, la répartition des responsabilités entre les membres du groupe ainsi que les interactions entre les composants techniques.

<p align="center">
<img width="386" height="312" alt="Schéma global de l'architecture du projet" src="https://github.com/user-attachments/assets/706550fa-cc21-46a9-95e7-73a806882fcf" />
</p>

### 9.1 Collecte et préparation des offres d'emploi — Phases 0 et 1

Cette première partie, réalisée par **Adrien et Steve**, concerne la constitution et la préparation du corpus d'offres d'emploi qui alimentera le moteur de recommandation.

Elle se décompose en quatre étapes principales :

- **Scraping :** collecte automatisée des offres d'emploi provenant de quatre plateformes : Welcome to the Jungle, HelloWork, Indeed et LinkedIn.
- **Nettoyage :** suppression des doublons et harmonisation des données afin de constituer un jeu de données cohérent.
- **Extraction :** identification et structuration des informations pertinentes des offres, notamment à l'aide de GLiNER et de règles d'extraction.
- **Indexation :** préparation des données et génération de représentations vectorielles de dimension 768 afin de permettre les recherches sémantiques.

Cette phase comprend également des corrections et améliorations apportées par Rania, notamment sur la gestion des doublons, l'extraction des entités, les régions et les préfixes nominaux.

### 9.2 Stockage centralisé des offres d'emploi

Une fois les offres collectées, nettoyées et indexées, elles sont enregistrées dans une couche de stockage commune reposant sur **PostgreSQL et ChromaDB**.

- **PostgreSQL :** conserve les informations structurées des offres d'emploi et leurs différentes métadonnées.
- **ChromaDB :** stocke les représentations vectorielles permettant d'effectuer des recherches sémantiques à partir du contenu des offres.

À l'issue de cette étape initiale, le corpus commun comprenait **452 offres d'emploi indexées**, constituant la base de recherche utilisée par le moteur de recommandation.

### 9.3 Moteur intelligent de recommandation — Phases 2 et 3

Cette partie, développée par **Rania**, constitue le cœur du système. Elle repose sur un workflow orchestré avec **LangGraph**, organisé autour de quatre étapes successives :

1. **Lecture et analyse du CV :** le document PDF transmis par l'utilisateur est traité à l'aide de Docling et d'un LLM afin d'en extraire les informations utiles à la compréhension du profil candidat.
2. **Recherche hybride :** le profil extrait est utilisé pour interroger la base d'offres en combinant une recherche sémantique dense et une recherche lexicale BM25.
3. **Reranking :** les résultats obtenus sont réordonnés à l'aide d'un modèle Cross-Encoder afin d'améliorer la pertinence des offres proposées.
4. **Explication des recommandations :** les résultats sont accompagnés d'explications textuelles et de scores permettant de comprendre la correspondance entre le CV et les offres sélectionnées.

L'enchaînement de ces étapes permet de transformer un CV en recommandations d'emploi classées et contextualisées.

### 9.4 Interface utilisateur et API backend

Enfin, le schéma présente les deux composants permettant à l'utilisateur d'interagir avec le moteur de recommandation :

- **Interface Web (React + Nginx en production / Streamlit en prototype) :** permet de déposer un CV et de consulter les résultats produits par le système.
- **API Flask :** assure la communication entre l'interface et les traitements backend. Elle prend notamment en charge l'exécution asynchrone des traitements et leur suivi.

Ces deux composants assurent la liaison entre l'utilisateur et le pipeline intelligent de recommandation.

### 9.5 Répartition des responsabilités

Le projet a été organisé autour de plusieurs phases complémentaires :

- **Adrien et Steve :** collecte des offres, nettoyage, extraction des informations et indexation du corpus.
- **Rania :** développement du pipeline de recommandation, de l'analyse du CV jusqu'à l'explication des résultats.
- **Travail commun :** constitution et exploitation de la base de données partagée PostgreSQL et ChromaDB.

Cette organisation permet de distinguer les différentes responsabilités tout en conservant une architecture commune et cohérente.

---

## 10. Aperçu de l'application — Version Streamlit

Découvrez les différentes fonctionnalités de notre solution à travers quelques captures d'écran de l'application.

<table>
  <tr valign="top">
    <td align="center" valign="top" width="50%">
      <h3 align="center">01 · Interface principale</h3>
      <img src="https://github.com/user-attachments/assets/a4a85261-68cd-4233-99c8-8f9351c19406" width="100%" alt="Interface principale"/>
      <p align="justify">Une interface centralisée et intuitive permettant à l'utilisateur de découvrir la solution et d'accéder aux différentes étapes du processus de recommandation.</p>
    </td>
    <td align="center" valign="top" width="50%">
      <h3 align="center">02 · Analyse du CV</h3>
      <img src="https://github.com/user-attachments/assets/d3d25dd0-f3d6-4e24-a8f4-809aed381b36" width="100%" alt="Importation et analyse du CV"/>
      <p align="justify">L'utilisateur importe son CV au format PDF. Le système analyse automatiquement son contenu afin d'en extraire les compétences, les expériences et les informations utiles à la création de son profil.</p>
    </td>
  </tr>
  <tr valign="top">
    <td align="center" valign="top" width="50%">
      <h3 align="center">03 · Offres recommandées</h3>
      <img src="https://github.com/user-attachments/assets/8bf28c61-f686-451b-b282-79b4da3b6e6c" width="100%" alt="Résultats et recommandations"/>
      <p align="justify">Les offres d'emploi les plus pertinentes sont présentées à l'utilisateur et classées en fonction de leur correspondance avec son profil et ses compétences.</p>
    </td>
    <td align="center" valign="top" width="50%">
      <h3 align="center">04 · Explicabilité des résultats</h3>
      <img src="https://github.com/user-attachments/assets/dce4f8ae-6879-4a3b-b0b9-c320319a6826" width="100%" alt="Explications des recommandations"/>
      <p align="justify">Chaque recommandation est accompagnée d'explications permettant de comprendre les critères de correspondance et les éléments du profil ayant contribué au classement.</p>
    </td>
  </tr>
  <tr valign="top">
    <td align="center" valign="top" width="50%">
      <h3 align="center">05 · Génération de lettres de motivation</h3>
      <img src="https://github.com/user-attachments/assets/4687ff92-cc2f-4652-b566-ae57012bcd86" width="100%" alt="Génération de lettres de motivation"/>
      <p align="justify">L'application génère une lettre de motivation personnalisée en tenant compte du profil du candidat et des caractéristiques de l'offre d'emploi sélectionnée.</p>
    </td>
    <td align="center" valign="top" width="50%">
      <h3 align="center">Un parcours complet</h3>
      <p align="center">Analyse du CV<br/>↓<br/>Compréhension du profil<br/>↓<br/>Recommandation des offres<br/>↓<br/>Explication des résultats<br/>↓<br/>Génération de lettres</p>
      <p align="justify">Une solution qui accompagne le candidat de l'analyse de son CV jusqu'à la préparation de ses candidatures, au sein d'une même application.</p>
    </td>
  </tr>
</table>

---

## Graphiques

### 1. Qualité du Matching Sémantique : Avant (`v1`) vs Après (`v2`)

```mermaid
%%{init: {'xyChart': {'width': 480, 'height': 230}}}%%
xychart-beta
    title "Matching Sémantique : v1 vs v2 (%)"
    x-axis ["nDCG@5 (v1)", "nDCG@5 (v2)", "MRR (v1)", "MRR (v2)"]
    y-axis "Score (%)" 0 --> 100
    bar [71.03, 100, 50, 100]
```

> **Explication :** Ce graphique compare la qualité de classement du moteur avant (`v1`) et après (`v2`) l'ajout du reranker multilingue `BGE-Reranker-v2-m3`, de la pondération IDF et du garde-fou de séniorité. Sur le profil de test (Bac+5, 2 ans d'XP), le **`nDCG@5`** passe de **71,03 % à 100 %** et le **`MRR`** de **50 % à 100 %**, ce qui signifie que l'offre la plus pertinente remonte désormais systématiquement en première position.

### 2. Répartition des 1 284 offres indexées par secteur (Production Azure)

```mermaid
%%{init: {'xyChart': {'width': 520, 'height': 230}}}%%
xychart-beta
    title "Offres indexées par secteur sur Azure (1 284)"
    x-axis ["IT", "Santé", "Fin.", "Indus.", "RH", "Comm.", "BTP", "Gén."]
    y-axis "Offres" 0 --> 280
    bar [244, 166, 165, 162, 162, 150, 123, 112]
```

> **Explication :** Ce graphique montre la couverture multi-secteurs réelle de l'instance déployée sur Azure (`/api/health`) : **1 284 offres** sont stockées et vectorisées de manière équilibrée sur **8 secteurs d'activité** (de **112 à 244 offres** par secteur), issues de **Indeed** (562), **HelloWork** (538) et **Welcome to the Jungle** (184).

### 3. Accélération CPU vs GPU CUDA (`RTX 4060 8 Go`)

```mermaid
%%{init: {'xyChart': {'width': 520, 'height': 230}}}%%
xychart-beta
    title "Latence CPU (Ryzen 7 5800X) vs GPU CUDA (ms)"
    x-axis ["Docling CPU", "Docling GPU", "Pipeline CPU", "Pipeline GPU"]
    y-axis "Latence (ms)" 0 --> 23000
    bar [15000, 650, 22000, 3410]
```

> **Explication :** Mesuré dans [`notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb`](./notebooks/benchmark_cuda_et_scoring_avant_apres.ipynb), le basculement automatique sur GPU NVIDIA CUDA (`HardwareProfiler`) réduit le parsing PDF (`Docling`) de **15 000 ms à 650 ms** (**23,1×** plus rapide) et le pipeline complet `/api/recommend` de **22 000 ms à 3 410 ms** (**6,5×** plus rapide), tout en restant compatible CPU (comme sur l'instance Azure `cpu_low`).

---

## Contact & Liens Utiles

- **Application en ligne :** [https://cv-reco.spaincentral.cloudapp.azure.com/](https://cv-reco.spaincentral.cloudapp.azure.com/)
- **Dépôt GitHub :** [Recommandation-automatisée-d-offres-d-emploi-par-analyse-sémantique-de-CV](https://github.com/an-Steve/Recommandation-automatis-e-d-offres-d-emploi-par-analyse-s-mantique-de-CV-)
- **Signaler un bug ou poser une question :** [Ouvrir une Issue GitHub](https://github.com/an-Steve/Recommandation-automatis-e-d-offres-d-emploi-par-analyse-s-mantique-de-CV-/issues)
- **Formation :** Master 2 Intelligence Artificielle — **Université Paris 8**
- **Cadre d'utilisation :** Projet académique open-source réalisé dans le cadre du Master 2 IA (Université Paris 8) — utilisation libre à des fins pédagogiques et de recherche.

| Équipe du projet |
| :---: |
| **ANTON NELCON Steve** &nbsp;•&nbsp; **LIMACHE Adrien** &nbsp;•&nbsp; **MOULAI HACENE Rania** &nbsp;•&nbsp; **ZAID Ibtissam** &nbsp;•&nbsp; **ZHENG Caroline** |

<div align="center">
  <sub>Projet académique M2 IA — Université Paris 8</sub>
</div>

# Guide de Réalisation — Phase 1 : Base de Données, Scraping & Double Indexation
> Projet Master 2 IA — Système de Recommandation d'Offres d'Emploi par Analyse de CV

Ce document est le **plan d'action pas-à-pas** pour implémenter la première phase opérationnelle :
1. La création de la base de données relationnelle (**PostgreSQL via pgAdmin**) et vectorielle (**ChromaDB**).
2. La collecte automatisée d'offres d'emploi multi-sources (**Indeed, LinkedIn via JobSpy, et Adzuna via API REST**).
3. La déduplication, l'assainissement textuel et la **séparation intelligente des missions par pipeline NLP en cascade à 2 niveaux (Regex + spaCy)**.
4. L'enrichissement sémantique Zero-Shot (GLiNER multi-v2.1) et la double indexation vectorielle haute performance (FastEmbed ONNX C++).

---

## 1. Architecture des Fichiers de la Phase 1

```
Projet_CV/
├── .env                             # Vos variables secrètes locales (DATABASE_URL, clés API)
├── .env.example                     # Modèle de configuration
├── requirements.txt                 # Dépendances Python (PyTorch, ChromaDB, spaCy, Ollama)
├── scripts/
│   ├── migrate_split_missions.py    # Script de migration rétroactive 'description' vs 'mission'
│   └── test_spacy_split_preview.py  # Validation visuelle Avant/Après du normaliseur
├── src/
│   ├── __init__.py
│   ├── config.py                    # Settings Pydantic (device CUDA/CPU, URLs, clés)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db_session.py            # Moteur & session SQLAlchemy vers PostgreSQL
│   │   ├── sql_models.py            # Modèles déclaratifs SQLAlchemy (Offre, CVUser, Evaluation)
│   │   ├── vector_store.py          # Client ChromaDB persistant & collection 'offres'
│   │   └── export_chroma.py         # Script d'audit et export JSON
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base_scraper.py          # Classe abstraite unifiant les scrapers
│   │   ├── jobspy_scraper.py        # Scraper LinkedIn / Indeed
│   │   ├── adzuna_scraper.py        # Connecteur API REST Adzuna
│   │   └── daily_scraper.py         # Orchestrateur de collecte quotidienne multi-sources
│   ├── pipeline/
│   │   ├── __init__.py
│   │   ├── deduplication.py         # Calcul du hash MD5 et détection des doublons
│   │   ├── job_normalizer.py        # Normaliseur cascade 2 niveaux (JobTextSanitizer : Regex + spaCy)
│   │   ├── batch_enrich_jobs.py     # Worker batch d'enrichissement LLM (Llama 3.2 1B)
│   │   └── job_indexer.py           # Orchestrateur d'ingestion & Gabarit canonique ChromaDB
│   └── cli/
│       ├── __init__.py
│       └── ingest_jobs.py           # Script CLI pour lancer la collecte en terminal
└── tests/
    ├── __init__.py
    ├── test_france_travail.py       # Test unitaire de l'Option 1
    ├── test_jobspy.py               # Test unitaire de l'Option 2
    └── test_indexer.py              # Test du double stockage
```

---

## 2. Déroulement de la Réalisation : Étape par Étape

```mermaid
flowchart TD
    E0["Étape 0 : Socle Base de Données\n1. Création projet_cv_db dans pgAdmin\n2. Exécution du script SQL DDL\n3. Modèles Python dans src/database/"]
    E1["Étape 1 : Collecte Multi-Sources\n1. JobSpy (LinkedIn & Indeed)\n2. API REST Adzuna\n3. Orchestrateur daily_scraper.py"]
    E2["Étape 2 : Déduplication MD5\n1. Calcul job_hash MD5(company_poste_location)\n2. Filtrage pré-insertion PostgreSQL"]
    E3["Étape 3 : Normalisation NLP en Cascade (2 Niveaux)\n1. Nettoyage du bruit RH (-33%)\n2. Niveau 1 : Regex Déterministe\n3. Niveau 2 : spaCy fr_core_news_sm\n4. Fallback Honnête anti-hallucination"]
    E4["Étape 4 : Enrichissement LLM & Double Indexation\n1. Extraction Llama 3.2 1B (Compétences, Bac+X, Exp)\n2. Stockage PostgreSQL (Vérité Terrain)\n3. Gabarit Canonique & Vecteurs ChromaDB (all-minilm)"]

    E0 --> E1 --> E2 --> E3 --> E4
```

---

### Étape 0 : Socle de Base de Données (pgAdmin, PostgreSQL & ChromaDB)

Avant d'écrire la moindre ligne de scraper, la base de données doit exister pour accueillir les données.

#### 0.1 Création de la base dans pgAdmin
1. Ouvrez **pgAdmin**.
2. Clic droit sur **Databases** > **Create** > **Database...**
3. Nom : **`projet_cv_db`** > **Save**.

#### 0.2 Création des Tables (Script SQL DDL)
Dans pgAdmin, faites un clic droit sur `projet_cv_db` > **Query Tool**, collez ce script et appuyez sur **F5** :

```sql
-- Extension pour UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Table des Offres d'emploi
CREATE TABLE offres (
    id VARCHAR(64) PRIMARY KEY,
    poste VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    location VARCHAR(255) DEFAULT 'France',
    source VARCHAR(50) DEFAULT 'unknown',
    secteur VARCHAR(50) DEFAULT 'it_data',
    type_de_contrat VARCHAR(50) NOT NULL,
    niveau_etude_min INTEGER DEFAULT 0,
    min_experience_years NUMERIC(4, 1) DEFAULT 0.0,
    competences_necessaires TEXT[] NOT NULL DEFAULT '{}',
    description TEXT NOT NULL,
    mission TEXT NOT NULL,
    source_url TEXT DEFAULT '',
    date_posted DATE DEFAULT CURRENT_DATE,
    is_active BOOLEAN DEFAULT TRUE,
    is_indexed BOOLEAN DEFAULT FALSE,
    indexed_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

---

### Étape 1 : Collecte Multi-Sources des Offres

Les offres d'emploi proviennent de 3 sources complémentaires unifiées via `BaseJobScraper` :
1. **Indeed** (via JobSpy) : Scraping des annonces récentes du secteur IT / Data.
2. **LinkedIn** (via JobSpy) : Annonces professionnelles à fort volume.
3. **Adzuna** (via API REST officielle) : Flux structuré d'annonces certifiées.

---

### Étape 2 : Déduplication par Empreinte MD5

Une offre peut être publiée simultanément sur Indeed et LinkedIn.
* **Fichier** : `src/pipeline/deduplication.py`
* **Formule** :
  ```python
  import hashlib

  def compute_job_hash(company: str, poste: str, location: str) -> str:
      raw = f"{company.strip().lower()}_{poste.strip().lower()}_{location.strip().lower()}"
      return f"job_{hashlib.md5(raw.encode('utf-8')).hexdigest()[:12]}"
  ```
* Si l'identifiant existe déjà dans PostgreSQL, l'offre n'est pas insérée en double.

---

### Étape 3 : Assainissement Textuel & Pipeline NLP en Cascade à 2 Niveaux

#### 1. Problématique des Données Brutes
Sur les agrégateurs comme Adzuna, un seul champ de texte est renvoyé. Les scrapers naïfs dupliquaient ce texte dans `description` et dans `mission`.  
* **Conséquence** : 233 offres sur 367 se retrouvaient avec `description == mission`, faussant la recherche sémantique vectorielle.
* **Pourquoi pas un LLM génératif pour réécrire les missions ?** Risque critique d'**hallucination** (l'IA invente des missions non mentionnées dans l'annonce), latence CPU élevée (> 5 s par offre) et surcharge thermique.

#### 2. Architecture du Pipeline en Cascade à 2 Niveaux (`JobTextSanitizer`)
Pour garantir **100% d'extraction verbatim sans aucune hallucination**, le module [`job_normalizer.py`](file:///C:/MASTER2_IA/Projet_CV/src/pipeline/job_normalizer.py) applique une cascade déterministe :

1. **Suppression du Bruit RH** :
   - Élimination des intros d'entreprises historiques (*"À propos de nous..."*).
   - Élimination des avantages de pied de page (*Tickets resto Swile, mutuelle, clause RGPD*).
2. **Niveau 1 : Regex Déterministe (Ancres structurelles)** :
   - Détection des sections explicites (*"Vos missions :"*, *"Ce que vous ferez :"*, *"Profil recherché :"*).
   - Découpe instantanée (0 ms).
3. **Niveau 2 : spaCy NLP Syntaxique (`fr_core_news_sm`)** :
   - Déclenché si le Niveau 1 n'a pas trouvé d'ancres structurelles (cas typique d'Adzuna).
   - Analyse grammaticale phrase par phrase :
     - Détection des **verbes à l'infinitif** en tête de proposition (`token.pos_ == "VERB"` et `"VerbForm=Inf"`).
     - Détection des tournures idiomatiques d'action (*"Vous intervenez"*, *"La mission consiste à"*, *"En charge de"*).
   - Isole les phrases de missions dans `mission` et le reste du contexte dans `description`.
4. **Fallback Honnête (Bouclier Anti-Hallucination)** :
   - Si l'annonce ne contient aucune tâche opérationnelle (ex. pur blabla de présentation d'entreprise de 3 lignes), le système refuse d'inventer des missions et consigne explicitement :
     `mission = "Non spécifié dans l'annonce"`.

#### 3. Installation et Configuration de spaCy

Pour activer le Niveau 2 du pipeline, installez la bibliothèque et son modèle linguistique français :

```powershell
# 1. Installation du package spaCy
pip install spacy>=3.7.0

# 2. Téléchargement du modèle linguistique français léger (12 Mo)
python -m spacy download fr_core_news_sm
```

#### 4. Migration Rétroactive des Données Existantes
Pour corriger les annonces déjà insérées dans PostgreSQL :
```powershell
# Simulation sans écriture :
python scripts/migrate_split_missions.py --dry-run

# Validation et commit dans PostgreSQL :
python scripts/migrate_split_missions.py
```

---

### Étape 4 : Enrichissement LLM par Lots & Double Indexation

#### 1. Enrichissement Structuré (Llama 3.2 1B Local)
* **Fichier** : `src/parsers/job_enricher.py` & `src/pipeline/batch_enrich_jobs.py`
* Extrait sous schéma Pydantic strict :
  - `competences_necessaires` : `["Python", "SQL", "Docker", "PyTorch"]`
  - `niveau_etude_min` : `5` (Bac+5)
  - `min_experience_years` : `3.0`
* Intègre une **protection thermique CPU** (lots de 5 offres + pause de repos de 5 s).

#### 2. Double Indexation Synchronisée
Pour chaque offre finalisée :
1. **PostgreSQL (Table relationnelle `offres`)** : Stocke la vérité terrain pour les filtres stricts et l'auditabilité.
2. **ChromaDB (Collection vectorielle `offres`)** :
   - Construction d'un **gabarit canonique structuré** éliminant les redondances :
     ```
     POSTE: Data Scientist
     ENTREPRISE: Ekimetrics (Paris - CDI)
     COMPÉTENCES CLÉS: Python, PyTorch, SQL, Machine Learning
     NIVEAU MINIMAL: Bac+5 | EXPÉRIENCE: 3 ans
     MISSIONS:
     • Développer les modèles prédictifs
     • Industrialiser les pipelines IA
     PROFIL RECHERCHÉ:
     Formation ingénieur ou master data science.
     ```
   - Embedding dense via **`all-minilm`** (384 dimensions) et similarité cosinus.

---

## 3. Critères de Validation du Livrable Phase 1

À la fin de la Phase 1, vous devez pouvoir vérifier :
1. ✅ **PostgreSQL** : Les offres ont des colonnes `description` et `mission` distinctes (`description != mission`).
2. ✅ **spaCy NLP** : Le modèle `fr_core_news_sm` extrait correctement les verbes d'action sans halluciner.
3. ✅ **ChromaDB** : Le nombre d'offres vectorisées correspond exactement aux offres indexées dans PostgreSQL.
4. ✅ **Recherche Sémantique** : L'API `/api/jobs/search-vector` renvoie des offres hautement pertinentes par similarité cosinus.

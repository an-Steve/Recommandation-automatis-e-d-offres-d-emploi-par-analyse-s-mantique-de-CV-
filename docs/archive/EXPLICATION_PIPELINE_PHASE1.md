# Guide Pédagogique : Comprendre le Pipeline de la Phase 1 de A à Z

> **Projet Master 2 IA** — Système de Recommandation d'Offres d'Emploi par Analyse Sémantique de CV  
> **Objectif de ce document** : Expliquer de manière simple, visuelle et pédagogique comment fonctionne le pipeline de la **Phase 1** (de la collecte d'une offre sur Internet jusqu'à sa recherche par Intelligence Artificielle en haute performance CPU).

---

## 1. La Grande Image : Quel problème résout la Phase 1 ?

Dans notre projet, l'objectif final est de matcher un **CV de candidat** avec des **offres d'emploi**.  
Mais avant de pouvoir analyser un CV (Phase 2), il nous faut un **catalogue d'offres d'emploi propre, structuré et compréhensible par une IA**.

Or, sur Internet (Indeed, LinkedIn, Adzuna), les offres d'emploi posent **4 défis majeurs** :
1. **Elles sont dispersées** sur plusieurs sites avec des formats très différents.
2. **Il y a des doublons** (une même entreprise publie la même offre sur Indeed ET sur LinkedIn).
3. **Les textes sont pollués par du "bruit RH"** (présentation corporate de l'entreprise, tickets restaurant, mutuelle, baby-foot, mentions légales RGPD) qui fausse les calculs mathématiques d'une IA.
4. **Les informations clés sont noyées dans le texte** : sur Indeed et LinkedIn, il n'y a pas de colonne *"Compétences = Python, SQL"* ni *"Diplôme = Bac+5"*. Tout est mélangé dans un long paragraphe.

Le **Pipeline de la Phase 1** est une chaîne de traitement automatisée et découplée en **5 étapes** qui transforme ces annonces brutes en vecteurs mathématiques précis dans une double base de données.

---

## 2. Vue d'Ensemble Visuelle du Pipeline (Les 5 Étapes)

```mermaid
flowchart TD
    subgraph E1["1. COLLECTE (Multi-Sources)"]
        S1["Indeed & LinkedIn\n(JobSpy)"]
        S2["Adzuna\n(API REST)"]
    end

    subgraph E2["2. DÉDUPLICATION & NETTOYAGE EN CASCADE"]
        D["Empreinte MD5\n(Déduplication absolue)"]
        N1["Niveau 1 : Regex Déterministe\n(Ancres de sections : Missions / Profil)"]
        N2["Niveau 2 : spaCy NLP Syntaxique\n(fr_core_news_sm : Verbes d'action)"]
        FALL["Fallback Honnête\n('Non spécifié dans l'annonce')"]
        D --> N1 -->|Si pas d'ancre| N2 -->|0 verbe| FALL
    end

    subgraph E3["3. STOCKAGE RELATIONNEL"]
        PG[("PostgreSQL 16\nTable 'offres'\n(is_indexed = False)")]
    end

    subgraph E4["4. ENRICHISSEMENT ZERO-SHOT (0 Hallucination)"]
        GLIN["GLiNER multi-v2.1 (Zero-Shot)\nOntologie 8 Secteurs\n(Span Classification Verbatim)"]
        HEUR["Heuristique Regex\n(Niveau Bac+X & Années d'Expérience)"]
    end

    subgraph E5["5. VECTORISATION UNIQUE & CHROMADB"]
        CAN["Gabarit Canonique Structuré\n(clean_job_text_for_embedding)"]
        FAST["FastEmbed ONNX C++ (In-Process)\nnomic-ai/nomic-embed-text-v1.5\n(768 dimensions, ~500 ms/doc)"]
        CH[("ChromaDB Persistant\nCollection dense 'offres'\n(Similarité Cosinus)")]
        CAN --> FAST --> CH
    end

    E1 --> E2 --> E3 --> E4 --> E5
```

---

## 3. Le Parcours d'une Offre d'Emploi Étape par Étape

Prenons un exemple concret : une entreprise publie une annonce pour un poste de **« Lead Data Scientist »** sur LinkedIn et Indeed. Voici son voyage dans notre architecture :

---

### Étape 1 : La Collecte Quotidienne Multi-Sources (`src/scrapers/`)
* **Sources interrogées** :
  1. **API Adzuna** (`adzuna_scraper.py`) : Connexion API officielle rapide et structurée.
  2. **Indeed & LinkedIn** (`jobspy_scraper.py`) : Collecte via JobSpy avec gestion anti-blocage.
* **Orchestration** : [`daily_scraper.py`](file:///C:/MASTER2_IA/Projet_CV/src/scrapers/daily_scraper.py) pilote la collecte selon une taxonomie universelle de **8 secteurs d'activité** (`it_data`, `sante_medical`, `btp_construction`, `commerce_marketing`, `finance_gestion`, `industrie_ingenierie`, `rh_juridique`, `general_autre`).
* **Résultat** : On obtient un dictionnaire Python brut contenant le titre, l'entreprise, le lieu, l'URL et le texte brut de l'annonce.

---

### Étape 2 : Déduplication MD5 & Normalisation en Cascade à 2 Niveaux

#### A. La Déduplication Déterministe (`src/pipeline/deduplication.py`)
Avant tout traitement coûteux, on calcule un hash **MD5** à partir du trio `(titre_normalisé + entreprise_normalisée + description_brute)`.
* Si ce hash existe déjà dans PostgreSQL, l'offre est **immédiatement écartée** (0 doublon).

#### B. La Suppression du Bruit RH (`JobTextSanitizer`)
Les annonces web sont remplies de texte parasite qui polluerait les calculs vectoriels :
* Suppression de l'introduction corporate (*"Rejoignez notre belle équipe internationale..."*).
* Suppression des avantages sociaux et pieds de page (*"Tickets restaurant, mutuelle, CSE, babyfoot, RGPD..."*).
* **Gain mesuré** : Environ **-33% de bruit textuel éliminé**.

#### C. La Séparation Intelligente `description` vs `mission` (Cascade 2 Niveaux)
Pour que la base de données distingue le contexte global de l'offre et les missions opérationnelles précises, le nettoyeur applique une stratégie en cascade :
1. **Niveau 1 (Regex Déterministe)** : Recherche d'ancres structurelles explicites (*"Vos missions :", "Descriptif du poste :", "Profil recherché :"*). Si ces titres existent, le texte est découpé instantanément.
2. **Niveau 2 (spaCy NLP Syntaxique - `fr_core_news_sm`)** : Si aucun titre n'est présent, spaCy analyse la grammaire de chaque phrase. Les phrases débutant par un **verbe d'action à l'infinitif** (*développer, concevoir, piloter, administrer...*) sont isolées dans `mission`. Le reste est classé dans `description`.
3. **Fallback Honnête Anti-Hallucination** : Si aucune tâche opérationnelle n'est détectable, la mission prend la valeur `"Non spécifié dans l'annonce"`. On refuse d'inventer du contenu.
4. **Normalisation du Contrat** : Nettoyage des libellés composites (`fulltime, contract` → `CDD / Freelance`, `internship` → `Stage`).

---

### Étape 3 : Stockage Relationnel dans PostgreSQL (`src/database/sql_models.py`)
L'offre propre est enregistrée dans la table `offres` de **PostgreSQL 16** via SQLAlchemy :
* `is_indexed = False` (en attente de vectorisation).
* `competences_necessaires = []` (en attente d'enrichissement).

---

### Étape 4 : L'Enrichissement Zero-Shot 0 Hallucination (`src/parsers/gliner_extractor.py`)
* **Modèle utilisé** : **GLiNER multi-v2.1** (`urchade/gliner_multi-v2.1`).
* **Pourquoi pas un LLM génératif (Llama/Mistral) ?**
  1. **Zéro Hallucination** : GLiNER fonctionne par extraction de spans stricts (*verbatim*). Il ne peut pas inventer une compétence qui n'est pas écrite dans l'annonce.
  2. **Multi-Secteurs dynamique** : Une ontologie sectorielle cible les étiquettes métier selon le secteur de l'offre (ex : *outil cloud* pour l'IT, *norme comptable* pour la Finance, *acte de soin* pour la Santé).
  3. **Ultra-Rapide & Faible RAM** : Inférence en **~100 ms par offre** (au lieu de 30 secondes pour un LLM) consommant moins de 600 Mo de RAM.
* **Extraction Déterministe du Diplôme & de l'Expérience (`JobRequirementsHeuristic`)** :
  * Regex numériques à 0 ms pour détecter le niveau **Bac+X** (2, 3, 5 ou 8) et les années d'expérience (ex: `3.0` ans).
* **Mise à jour SQL immédiate** : Les compétences et critères sont sauvegardés dans PostgreSQL.

---

### Étape 5 : Le Gabarit Canonique & La Vectorisation UNIQUE FastEmbed ONNX C++

C'est l'étape décisive qui alimente notre moteur de recherche sémantique.

#### A. Le Moteur C++ FastEmbed ONNX (In-Process)
* Au lieu d'appeler Ollama par requêtes HTTP (qui causaient des timeouts réseau de 5 minutes), nous utilisons **FastEmbed** avec le runtime C++ **ONNX Runtime**.
* Modèle : **`nomic-ai/nomic-embed-text-v1.5`** (768 dimensions).
* Vitesse : **~500 ms par document** (x50 plus rapide qu'Ollama HTTP).
* **Vectorisation UNIQUE** : L'offre n'est vectorisée qu'une seule fois, une fois que ses compétences et son diplôme sont extraits.

#### B. Le Format Canonique Structuré (`build_canonical_job_document`)
Au lieu de vectoriser du texte brut en vrac, [`job_indexer.py`](file:///C:/MASTER2_IA/Projet_CV/src/pipeline/job_indexer.py) construit une fiche standardisée qui place le signal fort en tête :

```text
[INTITULÉ DU POSTE] : Lead Data Scientist
[ENTREPRISE] : Capgemini | [LIEU] : Paris | [CONTRAT] : CDI
[SECTEUR D'ACTIVITÉ] : It Data
[COMPÉTENCES TECHNIQUES CLÉS] : AWS, Docker, Python, PyTorch, SQL
[NIVEAU D'ÉTUDES & EXPÉRIENCE] : Diplôme Bac+5 | Expérience minimale 3.0 an(s)
[MISSIONS PRINCIPALES] :
• Concevoir et implémenter des modèles de Deep Learning en production.
• Déployer les architectures temps réel sur AWS.
[PROFIL RECHERCHÉ & QUALIFICATIONS] :
• Diplôme d'ingénieur ou Master 2 en Intelligence Artificielle.
```

> [!TIP]
> **Pourquoi ce gabarit canonique maximise la similarité cosinus ?**
> 1. **Symétrie géométrique avec le CV (Phase 2)** : Quand nous analyserons le CV du candidat avec Docling en Phase 2, nous projetterons le CV sous la même structure canonique (`[INTITULÉ VISÉ]`, `[COMPÉTENCES TECHNIQUES CLÉS]`, etc.). Comparer deux documents structurés de manière symétrique maximise la précision du produit scalaire ($\cos(\theta)$) dans ChromaDB !
> 2. **Double Filtrage** : ChromaDB utilise les `metadatas` pour les filtres durs (ex: filtrer sur le secteur ou le contrat) et le vecteur 768D pour le classement sémantique par pertinence.

Une fois insérée dans ChromaDB, l'offre passe `is_indexed = True` avec le timestamp `indexed_at` dans PostgreSQL.

---

## 4. Organisation du Code Source (`src/`)

| Composant | Fichier | Rôle dans l'Architecture |
| :--- | :--- | :--- |
| **Serveur Backend** | [`main.py`](file:///C:/MASTER2_IA/Projet_CV/main.py) | Point d'entrée de l'API REST Flask (port 5000). |
| **Configuration** | [`src/config.py`](file:///C:/MASTER2_IA/Projet_CV/src/config.py) | Gestion des settings Pydantic, cache des modèles locaux (`models/`). |
| **Modèles Locaux** | [`models/`](file:///C:/MASTER2_IA/Projet_CV/models) | Stockage local des poids ONNX (FastEmbed & GLiNER), exclu de Git. |
| **Scrapers** | [`src/scrapers/daily_scraper.py`](file:///C:/MASTER2_IA/Projet_CV/src/scrapers/daily_scraper.py) | Orchestrateur de collecte multi-plateformes et multi-secteurs. |
| **Normaliseur Textuel** | [`src/pipeline/job_normalizer.py`](file:///C:/MASTER2_IA/Projet_CV/src/pipeline/job_normalizer.py) | Nettoyage anti-bruit et séparation cascade Regex + spaCy NLP. |
| **Extracteur Zero-Shot** | [`src/parsers/gliner_extractor.py`](file:///C:/MASTER2_IA/Projet_CV/src/parsers/gliner_extractor.py) | Extraction verbatim des compétences (GLiNER) + Heuristique Bac/Exp. |
| **Indexeur Vectoriel** | [`src/pipeline/job_indexer.py`](file:///C:/MASTER2_IA/Projet_CV/src/pipeline/job_indexer.py) | Gabarit canonique & vectorisation ChromaDB par lots (FastEmbed ONNX). |
| **Base Relationnelle** | [`src/database/sql_models.py`](file:///C:/MASTER2_IA/Projet_CV/src/database/sql_models.py) | Modèle SQLAlchemy de la table `offres` dans PostgreSQL 16. |
| **Base Vectorielle** | [`src/database/vector_store.py`](file:///C:/MASTER2_IA/Projet_CV/src/database/vector_store.py) | Client ChromaDB avec fonction d'embedding FastEmbed 768D. |

---

## 5. Guide des Commandes Pratiques (Phase 1)

### 1. Collecter les 8 secteurs d'un coup (Toutes les plateformes)
Via l'API Flask :
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/jobs/scrape-daily" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"secteur": "all", "limit_per_source": 10, "sources": ["adzuna", "indeed", "linkedin"]}'
```

Ou en ligne de commande directe (sans allumer Flask) :
```powershell
python src/scrapers/daily_scraper.py --sector all --limit 10
```

### 2. Enrichir en masse les offres en attente avec GLiNER
```powershell
python src/pipeline/batch_enrich_jobs.py
```

### 3. Ré-indexer l'intégralité de PostgreSQL vers ChromaDB
```powershell
python -c "from src.pipeline.job_indexer import JobIndexer; JobIndexer(batch_size=8).reindex_all_jobs()"
```

### 4. Tester la recherche sémantique par vecteur
```powershell
python tests/test_fastembed_vector_store.py
```

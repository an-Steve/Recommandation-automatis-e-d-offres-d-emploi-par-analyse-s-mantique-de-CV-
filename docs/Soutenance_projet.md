# Soutenance de Projet — Master 2 Intelligence Artificielle (Université Paris 8)

> **Titre du projet :** Recommandation automatisée d'offres d'emploi par analyse sémantique de CV (**JobMatch**)  
> **Durée cible :** 20 minutes (31 diapositives — ~35 à 40 secondes par diapositive)  
> **Public :** Jury académique — Master 2 IA, Université Paris 8  
> **Membres de l'équipe :** ANTON NELCON Steve · LIMACHE Adrien · MOULAI HACENE Rania · ZAID Ibtissam · ZHENG Caroline  
> **Site déployé :** [https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/](https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/)  
> **Version visuelle interactive (16:9, couleurs exactes de l'interface) :** [`Soutenance_projet.html`](./Soutenance_projet.html)

---

## Charte Graphique (extraite de `src/ui/.streamlit/config.toml` et `src/ui/i18n_theme.py`)

| Rôle | Couleur (Mode Clair) | Couleur (Mode Sombre) |
| :--- | :---: | :---: |
| Accent principal (`primaryColor`) | `#1F6F54` | `#34B382` |
| Fond principal (`backgroundColor`) | `#FFFFFF` | `#0E1117` |
| Surface secondaire (`secondaryBackgroundColor`) | `#F6F6F4` | `#161B22` |
| Texte principal (`textColor`) | `#1A1A1A` | `#EEF2F6` |
| Bordure (`borderColor`) | `#E4E4E0` | `#2B313B` |
| Alerte / À renforcer (`orangeColor`) | `#B5651D` | `#C27803` |
| Typographies | `Fraunces` (titres) · `Inter` (corps) | `Fraunces` · `Inter` |

---

## Slide 1 — Page de garde (0:00 – 0:40)
- **Titre :** Recommandation automatisée d'offres d'emploi par analyse sémantique de CV
- **Sous-titre :** Plateforme **JobMatch** — Pipeline hybride de TAL, Recherche d'Information, Orchestration LangGraph & Explicabilité anti-hallucination
- **Cadre :** Master 2 Intelligence Artificielle — Université Paris 8
- **Équipe :** ANTON NELCON Steve | LIMACHE Adrien | MOULAI HACENE Rania | ZAID Ibtissam | ZHENG Caroline
- **URL :** `https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/`

> *Note orateur :* Présenter brièvement le sujet, le nom de la plateforme (JobMatch) et l'objectif central : un moteur sémantique, explicable et exécutable localement sur CPU.

---

## Slide 2 — Sommaire (0:40 – 1:15)
1. Contexte, Problématique & Objectifs *(~2 min)*
2. Données : Collecte, Nettoyage & Enrichissement *(~3 min)*
3. Moteur de Recommandation & Explicabilité *(~4 min)*
4. Architecture Technique & Déploiement *(~3 min)*
5. Interface Utilisateur & Démonstration *(~3 min)*
6. Évaluation, Benchmarks & Résultats *(~3 min)*
7. Impressions Personnelles de l'Équipe *(~1 min)*
8. Conclusion, Perspectives & Annexes *(~1 min)*

---

## Slide 3 — Page de garde Partie 1 : Contexte, Problématique & Objectifs (1:15 – 1:30)

## Slide 4 — Contexte : Limites des moteurs d'emploi traditionnels (1:30 – 2:10)
- **Recherche lexicale rigide :** un candidat cherchant « ML » ou « JS » manque les offres « Machine Learning » / « JavaScript », tandis que « Java » pollue « JavaScript ».
- **Hétérogénéité documentaire :** CV PDF multi-colonnes mal lus par les parseurs naïfs ; annonces noyées sous le bruit corporate (intros entreprise, avantages, mentions RGPD).
- **Opacité & hallucinations :** scores « boîte noire » ou LLM non contraints qui inventent des compétences absentes du CV ou de l'offre.

## Slide 5 — Problématique centrale (2:10 – 2:50)
> *Comment concevoir un système de recommandation d'offres d'emploi à la fois **sémantiquement précis**, **factuellement explicable (0 hallucination)** et **exécutable localement sur CPU** ?*
- **Verrou TAL :** extraire compétences et niveaux sans inventer de termes.
- **Verrou IR :** allier rappel sémantique, précision lexicale et calibration du score.
- **Verrou Système :** exécuter embeddings, reranker et LLM sans GPU dédié.

## Slide 6 — Objectifs techniques et académiques (2:50 – 3:20)
1. **Pipeline multi-sources** (4 plateformes, 8 secteurs) dédupliqué et normalisé.
2. **Symétrie canonique CV / Offres** (même gabarit textuel, mêmes échelles `Bac+X` et années d'expérience).
3. **Matching hybride + Reranking calibré** (Nomic 768d + BM25 + RRF + `bge-reranker-v2-m3` + `scoring.py`).
4. **Explicabilité vérifiée (LangGraph)** et déploiement complet (Flask + Streamlit sur Azure).

---

## Slide 7 — Page de garde Partie 2 : Données (3:20 – 3:35)

## Slide 8 — Collecte multi-plateformes sur 8 secteurs (3:35 – 4:15)
- **4 sources actives** (`src/scrapers/`) : **Indeed** & **LinkedIn** (`JobSpyScraper`), **Welcome to the Jungle** (API Algolia publique), **HelloWork** (JSON-LD `JobPosting`).
- *Choix technique :* remplacement d'Adzuna dont les descriptions étaient tronquées à 400 caractères.
- **8 secteurs** (`src/scrapers/sector_mapping.py`) : `it_data`, `sante_medical`, `btp_construction`, `commerce_marketing`, `finance_gestion`, `industrie_ingenierie`, `rh_juridique`, `general_autre`.

## Slide 9 — Volume et qualité du corpus collecté (4:15 – 5:00)
![Répartition des 829 offres et complétude](assets_soutenance/chart_sources_repartition.png)
- **829 offres en base** (`RAPPORT_AUDIT_PIPELINE.md`, 05/11/2026) : Indeed `401` (48.4%), LinkedIn `284` (34.3%), WTTJ `77` (9.3%), HelloWork `67` (8.1%).
- **Complétude :** `100.0%` sur `poste`, `company`, `location`, `type_de_contrat`, `competences_necessaires`, `source_url` ; `99.88%` sur `mission` ; `99.76%` sur `description`.
- **Isolation Missions vs Description :** `99.88%` sans redondance.

## Slide 10 — Déduplication MD5 & Normalisation en cascade (5:00 – 5:45)
- **Déduplication (`src/pipeline/deduplication.py`) :** empreinte MD5 sur 12 caractères (`job_a1b2c3d4e5f6`) calculée sur `entreprise + poste + lieu` normalisés + `source` + 200 premiers caractères de description. **La date est exclue du hash** (HelloWork ne fournissant que la date de collecte).
- **Normalisation en cascade (`JobTextSanitizer`, `src/pipeline/job_normalizer.py`) :**
  1. Suppression du bruit corporate (`INTRO_PATTERNS`, `OUTRO_PATTERNS`).
  2. Niveau 1 : Regex déterministe sur ancres FR/EN (`Vos missions`, `Votre profil`).
  3. Niveau 2 : spaCy `fr_core_news_sm` (verbes d'action et infinitifs).
  4. Repli honnête : *« Non spécifié dans l'annonce »*.

## Slide 11 — Extraction Zero-Shot sans hallucination : GLiNER (5:45 – 6:30)
- **Modèle (`src/parsers/gliner_extractor.py`) :** `urchade/gliner_multi-v2.1` (ONNX / PyTorch), seuil `0.40`, extraction *span-based verbatim* (0% d'invention).
- **Ontologie dynamique 8 secteurs** (Hard Skills & Soft Skills métier) + coupure propre `cut_at_word` (`src/parsers/job_enricher.py`) évitant la troncature de mots.
- **Heuristique Regex (0 ms) :** détection du diplôme (`Bac+2` à `Bac+8`, hors intitulé de poste) et des années d'expérience minimales.
- **Mesures (`RAPPORT_AUDIT_PIPELINE.md`) :** `316.9` tokens DeBERTa moyens (max `384`), confiance moyenne `64.17%`, `54` hard skills / `5` soft skills sur l'échantillon profilé.

---

## Slide 12 — Page de garde Partie 3 : Moteur de Recommandation (6:30 – 6:45)

## Slide 13 — Parsing CV (Docling) & Profil structuré (6:45 – 7:30)
- **`DoclingCVParser` (`src/parsers/docling_parser.py`) :** conversion PDF/DOCX → Markdown fidèle à la mise en page (colonnes, tableaux), auto-OCR de secours si texte `< 50` caractères, cache disque atomique SHA-256 (`data/processed/cv_markdown/`).
- **`ProfileExtractor` (`src/parsers/profile_extractor.py`) :** LLM local (`llama3.2:1b` via Ollama) contraint par Pydantic `CandidateProfile`, complété par regex déterministes (email, téléphone, `Bac+X`, périodes d'expérience) et **filtre verbatim** (toute compétence/langue doit exister mot pour mot dans le CV).

## Slide 14 — Symétrie canonique CV / Offres (7:30 – 8:15)
- `build_canonical_job_document` (`src/pipeline/job_indexer.py`) et `build_dense_query` (`src/retrieval/hybrid_retriever.py`) alignent exactement les rubriques : `[INTITULÉ DU POSTE]`, `[COMPÉTENCES TECHNIQUES CLÉS]`, `[NIVEAU D'ÉTUDES & EXPÉRIENCE]`.
- Utilisation des préfixes asymétriques de `nomic-ai/nomic-embed-text-v1.5` (`search_document:` / `search_query:`, `EMBEDDING_USE_PREFIXES=true`), 768 dimensions, distance cosinus HNSW.

## Slide 15 — Recherche Hybride (Dense + BM25) & Fusion RRF (8:15 – 9:05)
- **Formule (`src/retrieval/hybrid_retriever.py`) :**  
  `RRF(d) = α / (k + rang_dense(d)) + (1 − α) / (k + rang_bm25(d))` avec `k = 60`, `α = 0.65`, `CANDIDATES = 100` par méthode.
- **Pré-filtrage :** métadonnées ChromaDB (`niveau_etude_min ≤ profil`) + filtres Python (`metadata_matches`, exclusion alternance `filter_work_study`, déduplication inter-sites `group_duplicates`).
- **Tokenisation BM25 :** préserve `c++` et `c#`, retire accents (NFKD) et pluriels simples (`len > 4`).

## Slide 16 — Cross-Encoder Reranking & Calibration du Score (9:05 – 9:50)
- **Reranker (`src/retrieval/reranker.py`) :** `BAAI/bge-reranker-v2-m3` sur `RERANK_POOL = 20` candidats (`max_length = 512` sur CPU, `1024` sur GPU).
- **Problème résolu (`src/retrieval/scoring.py`) :** la sigmoïde brute du cross-encoder sature vers `0.99–1.00`.
- **Calibration :** `score = 100 × σ(logit / T) × Π(pénalités)` avec `T = 3.0`, pénalités vérifiables jusqu'à `-15%` (compétences manquantes), `-40%` (expérience), `-10% / niveau` max `-30%` (diplôme).

## Slide 17 — Orchestration LangGraph & Contrôle Anti-Hallucination (9:50 – 10:35)
- **Graphe (`src/agents/recommend_graph.py`) :** `START → parse → extract → retrieve → [widen (400)?] → rerank → explain → validate → END`.
- **Décision `widen` :** si `< 5` offres après filtrage, élargit une fois à `400` candidats sans jamais relâcher les filtres utilisateur.
- **Décision `validate` :** `unsupported_skills()` vérifie que le texte généré par le LLM ne cite aucune compétence absente du CV et de l'offre ; sinon 1 régénération, puis texte de repli déterministe (`_fallback`).
- **Comparaison exacte (`explainer.py` & `skill_text.py`) :** table d'alias (`JS`/`JavaScript`, `sklearn`/`scikit-learn`, `k8s`/`Kubernetes`...), soft skills exclues des lacunes.

---

## Slide 18 — Page de garde Partie 4 : Architecture & Déploiement (10:35 – 10:50)

## Slide 19 — Architecture logicielle 4 couches (10:50 – 11:45)
1. **Collecte & Ingestion :** JobSpy (Indeed/LinkedIn), WTTJ (Algolia), HelloWork (JSON-LD) → MD5 + `JobTextSanitizer` + GLiNER.
2. **Stockage & Embedding :** PostgreSQL 16 (`offres`, `cv_users`, `evaluations`) + FastEmbed ONNX C++ (`nomic-embed-text-v1.5`) + ChromaDB HNSW + BM25.
3. **Backend Flask & IA (`main.py :5000`) :** API REST sync/async (`JobStore`), LangGraph, Ollama (`localhost:11434`, `llama3.2:1b`).
4. **Interface & Déploiement :** Streamlit (`src/ui/`) + VM Azure (`https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com/`).

## Slide 20 — Persistance Hybride : PostgreSQL 16 + ChromaDB (11:45 – 12:30)
- **`offres` :** PK `id` (hash MD5), `ARRAY(Text)` pour `competences_necessaires`, suivi ELT (`is_indexed`, `indexed_at`).
- **`cv_users` :** PK `cand_xxx`, `parcours_academique`, `raw_markdown` optionnel (`save_cv_text=false` par défaut pour la confidentialité).
- **`evaluations` :** scores décomposés (`dense_score`, `bm25_score`, `reranker_score`, `final_score`), `matched_skills`, `missing_skills`, `justification`, `conseils_candidature`.

## Slide 21 — Optimisation CPU (FastEmbed ONNX) & API Asynchrone (12:30 – 13:20)
- **FastEmbed ONNX Runtime C++ (`src/database/vector_store.py`) :** vectorisation in-process en **~500 ms/doc** contre **25 à 30 s** via Ollama HTTP (gain ~50×, 0 timeout HTTP).
- **API Asynchrone (`src/api/recommend_jobs.py`) :** `POST /api/recommend` avec `async=true` retourne `HTTP 202` + `job_id` ; `JobStore` (`max_workers=1`, TTL 1h, max 50 tâches) expose l'avancement réel nœud par nœud via `GET /api/recommend/jobs/<job_id>`.

---

## Slide 22 — Page de garde Partie 5 : Interface & Démo (13:20 – 13:35)

## Slide 23 — Interface JobMatch : Identité & 3 Onglets (13:35 – 14:30)
- **3 onglets (`src/ui/app_streamlit.py`) :**
  1. **Recommandations :** dépôt PDF/DOCX, aperçu PDF multi-pages (`pypdfium2`), filtres optionnels, progression LangGraph, fiches expliquées, export CSV.
  2. **Offres :** catalogue paginé (25/page, max 1000), filtres multi-critères et recherche par sens.
  3. **Mise à jour :** collecte par secteur/plateforme avec estimation de durée et rapport détaillé.
- **Ergonomie (`src/ui/i18n_theme.py`) :** thème Clair/Sombre, bilingue FR/EN, pastille d'état serveur en direct.

## Slide 24 — Scénario de démonstration en direct (14:30 – 16:20)
1. Dépôt d'un CV PDF + aperçu PDFium + choix des filtres.
2. Suivi temps réel de la barre de progression LangGraph.
3. Lecture du profil extrait, du score d'affinité calibré, des badges *Vous avez* / *À renforcer* et de la justification.
4. Exploration de l'onglet *Offres* et export CSV.

---

## Slide 25 — Page de garde Partie 6 : Évaluation & Résultats (16:20 – 16:35)

## Slide 26 — Audit Global de Robustesse : 76.8 / 100 (16:35 – 17:15)
![Score global d'audit 76.8 / 100](assets_soutenance/chart_audit_scores.png)
- **Qualité Dataset :** `25.0 / 25` (829 offres, complétude ≥ 99.76%).
- **ChromaDB MRR/Top-K :** `22.2 / 25`.
- **Performance GLiNER :** `17.2 / 25` (`7383.33 ms/offre`, p95 `9723.75 ms`, `316.9` tokens DeBERTa).
- **Joignabilité URLs :** `12.5 / 25` (`50.0%` sur 16 URLs testées, latence moyenne `282.89 ms`).

## Slide 27 — Précision Vectorielle & Gain FastEmbed (17:15 – 17:55)
![Métriques ChromaDB et gain FastEmbed](assets_soutenance/chart_retrieval_metrics.png)
- **ChromaDB (`RAPPORT_AUDIT_PIPELINE.md`) :** **MRR = `0.812`**, **Top-1 = `62.5%`**, **Top-3 = `100.0%`**, **Top-5 = `100.0%`**, latence cosinus **`463.02 ms`**.
- **Vectorisation CPU :** `~500 ms/doc` (FastEmbed ONNX C++) vs `25–30 s/doc` (Ollama HTTP).

## Slide 28 — Latences CPU & Qualité Logicielle (17:55 – 18:35)
![Latences mesurées sur CPU](assets_soutenance/chart_latence_pipeline.png)
- **Mesures CPU (`README.md` §10, CV synthétique) :** Préchauffage `≈ 60 s` · 1re analyse async `≈ 172 s` · 2e analyse (profil en cache) `≈ 110 s` · Graphe synchrone `≈ 350 s`.
- **Tests unitaires (`README.md` §12) :** **`283` tests passants** sur **17 fichiers isolés** (~20 s), 24 fichiers de tests au total dans `tests/`.

---

## Slide 29 — Partie 7 : Nos impressions personnelles (18:35 – 19:15)
- **ANTON NELCON Steve :** Passage de la théorie RAG aux contraintes CPU réelles (FastEmbed ONNX, normalisation en cascade, déploiement Azure).
- **LIMACHE Adrien :** Rigueur du retrieval hybride, calibration des logits du cross-encoder et orchestration LangGraph.
- **MOULAI HACENE Rania :** Défis de la qualité des données réelles (déduplication sans date, séparation missions/profil) et métriques d'audit.
- **ZAID Ibtissam :** Extraction multi-secteurs sans hallucination avec GLiNER et alignement des compétences CV/offres.
- **ZHENG Caroline :** Conception de l'expérience utilisateur, transparence du score d'affinité et validation bout en bout.

---

## Slide 30 — Conclusion & Perspectives (19:15 – 19:50)
- **Livré :** pipeline complet multi-sources (829 offres, 8 secteurs), extraction 0 hallucination, retrieval hybride (MRR `0.812`, Top-3/5 `100%`), UI JobMatch bilingue, déployé sur Azure.
- **Limites connues (`README.md` §12) & Perspectives :**
  1. Constituer un **jeu de CV réels annotés (Gold Standard)** pour calibrer `final_score` par régression logistique et réaliser une étude d'ablation complète.
  2. Tester des modèles LLM plus capables ou une inférence GPU pour améliorer la qualité des explications et réduire la latence CPU (`~172 s`).
  3. Persister les tâches asynchrones (`JobStore`) en base / Redis plutôt qu'en mémoire.

## Slide 31 — Annexes & Page de fin (19:50 – 20:00)
- **Pile technique :** Python 3.11, Flask 3.0, Streamlit, LangGraph, PostgreSQL 16, ChromaDB, FastEmbed ONNX (`nomic-embed-text-v1.5`), `BAAI/bge-reranker-v2-m3`, `urchade/gliner_multi-v2.1`, Docling, spaCy `fr_core_news_sm`, Ollama `llama3.2:1b`.
- **Merci pour votre attention — Questions du Jury.**

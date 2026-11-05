# Guide Stratégique des Commits & Push par Fichier

Ce document détaille la procédure pas-à-pas pour versionner l'ensemble des travaux de la **Phase 1** (Normalisation en cascade spaCy, Extracteur GLiNER Zero-Shot, Heuristique déterministe, Indexation vectorielle protégée, Scripts de migration et Documentations techniques) sous forme de **commits atomiques par fichier ou composant**, puis les pousser sur la branche distante `phase1_scrappe_offre` de GitHub.

---

## ⚠️ Étape Préliminaire Obligatoire : Réconciliation avec le dépôt distant

Votre branche locale a 17 commits de retard par rapport à `origin/phase1_scrappe_offre` (portant exclusivement sur des retouches visuelles du `README.md` effectuées sur GitHub).

Pour éviter tout rejet `[rejected - non-fast-forward]` lors du premier `git push`, vous devez synchroniser l'historique sans écraser votre travail local.

### Commande de synchronisation sécurisée :
```powershell
# 1. Mettre temporairement vos modifications locales à l'abri
git stash

# 2. Récupérer et aligner l'historique distant (Fast-Forward)
git pull --rebase origin phase1_scrappe_offre

# 3. Réappliquer vos modifications de travail
git stash pop
```
*(Si Git indique un léger conflit sur `README.md`, le contenu à conserver est celui déjà mis à jour dans votre espace de travail).*

---

## 📦 Séquence des Commits par Fichier / Composant

Chaque bloc ci-dessous contient la commande d'ajout (`git add`), le message de commit conventionnel explicite (`git commit`) et la commande d'envoi (`git push`).

---

### Commit 1 : Dépendances du projet (`requirements.txt`)
* **Fichier** : `requirements.txt`
* **Contenu** : Ajout de `spacy>=3.7.0` et `gliner>=0.2.13`.
```powershell
git add requirements.txt
git commit -m "build(deps): ajouter spacy et gliner pour la normalisation et l'extraction zero-shot"
git push origin phase1_scrappe_offre
```

---

### Commit 2 : Pipeline Normaliseur en Cascade spaCy (`job_normalizer.py`)
* **Fichier** : `src/pipeline/job_normalizer.py`
* **Contenu** : Implémentation du pipeline en cascade à 2 niveaux (Regex + spaCy syntaxique) pour découper proprement `description` et `mission` sans duplication ni hallucination, et normalisation des contrats composites.
```powershell
git add src/pipeline/job_normalizer.py
git commit -m "feat(pipeline): normaliseur en cascade 2 niveaux regex et spacy syntaxique"
git push origin phase1_scrappe_offre
```

---

### Commit 3 : Scrapers Multi-Sources (`jobspy_scraper.py`, `adzuna_scraper.py`, `daily_scraper.py`)
* **Fichiers** : `src/scrapers/jobspy_scraper.py`, `src/scrapers/adzuna_scraper.py`, `src/scrapers/daily_scraper.py`
* **Contenu** : Normalisation unifiée des contrats anglo-saxons (`Fulltime, contract` ➔ `CDD / Freelance`), intégration du secteur et robustesse des retours.
```powershell
git add src/scrapers/jobspy_scraper.py src/scrapers/adzuna_scraper.py src/scrapers/daily_scraper.py
git commit -m "fix(scrapers): standardiser la normalisation des contrats et metadonnees sectorielles"
git push origin phase1_scrappe_offre
```

---

### Commit 4 : Module d'Extraction Zero-Shot GLiNER (`gliner_extractor.py`)
* **Fichier** : `src/parsers/gliner_extractor.py`
* **Contenu** : Création du Singleton `GlinerSkillExtractor` avec ontologie dynamique 8 secteurs (classification de spans 100% verbatim) et de `JobRequirementsHeuristic` (regex déterministe 0 ms pour Bac+X et Expérience).
```powershell
git add src/parsers/gliner_extractor.py
git commit -m "feat(parsers): extracteur zero-shot multi-secteurs GLiNER et heuristique bac/exp"
git push origin phase1_scrappe_offre
```

---

### Commit 5 : Façade d'Enrichissement (`job_enricher.py`)
* **Fichier** : `src/parsers/job_enricher.py`
* **Contenu** : Remplacement intégral de la dépendance générative Few-Shot Llama par GLiNER et l'heuristique, avec conservation stricte du schéma `JobEnrichmentOutput`.
```powershell
git add src/parsers/job_enricher.py
git commit -m "refactor(parsers): remplacer le prompting few-shot par GLiNER dans JobEnricher"
git push origin phase1_scrappe_offre
```

---

### Commit 6 : Worker d'Enrichissement par Lots (`batch_enrich_jobs.py`)
* **Fichier** : `src/pipeline/batch_enrich_jobs.py`
* **Contenu** : Passage à des lots de 25 offres (`batch_size=25`), suppression du temps de veille CPU (`sleep=0.0`), et sécurisation de la ré-indexation ChromaDB en `batch_size=1`.
```powershell
git add src/pipeline/batch_enrich_jobs.py
git commit -m "perf(pipeline): accelerer le batch worker GLiNER et securiser la re-indexation CPU"
git push origin phase1_scrappe_offre
```

---

### Commit 7 : Indexeur Vectoriel & Nettoyeur Canonique (`job_indexer.py`)
* **Fichier** : `src/pipeline/job_indexer.py`
* **Contenu** : Élimination du bruit RH/légal (`clean_job_text_for_embedding`), verrouillage du `batch_size=1` pour immunité au timeout Ollama, et point d'entrée CLI direct.
```powershell
git add src/pipeline/job_indexer.py
git commit -m "feat(pipeline): gabarit canonique epure et indexation atomique 1 par 1 anti-timeout"
git push origin phase1_scrappe_offre
```

---

### Commit 8 : Configuration et Base Vectorielle (`config.py`, `vector_store.py`, `ingest_jobs.py`)
* **Fichiers** : `src/config.py`, `src/database/vector_store.py`, `src/cli/ingest_jobs.py`
* **Contenu** : Support de `nomic-embed-text`, ajustement du timeout et ajout de l'option `--only-index` dans le CLI.
```powershell
git add src/config.py src/database/vector_store.py src/cli/ingest_jobs.py
git commit -m "feat(config): aligner le client vectoriel et enrichir le cli d'ingestion"
git push origin phase1_scrappe_offre
```

---

### Commit 9 : Scripts de Maintenance et Migrations (`scripts/`)
* **Dossier** : `scripts/`
* **Contenu** : `migrate_split_missions.py` (découpage rétroactif description/mission), `migrate_contracts_and_skills.py` (assainissement des contrats et suppression des compétences hallucinées), `test_spacy_split_preview.py`, et benchmarks.
```powershell
git add scripts/
git commit -m "feat(scripts): outillage de migration postgresql et tests de previsualisation nlp"
git push origin phase1_scrappe_offre
```

---

### Commit 10 : Suite de Tests Multi-Secteurs (`tests/test_gliner_multisector.py`)
* **Fichier** : `tests/test_gliner_multisector.py`
* **Contenu** : Validation unitaire et fonctionnelle de l'absence totale d'hallucinations sur 4 secteurs distincts (IT, Santé, Finance, BTP).
```powershell
git add tests/test_gliner_multisector.py
git commit -m "test(parsers): validation multi-secteurs et preuve anti-hallucination gliner"
git push origin phase1_scrappe_offre
```

---

### Commit 11 : Documentation Technique & Rapports d'Architecture (`docs/`)
* **Dossier** : `docs/`
* **Contenu** :
  * `phase1.md` (mise à jour)
  * `GLINER_IMPLEMENTATION_GUIDE.md` (spécification mathématique et sectorielle)
  * `RAPPORT_STRATEGIE_EXTRACTION_MISSIONS_ET_ANTI_HALLUCINATION.md`
  * `RAPPORT_ANALYSE_DESCRIPTION_VS_MISSION.md`
  * `EXPLICATION_PIPELINE_PHASE1.md`
  * `EXPLICATION_OPTIMISATION_VECTORISATION.md`
```powershell
git add docs/
git commit -m "docs: ajouter les rapports d'architecture, guides gliner et analyses anti-hallucination"
git push origin phase1_scrappe_offre
```

---

### Commit 12 : Guide Principal du Projet (`README.md`)
* **Fichier** : `README.md`
* **Contenu** : Synthèse complète du pipeline Phase 1 intégrant les logos, le tableau des membres, le schéma d'architecture en cascade, l'installation de spaCy/GLiNER et le mode d'emploi des scripts de migration.
```powershell
git add README.md
git commit -m "docs(readme): integrer l'architecture complete gliner, spacy et guides de migration"
git push origin phase1_scrappe_offre
```

---

## 🔍 Vérification Finale

Une fois tous les commits poussés, vérifiez que l'arbre de travail local est parfaitement propre et synchronisé avec GitHub :
```powershell
git status
```
*Le terminal doit afficher : `On branch phase1_scrappe_offre, your branch is up to date with 'origin/phase1_scrappe_offre', nothing to commit, working tree clean`.*

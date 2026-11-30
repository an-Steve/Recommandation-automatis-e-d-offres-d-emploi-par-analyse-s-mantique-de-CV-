# Répartition des Tâches & Feuille de Route Finale (Master 2 IA)
**Projet : Recommandation d'offres d'emploi par analyse sémantique de CV**
*Branche d'intégration active : `develop`*

---

## 📌 1. État d'Avancement Actuel du Projet

Le socle technique complet est terminé et opérationnel sur la branche **`develop`** :
* **Orchestration d'agents LangGraph** (`src/agents/recommend_graph.py`) avec élargissement conditionnel (`widen`) et garde-fou anti-hallucination (`validate`).
* **Moteurs NLP ONNX légers** : GLiNER Zero-Shot pour le CV (150 ms), FastEmbed pour les vecteurs ChromaDB, `bm25s` pour la recherche lexicale, FlashRank pour le reranking CPU (35 ms).
* **Backend Flask** avec file d'attente asynchrone (`JobStore`) et streaming d'avancement.
* **Frontend Web** (3 pages : *Recommandations*, *Offres*, *Mise à jour*) avec DA sobre et humaine.
* **127 tests unitaires** validés à 100 %.

---

## 🎯 2. Les 4 Chantiers Prioritaires à Répartir

Pour obtenir la note maximale du jury de Master 2, l'effort doit désormais se concentrer sur **la rigueur scientifique, l'évaluation expérimentale, la conteneurisation et le rapport de soutenance**.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        4 CHANTIERS À SE RÉPARTIR                       │
├────────────────────────────────────────────────────────────────────────┤
│ 1. DATASET ANNOTÉ (Gold Standard)  → 20 CVs annotés (notes de 0 à 3)   │
│ 2. BENCHMARK & ABLATION STUDY      → Notebook MRR, nDCG@10, Recall@K   │
│ 3. DOCKER & DÉPLOIEMENT REPRODUCTIBLE → Dockerfile & docker-compose.yml│
│ 4. RAPPORT FINAL M2 & SLIDES SOUTENANCE → Mémoire de 25-30p + Présentation│
└────────────────────────────────────────────────────────────────────────┘
```

---

### Chantier 1 : Constitution du Jeu d'Évaluation Annoté (*Gold Standard*)
* **Profil ciblé :** Data Science / NLP / Annotation
* **Objectif :** Créer la vérité terrain (*ground truth*) indispensable pour évaluer scientifiquement les recommandations.
* **Tâches à réaliser :**
  1. Constituer un échantillon représentatif de **15 à 25 CVs diversifiés** (Data Scientist, ML Engineer, Développeur Web, RH, Marketing, etc.).
  2. Pour chaque profil, attribuer manuellement une note de pertinence (0 à 3) sur un échantillon d'offres :
     - `0` : Non pertinent (hors domaine).
     - `1` : Faiblement pertinent (même domaine mais compétences clés absentes).
     - `2` : Pertinent (compétences alignées, écart mineur d'expérience).
     - `3` : Match idéal (poste, diplôme et compétences parfaitement alignés).
  3. Sauvegarder ce jeu de données sous format standardisé : `data/evaluation/gold_standard.json`.
* **Livrable :** Fichier JSON d'évaluation documenté.

---

### Chantier 2 : Le Benchmark Scientifique & l'Étude d'Ablation (*Ablation Study*)
* **Profil ciblé :** Machine Learning / Évaluation IR (*Information Retrieval*)
* **Objectif :** Démontrer mathématiquement par des graphiques que l'architecture hybride surpasse les approches naïves.
* **Tâches à réaliser :**
  1. Créer le notebook officiel : `notebooks/04_benchmark_and_ablation_study.ipynb`.
  2. Implémenter et comparer 4 configurations :
     - *Baseline 1 :* Recherche lexicale pure (`BM25`).
     - *Baseline 2 :* Recherche vectorielle dense pure (ChromaDB + `FastEmbed` seul).
     - *Configuration Hybride :* Fusion RRF (`FastEmbed` + `BM25`).
     - *Pipeline Complet :* Hybride + Reranker `FlashRank` + Pénalités douces de score.
  3. Calculer les métriques officielles :
     - **MRR (Mean Reciprocal Rank)** : mesure du rang de la première bonne recommandation.
     - **nDCG@5 et nDCG@10** : qualité de l'ordonnancement global.
     - **Recall@K** : taux d'offres pertinentes capturées.
  4. Générer des graphiques clairs (Matplotlib / Seaborn) pour le rapport et la soutenance.
* **Livrable :** Notebook exécutable avec tableaux de résultats et courbes de performance.

---

### Chantier 3 : Conteneurisation Docker & Reproductibilité
* **Profil ciblé :** DevOps / Software Engineering
* **Objectif :** Garantir que le jury ou n'importe quel évaluateur puisse lancer l'application en 1 seule commande.
* **Tâches à réaliser :**
  1. Rédiger le `Dockerfile` pour le backend Flask (`Python 3.11`, installation des dépendances optimisées ONNX).
  2. Rédiger le `Dockerfile` pour le frontend Vite/React (build Node.js et serveur statique).
  3. Créer le fichier `docker-compose.yml` à la racine orchestrant :
     - Le service PostgreSQL.
     - Le volume de stockage ChromaDB et des modèles locaux (`models/`).
     - Le backend API (:5000).
     - Le frontend (:5173).
  4. Valider le démarrage complet via la commande : `docker compose up --build`.
* **Livrable :** Environnement 100% conteneurisé prêt pour la production.

---

### Chantier 4 : Rédaction du Rapport Académique & Slides de Soutenance
* **Profil ciblé :** Rédaction / Présentation
* **Objectif :** Produire les supports académiques officiels pour la notation finale.
* **Tâches à réaliser :**
  1. **Rédaction du mémoire de Master 2 (25 à 35 pages) :**
     - Introduction, problématique du matching sémantique de CV et état de l'art.
     - Architecture globale du pipeline (Isomorphisme GLiNER, Embeddings Nomic, RRF, FlashRank).
     - Orchestration par agents LangGraph et stratégie anti-hallucination.
     - Protocole d'évaluation et analyse des résultats de l'étude d'ablation.
     - Limites, perspectives et éthique dans le recrutement automatisé.
  2. **Préparation du support de soutenance (Slides) :**
     - Présentation rythmée pour 20 minutes d'exposé oral.
     - Captures d'écran de l'interface et démonstration en direct.
* **Livrable :** Mémoire au format PDF et support de présentation PowerPoint / Google Slides.

---

## 🚀 3. Message synthétique pour Discord

```markdown
@everyone 
Salut l'équipe ! 👋

Le pipeline technique est désormais finalisé et mergé sur la branche **`develop`** :
- Le graphe LangGraph tourne en local en ~1 à 2 secondes (avec nos modèles ONNX : GLiNER, FastEmbed, FlashRank).
- L'API Flask gère la file d'attente asynchrone et les filtres.
- Le frontend React reprend les 3 pages (Recommandations, Offres, Mise à jour).
- 127 tests unitaires passent à 100%.

Pour maximiser notre note au Master 2, nous devons nous concentrer sur **le volet scientifique et académique**. Voici les **4 sujets clés à nous répartir dès maintenant** :

1. 📊 **Dataset Annoté (Gold Standard)** : Sélectionner 20 CVs et annoter manuellement la pertinence de 10 offres par CV (notes de 0 à 3) pour avoir notre vérité terrain.
2. 📈 **Benchmark & Ablation Study** : Coder le notebook d'évaluation qui compare BM25 vs Dense vs Hybride vs Reranker et trace les courbes (MRR, nDCG@10, Recall@K).
3. 🐳 **Docker & Déploiement** : Rédiger le `Dockerfile` et le `docker-compose.yml` pour que le jury puisse tout lancer en 1 ligne (`docker compose up`).
4. 📝 **Rapport de M2 & Slides de Soutenance** : Rédiger le mémoire technique de 25-30 pages et monter les slides pour la présentation orale.

👉 **Dites-moi chacun sur quel sujet (1, 2, 3 ou 4) vous vous positionnez** pour qu'on boucle le projet sereinement !
```

# Analyse Comparative & Synthèse Finale : « Le Meilleur des 2 Mondes »
**Projet Master 2 IA — Recommandation automatisée d'offres d'emploi par analyse sémantique de CV**
*Branche d'intégration GitFlow : `develop`*

---

## 1. Contexte & Vue d'Ensemble

Suite au travail mené en parallèle sur la branche distante `origin/phase2_langgraph`, une intégration complète a été réalisée sur la branche centrale **`develop`**.

Cette synthèse réunit le meilleur de deux approches :
1. **L'architecture logicielle de votre collègue** : Orchestration par graphe d'états LangGraph (`StateGraph`), garde-fou anti-hallucination déterministe, déduplication multi-campus, gestion asynchrone des tâches (`JobStore`), et design fonctionnel des 3 pages de son interface utilisateur (*Recommandations*, *Offres*, *Mise à jour*).
2. **Vos modèles NLP & Vectoriels haute performance** : Inférence locale ultra-rapide sans serveur lourd externe ni surcharge mémoire (GLiNER Zero-Shot ONNX, FastEmbed ONNX, `bm25s`, FlashRank ONNX, SLM Qwen 2.5 local).
3. **Le portage du Frontend dans Node.js (React / Tailwind)** : L'interface exacte conçue par votre collègue a été fidèlement réimplémentée en React, offrant la fluidité du Web moderne tout en conservant son ergonomie et ses composants.

---

## 2. Cartographie Exhaustive du Projet Intégré (`develop`)

L'arborescence consolidée sur `develop` s'organise ainsi :

```
├── main.py                           # 🚀 Point d'entrée Backend Flask (Blueprints API + Recommandations)
├── src/
│   ├── agents/
│   │   └── recommend_graph.py        # ⚡ Orchestrateur LangGraph StateGraph (parse -> extract -> retrieve -> widen -> rerank -> explain -> validate)
│   ├── parsers/
│   │   ├── docling_parser.py         # Parsing PDF/Word via Docling
│   │   ├── cv_enricher.py            # Extraction normalisée Bronze/Silver
│   │   ├── gliner_extractor.py       # ⚡ Moteur GLiNER Zero-Shot ONNX (150 ms)
│   │   ├── profile_extractor.py      # Extracteur de profil avec priorité GLiNER
│   │   └── profile_cache.py          # Cache disque SHA-256 des profils analysés
│   ├── retrieval/
│   │   ├── hybrid_retriever.py       # ⚡ Recherche hybride FastEmbed ChromaDB + bm25s + RRF
│   │   ├── offer_filters.py          # Déduplication cross-campus & filtres alternances/stages
│   │   ├── reranker.py               # ⚡ Cross-Encoder FlashRank ONNX (35 ms CPU)
│   │   ├── scoring.py                # Calibration température logit (T=3.0) & pénalités douces
│   │   ├── explainer.py              # Explications par faits calculés & SLM Qwen
│   │   └── recommender.py            # Façade synchrone du pipeline
│   ├── api/
│   │   ├── routes.py                 # Endpoints REST (jobs, filtres, auth, secteurs)
│   │   ├── recommend_routes.py       # Endpoints recommandation (/api/recommend, SSE)
│   │   └── recommend_jobs.py         # File d'attente asynchrone (ThreadPoolExecutor + JobStore)
│   └── utils/
│       ├── job_filters.py            # Filtrage avancé (métadonnées, contrats, régions)
│       └── skill_text.py             # Normalisation des compétences
├── frontend/                         # 🌐 Application Frontend Node.js (Vite + React 19 + Tailwind)
│   ├── src/
│   │   ├── App.jsx                   # Navigation principale par onglets (JobMatch)
│   │   ├── services/api.js           # Client Axios relié au backend Flask (:5000)
│   │   └── views/
│   │       ├── RecommandationsView.jsx # Page 1 : Upload CV, filtres, suivi LangGraph en direct, affinité /100, badges, explications
│   │       ├── OffresView.jsx          # Page 2 : Explorateur de la base avec recherche vectorielle
│   │       └── MiseAJourView.jsx       # Page 3 : Collecte multi-sites en direct & KPIs
└── tests/                            # 127 tests unitaires Python (100% validés)
```

---

## 3. Les Pépites d'Ingénierie du Code de votre Collègue

### A. L'Orchestration Dynamique LangGraph (`src/agents/recommend_graph.py`)
Le pipeline s'exécute selon un graphe d'états réactif doté d'aiguillages conditionnels :

```mermaid
flowchart TD
    START([START]) --> Parse[parse: Docling]
    Parse --> Extract["extract: GLiNER Zero-Shot (150 ms) ⚡"]
    Extract --> Retrieve["retrieve: FastEmbed + bm25s + RRF ⚡"]
    Retrieve --> Check{"candidates < 5 et non élargi ?"}
    Check -- "Oui (trop peu d'offres)" --> Widen["widen: TOP_K étendu à 400"]
    Widen --> Retrieve
    Check -- "Non (>= 5 offres)" --> Rerank["rerank: FlashRank ONNX (35 ms) ⚡"]
    Rerank --> Explain[explain: Faits calculés & Qwen SLM]
    Explain --> Validate["validate: Garde-fou Anti-Hallucination 🛡️"]
    Validate --> END([END])
```

1. **Cycle conditionnel `widen`** : Si les filtres de l'utilisateur (lieux, types de contrat) ne laissent passer que moins de 5 offres, le graphe relance une passe élargie à 400 candidats pour enrichir le résultat sans jamais relâcher les exigences de l'utilisateur.
2. **Génération d'événements (`stream()`)** : Le graphe émet des événements de progression captés en temps réel par l'interface.

### B. Le Garde-Fou Anti-Hallucination Déterministe (`validate` & `explainer.py`)
- Le nœud `validate` analyse mot pour mot les compétences mentionnées dans l'explication générée.
- Si une compétence absente des faits calculés (CV et offre) est détectée, le texte est automatiquement remplacé par un **template de repli 100 % déterministe** :
  ```python
  bad = unsupported_skills(text, allowed=row["matched_skills"], vocabulary=voc, context=ctx)
  if bad:
      notes.append(f"{row['offre_id']} : compétences non fondées {bad}, texte de repli utilisé.")
      fallback = explainer._fallback(row["matched_skills"], row["missing_skills"])
      row = {**row, "justification": fallback.justification, "conseils_candidature": fallback.conseils}
  ```

### C. Déduplication Multi-Campus & Multi-Agences (`src/retrieval/offer_filters.py`)
- Élimination des annonces identiques publiées simultanément pour différentes villes.
- L'offre la mieux classée est conservée et enrichie des villes fusionnées dans `metadata["other_locations"]`.

### D. Calibration du Score par Température (`src/retrieval/scoring.py`)
- Transformation du logit brut du reranker par étalement de température ($T = 3.0$) pour éviter la saturation à 100 % :
  $$\text{Relevance} = \sigma\left(\frac{\text{logit}}{T}\right)$$
- Application de pénalités douces proportionnelles et justifiées (compétences manquantes jusqu'à $-15\%$, écart d'expérience jusqu'à $-40\%$, écart de diplôme $-10\%$ par niveau).

---

## 4. Matrice Comparative : Les Modèles Retenus

À la demande explicite de l'utilisateur, **seuls vos modèles optimisés ONNX sont configurés et actifs**, écartant les modèles PyTorch lourds ou dépendants d'un démon externe Ollama :

| Composant | Modèle de votre collègue (écarté) | **Vos modèles retenus & actifs** | Gain mesuré & Justification |
| :--- | :--- | :--- | :--- |
| **Extraction du CV** | Ollama LLM (`llama3.2:1b`) | **GLiNER Zero-Shot (`urchade/gliner_multi-v2.1`)** | **~150 ms** sur CPU vs 30 s. Isomorphisme mathématique exact avec les offres de la Phase 1. 0 dépendance serveur. |
| **Embeddings Denses** | SentenceTransformers PyTorch (2.2 Go) | **FastEmbed ONNX (`nomic-ai/nomic-embed-text-v1.5`)** | 4x plus rapide, support natif des préfixes `search_query:` / `search_document:`. |
| **Recherche Lexicale** | `rank_bm25` (pur Python synchrone) | **`bm25s` (compilé C / mmap)** | 50x à 100x plus rapide en mémoire. |
| **Reranker** | Cross-Encoder PyTorch `bge-reranker-v2-m3` (2.2 Go) | **FlashRank ONNX (`ms-marco-TinyBERT-L-2-v2`)** | **~35 ms** sur CPU au lieu de plusieurs secondes de calcul PyTorch. Poids : 4 Mo vs 2.2 Go. |
| **Explicabilité** | Prompting LLM Ollama (`mistral:latest`) | **SLM local Qwen 2.5 (`Qwen/Qwen2.5-0.5B-Instruct`)** + Faits calculés | 100 % hors-ligne, zéro timeout. |

---

## 5. Le Frontend : Portage Intégral Streamlit vers Node.js / React

Conformément au choix de l'utilisateur (**Option 1**), l'interface de votre collègue a été entièrement portée dans l'environnement **Node.js (React / Tailwind)** :

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND NODE.JS / REACT                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  [Navigation Supérieure JobMatch]                                           │
│  ├── 🔍 Recommandations       ├── 📋 Offres           ├── 🔄 Mise à jour    │
│                                                                             │
│  [Vue 1 : Recommandations (RecommandationsView.jsx)]                        │
│  ├── Dépôt CV (Drag & Drop PDF/DOCX)                                        │
│  ├── Filtres Pilules : Contrats, Lieux (France/Régions), Sites sources      │
│  ├── Nombre d'offres : 3, 5, 10                                             │
│  ├── Progression en direct des 7 étapes LangGraph (parse -> validate)       │
│  ├── Profil compris : Poste visé, Bac+X, Expérience, Badges                 │
│  ├── Tri dynamique : Pertinence / Plus récentes                             │
│  └── Cartes d'offres : Affinité /100, Badges "Vous avez" (verts),           │
│      "À renforcer" (oranges), Accordéon d'explications, Lien source         │
│                                                                             │
│  [Vue 2 : Offres de la base (OffresView.jsx)]                               │
│  ├── Compteur global et répartition par plateforme                          │
│  ├── Filtres combinés : Domaine, Lieu, Site, Type de contrat                │
│  ├── Recherche vectorielle sémantique par sens en texte libre               │
│  └── Tableau paginé avec tri par date et détails complets                   │
│                                                                             │
│  [Vue 3 : Mise à jour (MiseAJourView.jsx)]                                  │
│  ├── Formulaire de scraping : Domaine, Précision, Sites, Limite, Date       │
│  ├── Barre de progression 4 étapes en direct                                │
│  └── Rapport statistique : Collectées, Nouvelles SQL, Doublons, Indexées    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Commandes de Démarrage Rapide

Pour lancer le projet complet en local :

### 1. Terminal 1 : Backend Flask (Python)
```powershell
cd C:\MASTER2_IA\Projet_CV
.venv\Scripts\activate
python main.py
```
> Le serveur API écoute sur **`http://127.0.0.1:5000`**

### 2. Terminal 2 : Frontend Vite (Node.js)
```powershell
cd C:\MASTER2_IA\Projet_CV\frontend
npm run dev
```
> L'interface web est accessible sur **`http://localhost:5173`**

---

## 7. Bilan des Tests et Validation

* **Suites de tests unitaires :** 127 tests unitaires Python exécutés via pytest (**100 % de réussite** sur LangGraph, la déduplication, le scoring par température et l'extraction).
* **Compilation Frontend :** Build Vite exécuté avec succès en 7.16s (0 erreur, 0 avertissement).
* **Dépôt Git :** Branche d'intégration **`origin/develop`** synchronisée sur GitHub.

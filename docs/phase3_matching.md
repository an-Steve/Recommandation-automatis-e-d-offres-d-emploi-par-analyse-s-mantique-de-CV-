# Guide de Réalisation — Phase 3 : Moteur de Matching Hybride, Re-Ranking & Explicabilité IA
> Projet Master 2 IA — Système Universel de Recommandation de Recrutement

Ce document résume l'architecture, l'implémentation, les résultats et les métriques de validation de la **Phase 3** :
1. **Étage 1 : Filtres d'Éligibilité Déterministes** (`[Type de Contrat + Secteur/Domaine]`).
2. **Étage 2 : Double Récupération Hybride** (Dense FastEmbed 768d + Sparse `bm25s` en matrices creuses NumPy/SciPy).
3. **Étage 3 : Recouvrement des Compétences & Fusion Mathématique RRF** (`SkillMatcher` + Reciprocal Rank Fusion $k=60$).
4. **Étage 4 : Re-Ranking Cross-Encoder & Explicabilité IA** (FlashRank ONNX 3.26 Mo + SLM Conversationnel Local `Qwen/Qwen2.5-0.5B-Instruct`).

---

## 1. Architecture des Fichiers de la Phase 3

```
Projet_CV/
├── src/
│   ├── matching/
│   │   ├── __init__.py
│   │   ├── schemas.py              # Modèles Pydantic v2 (JobRecommendation, RecommendationResult)
│   │   ├── filters.py              # Étage 1 : Filtres déterministes et repli adaptatif
│   │   ├── bm25_index.py           # Étage 2B : Index lexical persistant mmap via bm25s
│   │   ├── skill_matcher.py        # Étage 3 : Recouvrement Jaccard, Recall & détection des Skill Gaps
│   │   ├── rrf_fusion.py           # Étage 3 : Fusion de rangs Reciprocal Rank Fusion (k=60)
│   │   ├── reranker.py             # Étage 4 : Cross-Encoder FlashRank ONNX distillé (3.26 Mo)
│   │   ├── hybrid_engine.py        # Orchestrateur central recommend_jobs_for_candidate()
│   │   └── explainer.py            # Étage 4 : Audit RH piloté par le SLM local Qwen 2.5
├── scripts/
│   ├── run_matching_demo.py        # Démonstrateur interactif CLI sur un CV réel
│   └── batch_match_candidates.py   # Benchmark offline et catalogue des 66 candidats
└── tests/
    ├── test_filters.py             # Validation des filtres d'éligibilité
    ├── test_bm25_index.py          # Validation de l'index bm25s (< 5 ms)
    ├── test_skill_matcher.py       # Validation de Jaccard, des alias et de la fusion RRF
    ├── test_hybrid_engine.py       # Test d'intégration bout-en-bout du pipeline hybride
    └── test_explainer.py           # Validation de l'explicabilité et du SLM Qwen 2.5
```

---

## 2. Déroulement de l'Entonnoir de Matching (4 Niveaux)

```mermaid
flowchart TD
    subgraph IN["1. Profil Candidat Normalisé (CandidateProfile)"]
        CAND["Candidat\n• Contrat: Alternance / Stage / CDI...\n• Secteur: it_data / Droit / Finance...\n• Hard Skills (GLiNER multi-v2.1)\n• Vecteur 768d (FastEmbed ONNX)"]
    end

    subgraph N1["Niveau 1 : Filtres d'Éligibilité (0 ms)"]
        CAND --> FILTERS["Hard Filters Structuraux\n• Type de Contrat\n• Secteur / Domaine Métier"]
        FILTERS --> POOL["Pool d'Offres Éligibles\n(Isolation stricte : 0 CDI pour un stagiaire)"]
    end

    subgraph N2["Niveau 2 : Double Récupération Hybride (15 ms)"]
        POOL --> DENSE["A. Dense Retrieval (ChromaDB HNSW)\nSimilarité Cosinus 768d FastEmbed"]
        POOL --> BM25["B. Sparse Retrieval (bm25s)\nIndex Lexical mmap < 2 Mo RAM"]
    end

    subgraph N3["Niveau 3 : Fusion RRF & Recouvrement Compétences (1 ms)"]
        DENSE & BM25 --> RRF["Fusion Mathématique RRF (k=60)\nCombinaison sans biais d'échelle"]
        CAND --> SKILLS["Recouvrement Compétences (SkillMatcher)\nRecall + Jaccard + Résolution d'alias"]
        RRF & SKILLS --> TOP20["Top-20 Offres Présélectionnées"]
    end

    subgraph N4["Niveau 4 : Re-Ranking & Explicabilité Conversationnelle"]
        TOP20 --> FLASHRANK["Cross-Encoder FlashRank ONNX (3.26 Mo)\nAttention croisée fine Candidat ↔ Offre"]
        FLASHRANK --> EXPLAINER["Module d'Explicabilité IA\n• Identification des Forces & Skill Gaps\n• SLM Local Qwen 2.5 0.5B (Audit RH rédigé)"]
        EXPLAINER --> OUTPUT["RecommendationResult (UI / JSON)"]
    end
```

---

## 3. Résultats du Benchmark Offline sur les 66 Candidats Réels

L'exécution complète du script [`batch_match_candidates.py`](file:///C:/MASTER2_IA/Projet_CV/scripts/batch_match_candidates.py) sur l'intégralité du dataset donne les résultats scientifiques suivants :

* **Nombre de profils candidats évalués** : **66 / 66 (100%)**
* **Offres réelles en base de données** : **829 offres actives**
* **Recommandations produites** : **211 recommandations ciblées**
* **Taux de conformité stricte du contrat** : **100.0%** (aucun candidat en alternance ou stage n'a reçu d'offre en CDI ou CDD non adaptée)
* **Score moyen d'adéquation composite** : **38.1%** (reflétant la diversité des métiers du dataset Kaggle face à un catalogue axé IT/Data et Gestion)
* **Sauvegarde des livrables** :
  - `data/processed/recommendations/catalogue_recommandations_66_candidats.json`
  - `data/processed/recommendations/synthese_evaluation_phase3.md`

---

## 4. Bilan des Performances & Empreinte Ressources

| Composant | Moteur Technique | Latence / Empreinte |
|---|---|---|
| **Filtres d'éligibilité** | Algorithme ensembliste Python | **< 1 ms** |
| **Index Lexical** | `bm25s` (matrices creuses SciPy/NumPy) | **3.38 ms** par requête (< 2 Mo RAM) |
| **Index Vectoriel** | ChromaDB HNSW (FastEmbed 768d) | **~20 ms** |
| **Fusion de Rangs** | Reciprocal Rank Fusion ($k=60$) | **< 0.1 ms** |
| **Re-Ranking Cross-Encoder** | FlashRank ONNX distillé (`TinyBERT`) | **~12 ms** (poids : **3.26 Mo**) |
| **SLM Conversationnel Local** | `Qwen/Qwen2.5-0.5B-Instruct` | **~100% hors-ligne, zéro serveur externe** |

---

## 5. Validation des 5 Suites de Tests Automatisés

Toutes les suites de tests de la Phase 3 passent à **100%** :
1. [`tests/test_filters.py`](file:///C:/MASTER2_IA/Projet_CV/tests/test_filters.py) : Normalisation, inférence de domaine et assouplissement adaptatif.
2. [`tests/test_bm25_index.py`](file:///C:/MASTER2_IA/Projet_CV/tests/test_bm25_index.py) : Indexation des 829 offres, rechargement mmap et masque d'éligibilité.
3. [`tests/test_skill_matcher.py`](file:///C:/MASTER2_IA/Projet_CV/tests/test_skill_matcher.py) : Résolution d'alias (`k8s` $\leftrightarrow$ `Kubernetes`), calcul des Skill Gaps et formule RRF.
4. [`tests/test_hybrid_engine.py`](file:///C:/MASTER2_IA/Projet_CV/tests/test_hybrid_engine.py) : Intégration complète bout-en-bout (Alternant et Data Scientist CDI).
5. [`tests/test_explainer.py`](file:///C:/MASTER2_IA/Projet_CV/tests/test_explainer.py) : Génération d'audit conversationnel par Qwen 2.5 et rapport Markdown.

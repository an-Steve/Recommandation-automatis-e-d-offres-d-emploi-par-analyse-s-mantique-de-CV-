# 📑 Plan d'Implémentation Phase 3 : Moteur de Matching Hybride Ultra-Optimisé & Explicabilité IA
> **Master 2 Intelligence Artificielle** — *Système Universel de Recommandation de Recrutement*  
> **Branche Git active** : `phase3_matching`

---

## 🎯 Objectif & Vision Produit de la Phase 3

L'objectif de cette phase est de concevoir et d'implémenter un **Moteur de Matching Hybride Multi-Niveaux** reliant les profils candidats aux **829 offres d'emploi réelles** (Phase 1).

Le moteur est conçu selon une **Architecture Duale** :
1. **Mode Service Temps Réel (Prêt pour l'Interface UI de la Phase 4)** : Un utilisateur dépose son CV au format PDF ➔ Extraction instantanée ➔ Matching hybride en **< 50 ms** ➔ Affichage dynamique du Top-5 des offres les plus pertinentes avec explicabilité et Skill Gaps.
2. **Mode Benchmark Offline (Validation Scientifique Master 2)** : Appariement par lot des **66 CVs réels du dataset** contre les 829 offres ➔ Génération d'un catalogue complet d'évaluation, mesure des métriques IR (MRR, Top-K, taux de couverture) et audit de robustesse à 100%.

```mermaid
sequenceDiagram
    autonumber
    actor User as Utilisateur / Candidat
    participant UI as Interface Web (Streamlit / FastAPI)
    participant P2 as Pipeline Ingestion (Docling + GLiNER)
    participant P3 as Moteur Hybride (src/matching/)
    participant DB as Bases (PostgreSQL + ChromaDB + bm25s)

    User->>UI: Dépose son CV (PDF)
    UI->>P2: Ingestion & Extraction (Nom, Compétences, Contrat, Secteur)
    P2-->>UI: Profil structuré CandidateProfile
    UI->>P3: recommend_jobs_for_candidate(candidate_profile, top_k=5)
    P3->>DB: Étage 1 : Filtres stricts (Contrat + Secteur)
    P3->>DB: Étage 2 : Recherche Dense (ChromaDB) + Sparse (bm25s)
    P3->>P3: Étage 3 : Fusion RRF + Score Recouvrement Jaccard
    P3->>P3: Étage 4 : Re-ranking FlashRank (4 Mo) + Skill Gaps
    P3-->>UI: Top-5 Offres détaillées + Fiche d'explicabilité
    UI-->>User: Affichage instantané (< 50 ms) des offres et conseils de formation
```

---

## 🏗️ Architecture du Pipeline en 4 Niveaux (Entonnoir de Recrutement)

```mermaid
flowchart TD
    subgraph IN["1. Profil Candidat Normalisé (Pydantic v2)"]
        CAND["Candidat\n• Contrat: Alternance / Stage / CDI / CDD / Indifférent\n• Secteur / Domaine: it_data / Droit / Finance...\n• Hard & Soft Skills (GLiNER multi-v2.1)\n• Vecteur Canonique 768d (FastEmbed ONNX)"]
    end

    subgraph N1["Niveau 1 : Filtres d'Éligibilité Déterministes (0 ms)"]
        CAND --> FILTERS["Hard Filters Structuraux\n1. Type de Contrat (Alternance, Stage, CDI...)\n2. Secteur / Domaine Métier (it_data, finance...)\n(Bac+X & Expérience traités en pondération douce)"]
        FILTERS --> POOL["Pool d'Offres Éligibles\n(~100 à 300 offres ciblées)"]
    end

    subgraph N2["Niveau 2 : Double Récupération Hybride Dense + Sparse (15 ms)"]
        POOL --> DENSE["A. Dense Retrieval (ChromaDB HNSW)\nSimilarité Cosinus 768d FastEmbed\n➔ Top-30 Sémantique Globale"]
        POOL --> BM25["B. Sparse Retrieval (bm25s via NumPy/SciPy)\nIndex Lexical 500x plus rapide\n➔ Top-30 Acronymes & Mots-clés"]
    end

    subgraph N3["Niveau 3 : Fusion RRF & Recouvrement Compétences (2 ms)"]
        DENSE & BM25 --> RRF["Fusion RRF (Reciprocal Rank Fusion)\nCombinaison robuste des rangs sans poids magiques"]
        CAND --> SKILLS["Recouvrement Compétences (Style Resume-Matcher)\nJaccard pondéré + Rappel des Hard Skills requises"]
        RRF & SKILLS --> CANDIDATES_TOP20["Top-20 Offres Présélectionnées"]
    end

    subgraph N4["Niveau 4 : Re-Ranking Cross-Encoder & Explicabilité XAI (20 ms)"]
        CANDIDATES_TOP20 --> FLASHRANK["Cross-Encoder FlashRank ONNX (4 Mo)\nAttention croisée fine Candidat ↔ Offre\n➔ Top-5 / Top-10 Recommandations Finales"]
        FLASHRANK --> EXPLAINER["Module d'Explicabilité (XAI)\n• Compétences communes validées (Forces)\n• Skill Gaps (lacunes techniques à combler)\n• Recommandations d'évolution personnalisées"]
        EXPLAINER --> REPORT["Rapport de Recommandation Structuré\n(JSON + Markdown pour l'UI)"]
    end
```

---

## 🔬 1. Justification Scientifique & Alignement RecSys (Master 2 IA)

### A. Pourquoi retirer le Bac+X des filtres durs au profit de `[Contrat + Secteur]` ?
1. **Faux Négatifs massifs du diplôme** : Plus de 50% des offres réelles scrapées ne renseignent pas formellement de niveau de diplôme (`Bac+5`, etc.) ou utilisent des formulations vagues (*"Formation supérieure"*). Un filtre dur sur `Bac+X` éliminerait arbitrairement des opportunités idéales.
2. **Le diplôme en pondération douce (Soft Feature)** : Le niveau d'études intervient comme un bonus/malus modéré dans l'évaluation globale sans être éliminatoire.
3. **Le duo `[Contrat + Secteur]` est absolu** :
   - Un candidat en recherche d'**Alternance** ou de **Stage** ne peut légalement pas signer un **CDI**.
   - Un profil **Juridique / Droit** ne doit pas recevoir d'offres en **DevOps Cloud**, réduisant immédiatement l'espace de recherche et le coût CPU.

### B. Pourquoi `bm25s` plutôt que `rank-bm25` ?
* Référence : *arXiv:2407.03618 (Xing Han Lù, 2024)*.
* Utilise des matrices creuses SciPy et NumPy pré-compilées.
* **500x plus rapide**, consomme **< 2 Mo de RAM** pour 829 offres, et supporte la persistance sur disque avec `mmap`.

### C. Pourquoi `FlashRank` plutôt qu'un Cross-Encoder PyTorch standard ?
* Référence : *PrithivirajDamodaran/FlashRank*.
* Un Cross-Encoder PyTorch (ex: `cross-encoder/ms-marco-MiniLM-L-6-v2`) pèse ~500 Mo et mobilise 1.5 Go de RAM.
* `FlashRank` tourne directement sur **ONNX Runtime C++** avec un modèle distillé de **seulement 4 Mo** (`ms-marco-TinyBERT-L-2-v2`).
* Inférence CPU ultra-rapide (**~10-15 ms** pour 20 offres).

### D. Pourquoi la fusion mathématique RRF (*Reciprocal Rank Fusion*) ?
Plutôt que d'additionner des scores avec des poids arbitraires nécessitant un calibrage manuel complexe, l'algorithme RRF (standard utilisé par Elasticsearch et Azure AI Search) combine les rangs de façon invariante à l'échelle :

$$RRF\_Score(d) = \sum_{m \in \{\text{Dense}, \text{BM25}\}} \frac{1}{k + \text{rank}_m(d)} \quad (\text{avec } k=60)$$

---

## 🏛️ 2. Architecture Modulaire des Fichiers (Phase 3)

```
src/
├── config.py                         # Paramètres de matching, seuils et chemins d'index
├── matching/
│   ├── __init__.py
│   ├── schemas.py                    # Schémas de résultat (JobRecommendation, RecommendationResult)
│   ├── filters.py                    # Étage 1 : Filtres stricts (type_contrat, secteur_cible)
│   ├── bm25_index.py                 # Étage 2B : Index lexical persistant via bm25s
│   ├── skill_matcher.py              # Étage 3 : Recouvrement Jaccard & détection des Skill Gaps
│   ├── rrf_fusion.py                 # Étage 3 : Fusion mathématique Reciprocal Rank Fusion
│   ├── reranker.py                   # Étage 4 : Re-ranking ultra-rapide FlashRank ONNX (4 Mo)
│   ├── hybrid_engine.py              # Service central stateless recommend_jobs_for_candidate()
│   └── explainer.py                  # Étage 4 : Générateur de diagnostic RH & explicabilité
scripts/
├── run_matching_demo.py              # Démonstration interactive CLI sur un CV ou profil unitaire
├── batch_match_candidates.py         # Benchmark offline sur les 66 candidats (Catalogue complet)
└── evaluate_matching_metrics.py      # Protocole d'évaluation scientifique (MRR, Top-K, Ablation study)
tests/
├── test_filters.py                   # Tests des filtres d'éligibilité (contrat & secteur)
├── test_bm25_index.py                # Tests d'indexation et recherche bm25s (< 2 ms)
├── test_skill_matcher.py             # Tests du calcul Jaccard et extraction des lacunes
├── test_hybrid_engine.py             # Test d'intégration bout-en-bout du pipeline hybride
└── test_explainer.py                 # Test de validation du rapport d'explicabilité
```

---

## 📋 3. Déroulement Pas-à-Pas de l'Implémentation

### Étape 1 : Filtres d'Éligibilité (`filters.py`) & Indexation Lexicale `bm25s` (`bm25_index.py`)
1. **Filtres d'Éligibilité (`src/matching/filters.py`)** :
   - Filtrage strict sur le `type_contrat` (`Alternance`, `Stage`, `CDI`, `CDD`, `Indifférent`).
   - Filtrage sur le `secteur` / `domaine_cible` (`it_data`, `rh`, `finance`, etc.).
   - Support d'un mode permissif (fallback automatique si moins de 3 offres éligibles).
2. **Indexation `bm25s` (`src/matching/bm25_index.py`)** :
   - Installation de `bm25s`.
   - Construction d'un index sparse persistant sauvegardé sur disque.
   - Tokenisation française légère (minuscules, suppression de la ponctuation).

### Étape 2 : Recouvrement de Compétences (`skill_matcher.py`) & Fusion RRF (`rrf_fusion.py`)
1. **Recouvrement des Compétences & Skill Gaps (`src/matching/skill_matcher.py`)** :
   - Normalisation insensible à la casse des entités GLiNER.
   - Calcul de l'intersection : $S_{\text{match}} = S_{\text{candidat}} \cap S_{\text{offre}}$.
   - Détection des **Skill Gaps** : $S_{\text{gap}} = S_{\text{offre}} \setminus S_{\text{candidat}}$.
   - Calcul du score de couverture / rappel :
     $$\text{Recall}_{\text{skills}} = \frac{|S_{\text{match}}|}{|S_{\text{offre}}|}$$
2. **Fusion RRF (`src/matching/rrf_fusion.py`)** :
   - Agrégation des rangs ChromaDB (Dense) et `bm25s` (Sparse).
   - Intégration du score de compétences pour sélectionner le Top-20 le plus qualifié.

### Étape 3 : Re-Ranking FlashRank ONNX (`reranker.py`) & Orchestrateur (`hybrid_engine.py`)
1. **Re-ranker FlashRank (`src/matching/reranker.py`)** :
   - Installation de `flashrank`.
   - Chargement du modèle ONNX optimisé CPU (4 Mo).
   - Inférence croisée sur les 20 meilleures offres pour extraire le Top-5 final.
2. **Orchestrateur Hybride (`src/matching/hybrid_engine.py`)** :
   - Implémentation du point d'entrée unifié :
     ```python
     def recommend_jobs_for_candidate(
         candidate: CandidateProfile, 
         top_k: int = 5
     ) -> RecommendationResult:
     ```
   - Prêt pour être importé directement par l'interface UI (Phase 4).

### Étape 4 : Diagnostic d'Explicabilité (`explainer.py`), Benchmark Offline & Tests
1. **Module d'Explicabilité (`src/matching/explainer.py`)** :
   - Fiche d'audit détaillée par recommandation (forces, faiblesses, conseils RH).
2. **Benchmark Offline (`scripts/batch_match_candidates.py`)** :
   - Exécution du matching sur les **66 CVs du dataset** et sauvegarde des recommandations au format JSON.
3. **Suites de Tests & Métriques (`tests/` & `evaluate_matching_metrics.py`)** :
   - Mesure du MRR, Top-1, Top-3, Top-5 et validation de latence (< 50 ms).

---

## ⚡ 4. Bilan des Performances & Empreinte Ressources

| Métrique | Cible / Résultat attendu |
|---|---|
| **Temps d'exécution total / Candidat** | **< 50 ms** sur CPU standard |
| **Mémoire RAM additionnelle** | **< 30 Mo** (bm25s sparse + FlashRank ONNX 4 Mo) |
| **Taille modèle disque** | **~4 Mo** (FlashRank TinyBERT) |
| **Zéro dépendance lourde** | Pas de serveur Java, pas de surcharge PyTorch |
| **Explicabilité** | 100% déterministe et vérifiable sans hallucination |
| **Compatibilité UI Phase 4** | Point d'entrée unique temps réel `recommend_jobs_for_candidate()` |

# 📑 Plan d'Implémentation Phase 2 : Parsing de CV & Matching Sémantique Explicable
> **Master 2 Intelligence Artificielle** — *Système Universel de Recommandation de Recrutement*

---

## 🎯 Objectif de la Phase 2

Transformer des CVs réels au format PDF en profils candidats normalisés, enrichis par extraction d'entités Zero-Shot (GLiNER) et vectorisés de manière **strictement symétrique** aux offres d'emploi pour permettre un matching sémantique cosinus couplé à un re-ranking explicable.

```mermaid
flowchart TD
    subgraph INGESTION["1. Ingestion & Conversion Documentaire"]
        PDF["CVs Candidats (PDF)\nDataset amineipad/resumecv-dataset"] --> DOCLING["Docling 2.135.0 (IBM Research)\nLayout Analysis & Reading Order"]
        DOCLING --> MD["Markdown Structuré\n(# Titres, Sections, Puces)"]
    end

    subgraph STRUCT["2. Normalisation Pydantic & Zero-Shot NER"]
        MD --> SEC_SPLIT["Découpeur de Sections\n(Expériences, Formations, Compétences)"]
        SEC_SPLIT --> HEUR_CAND["Heuristiques Déterministes\n(Bac+X, Années d'Expérience, Coordonnées)"]
        SEC_SPLIT --> GLIN_CAND["GLiNER Zero-Shot (multi-v2.1)\nOntologie 8 Secteurs (Hard & Soft Skills)"]
        HEUR_CAND --> PYD["Pydantic Schema : CandidateProfile"]
        GLIN_CAND --> PYD
    end

    subgraph EMBED["3. Symétrie Canonique & Vectorisation"]
        PYD --> CANON_CAND["Gabarit Canonique Symétrique\n[POSTE VISÉ] [COMPÉTENCES] [MISSIONS RÉALISÉES]"]
        CANON_CAND --> FASTEMBED_CAND["FastEmbed ONNX C++\n(nomic-ai/nomic-embed-text-v1.5)"]
        FASTEMBED_CAND --> EMB_VEC["Vecteur Dense Candidat (768d)"]
    end

    subgraph MATCH["4. Matching Hybride & Explicabilité"]
        EMB_VEC --> CHROMA_QUERY["Requête Cosinus ChromaDB\n(Top-50 Offres Pré-sélectionnées)"]
        CHROMA_QUERY --> RERANK["Moteur de Re-Ranking Composite\n(Cosinus + Recouvrement Compétences + Expérience)"]
        RERANK --> EXPLAIN["Rapport d'Explicabilité Candidat/Offre\n(Compétences validées vs Lacunes)"]
    end
```

---

## 1. Analyse du Dataset Candidat : `amineipad/resumecv-dataset`

* **Source** : Kaggle (`amineipad/resumecv-dataset`, Licence MIT).
* **Contenu** : 100 CVs réels, dont **66 fichiers PDF** et 34 JPG.
* **Langue & Contexte** : Profils **francophones** réels (France, Maghreb, international francophone), très diversifiés (Logistique, Business, IT, Coordination de projets, Vente).
* **Pourquoi ce dataset est idéal** : 
  * 95% des datasets publics de CVs sont en anglais. Ce dataset fournit de vrais CVs en langue française, parfaitement alignés avec nos **829 offres réelles françaises** (Indeed, LinkedIn, WTTJ, HelloWork).
  * **Décision technique** : Nous ciblerons en priorité les **66 PDF textuels** (les fichiers JPG nécessitant un OCR raster comme Tesseract/EasyOCR qui ralentirait l'inférence sans apporter de valeur ajoutée à l'évaluation sémantique).

---

## 2. Analyse des Dépôts GitHub Existants & Ce qu'on peut réutiliser

| Dépôt GitHub | Forces | Limites pour notre projet | Décision d'adoption |
| :--- | :--- | :--- | :--- |
| **`DS4SD/docling` (IBM Research)** | Déjà installé (`docling 2.135.0`). Reconstruit l'ordre de lecture des CVs multi-colonnes en Markdown sans entremêler les blocs. | Modèle de vision lourd (~1-2 Go). | 🌟 **Composant Socle Ingestion** : Utilisé pour la conversion PDF $\to$ Markdown. |
| **`srbhr/Resume-Matcher` (7.5k stars)** | Leader open-source des ATS helpers. Implémente un score de matching ATS combinant similarité vectorielle et chevauchement de mots-clés. | Monolithe Web orienté candidat unique, optimisé pour l'anglais, pas de ChromaDB / FastEmbed. | 💡 **Inspiration Algorithmique** : Nous réutilisons sa logique de calcul du score de chevauchement de compétences (Jaccard pondéré). |
| **`omkarpathak/pyresparser`** | Ancien standard de parsing CV spaCy. | Obsolète (spaCy v2), ne gère pas le multi-colonnes moderne, axé anglais. | ❌ **Rejeté** au profit de Docling + GLiNER. |

---

## 3. Déroulement Pas-à-Pas de l'Implémentation

### Étape 1 : Parseur Documentaire Robuste (`src/parsers/docling_parser.py`)
* Implémentation de la classe `CvDocumentParser` basée sur `docling.document_converter.DocumentConverter`.
* Extraction du Markdown structuré avec identification des en-têtes de sections :
  * Détection des sections : *Expériences professionnelles*, *Formation & Diplômes*, *Compétences / Outils*, *Langues*, *Centres d'intérêt*.
* Fallback automatique sur `pypdf` (déjà installé) si un PDF est corrompu ou protégé.

### Étape 2 : Schéma Pydantic & Extraction d'Entités (`src/parsers/cv_enricher.py`)
* Définition du modèle `CandidateProfile` (Pydantic v2) :
  ```python
  class CandidateProfile(BaseModel):
      id: str
      nom: Optional[str]
      email: Optional[str]
      telephone: Optional[str]
      poste_recherche: str
      secteur_cible: str  # 1 des 8 secteurs universels
      niveau_etude_max: int  # Bac+X (0 à 8)
      annees_experience_totale: float
      hard_skills: List[str]
      soft_skills: List[str]
      competences_totales: List[str]
      resume_parcours: str
  ```
* Extraction des diplômes et années d'expérience via regex adaptées aux CVs français (stages, alternances, CDI).
* Extraction des compétences via **notre modèle GLiNER existant** (`GlinerSkillExtractor`), garantissant une **symétrie lexicale totale** avec les 829 offres d'emploi en base.

### Étape 3 : Construction Canonique Symétrique (`src/pipeline/cv_indexer.py`)
* Construction du gabarit textuel canonique pour le candidat, calqué exactement sur celui des offres :
  ```text
  [INTITULÉ DU POSTE VISÉ] : Développeur Python Backend
  [SECTEUR D'ACTIVITÉ] : It Data
  [COMPÉTENCES TECHNIQUES CLÉS] : Python, Django, Docker, PostgreSQL, SQL, Rigueur
  [NIVEAU D'ÉTUDES & EXPÉRIENCE] : Diplôme Bac+5 | Expérience 3.0 an(s)
  [EXPÉRIENCES PROFESSIONNELLES & MISSIONS RÉALISÉES] :
  • Conception d'APIs REST sous Django et FastAPI
  • Gestion de conteneurs Docker et bases PostgreSQL
  ```
* Vectorisation directe via **FastEmbed ONNX C++** (`nomic-ai/nomic-embed-text-v1.5`, 768 dimensions).

### Étape 4 : Moteur de Recommandation & Re-Ranking Explicable (`src/retrieval/matcher.py`)
* **Phase A : Filtrage Sémantique Dense (ChromaDB)** :
  * Interrogation de la collection `offres` avec le vecteur candidat.
  * Récupération des $K$ offres les plus proches (ex: Top-30) avec filtrage sectoriel ou tous secteurs.
* **Phase B : Scoring Composite Hybride** :
  $$\text{Score Matching} = 0.50 \times \text{Sim}_{\text{cosinus}} + 0.30 \times \text{Score}_{\text{compétences}} + 0.10 \times \text{Score}_{\text{expérience}} + 0.10 \times \text{Score}_{\text{diplôme}}$$
* **Phase C : Rapport d'Explicabilité** :
  * Liste des compétences communes (Hard & Soft Skills validées).
  * Liste des compétences manquantes (axes d'amélioration pour le candidat).
  * Delta d'expérience (ex: "Requiert 3 ans, candidat dispose de 2 ans").

---

## 4. Livrables Attendus pour la Soutenance Master 2

1. Un script de démonstration de bout en bout : `python scripts/demo_match_cv.py --cv data/cvs/CV_01.pdf --top 5`.
2. Un endpoint REST Flask : `POST /api/cv/match` prenant en entrée un fichier PDF et renvoyant le Top-K des offres matchées avec justification explicable.
3. Un benchmark de fidélité du matching sur les 66 CVs du dataset Kaggle.

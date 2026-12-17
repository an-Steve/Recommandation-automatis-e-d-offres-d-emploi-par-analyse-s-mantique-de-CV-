# Guide de Réalisation — Phase 2 : Parsing de CV, Extraction Zero-Shot & Indexation Vectorielle
> Projet Master 2 IA — Système de Recommandation d'Offres d'Emploi par Analyse de CV

Ce document résume l'architecture, l'implémentation et les résultats de validation de la **Phase 2** du projet :
1. **Étape 1 : Layout Analysis & Parsing Hybride** (IBM Docling v2 + PyPDF + RapidOCR v3 ONNX).
2. **Étape 2 : Normalisation Pydantic v2 & Extraction Zero-Shot** (`CandidateProfile`, GLiNER multi-v2.1, extraction syntaxique multilingue `[Contrat + Domaine]`, anti-kerning Canva/InDesign).
3. **Étape 3 : Projection Sémantique & Indexation ChromaDB** (FastEmbed ONNX C++ `nomic-embed-text-v1.5`, collection `candidats`, symétrie sémantique avec la collection `offres`).

---

## 1. Architecture des Fichiers de la Phase 2

```
Projet_CV/
├── data/
│   ├── raw_cvs/                          # 66 CVs bruts PDF réels (textuels + scannés)
│   └── processed/
│       └── cvs/
│           ├── markdown/                 # 66 exports intermédiaires structurés (.md)
│           └── json/                     # 66 profils normalisés Pydantic v2 (.json)
├── src/
│   ├── config.py                         # Paramètres, chemins de cache et nom de collection ChromaDB
│   ├── database/
│   │   └── vector_store.py               # Fonctions d'accès aux collections 'offres' et 'candidats'
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── docling_parser.py             # Parser de layout IBM Docling + Anti-kerning + Fallback RapidOCR
│   │   ├── gliner_extractor.py           # Extracteur Zero-Shot d'entités (Hard/Soft Skills, Diplômes)
│   │   ├── candidate_profile.py          # Schéma Pydantic v2 & Gabarit canonique d'embedding
│   │   └── cv_enricher.py                # Pipeline d'enrichissement NLP, calcul d'expérience & cache disque
│   └── pipeline/
│       ├── __init__.py
│       └── cv_indexer.py                 # Indexeur vectoriel ChromaDB (FastEmbed ONNX C++)
├── scripts/
│   ├── batch_parse_cvs.py                # Script batch de parsing et d'enrichissement des 66 CVs
│   └── index_all_cvs.py                  # Script batch d'indexation vectorielle dans ChromaDB
└── tests/
    ├── test_docling_parser.py            # Validation du parsing multi-colonnes et extraction de contacts
    ├── test_cv_enricher.py               # Validation Pydantic, GLiNER Zero-Shot et cache disque
    └── test_cv_indexer.py                # Validation de la dimension 768d, upsert et symétrie cosinus
```

---

## 2. Déroulement Technique des Étapes

### Étape 1 : Ingestion, Normalisation Typographique et OCR Adaptatif
- **Moteur principal** : IBM Docling (`DocumentConverter`) pour la conservation de la hiérarchie visuelle, tableaux et colonnes complexes.
- **Correction anti-kerning (Canva / InDesign)** : Détection et fusion automatique des en-têtes typographiés avec espacement forcé (`E X P É R I E N C E` ➔ `EXPÉRIENCE`, `C O M P É T E N C E S` ➔ `COMPÉTENCES`).
- **OCR Fallback adaptatif (RapidOCR v3 ONNX)** : Détection automatique des CVs scannés (longueur de texte natif < 50 caractères), conversion en images vectorielles 150 DPI via `pypdfium2` et extraction textuelle intégrale sans dépendance externe Tesseract.

### Étape 2 : Extraction d'Entités Zero-Shot & Normalisation Pydantic
- **Extraction syntaxique du couple `[Contrat + Domaine]`** :
  - Détection automatique des intentions de contrat (`Alternance`, `Stage`, `CDI`, `CDD`, `Indifférent`).
  - Détection syntaxique du domaine sans liste figée en dur (`[CONTRAT] en [DOMAINE]`, `[DOMAINE] en [CONTRAT]`, etc.), assurant une scalabilité totale à tous les métiers (Data, Systèmes & Réseaux, Droit, Marketing, etc.).
- **Reconnaissance Zero-Shot GLiNER (`urchade/gliner_multi-v2.1`)** :
  - Extraction contextuelle bilingue des `hard_skills`, `soft_skills` et `diplomes` sans hallucination.
  - Normalisation des diplômes en niveau Bac+ (Bac+1 à Bac+8 / PhD).
- **Modèle Pydantic v2 `CandidateProfile`** :
  - Validation stricte des types de données.
  - Génération de la chaîne canonique d'embedding `to_canonical_embedding_text()`.

### Étape 3 : Projection Sémantique Symétrique & Indexation ChromaDB
- **Moteur d'Embedding** : FastEmbed ONNX Runtime C++ (`nomic-ai/nomic-embed-text-v1.5`), 768 dimensions.
- **Symétrie Sémantique** : Le texte canonique du candidat est structuré symétriquement au gabarit canonique des offres de la Phase 1 :
  ```
  [INTITULÉ VISÉ] : {poste_cible}
  [DOMAINE SPÉCIALITÉ] : {domaine_cible}
  [TYPE CONTRAT SOUHAITÉ] : {type_contrat_cible}
  [SECTEUR] : {secteur_cible}
  [NIVEAU D'ÉTUDES] : Bac+{niveau_etude_max}
  [ANNÉES EXPÉRIENCE] : {annees_experience_totale} an(s)
  [COMPÉTENCES CLÉS] : {hard_skills_csv}
  [SAVOIR-ÊTRE] : {soft_skills_csv}
  [RÉSUMÉ DU PARCOURS] : {resume_parcours}
  ```
- **Persistance ChromaDB** : Upsert des vecteurs normalisés dans la collection `candidats` avec index HNSW cosinus.

---

## 3. Résultats & Métriques de Validation

### Analyse du Dataset Réel (66 CVs)
- **Taux de détection des Noms** : 66 / 66 (**100.0%**)
- **Taux de détection des Emails** : 62 / 66 (**93.9%**)
- **Taux de détection des Diplômes** : 63 / 66 (**95.5%**)
- **Compétences techniques extraites** : **792** hard skills uniques
- **Prise en charge des CVs scannés** : 8 / 9 récupérés avec succès via RapidOCR
- **Total profils indexés dans ChromaDB (`candidats`)** : **66 profils candidats réels** (+ 1 candidat étalon de test)

### Performances et Latences
| Opération | Moteur | Latence Moyenne |
|---|---|---|
| Parsing PDF natif | IBM Docling | ~3.5 s / page |
| OCR Fallback sur image scannée | RapidOCR v3 ONNX | ~2.1 s / page |
| Extraction NER Zero-Shot | GLiNER Multi v2.1 | ~850 ms / CV |
| Rechargement depuis cache JSON | I/O Disque standard | **0.004 s** (accélération x7200) |
| Vectorisation d'embedding | FastEmbed ONNX C++ | ~1.8 s (CPU unique) / ~15 ms (batch amorti) |
| Recherche vectorielle Top-5 sur 829 offres | ChromaDB HNSW | **20.38 ms** |

---

## 4. Validation de la Symétrie Cosinus Candidat ➔ Offres

Un test réel de projection cosinus d'un candidat profil *Data / IA* a permis d'interroger directement les 829 offres collectées lors de la Phase 1 :

```
🎯 Top-3 des offres les plus similaires sémantiquement :
   [1] Score Cosinus: 0.8239 | Contrat: N/A  | Secteur: N/A     | Poste: Lead Data / IA
   [2] Score Cosinus: 0.8221 | Contrat: CDI  | Secteur: it_data | Poste: Data Scientist – IA & Machine Learning
   [3] Score Cosinus: 0.8213 | Contrat: CDI  | Secteur: it_data | Poste: Data Scientist pour pièces de rechange (F/H)
```

La projection sémantique est validée : l'espace latent aligne naturellement les candidats et les offres d'emploi avec une pertinence sémantique supérieure à 0.82.

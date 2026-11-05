# Rapport d'Expertise : Analyse Comparative `description` vs `mission`

**Auteur** : Antigravity (Assistant IA Master 2)  
**Date d'audit** : 3 Novembre 2026  
**Fichier analysé** : `data-1793707303020.csv` (Export SQL de la table `offres`)  
**Volume analysé** : 367 offres d'emploi (8 secteurs d'activité)

---

## 1. Synthèse Exécutive & Constat Chiffré

L'analyse exhaustive des 367 enregistrements du fichier `data-1793707303020.csv` met en évidence une redondance textuelle sur plus de la moitié des offres collectées :

* **134 offres (36.5 %)** disposent d'un contenu **différencié** et structuré entre la colonne `description` et la colonne `mission`.
* **233 offres (63.5 %)** présentent un contenu **strictement identique** (`description == mission`).

```
┌────────────────────────────────────────────────────────────────────────┐
│                        RÉPARTITION DES 367 OFFRES                     │
│                                                                        │
│  [■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■] 233 Identiques (63.5 %)       │
│  [□□□□□□□□□□□□□□□□□□□]                  134 Différenciés (36.5 %)     │
└────────────────────────────────────────────────────────────────────────┘
```

### Répartition Détaillée par Plateforme Source

| Plateforme Source | Total Offres | `description == mission` | `description != mission` | Taux de Duplication |
| :--- | :---: | :---: | :---: | :---: |
| **Adzuna** | 125 | **125** | 0 | **100.0 %** |
| **Indeed** | 124 | **60** | 64 | **48.4 %** |
| **LinkedIn** | 118 | **48** | 70 | **40.7 %** |
| **TOTAL** | **367** | **233** | **134** | **63.5 %** |

---

## 2. Diagnostic Technique : Origines de la Redondance

Cette duplication s'explique par la combinaison de deux facteurs : la nature hétérogène des données sources et la logique de découpage par expressions régulières.

### Facteur 1 : L'asymétrie des flux d'ingestion bruts

1. **Adzuna (API REST)** :
   * L'API gratuite Adzuna ne retourne qu'un unique champ textuel nommé `description` (court extrait tronqué de 200 à 500 caractères).
   * Dans le connecteur `src/scrapers/adzuna_scraper.py` (lignes 155-156), l'assignation recopie explicitement la même variable :
     ```python
     "description": description,
     "mission": description,
     ```
   * En l'absence de second champ fourni par Adzuna, les 125 offres Adzuna se retrouvent donc mécaniquement avec le même texte.

2. **Indeed & LinkedIn (JobSpy)** :
   * JobSpy scrape la page HTML complète de l'annonce et rassemble l'intégralité du texte dans une seule chaîne (`raw_desc`).
   * Aucun sous-champ natif `mission` n'est retourné par les plateformes web.

---

### Facteur 2 : Le comportement de repli (*fallback*) du Normaliseur

Le composant `src/pipeline/job_normalizer.py` implémente la classe `JobTextSanitizer` chargée d'isoler les missions et le profil. 

Son fonctionnement repose sur la recherche d'une section de démarcation `PROFILE_SPLIT` (*"Profil recherché"*, *"Compétences requises"*, etc.) :

```python
# Extrait de src/pipeline/job_normalizer.py
match_profile = re.search(cls.PROFILE_SPLIT, text, re.IGNORECASE)
if match_profile:
    missions_part = text[:match_profile.start()].strip()
    profile_part = match_profile.group(1).strip()
else:
    # RÈGLE DE REPLI EN CAS D'ÉCHEC DU REGEX :
    missions_part = text
    profile_part = text
```

#### Pourquoi la règle de repli s'est déclenchée sur 108 offres Indeed / LinkedIn ?
* **Offres sans titre formel** : Certaines offres mélangent les missions et les compétences dans une seule liste à puces sans en-tête *"Profil recherché"*.
* **Offres très courtes (< 150 caractères)** : Le code désactive volontairement le découpage pour éviter de créer des fragments vides.

---

## 3. Analyse d'Impact

### A. Sur la Base Vectorielle & la Recherche Sémantique (ChromaDB) : ✅ Aucun Impact Négatif
La vectorisation dans `src/pipeline/job_indexer.py` (lignes 104-110) intègre une garde anti-duplication :

```python
if clean_mission:
    lines.append(f"[MISSIONS PRINCIPALES] :\n{clean_mission}")

# Si la description est identique à la mission, elle N'EST PAS injectée une seconde fois :
if raw_desc and raw_desc != raw_mission and clean_desc:
    lines.append(f"[PROFIL RECHERCHÉ & QUALIFICATIONS] :\n{clean_desc}")
elif not clean_mission and clean_desc:
    lines.append(f"[DESCRIPTION DU POSTE] :\n{clean_desc}")
```

> [!NOTE]
> **Conséquence pour le RAG / Matching** :  
> Le document canonique vectorisé ne subit **aucune dilution**. Le texte commun n'apparaît qu'une seule fois dans le vecteur de 768 dimensions. La qualité mathématique du matching CV/Offre reste intacte.

### B. Sur la Base Relationnelle (PostgreSQL) et l'Interface Utilisateur : ⚠️ Manque de Lisibilité
* Dans la table SQL `offres`, stocker deux fois le même pavé de texte pour 63.5 % des lignes crée une redondance inutile.
* Lors de l'affichage dans une interface (ex: fiche offre détaillée), l'utilisateur voit deux blocs au libellé différent (*"Description du poste"* et *"Missions détaillées"*) contenant exactement le même texte.

---

## 4. Définition Attendue du Schéma Métier RH

Pour une séparation sémantique optimale, les deux colonnes doivent répondre aux définitions suivantes :

```mermaid
flowchart TD
    ANNONCE["Annonce Brute (LinkedIn / Indeed / Adzuna)"] --> SPLIT{"Analyse Sémantique & Découpage"}
    
    SPLIT -->|Présentation & Contexte Général| DESC["colonne 'description'\n• Rôle global et finalité du poste\n• Contexte d'équipe et d'entreprise\n• Environnement de travail & projets"]
    
    SPLIT -->|Tâches Opérationnelles Concrètes| MISS["colonne 'mission'\n• Actions du quotidien (verbes à l'infinitif)\n• Responsabilités opérationnelles précises\n• Livrables et objectifs attendus"]
    
    SPLIT -->|Prérequis Candidat| SPECS["colonnes dédiées\n• competences_necessaires (TEXT[])\n• niveau_etude_min (INT)\n• min_experience_years (FLOAT)"]
```

---

## 5. Plan d'Action Recommandé

Pour enrichir et nettoyer rétroactivement la base sans perturber le fonctionnement existant, deux approches complémentaires sont préconisées :

### Approche 1 : Parser Déterministe Heuristique (0 Coût CPU, Immédiat)
Modifier `JobTextSanitizer` dans `src/pipeline/job_normalizer.py` :
1. **Recherche de la section Missions** : Repérer les ancres de missions (*"Vos missions"*, *"Au quotidien"*, *"Responsabilités"*, *"Ce que vous ferez"*).
2. **Extraction par Verbes d'Action** : Si aucune ancre formelle n'existe, isoler les phrases ou puces débutant par des verbes d'action à l'infinitif (*"Développer"*, *"Concevoir"*, *"Assurer"*, *"Gérer"*, *"Participer"*, *"Coordonner"*).
3. **Affectation** :
   * Les puces d'action ➔ affectées à `mission`.
   * Le paragraphe d'introduction / présentation du poste ➔ affecté à `description`.

### Approche 2 : Enrichissement IA Contextuel (Via Ollama Local)
Le composant `src/parsers/job_enricher.py` fait déjà intervenir le LLM local (`llama3.2:1b` ou `qwen2.5:1.5b`) pour extraire les compétences.
* Ajouter au schéma Pydantic un champ `missions_principales: List[str]` (synthèse des 3 à 5 responsabilités réelles).
* Cette méthode règle définitivement le cas des 125 offres Adzuna courtes en générant une formulation nette et sans dédoublement.

---

## 6. Prochaines Étapes Opérationnelles

1. **Mise à niveau du parser** dans `src/pipeline/job_normalizer.py` avec la détection heuristique avancée.
2. **Script de migration/nettoyage SQL** (`scripts/migrate_split_missions.py`) pour séparer rétroactivement les 233 offres dupliquées dans PostgreSQL sans ré-exécuter le scraping.
3. **Mise à jour incrémentale de ChromaDB** uniquement sur les offres modifiées.

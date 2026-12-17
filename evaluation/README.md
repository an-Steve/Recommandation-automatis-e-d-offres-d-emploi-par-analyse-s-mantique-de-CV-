# Évaluation du classement

Le README annonçait nDCG@5 = 1,0 sur **un seul** profil. Ce dossier fournit de quoi mesurer le système sur
un vrai jeu de test et faire l'étude d'ablation qu'un jury attend.

## Protocole

1. **Constituer 10 à 20 cas** (`annotations.json`, même format que `annotations.example.json`) : plusieurs
   secteurs (IT, santé, BTP, finance…), niveaux (stage, junior, senior) et contrats. Un cas donne soit un
   `profile` saisi à la main, soit un `cv_path` (CV réel : ne pas le versionner, données personnelles).
2. **Construire le pool** : union des 10 premières offres de chaque configuration, ordre mélangé.
   ```
   python scripts/evaluate_ranking.py --annotations evaluation/annotations.json --export-pool evaluation/pool.csv
   ```
3. **Annoter à l'aveugle**, idéalement à deux : `grade` de 0 (hors sujet) à 3 (idéal). Les désaccords de plus
   d'un point sont discutés ; on peut rapporter l'accord inter-annotateurs (kappa de Cohen pondéré).
4. **Reporter les notes** dans `judgments` puis mesurer :
   ```
   python scripts/evaluate_ranking.py --annotations evaluation/annotations.json --out evaluation/resultats.md
   ```

## Ce qui est mesuré

| Configuration | Ce qu'elle isole |
|---|---|
| `dense` | apport de l'embedding seul |
| `bm25` | apport des mots-clés seuls |
| `hybride` | gain de la fusion RRF |
| `hybride+rerank` | gain du cross-encoder |
| `complet` | gain du score final (compétences, expérience, diplôme) = production |

Métriques : nDCG@5 (gain gradué), MRR et Précision@5 (pertinent = note ≥ 2). Une offre non annotée compte 0.

## Limites à dire en soutenance

- Le corpus d'offres évolue chaque jour : figer une copie de ChromaDB pendant l'annotation.
- Les poids (alpha RRF, température, pénalités) ont été réglés à la main : les régler sur ces mêmes cas
  surestimerait les résultats. Garder une partie des cas pour le réglage et une autre pour la mesure.

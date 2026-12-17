# Documentation

| Document | Contenu |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture de la version finale : pipeline unique, API, sécurité, arborescence |
| [SECURITE.md](SECURITE.md) | Sécurité et RGPD : menaces, choix (pas de comptes), mesures en place, limites, sources |
| [DATA_MODEL.md](DATA_MODEL.md) | Modèle de données PostgreSQL et ChromaDB |
| [CANONICAL_VECTORIZATION_SPEC.md](CANONICAL_VECTORIZATION_SPEC.md) | Gabarit canonique des documents vectorisés |
| [DEPLOIEMENT_AZURE.md](DEPLOIEMENT_AZURE.md) | Déploiement local et sur une VM Azure (Caddy, HTTPS, mot de passe) |
| [REPARTITION_TACHES_EQUIPE_ET_SOUTENANCE_M2.md](REPARTITION_TACHES_EQUIPE_ET_SOUTENANCE_M2.md) | Répartition des tâches et préparation de la soutenance |
| [Soutenance_projet.md](Soutenance_projet.md) · [PDF](Soutenance-Projet.pdf) | Support de soutenance |
| [../evaluation/README.md](../evaluation/README.md) | Protocole d'évaluation et d'ablation |

[`archive/`](archive/) conserve l'historique du projet : spécifications par phase, plans d'implémentation,
rapports intermédiaires et guides internes (commits, etc.). Ces documents décrivent des étapes passées et peuvent
mentionner des modules retirés depuis (`src/matching`, FastAPI, routes `/api/match/*`).

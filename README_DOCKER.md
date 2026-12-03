# Lancer le projet avec Docker

Trois conteneurs : **postgres** (PostgreSQL 16), **backend** (Flask, Python 3.11) et **frontend** (React compilé, servi par Nginx).

## Prérequis

- Docker Desktop. Dans *Settings → Resources*, prévoir **au moins 6 Go de RAM** (PyTorch, GLiNER et FastEmbed sont gourmands).
- Une connexion Internet pour le premier build, puis pour télécharger les modèles s'ils ne sont pas déjà dans `./models`.
- Facultatif : Ollama lancé sur la machine. Il sert aux explications. Sans lui, l'API démarre quand même.

## Lancer

```bash
cp .env.example .env        # si vous avez déjà un .env, ajoutez-y seulement la section « A. Docker Compose »
# Renseigner POSTGRES_PASSWORD dans .env (lettres et chiffres uniquement)
docker compose up --build
```

| Service | Adresse par défaut | Variable pour changer le port |
|---|---|---|
| Interface | http://localhost:8080 | `FRONTEND_HOST_PORT` |
| API | http://localhost:5001/api/health | `BACKEND_HOST_PORT` |
| PostgreSQL | `localhost:5433` | `POSTGRES_HOST_PORT` |

Les ports ne sont publiés que sur `127.0.0.1`. L'interface appelle l'API par `/api`, que Nginx transmet au backend. Il n'y a donc pas de souci de CORS.

Le premier build est long : PyTorch, Docling, etc. Les builds suivants réutilisent le cache tant que `requirements.txt` ne change pas.

## Initialiser la base

Les tables sont créées automatiquement au démarrage du backend (`init_relational_tables`, sans effet si elles existent déjà). Pour l'initialisation complète (tables, collection ChromaDB et vérification d'Ollama) :

```bash
docker compose exec backend python src/database/init_db.py
```

La base Docker et l'index ChromaDB Docker sont **neufs**. Ils sont indépendants de votre PostgreSQL local et de `./data`.

## Importer des offres

Commencez avec une petite limite, car la collecte et l'enrichissement GLiNER prennent du temps :

```bash
curl -X POST http://localhost:5001/api/jobs/scrape-daily \
  -H "Content-Type: application/json" \
  -d '{"secteur": "it_data", "limit_per_source": 5, "sources": ["wttj", "hellowork"]}'
```

Ensuite, vérifiez avec `curl http://localhost:5001/api/health` (`total_offres_sql`, `total_vectors`).

## Modèles

`./models` est monté dans le conteneur (`/app/models`). Il n'est jamais copié dans l'image. Si le dossier est vide, les modèles sont téléchargés **au premier usage**, puis conservés. Pour les télécharger à l'avance :

```bash
docker compose exec backend python scripts/sync_models_local.py
```

Pour utiliser un autre dossier, renseignez `MODELS_HOST_DIR` dans `.env`.

## Commandes utiles

```bash
docker compose ps                  # état et healthchecks
docker compose logs -f backend     # logs du backend
docker compose down                # arrêter (les données sont conservées)
docker compose down -v             # arrêter ET supprimer la base Docker et l'index ChromaDB
```

## Problèmes fréquents

- **`required variable POSTGRES_PASSWORD is missing`** : ajoutez `POSTGRES_PASSWORD=...` dans `.env`.
- **`port is already allocated`** : changez `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT` ou `POSTGRES_HOST_PORT` dans `.env`. Sur Mac, le port 5000 est souvent pris par AirPlay : c'est pour cela que l'API est publiée sur 5001.
- **Le backend redémarre ou est tué (`exit 137`)** : il manque de mémoire. Augmentez la RAM de Docker Desktop.
- **`"ollama": false` dans `/api/health`** : Ollama n'est pas joignable depuis le conteneur. Vérifiez qu'il tourne sur la machine (`ollama serve`). Si besoin, lancez-le avec `OLLAMA_HOST=0.0.0.0`. L'application fonctionne sans lui, avec des explications de repli.
- **Première recherche très lente** : les modèles se chargent ou se téléchargent au premier appel. C'est normal.
- **Analyse d'un CV PDF (`POST /api/recommend`) en erreur** : bug connu sur `develop` (`DoclingCVParser` absent). Il n'est pas lié à Docker.
- **Le mot de passe a été changé après le premier lancement** : PostgreSQL garde l'ancien. Lancez `docker compose down -v` pour repartir de zéro.

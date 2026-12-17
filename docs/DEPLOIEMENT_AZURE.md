# Déploiement : en local et sur Azure

Le même projet Docker Compose tourne sur un PC (WSL2 / Linux) et sur une machine virtuelle Azure.
Le matériel est détecté automatiquement : GPU NVIDIA (CUDA) s'il y en a un, sinon CPU.

## 1. En local

```bash
cp .env.example .env && chmod 600 .env      # secrets : lisible par vous seul
# Mot de passe PostgreSQL aléatoire (hexadécimal : lettres et chiffres uniquement)
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
mkdir -p models && sudo chown -R 1000:1000 models   # uid de l'utilisateur « app » du conteneur
./scripts/start.sh --build     # détecte GPU ou CPU
```

Site : http://localhost:8080 — API : http://localhost:5001/api/health.
L'initialisation de la base et l'indexation sont décrites dans le README (étape 3).

## 2. Sur une machine virtuelle Azure

### a) Créer la VM
- Image **Ubuntu 24.04**, au minimum **2 vCPU et 8 Go de RAM** (ex. `Standard_B2as_v2`), disque 64 Go.
- Authentification : **clé SSH** (pas de mot de passe). Garder le fichier `.pem` hors du dépôt git.
- Réseau (groupe de sécurité réseau, NSG) :
  - ports **80** et **443** ouverts à tous (le site web) ;
  - port **22** (SSH) ouvert **uniquement aux adresses IP de l'équipe**, jamais à « Any » (voir ci-dessous).
- IP publique **statique** et un nom DNS (ex. `mon-projet.<region>.cloudapp.azure.com`).
- Azure for Students limite les régions et les tailles autorisées : choisir une taille disponible dans la liste du portail.

#### Sécuriser l'accès SSH
Un port 22 ouvert à tout Internet reçoit en permanence des tentatives de connexion automatiques.

1. **Limiter la source dans le NSG.** Chaque membre récupère son IP publique (`curl -s https://api.ipify.org`).
   Dans le portail : VM → *Mise en réseau* → règle entrante du port 22 → *Source : Adresses IP* →
   `203.0.113.10/32` (plusieurs IP séparées par des virgules). Si une IP change, mettre la règle à jour.
   Encore plus strict : passer la règle sur *Refuser* et ne l'ouvrir que pendant une intervention.
2. **Clé uniquement, pas de connexion root.** Sur la VM :
   ```bash
   sudo sshd -T | grep -E "passwordauthentication|permitrootlogin|pubkeyauthentication"
   # Attendu : passwordauthentication no, permitrootlogin no, pubkeyauthentication yes. Sinon :
   printf "PasswordAuthentication no\nPermitRootLogin no\nKbdInteractiveAuthentication no\n" \
     | sudo tee /etc/ssh/sshd_config.d/00-durcissement.conf
   sudo sshd -t && sudo systemctl restart ssh
   ```
   Garder la session ouverte et tester la connexion dans un second terminal avant de la fermer.
   En cas de blocage, le portail permet d'agir sans SSH (*Exécuter la commande*, *Réinitialiser le mot de passe*).
3. **Vérifier** : la connexion SSH marche depuis une IP autorisée et expire depuis une autre (partage 4G par ex.) ;
   le site reste accessible en HTTPS.

**Alternatives étudiées et non retenues** : le *Just-In-Time access* de Microsoft Defender for Cloud (ouvre le
port 22 à la demande, pour une durée limitée) exige l'offre payante Defender for Servers Plan 2 ; Azure Bastion
(connexion depuis le portail, sans port 22 public) coûte environ 140 $/mois en version Basic, et sa version
Developer gratuite n'existe que dans certaines régions. Ce sont les solutions à privilégier hors budget étudiant.

### b) Installer Docker et un fichier d'échange (swap)
```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update && sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Swap de 6 Go : évite qu'un modèle trop gros fasse tomber le serveur
sudo fallocate -l 6G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### c) Récupérer le projet et configurer `.env`
```bash
git clone <URL_DU_DEPOT> projet_cv && cd projet_cv
cp .env.example .env && chmod 600 .env
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
mkdir -p models && sudo chown -R 1000:1000 models
```
- **`chmod 600 .env`** : le fichier contient le mot de passe de la base, le jeton d'administration et les clés des
  API d'offres. Seul son propriétaire peut le lire (`sudo docker compose` le lit en root, sans problème).
- **`chown 1000:1000 models`** : le backend tourne avec l'utilisateur non-root `app` (uid 1000, voir
  `Dockerfile.backend`) et doit pouvoir écrire le cache des modèles. On lui donne ce dossier, au lieu d'un
  `chmod 777` qui permettrait à n'importe quel compte de la VM de remplacer un modèle par un fichier piégé.
- Chaque déploiement a ses propres secrets : ne jamais réutiliser un mot de passe vu dans une doc ou un dépôt.

**Changer le mot de passe d'une base déjà créée** (`POSTGRES_PASSWORD` n'est lu qu'à la création du volume) :
```bash
NEW=$(openssl rand -hex 16)
echo "ALTER USER cv_app WITH PASSWORD '$NEW';" \
  | sudo docker compose exec -T postgres psql -U cv_app -d projet_cv_db   # noms par défaut du .env
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$NEW/" .env && unset NEW
# Recrée le backend avec la nouvelle adresse de connexion
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Dans `.env`, renseigner ensuite le nom DNS de la VM et un jeton d'administration
(sans lui, le scraping et la ré-indexation sont refusés hors développement) :
```
DOMAIN_NAME=mon-projet.<region>.cloudapp.azure.com
ADMIN_TOKEN=<sortie de : python3 -c "import secrets; print(secrets.token_urlsafe(32))">
```
Sans `DOMAIN_NAME`, le site est servi en HTTP simple sur le port 80.

### d) Démarrer
```bash
# Site en HTTPS (certificat Let's Encrypt obtenu automatiquement par Caddy)
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```
Sur une VM avec GPU NVIDIA, ajouter `-f docker-compose.gpu.yml`.

### e) Protéger le site par un mot de passe (facultatif)
Sans cela, tout le monde peut utiliser le site (et lancer des collectes et des analyses).
```bash
# 1. Générer le hash du mot de passe
sudo docker run --rm caddy:2-alpine caddy hash-password --plaintext 'MonMotDePasse'
# 2. L'ajouter dans .env, entre apostrophes (le hash contient des « $ »)
#    BASIC_AUTH_USER=equipe
#    BASIC_AUTH_HASH='$2a$14$...'
# 3. Démarrer avec la surcharge supplémentaire
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.auth.yml up -d --build
```

### f) Vérifier
```bash
sudo docker compose ps                       # 4 conteneurs « healthy » / « running »
curl -I https://mon-projet.<region>.cloudapp.azure.com   # 200 (ou 401 si mot de passe)
```
La première analyse de CV est lente (plusieurs minutes sur CPU) : les modèles se chargent.
Les suivantes sont plus rapides.

### g) Sauvegardes et tâche quotidienne
La base PostgreSQL (offres, profils, recommandations, lettres) est la seule donnée à sauvegarder :
ChromaDB et l'index BM25 se reconstruisent à partir d'elle. On combine deux niveaux.

**1. Dump quotidien de la base** (`scripts/backup_db.sh`) : protège contre une erreur de manipulation, une
migration ratée ou une base corrompue. Le script écrit `backups/pg_<date>.dump` (lisible par son seul
propriétaire), garde **7 jours** (`BACKUP_RETENTION_DAYS`) et refuse un dump vide. Il est lancé chaque nuit par
`scripts/daily_scrape_cron.sh`, avant la collecte d'offres et la purge RGPD. Installer la tâche :
```bash
sudo crontab -e
# Ajouter (l'heure de la VM est en UTC : 0 h UTC = 1 h ou 2 h à Paris)
0 0 * * * /home/<utilisateur>/projet_cv/scripts/daily_scrape_cron.sh
```
Tester une fois à la main : `sudo ./scripts/backup_db.sh && ls -lh backups/`.

**2. Azure Backup de la VM** : protège contre la perte du disque ou de la VM, ce qu'un dump posé sur le même
disque ne fait pas. Dans le portail : VM → *Sauvegarde* → créer un coffre Recovery Services → stratégie
quotidienne, **rétention 7 jours**. Coût : quelques dollars par mois (frais par VM protégée et stockage, à vérifier
dans le simulateur de prix Azure). Sans budget, faire au moins un **instantané (snapshot) du disque** depuis le
portail avant chaque mise à jour risquée.

**Restaurer un dump :**
```bash
sudo docker compose stop backend
sudo docker compose exec -T postgres \
  sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < backups/pg_AAAAMMJJ-HHMMSS.dump
sudo docker compose start backend
# Reconstruire ChromaDB à partir des offres restaurées
sudo docker compose exec backend python -c \
  "from src.pipeline.job_indexer import JobIndexer; print(JobIndexer().reindex_all_jobs(), 'offres indexées')"
```

**RGPD** : une donnée effacée (bouton « Supprimer mes données » ou purge à 30 jours) reste au plus 7 jours dans
les sauvegardes, puis disparaît avec leur rotation. C'est indiqué dans la note de confidentialité.

### h) Journaux et mémoire
**Journaux.** Par défaut, Docker garde tous les journaux d'un conteneur sans limite : sur un disque de 64 Go, les
journaux d'accès de gunicorn finiraient par le remplir. Chaque conteneur est donc limité à 3 fichiers de 10 Mo
(`logging` dans les fichiers Compose), et le journal de la tâche quotidienne (`logs/daily_scraper.log`) est
renommé en `.1` au-delà de 5 Mo. Les réglages de journaux ne s'appliquent qu'aux conteneurs recréés :
relancer la commande `up -d` après la mise à jour.

**Mémoire.** Chaque conteneur a une mémoire maximale (`mem_limit`, réglable dans `.env`) :

| Conteneur | Limite par défaut | Variable |
|---|---|---|
| backend (modèles d'IA) | 6 Go | `BACKEND_MEM_LIMIT` |
| postgres | 1 Go | `POSTGRES_MEM_LIMIT` |
| frontend (Nginx) | 256 Mo | `FRONTEND_MEM_LIMIT` |
| caddy | 256 Mo | `CADDY_MEM_LIMIT` |

Si le backend dépasse sa limite pendant une analyse, seul lui est arrêté puis relancé automatiquement
(`restart: unless-stopped`) ; la base, le site et SSH restent disponibles. Sans limite, c'est le système qui
choisit quel processus tuer, et la VM peut devenir injoignable.

Ajuster les valeurs à partir d'une mesure réelle, pendant l'analyse d'un CV :
```bash
sudo docker stats --no-stream      # colonne MEM USAGE / LIMIT
sudo docker inspect cv-reco-backend-1 --format '{{.State.OOMKilled}}'   # true = tué par manque de mémoire
```
Si le backend est tué régulièrement, augmenter `BACKEND_MEM_LIMIT` (le swap de 6 Go prend le relais) ou passer à une
VM de 16 Go.

**Lettre de motivation (Qwen 0,5B sur CPU).** La génération produit un token à la fois : elle est limitée par la
mémoire, pas par le nombre de cœurs. Avec tous les cœurs logiques, les threads se gênaient et une lettre prenait
5 minutes. Elle utilise maintenant 4 threads au plus (`COVER_LETTER_CPU_THREADS`), et une seule lettre est générée à la
fois. Mesures en local (CV et offre réels) :

| Situation | Avant | Après |
|---|---|---|
| Machine de 16 cœurs logiques | 300 s | 56 à 58 s |
| Backend limité à 2 vCPU (comme `B2as_v2`) | non mesuré | 104 s |

La limite de temps du site est de 600 s (Nginx et frontend). Essayée aussi, la quantification int8 doublait la vitesse
mais rendait ce petit modèle incapable de suivre la consigne : elle n'a pas été retenue.

### i) Durcissement des conteneurs
Si une faille permettait d'exécuter du code dans un conteneur (un CV piégé lu par Docling, par exemple), ces
réglages limitent ce que l'attaquant peut faire ensuite :

| Conteneur | Utilisateur | Capacités Linux rendues |
|---|---|---|
| backend | `app` (non-root) | aucune |
| frontend | `nginx` (non-root) | aucune |
| postgres | root au démarrage, puis `postgres` | `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETGID`, `SETUID` (préparer le dossier des données puis changer d'utilisateur) |
| caddy | root | `NET_BIND_SERVICE` (écouter sur les ports 80 et 443) |

- `no-new-privileges` : aucun programme ne peut gagner de droits en cours de route (fichiers setuid, `sudo`).
- `cap_drop: ALL` puis `cap_add` : root dans un conteneur ne garde que les capacités listées ci-dessus.

Vérifier après le démarrage :
```bash
sudo docker compose ps          # tous les conteneurs « running » / « healthy »
sudo docker inspect cv-reco-backend-1 --format '{{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}}'
```
Si un conteneur ne démarre plus avec un message « Operation not permitted » dans `docker compose logs <service>`,
il lui manque une capacité : l'ajouter dans `cap_add` de ce service.

Non fait (piste) : système de fichiers en lecture seule (`read_only: true` + `tmpfs: /tmp`). Le backend écrit des
caches de modèles et des fichiers temporaires à plusieurs endroits : à tester avant de l'activer.

## 3. Coût et bonnes pratiques
- Une VM `B2as_v2` coûte environ 0,10 $/h allumée. **Arrêter la VM depuis le portail Azure** (« Arrêter » : elle
  est alors désallouée) quand elle ne sert pas : le calcul n'est plus facturé.
- Ne jamais commiter le fichier `.env` (mots de passe) ni la clé SSH `.pem` : ils sont déjà dans `.gitignore`.
- Pour appliquer une mise à jour : `git pull`, puis relancer la commande `up -d --build` ci-dessus.

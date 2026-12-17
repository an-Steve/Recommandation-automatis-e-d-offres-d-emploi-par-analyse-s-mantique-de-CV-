# Sécurité et données personnelles

Ce document explique **ce qui protège JobMatch**, **pourquoi ces choix** et **ce qui reste à faire**.
Références : OWASP Top 10 2025, OWASP Cheat Sheets, guides de la CNIL (sources en fin de document).

## 1. Ce que l'on protège

| Bien | Pourquoi c'est sensible |
|------|-------------------------|
| CV et profils extraits (nom, e-mail, téléphone, parcours) | Données personnelles (RGPD) |
| Lettres de motivation générées | Contiennent les mêmes données |
| Disponibilité du serveur | Une analyse mobilise Docling, le reranker et un LLM pendant des dizaines de secondes |
| Routes d'administration (scraping, ré-indexation) | Coûteuses, modifient la base |

**Menaces retenues** (site public de démonstration, sans paiement ni compte) : un visiteur qui sature le serveur,
un fichier piégé (PDF/DOCX), la lecture des données d'un autre candidat, l'appel des routes d'administration,
une faille dans une dépendance, et la conservation trop longue des CV.

## 2. Pourquoi pas de comptes utilisateurs

Nous avons étudié l'ajout de comptes (inscription, mot de passe) et **nous ne l'avons pas retenu** :

- **Le service n'en a pas besoin** : on dépose un CV et on reçoit des offres. Rien n'oblige à revenir plus tard.
- **Minimisation (RGPD, art. 5)** : un compte ajoute un mot de passe et un e-mail vérifié, donc plus de données à protéger.
- **Plus de surface d'attaque** : stockage des mots de passe (Argon2id), réinitialisation par e-mail, protection
  contre le bourrage d'identifiants, sessions, CSRF. L'authentification fait partie du Top 10 OWASP
  (A07) : mal faite, elle crée plus de risques qu'elle n'en supprime.
- **Ce qu'un compte apporterait est obtenu autrement** :
  - le **cloisonnement** par un identifiant aléatoire, connu seulement de la personne qui a envoyé le CV ;
  - l'**effacement** par un bouton « Supprimer mes données » ;
  - l'**abus** est limité par une limitation de débit par adresse IP.

Seules les **routes d'administration** sont authentifiées, par un jeton secret (`ADMIN_TOKEN`, en-tête
`X-Admin-Token`, comparaison à temps constant).

Pour une **démo privée** (jury, recruteurs invités), on peut protéger tout le site par mot de passe avec Caddy
(`docker-compose.auth.yml`, voir [DEPLOIEMENT_AZURE.md](DEPLOIEMENT_AZURE.md)), sans toucher au code.

**Si un jour des comptes deviennent nécessaires** (historique des candidatures, par exemple) :
session dans un cookie `HttpOnly; Secure; SameSite=Lax` plutôt qu'un JWT dans `localStorage`, mots de passe
hachés en Argon2id, limitation des tentatives de connexion. Un fournisseur d'identité géré (Microsoft Entra ID,
Auth0, Keycloak) éviterait de stocker des mots de passe soi-même.

## 3. Mesures en place

| Risque (OWASP 2025) | Mesure | Où |
|---|---|---|
| A01 Contrôle d'accès | Routes d'administration protégées par jeton (refus par défaut hors développement) | `src/api/security.py` |
| A01 Contrôle d'accès | Routes de l'ancien moteur et des comptes, que l'interface n'appelle plus (`/api/candidates`, `/api/candidates/<id>`, `/api/match/*`, `/api/cv/parse`, `/api/auth/*`, lettres par numéro séquentiel) : gardées dans le code, mais réservées au jeton d'administration. Ouvertes, elles listaient tous les candidats ou créaient des comptes au mot de passe connu | `src/api/routes.py` |
| A01 Contrôle d'accès | Identifiants imprévisibles (`secrets`, 96 bits) pour les dossiers et les analyses en cours, jamais dérivés du fichier envoyé (sinon quiconque possède le même CV pourrait lire ou effacer le dossier)  | `recommend_routes.py`, `routes.py`, `recommend_jobs.py` |
| A01 Contrôle d'accès | Plus de fusion de dossiers par e-mail (un CV portant l'adresse d'une autre personne écrasait son dossier) | `recommend_routes.py`, `routes.py` |
| A02 Mauvaise configuration | CORS limité aux origines déclarées ; `/api/health` ne montre ni matériel, ni modèles, ni URL internes aux visiteurs ; version des serveurs masquée | `main.py`, `routes.py`, `nginx.conf`, `Caddyfile` |
| A02 Mauvaise configuration | En-têtes HTTP : CSP, `nosniff`, `X-Frame-Options`/`frame-ancestors`, `Referrer-Policy`, `Permissions-Policy`, HSTS, `Cache-Control: no-store` sur l'API | `frontend/security-headers.conf`, `main.py`, `deploy/Caddyfile*` |
| A03 Chaîne d'approvisionnement | Versions bornées, dépendance Git épinglée à un commit, `pip-audit` et `npm audit` en CI | `requirements.txt`, `.github/workflows/ci.yml` |
| A04 Cryptographie | HTTPS automatique (Caddy, Let's Encrypt) et HSTS | `deploy/Caddyfile` |
| A02 Mauvaise configuration | Secrets propres à chaque déploiement (mot de passe PostgreSQL aléatoire, `openssl rand`) dans un `.env` en `chmod 600`, jamais commité ; dossier des modèles attribué à l'uid du conteneur (`chown 1000:1000`) au lieu d'un `chmod 777` | `docs/DEPLOIEMENT_AZURE.md` |
| A05 Injection | Requêtes SQL par l'ORM (paramétrées) ; aucun nom de fichier fourni par l'utilisateur n'est utilisé comme chemin | SQLAlchemy, `recommend_routes.py` |
| A06 Conception | Limitation de débit par IP (fenêtre glissante, 429 + `Retry-After`) ; file d'analyses bornée (503) ; taille des envois limitée à 10 Mo à chaque étage | `src/api/rate_limit.py`, `recommend_jobs.py` |
| A06 Conception | Contrôle des fichiers : liste blanche d'extensions, signature réelle (`%PDF-`, ZIP), structure DOCX, refus des bombes ZIP (ratio > 100, > 50 Mo décompressés) | `src/api/uploads.py` |
| A02 Mauvaise configuration | Conteneurs durcis : utilisateurs non-root (backend, frontend), `no-new-privileges`, toutes les capacités Linux retirées sauf le strict nécessaire (PostgreSQL, Caddy) | `docker-compose*.yml` |
| A06 Conception (disponibilité) | Mémoire maximale par conteneur (`mem_limit`) : un backend qui déborde est relancé seul, sans bloquer la VM ; journaux Docker plafonnés (3 × 10 Mo) pour ne pas remplir le disque | `docker-compose*.yml`, `scripts/daily_scrape_cron.sh` |
| A09 Journalisation | Erreurs détaillées dans les journaux, message générique côté client | `security.internal_error` |

### Limitation de débit

| Route | Limite par IP |
|---|---|
| Toute l'API | 300 / minute |
| `POST /api/recommend` | 5 / minute et 30 / heure |
| `POST /api/cover-letters/generate` | 5 / minute et 20 / heure |
| `POST /api/candidates/upload`, `DELETE /api/candidates/<id>` | 10 / minute et 60 / heure |
| `POST /api/jobs/search-vector` | 60 / minute |

Les compteurs sont en mémoire : c'est valable parce que le backend tourne dans **un seul processus**
(gunicorn `--workers 1`). Avec plusieurs processus ou serveurs, il faudrait Flask-Limiter avec Redis.
L'adresse du client est lue dans `X-Forwarded-For` en ne faisant confiance qu'aux proxys déclarés
(`TRUSTED_PROXY_HOPS` : 1 avec Nginx, 2 avec Caddy + Nginx).

## 4. Données personnelles (RGPD)

- **Information** : lien « Confidentialité » en pied de page (finalité, données, hébergement, durée, droits) et
  rappel sous le formulaire de dépôt.
- **Minimisation** : le fichier du CV n'est jamais conservé, seulement le texte et le profil extraits.
  Les modèles tournent sur notre serveur : aucun CV n'est envoyé à un service d'IA externe.
- **Durée de conservation** : 30 jours (`DATA_RETENTION_DAYS`), puis suppression automatique des dossiers,
  recommandations, lettres et profils en cache (`python -m src.database.retention`, au démarrage du conteneur
  et chaque nuit dans `scripts/daily_scrape_cron.sh`).
- **Droit à l'effacement** : bouton « Supprimer mes données » → `DELETE /api/candidates/<id>` (dossier de
  l'analyse et dossier créé pour la lettre de motivation).
- **Pas de copie du profil sur disque** : le cache des profils extraits (`PROFILE_CACHE_ENABLED`) est désactivé
  par défaut. Il gardait e-mail, téléphone et compétences dans `data/processed/profiles/`, sous une clé tirée du
  texte du CV : « Supprimer mes données » ne pouvait pas le retrouver. Avec GLiNER, l'extraction ne prend que
  quelques secondes ; le cache ne sert qu'en développement avec le repli LLM (Ollama).
- **Sauvegardes** : dump PostgreSQL quotidien (`scripts/backup_db.sh`) et, si activé, Azure Backup de la VM, gardés
  **7 jours**. Une donnée effacée subsiste donc au plus 7 jours dans les sauvegardes, puis disparaît avec leur
  rotation ; ce délai est annoncé dans la note de confidentialité. Les dumps ne sont lisibles que par leur
  propriétaire et ne sortent jamais de la VM. Détails : [DEPLOIEMENT_AZURE.md](DEPLOIEMENT_AZURE.md), « g) Sauvegardes ».

À compléter par l'équipe avant une ouverture au public : nom du responsable et adresse de contact dans
`frontend/src/components/PrivacyNotice.jsx`.

## 5. Ce qui n'est pas couvert

- Pas d'antivirus sur les fichiers envoyés (ils ne sont ni stockés ni servis, mais Docling/pypdf les lisent).
  Une piste : faire l'analyse dans un conteneur sans réseau.
- La police Switzer est chargée depuis Fontshare : l'adresse IP du visiteur est transmise à ce service.
  L'héberger dans `frontend/public` supprimerait ce transfert et simplifierait la CSP.
- Le jeton d'administration est saisi dans le navigateur et gardé en `sessionStorage` le temps de l'onglet.
- Les secrets restent en clair dans `.env` sur la VM (protégés seulement par les droits du fichier). Évolution :
  Azure Key Vault, lu par la VM grâce à une identité managée, sans aucun secret stocké sur le disque.
- Pas de surveillance ni d'alerte en production (A09) : les journaux Docker sont la seule trace.
- La limitation par IP ne bloque pas un attaquant qui dispose de nombreuses adresses.

## 6. Vérifications

```bash
python -m pytest tests/test_security_hardening.py tests/test_api_security.py -q
```

Après un déploiement, vérifier les en-têtes avec `curl -I https://<domaine>/` ou l'Observatory de Mozilla.

## Sources

- OWASP Top 10 2025 : https://owasp.org/Top10/2025/0x00_2025-Introduction/
- OWASP Cheat Sheets : [File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html),
  [HTTP Headers](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html),
  [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html),
  [Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html),
  [Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- CNIL : [Guide du recrutement](https://www.cnil.fr/le-guide-du-recrutement),
  [Sécuriser les sites web](https://www.cnil.fr/fr/securite-securiser-les-sites-web),
  [Authentifier les utilisateurs](https://www.cnil.fr/securite-authentifier-les-utilisateurs),
  [Guide de la sécurité des données personnelles 2024](https://cnil.fr/fr/guide-de-la-securite-des-donnees-personnelles-nouvelle-edition-2024)
- Flask-Limiter (alternative multi-processus) : https://flask-limiter.readthedocs.io/

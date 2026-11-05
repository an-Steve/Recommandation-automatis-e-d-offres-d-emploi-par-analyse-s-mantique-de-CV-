# Phase 4 : Plateforme SaaS de Recrutement IA (Architecture Catalyst Analytics)

## 1. Vue d'Ensemble

La Phase 4 concrétise le projet de Master 2 IA en une plateforme SaaS complète de recrutement intelligent, basée sur les standards d'interface **Catalyst Analytics** (Tailwind v4, Framer Motion, Lucide React, Vite). 

Loin d'un prototype générique, l'application est conçue comme un produit SaaS B2C/B2B modulaire articulé autour d'une navigation fluide à vues multiples :
1. **Landing Page (`LandingPage.jsx`)** : Présentation du concept, mise en avant des métriques en temps réel (829 offres réelles indexées, 66 CVs benchmarqués, 100% de respect des contrats), et démonstration interactive du pipeline 4 étages.
2. **Authentification & Gestion de Session (`AuthModal.jsx`)** : Modal de connexion / création de compte avec sélecteur de contrat cible (Alternance, Stage, CDI) et profils de démonstration instantanés (ex: Ahounou Evrard - Alternance, Sami Benali - CDI Data Science).
3. **Sidebar Catalyst Navigation (`Sidebar.jsx`)** : Barre latérale sombre (`zinc-950`), badges de dataset actif en direct, statut du compte connecté et déconnexion.
4. **Dashboard Analytics & Matching (`App.jsx` + `KpiMetrics.jsx`)** : 
   - 4 Cartes KPI au sommet (Score Max %, Nombre d'offres éligibles filtrées, Compétences GLiNER extraites, Latence d'inférence en ms).
   - Zone de dépôt 3D à inclinaison inertielle (`DropZone3D.jsx`) pour upload PDF ou sélection de profils réels.
   - Fiche normalisée du candidat (`CandidateCard.jsx`).
   - Flux d'offres classées **du plus pertinent au moins pertinent** (`JobCard.jsx`), avec détail des scores (Dense FastEmbed + Lexical bm25s + Re-ranking FlashRank), **Skill Gaps** visuels (vert émeraude pour validé, ambre pour manquant), et audit argumenté par **SLM locale Qwen 2.5 0.5B**.
5. **Paramètres & Préférences (`SettingsPage.jsx`)** : Configuration du profil candidat, définition stricte du type de contrat recherché, préférences de télétravail, localisation, et réglage du Top K.

---

## 2. Arborescence du Frontend (`frontend/`)

```
frontend/
├── src/
│   ├── assets/              # Assets statiques
│   ├── components/
│   │   ├── AuthModal.jsx    # Modal Connexion / Inscription / Comptes Démo
│   │   ├── CandidateCard.jsx# Fiche récapitulative du candidat analysé
│   │   ├── DropZone3D.jsx   # Coffre-fort 3D Tilt avec sélecteur de profils
│   │   ├── JobCard.jsx      # Carte d'offre classée, Skill Gaps & Audit SLM
│   │   ├── KpiMetrics.jsx   # Top 4 KPI Analytics Catalyst
│   │   ├── Navbar.jsx       # Topbar Catalyst avec breadcrumb & état
│   │   └── Sidebar.jsx      # Navigation latérale Catalyst sombre
│   ├── services/
│   │   └── api.js           # Client Axios relié au backend Flask (5000)
│   ├── views/
│   │   ├── LandingPage.jsx  # Page d'accueil SaaS et démonstrateur
│   │   └── SettingsPage.jsx # Page des réglages de compte et critères
│   ├── App.jsx              # Orchestrateur d'état SaaS
│   ├── index.css            # Styles Tailwind v4 (@import "tailwindcss")
│   └── main.jsx             # Point d'entrée React 19
├── vite.config.js           # Configuration Vite + @tailwindcss/vite
└── package.json             # Dépendances (React 19, Tailwind 4, Framer Motion)
```

---

## 3. Commandes pour Lancer la Plateforme

### A. Lancer le Serveur Backend Flask (Terminal 1)
```powershell
.venv\Scripts\python main.py
```
*Le serveur démarrera sur `http://127.0.0.1:5000` et exposera les routes `/api/candidates`, `/api/match/candidate/<id>`, `/api/match/upload`, `/api/match/explain`.*

### B. Lancer le Frontend React / Vite (Terminal 2)
```powershell
cd frontend
npm run dev
```
*L'application s'ouvrira sur `http://localhost:5173`.*

---

## 4. Validation de la Compilation
Le frontend a été validé avec succès par la commande de build de production :
```
✓ 2543 modules transformed.
dist/index.html                   0.45 kB │ gzip:   0.29 kB
dist/assets/index-D2FKANmr.css   42.70 kB │ gzip:   7.82 kB
dist/assets/index-D0Mmmx-9.js   479.64 kB │ gzip: 152.40 kB
✓ built in 6.48s (0 errors)
```

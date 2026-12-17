# Texte de Soutenance — Plateforme JobMatch (Master 2 IA · Université Paris 8)

> **Guide oral pour Steve** (Slides **1 à 7** + **Slides 24–25 Azure** + **Slides 39–42 Bilan & Fin**, avec repères de transition pour le reste de l'équipe).  
> **Durée cible pour Steve (Slides 1 à 7)** : ~3 min 30 à 4 min (~30 s par slide).

---

## Partie 1 — Introduction & Cadrage (Steve : Slides 1 à 7)

### Slide 1 — Page de garde (~25 s)
> « Bonjour à toutes et à tous. Nous sommes ravis de vous présenter aujourd'hui notre projet de Master 2 IA à l'Université Paris 8 : **JobMatch**, une plateforme de **recommandation automatisée d'offres d'emploi par analyse sémantique de CV**.  
> Ce projet a été réalisé en équipe par **Adrien Limache, Rania Moulai Hacene, Ibtissam Zaid, Caroline Zheng et moi-même, Steve Anton Nelcon**.  
> Notre application est d'ores et déjà **déployée et accessible en ligne** sur Microsoft Azure à l'adresse affichée à l'écran. »

---

### Slide 2 — Sommaire (~20 s)
> « Pour cette soutenance, nous suivrons le plan en 8 étapes que voici :  
> Je commencerai par le **contexte, la problématique et les outils utilisés**.  
> Nous verrons ensuite l'**ingénierie des données**, puis le **moteur de recommandation IA et son explicabilité**.  
> Après l'**architecture technique**, nous aborderons le **déploiement sur Microsoft Azure Cloud**, l'**interface JobMatch**, les **résultats d'évaluation**, et enfin quelques **extraits de code**, nos **impressions personnelles** et la **conclusion**. »

---

### Slide 3 — Couverture Partie 1 (~5–10 s, transition rapide)
> « Entrons tout de suite dans la **Partie 1** pour poser le cadre du projet. »

---

### Slide 4 — Contexte : Pourquoi la recherche d'emploi reste chronophage (~35 s)
> « Tout part d'un constat très concret que tout candidat rencontre : trouver une offre qui correspond vraiment à son profil prend énormément de temps, car il faut parcourir de nombreux sites et lire des dizaines d'annonces souvent peu adaptées.  
> Nous avons identifié **trois blocages majeurs** :  
> 1. **La multiplication des plateformes** : les offres sont éparpillées entre Indeed, LinkedIn, Welcome to the Jungle ou HelloWork, avec beaucoup de doublons.  
> 2. **Les limites des mots-clés classiques** : une recherche lexicale stricte rate les synonymes — par exemple *ML* et *Machine Learning* — et confond des homonymes comme *Java* et *JavaScript*.  
> 3. **Des annonces bruitées et opaques** : les vraies missions sont souvent noyées dans de longs textes corporate, sans aucune explication sur pourquoi l'offre correspond ou non au CV. »

---

### Slide 5 — Problématique (~30 s)
> « Cela nous amène à notre problématique centrale :  
> **Comment recommander automatiquement à un candidat les offres qui correspondent vraiment à son CV ?**  
> Pour y répondre sérieusement, nous nous sommes fixé trois exigences :  
> - **Comprendre le sens** : dépasser les simples mots-clés pour relier le parcours du candidat aux vraies missions du poste.  
> - **Rester fiable** : justifier chaque recommandation uniquement à partir des faits réels du CV et de l'annonce, sans jamais inventer de compétences.  
> - **Tourner simplement** : faire fonctionner tout le système sur un serveur standard, sans carte graphique dédiée. »

---

### Slide 6 — Langages, Modèles & Outils utilisés (~40 s)
> « Voici l'ensemble des langages et outils qui composent notre stack technique :  
> - Côté **langages et Web**, le cœur du projet est développé en **Python 3.11**, avec du **SQL** pour PostgreSQL, **HTML/CSS/JS** pour nos supports, **Flask** pour l'API REST, **Streamlit** pour l'interface utilisateur JobMatch, et **Pydantic v2** pour valider tous nos schémas de données.  
> - Côté **IA, NLP et recherche**, nous utilisons **Docling** et **PyPDF** pour lire les CV (avec OCR), **spaCy** et **GLiNER** pour extraire les compétences sans hallucination, **Ollama** (`llama3.2:1b` et `mistral`) orchestré par **LangChain et LangGraph**, **FastEmbed ONNX** pour les embeddings rapides, ainsi que **PyTorch**, un **Cross-Encoder** et **Rank-BM25**.  
> - Enfin, côté **données et infrastructure**, nous combinons **PostgreSQL 16** et **ChromaDB**, **JobSpy / BeautifulSoup4** pour le scraping, **Pytest** pour nos 283 tests, et **Docker**, **Microsoft Azure**, **Git/GitHub** et **VS Code** pour le développement et la mise en production. »

---

### Slide 7 — But du projet & Objectifs (~35 s)
> « Concrètement, à partir d'un simple CV déposé par l'utilisateur, JobMatch identifie, classe et explique les offres les plus pertinentes. Nous avons structuré ce but en **quatre objectifs techniques** :  
> 1. **Collecter et nettoyer** les offres depuis 4 plateformes sur 8 secteurs métiers, en supprimant les doublons par empreinte MD5.  
> 2. **Créer une symétrie canonique** entre le CV et les offres pour les comparer sur le même format.  
> 3. **Combiner une recherche hybride** (sémantique + mots-clés) avec un **reranking calibré** sur une échelle claire de 0 à 100.  
> 4. **Garantir l'explicabilité** sous contrôle de **LangGraph** avec zéro compétence inventée, et **déployer le tout sur Azure**.  
>  
> *(Transition si un autre membre prend la suite)* : Je laisse maintenant la parole à [Prénom] pour la Partie 2 sur les données, *ou* je poursuis avec la Partie 2. »

---

## Compléments pour Steve (si tu présentes aussi Azure, le Bilan ou la Fin)

### Slides 24 & 25 — Partie 5 : Déploiement Cloud & Microsoft Azure (~45 s)
> **Slide 24** : « Passons maintenant à la Partie 5, consacrée à la mise en ligne sur **Microsoft Azure**. »  
> **Slide 25** : « Pour que l'application ne dépende pas d'un ordinateur personnel, nous l'avons hébergée sur **Microsoft Azure**, la plateforme de *Cloud Computing* de Microsoft qui fournit des serveurs virtuels et du stockage à la demande dans le nuage.  
> Concrètement, l'ensemble du système — interface Streamlit, API Flask, PostgreSQL, ChromaDB et Ollama — tourne sur une machine virtuelle en Europe (`belgiumcentral`) et est **accessible en ligne 24h/24** via une URL HTTPS dédiée.  
> Enfin, un point essentiel : **tous les jours à 1h00 du matin**, le serveur lance automatiquement notre script de scraping (`daily_scraper.py`) pour collecter, dédupliquer et indexer les nouvelles offres sans aucune intervention humaine. C'est ainsi que nous sommes passés de **829 offres** lors de l'audit initial à **2 234 offres** aujourd'hui en ligne. »

---

### Slides 38 & 39 — Partie 9 : Nos impressions personnelles (~30 s)
> **Slide 38** : « Avant de conclure, voici un rapide retour d'expérience de notre équipe. »  
> **Slide 39** : « **Excellent projet et très bonne équipe !** Chacun a apporté sa pierre sur les briques IA et données, mais **tout le monde a aussi contribué à l'interface JobMatch** :  
> - De mon côté (**Steve**), j'ai travaillé sur les Phases 0 et 1 (chaîne de données, FastEmbed ONNX), le déploiement **Azure**, **Docker** et l'interface.  
> - **Adrien** sur le scraping multi-sources, le nettoyage, GLiNER, l'indexation et l'interface.  
> - **Rania** sur LangGraph, le retrieval hybride, le reranker, l'explicabilité et l'interface.  
> - **Ibtissam** sur la lettre de motivation FR/EN, l'interface, le débogage et les tests.  
> - **Caroline** sur **Docker**, l'amélioration de l'interface, le débogage et les tests de fiabilité. »

---

### Slides 40, 41 & 42 — Conclusion & Page de fin (~35 s)
> **Slide 41** : « En résumé, nous livrons un pipeline complet multi-sources (**829 offres à l'audit initial, 2 234 aujourd'hui**, 8 secteurs) déployé sur Azure, avec **0 hallucination** grâce à GLiNER et au nœud `validate` de LangGraph, et une excellente précision de recherche (**Top-3 à 100 %**, **MRR 0,812**).  
> Avec recul, nous identifions trois axes d'amélioration : constituer un jeu de CV annotés (*Gold Standard*) pour calibrer les poids du score, accélérer l'inférence LLM sur GPU pour réduire les ~172 s CPU, et remplacer le `JobStore` en mémoire par Redis ou une base SQL. »  
> **Slide 42** : « Merci beaucoup pour votre attention ! Vous pouvez tester le site en ligne ou consulter notre code sur GitHub, et nous sommes maintenant à votre disposition pour répondre à vos questions. »

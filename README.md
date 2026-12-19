# NOCTRA SOCIAL ENGINE — Instagram

## Studio V7 (19/12/2026) — règles prioritaires

- 9 contenus de validation (`studio/films/catalog.yaml`) : 4 démonstrations, 2 avant/après, 2 conseils, 1 offre NOCTRA ;
  bandeau « noctra · Création de sites internet » dès la 1re image, signature commerciale commune en fin de film.
- Couvertures et aperçu de grille : `python -m engine.studio.covers` → `docs/studio/`.
- Bibliothèque musicale : 9 morceaux téléchargés + 22 au catalogue (31), complétée par la tâche `music-refill`.
- Créneaux de publication automatique supprimés du workflow : reprise progressive après validation.

### Socle V6

- **Vrais sites, vrais films** : chaque Reel montre un site de démonstration réellement codé en HTML/CSS/JS
  (`studio/sites/<concept>/`), exécuté dans Chromium et filmé image par image (`engine/studio/render.py`).
  Mise en scène écrite film par film (`studio/films/<id>.js`), structures et habillages différents à chaque fois.
- **Musique** : uniquement la bibliothèque licenciée `assets/music/library.yaml` (titre, auteur, source, licence,
  preuve de téléchargement, restrictions, ambiance, tempo, durée). Morceaux « Content ID » écartés. L'ancien
  générateur (nappe + souffle aux transitions) est **désactivé définitivement**. Mastering FFmpeg -15 LUFS / ≤ -1 dBTP.
- **Contrôle qualité bloquant** (`engine/studio/qc.py`) : compréhension en 2 s, interfaces, mobile, orthographe,
  fluidité, droits et niveau de la musique, zéro prix, zéro faux client, cohérence, format, anti-répétition visuelle.
- **Verrou de publication** (`engine/studio/gate.py`, appelé dans les publieurs Buffer et Instagram) : aucun média
  ne part sans approbation de Nathanael pour ce fichier précis (empreinte SHA-256) + écoute validée du morceau.
  Les anciens contenus (V4/V5) sont bloqués d'office. La garde retire de Buffer toute publication programmée non
  approuvée (`engine/studio/queue.py`), sans jamais toucher aux publications déjà en ligne.
- **Mémoire anti-répétition** : `data/studio/memory.json` (images clés, couleurs, musique, structure, accroche).
- Commandes : `python -m engine.studio.render <id>` puis `python -m engine.studio.qc <id>`.

Agent marketing Instagram autonome : un contenu haut de gamme par jour, une story, des statistiques, de l'optimisation et des rapports. Il tourne 24 h/24 sur GitHub Actions et GitHub Pages (gratuits sur un dépôt public), ordinateur éteint, avec **0 € de budget**. Il utilise l'**API Instagram avec Instagram Login** : aucune Page Facebook n'est nécessaire.

## Règles permanentes NOCTRA (non négociables)

1. **Zéro prix sur Instagram** (15/12/2026) : aucun montant, devise, tarif ni promotion, nulle part (posts, Reels, carrousels, Stories, couvertures, légendes, bio). Bloqué par `engine/guard.py` jusque dans l'envoi à Buffer. On parle uniquement de la **maquette offerte et sans engagement**, de **agencenoctra.com** et des messages privés.
2. **Direction artistique V5** obligatoire (premium, photoréaliste, une identité par secteur) ; jamais de retour aux anciens visuels.
3. **3 à 5 hashtags ciblés** par publication, orientés clients, combinaisons variées ; légendes optimisées pour la recherche Instagram ; appel à l'action vers la maquette et le site.
4. **Aucun doublon** : un même contenu n'est jamais programmé deux fois (contrôle de la file Buffer avant toute création).
5. **Publication confirmée ou rien** (15/12/2026) : une publication n'est réussie que lorsqu'Instagram a renvoyé son lien ; la garde tente en plus de lire la page publique (ou sa version intégrable) pour y retrouver la légende. Objectif : **au moins 3 publications réellement en ligne par jour de diffusion**, idéalement toutes celles prévues.
   - **Garde continue, sans ordinateur** (`watchdog.yml`, `engine/watchdog.py`) : GitHub n'exécutant pas les planifications de ce dépôt, la garde tourne par **relais** — un relais dure ~5 h 20 et fait **un passage toutes les 15 min** (le premier dès son démarrage), puis lance le suivant.
   - **Avant toute relance** : contrôle qualité complet, second contrôle du statut réel du post, lecture de toutes les publications de la chaîne (programmées, en cours, publiées) ; une copie existante est reprise, jamais recréée. Post bloqué : retiré seulement s'il est encore « programmé ». 3 tentatives maximum.
   - **Anti-boucle** (`engine/relay.py`) : un relais ne passe la main qu'après 4 h minimum (au plus 6 par jour), jamais si une autre garde existe, plafond de 8 exécutions par 24 h ; un relais en double s'arrête aussitôt. Arrêt : variable `WATCHDOG = off` ou annulation de l'exécution.
   - **Mode prudent** : si un test automatique échoue, la garde continue de contrôler mais ne relance plus rien, et alerte.
6. **Contrôle qualité automatique** (`engine/preflight.py`) à la programmation, avant chaque relance, juste avant l'envoi à Buffer (dernier verrou) et en audit quotidien : zéro prix, 3 à 5 hashtags uniques, maquette offerte et sans engagement, agencenoctra.com, longueur et première ligne de la légende, visuels présents, formats et proportions Instagram, vidéos H.264 9:16 de 3 à 90 s, aucun contenu en double.
7. **Anti-fuite (dépôt public)** (`engine/secretscan.py`) : clés uniquement dans les Secrets GitHub ; chaque enregistrement automatique est refusé s'il contient un motif de clé ou la valeur d'un secret ; test sur tous les fichiers suivis.
8. **Bilan quotidien** après 21 h 30 : liens des publications confirmées, statistiques Buffer, publications en attente ou en échec, alertes — fichier `reports/AAAA-MM-JJ.md` et commentaire de l'issue « Rapports » (e-mail GitHub), plus une notification Claude chaque soir.
9. 0 € : aucun abonnement, aucune publicité payante ; aucun abonnement/like/commentaire/message automatisé ; aucun faux client ni faux témoignage.

## Publication via Buffer (offre gratuite)

Meta refuse pour l'instant de créer une app avec un compte Facebook récent. Le moteur publie donc via l'**API GraphQL gratuite de Buffer** (`publisher: buffer` dans `config.yaml`) :
- Instagram est connecté **dans Buffer** ;
- le moteur importe les médias chez Buffer depuis GitHub Pages, puis crée le post (Reel, carrousel ou story) en publication automatique ;
- offre gratuite : 3 chaînes, 10 publications programmées par chaîne, quota de requêtes mensuel. Le moteur consomme environ 20 requêtes par jour et s'arrête à 2 400 par mois ;
- statistiques Buffer : j'aime, commentaires, partages, enregistrements, temps de visionnage des Reels (mises à jour une fois par jour). Les visites du profil et les abonnés en ligne ne sont pas fournis par Buffer.

Secret GitHub : `BUFFER_API_KEY`, la clé créée dans Buffer → Paramètres → API, avec les accès posts, assets:write et assets:read. Variables facultatives : `BUFFER_ORG_ID`, `BUFFER_CHANNEL_ID` (affichées par le diagnostic).

Le mode API Instagram Login reste disponible (`publisher: instagram`) si une app Meta est créée plus tard.

## Ce que fait l'agent

| Quand | Quoi |
|---|---|
| Chaque jour, au meilleur créneau (08:10, 12:20 ou 18:40) | Il publie **un contenu premium**. Le plus souvent un **Reel** animé (typographie en mouvement, sphère bleue, barre de progression, nappe sonore originale générée par le code), sinon un **carrousel** (4 mises en page en rotation pour une grille variée) ou une **démo avant/après** par métier. Il publie ensuite **une story** : un aperçu du post ou un rappel de l'offre de maquette gratuite. |
| Avant chaque publication | **Contrôle qualité** : taille, marges, contraste, texte qui déborde, image vide, format vidéo, durée, légende et mots interdits. Il vérifie aussi l'**arrêt d'urgence**. |
| 20 h 30 | Il récupère les **statistiques** (vues, portée, partages, enregistrements, visites du profil, clics vers le site, abonnés en ligne par heure) et les **demandes de maquette** attribuées. Puis il met à jour l'**optimisation** (formats, thèmes, créneaux) et le **rapport quotidien** ; le lundi, il ajoute le **bilan de la semaine**. Il renouvelle le **jeton** si besoin et met à jour le **tableau de bord**. |
| Lundi 6 h | **Veille** sur les tendances Google Belgique, l'actualité métier et les blogs et sitemaps publics des concurrents. Elle génère de **nouveaux sujets**, chacun passé au contrôle qualité. |

### Identité visuelle « Noir Glass »

Elle reprend celle d'agencenoctra.com :
- police **Plus Jakarta Sans** (celle du site) ;
- noir profond, bleu signature `#0866FF` ;
- sphère de verre bleue dessinée par le code, cartes vitrées à filet fin.

Tout est généré par le moteur : aucun modèle, aucune banque d'images.

### Légendes

Chaque légende suit la même structure :
- une accroche de 125 caractères maximum (visible avant « plus ») ;
- la valeur du post ;
- une invitation à enregistrer ou à partager ;
- l'appel à la maquette gratuite ;
- une ligne de mots-clés (métier + Liège, Wallonie, Belgique : la recherche Instagram lit les légendes) ;
- 3 à 5 hashtags précis.

### Optimisation

Le score de chaque post est calculé ainsi :

| Signal | Points |
|---|---|
| Demande de maquette | 50 |
| Visite du profil | 4 |
| Partage | 4 |
| Enregistrement | 3 |
| Commentaire | 2 |
| J'aime | 0,5 |
| Vue | 0,02 |

Le choix du créneau combine les abonnés en ligne et les résultats réels, avec 20 % d'exploration.

## Interdits et garde-fous

- **0 €** :
  - pas de publicité : les points d'accès payants sont bloqués ;
  - pas d'abonnement ;
  - seules l'API officielle Instagram et GitHub sont joignables.
- **Aucun abonnement, like, commentaire ni message de prospection automatisé.** Le moteur refuse techniquement toute écriture vers `/likes`, `/follow`, `/comments` et `/messages`.
- **Pas de faux client, de faux témoignage ni de chiffre inventé, et aucune mention de l'IA.** Les démos portent toujours sur des entreprises **fictives**, avec la mention « CONCEPT · entreprise fictive » sur le visuel et dans la légende.
- **Anti-doublon** :
  - le même sujet ne revient pas avant 3 mois, et toujours sous un autre format ;
  - un post identique ne revient pas avant 8 mois ;
  - les textes proches sont refusés.
- **Arrêt d'urgence**, au choix :
  - commenter `STOP` sur l'issue « Rapport quotidien », depuis l'application GitHub sur téléphone (`REPRENDRE` pour relancer) ;
  - le bouton de l'admin NOCTRA ;
  - la variable `PUBLISHING_PAUSED`.
- **Persistance** : écriture atomique, somme de contrôle, sauvegarde et restauration automatique, historique git.

## Répondeur aux messages (option, dans `site-patch/`)

Il répond **uniquement aux messages reçus**, en se présentant comme « assistant automatique ».

1. Il pose 5 questions : activité, ville, site actuel, objectif, contact.
2. Il évalue la piste (🔥 chaude, 🌤 tiède, ❄️ froide).
3. Il envoie le résumé à **Kevin sur Telegram**.

À tout moment, un « humain » écrit par le prospect transfère la conversation à l'équipe. Si vous répondez vous-même dans une conversation, l'assistant s'y tait pendant 7 jours. Il ne relance jamais.

**Limite :**
- **Phase de test :** sans validation de Meta, il ne répond qu'aux comptes ajoutés comme testeurs de l'app.
- **Pour tous les prospects :** il faut l'« accès avancé » à la permission `instagram_business_manage_messages`. Il s'obtient par un examen de l'app (gratuit) et une vérification d'entreprise, qui demande un numéro BCE.

## Connexion du compte Instagram — étape par étape

### Étape 1 — Préparer le compte (5 min, dans l'application Instagram)
1. Ouvrez *Profil → Menu ☰ → Paramètres → Type de compte et outils*.
2. Choisissez **Passer à un compte professionnel**, puis **Entreprise** (et non Créateur : l'API ne publie les stories que pour les comptes Entreprise).
3. Catégorie : « Service de conception de sites web » ou équivalent.
4. **Lien de la bio** : `https://agencenoctra.com/maquette/?utm_source=instagram&utm_medium=social&utm_campaign=social_engine&utm_content=bio`

### Étape 2 — Créer l'app Meta (10 min, sur ordinateur)
1. Allez sur **developers.facebook.com**, connectez-vous et acceptez de devenir développeur. C'est gratuit et sans carte bancaire.
2. **Créer une app** → choisissez le cas d'usage Instagram (intitulé du type « Gérer les messages et le contenu sur Instagram ») → type **Entreprise** si on vous le demande. Nom : `NOCTRA Social Engine`.
3. Dans l'app : **Instagram → Configuration de l'API avec Instagram Login**.
4. Section **« Générer des jetons d'accès »** :
   - cliquez sur **Ajouter un compte** ;
   - connectez-vous avec le compte Instagram NOCTRA ;
   - acceptez les autorisations : `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights` (et `instagram_business_manage_messages` si vous voulez le répondeur).
5. Cliquez sur **Générer le jeton**, puis copiez-le. **Ne le collez nulle part ailleurs que dans GitHub** (étape 4).
6. Notez la date du jour : c'est `IG_TOKEN_DATE`.

L'app peut rester en mode développement : vous en êtes l'administrateur, et elle publie sur votre propre compte.

### Étape 3 — Vérifier le jeton (2 min, facultatif)
`python tools/instagram_check.py`, sur votre ordinateur. Le jeton reste masqué. Le script affiche :
- `IG_USER_ID` ;
- le type de compte ;
- si la publication et les statistiques sont autorisées.

Sans Python, le champ « ID utilisateur Instagram » de la même page du tableau de bord Meta donne `IG_USER_ID`.

### Étape 4 — GitHub (10 min)
1. Créez un dépôt **public** `noctra-social-engine` et déposez-y ce dossier.
2. *Settings → Pages → Source :* **GitHub Actions**.
3. *Settings → Secrets and variables → Actions → **Secrets*** :
   - `IG_ACCESS_TOKEN` : le jeton ;
   - `IG_USER_ID` : l'identifiant ;
   - `GH_ADMIN_TOKEN` : sert au renouvellement automatique du jeton, voir ci-dessous.
4. **Variables** :
   - `IG_TOKEN_DATE` : AAAA-MM-JJ ;
   - `DRY_RUN` : `true` au début.
5. Pour `GH_ADMIN_TOKEN`, allez dans *GitHub → Settings → Developer settings → Fine-grained tokens → Generate* et réglez :
   - **Only select repositories** : `noctra-social-engine` ;
   - **Permissions → Secrets : Read and write** ;
   - expiration de 1 an.

   C'est ce qui permet au moteur de ranger lui-même le jeton Instagram prolongé de 60 jours, chaque semaine.

### Étape 5 — Tester puis passer en production
1. *Actions → NOCTRA Social Engine → Run workflow → `doctor`* : le diagnostic ne doit afficher aucun point bloquant.
2. *Run workflow → `publish-now`* en `DRY_RUN=true` : tout est fabriqué et simulé. Regardez les visuels dans `docs/media`.
3. Passez la variable `DRY_RUN` à `false`, puis *Run workflow → `publish-now`* : premier vrai post.
4. Ensuite, tout est automatique.

### Étape 6 — Site NOCTRA (tableau de bord dans l'admin, demandes de maquette, répondeur)
Ces fichiers sont dans `site-patch/` (fonctions Netlify, gratuites) :
- `marketing-feed` : origine des demandes, sans données personnelles ;
- `marketing-pause` : bouton d'arrêt d'urgence ;
- `marketing-ig-token` : coffre du jeton ;
- `instagram-webhook` : répondeur ;
- `admin-marketing.html` : tableau de bord dans l'admin ;
- `utm-capture.js` : origine des visites.

Je les installe dès que j'ai accès au code source du site.

## Limites connues

- **Stories** : comptes Entreprise uniquement. L'API ne permet ni lien cliquable ni sondage dans une story.
- **Liens** : il n'y a pas de lien cliquable dans les posts Instagram. Les demandes passent par le lien de la bio et sont attribuées à la dernière publication des 7 jours précédents.
- **Musique** : la bibliothèque musicale Instagram n'est pas accessible par l'API. Les Reels utilisent une nappe sonore originale générée par le code, sans droits d'auteur.
- **Renouvellement du jeton** : il est automatique avec `GH_ADMIN_TOKEN`. Sans lui, le rapport vous prévient 10 jours avant l'expiration. Si le jeton expire (60 jours sans renouvellement), il faut en générer un nouveau à l'étape 2.
- **Horaires** : GitHub peut décaler une exécution de quelques minutes. Les créneaux suivent l'heure d'hiver ; en été, la tolérance du moteur absorbe le décalage d'une heure.
- **Concurrents** : seuls leurs blogs et sitemaps publics sont lus. L'aspiration de comptes Instagram est interdite.

## Commandes locales
```
pip install -r requirements.txt      # + ffmpeg
python -m pytest -q                  # 20 tests
node site-patch/test_marketing.mjs   # 15 vérifications (flux, notifications Kevin, répondeur)
python -m engine.main local          # cycle complet en simulation
python -m engine.main doctor
```

## Mise en production V7 (19/12/2026)

- **Validation officielle** des 9 contenus V7 par Nathanael (19/12/2026, 16:24) : approbations SHA-256 dans
  `data/studio/approvals.json` (vidéos, couvertures, Stories dérivées) et 9 musiques passées au statut « valide ».
- **Publication quotidienne** (`engine/studio/daily.py`) : 1 Reel approuvé par jour à 12:20 (Bruxelles) + sa Story
  4 h plus tard, exécutée par la garde permanente (watchdog, relais toutes les 15 min, aucun ordinateur allumé).
  Répartition 50/20/20/10, jamais deux formats identiques d'affilée, anti-doublon (état + lecture de la file Buffer),
  suivi du statut réel et relance (3 tentatives), alerte quand le stock approuvé passe sous 3. Stock vide → rien.
- **Nouveaux univers** : produits par lots, contrôlés (QC bloquant), puis présentés à Nathanael ; aucun n'entre dans
  le stock publiable sans son approbation. Premier lot : Valdor (hôtellerie).
- **NOCTRA SOCIAL PROSPECTOR** (`engine/prospector.py`) : jusqu'à 20 prospects qualifiés par jour depuis
  OpenStreetMap (ODbL), constats vérifiés sur le site existant, DM Instagram + e-mail personnalisés en brouillon,
  top 3 du jour. Aucun envoi automatique, aucune lecture d'Instagram. Données chiffrées (`NOCTRA_CRM_KEY`).
- **Control Center** : flux chiffré `data/crm/control-center.enc` + module Netlify prêt à intégrer
  (`integrations/control-center/`), filtré par rôle (Nathanael : tout ; Kevin : prospects, top 3, tâches, publications).
- **Arrêt d'urgence** inchangé : `data/PAUSE`, variable `PUBLISHING_PAUSED`, « STOP » sur l'issue des rapports, ou
  `studio_v6.publication_auto: false`.

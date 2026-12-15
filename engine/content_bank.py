"""Banque de contenus originaux NOCTRA.

Règles éditoriales (vérifiées par les tests) :
- aucun faux client, aucun faux témoignage, aucune statistique inventée ;
- aucune mention de l'intelligence artificielle ;
- ton positif, utile, élégant ; jamais de dénigrement ;
- chaque contenu renvoie vers agencenoctra.com et met en avant la maquette gratuite.
"""

# ---------------------------------------------------------------------------
# 1. Carrousels éditoriaux (conseils concrets, process, offre)
#    slides : [titre de couverture, (titre, texte)..., CTA géré par le moteur]
# ---------------------------------------------------------------------------
EDITORIAL = [
    {
        "id": "ed-5-signes",
        "theme": "audit",
        "title": "5 signes qu'un site mérite une nouvelle version",
        "points": [
            ("Le copyright affiche une année ancienne", "Un détail, mais c'est souvent la première chose qu'un client remarque en bas de page."),
            ("Le site est difficile à lire sur téléphone", "Texte minuscule, zoom obligatoire : le visiteur repart vite."),
            ("Aucun formulaire de devis", "Si demander un devis prend plus de 30 secondes, beaucoup abandonnent."),
            ("Les photos ne montrent pas votre travail", "Vos chantiers et votre équipe rassurent mieux que n'importe quelle image d'illustration."),
            ("Vous n'osez plus donner l'adresse", "Si vous hésitez à partager votre site, c'est qu'il ne vous ressemble plus."),
        ],
    },
    {
        "id": "ed-mobile",
        "theme": "mobile",
        "title": "Votre site sur téléphone : le test des 10 secondes",
        "points": [
            ("Ouvrez votre site sur votre téléphone", "Sans zoomer. Comprenez-vous immédiatement ce que vous proposez ?"),
            ("Cherchez votre numéro", "Il doit être visible et cliquable en un seul geste."),
            ("Demandez un devis", "Le formulaire doit se remplir avec le pouce, sans frustration."),
            ("Regardez vos photos", "Elles doivent s'afficher nettes et rapidement."),
        ],
    },
    {
        "id": "ed-devis",
        "theme": "conversion",
        "title": "Un bon formulaire de devis tient en 5 champs",
        "points": [
            ("Nom", "Pour personnaliser votre réponse."),
            ("Téléphone ou e-mail", "Laissez le client choisir comment il préfère être recontacté."),
            ("Type de projet", "Une liste simple : rénovation, installation, dépannage…"),
            ("Commune", "Pour savoir tout de suite si vous intervenez."),
            ("Une photo (facultative)", "Souvent, une image vaut trois appels."),
        ],
    },
    {
        "id": "ed-seo-local",
        "theme": "seo-local",
        "title": "Être trouvé près de chez vous : 4 bases du référencement local",
        "points": [
            ("Nommez vos communes", "Indiquez clairement les villes où vous intervenez."),
            ("Une page par service", "Une page « chauffage » et une page « sanitaire » valent mieux qu'une page fourre-tout."),
            ("Des coordonnées identiques partout", "Même nom, même adresse, même numéro sur le site et sur votre fiche Google."),
            ("Des titres de page explicites", "« Couvreur à Seraing » parle mieux qu'« Accueil »."),
        ],
    },
    {
        "id": "ed-maquette",
        "theme": "maquette",
        "title": "Comment fonctionne la maquette gratuite NOCTRA",
        "points": [
            ("1. Vous nous parlez de votre activité", "Quelques informations via le formulaire en ligne."),
            ("2. Nous imaginons votre futur site", "Une maquette personnalisée, à vos couleurs."),
            ("3. Vous la découvrez", "Vous voyez le résultat avant toute décision."),
            ("4. Vous décidez librement", "Aucun engagement : si elle ne vous plaît pas, on en reste là."),
        ],
    },
    {
        "id": "ed-maquette-avant",
        "theme": "offre",
        "title": "Voyez votre futur site avant de vous engager",
        "points": [
            ("Une maquette sur mesure", "Conçue pour votre activité, à vos couleurs, avec vos contenus."),
            ("Gratuite et sans engagement", "Vous la découvrez, puis vous décidez librement."),
            ("Un vrai premier aperçu", "Pages, typographies, images : tout ce que vos clients verront."),
            ("Pour la demander", "Lien en bio ou message privé : agencenoctra.com"),
        ],
    },
    {
        "id": "ed-photos",
        "theme": "contenu",
        "title": "Les photos qui rassurent vraiment vos clients",
        "points": [
            ("Votre équipe au travail", "Les visages créent la confiance avant même le premier appel."),
            ("Un chantier avant / après", "La meilleure preuve de votre savoir-faire."),
            ("Vos outils et votre atelier", "Ils montrent le sérieux et l'expérience."),
            ("La lumière du jour", "Une photo de smartphone bien éclairée suffit souvent."),
        ],
    },
    {
        "id": "ed-premiere-impression",
        "theme": "image",
        "title": "Ce que votre site dit de vous avant même qu'on vous appelle",
        "points": [
            ("Votre sérieux", "Un site soigné suggère un travail soigné."),
            ("Votre disponibilité", "Horaires, zone, délais : le client veut savoir s'il peut compter sur vous."),
            ("Votre spécialité", "Ce que vous faites mieux que personne doit se voir en une phrase."),
            ("Votre proximité", "Un vrai numéro, une vraie adresse, de vraies photos."),
        ],
    },
    {
        "id": "ed-page-accueil",
        "theme": "structure",
        "title": "La page d'accueil idéale pour un artisan, en 5 blocs",
        "points": [
            ("Une phrase claire", "Votre métier et votre zone, dès le haut de la page."),
            ("Vos services", "3 à 6 prestations, chacune avec une courte explication."),
            ("Vos réalisations réelles", "Des photos de vos chantiers, jamais d'images empruntées."),
            ("Votre zone d'intervention", "La liste des communes desservies."),
            ("Un bouton « Demander un devis »", "Visible à tout moment, surtout sur téléphone."),
        ],
    },
    {
        "id": "ed-vitesse",
        "theme": "technique",
        "title": "Un site rapide, c'est d'abord des images bien préparées",
        "points": [
            ("Redimensionnez vos photos", "Inutile d'envoyer une image de 6000 pixels pour l'afficher en 1200."),
            ("Choisissez le bon format", "Les formats modernes pèsent bien moins lourd à qualité égale."),
            ("Limitez les animations lourdes", "L'élégance passe par la sobriété."),
            ("Testez sur une connexion mobile", "C'est là que vos clients vous découvrent."),
        ],
    },
    {
        "id": "ed-refonte-etapes",
        "theme": "process",
        "title": "Une refonte de site, étape par étape",
        "points": [
            ("La maquette", "Vous voyez la direction avant tout engagement."),
            ("Vos contenus", "Textes, photos, services : nous vous guidons."),
            ("La réalisation", "Votre site prend vie, adapté au téléphone et à l'ordinateur."),
            ("La mise en ligne", "Votre nouveau site est publié, prêt à recevoir vos demandes."),
        ],
    },
    {
        "id": "ed-avis",
        "theme": "confiance",
        "title": "Vos avis Google sont une richesse : montrez-les",
        "points": [
            ("Mettez-les en valeur", "Un lien vers vos avis réels rassure immédiatement."),
            ("Répondez-y", "Une réponse courte et polie montre votre sérieux."),
            ("Demandez-les", "Après un chantier réussi, un simple lien suffit."),
            ("Jamais de faux avis", "La confiance se gagne avec de vrais clients, toujours."),
        ],
    },
    {
        "id": "ed-erreurs-contact",
        "theme": "conversion",
        "title": "4 détails qui font perdre des demandes de contact",
        "points": [
            ("Un numéro non cliquable", "Sur téléphone, le client doit pouvoir appeler en un geste."),
            ("Un formulaire trop long", "Chaque champ en trop fait abandonner quelqu'un."),
            ("Aucun message de confirmation", "Le client doit savoir que sa demande est bien partie."),
            ("Une adresse e-mail introuvable", "Montrez clairement comment vous joindre."),
        ],
    },
    {
        "id": "ed-commerce",
        "theme": "commerce",
        "title": "Commerçants : ce que vos clients cherchent sur votre site",
        "points": [
            ("Vos horaires", "À jour, y compris les jours fériés."),
            ("Votre adresse et l'accès", "Parking, transports, plan."),
            ("Ce que vous proposez", "Vos spécialités, vos produits phares."),
            ("Comment réserver ou commander", "Un lien direct, sans détour."),
        ],
    },
    {
        "id": "ed-beaute",
        "theme": "beaute",
        "title": "Instituts et barbiers : un site à votre nom, en plus de la réservation",
        "points": [
            ("Votre univers", "Une ambiance, des photos, votre style."),
            ("Vos prestations", "Clairement présentées, avec ce qui est inclus."),
            ("Votre lien de réservation", "Le site complète votre plateforme, il ne la remplace pas."),
            ("Votre visibilité", "Un site à votre nom vous appartient, quoi qu'il arrive."),
        ],
    },
    {
        "id": "ed-checklist-hiver",
        "theme": "saison",
        "title": "Chauffagistes : préparer son site pour la saison de chauffe",
        "points": [
            ("Un bouton « Dépannage » visible", "En haut de page, cliquable sur téléphone."),
            ("Vos délais d'intervention", "Le client en panne veut savoir quand vous passez."),
            ("Les contrats d'entretien", "Présentez-les simplement."),
            ("Les primes disponibles", "Un renvoi vers les informations officielles aide à décider."),
        ],
    },
    {
        "id": "ed-nom-domaine",
        "theme": "technique",
        "title": "Votre nom de domaine : un actif à protéger",
        "points": [
            ("Vérifiez son renouvellement", "Un domaine expiré peut être racheté par n'importe qui."),
            ("Gardez l'accès", "Le compte doit être à votre nom, pas seulement à celui d'un prestataire."),
            ("Une adresse e-mail à votre nom", "contact@votre-entreprise inspire plus confiance."),
            ("Notez les dates", "Une alerte dans votre agenda évite les mauvaises surprises."),
        ],
    },
    {
        "id": "ed-pourquoi-maquette",
        "theme": "maquette",
        "title": "Pourquoi nous montrons votre site avant de vous demander quoi que ce soit",
        "points": [
            ("Parce qu'un site se juge en le voyant", "Les promesses ne remplacent pas un vrai aperçu."),
            ("Parce que c'est votre entreprise", "Vous devez vous y reconnaître dès le premier regard."),
            ("Parce que la confiance se mérite", "Nous préférons vous convaincre par le résultat."),
            ("Parce que vous restez libre", "Aucun engagement, aucune pression."),
        ],
    },
    {
        "id": "ed-premiers-pas-en-ligne",
        "theme": "debuter",
        "title": "Pas encore de site ? Par où commencer",
        "points": [
            ("Clarifiez votre offre", "Trois ou quatre services principaux, décrits simplement."),
            ("Rassemblez vos photos", "Vos réalisations, votre atelier, votre équipe."),
            ("Choisissez votre zone", "Les communes où vous voulez vraiment travailler."),
            ("Pensez au contact", "Téléphone, formulaire, horaires : tout doit être évident."),
            ("Voyez avant de décider", "Une maquette vous montre le résultat avant tout engagement."),
        ],
    },
    {
        "id": "ed-textes-qui-vendent",
        "theme": "contenu",
        "title": "Écrire les textes de son site : 4 règles simples",
        "points": [
            ("Parlez du client, pas de vous", "Commencez par son problème, puis montrez votre solution."),
            ("Une idée par paragraphe", "Des phrases courtes se lisent mieux sur téléphone."),
            ("Des mots concrets", "« Remplacement de châssis à Liège » plutôt que « solutions sur mesure »."),
            ("Une action à la fin", "Chaque page se termine par un moyen de vous contacter."),
        ],
    },
    {
        "id": "ed-page-services",
        "theme": "structure",
        "title": "La page services idéale, en 4 blocs",
        "points": [
            ("Ce que vous faites", "Le service expliqué en deux phrases claires."),
            ("Pour qui", "Les situations dans lesquelles on fait appel à vous."),
            ("Comment ça se passe", "Les étapes, du premier contact à la fin du chantier."),
            ("La prochaine étape", "Un bouton pour demander un devis ou appeler."),
        ],
    },
    {
        "id": "ed-horaires",
        "theme": "a-jour",
        "title": "Jours fériés et congés : prévenez vos clients",
        "points": [
            ("Affichez vos fermetures", "Un bandeau en haut du site suffit."),
            ("Mettez à jour votre fiche d'établissement", "Les horaires spéciaux évitent les déplacements inutiles."),
            ("Indiquez une solution", "Une date de retour ou un contact pour les urgences."),
            ("Retirez l'info au retour", "Un message périmé donne une impression d'abandon."),
        ],
    },
    {
        "id": "ed-logo-couleurs",
        "theme": "image",
        "title": "Votre identité visuelle sur le web : l'essentiel",
        "points": [
            ("Un logo lisible en petit", "Il doit rester net dans un onglet de navigateur."),
            ("Deux ou trois couleurs", "Utilisées partout de la même façon."),
            ("Une typographie lisible", "L'élégance passe d'abord par le confort de lecture."),
            ("De la cohérence", "Site, véhicules, cartes de visite : la même image partout."),
        ],
    },
    {
        "id": "ed-faq",
        "theme": "contenu",
        "title": "Une FAQ qui travaille pour vous",
        "points": [
            ("Notez les questions qu'on vous pose", "Au téléphone, sur chantier, par message."),
            ("Répondez simplement", "Deux ou trois phrases par question."),
            ("Rassurez sur les points sensibles", "Délais, déplacements, déroulement d'un devis."),
            ("Gagnez du temps", "Moins d'appels pour des questions simples, plus pour des projets."),
        ],
    },
    {
        "id": "ed-securite",
        "theme": "technique",
        "title": "Le petit cadenas qui rassure vos visiteurs",
        "points": [
            ("Le https n'est pas une option", "Sans lui, les navigateurs signalent votre site comme non sécurisé."),
            ("Les formulaires doivent être protégés", "Vos clients y laissent leurs coordonnées."),
            ("Les mises à jour comptent", "Un site entretenu est un site moins exposé."),
            ("Les sauvegardes aussi", "Pour repartir vite en cas de problème."),
        ],
    },
    {
        "id": "ed-reseaux-et-site",
        "theme": "strategie",
        "title": "Réseaux sociaux et site web : qui fait quoi ?",
        "points": [
            ("Les réseaux attirent l'attention", "On vous découvre en faisant défiler son fil."),
            ("Le site convainc", "On y trouve vos services, vos réalisations, vos coordonnées."),
            ("Vous possédez votre site", "Un réseau peut changer ses règles, votre site reste à vous."),
            ("Reliez les deux", "Chaque publication peut renvoyer vers une page précise."),
        ],
    },
    {
        "id": "ed-deroulement-noctra",
        "theme": "process",
        "title": "Comment se déroule un projet avec NOCTRA",
        "points": [
            ("Vous nous présentez votre activité", "Quelques informations suffisent."),
            ("Nous préparons votre maquette", "Gratuite, personnalisée, sans engagement."),
            ("Vous validez ou ajustez", "Rien ne se fait sans votre accord."),
            ("Nous construisons et mettons en ligne", "Avec un accompagnement si vous le souhaitez."),
        ],
    },
    {
        "id": "ed-sur-mesure",
        "theme": "offre",
        "title": "Un site pensé pour votre métier, pas un modèle",
        "points": [
            ("Une direction artistique", "Couleurs, typographies et images propres à votre marque."),
            ("Une structure qui convertit", "Chaque page mène vers une seule action : vous contacter."),
            ("Rapide sur téléphone", "Là où vos clients vous découvrent en premier."),
            ("Pour commencer", "Une maquette gratuite et sans engagement : agencenoctra.com"),
        ],
    },
    {
        "id": "ed-entretien-site",
        "theme": "technique",
        "title": "Un site, ça s'entretient comme un outil de travail",
        "points": [
            ("Vérifiez vos formulaires", "Envoyez-vous une demande test de temps en temps."),
            ("Relisez vos coordonnées", "Un numéro changé, et ce sont des clients perdus."),
            ("Rafraîchissez vos photos", "Vos dernières réalisations sont vos meilleures."),
            ("Faites-vous accompagner si besoin", "Pour vous concentrer sur votre métier."),
        ],
    },
    {
        "id": "ed-avant-de-choisir-agence",
        "theme": "conseil",
        "title": "5 questions à poser avant de choisir qui fera votre site",
        "points": [
            ("Puis-je voir le résultat avant de payer ?", "Un aperçu concret évite les mauvaises surprises."),
            ("L'offre est-elle claire ?", "Ce qui est inclus, ce qui ne l'est pas."),
            ("À qui appartient le site ?", "Votre nom de domaine et vos contenus doivent rester à vous."),
            ("Qui s'occupe des mises à jour ?", "Vous, l'agence, ou les deux."),
            ("Quels délais ?", "Une date de mise en ligne réaliste et annoncée."),
        ],
    },
]

# ---------------------------------------------------------------------------
# 2. Matrice secteur × angle : posts uniques et précis par métier
# ---------------------------------------------------------------------------
SECTORS = [
    {"key": "chauffagiste", "name": "chauffagistes", "client": "un client sans chauffage", "proof": "vos installations de chaudières et de pompes à chaleur", "urgent": True},
    {"key": "toiture", "name": "couvreurs", "client": "un propriétaire qui découvre une fuite", "proof": "vos toitures avant et après", "urgent": True},
    {"key": "menuiserie", "name": "menuisiers", "client": "un particulier qui rêve de nouveaux châssis", "proof": "vos escaliers, châssis et aménagements sur mesure", "urgent": False},
    {"key": "electricien", "name": "électriciens", "client": "un propriétaire qui doit mettre son installation en conformité", "proof": "vos tableaux, bornes de recharge et rénovations", "urgent": True},
    {"key": "plombier", "name": "plombiers", "client": "une famille face à une fuite", "proof": "vos salles de bain rénovées", "urgent": True},
    {"key": "carrelage", "name": "carreleurs", "client": "un couple qui imagine sa nouvelle salle de bain", "proof": "vos poses de carrelage et vos finitions", "urgent": False},
    {"key": "carrosserie", "name": "carrossiers", "client": "un conducteur après un accrochage", "proof": "vos réparations avant et après", "urgent": True},
    {"key": "garage", "name": "garages", "client": "un automobiliste qui cherche un entretien près de chez lui", "proof": "votre atelier et votre équipe", "urgent": False},
    {"key": "beaute", "name": "instituts de beauté", "client": "une cliente qui cherche un soin près de chez elle", "proof": "votre espace et vos prestations", "urgent": False},
    {"key": "barbier", "name": "barbiers", "client": "un client qui cherche une coupe pour samedi", "proof": "vos coupes et votre salon", "urgent": False},
    {"key": "immobilier", "name": "agences immobilières", "client": "un propriétaire qui veut vendre", "proof": "vos biens et votre connaissance du quartier", "urgent": False},
    {"key": "horeca", "name": "restaurants et cafés", "client": "un groupe qui cherche où réserver ce soir", "proof": "votre carte, votre salle et vos plats", "urgent": False},
]

ANGLES = [
    {
        "key": "trouvable",
        "theme": "seo-local",
        "headline": "{Name} : êtes-vous trouvable au moment où l'on vous cherche ?",
        "body": "Quand {client} tape votre métier et sa commune sur son téléphone, votre site doit apparaître, se lire en un coup d'œil et permettre de vous appeler en un geste.",
        "tip": "Indiquez clairement vos communes d'intervention et donnez à chaque service sa propre page.",
        "variants": [
            ("Avant d'appeler, {client} compare souvent deux ou trois noms trouvés en ligne. Celui dont le site répond tout de suite à ses questions a une longueur d'avance.", "Rédigez une phrase d'accueil qui dit qui vous êtes, ce que vous faites et où, sans jargon."),
            ("Une fiche d'établissement soignée et un site clair travaillent ensemble : l'une attire le regard, l'autre transforme la visite en prise de contact.", 'Utilisez exactement le même nom, la même adresse et le même numéro partout en ligne.'),
        ],
    },
    {
        "key": "preuve",
        "theme": "confiance",
        "headline": "{Name} : montrez ce que vous savez faire",
        "body": "Rien ne rassure plus que {proof}. Ce sont vos meilleures cartes de visite, à condition qu'elles soient bien mises en valeur.",
        "tip": "Une galerie de vrais chantiers, classés par type de travaux, vaut mieux que dix paragraphes.",
        "variants": [
            ('{Client} veut voir avant de croire. Des images réelles de {proof} parlent pour vous, même quand vous êtes occupé sur le terrain.', 'Prenez systématiquement une photo avant et une photo après chaque intervention.'),
            ("Les images de banque d'images se reconnaissent vite. Montrer {proof}, c'est montrer une entreprise qui existe vraiment et qui assume son travail.", 'Ajoutez sous chaque photo une courte légende : le lieu, le type de travaux, la difficulté.'),
        ],
    },
    {
        "key": "appel",
        "theme": "conversion",
        "headline": "{Name} : un client doit pouvoir vous appeler en un seul geste",
        "body": "Sur téléphone, {client} n'a pas envie de recopier un numéro. Un bouton d'appel bien visible, en haut de chaque page, change tout.",
        "tip": "Vérifiez aujourd'hui que votre numéro est cliquable sur mobile.",
        "variants": [
            ('Entre deux tâches, {client} veut un contact immédiat. Si votre numéro est caché dans une page « Contact », une partie des appels se perd en route.', "Gardez un bouton d'appel fixe en bas de l'écran sur mobile."),
            ("Tout le monde ne téléphone pas : certains préfèrent écrire. Proposer l'appel et un message rapide, c'est laisser {client} choisir sa façon de vous joindre.", 'Affichez vos plages de disponibilité à côté du numéro pour éviter les appels manqués.'),
        ],
    },
    {
        "key": "devis",
        "theme": "conversion",
        "headline": "{Name} : simplifiez la demande de devis",
        "body": "Un formulaire court — nom, contact, type de projet, commune, photo facultative — permet à {client} de vous écrire en moins d'une minute.",
        "tip": "Moins de champs, plus de demandes : gardez l'essentiel.",
        "variants": [
            ('Quand {client} prend le temps de demander un devis, il est déjà à moitié convaincu. Un formulaire qui bloque ou qui pose trop de questions casse cet élan.', 'Envoyez une confirmation automatique qui annonce quand vous répondrez.'),
            ('Une demande de devis claire vous fait aussi gagner du temps : vous recevez les bonnes informations dès le départ et vous rappelez {client} avec une réponse précise.', 'Proposez de joindre une photo : vous estimerez le travail plus vite.'),
        ],
    },
    {
        "key": "zone",
        "theme": "seo-local",
        "headline": "{Name} : dites clairement où vous intervenez",
        "body": "{Client} veut savoir tout de suite si vous vous déplacez chez lui. Une liste claire de vos communes évite les hésitations.",
        "tip": "Ajoutez votre zone d'intervention sur la page d'accueil et dans le pied de page.",
        "variants": [
            ("{Client} ne veut pas appeler pour s'entendre dire que vous ne venez pas jusque chez lui. Afficher votre rayon d'action, c'est respecter son temps et le vôtre.", "Ajoutez une petite carte ou une liste de communes sur votre page d'accueil."),
            ("Être précis sur votre zone, c'est aussi attirer les clients qui sont vraiment proches de vous, ceux avec qui vous travaillez le plus facilement.", 'Créez une page par grande zone desservie, avec des exemples de travaux réalisés sur place.'),
        ],
    },
    {
        "key": "maquette",
        "theme": "maquette",
        "headline": "{Name} : découvrez votre futur site avant de vous engager",
        "body": "Chez NOCTRA, nous préparons une maquette personnalisée de votre site, à vos couleurs, pour que vous puissiez juger sur pièce. Gratuitement et sans engagement.",
        "tip": "Demandez la vôtre en quelques minutes sur agencenoctra.com/maquette.",
        "variants": [
            ("Plutôt qu'une promesse, une image concrète : votre page d'accueil, vos couleurs, vos services. Vous voyez le résultat, puis vous décidez.", 'Le lien est dans notre profil : agencenoctra.com/maquette.'),
            ("Changer de site peut sembler flou. C'est pour cela que nous commençons par vous montrer à quoi ressemblerait le vôtre, avant toute décision.", 'Quelques informations sur votre activité suffisent pour démarrer.'),
        ],
    },
    {
        "key": "a-jour",
        "theme": "image",
        "headline": "{Name} : un site à jour, c'est une entreprise active",
        "body": "Horaires, services, photos récentes : quand {client} visite votre site, chaque détail à jour lui confirme qu'il peut compter sur vous.",
        "tip": "Bloquez 15 minutes par trimestre pour relire votre site.",
        "variants": [
            ("Une offre terminée depuis des mois ou un service que vous ne proposez plus sèment le doute. {Client} se demande si l'entreprise est toujours là.", 'Notez dans votre agenda une relecture de votre site à chaque changement de saison.'),
            ("Un site vivant rassure : une réalisation récente, une actualité, une nouvelle photo d'équipe. Ce sont de petits signaux qui comptent pour {client}.", 'Publiez une nouvelle réalisation chaque mois, même courte.'),
        ],
    },
    {
        "key": "urgence",
        "theme": "conversion",
        "headline": "{Name} : quand c'est urgent, chaque seconde compte",
        "body": "{Client} cherche une solution immédiate. Un bouton « Dépannage » visible et vos délais d'intervention affichés font toute la différence.",
        "tip": "Placez vos coordonnées d'urgence en haut de la page d'accueil.",
        "variants": [
            ("Dans l'urgence, {client} n'explore pas votre site : il veut savoir en quelques secondes si vous pouvez venir, et quand.", 'Indiquez clairement si vous intervenez le soir et le week-end.'),
            ('Une page dédiée aux interventions rapides, avec un numéro direct, évite à {client} de chercher et vous apporte des demandes bien qualifiées.', 'Précisez les situations que vous traitez en urgence et celles qui peuvent attendre.'),
        ],
        "urgent_only": True,
    },
]

HASHTAGS = {
    "base": ["#NOCTRA", "#SiteInternet", "#PME", "#Indépendants", "#Belgique"],
    "chauffagiste": ["#Chauffagiste", "#Artisan"],
    "toiture": ["#Couvreur", "#Toiture", "#Artisan"],
    "menuiserie": ["#Menuiserie", "#Artisan"],
    "electricien": ["#Électricien", "#Artisan"],
    "plombier": ["#Plombier", "#Artisan"],
    "carrelage": ["#Carrelage", "#Artisan"],
    "carrosserie": ["#Carrosserie", "#Automobile"],
    "garage": ["#Garage", "#Automobile"],
    "beaute": ["#Institut", "#Beauté"],
    "barbier": ["#Barbier", "#Barbershop"],
    "immobilier": ["#Immobilier", "#AgenceImmobilière"],
    "horeca": ["#Restaurant", "#Horeca"],
}

"""Textes du lancement : profil, 9 légendes, ordre de publication, épingles, calendrier 30 jours."""
from __future__ import annotations

from datetime import date, timedelta

BIO_LINK = ("https://agencenoctra.com/maquette/?utm_source=instagram&utm_medium=social"
            "&utm_campaign=social_engine&utm_content=bio")

PROFILE = {
    "nom": "NOCTRA | Création de sites web",
    "bio": "Sites web premium, sur mesure.\nVoyez votre futur site avant de payer.\n📍 Liège · Clients worldwide\nMaquette offerte, sans engagement ↓",
    "lien": BIO_LINK,
    "categorie": "Concepteur de sites Web (ou « Service informatique » si absent)",
    "contact": "E-mail : noctra.websolutions@gmail.com · Ville : Liège, Belgique · bouton « E-mail »",
}

CTA = "👉 Votre maquette offerte, sans engagement : lien dans la bio · agencenoctra.com"
FICTIF = "ℹ️ Concept réalisé par NOCTRA pour une entreprise fictive, à titre de démonstration. Ce n’est pas une réalisation client."

# grille cible (de haut en bas, de gauche à droite) : P1 P2 P3 / P4 P5 P6 / P7 P8 P9
POSTS = [
    {"id": "p1-presentation", "format": "reel", "tuile": "noir", "titre": "Présentation NOCTRA", "epingle": 3,
     "legende": (
         "Votre entreprise mérite mieux qu’un site ordinaire.\n\n"
         "NOCTRA est un studio web indépendant, basé à Liège et actif dans le monde entier. Nous créons des sites sur mesure "
         "pour les indépendants et les entreprises : un design qui vous ressemble, parfait sur smartphone, avec des prix "
         "affichés dès 490 € HTVA.\n\n"
         "Notre différence : vous voyez votre futur site avant de payer.\n\n"
         "ℹ️ Les sites montrés sont des concepts NOCTRA pour des entreprises fictives.\n\n"
         f"{CTA}\n\n"
         "🔎 Création de site web · agence web Liège · site vitrine premium\n"
         "#creationsiteweb #agenceweb #siteinternet #webdesign #liege")},
    {"id": "p2-maquette", "format": "carousel", "tuile": "blanc", "titre": "Maquette offerte", "epingle": 2,
     "legende": (
         "Et si vous voyiez votre futur site avant de vous engager ?\n\n"
         "C’est le principe de notre maquette offerte : vous décrivez votre activité en deux minutes, nous concevons un "
         "premier concept visuel de votre site, et vous décidez ensuite, librement.\n\n"
         "Aucun engagement pour la demande. L’offre est limitée à un concept visuel initial.\n\n"
         "Glissez pour voir les 4 étapes ➡️\n\n"
         f"{CTA}\n\n"
         "🔎 Maquette de site gratuite · devis site internet · nouveau site web\n"
         "#maquettesiteweb #creationsiteweb #siteinternet #entrepreneur #pme")},
    {"id": "p3-services", "format": "carousel", "tuile": "bleu", "titre": "Nos services", "epingle": 1,
     "legende": (
         "Tout pour votre présence en ligne, au même endroit.\n\n"
         "→ Sites vitrines\n→ Sites professionnels\n→ Refonte de sites existants\n→ Boutiques e-commerce (sur devis)\n"
         "→ Maintenance et évolution (formules CARE dès 29 € HTVA / mois, facultatives)\n\n"
         "Un interlocuteur dédié, de l’idée à la mise en ligne, en français comme à l’international.\n\n"
         f"{CTA}\n\n"
         "🔎 Agence création site internet · refonte site web · boutique en ligne\n"
         "#agenceweb #refontesiteweb #ecommerce #siteinternet #webdesign")},
    {"id": "p4-avant-apres", "format": "reel", "tuile": "blanc", "titre": "Avant / après",
     "legende": (
         "Le même institut. Un tout autre site.\n\n"
         "À gauche : un site daté, illisible sur mobile, sans réservation en ligne. À droite : un site moderne, à l’image "
         "de l’établissement, avec un bouton de réservation visible partout.\n\n"
         "Un site daté ne fait pas que vieillir votre image : il fait aussi hésiter vos futurs clients.\n\n"
         f"{FICTIF}\n\n"
         f"{CTA}\n\n"
         "🔎 Refonte de site · site institut de beauté · réservation en ligne\n"
         "#refontesiteweb #avantapres #webdesign #institutdebeaute #siteinternet")},
    {"id": "p5-design-premium", "format": "reel", "tuile": "bleu", "titre": "Design premium",
     "legende": (
         "Le design qui fait la différence.\n\n"
         "Typographie, rythme, lumière, profondeur : chaque détail compte pour donner confiance dès la première seconde, "
         "sur ordinateur comme sur smartphone.\n\n"
         "Restaurant, rénovation, institut de beauté : un style pour chaque métier.\n\n"
         f"{FICTIF}\n\n"
         f"{CTA}\n\n"
         "🔎 Web design premium · site sur mesure · design responsive\n"
         "#webdesign #uidesign #siteweb #designpremium #agenceweb")},
    {"id": "p6-tarifs", "format": "carousel", "tuile": "noir", "titre": "Nos tarifs",
     "legende": (
         "Des offres claires, dès 490 € HTVA.\n\n"
         "• Essentiel — 490 € HTVA (592,90 € TVAC) : site vitrine de 1 à 3 pages\n"
         "• Business — 790 € HTVA (955,90 € TVAC) : jusqu’à 5 pages, design personnalisé\n"
         "• Premium — 1 290 € HTVA (1 560,90 € TVAC) : design sur mesure avec direction artistique\n\n"
         "Maintenance CARE facultative dès 29 € HTVA / mois, résiliable à tout moment. Boutique en ligne sur devis. "
         "Nom de domaine et hébergement non inclus, précisés avec vous avant la mise en ligne.\n\n"
         f"{CTA}\n\n"
         "🔎 Prix site internet · tarif création site web · site vitrine pas cher et pro\n"
         "#prixsiteweb #creationsiteweb #sitevitrine #independant #pme")},
    {"id": "p7-concept-restaurant", "format": "carousel", "tuile": "bleu", "titre": "Concept restaurant",
     "legende": (
         "Concept : le site d’un restaurant gastronomique.\n\n"
         "L’ambiance dès la première seconde, une carte facile à mettre à jour, et un bouton de réservation toujours à "
         "portée de pouce. Voilà ce qu’un site doit offrir à un restaurant.\n\n"
         f"{FICTIF}\n\n"
         "Restaurateur ? Découvrez à quoi pourrait ressembler le vôtre.\n"
         f"{CTA}\n\n"
         "🔎 Site internet restaurant · réservation en ligne restaurant · site gastronomique\n"
         "#siterestaurant #restaurant #webdesign #reservationenligne #creationsiteweb")},
    {"id": "p8-concept-entreprise", "format": "reel", "tuile": "noir", "titre": "Concept entreprise",
     "legende": (
         "Concept : un site pro pour une entreprise de rénovation.\n\n"
         "Un bouton de devis visible à chaque écran, des savoir-faire présentés clairement, une méthode qui rassure, et un "
         "affichage impeccable sur smartphone.\n\n"
         f"{FICTIF}\n\n"
         "Artisan, entreprise du bâtiment, indépendant ? Votre site peut travailler pour vous.\n"
         f"{CTA}\n\n"
         "🔎 Site internet artisan · site entreprise bâtiment · demande de devis en ligne\n"
         "#siteartisan #renovation #batiment #siteinternet #agenceweb")},
    {"id": "p9-pourquoi-noctra", "format": "carousel", "tuile": "blanc", "titre": "Pourquoi NOCTRA ?",
     "legende": (
         "Pourquoi choisir NOCTRA ?\n\n"
         "• Un interlocuteur dédié, de l’idée à la mise en ligne\n• Des prix affichés, sans abonnement obligatoire\n"
         "• Une maquette offerte pour voir avant de payer\n• Votre site vous appartient après paiement intégral\n\n"
         "Notre méthode en quatre étapes : écoute, maquette, création, mise en ligne. Un projet serein, en Belgique comme "
         "à l’international.\n\n"
         f"{CTA}\n\n"
         "🔎 Agence web indépendante · studio web Liège · création site professionnel\n"
         "#agenceweb #studioweb #liege #belgique #creationsiteweb")},
]

# ordre réel de publication : la dernière publiée apparaît en haut à gauche
PUBLISH_ORDER = [p["id"] for p in reversed(POSTS)]
PIN_ORDER = ["p3-services", "p2-maquette", "p1-presentation"]   # épingler dans cet ordre : P1 finit en premier

WEEK = {0: ("Transformation avant / après", "reel"), 1: ("Carrousel de conseils", "carousel"),
        2: ("Concept de site pour un métier", "carousel"), 3: ("Erreurs fréquentes sur les sites pro", "carousel"),
        4: ("Reel premium de démonstration", "reel"), 5: ("Présentation d’une prestation", "carousel"),
        6: ("Invitation à demander une maquette", "reel")}

TOPICS = {0: ["Institut de beauté", "Plombier", "Boulangerie", "Cabinet de kiné", "Garage"],
          1: ["5 éléments d’une page d’accueil qui convertit", "Bien choisir ses photos", "Rendre son site rapide sur mobile",
              "Rédiger une page À propos qui rassure", "Le bouton d’appel parfait"],
          2: ["Coiffeur", "Électricien", "Fleuriste", "Ostéopathe", "Traiteur"],
          3: ["Un site illisible sur smartphone", "Pas de bouton d’appel visible", "Des textes trop longs", "Aucun prix indiqué",
              "Un formulaire trop compliqué"],
          4: ["Concept restaurant en mouvement", "Concept architecte d’intérieur", "Concept coach sportif", "Concept hôtel boutique",
              "Concept cabinet d’avocats"],
          5: ["Site vitrine", "Site professionnel", "Refonte", "Boutique en ligne (sur devis)", "Maintenance CARE"],
          6: ["Voyez votre site avant de payer", "Comment se passe la maquette", "Votre maquette en 2 minutes",
              "Maquette offerte, sans engagement", "Votre futur site, avant de décider"]}


def calendar(start: date, days=30) -> list[dict]:
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        theme, fmt = WEEK[d.weekday()]
        n = i // 7
        out.append({"date": d.isoformat(), "jour": ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"][d.weekday()],
                    "theme": theme, "sujet": TOPICS[d.weekday()][n % 5], "format": fmt, "story": "Story du jour (teaser ou offre)"})
    return out

"""Hashtags V5 : 3 à 5 par publication, choisis pour attirer des CLIENTS (dirigeants, indépendants, PME)
plutôt que des abonnés, adaptés au secteur présenté et variés d'une publication à l'autre."""
from __future__ import annotations

import random

# Socle : intention d'achat d'un site (ce que tape un dirigeant qui cherche un prestataire)
CORE = ["#CreationSiteWeb", "#SiteInternetProfessionnel", "#AgenceWeb", "#WebDesign", "#DigitalAgency"]
# Cible : entrepreneurs et entreprises en Belgique (zone de prospection prioritaire)
AUDIENCE = ["#EntrepreneurBelgique", "#BusinessBelgique", "#PMEBelgique", "#IndependantBelgique", "#Liege"]
# Secteurs : là où se trouvent les clients du métier présenté
SECTOR = {
    "restaurant": ["#Restaurateur", "#RestaurantBelgique", "#SiteInternetRestaurant", "#Horeca"],
    "renovation": ["#EntrepriseRenovation", "#ArtisanBelgique", "#RenovationMaison", "#Construction"],
    "beaute": ["#InstitutDeBeaute", "#EstheticienneBelgique", "#SalonDeBeaute", "#Spa"],
    "sport": ["#CoachSportif", "#PersonalTrainer", "#CoachBelgique", "#Fitness"],
    "marque": ["#DirectionArtistique", "#IdentiteVisuelle", "#Branding"],
}


def pick(sector: str | None, recent: list[list[str]] | None = None, n: int = 4, seed: int | None = None) -> list[str]:
    """3 à 5 hashtags : 1–2 secteur, 1 cible locale, 1–2 intention d'achat ; jamais la même combinaison que les
    publications récentes."""
    rnd = random.Random(seed)
    n = max(3, min(5, n))
    recent_sets = {frozenset(r) for r in (recent or [])}
    for _ in range(50):
        tags = []
        if sector in SECTOR:
            tags += rnd.sample(SECTOR[sector], 2 if n >= 4 else 1)
        tags += rnd.sample(AUDIENCE, 1)
        rest = [t for t in CORE if t not in tags]
        tags += rnd.sample(rest, n - len(tags))
        if frozenset(tags) not in recent_sets:
            return tags
    return tags


def check(caption: str) -> list[str]:
    """Contrôle qualité : 3 à 5 hashtags, pas de doublon."""
    tags = [w.strip(".,;:!?") for w in caption.split() if w.startswith("#")]
    probs = []
    if not 3 <= len(tags) <= 5:
        probs.append(f"{len(tags)} hashtags (3 à 5 attendus)")
    if len({t.lower() for t in tags}) != len(tags):
        probs.append("hashtag en double")
    return probs

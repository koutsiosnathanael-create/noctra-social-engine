"""Fabrique de nouveaux sujets, sans API payante.

Trois sources, toutes gratuites :
1. Combinatoire éditoriale : nouveaux métiers × thèmes × saison, à partir d'une réserve de conseils
   rédigés à la main (aucun chiffre inventé) ;
2. Tendances : un mot-clé tendance (trends.json) relié à un angle utile devient un sujet daté ;
3. Démonstrations avant/après pour des entreprises FICTIVES, toujours étiquetées « concept ».
Option : reformulation du titre par GitHub Models (quota gratuit, jeton GitHub du dépôt).
Si le service est absent ou refuse, rien ne change : le texte d'origine est gardé.

Chaque sujet passe un contrôle qualité automatique ; refusé = jamais publié.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
from datetime import date
from pathlib import Path

from . import content_bank as bank
from . import trends
from .generator import Post, _similarity, all_candidates

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "generated_topics.json"

NEW_SECTORS = [
    # key, nom, client type, ce qui rassure
    ("coiffure", "salons de coiffure", "une cliente qui cherche un rendez-vous", "vos coupes et colorations"),
    ("boulangerie", "boulangeries", "un habitant du quartier", "vos pains et pâtisseries du jour"),
    ("fleuriste", "fleuristes", "quelqu'un qui prépare une fête", "vos compositions"),
    ("paysagiste", "paysagistes", "un propriétaire qui rêve d'un beau jardin", "vos jardins avant et après"),
    ("peintre", "peintres en bâtiment", "un couple qui rénove sa maison", "vos chantiers terminés"),
    ("serrurier", "serruriers", "une personne bloquée devant sa porte", "vos interventions et votre réactivité"),
    ("demenagement", "déménageurs", "une famille qui change de maison", "votre matériel et votre équipe"),
    ("traiteur", "traiteurs", "un organisateur d'événement", "vos buffets et vos plats"),
    ("photographe", "photographes", "un couple qui prépare son mariage", "vos plus belles séries"),
    ("nettoyage", "entreprises de nettoyage", "un gérant de bureaux", "vos chantiers de nettoyage"),
    ("institut", "instituts de beauté", "une cliente qui veut se faire plaisir", "votre cabinet et vos soins"),
    ("coach", "coachs sportifs", "une personne qui veut reprendre le sport", "vos séances et votre approche"),
    ("auto-ecole", "auto-écoles", "un jeune qui veut passer son permis", "vos formules et vos véhicules"),
    ("restaurant", "restaurants", "un groupe qui cherche où dîner", "votre salle et vos plats"),
]

TIPS = {
    "seo-local": [
        ("Nommez vos communes", "Citez les communes où vous travaillez, dans des phrases naturelles."),
        ("Une page par service", "Chaque service mérite sa page, avec son propre titre."),
        ("Soignez votre fiche d'établissement", "Mêmes horaires, même adresse, même numéro que sur votre site."),
        ("Des titres clairs", "Le métier et la ville dans le titre de la page d'accueil."),
        ("Des photos bien nommées", "Un nom de fichier qui décrit la photo plutôt qu'une suite de chiffres."),
    ],
    "conversion": [
        ("Un bouton d'appel visible", "En haut de chaque page, cliquable sur téléphone."),
        ("Un formulaire court", "Nom, contact, besoin : le reste peut attendre l'appel."),
        ("Une réponse annoncée", "Indiquez quand vous rappelez : cela rassure."),
        ("Une action par page", "Chaque page se termine par une invitation claire."),
        ("Des horaires précis", "On vous contacte plus facilement quand on sait quand vous joindre."),
    ],
    "confiance": [
        ("De vraies photos", "Votre équipe, votre atelier, vos réalisations."),
        ("Une page « Qui sommes-nous »", "Votre histoire en quelques lignes, avec un visage."),
        ("Vos garanties expliquées", "Ce que vous assurez, simplement et sans jargon."),
        ("Des avis réels", "Reprenez de vrais avis, avec leur source, sans les modifier."),
        ("Des coordonnées complètes", "Adresse, numéro d'entreprise, contact : tout doit être visible."),
    ],
    "mobile": [
        ("Testez avec le pouce", "Tout doit se faire d'une main, sans zoomer."),
        ("Un texte lisible", "Des lignes courtes et une taille confortable."),
        ("Des images légères", "Une page qui s'affiche vite sur un réseau mobile moyen."),
        ("Un menu simple", "Quatre ou cinq entrées, pas plus."),
    ],
    "contenu": [
        ("Parlez de vos clients", "De leurs besoins avant de vos services."),
        ("Répondez aux questions fréquentes", "Celles qu'on vous pose chaque semaine au téléphone."),
        ("Montrez une réalisation par mois", "Un projet récent, quelques photos, deux phrases."),
        ("Des mots simples", "Ceux que vos clients utilisent, pas ceux du métier."),
        ("Une phrase d'accueil claire", "Qui vous êtes, ce que vous faites, où."),
    ],
    "image": [
        ("Des couleurs cohérentes", "Les mêmes sur le site, les véhicules et les cartes."),
        ("Un logo net", "Lisible en petit comme en grand."),
        ("Une mise en page aérée", "L'espace vide met vos réalisations en valeur."),
        ("Des informations à jour", "Une info périmée fait douter de toute l'entreprise."),
    ],
}

SEASONS = {  # mois -> accroche saisonnière (aucune date d'événement inventée)
    1: "Nouvelle année", 2: "Avant le printemps", 3: "Printemps", 4: "Printemps", 5: "Avant l'été",
    6: "Été", 7: "Été", 8: "Rentrée", 9: "Rentrée", 10: "Automne", 11: "Avant les fêtes", 12: "Fin d'année",
}

TITLE_TEMPLATES = [
    "{Name} : {n} conseils pour un site qui attire des clients",
    "{Season} : {n} réglages simples pour le site des {name}",
    "{Name} : ce que vos clients regardent en premier sur votre site",
    "{n} idées pour que les {name} soient contactés plus facilement",
]

FICTIONAL = {  # noms inventés, toujours affichés avec la mention « entreprise fictive »
    "coiffure": "Salon Lumen", "boulangerie": "Fournil des Brumes", "fleuriste": "Atelier Pétale",
    "paysagiste": "Jardins Orée", "peintre": "Teintes & Murs", "serrurier": "Clé d'Or Services",
    "menuiserie": "Bois & Ligne", "toiture": "Toits Arpège", "chauffagiste": "Calora Chauffage",
    "electricien": "Volt Atelier", "plombier": "Hydra Plomberie", "garage": "Garage Néon",
    "restaurant": "Table Opaline", "institut": "Institut Velours", "photographe": "Studio Halo",
}

BEFORE = ["Texte petit, difficile à lire sur téléphone", "Numéro de téléphone caché en bas de page",
          "Aucune demande de devis en ligne", "Photos d'illustration génériques", "Menu chargé, informations dispersées",
          "Horaires et zone d'intervention absents"]
AFTER = ["Bouton d'appel visible dès l'arrivée", "Demande de devis en quelques champs", "Vraies réalisations mises en avant",
         "Zone d'intervention claire", "Lecture confortable sur téléphone", "Une seule action principale par page"]

BANNED = re.compile(r"\bIA\b|intelligence artificielle|\bAI\b|ChatGPT|garanti|n°\s?1|numéro un|le meilleur|la meilleure|"
                    r"témoignage|clients satisfaits|\d+\s?%|★|\{|\}|TODO|lorem", re.I)


def quality_check(t: dict, existing_texts: list[str]) -> list[str]:
    """Retourne la liste des problèmes (vide = sujet accepté)."""
    problems = []
    text = " ".join([t["title"], t.get("body", ""), t.get("tip", "")] + [f"{a} {b}" for a, b in t.get("slides", [])])
    if BANNED.search(text):
        problems.append("mot interdit (IA, promesse, faux chiffre ou faux témoignage)")
    from engine.guard import check_all
    if check_all(t):
        problems.append("prix, devise ou promotion détecté(e) — interdit sur Instagram")
    digits = re.findall(r"\d+", text)
    if any(int(d) > 10 for d in digits):
        problems.append("chiffre non vérifiable")
    if not (12 <= len(t["title"]) <= 95):
        problems.append("titre trop court ou trop long")
    if t["format"] == "carousel" and not (3 <= len(t.get("slides", [])) <= 6):
        problems.append("carrousel : 3 à 6 points attendus")
    if t["format"] == "demo" and "fictiv" not in (t.get("body", "") + json.dumps(t.get("demo", {}), ensure_ascii=False)).lower():
        problems.append("démonstration sans mention « entreprise fictive »")
    if any(_similarity(text, e) > 0.5 for e in existing_texts):
        problems.append("trop proche d'un sujet existant")
    return problems


def _cap(s):
    return s[:1].upper() + s[1:]


def _combo_topics(rng: random.Random, today: date, n: int) -> list[dict]:
    out = []
    season = SEASONS[today.month]
    for _ in range(n * 4):
        key, name, client, proof = rng.choice(NEW_SECTORS)
        theme = rng.choice(list(TIPS))
        k = rng.randint(3, min(4, len(TIPS[theme])))
        pts = rng.sample(TIPS[theme], k)
        title = rng.choice(TITLE_TEMPLATES).format(Name=_cap(name), name=name, n=k, Season=season)
        out.append({"key": f"gen-{key}-{theme}-" + hashlib.sha1("|".join(p[0] for p in pts).encode()).hexdigest()[:6], "theme": theme,
                    "sector": key, "format": "carousel", "title": title, "slides": [list(p) for p in pts],
                    "hashtags": list(bank.HASHTAGS["base"]), "origin": "combinatoire"})
    return out


def _trend_topics(today: date, rng: random.Random) -> list[dict]:
    out = []
    for h in trends.load().get("hooks", []):
        pool = (TIPS.get(h["theme"]) or []) + TIPS["contenu"] + TIPS["conversion"]
        tips = rng.sample(pool, 4)
        out.append({"key": f"trend-{re.sub(r'[^a-z0-9]+', '-', h['keyword'])}-{today:%Y%m}", "theme": h["theme"],
                    "sector": None, "format": "carousel", "title": h["title"], "slides": [list(p) for p in tips],
                    "hashtags": list(bank.HASHTAGS["base"]), "origin": f"tendance « {h['keyword']} »"})
    return out


def demo_topic(sector_key: str, sector_name: str, rng: random.Random) -> dict:
    business = FICTIONAL.get(sector_key, "Entreprise Exemple")
    before, after = rng.sample(BEFORE, 3), rng.sample(AFTER, 3)
    return {
        "key": f"demo-{sector_key}", "theme": "demo", "sector": sector_key, "format": "demo",
        "title": f"Concept avant / après : un site pour {sector_name}",
        "body": (f"Exercice de style : nous avons imaginé « {business} », une entreprise fictive, "
                 f"et montré comment son site pourrait évoluer. Avant : {before[0].lower()}. "
                 f"Après : {after[0].lower()}."),
        "demo": {"business": business, "sector": sector_name, "before": before, "after": after,
                 "label": "CONCEPT · entreprise fictive"},
        "hashtags": list(bank.HASHTAGS["base"]) + ["#AvantAprès", "#WebDesign"], "origin": "démonstration",
    }


def _demo_topics(rng: random.Random) -> list[dict]:
    names = {s["key"]: s["name"] for s in bank.SECTORS} | {k: n for k, n, _, _ in NEW_SECTORS}
    return [demo_topic(k, names.get(k, k), rng) for k in FICTIONAL if k in names]


def _polish_title(title: str) -> str:
    """Reformulation facultative via GitHub Models (gratuit). Toujours revalidée ensuite."""
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok or os.environ.get("USE_GITHUB_MODELS", "false").lower() != "true":
        return title
    import requests
    try:
        r = requests.post("https://models.github.ai/inference/chat/completions", timeout=30,
                          headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                          json={"model": "openai/gpt-4o-mini", "temperature": 0.7, "max_tokens": 60,
                                "messages": [
                                    {"role": "system", "content": "Tu reformules des titres de publications pour une agence web belge. "
                                     "Français soigné, 90 caractères maximum, aucun chiffre, aucune promesse, aucun superlatif, "
                                     "ne mentionne jamais l'intelligence artificielle. Réponds uniquement par le titre."},
                                    {"role": "user", "content": title}]})
        if r.status_code != 200:
            return title
        new = r.json()["choices"][0]["message"]["content"].strip().strip('"«» ')
        return new if 12 <= len(new) <= 90 and not BANNED.search(new) and not re.search(r"\d", new) else title
    except Exception:  # noqa: BLE001
        return title


def run(today: date, per_run: int = 4, seed: int | None = None) -> dict:
    """Ajoute de nouveaux sujets validés à data/generated_topics.json."""
    rng = random.Random(seed if seed is not None else today.toordinal())
    store = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"topics": []}
    known = {t["key"] for t in store["topics"]}
    existing = [p.text() for p in all_candidates()]
    added, rejected = [], []
    candidates = _trend_topics(today, rng) + _demo_topics(rng) + _combo_topics(rng, today, per_run)
    for t in candidates:
        if t["key"] in known:
            continue
        if len([a for a in added if a["format"] != "demo"]) >= per_run and t["format"] != "demo":
            continue
        if t["format"] != "demo":
            t["title"] = _polish_title(t["title"])
        problems = quality_check(t, existing)
        t["created"] = today.isoformat()
        t["status"] = "rejected" if problems else "approved"
        t["qc"] = problems
        store["topics"].append(t)
        known.add(t["key"])
        (rejected if problems else added).append(t)
        if not problems:
            existing.append(" ".join([t["title"], t.get("body", "")] + [f"{a} {b}" for a, b in t.get("slides", [])]))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"added": [t["key"] for t in added], "rejected": [(t["key"], t["qc"]) for t in rejected],
            "total_approved": sum(1 for t in store["topics"] if t["status"] == "approved")}

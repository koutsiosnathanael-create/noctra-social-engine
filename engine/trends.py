"""Veille gratuite : tendances de recherche, actualité et contenus publics des concurrents.

Sources (aucune clé, aucun abonnement) :
- Google Trends « recherches tendance » (flux RSS public, Belgique) ;
- Google Actualités (flux RSS public) sur des requêtes métier ;
- flux RSS / sitemaps publics des sites concurrents listés dans config.yaml.

Seuls les titres et mots-clés sont conservés, pour repérer les sujets qui intéressent ;
rien n'est recopié. Les réseaux sociaux des concurrents ne sont pas aspirés (interdit par
leurs conditions d'utilisation) : on ne lit que ce qu'ils publient eux-mêmes en RSS / sitemap.
"""
from __future__ import annotations

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "trends.json"
UA = {"User-Agent": "NOCTRA-veille/1.0 (+https://agencenoctra.com)"}

STOP = set("""a au aux avec ce ces dans de des du elle en et eux il je la le les leur lui ma mais me même mes moi mon ne nos
notre nous on ou par pas pour qu que qui sa se ses son sur ta te tes toi ton tu un une vos votre vous c d j l à m n s t y
été être avoir est sont fait faire plus comme tout tous toute toutes cette cet ici sans très bien aussi après avant
comment pourquoi quand quel quelle quels quelles 2024 2025 2026 2027 site sites web internet votre vos nos""".split())

# Sujets qu'on ne relie jamais à une publication commerciale (respect, bon goût).
SENSITIVE = re.compile(r"\b(?:décès|deces|morts?|tués?|tue|attentats?|guerres?|accidents?|inondations?|incendies?|drames?|victimes?|"
                       r"agressions?|meurtres?|procès|proces|élections?|elections?|partis?|religions?|maladies?|hôpital|hopital)\b", re.I)

# Mots-clés de tendance reliés à un angle NOCTRA utile.
HOOKS = {
    "soldes": ("commerce", "Soldes : votre site est-il prêt à accueillir les visiteurs ?"),
    "black friday": ("commerce", "Périodes de promotions : un site clair vend mieux"),
    "noël": ("saison", "Fêtes de fin d'année : vos horaires sont-ils à jour en ligne ?"),
    "noel": ("saison", "Fêtes de fin d'année : vos horaires sont-ils à jour en ligne ?"),
    "rentrée": ("saison", "Rentrée : le bon moment pour rafraîchir son site"),
    "rentree": ("saison", "Rentrée : le bon moment pour rafraîchir son site"),
    "printemps": ("saison", "Printemps : les demandes de travaux reviennent, votre site est-il prêt ?"),
    "chauffage": ("saison", "Saison de chauffe : soyez trouvable quand on vous cherche"),
    "pompe à chaleur": ("seo-local", "Pompes à chaleur : expliquez clairement votre service en ligne"),
    "prime": ("contenu", "Primes et aides : une page claire rassure vos clients"),
    "rénovation": ("contenu", "Rénovation : montrez vos chantiers sur votre site"),
    "renovation": ("contenu", "Rénovation : montrez vos chantiers sur votre site"),
    "google": ("seo-local", "Être bien présenté quand on vous cherche en ligne"),
    "avis": ("confiance", "Avis clients : comment les mettre en valeur honnêtement"),
    "mobile": ("mobile", "Votre site sur téléphone : le vrai premier contact"),
    "cybersécurité": ("technique", "Le petit cadenas qui rassure vos visiteurs"),
    "phishing": ("technique", "Sécurité : les bons réflexes pour le site de votre entreprise"),
    "indépendant": ("debuter", "Se lancer comme indépendant : le site, par où commencer ?"),
    "independant": ("debuter", "Se lancer comme indépendant : le site, par où commencer ?"),
}

NEWS_QUERIES = ["site internet PME Belgique", "indépendants Wallonie numérique", "artisans clients en ligne",
                "commerce local Liège", "référencement local entreprise"]


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s).strip()


def _rss_titles(xml_text: str, limit: int = 40) -> list[str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    titles = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("title", "loc") and el.text:
            t = el.text.strip()
            if tag == "loc":  # sitemap : on garde le slug lisible
                t = urlparse(t).path.strip("/").split("/")[-1].replace("-", " ")
            if t:
                titles.append(_norm(t))
    if root.iter().__next__().tag.split("}")[-1] in ("rss", "feed", "RDF") and titles:
        titles = titles[1:]  # le premier titre d'un flux est le nom du flux
    return titles[:limit]


def keywords(titles: list[str], top: int = 25) -> list[tuple[str, int]]:
    c = Counter()
    for t in titles:
        if SENSITIVE.search(t):
            continue
        words = [w for w in re.findall(r"[a-zàâäéèêëîïôöùûüç'-]{3,}", t.lower()) if w not in STOP]
        c.update(words)
        c.update(" ".join(words[i:i + 2]) for i in range(len(words) - 1))
    return c.most_common(top)


def fetch(cfg: dict, http_get=None) -> dict:
    """Lit les sources gratuites et écrit data/trends.json. http_get est injectable pour les tests."""
    get = http_get or (lambda url: requests.get(url, headers=UA, timeout=20).text)
    sources = {}
    urls = {"google_trends_be": "https://trends.google.com/trending/rss?geo=BE"}
    for q in NEWS_QUERIES:
        urls[f"news:{q}"] = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=fr&gl=BE&ceid=BE:fr"
    for comp in cfg.get("watch", {}).get("competitors", []):
        for u in comp.get("feeds", []):
            urls[f"competitor:{comp['name']}:{u}"] = u
    errors = {}
    for name, url in urls.items():
        try:
            sources[name] = _rss_titles(get(url))
        except Exception as e:  # noqa: BLE001 — une source indisponible ne bloque jamais le moteur
            errors[name] = str(e)[:160]
    all_titles = [t for v in sources.values() for t in v]
    comp_titles = [t for k, v in sources.items() if k.startswith("competitor:") for t in v]
    kw = keywords(all_titles)
    hooks = []
    blob = " ".join(all_titles).lower()
    for k, (theme, title) in HOOKS.items():
        if k in blob and (theme, title) not in [(h["theme"], h["title"]) for h in hooks]:
            hooks.append({"keyword": k, "theme": theme, "title": title})
    data = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "counts": {k: len(v) for k, v in sources.items()},
        "errors": errors,
        "keywords": kw,
        "competitor_keywords": keywords(comp_titles, 15),
        "hooks": hooks,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def load() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

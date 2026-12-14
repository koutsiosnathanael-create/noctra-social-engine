"""Création du contenu du jour : choix du sujet, du format et des légendes."""
from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass, field
from datetime import date

from . import content_bank as bank


@dataclass
class Post:
    key: str                 # identifiant unique et stable du contenu
    theme: str
    sector: str | None
    format: str              # reel | carousel | single | demo
    title: str
    slides: list = field(default_factory=list)   # [(titre, texte)]
    body: str = ""
    tip: str = ""
    hashtags: list = field(default_factory=list)
    demo: dict | None = None          # données d'une démonstration avant/après (concept)

    def text(self) -> str:
        parts = [self.title, self.body, self.tip] + [f"{a} {b}" for a, b in self.slides]
        return " ".join(p for p in parts if p)

    def fingerprint(self) -> str:
        norm = re.sub(r"[^a-z0-9àâäéèêëîïôöùûüç ]", "", self.text().lower())
        return hashlib.sha256(f"{self.format}|{norm}".encode()).hexdigest()[:16]  # même texte, autre format = autre publication


def _capitalise(s: str) -> str:
    return s[:1].upper() + s[1:]


def _variant(angle: dict, n: int) -> tuple[str, str]:
    """Chaque métier reçoit une formulation différente du même conseil."""
    options = [(angle["body"], angle["tip"])] + list(angle.get("variants", []))
    return options[n % len(options)]


def all_candidates() -> list[Post]:
    """Toutes les publications possibles (éditoriales + secteur × angle)."""
    out: list[Post] = []
    for ed in bank.EDITORIAL:
        out.append(Post(
            key=ed["id"], theme=ed["theme"], sector=None, format="carousel",
            title=ed["title"], slides=list(ed["points"]),
            hashtags=list(bank.HASHTAGS["base"]),
        ))
    for si, s in enumerate(bank.SECTORS):
        for ai, a in enumerate(bank.ANGLES):
            if a.get("urgent_only") and not s["urgent"]:
                continue
            fmt_vars = {"Name": _capitalise(s["name"]), "name": s["name"],
                        "client": s["client"], "Client": _capitalise(s["client"]),
                        "proof": s["proof"]}
            out.append(Post(
                key=f"sx-{s['key']}-{a['key']}", theme=a["theme"], sector=s["key"],
                format="single",
                title=a["headline"].format(**fmt_vars),
                body=_variant(a, si + ai)[0].format(**fmt_vars),
                tip=_variant(a, si + ai)[1].format(**fmt_vars),
                hashtags=list(bank.HASHTAGS["base"]) + bank.HASHTAGS.get(s["key"], []),
            ))
    out.extend(extra_candidates())
    return out


def extra_candidates() -> list[Post]:
    """Sujets générés automatiquement (topic_factory) et démonstrations avant/après."""
    import json
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "data" / "generated_topics.json"
    if not f.exists():
        return []
    out = []
    for t in json.loads(f.read_text(encoding="utf-8")).get("topics", []):
        if t.get("status") != "approved":
            continue
        out.append(Post(key=t["key"], theme=t["theme"], sector=t.get("sector"), format=t["format"],
                        title=t["title"], slides=[tuple(x) for x in t.get("slides", [])],
                        body=t.get("body", ""), tip=t.get("tip", ""), hashtags=t.get("hashtags", []),
                        demo=t.get("demo")))
    return out


def as_reel(post: Post) -> Post:
    """Transforme un contenu en Reel animé (une démo garde son avant / après)."""
    slides = post.slides or ([] if post.demo else [("Le constat", post.body), ("Le conseil", post.tip)])
    return Post(key=post.key + "#r", theme=post.theme, sector=post.sector, format="reel",
                title=post.title, slides=slides, body=post.body, tip=post.tip,
                hashtags=post.hashtags, demo=post.demo)


def as_carousel(post: Post) -> Post:
    """Transforme un post secteur en carrousel en 3 temps."""
    if post.slides:
        return post
    return Post(key=post.key + "#c", theme=post.theme, sector=post.sector, format="carousel",
                title=post.title, slides=[("Le constat", post.body), ("Le conseil", post.tip)],
                body=post.body, tip=post.tip, hashtags=post.hashtags)


def utm(url: str, source: str, content: str) -> str:
    sep = "&" if "?" in url else "?"
    c = re.sub(r"[^a-z0-9-]", "-", content.lower())
    return f"{url}{sep}utm_source={source}&utm_medium=social&utm_campaign=social_engine&utm_content={c}"


DEMO_NOTICE = "ℹ️ Concept réalisé par NOCTRA pour une entreprise fictive, à titre d'illustration. Ce n'est pas un client réel."
PROMPTS = [  # invitation à interagir (jamais d'automatisme sortant : on répond soi-même)
    "Enregistrez ce post pour le relire avant de toucher à votre site.",
    "Envoyez-le à un entrepreneur qui devrait le voir.",
    "Lequel de ces points est le plus difficile chez vous ? Dites-le en commentaire.",
    "Partagez-le à quelqu'un qui prépare son site.",
]
CTA = "Découvrez votre futur site avant même de vous engager : maquette personnalisée, gratuite et sans engagement.\n👉 Lien dans la bio · agencenoctra.com"


def keywords_line(post: Post, cfg: dict) -> str:
    """Ligne de mots-clés naturels (la recherche Instagram lit les légendes)."""
    loc = cfg.get("instagram", {}).get("location_keywords", "Liège · Belgique")
    sector = (post.demo or {}).get("sector") or {s["key"]: s["name"] for s in bank.SECTORS}.get(post.sector or "", "")
    parts = ["Création de site internet", sector.capitalize() if sector else "Indépendants et PME", loc]
    return "🔎 " + " · ".join(p for p in parts if p)


def captions(post: Post, cfg: dict, prompt_index: int = 0) -> dict:
    """Légende Instagram : accroche courte (visible avant « plus »), valeur, mots-clés, appel à l'action,
    3 à 5 hashtags pertinents."""
    hook = post.title if len(post.title) <= 125 else post.title[:122].rsplit(" ", 1)[0] + "…"
    derived = "#" in post.key
    if post.demo:
        core = post.body
    elif post.slides and not derived:
        core = "\n".join(f"→ {t}" for t, _ in post.slides[:6])
    else:
        core = post.body + ("\n\n💡 " + post.tip if post.tip else "")
    tags = list(dict.fromkeys(post.hashtags))
    nb = cfg.get("instagram", {}).get("hashtags", 5)
    parts = [hook, core]
    if post.demo:
        parts.append(DEMO_NOTICE)
    parts += [PROMPTS[prompt_index % len(PROMPTS)], CTA, keywords_line(post, cfg), " ".join(tags[:nb])]
    return {"instagram": "\n\n".join(p for p in parts if p)[:2150]}


def _similarity(a: str, b: str) -> float:
    def shingles(t):
        w = re.findall(r"\w+", t.lower())
        return {" ".join(w[i:i + 3]) for i in range(max(len(w) - 2, 1))}
    sa, sb = shingles(a), shingles(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class StockExhausted(RuntimeError):
    """Plus aucun contenu assez différent : le moteur saute la journée plutôt que de se répéter."""


def choose(state: dict, cfg: dict, today: date, rng: random.Random, weights: dict,
           strategy: dict | None = None) -> Post:
    """Choisit le contenu du jour en respectant les règles anti-répétition.

    Règles : jamais la même publication avant `identical_repost_after_days` (8 mois), jamais le même
    sujet avant `recycle_after_days` (3 mois), et un sujet recyclé change toujours de format.
    Si le stock se tend, seuls les délais de confort (thème, secteur) sont relâchés,
    puis la fenêtre de similarité passe de 30 à 14 jours. Sinon : pas de publication.
    """
    ar = cfg["anti_repetition"]
    history = state.get("published", [])
    age = lambda h: (today - date.fromisoformat(h["date"])).days
    used_keys = {h["base_key"] for h in history if age(h) < ar.get("recycle_after_days", 90)}
    used_prints = {h["fingerprint"] for h in history if age(h) < ar.get("identical_repost_after_days", 240)}
    last_format: dict[str, str] = {}
    for h in history:
        last_format[h["base_key"]] = h["format"]

    def days_since(pred):
        ds = [age(h) for h in history if pred(h)]
        return min(ds) if ds else 10 ** 6

    max_row = ar["same_format_max_in_a_row"]
    last_formats = [h["format"] for h in history[-max_row:]]
    fmt_weights = dict(weights["formats"])
    if len(last_formats) == max_row and len(set(last_formats)) == 1:
        fmt_weights[last_formats[0]] = 0.0
    strategy = strategy or {}
    for f, mult in (strategy.get("formats") or {}).items():
        fmt_weights[f] = fmt_weights.get(f, 0) * mult if f in fmt_weights else 0.0
    allowed_fmts = [f for f, w in fmt_weights.items() if w > 0]
    theme_w = dict(weights.get("themes", {}))
    for t, mult in (strategy.get("themes") or {}).items():
        theme_w[t] = theme_w.get(t, 1.0) * mult

    def shape(c: Post, fmt: str) -> Post:
        if fmt == "reel":
            return as_reel(c)
        if fmt == "carousel":
            return as_carousel(c)
        return c  # « single » / « demo » : tel quel (un éditorial reste un carrousel)

    def attempt(cooldowns: bool, window: int) -> Post | None:
        recent = [h.get("text", "") for h in history if age(h) < window]
        pool = []
        for p in all_candidates():
            if p.key in used_keys:
                continue
            if cooldowns:
                if days_since(lambda h: h["theme"] == p.theme) < ar["same_theme_cooldown_days"]:
                    continue
                if p.sector and days_since(lambda h: h.get("sector") == p.sector) < ar["same_sector_cooldown_days"]:
                    continue
            pool.append(p)
        rng.shuffle(pool)
        pool.sort(key=lambda p: -max(theme_w.get(p.theme, 1.0), 0.05) * rng.random())
        if not allowed_fmts:
            return None
        fmts, ws = list(allowed_fmts), [fmt_weights[f] for f in allowed_fmts]
        order = []
        while fmts:  # ordre des formats tiré selon les poids (le premier est le plus probable)
            i = rng.choices(range(len(fmts)), weights=ws)[0]
            order.append(fmts.pop(i)); ws.pop(i)
        for fmt in order:
            for p in pool:
                if fmt == "demo" and p.format != "demo":
                    continue
                if p.format == "demo" and fmt not in ("demo", "reel"):
                    continue
                f = "carousel" if (fmt == "single" and p.slides) else fmt
                if f not in allowed_fmts or f == last_format.get(p.key):
                    continue
                final = shape(p, f)
                if final.fingerprint() in used_prints:
                    continue
                if any(_similarity(final.text(), t) > ar["max_text_similarity"] for t in recent):
                    continue
                return final
        return None

    window = ar.get("similarity_window_days", 30)
    for cooldowns, win in ((True, window), (False, window), (False, min(window, 14))):
        post = attempt(cooldowns, win)
        if post:
            return post
    raise StockExhausted("Stock de contenus épuisé pour aujourd'hui : ajoutez des sujets dans engine/content_bank.py")

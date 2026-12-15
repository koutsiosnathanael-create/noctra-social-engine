"""Bibliothèque d'images NOCTRA V5.

- Images « maison » générées par Nathanael (ChatGPT) : assets/library/<secteur>/<nom>.png
- Réserve automatique Pexels (licence Pexels : usage commercial gratuit, sans attribution obligatoire) :
  assets/library/<secteur>/pexels/<id>.jpg + licences.json (auteur, lien, date) — alimentée par
  `python -m engine.kit.v5.library refill` dans GitHub Actions, avec le secret PEXELS_API_KEY.
  Règles : pas de visages en gros plan (on écarte les photos dont le texte alternatif parle de
  portrait / homme / femme / personne), pas de marques visibles, 0 €, limites API respectées.
"""
from __future__ import annotations

import json
import os
import random
import re
import time
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "assets" / "library"
CONF = yaml.safe_load((Path(__file__).with_name("library.yaml")).read_text(encoding="utf-8"))
PEOPLE = re.compile(r"\b(portrait|man|woman|girl|boy|person|people|face|selfie|model|couple)\b", re.I)


def sectors() -> list[str]:
    return list(CONF["secteurs"])


def images(sector: str) -> list[Path]:
    """Toutes les images disponibles d'un secteur : d'abord les images maison, puis la réserve Pexels."""
    d = LIB / sector
    own = sorted(p for p in d.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    stock = sorted((d / "pexels").glob("*.jpg")) if (d / "pexels").exists() else []
    return own + stock


def pick(sector: str, n: int, seed: int | None = None, prefer: str | None = None) -> list[Path]:
    """Choisit n images d'un secteur, sans répétition, en privilégiant un rôle (ex. « hero »)."""
    pool = images(sector)
    rnd = random.Random(seed)
    first = [p for p in pool if prefer and prefer in p.stem]
    rest = [p for p in pool if p not in first]
    rnd.shuffle(rest)
    return (first + rest)[:n]


def refill(per_query: int = 6, max_per_sector: int = 40) -> dict:
    """Complète la réserve Pexels de chaque secteur (CI uniquement ; demande PEXELS_API_KEY)."""
    import requests
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        print("PEXELS_API_KEY absent : réserve Pexels non mise à jour (aucun coût, rien d'autre ne change).")
        return {}
    added = {}
    for sector, info in CONF["secteurs"].items():
        d = LIB / sector / "pexels"
        d.mkdir(parents=True, exist_ok=True)
        lic_f = d / "licences.json"
        lic = json.loads(lic_f.read_text()) if lic_f.exists() else {}
        if len(lic) >= max_per_sector:
            continue
        for q in info.get("pexels", []):
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                             params={"query": q, "per_page": 20, "orientation": "landscape", "size": "large"}, timeout=30)
            if r.status_code == 429:
                print("Limite Pexels atteinte : on s'arrête là pour aujourd'hui.")
                break
            r.raise_for_status()
            n = 0
            for ph in r.json().get("photos", []):
                pid = str(ph["id"])
                if pid in lic or PEOPLE.search(ph.get("alt") or "") or ph["width"] < 2400:
                    continue
                img = requests.get(ph["src"]["large2x"], timeout=60)
                if img.status_code != 200:
                    continue
                (d / f"{pid}.jpg").write_bytes(img.content)
                lic[pid] = {"photographe": ph.get("photographer"), "page": ph.get("url"), "requete": q,
                            "licence": "Pexels License (usage commercial, attribution non obligatoire)",
                            "date": date.today().isoformat(), "alt": ph.get("alt")}
                added[sector] = added.get(sector, 0) + 1
                n += 1
                if n >= per_query or len(lic) >= max_per_sector:
                    break
            time.sleep(1)
        lic_f.write_text(json.dumps(lic, ensure_ascii=False, indent=1))
    print("Réserve Pexels :", added or "rien de nouveau")
    return added


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["refill"]:
        refill()
    else:
        for s in sectors():
            print(s, len(images(s)))

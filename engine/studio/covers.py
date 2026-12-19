"""Couvertures des Reels et aperçu de la grille Instagram (Studio V7).

  python -m engine.studio.covers

Chaque couverture se comprend seule (titre explicite + signature NOCTRA), avec une mise en page qui varie
(plein cadre, bandeau, carte inclinée, typographique) et une image tirée du film lui-même.
La grille Instagram affiche les Reels en 3:4 : tout l'essentiel tient entre y = 240 et y = 1680.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import urllib.parse
from pathlib import Path

from .render import ROOT, OUT, catalog, _serve

LAYOUTS = ["typo", "plein", "split", "carte"]
FORMATS = {"demonstration": "Démonstration", "avant-apres": "Avant / après", "conseils": "Conseils", "offre": "L'offre NOCTRA"}
DOCS = ROOT / "docs" / "studio"


def _layout(fid, film, i):
    fixed = {"conseils": "typo", "offre": "typo"}
    return fixed.get(film["format"]) or ["plein", "split", "carte"][i % 3]


async def _clean_frames(items, port):
    """Image du film SANS ses textes (accroches, légendes, bandeau) : la couverture a son propre titre."""
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for fid, t in items:
            pg = await b.new_page(viewport={"width": 1080, "height": 1920})
            await pg.goto(f"http://127.0.0.1:{port}/studio/films/film.html?f={fid}")
            await pg.wait_for_function("!!(window.FILM && window.renderFrame)", polling=250)
            await pg.evaluate("window.prepare()")
            await pg.wait_for_timeout(4500)                  # laisse finir les compteurs animés en temps réel des sites
            for k in range(int(t * 10) + 1):                 # rejoue le film jusqu'à l'instant choisi (clics, défilements)
                await pg.evaluate(f"window.renderFrame({k / 10})")
            await pg.add_style_tag(content=".hook,.cap,.brandbar,.ctag,.kick,.cursor,.tap,.abs:not(:has(*)):not(img){visibility:hidden!important}")
            await pg.evaluate("document.querySelectorAll('#stage .abs').forEach(e=>{ if(!e.querySelector('iframe,img,.browser,.laptop,.phone') && e.textContent.trim()) e.style.visibility='hidden'; })")
            await pg.screenshot(path=str(OUT / fid / "cover-frame.jpg"), type="jpeg", quality=92)
            await pg.close()
        await b.close()


async def _shots(items, port):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        for fid, params, out in items:
            await pg.goto(f"http://127.0.0.1:{port}/studio/films/cover.html?p={urllib.parse.quote(json.dumps(params))}")
            await pg.evaluate("window.READY")
            await pg.screenshot(path=str(out), type="jpeg", quality=92)
        await b.close()


def build(order: list[str] | None = None) -> list[Path]:
    films = catalog()
    order = order or list(films)
    DOCS.mkdir(parents=True, exist_ok=True)
    items = []
    for i, fid in enumerate(order):
        f = films[fid]
        titre = f["couverture"]["titre"]
        params = {"titre": titre, "sous": f["couverture"]["sous"], "format": FORMATS[f["format"]], "palette": f["palette"],
                  "frame": f"/studio/out/{fid}/cover-frame.jpg", "layout": f["couverture"].get("layout") or _layout(fid, f, i), "lines": max(1, round(len(titre) / 17))}
        items.append((fid, params, DOCS / f"noctra-{fid}-couverture.jpg"))
    srv, port = _serve()
    try:
        asyncio.run(_clean_frames([(fid, films[fid]["couverture"]["t"]) for fid in order], port))
        asyncio.run(_shots(items, port))
    finally:
        srv.shutdown()
    return [o for _, _, o in items]


def grid(order: list[str], out: Path) -> Path:
    """Aperçu de la grille : 3 colonnes, le dernier publié en haut à gauche, vignettes 3:4."""
    from PIL import Image, ImageDraw, ImageFont
    W, H, g = 360, 480, 4
    head = 260
    sheet = Image.new("RGB", (3 * W + 2 * g, head + 3 * H + 2 * g), "white")
    d = ImageDraw.Draw(sheet)
    try:
        f1 = ImageFont.truetype(str(ROOT / "assets/fonts/PlusJakartaSans-ExtraBold.ttf"), 40)
        f2 = ImageFont.truetype(str(ROOT / "assets/fonts/PlusJakartaSans-Medium.ttf"), 24)
    except OSError:
        f1 = f2 = None
    logo = Image.open(ROOT / "docs/launch/identite/photo-profil-1080.png").convert("RGB").resize((170, 170))
    m = Image.new("L", (170, 170), 0); ImageDraw.Draw(m).ellipse((0, 0, 169, 169), fill=255)
    sheet.paste(logo, (30, 40), m)
    d.text((230, 70), "noctra.websolutions", fill="#111", font=f1)
    d.text((230, 130), "NOCTRA · Création de sites internet premium", fill="#333", font=f2)
    d.text((230, 166), "Maquette offerte, sans engagement · agencenoctra.com", fill="#2F7BFF", font=f2)
    for i, fid in enumerate(order[:9]):
        im = Image.open(DOCS / f"noctra-{fid}-couverture.jpg").convert("RGB").crop((0, 240, 1080, 1680)).resize((W, H))
        x, y = (i % 3) * (W + g), head + (i // 3) * (H + g)
        sheet.paste(im, (x, y))
        d.polygon([(x + W - 38, y + 20), (x + W - 38, y + 44), (x + W - 18, y + 32)], fill="white")
    sheet.save(out, quality=92)
    return out


if __name__ == "__main__":
    order = list(catalog())
    build(order)
    print(grid(order, DOCS / "apercu-grille-v7.jpg"))

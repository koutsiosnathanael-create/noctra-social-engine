"""Carrousels et visuels fixes (1080×1350) — direction « Noir Glass »."""
from __future__ import annotations

import re
import zlib
from pathlib import Path

from PIL import Image, ImageDraw

from . import brand as B

W, H = 1080, 1350
M = 84


def _base(dark: bool, idx: int | None, total: int | None, orb_at=None, orb_d=0, size=(W, H)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    w, h = size
    img = (B.night_bg(w, h) if dark else B.mist_bg(w, h)).copy().convert("RGBA")
    if orb_at:
        B.place_orb(img, orb_at[0], orb_at[1], orb_d, 1.0 if dark else 0.9)
    d = ImageDraw.Draw(img)
    B.wordmark(d, M, M - 10, 38, B.WHITE if dark else B.INK)
    if idx and total and total > 1:   # progression façon « stories »
        seg, gap = 34, 8
        x = w - M - total * seg - (total - 1) * gap
        for i in range(total):
            col = (B.BLUE if dark else B.BLUE) if i < idx else ((58, 66, 84) if dark else (205, 213, 226))
            d.rounded_rectangle((x, M + 6, x + seg, M + 12), 3, fill=col)
            x += seg + gap
    return img, d


def _footer(d, dark, size=(W, H), label="Lien dans la bio"):
    w, h = size
    f = B.font(24, 500)
    col = (120, 132, 152) if dark else B.SLATE
    d.text((M, h - M - 8), "agencenoctra.com", font=f, fill=col)
    lw = f.getlength(label)
    d.text((w - M - lw, h - M - 8), label, font=f, fill=col)


def cover(title, kicker, idx=None, total=None, accent=None, variant: int = 0) -> Image.Image:
    """4 compositions en rotation pour une grille Instagram variée (jamais le même gabarit deux fois de suite)."""
    v = variant % 4
    big_num = re.match(r"^(\d{1,2})\b", title)
    if v == 3 and not big_num:
        v = 0
    dark = v != 2
    if v == 0:      # sphère en haut à droite, titre en bas
        img, d = _base(True, idx, total, orb_at=(W - 150, 330), orb_d=330)
        B.chip(d, M, 560, kicker)
        B.block(d, (M, 660), title, W - 2 * M, 470, 104, 60, B.WHITE, 700, 1.04, -0.025, accent)
    elif v == 1:    # titre en haut, grande sphère qui se lève en bas
        img, d = _base(True, idx, total, orb_at=(W * 0.78, H + 150), orb_d=760)
        B.chip(d, M, 230, kicker)
        B.block(d, (M, 330), title, W - 2 * M, 480, 104, 60, B.WHITE, 700, 1.04, -0.025, accent)
    elif v == 2:    # version claire, comme les sections blanches du site
        img, d = _base(False, idx, total, orb_at=(W - 190, H - 330), orb_d=260)
        B.chip(d, M, 260, kicker, dark=False)
        B.block(d, (M, 360), title, W - 2 * M, 520, 104, 60, B.INK, 700, 1.04, -0.025, accent)
    else:           # typographique : le chiffre devient l'image
        img, d = _base(True, idx, total, orb_at=(W - 120, 300), orb_d=150)
        n = big_num.group(1)
        d.text((M - 16, 60), n, font=B.font(560, 800), fill=(12, 20, 42), stroke_width=3, stroke_fill=B.BLUE)
        B.chip(d, M, 780, kicker)
        B.block(d, (M, 850), title, W - 2 * M, 330, 84, 52, B.WHITE, 700, 1.05, -0.025, accent)
    if total and total > 1:
        f = B.font(28, 500)
        col = (150, 160, 178) if dark else B.SLATE
        d.text((M, H - M - 92), "Glissez pour lire", font=f, fill=col)
        B.arrow(d, M + f.getlength("Glissez pour lire") + 16, H - M - 74, 34, B.BLUE2)
    _footer(d, dark)
    return img.convert("RGB")


def point(n, title, text, idx, total, dark=True) -> Image.Image:
    img, d = _base(dark, idx, total, orb_at=(W - 70, 250) if dark else None, orb_d=120)
    fg = B.WHITE if dark else B.INK
    sub = (170, 180, 198) if dark else B.SLATE
    ghost = B.font(500, 800)              # grand numéro fantôme, très discret
    d.text((W - ghost.getlength(f"{n:02d}") + 30, H - 640), f"{n:02d}", font=ghost,
           fill=(16, 22, 38) if dark else (234, 240, 250))
    fnum = B.font(30, 700)
    d.text((M, 300), f"{n:02d}", font=fnum, fill=B.BLUE2)
    d.line((M + 58, 320, M + 140, 320), fill=B.BLUE, width=3)
    h = B.block(d, (M, 380), title, W - 2 * M, 330, 84, 52, fg, 700, 1.06, -0.025)
    y = 380 + h + 54
    maxh = H - M - 120 - y - 88
    f, lines, size = B.fit(text, W - 2 * M - 88, maxh, 42, 30, 500, 1.42, -0.01)
    box = (M, y, W - M, y + 88 + int(len(lines) * size * 1.42))
    B.glass_card(img, box, 34, dark)
    d = ImageDraw.Draw(img)
    B.block(d, (M + 44, y + 40), text, W - 2 * M - 88, maxh, 42, 30, sub, 500, 1.42, -0.01)
    _footer(d, dark)
    return img.convert("RGB")


def statement(title, body, tip, accent=None) -> Image.Image:
    img, d = _base(True, None, None, orb_at=(W - 170, 300), orb_d=190)
    h = B.block(d, (M, 470), title, W - 2 * M - 40, 380, 88, 54, B.WHITE, 700, 1.05, -0.025, accent)
    y = 470 + h + 40
    h2 = B.block(d, (M, y), body, W - 2 * M, 300, 40, 30, (170, 180, 198), 500, 1.4, -0.01)
    if tip:
        y = y + h2 + 50
        maxh = H - M - 110 - y - 72
        f, lines, size = B.fit(tip, W - 2 * M - 130, maxh, 36, 28, 600, 1.34, -0.015)
        box = (M, y, W - M, y + 72 + int(len(lines) * size * 1.34))
        B.glass_card(img, box, 30, True)
        d = ImageDraw.Draw(img)
        d.ellipse((M + 42, y + 48, M + 56, y + 62), fill=B.BLUE)
        B.block(d, (M + 80, y + 34), tip, W - 2 * M - 130, maxh, 36, 28, B.WHITE, 600, 1.34, -0.015)
    _footer(d, True)
    return img.convert("RGB")


def cta(idx=None, total=None, size=(W, H), label="Demander ma maquette") -> Image.Image:
    w, h = size
    img, d = _base(True, idx, total, orb_at=(w / 2, h * 0.27), orb_d=int(w * 0.30), size=size)
    y = int(h * 0.47)
    hh = B.block(d, (M, y), "Votre futur site, avant même de vous engager.", w - 2 * M, 330, 92, 56, B.WHITE, 700, 1.05, -0.035,
                 accent="futur site,")
    y += hh + 30
    B.block(d, (M, y), "Maquette personnalisée, à vos couleurs. Gratuite et sans engagement.", w - 2 * M, 140, 36, 28,
            (170, 180, 198), 500, 1.4, -0.01)
    y += 150
    B.pill(d, M, y, label, 34)
    _footer(d, True, size, "Lien dans la bio")
    return img.convert("RGB")


def render_post(post, cfg: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    kicker = {"maquette": "Maquette gratuite", "offre": "Tarifs NOCTRA", "demo": "Concept"}.get(post.theme, "Conseil NOCTRA")
    accent = getattr(post, "accent", None)
    if post.format == "single" and not post.slides:
        images = [statement(post.title, post.body, post.tip, accent)]
    else:
        slides = post.slides
        total = len(slides) + 2
        variant = zlib.crc32(post.key.split("#")[0].encode()) % 4
        images = [cover(post.title, kicker, 1, total, accent, variant)]
        for i, (t, txt) in enumerate(slides, start=1):
            images.append(point(i, t, txt, i + 1, total, dark=(i % 2 == 1)))
        images.append(cta(total, total))
    paths = []
    for i, im in enumerate(images, 1):
        p = out_dir / f"{i:02d}.jpg"
        im.save(p, "JPEG", quality=93, progressive=True, subsampling=0)
        paths.append(p)
    return paths

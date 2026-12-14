"""Démonstrations avant / après par métier — toujours des CONCEPTS pour des entreprises FICTIVES.

« Avant » : un site daté, schématique (aucune capture d'un vrai site).
« Après » : une maquette NOCTRA soignée, aux couleurs propres à chaque métier.
Bandeau « CONCEPT · entreprise fictive » sur chaque visuel.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import brand as B
from . import slides as S

# Palette et ambiance par métier (accent, fond d'image, ton du texte d'accroche)
TRADES = {
    "menuiserie": ((176, 122, 78), ((58, 38, 24), (150, 104, 66)), "Le bois, travaillé sur mesure."),
    "toiture": ((196, 92, 60), ((30, 36, 48), (118, 70, 52)), "Votre toit entre de bonnes mains."),
    "chauffagiste": ((235, 110, 50), ((40, 22, 14), (210, 100, 46)), "La chaleur, sans souci."),
    "electricien": ((250, 196, 40), ((18, 20, 30), (120, 96, 30)), "Des installations sûres et conformes."),
    "plombier": ((20, 140, 190), ((10, 30, 48), (30, 110, 150)), "Dépannage et rénovation, rapidement."),
    "garage": ((220, 50, 50), ((20, 20, 24), (110, 30, 34)), "Entretien et réparation près de chez vous."),
    "coiffure": ((190, 130, 140), ((40, 26, 30), (160, 110, 118)), "Votre style, notre savoir-faire."),
    "boulangerie": ((205, 150, 70), ((60, 38, 18), (190, 140, 74)), "Le pain du quartier, chaque matin."),
    "fleuriste": ((210, 110, 140), ((36, 46, 34), (170, 96, 120)), "Des compositions pour chaque moment."),
    "paysagiste": ((90, 160, 90), ((18, 40, 24), (80, 140, 76)), "Des jardins qui vous ressemblent."),
    "peintre": ((90, 120, 230), ((24, 28, 50), (96, 116, 210)), "Des finitions impeccables."),
    "serrurier": ((230, 180, 60), ((22, 22, 26), (110, 90, 40)), "Une intervention rapide, en toute sécurité."),
    "restaurant": ((200, 150, 90), ((30, 22, 18), (140, 96, 60)), "Une table à découvrir."),
    "institut": ((200, 160, 150), ((44, 34, 32), (190, 150, 140)), "Prendre soin de vous."),
    "photographe": ((220, 220, 220), ((16, 16, 18), (90, 90, 96)), "Des images qui racontent votre histoire."),
}
LABEL = "CONCEPT · entreprise fictive"


def _photo(w, h, c1, c2, seed=1):
    """Image d'ambiance abstraite (formes floues) : évoque une photo sans en être une."""
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.array(c1, np.float32) * (1 - y) + np.array(c2, np.float32) * y + np.zeros((1, w, 1))
    img = Image.fromarray(a.astype(np.uint8))
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(7):
        r = rng.uniform(0.15, 0.4) * w
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        tint = tuple(int(min(255, v * rng.uniform(0.8, 1.5))) for v in c2) + (90,)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=tint)
    lay = lay.filter(ImageFilter.GaussianBlur(w * 0.08))
    img = img.convert("RGBA")
    img.alpha_composite(lay)
    vg = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vg).rectangle((0, h * 0.45, w, h), fill=170)
    vg = vg.filter(ImageFilter.GaussianBlur(h * 0.25))
    img.paste(Image.new("RGB", (w, h), (0, 0, 0)), (0, 0), vg)
    return img.convert("RGB")


def phone_after(trade: str, business: str, sector_name: str, w=470, h=960) -> Image.Image:
    accent, (c1, c2), tagline = TRADES.get(trade, TRADES["menuiserie"])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w, h), 62, fill=(20, 22, 28))                  # coque
    sx, sy, sw, sh = 16, 16, w - 32, h - 32
    screen = Image.new("RGB", (sw, sh), B.WHITE)
    hero_h = int(sh * 0.50)
    screen.paste(_photo(sw, hero_h, c1, c2, seed=len(trade)), (0, 0))
    sd = ImageDraw.Draw(screen)
    sd.text((26, 52), business, font=B.font(24, 700), fill=B.WHITE)
    for i in range(3):
        sd.line((sw - 50, 58 + i * 9, sw - 26, 58 + i * 9), fill=B.WHITE, width=3)
    f_, lines_, sz_ = B.fit(tagline, sw - 52, 130, 40, 26, 700, 1.08, -0.02)
    B.block(sd, (26, hero_h - 96 - int(len(lines_) * sz_ * 1.08)), tagline, sw - 52, 130, 40, 26, B.WHITE, 700, 1.08, -0.02)
    bw = sw - 52
    sd.rounded_rectangle((26, hero_h - 70, 26 + bw, hero_h - 18), 26, fill=accent)
    lab = "Appeler maintenant"
    f = B.font(21, 700)
    tc = B.INK if sum(accent) > 520 else B.WHITE
    sd.text((26 + (bw - f.getlength(lab)) / 2, hero_h - 58), lab, font=f, fill=tc)
    y = hero_h + 26
    sd.text((26, y), "Nos services", font=B.font(22, 700), fill=B.INK)
    y += 44
    cw = (sw - 52 - 14) // 2
    for i in range(4):
        cx, cy = 26 + (i % 2) * (cw + 14), y + (i // 2) * 128
        sd.rounded_rectangle((cx, cy, cx + cw, cy + 114), 18, fill=(246, 247, 250), outline=(232, 235, 240))
        sd.ellipse((cx + 16, cy + 16, cx + 46, cy + 46), fill=accent)
        sd.rounded_rectangle((cx + 16, cy + 62, cx + cw - 30, cy + 72), 5, fill=(210, 215, 224))
        sd.rounded_rectangle((cx + 16, cy + 84, cx + cw - 70, cy + 92), 4, fill=(226, 230, 236))
    y += 270
    sd.rounded_rectangle((26, y, sw - 26, y + 58), 29, outline=B.INK, width=2)
    lab = "Demander un devis"
    sd.text((26 + (bw - f.getlength(lab)) / 2, y + 16), lab, font=f, fill=B.INK)
    sd.text((26, sh - 44), f"{sector_name.capitalize()} · zone d'intervention · horaires", font=B.font(15, 500), fill=B.SLATE)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), 48, fill=255)
    img.paste(screen, (sx, sy), mask)
    d.rounded_rectangle((w / 2 - 60, 28, w / 2 + 60, 52), 12, fill=(20, 22, 28))  # encoche
    return img


def phone_before(w=470, h=960) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w, h), 62, fill=(20, 22, 28))
    sw, sh = w - 32, h - 32
    s = Image.new("RGB", (sw, sh), (226, 226, 222))
    sd = ImageDraw.Draw(s)
    sd.rectangle((0, 0, sw, 110), fill=(118, 124, 132))
    sd.text((22, 60), "BIENVENUE SUR NOTRE SITE", font=B.font(17, 700), fill=(235, 235, 235))
    for i in range(6):
        sd.rectangle((14 + i * 70, 124, 14 + i * 70 + 60, 140), fill=(160, 164, 170))
    sd.rectangle((14, 156, sw - 14, 400), fill=(190, 192, 196))
    sd.line((14, 156, sw - 14, 400), fill=(170, 172, 176), width=2)
    sd.line((14, 400, sw - 14, 156), fill=(170, 172, 176), width=2)
    for i in range(17):
        sd.rectangle((14, 420 + i * 22, sw - 14 - (i * 37) % 120, 428 + i * 22), fill=(176, 178, 182))
    sd.rectangle((14, sh - 70, 150, sh - 56), fill=(186, 188, 192))
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), 48, fill=255)
    img.paste(s, (16, 16), mask)
    return img


def _side_list(d, x, y, title, items, bullet_col, txt_col, max_w):
    d.text((x, y), title, font=B.font(40, 700), fill=B.WHITE)
    y += 80
    for it in items:
        d.ellipse((x, y + 14, x + 12, y + 26), fill=bullet_col)
        h = B.block(d, (x + 30, y), it, max_w - 30, 200, 32, 26, txt_col, 500, 1.3, -0.01)
        y += h + 30


def demo_slide(post, after: bool, idx, total) -> Image.Image:
    img, d = S._base(True, idx, total)
    demo = post.demo
    B.chip(d, S.M, 170, ("Après · " if after else "Avant · ") + LABEL, size=22)
    ph = phone_after(post.sector or "menuiserie", demo["business"], demo["sector"]) if after else phone_before()
    img.alpha_composite(ph, (S.M, 260))
    d = ImageDraw.Draw(img)
    x = S.M + ph.width + 56
    if after:
        _side_list(d, x, 300, "La proposition", demo["after"], B.BLUE, B.WHITE, S.W - x - S.M)
    else:
        _side_list(d, x, 300, "Les freins", demo["before"], (90, 100, 120), (170, 180, 198), S.W - x - S.M)
    S._footer(d, True)
    return img.convert("RGB")


def render_demo(post, cfg: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    total = 4
    imgs = [S.cover(post.title, "Concept · entreprise fictive", 1, total, post.demo["sector"]),
            demo_slide(post, False, 2, total), demo_slide(post, True, 3, total), S.cta(4, total)]
    paths = []
    for i, im in enumerate(imgs, 1):
        p = out_dir / f"{i:02d}.jpg"
        im.save(p, "JPEG", quality=93, progressive=True, subsampling=0)
        paths.append(p)
    return paths

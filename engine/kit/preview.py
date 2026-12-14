"""Simulation du profil Instagram complet (rendu « téléphone ») + planches de contrôle."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .. import brand as B
from . import content
from .identity import HIGHLIGHTS

PW = 1290          # largeur iPhone 6.7" en px
BG, INK, MUT, LINE = (255, 255, 255), (0, 0, 0), (115, 115, 115), (219, 219, 219)


def tile(src: Path, is_reel: bool) -> Image.Image:
    im = Image.open(src).convert("RGB")
    if is_reel:                                   # 9:16 → 3:4 centré
        h = int(im.width * 4 / 3)
        y0 = (im.height - h) // 2
        im = im.crop((0, y0, im.width, y0 + h))
    else:                                         # 4:5 → 3:4 centré
        w = int(im.height * 3 / 4)
        x0 = (im.width - w) // 2
        im = im.crop((x0, 0, x0 + w, im.height))
    return im


def circle(im: Image.Image, d: int, ring=None) -> Image.Image:
    im = im.convert("RGB").resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
    pad = 10 if ring else 0
    out = Image.new("RGBA", (d + 2 * pad, d + 2 * pad), (0, 0, 0, 0))
    if ring:
        ImageDraw.Draw(out).ellipse((0, 0, d + 2 * pad - 1, d + 2 * pad - 1), outline=ring, width=4)
    out.paste(im, (pad, pad), m)
    return out


def _icon_pin(d, x, y):
    d.ellipse((x, y, x + 46, y + 46), fill=(0, 0, 0, 120))
    d.polygon([(x + 16, y + 12), (x + 30, y + 12), (x + 28, y + 24), (x + 33, y + 28), (x + 13, y + 28), (x + 18, y + 24)], fill=(255, 255, 255))
    d.line((x + 23, y + 28, x + 23, y + 37), fill=(255, 255, 255), width=3)


def _icon_reel(d, x, y):
    d.rounded_rectangle((x, y, x + 40, y + 40), 9, outline=(255, 255, 255), width=4)
    d.polygon([(x + 16, y + 13), (x + 16, y + 29), (x + 28, y + 21)], fill=(255, 255, 255))


def _icon_carousel(d, x, y):
    d.rounded_rectangle((x + 8, y, x + 40, y + 32), 6, outline=(255, 255, 255), width=4)
    d.rounded_rectangle((x, y + 8, x + 32, y + 40), 6, fill=(255, 255, 255))


def profile_mock(identite: Path, reels: Path, carrousels: Path, out: Path) -> Path:
    f = lambda s, w=600: B.font(s, w)
    tiles = []
    for p in content.POSTS:
        if p["format"] == "reel":
            tiles.append((tile(reels / f"{p['id']}-couverture.jpg", True), "reel", p.get("epingle")))
        else:
            tiles.append((tile(carrousels / f"{p['id']}-01.jpg", False), "carousel", p.get("epingle")))
    tw = (PW - 4) // 3
    th = int(tw * 4 / 3)
    head_h = 1180
    Ht = head_h + 3 * th + 6 + 200
    im = Image.new("RGBA", (PW, Ht), BG + (255,))
    d = ImageDraw.Draw(im)
    # barre de titre
    d.text((60, 70), "noctra.websolutions", font=f(52, 700), fill=INK)
    d.ellipse((600, 92, 616, 108), fill=(237, 73, 86))
    # avatar + compteurs
    av = circle(Image.open(identite / "photo-profil-1080.png"), 250, ring=(220, 220, 220))
    im.alpha_composite(av, (50, 180))
    for i, (n, lab) in enumerate((("9", "publications"), ("0", "followers"), ("0", "suivi(e)s"))):
        x = 400 + i * 290
        d.text((x, 245), n, font=f(54, 700), fill=INK)
        d.text((x, 315), lab, font=f(36, 400), fill=INK)
    y = 470
    d.text((60, y), content.PROFILE["nom"], font=f(42, 700), fill=INK)
    d.text((60, y + 56), "Concepteur de sites Web", font=f(38, 400), fill=MUT)
    yy = y + 112
    for ln in content.PROFILE["bio"].split("\n"):
        d.text((60, yy), ln, font=f(40, 400), fill=INK)
        yy += 54
    d.rounded_rectangle((60, yy + 20, 84, yy + 36), 8, outline=INK, width=4)
    d.rounded_rectangle((74, yy + 14, 98, yy + 30), 8, outline=INK, width=4)
    d.text((115, yy + 4), "agencenoctra.com/maquette", font=f(40, 600), fill=(0, 55, 107))
    yy += 90
    bw = (PW - 120 - 40) // 3
    for i, lab in enumerate(("Suivre", "Contacter", "E-mail")):
        x = 60 + i * (bw + 20)
        d.rounded_rectangle((x, yy, x + bw, yy + 80), 20, fill=(0, 149, 246) if i == 0 else (239, 239, 239))
        w = B.tracked_len(f(36, 700), lab, 0)
        d.text((x + bw / 2 - w / 2, yy + 20), lab, font=f(36, 700), fill=(255, 255, 255) if i == 0 else INK)
    yy += 130
    # bulles à la une
    gap = (PW - 80) / 8
    for i, (key, lab, _) in enumerate(HIGHLIGHTS):
        cov = Image.open(identite / f"couverture-{key}.jpg")
        side = cov.width
        cov = cov.crop((0, (cov.height - side) // 2, side, (cov.height + side) // 2))
        c = circle(cov, 124, ring=(200, 200, 200))
        x = int(40 + i * gap + gap / 2 - c.width / 2)
        im.alpha_composite(c, (x, yy))
        w = B.tracked_len(f(28, 500), lab, 0)
        d.text((x + c.width / 2 - w / 2, yy + c.height + 10), lab, font=f(28, 500), fill=INK)
    yy += 230
    # onglets
    d.line((0, yy, PW, yy), fill=LINE, width=2)
    for i in range(3):
        cx = PW / 6 + i * PW / 3
        if i == 0:
            d.line((cx - PW / 6, yy + 96, cx + PW / 6, yy + 96), fill=INK, width=4)
        d.rectangle((cx - 22, yy + 30, cx + 22, yy + 74), outline=INK if i == 0 else MUT, width=4)
    yy += 100
    for k, (t, kind, pin) in enumerate(tiles):
        r, c = divmod(k, 3)
        x, y0 = c * (tw + 2), yy + r * (th + 2)
        im.paste(t.resize((tw, th), Image.LANCZOS), (x, y0))
        if pin:
            _icon_pin(d, x + tw - 66, y0 + 16)
        else:
            (_icon_reel if kind == "reel" else _icon_carousel)(d, x + tw - 64, y0 + 20)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").crop((0, 0, PW, yy + 3 * th + 6)).save(out, quality=94)
    return out


def contact_sheet(files: list[Path], out: Path, cols=6, w=300) -> Path:
    ims = [Image.open(p).convert("RGB") for p in files]
    h = int(w * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + 16) + 16, rows * (h + 16) + 16), (12, 14, 20))
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        sheet.paste(im.resize((w, int(w * im.height / im.width)), Image.LANCZOS), (16 + c * (w + 16), 16 + r * (h + 16)))
    sheet.save(out, quality=90)
    return out

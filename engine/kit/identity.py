"""Photo de profil (vrai logo) et couvertures des 8 Stories à la une."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .. import brand as B
from . import art

HIGHLIGHTS = [  # (clé, libellé sous la bulle, icône)
    ("noctra", "NOCTRA", "logo"),
    ("services", "Services", "screen"),
    ("concepts", "Concepts", "windows"),
    ("tarifs", "Tarifs", "price"),
    ("maquette", "Maquette", "gift"),
    ("processus", "Processus", "steps"),
    ("faq", "FAQ", "question"),
    ("contact", "Contact", "mail"),
]


def profile_picture(size=1080) -> Image.Image:
    """Logo titane officiel centré, lisible dans le cercle Instagram (zone utile ≈ 72 % du diamètre)."""
    im = art.deep_bg(size, size, 0.5, 0.58, 0.20)
    lw = int(size * 0.80)
    logo = art.logo_titanium(lw)
    x, y = (size - lw) // 2, (size - logo.height) // 2 - int(size * 0.01)
    # lueur bleue qui naît du point de verre
    art.glow(im, (x + lw * 0.80, y + logo.height * 0.45, x + lw * 1.02, y + logo.height * 1.05), strength=150, blur=size // 16)
    im.alpha_composite(logo, (x, y))
    # reflet très discret sur le « sol »
    refl = logo.transpose(Image.FLIP_TOP_BOTTOM)
    a = refl.getchannel("A").point(lambda v: int(v * 0.06))
    grad = Image.linear_gradient("L").resize(refl.size)
    a = Image.composite(a, Image.new("L", refl.size, 0), grad.point(lambda v: 255 - v))
    refl.putalpha(a)
    im.alpha_composite(refl.filter(ImageFilter.GaussianBlur(2)), (x, y + logo.height + int(size * 0.012)))
    return im.convert("RGB")


def highlight_cover(icon_name: str, W=1080, H=1920) -> Image.Image:
    """Couverture de bulle : fond noir, anneau de verre, pictogramme blanc à reflets bleus, aucun texte."""
    im = art.deep_bg(W, H, 0.5, 0.5, 0.38)
    cx, cy, R = W // 2, H // 2, 300
    art.glow(im, (cx - R, cy - R + 60, cx + R, cy + R + 60), strength=95, blur=110)
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ring)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(12, 18, 34, 235))
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(60, 110, 220, 255), width=6)
    d.arc((cx - R + 10, cy - R + 10, cx + R - 10, cy + R - 10), 200, 320, fill=(160, 200, 255, 190), width=5)
    im.alpha_composite(ring)
    if icon_name == "logo":
        dot = art.glass_dot(330)
        im.alpha_composite(dot, (cx - 165, cy - 165))
    else:
        ic = art.icon(icon_name, 520)
        g = ic.copy()
        g.putalpha(g.getchannel("A").point(lambda v: int(v * 0.55)))
        blue = Image.new("RGBA", ic.size, (60, 140, 255, 0))
        blue.putalpha(g.getchannel("A"))
        im.alpha_composite(blue.filter(ImageFilter.GaussianBlur(14)), (cx - 260, cy - 260))
        im.alpha_composite(ic, (cx - 260, cy - 260))
    return im.convert("RGB")


def build(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    p = out / "photo-profil-1080.png"
    profile_picture().save(p)
    covers = {}
    for key, _, ic in HIGHLIGHTS:
        q = out / f"couverture-{key}.jpg"
        highlight_cover(ic).save(q, "JPEG", quality=95, subsampling=0)
        covers[key] = q
    return {"profile": p, "covers": covers}

"""Identité visuelle NOCTRA « Noir Glass » — alignée sur agencenoctra.com.

Typographie Plus Jakarta Sans (comme le site), noir profond, bleu signature #0866FF,
sphère de verre bleue (le « point » de noctra.), cartes vitrées à filet fin.
Tout est dessiné par le code : aucun modèle, aucune banque d'images.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

INK = (16, 24, 40)          # #101828
SLATE = (71, 84, 103)       # #475467
MIST = (245, 248, 255)      # #F5F8FF
ICE = (234, 243, 255)       # #EAF3FF
LINE = (228, 234, 242)      # #E4EAF2
BLUE = (8, 102, 255)        # #0866FF
BLUE2 = (54, 133, 255)      # #3685FF
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
NIGHT = (5, 7, 13)
GLASS = (11, 15, 26)        # cartes sombres
GLASS_LINE = (34, 42, 58)
MUTED = (150, 160, 178)     # texte secondaire sur noir

W_TO_FILE = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}
OVERFLOWS: list[str] = []


@lru_cache(maxsize=128)
def font(size: int, weight: int = 600) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"PlusJakartaSans-{W_TO_FILE[weight]}.ttf"), size)


# --- texte ------------------------------------------------------------------------------------------
NBSP = " "


def french(text: str) -> str:
    text = re.sub(r" ([:;?!»€])", NBSP + r"\1", text)
    text = text.replace("« ", "«" + NBSP)
    text = re.sub(r"(\d) (\d{3})\b", r"\1" + NBSP + r"\2", text)
    return re.sub(r"€ (HT|TTC)", "€" + NBSP + r"\1", text)


def tracked_len(f, s: str, track: float) -> float:
    return f.getlength(s) + track * f.size * max(len(s) - 1, 0)


def draw_tracked(d: ImageDraw.ImageDraw, xy, s: str, f, fill, track: float = -0.025):
    """Texte avec interlettrage serré (comme les titres du site : −0,04 em)."""
    x, y = xy
    if abs(track) < 1e-6:
        d.text((x, y), s, font=f, fill=fill)
        return
    for i, ch in enumerate(s):
        d.text((x, y), ch, font=f, fill=fill)
        nxt = s[i + 1] if i + 1 < len(s) else ""
        x += f.getlength(ch + nxt) - f.getlength(nxt) + track * f.size


def wrap(text: str, f, max_w: int, track: float = 0.0) -> list[str]:
    words = [w for w in french(text).split(" ") if w]
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tracked_len(f, t, track) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(text: str, max_w: int, max_h: int, start: int, minimum: int, weight=600, lh=1.08, track=-0.03):
    size = start
    while size >= minimum:
        f = font(size, weight)
        lines = wrap(text, f, max_w, track)
        if len(lines) * size * lh <= max_h:
            return f, lines, size
        size -= 2
    f = font(minimum, weight)
    lines = wrap(text, f, max_w, track)
    OVERFLOWS.append(text[:60])
    return f, lines, minimum


def block(d, xy, text, max_w, max_h, start, minimum, fill, weight=600, lh=1.08, track=-0.03, accent=None):
    """Dessine un bloc de texte ; `accent` = mot(s) mis en bleu. Retourne la hauteur utilisée."""
    f, lines, size = fit(text, max_w, max_h, start, minimum, weight, lh, track)
    x, y = xy
    acc = {re.sub(r"[^\wà-ÿ]", "", a) for a in (accent or "").lower().split()}
    for ln in lines:
        if acc:
            cx = x
            for i, word in enumerate(ln.split(" ")):
                piece = word + (" " if i < len(ln.split(" ")) - 1 else "")
                col = BLUE2 if re.sub(r"[^\wà-ÿ]", "", word.lower()) in acc else fill
                draw_tracked(d, (cx, y), piece, f, col, track)
                cx += tracked_len(f, piece, track) + track * size + (size * 0.06 if piece.endswith(" ") else 0)
        else:
            cx = x
            for i, word in enumerate(ln.split(" ")):
                piece = word + (" " if i < len(ln.split(" ")) - 1 else "")
                draw_tracked(d, (cx, y), piece, f, fill, track)
                cx += tracked_len(f, piece, track) + track * size + (size * 0.06 if piece.endswith(" ") else 0)
        y += int(size * lh)
    return int(len(lines) * size * lh)


# --- matières ----------------------------------------------------------------------------------------
@lru_cache(maxsize=16)
def _grain(w, h, amp):
    rng = np.random.default_rng(11)
    return rng.normal(0, amp, (h, w, 1)).astype(np.float32)


@lru_cache(maxsize=32)
def night_bg(w: int, h: int, gx: float = 0.85, gy: float = 0.12, glow: float = 0.55) -> Image.Image:
    """Noir profond avec un halo bleu très doux, comme le hero du site (calcul pleine résolution, sans paliers)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (x / w - gx), (y / h - gy) * (h / w)
    halo = np.exp(-((dx * dx + dy * dy) / 0.30)) * glow
    low = np.exp(-(((x / w - 0.1) ** 2 + ((y / h - 1.0) * h / w) ** 2) / 0.25)) * 0.18   # contre-jour discret en bas
    col = np.array(NIGHT, np.float32) + (halo + low)[..., None] * np.array([8, 40, 120], np.float32)
    col += _grain(w, h, 1.8)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


@lru_cache(maxsize=8)
def mist_bg(w: int, h: int) -> Image.Image:
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top, bot = np.array(WHITE, np.float32), np.array(MIST, np.float32)
    a = top * (1 - y) + bot * y + np.zeros((1, w, 1), np.float32)
    a = a + _grain(w, h, 0.9)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@lru_cache(maxsize=16)
def orb(d: int) -> Image.Image:
    """Sphère de verre bleue (RGBA) : ombrage doux, rebord lumineux, reflets, lueur — rendu 2× puis réduit."""
    ss = 2
    D = d * ss
    pad = int(D * 0.6)
    n = D + 2 * pad
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    R = D / 2
    nx, ny = (x - n / 2) / R, (y - n / 2) / R
    rr = nx * nx + ny * ny
    r = np.sqrt(rr)
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array([-0.5, -0.62, 0.6]); L /= np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    t = lam[..., None]
    deep, mid, hi = np.array([1, 10, 48], np.float32), np.array(BLUE, np.float32), np.array([92, 160, 255], np.float32)
    col = np.where(t < 0.55, deep + (mid - deep) * (t / 0.55), mid + (hi - mid) * ((t - 0.55) / 0.45))
    fres = np.clip(r, 0, 1) ** 4                               # rebord (Fresnel)
    under = np.clip((nx * 0.35 + ny * 0.95), 0, 1)              # lumière réfractée en bas
    col = col + (fres * (0.35 + 0.9 * under))[..., None] * np.array([70, 150, 255], np.float32)
    Hh = L + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    nh = np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1)
    col = col + (nh ** 220 * 1.0 + nh ** 18 * 0.18)[..., None] * 255
    alpha = np.clip((1 - r) * R / 1.5, 0, 1)
    rgba = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    sphere = Image.fromarray(rgba, "RGBA")
    g = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((pad - D * 0.05, pad + D * 0.05, pad + D * 1.05, pad + D * 1.12), fill=(8, 102, 255, 120))
    g = g.filter(ImageFilter.GaussianBlur(D * 0.28))
    out = Image.alpha_composite(g, sphere)
    return out.resize((n // ss, n // ss), Image.LANCZOS)


def place_orb(img: Image.Image, cx: float, cy: float, d: int, alpha: float = 1.0):
    o = orb(d)
    if alpha < 1:
        o = o.copy()
        o.putalpha(o.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(o, (int(cx - o.width / 2), int(cy - o.height / 2))) if img.mode == "RGBA" else \
        img.paste(o, (int(cx - o.width / 2), int(cy - o.height / 2)), o)


def wordmark(d: ImageDraw.ImageDraw, x, y, size, color):
    """Logo officiel « noctra. » tel que sur agencenoctra.com : Plus Jakarta Sans 800, approche -0,05 em, point #0866FF."""
    f = font(size, 800)
    draw_tracked(d, (x, y), "noctra", f, color, -0.05)
    w = tracked_len(f, "noctra", -0.05)
    draw_tracked(d, (x + w, y), ".", f, BLUE, -0.05)
    return w + tracked_len(f, ".", -0.05)


def glass_card(img: Image.Image, box, radius=36, dark=True):
    """Carte vitrée : fond légèrement translucide, filet fin, reflet en haut."""
    x0, y0, x1, y1 = [int(v) for v in box]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if dark:
        d.rounded_rectangle(box, radius, fill=(14, 19, 32, 215), outline=GLASS_LINE + (255,), width=2)
        d.line((x0 + radius, y0 + 1, x1 - radius, y0 + 1), fill=(90, 110, 150, 120), width=1)
    else:
        d.rounded_rectangle(box, radius, fill=(255, 255, 255, 255), outline=LINE + (255,), width=2)
    if img.mode != "RGBA":
        base = img.convert("RGBA")
        base.alpha_composite(layer)
        img.paste(base.convert("RGB"))
    else:
        img.alpha_composite(layer)


def arrow(d: ImageDraw.ImageDraw, x, y, size, color, width=None):
    """Flèche vectorielle (la police web n'a pas le glyphe →)."""
    w = width or max(int(size * 0.11), 2)
    L = size * 0.7
    d.line((x, y, x + L, y), fill=color, width=w)
    d.line((x + L - size * 0.26, y - size * 0.24, x + L, y), fill=color, width=w)
    d.line((x + L - size * 0.26, y + size * 0.24, x + L, y), fill=color, width=w)
    return L


def pill(d: ImageDraw.ImageDraw, x, y, label, size=34, filled=True, with_arrow=True, color=BLUE, text_color=WHITE):
    f = font(size, 600)
    tw = tracked_len(f, label, -0.01)
    w = tw + size * 1.7 + (size * 1.2 if with_arrow else 0)
    h = size * 2.1
    if filled:
        d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=color)
    else:
        d.rounded_rectangle((x, y, x + w, y + h), h / 2, outline=(70, 80, 100), width=2)
    draw_tracked(d, (x + size * 0.85, y + h / 2 - size * 0.66), label, f, text_color, -0.01)
    if with_arrow:
        arrow(d, x + size * 0.85 + tw + size * 0.45, y + h / 2 + 1, size, text_color)
    return w, h


def chip(d, x, y, label, dark=True, size=24):
    f = font(size, 600)
    w = tracked_len(f, label.upper(), 0.08) + size * 2.4
    h = size * 2
    d.rounded_rectangle((x, y, x + w, y + h), h / 2, outline=(60, 72, 96) if dark else LINE, width=2,
                        fill=None if dark else WHITE)
    d.ellipse((x + size * 0.8, y + h / 2 - 5, x + size * 0.8 + 10, y + h / 2 + 5), fill=BLUE)
    draw_tracked(d, (x + size * 1.55, y + h / 2 - size * 0.64), label.upper(), f, (200, 210, 228) if dark else SLATE, 0.08)
    return w, h

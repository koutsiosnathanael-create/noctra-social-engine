"""Matières premium du kit : vrai logo NOCTRA (titane + point de verre), icônes vectorielles cairo, fonds."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .. import brand as B

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "assets" / "brand"


@lru_cache(maxsize=1)
def _hero() -> Image.Image:
    return Image.open(BRAND / "noctra-hero.webp").convert("RGB")


@lru_cache(maxsize=1)
def logo_crop_box():
    a = np.asarray(_hero()).astype(np.int16).max(axis=2)
    ys, xs = np.where(a > 28)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


@lru_cache(maxsize=16)
def logo_titanium(width: int) -> Image.Image:
    """Le vrai logo (titane brossé + point de verre) détouré : alpha = luminosité, pour fonds sombres."""
    x0, y0, x1, y1 = logo_crop_box()
    pad = 6
    im = _hero().crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    lum = a.max(axis=2)
    alpha = np.clip((lum - 6) * 3.2, 0, 255)
    rgb = np.clip(a * 255.0 / np.maximum(alpha[..., None], 1), 0, 255)       # dé-prémultiplie le fond noir
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")


@lru_cache(maxsize=4)
def glass_dot(d: int) -> Image.Image:
    return Image.open(BRAND / "noctra-dot.webp").convert("RGBA").resize((d, d), Image.LANCZOS)


def flat_logo(size: int, color=B.INK, dot=None) -> Image.Image:
    """Logo plat officiel (en-tête du site) en RGBA, pour fonds clairs ou bleus."""
    f = B.font(size, 800)
    w = int(B.tracked_len(f, "noctra.", -0.05) + size * 0.2)
    im = Image.new("RGBA", (w, int(size * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 0
    B.draw_tracked(d, (x, 0), "noctra", f, color, -0.05)
    tw = B.tracked_len(f, "noctra", -0.05)
    B.draw_tracked(d, (x + tw, 0), ".", f, dot or (B.BLUE if color != B.BLUE else B.WHITE), -0.05)
    return im


# --- fonds ---------------------------------------------------------------------------------------------
def deep_bg(w, h, cx=0.5, cy=0.42, glow=0.55, tint=(8, 40, 120)) -> Image.Image:
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (x / w - cx), (y / h - cy) * (h / w)
    halo = np.exp(-((dx * dx + dy * dy) / 0.22)) * glow
    col = np.array((3, 4, 9), np.float32) + halo[..., None] * np.array(tint, np.float32)
    col += np.random.default_rng(3).normal(0, 1.6, (h, w, 1)).astype(np.float32)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")


def blue_bg(w, h) -> Image.Image:
    """Bleu électrique profond (#0866FF vers nuit), lumière douce en haut à gauche."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((x / w * 0.45 + y / h * 0.75), 0, 1)[..., None]
    a, b = np.array((22, 110, 255), np.float32), np.array((3, 28, 104), np.float32)
    col = a * (1 - t) + b * t
    hl = np.exp(-(((x / w - 0.15) ** 2 + ((y / h - 0.05) * h / w) ** 2) / 0.12))[..., None] * 40
    col = col + hl + np.random.default_rng(5).normal(0, 1.4, (h, w, 1)).astype(np.float32)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")


def light_bg(w, h) -> Image.Image:
    return B.mist_bg(w, h).convert("RGBA")


def glow(img: Image.Image, box, color=(8, 102, 255), strength=150, blur=120):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=color + (strength,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


# --- icônes vectorielles (cairo, antialiasées) --------------------------------------------------------
def _surface(s):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s, s)
    return surf, cairo.Context(surf)


def _to_pil(surf) -> Image.Image:
    w, h = surf.get_width(), surf.get_height()
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data()).copy()
    b, g, r, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    al_f = np.maximum(al.astype(np.float32), 1) / 255
    rgb = np.dstack([r, g, b]).astype(np.float32) / al_f[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8), "RGBA")


def _rr(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def icon(name: str, s: int = 520, lw: float = 0.045) -> Image.Image:
    """Pictogramme minimaliste au trait blanc (unités : fraction de s)."""
    surf, c = _surface(s)
    c.scale(s, s)
    c.set_line_width(lw)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(1, 1, 1)
    if name == "screen":
        _rr(c, .18, .24, .64, .42, .04); c.stroke()
        c.move_to(.42, .66); c.line_to(.40, .76); c.move_to(.58, .66); c.line_to(.60, .76); c.stroke()
        c.move_to(.34, .77); c.line_to(.66, .77); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1); c.move_to(.28, .36); c.line_to(.50, .36); c.stroke()
        c.set_source_rgba(1, 1, 1, .55); c.move_to(.28, .45); c.line_to(.62, .45); c.move_to(.28, .53); c.line_to(.56, .53); c.stroke()
    elif name == "windows":
        c.set_source_rgba(1, 1, 1, .45); _rr(c, .30, .20, .50, .36, .04); c.stroke()
        c.set_source_rgb(1, 1, 1)
        c.set_source_rgb(0, 0, 0); c.set_operator(cairo.OPERATOR_CLEAR); _rr(c, .20, .34, .50, .38, .04); c.fill()
        c.set_operator(cairo.OPERATOR_OVER); c.set_source_rgb(1, 1, 1); _rr(c, .20, .34, .50, .38, .04); c.stroke()
        c.move_to(.20, .43); c.line_to(.70, .43); c.stroke()
        for i, x in enumerate((.25, .29, .33)):
            c.set_source_rgba(.48, .70, 1, 1) if i == 0 else c.set_source_rgba(1, 1, 1, .7)
            c.arc(x, .385, .012, 0, 2 * math.pi); c.fill()
    elif name == "price":
        c.move_to(.30, .22); c.line_to(.56, .22); c.line_to(.80, .46); c.line_to(.52, .74); c.line_to(.28, .50); c.close_path(); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1); c.arc(.40, .34, .035, 0, 2 * math.pi); c.fill()
        c.set_source_rgb(1, 1, 1)
        c.select_font_face("Plus Jakarta Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(.20); c.move_to(.46, .58); c.show_text("€")
    elif name == "gift":
        _rr(c, .22, .42, .56, .34, .03); c.stroke()
        _rr(c, .18, .32, .64, .11, .03); c.stroke()
        c.move_to(.50, .32); c.line_to(.50, .76); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1)
        c.move_to(.50, .32); c.curve_to(.36, .14, .24, .26, .38, .31); c.close_path(); c.stroke()
        c.move_to(.50, .32); c.curve_to(.64, .14, .76, .26, .62, .31); c.close_path(); c.stroke()
    elif name == "steps":
        pts = [(.22, .66), (.40, .44), (.60, .56), (.78, .30)]
        c.set_source_rgba(1, 1, 1, .6)
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
        for i, (x, y) in enumerate(pts):
            c.set_source_rgb(0, 0, 0); c.set_operator(cairo.OPERATOR_CLEAR); c.arc(x, y, .065, 0, 2 * math.pi); c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
            (c.set_source_rgba(.48, .70, 1, 1) if i == 3 else c.set_source_rgb(1, 1, 1))
            c.arc(x, y, .05, 0, 2 * math.pi); (c.fill() if i == 3 else c.stroke())
    elif name == "question":
        c.set_line_width(lw * 1.25)
        c.arc(.50, .38, .14, math.pi * 1.05, math.pi * 2.25); c.stroke()
        c.move_to(.55, .51); c.curve_to(.50, .54, .50, .58, .50, .62); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1); c.arc(.50, .75, .035, 0, 2 * math.pi); c.fill()
    elif name == "shield":
        c.move_to(.50, .18); c.line_to(.76, .28); c.curve_to(.76, .56, .66, .72, .50, .82)
        c.curve_to(.34, .72, .24, .56, .24, .28); c.close_path(); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1); c.move_to(.39, .50); c.line_to(.47, .58); c.line_to(.62, .42); c.stroke()
    elif name == "refresh":
        c.arc(.50, .50, .24, math.radians(200), math.radians(340)); c.stroke()
        c.move_to(.70, .30); c.line_to(.73, .42); c.line_to(.61, .43); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1)
        c.arc(.50, .50, .24, math.radians(20), math.radians(160)); c.stroke()
        c.move_to(.30, .70); c.line_to(.27, .58); c.line_to(.39, .57); c.stroke()
    elif name == "mail":
        _rr(c, .18, .28, .64, .44, .05); c.stroke()
        c.move_to(.21, .32); c.line_to(.50, .53); c.line_to(.79, .32); c.stroke()
        c.set_source_rgba(.48, .70, 1, 1); c.arc(.76, .30, .055, 0, 2 * math.pi); c.fill()
    return _to_pil(surf)

"""Moteur de Reels premium du kit : vrais sites capturés, ordinateur et smartphone en maquette, défilement,
mouvements de caméra, typographie animée et nappe sonore originale. 1080×1920, 30 i/s, H.264."""
from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .. import brand as B
from ..reel import _audio
from . import art

W, H, FPS = 1080, 1920, 30
M = 84


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def seg(t, a, b):
    """Progression 0→1 entre a et b secondes."""
    return min(max((t - a) / max(b - a, 1e-6), 0.0), 1.0)


# --- compositing ----------------------------------------------------------------------------------------
def rgba(im: Image.Image) -> np.ndarray:
    return np.asarray(im.convert("RGBA")).copy()


def blend(canvas: np.ndarray, spr: np.ndarray, x: float, y: float, alpha: float = 1.0, scale: float = 1.0):
    """Colle un sprite RGBA (uint8) sur le canevas RGB (uint8), avec opacité et échelle."""
    if alpha <= 0.002:
        return
    if abs(scale - 1) > 1e-3:
        spr = cv2.resize(spr, (max(1, int(spr.shape[1] * scale)), max(1, int(spr.shape[0] * scale))),
                         interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = spr.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.float32) * (alpha / 255.0)
    roi = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = (roi * (1 - a) + s[..., :3].astype(np.float32) * a).astype(np.uint8)


def camera(frame: np.ndarray, zoom=1.0, dx=0.0, dy=0.0, cx=W / 2, cy=H / 2) -> np.ndarray:
    if abs(zoom - 1) < 1e-4 and abs(dx) < .5 and abs(dy) < .5:
        return frame
    Mx = np.float32([[zoom, 0, (1 - zoom) * cx + dx], [0, zoom, (1 - zoom) * cy + dy]])
    return cv2.warpAffine(frame, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# --- textes ---------------------------------------------------------------------------------------------
def text_sprite(text, size, weight=800, color=B.WHITE, max_w=W - 2 * M, lh=1.04, track=-0.035, accent=None,
                accent_color=(54, 133, 255), align="left") -> np.ndarray:
    f = B.font(size, weight)
    lines = B.wrap(B.french(text), f, max_w, track)
    acc = {w.strip(".,!?:;'’") for w in (accent or "").lower().split()}
    lh_px = int(size * lh)
    hgt = lh_px * len(lines) + int(size * 0.35)
    im = Image.new("RGBA", (max_w + 10, hgt), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        lw = B.tracked_len(f, ln, track)
        x = (max_w - lw) / 2 if align == "center" else 0
        y = i * lh_px
        for word in ln.split(" "):
            col = accent_color if word.lower().strip(".,!?:;'’") in acc else color
            B.draw_tracked(d, (x, y), word, f, col, track)
            x += B.tracked_len(f, word + " ", track)
    return rgba(im)


def chip_sprite(label, dark=True, size=26, dot=True, fill=None) -> np.ndarray:
    f = B.font(size, 700)
    tw = B.tracked_len(f, label.upper(), 0.1)
    w, h = int(tw + size * (2.6 if dot else 1.8)), int(size * 2.2)
    im = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg = fill or ((14, 20, 36, 225) if dark else (255, 255, 255, 240))
    d.rounded_rectangle((1, 1, w, h), h / 2, fill=bg, outline=(60, 76, 110, 255) if dark else (220, 228, 240, 255), width=2)
    x = size * 0.9
    if dot:
        d.ellipse((x - 2, h / 2 - 6, x + 10, h / 2 + 6), fill=B.BLUE)
        x += size * 0.75
    B.draw_tracked(d, (x, h / 2 - size * 0.62), label.upper(), f, B.WHITE if dark else B.INK, 0.1)
    return rgba(im)


def pill_sprite(label, size=34, invert=False) -> np.ndarray:
    im = Image.new("RGBA", (W, int(size * 2.4)), (0, 0, 0, 0))
    kw = {"color": B.WHITE, "text_color": B.BLUE} if invert else {}
    w, h = B.pill(ImageDraw.Draw(im), 2, 2, label, size=size, **kw)
    return rgba(im.crop((0, 0, int(w) + 6, int(h) + 6)))


def callout_sprite(title, sub=None, dark=False) -> np.ndarray:
    ft, fs = B.font(40, 700), B.font(29, 500)
    tw = max(B.tracked_len(ft, title, -0.02), B.tracked_len(fs, sub or "", 0))
    w, h = int(tw + 124), (142 if sub else 100)
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 26, w + 20, h + 26), 26, fill=(0, 10, 40, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 16, w + 20, h + 16), 26, fill=(16, 22, 38, 240) if dark else (255, 255, 255, 250),
                        outline=(52, 66, 96) if dark else (226, 232, 242), width=2)
    d.ellipse((46, 16 + h / 2 - 14, 74, 16 + h / 2 + 14), fill=B.BLUE)
    d.line((53, 16 + h / 2, 59, 16 + h / 2 + 6, 68, 16 + h / 2 - 6), fill=B.WHITE, width=4)
    y = 16 + (24 if sub else 26)
    B.draw_tracked(d, (98, y), title, ft, B.WHITE if dark else B.INK, -0.02)
    if sub:
        B.draw_tracked(d, (98, y + 54), sub, fs, B.MUTED if dark else B.SLATE, 0)
    return rgba(im)


# --- appareils ------------------------------------------------------------------------------------------
def _shadow(w, h, blur, strength=150) -> np.ndarray:
    im = Image.new("RGBA", (w + 4 * blur, h + 4 * blur), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((2 * blur, 2 * blur, 2 * blur + w, 2 * blur + h), 40, fill=(0, 4, 20, strength))
    return rgba(im.filter(ImageFilter.GaussianBlur(blur)))


@lru_cache(maxsize=8)
def _cap(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


@dataclass
class Laptop:
    capture: str
    width: int = 940
    light: bool = False

    def __post_init__(self):
        self.sw = int(self.width * 0.86)
        self.sh = int(self.sw / 1.6)
        bez = int(self.width * 0.022)
        self.fw, self.fh = self.sw + 2 * bez, self.sh + 2 * bez + int(self.width * 0.01)
        self.bez = bez
        base_h = int(self.width * 0.045)
        self.tw, self.th = self.width, self.fh + base_h
        im = Image.new("RGBA", (self.tw, self.th), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ox = (self.tw - self.fw) // 2
        d.rounded_rectangle((ox, 0, ox + self.fw, self.fh), int(self.width * 0.025), fill=(18, 20, 26, 255),
                            outline=(92, 98, 112, 255), width=2)
        d.ellipse((self.tw / 2 - 4, bez / 2 - 3, self.tw / 2 + 4, bez / 2 + 5), fill=(40, 44, 54, 255))
        # socle aluminium
        d.rounded_rectangle((0, self.fh - 2, self.tw, self.fh + base_h * 0.55), base_h * 0.3, fill=(196, 201, 210, 255))
        d.rectangle((0, self.fh - 2, self.tw, self.fh + 4), fill=(150, 156, 168, 255))
        d.rounded_rectangle((self.tw * 0.42, self.fh, self.tw * 0.58, self.fh + base_h * 0.2), 6, fill=(160, 166, 178, 255))
        self.body = rgba(im)
        self.sx, self.sy = ox + bez, bez
        self.shadow = _shadow(int(self.tw * 0.9), 40, 30, 170)

    def sprite(self, scroll: float, tilt: float = 0.0) -> np.ndarray:
        cap = _cap(self.capture)
        cw = cap.shape[1]
        vh = int(cw / 1.6)
        maxs = max(cap.shape[0] - vh, 0)
        y = int(min(max(scroll, 0), 1) * maxs)
        view = cv2.resize(cap[y:y + vh], (self.sw, self.sh), interpolation=cv2.INTER_AREA)
        spr = self.body.copy()
        spr[self.sy:self.sy + self.sh, self.sx:self.sx + self.sw, :3] = view
        spr[self.sy:self.sy + self.sh, self.sx:self.sx + self.sw, 3] = 255
        # reflet vitré discret
        g = np.linspace(0.10, 0, self.sh, dtype=np.float32)[:, None, None]
        sc = spr[self.sy:self.sy + self.sh, self.sx:self.sx + self.sw, :3].astype(np.float32)
        spr[self.sy:self.sy + self.sh, self.sx:self.sx + self.sw, :3] = np.clip(sc + g * 255 * 0.35, 0, 255).astype(np.uint8)
        if abs(tilt) > 1e-3:
            spr = perspective(spr, tilt)
        return spr

    def draw(self, canvas, cx, cy, scroll, scale=1.0, alpha=1.0, tilt=0.0):
        s = self.sprite(scroll, tilt)
        sh = self.shadow
        blend(canvas, sh, cx - sh.shape[1] * scale / 2, cy + self.th * scale / 2 - 50 * scale, alpha * 0.9, scale)
        blend(canvas, s, cx - s.shape[1] * scale / 2, cy - s.shape[0] * scale / 2, alpha, scale)


@dataclass
class Phone:
    capture: str
    width: int = 360

    def __post_init__(self):
        self.h = int(self.width * 2.06)
        b = int(self.width * 0.035)
        self.b = b
        self.sw, self.sh = self.width - 2 * b, self.h - 2 * b
        r = int(self.width * 0.15)
        im = Image.new("RGBA", (self.width, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, self.width - 1, self.h - 1), r, fill=(14, 15, 19, 255), outline=(110, 116, 130, 255), width=3)
        self.body = rgba(im)
        m = Image.new("L", (self.sw, self.sh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, self.sw - 1, self.sh - 1), r - b, fill=255)
        self.mask = np.asarray(m).astype(np.float32)[..., None] / 255
        isl = Image.new("RGBA", (self.width, self.h), (0, 0, 0, 0))
        iw = self.width * 0.30
        ImageDraw.Draw(isl).rounded_rectangle((self.width / 2 - iw / 2, b + self.width * 0.03, self.width / 2 + iw / 2,
                                               b + self.width * 0.03 + self.width * 0.085), 40, fill=(0, 0, 0, 255))
        self.island = rgba(isl)
        self.shadow = _shadow(int(self.width * 0.8), int(self.h * 0.9), 34, 150)

    def sprite(self, scroll: float) -> np.ndarray:
        cap = _cap(self.capture)
        cw = cap.shape[1]
        vh = int(cw * self.sh / self.sw)
        maxs = max(cap.shape[0] - vh, 0)
        y = int(min(max(scroll, 0), 1) * maxs)
        view = cap[y:y + vh]
        if view.shape[0] < vh:
            view = np.vstack([view, np.full((vh - view.shape[0], cw, 3), view[-1:].mean(axis=(0, 1)), np.uint8)])
        view = cv2.resize(view, (self.sw, self.sh), interpolation=cv2.INTER_AREA).astype(np.float32)
        spr = self.body.copy()
        roi = spr[self.b:self.b + self.sh, self.b:self.b + self.sw].astype(np.float32)
        roi[..., :3] = roi[..., :3] * (1 - self.mask) + view * self.mask
        spr[self.b:self.b + self.sh, self.b:self.b + self.sw] = roi.astype(np.uint8)
        a = self.island[..., 3:4].astype(np.float32) / 255
        spr[..., :3] = (spr[..., :3] * (1 - a) + self.island[..., :3] * a).astype(np.uint8)
        return spr

    def draw(self, canvas, cx, cy, scroll, scale=1.0, alpha=1.0):
        sh = self.shadow
        blend(canvas, sh, cx - sh.shape[1] * scale / 2 + 26 * scale, cy - sh.shape[0] * scale / 2 + 40 * scale, alpha * .85, scale)
        s = self.sprite(scroll)
        blend(canvas, s, cx - self.width * scale / 2, cy - self.h * scale / 2, alpha, scale)


def perspective(spr: np.ndarray, tilt: float) -> np.ndarray:
    """Rotation 3D simulée autour de l'axe vertical (tilt > 0 : bord droit qui s'éloigne)."""
    h, w = spr.shape[:2]
    k = abs(tilt) * 0.16 * h
    sx = abs(tilt) * 0.06 * w
    if tilt > 0:
        dst = np.float32([[0, 0], [w - sx, k], [w - sx, h - k], [0, h]])
    else:
        dst = np.float32([[sx, k], [w, 0], [w, h], [sx, h - k]])
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    Mx = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(spr, Mx, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


# --- fonds ----------------------------------------------------------------------------------------------
@lru_cache(maxsize=8)
def background(kind: str) -> np.ndarray:
    if kind == "dark":
        im = art.deep_bg(W, H, 0.62, 0.30, 0.50)
    elif kind == "blue":
        im = art.blue_bg(W, H)
    else:
        im = art.light_bg(W, H)
        art.glow(im, (W * 0.35, H * 0.25, W * 1.1, H * 0.7), color=(170, 205, 255), strength=120, blur=180)
    return np.asarray(im.convert("RGB")).copy()


@lru_cache(maxsize=4)
def logo_np(width: int) -> np.ndarray:
    return rgba(art.logo_titanium(width))


@lru_cache(maxsize=4)
def flat_logo_np(size: int, white: bool) -> np.ndarray:
    return rgba(art.flat_logo(size, B.WHITE if white else B.INK))


@lru_cache(maxsize=4)
def orb_np(d: int) -> np.ndarray:
    return rgba(B.orb(d))


def light_sweep(canvas, logo: np.ndarray, x, y, p):
    """Reflet lumineux qui balaie le logo titane (masqué par sa propre forme)."""
    h, w = logo.shape[:2]
    xs = np.arange(w, dtype=np.float32)[None, :]
    ys = np.arange(h, dtype=np.float32)[:, None]
    c = -0.3 * w + p * 1.6 * w
    band = np.exp(-(((xs + ys * 0.45) - c) / (w * 0.06)) ** 2)
    a = (logo[..., 3].astype(np.float32) / 255) * band * 0.85
    spr = np.dstack([np.full((h, w, 3), 255, np.uint8), (a * 255).astype(np.uint8)])
    blend(canvas, spr, x, y)


# --- montage --------------------------------------------------------------------------------------------
@dataclass
class Scene:
    dur: float
    draw: Callable[[np.ndarray, float], np.ndarray | None]   # (canvas, t local) -> canvas
    bg: str = "dark"
    fade_in: float = 0.28


@dataclass
class Film:
    scenes: list[Scene]
    cover_hold: float = 0.35
    total: float = field(init=False, default=0)

    def frame(self, t: float) -> np.ndarray:
        acc = 0.0
        for i, sc in enumerate(self.scenes):
            if t < acc + sc.dur or i == len(self.scenes) - 1:
                lt = t - acc
                cur = sc.draw(background(sc.bg).copy(), lt)
                if i > 0 and lt < sc.fade_in:
                    prev = self.scenes[i - 1]
                    pf = prev.draw(background(prev.bg).copy(), prev.dur + lt)
                    k = ease_io(lt / sc.fade_in)
                    cur = cv2.addWeighted(cur, k, pf, 1 - k, 0)
                return cur
            acc += sc.dur
        raise RuntimeError

    def render(self, out: Path) -> Path:
        out.parent.mkdir(parents=True, exist_ok=True)
        total = sum(s.dur for s in self.scenes)
        cuts, acc = [], 0.0
        for s in self.scenes[:-1]:
            acc += s.dur
            cuts.append(acc)
        wav = out.with_suffix(".wav")
        _audio(wav, total, cuts)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
               "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = int(total * FPS)
        cover = None
        for i in range(n):
            t = i / FPS
            f = self.frame(t)
            if i == 0:
                cover = f
            proc.stdin.write(f.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg a échoué")
        wav.unlink(missing_ok=True)
        Image.fromarray(cover).save(out.with_name(out.stem + "-couverture.jpg"), quality=94)
        return out

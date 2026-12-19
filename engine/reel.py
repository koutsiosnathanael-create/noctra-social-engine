"""Reels dynamiques 1080×1920 : typographie animée, sphère en mouvement, barre de progression,
nappe sonore originale générée par le code (aucune musique sous droits). Gratuit (ffmpeg)."""
from __future__ import annotations

import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import brand as B

W, H, FPS = 1080, 1920, 30
M = 90


def ease(t):          # easeOutCubic
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return 3 * t * t - 2 * t * t * t


class Sprite:
    def __init__(self, img: Image.Image, x: int, y: int):
        bb = img.getbbox() or (0, 0, 1, 1)
        crop = img.crop(bb)
        a = np.asarray(crop, np.float32)
        self.rgb, self.a = a[..., :3], a[..., 3:] / 255.0
        self.x, self.y = x + bb[0], y + bb[1]

    def draw(self, frame: np.ndarray, alpha: float, dy: float = 0.0, reveal: float = 1.0):
        if alpha <= 0.01 or reveal <= 0.0:
            return
        y0, x0 = int(self.y + dy), int(self.x)
        h, w = self.a.shape[:2]
        w = max(1, int(w * min(reveal, 1.0)))
        fh, fw = frame.shape[:2]
        ys, ye, xs, xe = max(y0, 0), min(y0 + h, fh), max(x0, 0), min(x0 + w, fw)
        if ye <= ys or xe <= xs:
            return
        a = self.a[ys - y0:ye - y0, xs - x0:xe - x0] * alpha
        reg = frame[ys:ye, xs:xe]
        reg[:] = reg * (1 - a) + self.rgb[ys - y0:ye - y0, xs - x0:xe - x0] * a

    def at(self, x, y):
        self.x, self.y = x, y
        return self


def _text_lines(text, size, weight, color, max_w, max_h, minimum, lh, track, accent=None):
    """Une image RGBA par ligne (pour une apparition ligne par ligne)."""
    f, lines, sz = B.fit(text, max_w, max_h, size, minimum, weight, lh, track)
    out = []
    for ln in lines:
        im = Image.new("RGBA", (W, int(sz * 1.5)), (0, 0, 0, 0))
        B.block(ImageDraw.Draw(im), (0, 0), ln, W, sz * 2, sz, sz, color, weight, lh, track, accent)
        out.append(im)
    return out, int(sz * lh)


def _scene_sprites(kind, data):
    """Construit les éléments d'une scène : liste de (sprite, délai d'apparition)."""
    els = []
    if kind == "hook":
        chip = Image.new("RGBA", (W, 80), (0, 0, 0, 0))
        B.chip(ImageDraw.Draw(chip), 0, 0, data["kicker"], size=26)
        els.append((Sprite(chip, M, 700), 0.0))
        lines, step = _text_lines(data["title"], 118, 700, B.WHITE, W - 2 * M, 640, 70, 1.03, -0.025, data.get("accent"))
        for i, im in enumerate(lines):
            els.append((Sprite(im, M, 800 + i * step), 0.12 + i * 0.09))
    elif kind == "point":
        num = Image.new("RGBA", (400, 60), (0, 0, 0, 0))
        dd = ImageDraw.Draw(num)
        dd.text((0, 0), f"{data['n']:02d}", font=B.font(34, 700), fill=B.BLUE2)
        dd.line((66, 22, 160, 22), fill=B.BLUE, width=3)
        els.append((Sprite(num, M, 700), 0.0))
        lines, step = _text_lines(data["title"], 92, 700, B.WHITE, W - 2 * M, 420, 56, 1.05, -0.025)
        y = 780
        for i, im in enumerate(lines):
            els.append((Sprite(im, M, y + i * step), 0.08 + i * 0.08))
        y += len(lines) * step + 60
        f, blines, bs = B.fit(data["text"], W - 2 * M - 100, 560, 46, 32, 500, 1.42, -0.01)
        card = Image.new("RGBA", (W, int(len(blines) * bs * 1.42) + 110), (0, 0, 0, 0))
        B.glass_card(card, (M, 0, W - M, card.height - 2), 36, True)
        B.block(ImageDraw.Draw(card), (M + 50, 50), data["text"], W - 2 * M - 100, 560, 46, 32, (180, 190, 208), 500, 1.42, -0.01)
        els.append((Sprite(card, 0, y), 0.35))
    elif kind in ("before", "after"):
        from .demo import phone_after, phone_before, LABEL
        chip = Image.new("RGBA", (W, 80), (0, 0, 0, 0))
        B.chip(ImageDraw.Draw(chip), 0, 0, ("Après · " if kind == "after" else "Avant · ") + LABEL, size=26)
        els.append((Sprite(chip, M, 300), 0.0))
        if kind == "after":     # l'« avant » reste dessous pendant le balayage
            pb = phone_before(620, 1260)
            under = Sprite(pb, int((W - pb.width) / 2), 420)
            under.static = True
            els.append((under, 0.0))
        ph = phone_after(data["trade"], data["business"], data["sector"], 620, 1260) if kind == "after" else phone_before(620, 1260)
        sp = Sprite(ph, int((W - ph.width) / 2), 420)
        sp.reveal = kind == "after"
        els.append((sp, 0.0 if kind == "after" else 0.1))
    elif kind == "cta":
        lines, step = _text_lines("Votre futur site, avant même de vous engager.", 104, 700, B.WHITE, W - 2 * M, 520, 64,
                                  1.04, -0.025, "futur site,")
        for i, im in enumerate(lines):
            els.append((Sprite(im, M, 930 + i * step), 0.1 + i * 0.09))
        y = 930 + len(lines) * step + 40
        sub = Image.new("RGBA", (W, 160), (0, 0, 0, 0))
        B.block(ImageDraw.Draw(sub), (0, 0), "Maquette personnalisée, gratuite et sans engagement.", W - 2 * M, 150, 40, 30,
                (170, 180, 198), 500, 1.4, -0.01)
        els.append((Sprite(sub, M, y), 0.45))
        p = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
        B.pill(ImageDraw.Draw(p), 0, 0, "Lien dans la bio", 40)
        els.append((Sprite(p, M, y + 170), 0.7))
    return els


ORB_PATH = {"hook": (W - 210, 430, 380), "point": (W - 150, 420, 200), "cta": (W / 2, 560, 380), "demo": (W - 120, 300, 150)}


def _audio(path: Path, seconds: float, cuts: list[float]):
    """DÉSACTIVÉ DÉFINITIVEMENT (19/12/2026) : cette nappe synthétique ajoutait un « souffle » aux transitions
    (bruits de respiration). Toute bande-son vient désormais de la bibliothèque licenciée (engine/studio/audio.py)."""
    raise RuntimeError("Ancien générateur audio désactivé : utiliser engine.studio (bibliothèque musicale licenciée).")


def _audio_retired(path: Path, seconds: float, cuts: list[float]):
    """Ancienne implémentation conservée pour mémoire, jamais appelée."""
    sr = 44100
    t = np.arange(int(seconds * sr)) / sr
    env = np.clip(t / 1.5, 0, 1) * np.clip((seconds - t) / 1.5, 0, 1)
    sig = np.zeros_like(t)
    for f, a in ((110, .30), (164.8, .22), (220, .18), (277.2, .12), (329.6, .08)):
        sig += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.11 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t + f))
    rng = np.random.default_rng(3)
    noise = np.convolve(rng.normal(0, 1, len(t)), np.ones(60) / 60, "same")
    for c in cuts:
        w = np.exp(-((t - c) / 0.18) ** 2)
        sig += noise * w * 0.9
    sig = sig * env
    sig = sig / (np.abs(sig).max() + 1e-9) * 0.22          # niveau discret
    data = (np.stack([sig, sig], 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(data.tobytes())


def scenes_for(post):
    if getattr(post, "demo", None):
        dm = post.demo
        info = {"trade": post.sector or "menuiserie", "business": dm["business"], "sector": dm["sector"]}
        return [("hook", {"title": post.title, "kicker": "Concept · entreprise fictive", "accent": dm["sector"]}, 2.4),
                ("before", info, 2.4), ("after", info, 3.2),
                ("point", {"n": 1, "title": "La proposition", "text": " · ".join(dm["after"])}, 3.0),
                ("cta", {}, 3.0)]
    sc = [("hook", {"title": post.title, "kicker": "Conseil NOCTRA" if post.theme != "maquette" else "Maquette gratuite",
                    "accent": getattr(post, "accent", None)}, 2.6)]
    pts = post.slides or [("Le constat", post.body), ("Le conseil", post.tip)]
    for i, (t, txt) in enumerate(pts[:4], 1):
        sc.append(("point", {"n": i, "title": t, "text": txt}, 3.0))
    sc.append(("cta", {}, 3.2))
    return sc


def render_reel(post, out_dir: Path, scenes=None) -> Path:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg introuvable")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = scenes or scenes_for(post)
    total = sum(s[2] for s in scenes)
    n_frames = int(total * FPS)
    bg = np.asarray(B.night_bg(W, H, 0.8, 0.2, 0.6).convert("RGB"), np.float32)
    built = [(_scene_sprites(k, d), k, dur) for k, d, dur in scenes]
    starts = np.cumsum([0] + [s[2] for s in scenes])
    wav = out_dir / "audio.wav"
    _audio(wav, total, list(starts[1:-1]))
    out = out_dir / "video.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    head = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
    B.wordmark(ImageDraw.Draw(head), M, 0, 44, B.WHITE)
    head_s = Sprite(head, 0, 130)
    cover_frame = None
    orb_cache = {}
    import zlib
    if zlib.crc32(post.key.encode()) % 2:      # deux mises en scène d'ouverture en alternance
        ORB = dict(ORB_PATH, hook=(W * 0.72, H + 200, 780))
    else:
        ORB = ORB_PATH
    for fi in range(n_frames):
        t = fi / FPS
        si = int(np.searchsorted(starts, t, side="right") - 1)
        si = min(si, len(built) - 1)
        lt = t - starts[si]
        els, kind, dur = built[si]
        frame = bg.copy()
        # sphère : glisse d'une scène à l'autre, respire légèrement
        cur = ORB.get(kind, ORB["demo"])
        prev = ORB.get(built[si - 1][1], ORB["demo"]) if si > 0 else cur
        k = ease_io(lt / 0.8)
        ox, oy, od = [p + (c - p) * k for p, c in zip(prev, cur)]
        oy += 14 * math.sin(t * 1.3)
        od = int(od) // 6 * 6                      # tailles arrondies : sprites mis en cache
        if od not in orb_cache:
            o = B.orb(od)
            orb_cache[od] = (Sprite(o, 0, 0), o.width, o.height)
        sp_o, ow, oh = orb_cache[od]
        sp_o.at(int(ox - ow / 2), int(oy - oh / 2)).draw(frame, 1.0)
        head_s.draw(frame, 1.0)
        # éléments : entrée (montée + fondu), sortie (fondu) sur les 0,3 dernières secondes
        out_a = 1 - ease((lt - (dur - 0.3)) / 0.3) if si < len(built) - 1 else 1.0
        for sp, delay in els:
            if getattr(sp, "static", False):
                sp.draw(frame, out_a)
                continue
            if getattr(sp, "reveal", False):      # balayage avant → après
                sp.draw(frame, out_a, 0, ease_io((lt - delay) / 1.0))
                continue
            p = ease((lt - delay) / 0.55)
            sp.draw(frame, p * out_a, (1 - p) * 60)
        # barre de progression segmentée
        img = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        seg_w = (W - 2 * M - (len(built) - 1) * 10) / len(built)
        for j in range(len(built)):
            x0 = M + j * (seg_w + 10)
            d.rounded_rectangle((x0, 70, x0 + seg_w, 76), 3, fill=(50, 58, 78))
            fill = 1.0 if j < si else (lt / dur if j == si else 0)
            if fill > 0:
                d.rounded_rectangle((x0, 70, x0 + seg_w * fill, 76), 3, fill=B.BLUE)
        f = B.font(28, 500)
        d.text((M, H - 150), "agencenoctra.com", font=f, fill=(130, 142, 162))
        if si == 0 and abs(lt - 1.6) < 1 / FPS:
            cover_frame = img.copy()
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg a échoué")
    (cover_frame or img).save(out_dir / "cover.jpg", "JPEG", quality=92)
    wav.unlink(missing_ok=True)
    return out

"""Contrôle qualité avant publication : un contenu qui échoue n'est jamais publié."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from . import brand as render
from .topic_factory import BANNED


def _lum(rgb):
    c = [x / 255 for x in rgb]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_brand(cfg) -> list[str]:
    from . import brand as Bd
    pairs = [("blanc / noir", Bd.WHITE, Bd.NIGHT), ("texte secondaire / noir", (170, 180, 198), Bd.NIGHT),
             ("texte secondaire / carte", (170, 180, 198), Bd.GLASS), ("encre / brume", Bd.INK, Bd.MIST),
             ("ardoise / blanc", Bd.SLATE, Bd.WHITE), ("blanc / bouton bleu", Bd.WHITE, Bd.BLUE)]
    return [f"contraste insuffisant {n} ({contrast(a, b):.1f})" for n, a, b in pairs if contrast(a, b) < 4.5]


def check_image(path: Path, expected=(1080, 1350)) -> list[str]:
    p = []
    if not path.exists():
        return [f"{path.name} : fichier manquant"]
    if path.stat().st_size > 8 * 1024 * 1024:
        p.append(f"{path.name} : plus de 8 Mo (limite Instagram)")
    im = Image.open(path).convert("RGB")
    if im.size != expected:
        p.append(f"{path.name} : taille {im.size} au lieu de {expected}")
    a = np.asarray(im.resize((270, int(270 * im.size[1] / im.size[0]))), dtype=np.float32)
    if a.std() < 6:
        p.append(f"{path.name} : image vide ou unie")
    # Texte collé au bord : beaucoup de transitions nettes (traits de lettres) dans la bande extérieure.
    # Les dégradés et la sphère (bords doux, volontairement coupés) ne déclenchent pas ce contrôle.
    g = np.asarray(im.convert("L"), dtype=np.float32)
    gx, gy = np.abs(np.diff(g, axis=1)), np.abs(np.diff(g, axis=0))
    b = 28
    sharp = sum(int((x > 70).sum()) for x in (gx[:b], gx[-b:], gx[:, :b], gx[:, -b:], gy[:b], gy[-b:], gy[:, :b], gy[:, -b:]))
    if sharp > 0.004 * 2 * b * (im.size[0] + im.size[1]):
        p.append(f"{path.name} : texte collé au bord (marges de sécurité)")
    return p


def check_video(path: Path) -> list[str]:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                              "format=duration,size:stream=codec_name,width,height,codec_type", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=60).stdout
        info = json.loads(out)
    except Exception as e:  # noqa: BLE001
        return [f"vidéo illisible : {e}"]
    p = []
    dur = float(info["format"]["duration"])
    if not 3 <= dur <= 90:
        p.append(f"durée {dur:.1f} s hors limites des Reels (3 à 90 s)")
    if int(info["format"]["size"]) > 100 * 1024 * 1024:
        p.append("vidéo de plus de 100 Mo")
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if not v or v[0]["codec_name"] != "h264" or (v[0]["width"], v[0]["height"]) != (1080, 1920):
        p.append("vidéo : H.264 1080×1920 attendu")
    if not a or a[0]["codec_name"] != "aac":
        p.append("vidéo : piste audio AAC attendue")
    return p


def check_captions(caps: dict, is_demo: bool) -> list[str]:
    p = []
    limits = {"instagram": 2200}
    for plat, text in caps.items():
        tags = re.findall(r"#\w+", text)
        if len(tags) > 30:
            p.append(f"{plat} : plus de 30 hashtags (refusé par Instagram)")
        if len(text) > limits[plat]:
            p.append(f"{plat} : légende trop longue")
        if re.search(r"\{|\}|\bNone\b|TODO", text):
            p.append(f"{plat} : texte incomplet")
        if BANNED.search(re.sub(r"https?://\S+", "", text).replace("#", "")):
            p.append(f"{plat} : mot interdit")
        if "agencenoctra.com" not in text and "lien dans la bio" not in text.lower():
            p.append(f"{plat} : renvoi vers le site absent")
        if is_demo and "fictive" not in text:
            p.append(f"{plat} : mention « entreprise fictive » absente")
    return p


def run(job: dict, cfg: dict, root: Path) -> list[str]:
    problems = check_brand(cfg)
    problems += [f"texte trop long pour sa zone : « {t}… »" for t in render.OVERFLOWS]
    if job["format"] == "reel":
        problems += check_video(root / job["video"])
        problems += check_image(root / job["cover"], (1080, 1920))
    else:
        if len(job["images"]) > 10:
            problems.append("carrousel de plus de 10 images")
        for img in job["images"]:
            problems += check_image(root / img)
    demo_like = job["format"] == "demo" or str(job.get("key", "")).startswith("demo-")
    problems += check_captions({"instagram": job["caption"]}, demo_like)
    return problems

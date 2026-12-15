"""Contrôle avant envoi (règles permanentes NOCTRA) : légende, hashtags, appel à l'action, zéro prix, visuels.

Utilisé : à la programmation, avant toute nouvelle tentative de la garde, juste avant l'envoi à Buffer
(dernier verrou, légende) et chaque jour en audit des publications à venir. Une seule anomalie = blocage.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .guard import commercial_amounts

ROOT = Path(__file__).resolve().parent.parent
CAPTION_MAX = 2200
IMG_MAX = 8 * 1024 * 1024
REEL_MAX = 100 * 1024 * 1024


def hashtags(caption: str) -> list[str]:
    return [w.strip(".,;:!?") for w in (caption or "").split() if w.startswith("#") and len(w) > 1]


def caption_problems(caption: str) -> list[str]:
    """Règles de légende : zéro prix, 3 à 5 hashtags uniques, maquette offerte + agencenoctra.com, longueur."""
    c = caption or ""
    probs = [f"prix interdit : {p}" for p in commercial_amounts(c)]
    tags = hashtags(c)
    if not 3 <= len(tags) <= 5:
        probs.append(f"{len(tags)} hashtags (3 à 5 attendus)")
    if len({t.lower() for t in tags}) != len(tags):
        probs.append("hashtag en double")
    low = c.lower()
    if "agencenoctra.com" not in low:
        probs.append("lien agencenoctra.com absent")
    if "maquette" not in low or not any(w in low for w in ("offerte", "gratuite")):
        probs.append("maquette offerte absente")
    if "sans engagement" not in low:
        probs.append("mention « sans engagement » absente")
    if len(c) > CAPTION_MAX:
        probs.append(f"légende trop longue ({len(c)} > {CAPTION_MAX})")
    if len(c.split("\n", 1)[0].strip()) < 20:
        probs.append("première ligne trop courte (référencement)")
    return probs


def _image_problems(path: Path, ratios=(0.79, 1.92)) -> list[str]:
    from PIL import Image
    if not path.exists():
        return [f"visuel manquant : {path.name}"]
    if path.stat().st_size > IMG_MAX:
        return [f"{path.name} trop lourd"]
    try:
        with Image.open(path) as im:
            w, h, fmt = im.width, im.height, im.format
    except Exception:  # noqa: BLE001
        return [f"{path.name} illisible"]
    probs = []
    if fmt not in ("JPEG", "PNG"):
        probs.append(f"{path.name} : format {fmt}")
    if w < 1080:
        probs.append(f"{path.name} : {w} px de large (1080 minimum)")
    if not ratios[0] <= w / h <= ratios[1]:
        probs.append(f"{path.name} : proportions {w}×{h} refusées par Instagram")
    return probs


def _video_problems(path: Path) -> list[str]:
    if not path.exists():
        return [f"vidéo manquante : {path.name}"]
    if path.stat().st_size > REEL_MAX:
        return [f"{path.name} trop lourde"]
    if not shutil.which("ffprobe"):
        return []                       # contrôle fin impossible ici : la taille et la présence sont vérifiées
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height:format=duration",
                              "-of", "json", str(path)], capture_output=True, text=True, timeout=60).stdout
        info = json.loads(out)
    except Exception:  # noqa: BLE001
        return [f"{path.name} illisible"]
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    dur = float((info.get("format") or {}).get("duration") or 0)
    probs = []
    if not v:
        return [f"{path.name} : pas de piste vidéo"]
    if v.get("codec_name") != "h264":
        probs.append(f"{path.name} : codec {v.get('codec_name')}")
    if v.get("width", 0) < 720 or abs(v["width"] / max(v.get("height", 1), 1) - 9 / 16) > 0.02:
        probs.append(f"{path.name} : {v.get('width')}×{v.get('height')} (9:16 attendu)")
    if not 3 <= dur <= 90:
        probs.append(f"{path.name} : durée {dur:.1f} s (3 à 90 s)")
    return probs


def post_problems(item: dict, others: list[dict] | None = None) -> list[str]:
    """Contrôle complet d'une publication du manifeste (légende + visuels + doublons)."""
    probs = caption_problems(item.get("caption", ""))
    if item.get("format") == "reel":
        probs += _video_problems(ROOT / item.get("video", ""))
        if item.get("cover"):
            probs += _image_problems(ROOT / item["cover"], ratios=(0.55, 0.58))
    else:
        imgs = item.get("images") or []
        if not 1 <= len(imgs) <= 10:
            probs.append(f"{len(imgs)} visuels (1 à 10 attendus)")
        for p in imgs:
            probs += _image_problems(ROOT / p)
    for o in others or []:
        if o.get("id") == item.get("id"):
            continue
        if o.get("caption", "").strip()[:80] == item.get("caption", "").strip()[:80]:
            probs.append(f"légende identique à {o.get('id')}")
        if item.get("format") == "reel" and o.get("video") and o.get("video") == item.get("video"):
            probs.append(f"vidéo identique à {o.get('id')}")
        if item.get("images") and o.get("images") and o["images"] == item["images"]:
            probs.append(f"visuels identiques à {o.get('id')}")
    return probs

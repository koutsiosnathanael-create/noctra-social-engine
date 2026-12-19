"""Mémoire anti-répétition permanente du Studio V6 (data/studio/memory.json).

Chaque film mémorise : images clés (empreintes perceptuelles), site présenté, secteur, musique, accroche,
structure narrative, transitions et couleurs dominantes. Un nouveau film doit apporter une différence
artistique significative : la comparaison porte sur la ressemblance VISUELLE, pas seulement sur le texte.
"""
from __future__ import annotations

import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEM = ROOT / "data" / "studio" / "memory.json"

# seuils : au-delà, le contenu est jugé trop proche d'un contenu récent
MAX_HOOK_SIMILARITY = 0.6
MIN_PHASH_DISTANCE = 18          # distance moyenne minimale entre images clés homologues (sur 64 bits)
MIN_PALETTE_DISTANCE = 60.0      # distance moyenne minimale entre couleurs dominantes (RGB)
SAME_MUSIC_WINDOW = 6            # un morceau ne revient pas avant 6 contenus
SAME_STRUCTURE_WINDOW = 4


def load() -> dict:
    if MEM.exists():
        return json.loads(MEM.read_text(encoding="utf-8"))
    return {"films": []}


def save(m: dict):
    MEM.parent.mkdir(parents=True, exist_ok=True)
    MEM.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def fingerprint(fid: str, film: dict, keyframes: Path) -> dict:
    import imagehash
    from PIL import Image
    frames = sorted(keyframes.glob("*.jpg"))
    hashes = [str(imagehash.phash(Image.open(f).convert("RGB"), hash_size=8)) for f in frames]
    # couleurs dominantes sur l'ensemble des images clés
    acc = Image.new("RGB", (60 * len(frames), 100))
    for i, f in enumerate(frames):
        acc.paste(Image.open(f).convert("RGB").resize((60, 100)), (60 * i, 0))
    pal = acc.quantize(colors=5, method=Image.Quantize.MEDIANCUT).getpalette()[:15]
    colors = ["#%02X%02X%02X" % tuple(pal[i:i + 3]) for i in range(0, 15, 3)]
    return {"id": fid, "site": film["site"], "secteur": film["secteur"], "famille": film["famille"], "musique": film["musique"],
            "accroche": film["accroche"], "structure": film["structure"], "transitions": film["transitions"],
            "couleurs": colors, "phash": hashes}


def _hd(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _palette_distance(a: list[str], b: list[str]) -> float:
    # pour chaque couleur de a, la plus proche dans b
    d = []
    for x in a:
        rx = _rgb(x)
        d.append(min(sum((p - q) ** 2 for p, q in zip(rx, _rgb(y))) ** .5 for y in b))
    return sum(d) / len(d)


def compare(new: dict, old: dict) -> list[str]:
    issues = []
    if new["site"] == old["site"]:
        issues.append(f"même site que « {old['id']} »")
    if difflib.SequenceMatcher(None, new["accroche"].lower(), old["accroche"].lower()).ratio() > MAX_HOOK_SIMILARITY:
        issues.append(f"accroche trop proche de « {old['id']} »")
    if new["structure"] == old["structure"]:
        issues.append(f"structure narrative identique à « {old['id']} »")
    n = min(len(new["phash"]), len(old["phash"]))
    if n:
        dist = sum(_hd(new["phash"][i], old["phash"][i]) for i in range(n)) / n
        pal = _palette_distance(new["couleurs"], old["couleurs"])
        if dist < MIN_PHASH_DISTANCE and pal < MIN_PALETTE_DISTANCE:
            issues.append(f"visuellement trop proche de « {old['id']} » (images {dist:.0f}/64, couleurs {pal:.0f})")
    return issues


def check(new: dict, history: list[dict]) -> list[str]:
    issues = []
    others = [h for h in history if h["id"] != new["id"]]
    for h in others:
        issues += compare(new, h)
    recent = others[-SAME_MUSIC_WINDOW:]
    if any(h["musique"] == new["musique"] for h in recent):
        issues.append("musique déjà utilisée dans les contenus récents")
    if any(h["structure"] == new["structure"] for h in others[-SAME_STRUCTURE_WINDOW:]):
        issues.append("structure déjà utilisée récemment")
    return sorted(set(issues))


def record(entry: dict):
    m = load()
    m["films"] = [f for f in m["films"] if f["id"] != entry["id"]] + [entry]
    save(m)

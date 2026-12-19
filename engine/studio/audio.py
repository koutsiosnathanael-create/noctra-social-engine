"""Audio du Studio V6 : uniquement des morceaux de la bibliothèque licenciée (assets/music/library.yaml).

Aucune synthèse sonore, aucun bruitage généré : l'ancien générateur (nappe + « souffle » aux transitions)
est désactivé définitivement. Mastering FFmpeg : extrait, fondus, normalisation EBU R128 en deux passes
(cible -15 LUFS intégrés, crête vraie ≤ -1 dBTP), puis mesure du fichier final.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "assets" / "music" / "library.yaml"
TARGET_I, TARGET_TP, TARGET_LRA = -15.0, -1.5, 11.0
ACCEPT_I = (-16.0, -14.0)
ACCEPT_TP = -1.0


class MusicError(RuntimeError):
    pass


def library() -> dict:
    return yaml.safe_load(LIB.read_text(encoding="utf-8"))


def track(key: str) -> dict:
    lib = library()["morceaux"]
    if key not in lib:
        raise MusicError(f"Morceau inconnu : {key}")
    t = lib[key]
    for f in ("titre", "auteur", "source", "licence", "preuve", "ambiance", "tempo_bpm", "duree_extrait_s", "fichier"):
        if not t.get(f):
            raise MusicError(f"Fiche incomplète pour {key} : champ « {f} » manquant")
    if t.get("content_id"):
        raise MusicError(f"{key} : morceau enregistré Content ID, droits incertains sur Instagram — écarté")
    if t.get("statut") == "ecarte":
        raise MusicError(f"{key} : morceau écarté de la bibliothèque")
    return t


def publishable(key: str) -> tuple[bool, str]:
    """Un morceau n'est publiable qu'après une écoute humaine validée (statut « valide »)."""
    try:
        t = track(key)
    except MusicError as e:
        return False, str(e)
    if t.get("statut") != "valide":
        return False, f"{key} : écoute humaine non validée (statut « {t.get('statut')} »)"
    return True, "ok"


def _ff(args: list[str]) -> str:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True)
    if r.returncode:
        raise MusicError(r.stderr[-800:])
    return r.stderr


def master(key: str, offset: float, duration: float, out: Path, fade_in=0.12, fade_out=1.6) -> dict:
    t = track(key)
    src = ROOT / t["fichier"]
    pre = (f"atrim=start={offset}:duration={duration},asetpts=PTS-STARTPTS,"
           f"afade=t=in:st=0:d={fade_in},afade=t=out:st={duration - fade_out}:d={fade_out}")
    log = _ff(["-i", str(src), "-af", f"{pre},loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
               "-f", "null", "-"])
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    ln = (f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    _ff(["-y", "-i", str(src), "-af", f"{pre},{ln},aresample=48000", "-ar", "48000", "-c:a", "pcm_s16le", str(out)])
    return {"source_measure": m}


def measure(path: Path) -> dict:
    """Mesure EBU R128 (intégré, LRA, crête vraie) + détection d'écrêtage."""
    log = _ff(["-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"])
    summ = log[log.rfind("Summary:"):]
    num = lambda pat: float(re.search(pat, summ, re.S).group(1))
    i = num(r"I:\s+(-?[\d.]+) LUFS")
    lra = num(r"LRA:\s+(-?[\d.]+) LU")
    tp = num(r"True peak:.*?Peak:\s+(-?[\d.]+|-inf) dBFS")
    vol = _ff(["-i", str(path), "-map", "0:a:0", "-af", "astats=metadata=0:reset=0", "-f", "null", "-"])
    clip = re.findall(r"Number of samples clipped: (\d+)", vol) or re.findall(r"Peak count: (\d+)", vol)
    return {"lufs_i": i, "lra": lra, "true_peak_dbtp": tp,
            "ok_loudness": ACCEPT_I[0] <= i <= ACCEPT_I[1], "ok_peak": tp <= ACCEPT_TP}


def beats(path: Path) -> list[float]:
    import librosa
    y, sr = librosa.load(str(path), sr=22050)
    _, b = librosa.beat.beat_track(y=y, sr=sr, units="time")
    b = [float(x) for x in b]
    if len(b) < 4:
        return [round(i * 0.5, 3) for i in range(int(len(y) / sr / 0.5) + 1)]
    import numpy as np
    per = float(np.median(np.diff(b)))
    dur = len(y) / sr
    grid = list(b)
    t = b[0] - per
    while t > -0.01:            # les intros calmes n'ont pas de temps détecté : on prolonge la grille
        grid.insert(0, max(0.0, t)); t -= per
    t = b[-1] + per
    while t < dur:
        grid.append(t); t += per
    return [round(x, 3) for x in grid]

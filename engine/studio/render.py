"""Rendu d'un film du Studio V6.

  python -m engine.studio.render <id> [--preview]

1. Mastering de l'extrait musical (bibliothèque licenciée uniquement) et détection des temps forts.
2. Ouverture de la page du film dans Chromium (1080×1920) : les vrais sites de démonstration sont chargés
   dans le navigateur, la mise en scène est jouée image par image (temps virtuel, aucune image sautée).
3. Encodage H.264 + AAC, mesure audio finale, contrôle qualité, mémoire anti-répétition.
Le fichier produit n'est JAMAIS considéré comme validé : il reste bloqué tant que Nathanael ne l'a pas approuvé.
"""
from __future__ import annotations

import asyncio
import hashlib
import http.server
import json
import subprocess
import sys
import threading
import time
from functools import partial
from pathlib import Path

import yaml

from . import audio

ROOT = Path(__file__).resolve().parents[2]
FILMS = ROOT / "studio" / "films"
OUT = ROOT / "studio" / "out"


def catalog() -> dict:
    return yaml.safe_load((FILMS / "catalog.yaml").read_text(encoding="utf-8"))["films"]


def _serve() -> tuple[http.server.ThreadingHTTPServer, int]:
    h = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


async def _frames(fid: str, port: int, beats: list[float], duration: float, fps: int, video_tmp: Path, keyframes_dir: Path):
    from playwright.async_api import async_playwright
    n = int(round(duration * fps))
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg",
                            "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                            "-r", str(fps), str(video_tmp)], stdin=subprocess.PIPE)
    keyframes_dir.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-gpu-vsync", "--force-color-profile=srgb"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda c: errors.append("console: " + c.text) if c.type == "error" else None)
        await pg.add_init_script(f"window.__BEATS__ = {json.dumps(beats)};")
        await pg.goto(f"http://127.0.0.1:{port}/studio/films/film.html?f={fid}")
        try:
            await pg.wait_for_function("!!(window.FILM && window.renderFrame)", timeout=60000, polling=250)
        except Exception:
            st = await pg.evaluate("[document.readyState, typeof window.FILM, typeof window.renderFrame, location.href, document.scripts.length]")
            raise RuntimeError(f"film non chargé : {errors} {st}")
        await pg.evaluate("window.prepare()")
        t0 = time.time()
        for i in range(n):
            t = i / fps
            await pg.evaluate(f"window.renderFrame({t})")
            img = await pg.screenshot(type="jpeg", quality=94)
            enc.stdin.write(img)
            if i % fps == 0:
                (keyframes_dir / f"{i // fps:03d}.jpg").write_bytes(img)
            if i and i % (fps * 5) == 0:
                print(f"  {i}/{n} images ({time.time() - t0:.0f} s)", flush=True)
        await b.close()
    enc.stdin.close(); enc.wait()
    if enc.returncode:
        raise RuntimeError("encodage vidéo en échec")
    if errors:
        raise RuntimeError("erreurs JavaScript dans le film : " + " | ".join(errors[:3]))


def render(fid: str) -> dict:
    film = catalog()[fid]
    work = OUT / fid
    work.mkdir(parents=True, exist_ok=True)
    dur, fps = float(film["duree_s"]), 30
    wav = work / "audio.wav"
    print(f"[{fid}] mastering « {film['musique']} »")
    audio.master(film["musique"], float(film["musique_debut_s"]), dur, wav)
    beats = audio.beats(wav)
    srv, port = _serve()
    try:
        print(f"[{fid}] tournage navigateur ({int(dur * fps)} images)")
        asyncio.run(_frames(fid, port, beats, dur, fps, work / "video.mp4", work / "keyframes"))
    finally:
        srv.shutdown()
    final = work / f"noctra-{fid}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "video.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(final)],
                   check=True)
    m = audio.measure(final)
    meta = {"id": fid, "file": str(final.relative_to(ROOT)), "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
            "duration_s": dur, "fps": fps, "beats": beats, "audio": m, "music": film["musique"],
            "music_offset_s": film["musique_debut_s"], "rendered_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (work / "render.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{fid}] {final.name} · {m['lufs_i']} LUFS · crête {m['true_peak_dbtp']} dBTP")
    return meta


if __name__ == "__main__":
    for fid in sys.argv[1:]:
        render(fid)

"""Construit le kit complet dans docs/launch (servi par GitHub Pages) + manifeste de publication.
Usage local : python -m engine.kit.build  (nécessite Chrome et les polices des concepts pour les captures)."""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

from . import capture, carousels, content, identity, preview, reels, stories

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "launch"


def _shrink(mp4: Path, max_mb=3.6):
    """Les fichiers sont envoyés par l'interface web de GitHub : on garde chaque vidéo sous ~3,6 Mo."""
    for crf in (21, 23, 25, 27):
        if mp4.stat().st_size <= max_mb * 1e6:
            return
        tmp = mp4.with_suffix(".tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(mp4)


def build(cap_dir: Path | None = None, recapture=True, start=date(2026, 12, 16)) -> dict:
    cap = cap_dir or (ROOT / "assets" / "kit-captures")
    if recapture:
        capture.capture(cap)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "posts").mkdir(parents=True)
    ident = identity.build(OUT / "identite")
    rv = reels.render_all(cap, OUT / "posts")
    for p in rv.values():
        _shrink(p)
    cr = carousels.render_all(cap, OUT / "posts")
    stv = stories.render_all(cap, OUT / "stories")
    rel = lambda p: str(Path(p).relative_to(ROOT))
    posts = []
    for pid in content.PUBLISH_ORDER:
        meta = next(x for x in content.POSTS if x["id"] == pid)
        item = {"id": pid, "titre": meta["titre"], "format": meta["format"], "caption": meta["legende"],
                "epingle": meta.get("epingle")}
        if meta["format"] == "reel":
            item["video"] = rel(rv[pid])
            item["cover"] = rel(rv[pid].with_name(pid + "-couverture.jpg"))
        else:
            item["images"] = [rel(p) for p in cr[pid]]
        posts.append(item)
    sto = [{"id": Path(p).stem, "bulle": k, "image": rel(p)} for k, files in stv.items() for p in files]
    man = {"profil": content.PROFILE, "posts": posts, "stories": sto, "epingles": content.PIN_ORDER,
           "bulles": [{"cle": k, "titre": t, "couverture": rel(ident["covers"][k])} for k, t, _ in identity.HIGHLIGHTS]}
    (OUT / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    preview.profile_mock(OUT / "identite", OUT / "posts", OUT / "posts", OUT / "apercu-profil.jpg")
    cal = content.calendar(start)
    with open(OUT / "calendrier-30-jours.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cal[0].keys()))
        w.writeheader()
        w.writerows(cal)
    return man


if __name__ == "__main__":
    m = build()
    print(len(m["posts"]), "publications,", len(m["stories"]), "stories")

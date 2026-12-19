"""Stories quotidiennes (9:16) dérivées des contenus validés du Studio.

  python -m engine.studio.stories [film …]

Chaque Story reprend l'image propre du film (sans ses textes), le titre de sa couverture et la signature
« Maquette offerte, sans engagement · agencenoctra.com · lien en bio ». Aucun prix, aucun avis client.
Les zones réservées à l'interface Instagram (haut et bas) restent sans texte.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from .covers import DOCS, FORMATS, _clean_frames, _shots
from .render import OUT, catalog, _serve


def path(fid: str) -> Path:
    return DOCS / f"noctra-{fid}-story.jpg"


def build(order: list[str] | None = None) -> list[Path]:
    films = catalog()
    order = order or list(films)
    items = []
    for fid in order:
        f = films[fid]
        params = {"titre": f["couverture"]["titre"], "sous": f["couverture"]["sous"], "format": FORMATS[f["format"]],
                  "palette": f["palette"], "frame": f"/studio/out/{fid}/cover-frame.jpg", "layout": "story"}
        items.append((fid, params, path(fid)))
    srv, port = _serve()
    try:
        missing = [(fid, films[fid]["couverture"]["t"]) for fid in order if not (OUT / fid / "cover-frame.jpg").exists()]
        if missing:
            asyncio.run(_clean_frames(missing, port))
        asyncio.run(_shots(items, port))
    finally:
        srv.shutdown()
    return [o for _, _, o in items]


if __name__ == "__main__":
    for p in build(sys.argv[1:] or None):
        print(p)

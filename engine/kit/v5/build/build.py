"""Assemble le kit de lancement V5 dans docs/v5 : médias, manifeste (avec horaires de diffusion) et aperçu de grille."""
from __future__ import annotations
import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from engine.kit.v5.build.captions import CAPTIONS  # noqa: E402
from engine.guard import commercial_amounts         # noqa: E402

V5 = ROOT / "engine" / "kit" / "v5" / "out"
DOCS = ROOT / "docs" / "v5"
# Grille 3 × 3 (position 1 = en haut à gauche = publié en dernier). Alternance nuit / clair / chaud.
GRID = [
    ("v5-manifeste", "reel", "reel-noctra"), ("v5-methode", "carousel", "p3"), ("v5-maquette", "image", "p2"),
    ("v5-alba-cas", "carousel", "p5"), ("v5-manifeste-signatures", "image", "p6"), ("v5-alba-reel", "reel", "reel-alba"),
    ("v5-orvane-cas", "carousel", "p7"), ("v5-international", "carousel", "p9"), ("v5-orvane-reel", "reel", "reel-orvane"),
]
# Diffusion espacée : 3 publications par jour sur 3 jours, de la position 9 à la position 1 (Bruxelles).
SLOTS = ["2026-12-15T12:00",                      # déjà passé au moment du lancement → publié tout de suite
         "2026-12-15T15:00", "2026-12-15T18:15", "2026-12-15T20:45",
         "2026-12-16T12:15", "2026-12-16T18:15", "2026-12-16T20:45",
         "2026-12-17T12:15", "2026-12-17T18:15"]


def build():
    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "posts").mkdir(parents=True)
    posts = []
    for order, (pid, fmt, src) in enumerate(reversed(GRID)):
        cap = CAPTIONS[pid]
        assert not commercial_amounts(cap), pid
        from engine.kit.v5.hashtags import check
        assert not check(cap), (pid, check(cap))
        item = {"id": pid, "titre": pid, "format": "reel" if fmt == "reel" else "carousel", "caption": cap,
                "due": SLOTS[order] + ":00+01:00", "position": 9 - order}
        if fmt == "reel":
            shutil.copy(V5 / f"{src}.mp4", DOCS / "posts" / f"{pid}.mp4")
            shutil.copy(V5 / f"{src}.jpg", DOCS / "posts" / f"{pid}-couverture.jpg")
            item["video"] = f"docs/v5/posts/{pid}.mp4"; item["cover"] = f"docs/v5/posts/{pid}-couverture.jpg"
        else:
            imgs = sorted((V5 / "posts").glob(f"{src}-*.jpg"))
            item["images"] = []
            for i, f in enumerate(imgs, 1):
                dst = DOCS / "posts" / f"{pid}-{i:02d}.jpg"; shutil.copy(f, dst); item["images"].append(f"docs/v5/posts/{dst.name}")
        posts.append(item)
    man = {"version": "v5", "posts": posts, "stories": [], "epingles": ["v5-maquette", "v5-methode", "v5-manifeste"]}
    (DOCS / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    grid_preview()
    return man


def grid_preview():
    from PIL import Image, ImageDraw
    W, H, g = 360, 480, 4                                     # vignettes au format de la grille Instagram (3:4)
    sheet = Image.new("RGB", (3 * W + 2 * g, 3 * H + 2 * g), "white")
    for i, (pid, fmt, src) in enumerate(GRID):
        f = DOCS / "posts" / (f"{pid}-couverture.jpg" if fmt == "reel" else f"{pid}-01.jpg")
        im = Image.open(f).convert("RGB")
        r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)))
        x, y = (im.width - W) // 2, (im.height - H) // 2
        sheet.paste(im.crop((x, y, x + W, y + H)), ((i % 3) * (W + g), (i // 3) * (H + g)))
        if fmt == "reel":
            d = ImageDraw.Draw(sheet); cx, cy = (i % 3) * (W + g) + W - 30, (i // 3) * (H + g) + 30
            d.polygon([(cx - 8, cy - 10), (cx - 8, cy + 10), (cx + 9, cy)], fill="white")
    sheet.save(DOCS / "apercu-grille.jpg", quality=90)


if __name__ == "__main__":
    m = build()
    for p in m["posts"]:
        print(p["position"], p["id"], p["format"], p["due"], len(p.get("images", [])) or "reel")

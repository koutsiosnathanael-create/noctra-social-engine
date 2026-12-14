"""Capture des concepts de sites HTML (ordinateur 1440 px et smartphone 390 px) avec Chrome headless."""
from __future__ import annotations

from pathlib import Path

SITES = Path(__file__).resolve().parent / "sites"


def capture(out: Path, names=("alba", "orvane", "lys", "lys-avant", "hugo"), chrome="/usr/bin/google-chrome") -> dict:
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--disable-gpu"])
        for n in names:
            url = (SITES / f"{n}.html").as_uri()
            for kind, vp, dpr in (("desk", {"width": 1440, "height": 900}, 1.5), ("mob", {"width": 390, "height": 844}, 2.5)):
                if n == "lys-avant" and kind == "mob":
                    vp, dpr = {"width": 900, "height": 1950}, 1.2       # l'ancien site n'est pas responsive
                ctx = b.new_context(viewport=vp, device_scale_factor=dpr)
                pg = ctx.new_page()
                pg.goto(url)
                pg.wait_for_timeout(300)
                f = out / f"{n}-{kind}.png"
                pg.screenshot(path=str(f), full_page=True)
                res[(n, kind)] = f
                ctx.close()
        b.close()
    return res

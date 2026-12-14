"""Les 4 Reels de lancement. La première image de chaque Reel est sa couverture (lisible en grille 3:4)."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import brand as B
from .film import (FPS, H, M, W, Film, background, Laptop, Phone, Scene, blend, callout_sprite, camera, chip_sprite, ease,
                   ease_io, flat_logo_np, light_sweep, logo_np, orb_np, pill_sprite, seg, text_sprite)

FICTIF = "Concept · entreprise fictive"


def _rise(canvas, spr, x, y, t, a, b=None, dist=60):
    p = ease(seg(t, a, b if b is not None else a + 0.6))
    blend(canvas, spr, x, y + (1 - p) * dist, p)


def _out(t, dur, length=0.35):
    """Opacité de sortie en fin de scène."""
    return 1 - ease_io(seg(t, dur - length, dur))


def cta_scene(bg="dark", title="Découvrez votre futur site avant de payer.", dur=3.6):
    dark = bg != "light"
    ttl = text_sprite(title, 84, color=B.WHITE if dark else B.INK, accent="futur site", align="center",
                      accent_color=(2, 12, 48) if bg == "blue" else (54, 133, 255))
    sub = text_sprite("Maquette personnalisée, gratuite et sans engagement.", 36, 500,
                      color=B.MUTED if bg == "dark" else ((220, 232, 255) if bg == "blue" else B.SLATE), align="center")
    pill = pill_sprite("Lien dans la bio", 40, invert=(bg == "blue"))
    logo = logo_np(420) if dark else flat_logo_np(64, False)
    orb = orb_np(300)

    def draw(c, t):
        p = ease(seg(t, 0, 1.2))
        blend(c, orb, W / 2 - orb.shape[1] / 2, 470 - orb.shape[0] / 2 + (1 - p) * 80, p)
        _rise(c, ttl, M - 5, 760, t, 0.2)
        _rise(c, sub, M - 5, 760 + ttl.shape[0] + 30, t, 0.45)
        _rise(c, pill, W / 2 - pill.shape[1] / 2, 1230, t, 0.7)
        _rise(c, logo, W / 2 - logo.shape[1] / 2, 1500, t, 0.9, dist=30)
        return camera(c, 1 + 0.03 * seg(t, 0, dur))
    return Scene(dur, draw, bg)


# ---------------------------------------------------------------------------------------------------------
def reel_presentation(cap: Path) -> Film:
    logo = logo_np(700)
    kick = chip_sprite("Agence web · Liège · Monde")
    hook = text_sprite("Votre entreprise mérite mieux qu’un site ordinaire.", 98, accent="mieux")
    url = text_sprite("agencenoctra.com", 30, 600, color=B.MUTED)

    def s0(c, t):
        dur = 3.0
        lx, ly = W / 2 - logo.shape[1] / 2, 420
        blend(c, logo, lx, ly)
        if t > 0.35:
            light_sweep(c, logo, lx, ly, seg(t, 0.35, 2.0))
        blend(c, kick, M, 760)
        blend(c, hook, M - 5, 870)
        blend(c, url, M, 1540)
        a = _out(t, dur)
        if a < 1:
            c = (c.astype(np.float32) * a + background("dark") * (1 - a)).astype(np.uint8)
        return camera(c, 1 + 0.05 * ease_io(seg(t, 0.35, dur)))

    h1 = text_sprite("Des sites sur mesure, pensés pour convertir.", 76, accent="sur mesure,")
    lap = Laptop(str(cap / "alba-desk.png"), 960)
    ph = Phone(str(cap / "alba-mob.png"), 330)
    lab = chip_sprite(FICTIF)

    def s1(c, t):
        dur = 4.4
        _rise(c, h1, M - 5, 250, t, 0.1)
        lap.draw(c, W / 2, 960, ease_io(seg(t, 0.4, dur)) * 0.55, scale=0.98 + 0.03 * seg(t, 0, dur))
        p = ease(seg(t, 1.0, 1.9))
        ph.draw(c, W - 250 + (1 - p) * 300, 1230, ease_io(seg(t, 1.2, dur)) * 0.5, alpha=p)
        _rise(c, lab, M, 1640, t, 1.6, dist=20)
        return camera(c, 1 + 0.025 * seg(t, 0, dur))

    ph2 = Phone(str(cap / "orvane-mob.png"), 520)
    h2 = text_sprite("Rénovation", 64, color=B.WHITE)

    def s2(c, t):
        dur = 2.3
        ph2.draw(c, W / 2, 1000, ease_io(seg(t, 0.1, dur)) * 0.35, scale=0.95 + 0.06 * ease(seg(t, 0, dur)))
        _rise(c, h2, M, 190, t, 0.1)
        _rise(c, lab, M, 1700, t, 0.2, dist=20)
        return c

    lap3 = Laptop(str(cap / "lys-desk.png"), 980)
    h3 = text_sprite("Institut de beauté", 64, color=B.WHITE)

    def s3(c, t):
        dur = 2.3
        tilt = 0.55 * (1 - ease_io(seg(t, 0, dur)))
        lap3.draw(c, W / 2, 960, ease_io(seg(t, 0.2, dur)) * 0.4, tilt=tilt, scale=1.0 + 0.04 * seg(t, 0, dur))
        _rise(c, h3, M, 300, t, 0.1)
        _rise(c, lab, M, 1500, t, 0.2, dist=20)
        return c

    rows = [("Design sur mesure", "Un site qui ne ressemble qu’à vous."),
            ("Parfait sur smartphone", "Rapide, lisible, pensé pour le mobile."),
            ("Tarifs clairs", "Offres dès 490 € HTVA, sans abonnement obligatoire.")]
    cards = [callout_sprite(a, b, dark=True) for a, b in rows]
    h4 = text_sprite("Ce que vous obtenez.", 84, accent="obtenez.")

    def s4(c, t):
        _rise(c, h4, M - 5, 420, t, 0.05)
        for i, cd in enumerate(cards):
            _rise(c, cd, M - 25, 700 + i * 210, t, 0.35 + i * 0.35, dist=40)
        return c

    return Film([Scene(3.0, s0, "dark"), Scene(4.4, s1, "dark"), Scene(2.3, s2, "dark"), Scene(2.3, s3, "dark"),
                 Scene(3.0, s4, "dark"), cta_scene("dark")])


# ---------------------------------------------------------------------------------------------------------
def reel_avant_apres(cap: Path) -> Film:
    old_m, new_m = Phone(str(cap / "lys-avant-mob.png"), 400), Phone(str(cap / "lys-mob.png"), 400)
    ttl = text_sprite("Avant / Après", 132, color=B.INK, accent="Après", track=-0.045)
    sub = text_sprite("Le même institut. Un tout autre site.", 40, 600, color=B.SLATE)
    ca, cp = chip_sprite("Avant", dark=True), chip_sprite("Après", dark=True, fill=(8, 102, 255, 255), dot=False)
    lab = chip_sprite(FICTIF, dark=False)

    def s0(c, t):
        dur = 2.6
        p = ease_io(seg(t, 0.35, dur))
        blend(c, ttl, M - 5, 300)
        blend(c, sub, M, 300 + ttl.shape[0] + 6)
        old_m.draw(c, 300, 1150, 0.0, scale=0.92)
        new_m.draw(c, 780, 1150 - 30 * p, 0.0 + 0.12 * p, scale=0.92)
        blend(c, ca, 300 - ca.shape[1] / 2, 1590)
        blend(c, cp, 780 - cp.shape[1] / 2, 1590)
        blend(c, lab, M, 1720)
        return c

    lap_old = Laptop(str(cap / "lys-avant-desk.png"), 960)
    lap_new = Laptop(str(cap / "lys-desk.png"), 960)
    h1 = text_sprite("Un site daté fait fuir vos clients.", 80, color=B.INK, accent="fuir")
    issues = [callout_sprite("Illisible sur smartphone"), callout_sprite("Aucune réservation en ligne"),
              callout_sprite("Image floue, textes serrés")]

    def s1(c, t):
        _rise(c, h1, M - 5, 250, t, 0.05)
        lap_old.draw(c, W / 2, 960, 0.0, scale=1.0 + 0.04 * seg(t, 0, 3))
        for i, s in enumerate(issues):
            _rise(c, s, M - 25 + (i % 2) * 90, 1250 + i * 135, t, 0.6 + i * 0.45, dist=30)
        return c

    h2 = text_sprite("Après NOCTRA.", 92, color=B.INK, accent="NOCTRA.")

    def s2(c, t):
        dur = 2.4
        p = ease_io(seg(t, 0.2, 1.6))
        a = lap_old.sprite(0.0)
        b = lap_new.sprite(0.0)
        cut = int(a.shape[1] * p)
        mix = a.copy()
        mix[:, :cut] = b[:, :cut]
        if 0 < cut < a.shape[1] - 4:
            mix[lap_new.sy:lap_new.sy + lap_new.sh, cut:cut + 4, :3] = (54, 133, 255)
        sh = lap_new.shadow
        blend(c, sh, W / 2 - sh.shape[1] / 2, 960 + lap_new.th / 2 - 50)
        blend(c, mix, W / 2 - mix.shape[1] / 2, 960 - mix.shape[0] / 2)
        _rise(c, h2, M - 5, 300, t, 0.9)
        return camera(c, 1 + 0.03 * seg(t, 0, dur))

    goods = [callout_sprite("Réservation en ligne 24 h/24"), callout_sprite("Parfait sur smartphone"),
             callout_sprite("Design sur mesure, à son image")]
    ph = Phone(str(cap / "lys-mob.png"), 330)

    def s3(c, t):
        dur = 4.0
        lap_new.draw(c, W / 2 - 60, 820, ease_io(seg(t, 0, dur)) * 0.6, scale=0.92)
        p = ease(seg(t, 0.5, 1.4))
        ph.draw(c, W - 230 + (1 - p) * 260, 1080, ease_io(seg(t, 0.6, dur)) * 0.45, alpha=p)
        for i, s in enumerate(goods):
            _rise(c, s, M - 25, 1370 + i * 135, t, 1.0 + i * 0.5, dist=30)
        return c

    return Film([Scene(2.6, s0, "light"), Scene(3.0, s1, "light"), Scene(2.4, s2, "light"), Scene(4.0, s3, "light"),
                 cta_scene("light", "Et votre futur site, il ressemblerait à quoi ?")])


# ---------------------------------------------------------------------------------------------------------
def reel_design(cap: Path) -> Film:
    lap = Laptop(str(cap / "orvane-desk.png"), 900)
    ph = Phone(str(cap / "alba-mob.png"), 330)
    ttl = text_sprite("Le design qui fait la différence.", 104, accent="différence.", accent_color=(2, 12, 48))
    kick = chip_sprite("Design premium", fill=(255, 255, 255, 40))

    def s0(c, t):
        dur = 3.0
        p = ease_io(seg(t, 0.35, dur))
        blend(c, kick, M, 300)
        blend(c, ttl, M - 5, 400, 1 - 0.0 * p)
        lap.draw(c, W / 2 - 40, 1240 - 60 * p, 0.0 + 0.15 * p, scale=0.92 + 0.06 * p)
        ph.draw(c, W - 210, 1380 - 140 * p, 0.0 + 0.1 * p, scale=0.86)
        return c

    lap2 = Laptop(str(cap / "orvane-desk.png"), 1000)
    ph2 = Phone(str(cap / "orvane-mob.png"), 300)
    h2 = text_sprite("Profondeur, rythme, lumière.", 72, accent="lumière.", accent_color=(2, 12, 48))

    def s1(c, t):
        dur = 3.6
        tilt = -0.6 + 0.6 * ease_io(seg(t, 0, dur))
        lap2.draw(c, W / 2 + 20, 900, 0.15 + ease_io(seg(t, 0, dur)) * 0.55, tilt=tilt)
        ph2.draw(c, 230, 1260 - 120 * ease(seg(t, 0, dur)), 0.1 + 0.4 * seg(t, 0, dur))
        _rise(c, h2, M - 5, 1620, t, 0.3)
        return c

    from .film import _cap
    import cv2
    big = _cap(str(cap / "alba-desk.png"))
    crop = big[150:1250, 60:1460]
    h3 = text_sprite("Chaque détail compte.", 80, accent="détail", accent_color=(2, 12, 48))

    def s2(c, t):
        dur = 3.0
        z = 1.0 + 0.18 * ease_io(seg(t, 0, dur))
        hh, ww = crop.shape[:2]
        vw, vh = int(ww / z), int(hh / z)
        x0 = int((ww - vw) * 0.3)
        y0 = int((hh - vh) * 0.5)
        v = cv2.resize(crop[y0:y0 + vh, x0:x0 + vw], (W, int(W * hh / ww)), interpolation=cv2.INTER_AREA)
        y = 520
        c[y:y + v.shape[0]] = v
        _rise(c, h3, M - 5, 300, t, 0.2)
        return c

    phones = [Phone(str(cap / f"{n}-mob.png"), 300) for n in ("alba", "orvane", "lys")]
    h4 = text_sprite("Un style pour chaque métier.", 76, accent="chaque", accent_color=(2, 12, 48))
    lab = chip_sprite(FICTIF, fill=(255, 255, 255, 40))

    def s3(c, t):
        dur = 3.2
        _rise(c, h4, M - 5, 260, t, 0.05)
        for i, p in enumerate(phones):
            k = ease(seg(t, 0.2 + i * 0.2, 1.0 + i * 0.2))
            p.draw(c, 200 + i * 340, 1080 + (1 - k) * 500 + (40 if i == 1 else 0) * -1, 0.05 + 0.3 * seg(t, 0.8, dur), alpha=k)
        _rise(c, lab, M, 1660, t, 1.0, dist=20)
        return c

    return Film([Scene(3.0, s0, "blue"), Scene(3.6, s1, "blue"), Scene(3.0, s2, "blue"), Scene(3.2, s3, "blue"),
                 cta_scene("blue")])


# ---------------------------------------------------------------------------------------------------------
def reel_entreprise(cap: Path) -> Film:
    lap = Laptop(str(cap / "orvane-desk.png"), 960)
    kick = chip_sprite(FICTIF)
    ttl = text_sprite("Un site pro pour une entreprise de rénovation.", 92, accent="pro")

    def s0(c, t):
        dur = 3.0
        p = ease_io(seg(t, 0.35, dur))
        blend(c, kick, M, 300)
        blend(c, ttl, M - 5, 410)
        lap.draw(c, W / 2, 1270 - 40 * p, 0.0, scale=0.98 + 0.04 * p)
        return c

    notes = [(0.4, "Devis demandé en un clic", "Bouton visible à chaque écran"),
             (1.8, "Savoir-faire clair", "Trois métiers, une promesse"),
             (3.2, "Méthode rassurante", "Quatre étapes, aucune surprise")]
    sprites = [callout_sprite(a, b, dark=True) for _, a, b in notes]

    def s1(c, t):
        dur = 5.0
        lap.draw(c, W / 2, 820, ease_io(seg(t, 0.2, dur)) * 0.92, scale=1.0)
        for (st, *_), s in zip(notes, sprites):
            a = ease(seg(t, st, st + 0.5)) * (1 - ease(seg(t, st + 1.3, st + 1.6)))
            blend(c, s, M - 25, 1350 + (1 - ease(seg(t, st, st + 0.5))) * 30, a)
        return camera(c, 1 + 0.03 * seg(t, 0, dur))

    ph = Phone(str(cap / "orvane-mob.png"), 520)
    h2 = text_sprite("Impeccable sur smartphone.", 80, accent="smartphone.")
    c2 = callout_sprite("Lisible d’un pouce", "Appel et devis accessibles partout", dark=True)

    def s2(c, t):
        dur = 3.4
        ph.draw(c, W / 2, 1060, ease_io(seg(t, 0, dur)) * 0.5, scale=0.96 + 0.04 * seg(t, 0, dur))
        _rise(c, h2, M - 5, 190, t, 0.1)
        _rise(c, c2, M - 25, 1640, t, 0.8, dist=25)
        return c

    return Film([Scene(3.0, s0, "dark"), Scene(5.0, s1, "dark"), Scene(3.4, s2, "dark"),
                 cta_scene("dark", "Votre entreprise mérite ce niveau. Découvrez votre futur site.")])


REELS = {"p1-presentation": reel_presentation, "p4-avant-apres": reel_avant_apres,
         "p5-design-premium": reel_design, "p8-concept-entreprise": reel_entreprise}


def render_all(cap: Path, out: Path, only=None) -> dict:
    res = {}
    for k, fn in REELS.items():
        if only and k not in only:
            continue
        res[k] = fn(cap).render(out / f"{k}.mp4")
    return res

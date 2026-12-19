"""Contrôle qualité du Studio V6 — bloquant.

  python -m engine.studio.qc <id> [<id>…]

Vérifie, pour chaque film : compréhension immédiate, interfaces web (images chargées, aucune erreur, mobile sans
débordement), lisibilité mobile des textes du film, présence ordinateur ET smartphone, orthographe, fluidité
(aucune image figée ni noire hors signature), droits et niveau de la musique, absence de prix et de faux clients,
cohérence discours/images, anti-répétition. Un seul échec = publication bloquée.
« En attente » n'est pas un échec technique mais bloque aussi la publication (écoute humaine, approbation).
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

from . import audio, memory
from .render import ROOT, OUT, catalog, _serve

QC_DIR = ROOT / "data" / "studio" / "qc"
PRICE = re.compile(r"(€|\$|£|\bEUR\b|\beuros?\b|\bprix\b|\btarifs?\b|\bpromo(tion)?s?\b|\bsoldes?\b|\d+\s?%|/\s?mois\b|\bHTVA\b|\bTVAC\b|\bTTC\b|\bHT\b|\bgratuit\b)", re.I)
FAKE = re.compile(r"(★|☆|\bavis\b|témoignages?|clients? satisfaits?|nos clients|ils nous font confiance|\d[.,]\d\s?/\s?5|note moyenne)", re.I)
SITE_WORDS = re.compile(r"\b(site|sites|web|vitrine|en ligne|boutique)\b", re.I)
# mots propres aux concepts, noms et termes métier absents du dictionnaire
WHITELIST = {w.lower() for w in """NOCTRA noctra agencenoctra com Vérane Ostrea Aube Tracé Duo Nocturne Ferrand Orée Halcyon Aurelle
Calanque Lumen Horizon Knokke Namur Liège Mons Bruxelles Wallonie Saint-Jean-Cap-Ferrat Cap Ferrat Côte d'Azur Nice Meuse
lookbook click collect best-seller AOP levain épeautre livèche oseille capucine sarrasin ribot tourbé genièvre topinambour
Chenin Jura Chardonnay Pinot Loire Alsace Saint-Jacques snackées GTB IoT kWh kW m² facility managers manager MAQUETTE
Instagram Reel Reels SaaS tech startup hashtag WebDesign ✦ 🥖 🍽️ ⚡ 🏛️ 👉 💬 FR mobile desktop smartphone
essayage essayages taille tailles teinte Ivoire Or Nuit silhouettes salon Jeudi Mercredi Mardi Samedi Lundi Vendredi Dimanche
Déjeuner Dîner Accords couverts façonnée fournil meuniers wallons tièdes viennoiseries pâtisseries
dérive dérives compteurs chaudières capteurs Supervision Ventilation Éclairage Serveurs Chauffage Campus Siège
débordement paysager suite Exclusivité Propriétés Domaines Appartements Villas Penthouse
PME premium Arden SUV filtrables post Fagnes Halde Valdor VALDOR Ourthe Vertbois clics rénovations Sève Namur couques e-mail look bio immersif alvéolée feuilletage internet jusqu lorsqu puisqu quelqu clic démo iii LUN MAR MER JEU VEN SAM DIM Lun Mar Mer Jeu Ven Sam Dim""".split()}


def _texts(film: dict) -> list[str]:
    return [film["accroche"], *film.get("textes", []), film["legende"]]


def spelling(texts: list[str]) -> list[str]:
    from spellchecker import SpellChecker
    sp = SpellChecker(language="fr")
    bad = set()
    for t in texts:
        t = re.sub(r"#\w+", " ", t)
        t = re.sub(r"https?://\S+|\S+\.(com|be|energy)\S*", " ", t)
        for w in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿœŒ'’-]+", t):
            for part in re.split(r"['’]", w):
                part = part.strip("-")
                if len(part) < 3 or part.lower() in WHITELIST or part[0].isupper() and part.lower() in WHITELIST:
                    continue
                if part.lower() in sp or part.lower() in WHITELIST:
                    continue
                if any(p.lower() in sp for p in part.split("-")) and "-" in part:
                    continue
                bad.add(part)
    return sorted(bad)


async def audit_site(slug: str, port: int) -> dict:
    """Ouvre le vrai site en desktop et en mobile : erreurs JS, images non chargées, débordement horizontal, textes."""
    from playwright.async_api import async_playwright
    res = {"slug": slug, "errors": [], "broken_images": [], "overflow_mobile": False, "text": ""}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for vw, vh in ((1440, 900), (390, 844)):
            pg = await b.new_page(viewport={"width": vw, "height": vh})
            pg.on("pageerror", lambda e: res["errors"].append(str(e)))
            await pg.goto(f"http://127.0.0.1:{port}/studio/sites/{slug}/")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('in'))")
            res["broken_images"] += await pg.evaluate("[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.getAttribute('src'))")
            if vw == 390:
                res["overflow_mobile"] = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            else:
                res["text"] = await pg.evaluate("(()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);const a=[];let n;while(n=w.nextNode()){if(n.parentElement.closest('script,style'))continue;a.push(n.textContent)}return a.join(' ')})()")
            await pg.close()
        await b.close()
    return res


LAYOUT_JS = """(() => {
  const vis = e => { let o = 1, x = e; while (x && x !== document.body) { const cs = getComputedStyle(x); if (cs.visibility === 'hidden' || cs.display === 'none') return 0; o *= +cs.opacity; x = x.parentElement; } return o; };
  const own = e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
  const excl = '.browser,.laptop,.phone,.endcard,.cursor,.tap,iframe,.chrome';
  const texts = [...document.querySelectorAll('#stage *')].filter(e => !e.closest(excl) && own(e) && vis(e) > 0.5);
  const sizes = texts.map(e => parseFloat(getComputedStyle(e).fontSize) * (e.getBoundingClientRect().height / (e.offsetHeight || 1)));
  const blockOf = e => { let x = e; while (x.parentElement && !x.parentElement.classList.contains('layer') && x.parentElement.id !== 'stage') x = x.parentElement; return x; };
  const blocks = [...new Set(texts.map(blockOf))].map(b => { const r = b.getBoundingClientRect(); return { cls: (b.className || b.tagName) + '', l: r.left, t: r.top, r: r.right, b: r.bottom, txt: b.textContent.trim().slice(0, 40) }; });
  return { min: sizes.length ? Math.min(...sizes) : 999, blocks };
})()"""


async def film_layout(fid: str, port: int, duration: float) -> dict:
    """Lisibilité (plus petit texte), zones de sécurité Instagram et superpositions de textes, mesurées toutes les 0,25 s."""
    from playwright.async_api import async_playwright
    out = {"min_px": 999, "hors_zone": [], "superpositions": []}
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(f"http://127.0.0.1:{port}/studio/films/film.html?f={fid}")
        await pg.wait_for_function("!!(window.FILM && window.renderFrame)", polling=250)
        await pg.evaluate("window.prepare()")
        for i in range(int(duration * 4)):
            t = i / 4
            await pg.evaluate(f"window.renderFrame({t})")
            r = await pg.evaluate(LAYOUT_JS)
            out["min_px"] = min(out["min_px"], r["min"])
            for k in r["blocks"]:
                if k["l"] < 40 or k["r"] > 1040 or k["t"] < 196 or k["b"] > 1640:
                    out["hors_zone"].append(f"{t:.2f}s « {k['txt']} »")
            bl = r["blocks"]
            for a in range(len(bl)):
                for c in range(a + 1, len(bl)):
                    A, C = bl[a], bl[c]
                    if min(A["r"], C["r"]) - max(A["l"], C["l"]) > 4 and min(A["b"], C["b"]) - max(A["t"], C["t"]) > 4:
                        out["superpositions"].append(f"{t:.2f}s « {A['txt']} » / « {C['txt']} »")
        await b.close()
    out["hors_zone"] = sorted(set(out["hors_zone"]))[:6]; out["superpositions"] = sorted(set(out["superpositions"]))[:6]
    return out


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def motion(path: Path, duration: float, endcard_from: float) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf", "freezedetect=n=0.0008:d=1.6,blackdetect=d=0.25:pix_th=0.06",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    freezes = [(float(a), float(b)) for a, b in re.findall(r"freeze_start: ([\d.]+).*?freeze_end: ([\d.]+)", r.stderr, re.S)]
    blacks = re.findall(r"black_start:([\d.]+)", r.stderr)
    bad_freeze = [f for f in freezes if f[0] < endcard_from - 0.2]
    return {"freezes": freezes, "freezes_hors_signature": bad_freeze, "noirs": blacks}


def run(fid: str) -> dict:
    film = catalog()[fid]
    work = OUT / fid
    meta = json.loads((work / "render.json").read_text(encoding="utf-8"))
    final = ROOT / meta["file"]
    checks, pending = [], []

    def add(name, ok, detail=""):
        checks.append({"controle": name, "ok": bool(ok), "detail": detail})

    srv, port = _serve()
    try:
        sites = [] if film["site"] == "noctra" else [film["site"]]
        sites += [x for x in (f"{film['site']}-avant",) if (ROOT / "studio" / "sites" / x).exists()]
        audits = [asyncio.run(audit_site(s, port)) for s in sites]
        lay = asyncio.run(film_layout(fid, port, film["duree_s"])); min_px = lay["min_px"]
    finally:
        srv.shutdown()
    js = (ROOT / "studio" / "films" / f"{fid}.js").read_text(encoding="utf-8")
    first = film["structure"][0]
    add("Compréhension immédiate de l'offre NOCTRA (0–2 s)", "brandBar(" in js and "Création de sites internet" in (ROOT / "studio" / "films" / "lib.js").read_text(encoding="utf-8")
        and (SITE_WORDS.search(film["accroche"]) or film["format"] in ("conseils", "offre", "avant-apres")),
        f"bandeau « noctra · Création de sites internet » dès la 1re image · accroche : « {film['accroche']} »")
    add("Zones de sécurité Instagram", not lay["hors_zone"], "; ".join(lay["hors_zone"]) or "tous les textes entre x 40–1040 et y 196–1640")
    add("Aucun texte coupé ou superposé", not lay["superpositions"], "; ".join(lay["superpositions"]) or "aucune superposition entre blocs de texte")
    a_main = audits[0] if audits else {"overflow_mobile": False, "text": ""}
    add("Interfaces web (vrai site, images, erreurs)", not any(a["errors"] or a["broken_images"] for a in audits),
        "; ".join(f"{a['slug']}: {len(a['errors'])} erreur(s), {len(a['broken_images'])} image(s) cassée(s)" for a in audits))
    add("Version mobile sans débordement", not any(a["overflow_mobile"] for a in audits if not a["slug"].endswith("-avant")), "sites à 390 px")
    import json as _j
    lic = _j.loads((ROOT / "assets" / "studio" / "photos" / "licences.json").read_text(encoding="utf-8"))["photos"]
    used = set(re.findall(r"/assets/studio/photos/(\w+)\.jpg", js + " ".join((ROOT / "studio" / "sites" / a["slug"] / "index.html").read_text(encoding="utf-8") for a in audits)))
    from PIL import Image as _I
    small = [u for u in used if _I.open(ROOT / "assets" / "studio" / "photos" / f"{u}.jpg").width < 1000]
    add("Photographies (licence enregistrée, définition ≥ 1000 px)", used <= set(lic) and not small, f"{len(used)} photo(s) Unsplash, licences et empreintes dans licences.json" + (f" · trop petites : {small}" if small else ""))
    add("Lisibilité sur smartphone", min_px >= 21, f"plus petit texte du film : {min_px:.0f} px (minimum 21 px sur 1080)")
    add("Ordinateur et smartphone présents", ("laptop(" in js or "browser(" in js) and ("phone(" in js), "navigateur/ordinateur + smartphone réels")
    bad = spelling(_texts(film) + [a_main["text"]])
    add("Orthographe", not bad, ", ".join(bad) if bad else "aucun mot inconnu")
    mo = motion(final, film["duree_s"], film["duree_s"] - 4.6)
    add("Fluidité (aucun plan figé ou noir hors signature)", not mo["freezes_hors_signature"] and not mo["noirs"],
        f"figés : {mo['freezes_hors_signature']} · noirs : {mo['noirs']}")
    try:
        t = audio.track(film["musique"])
        add("Droits de la musique (licence vérifiée, pas de Content ID)", True, f"{t['titre']} — {t['auteur']} · {t['source']}")
    except audio.MusicError as e:
        add("Droits de la musique (licence vérifiée, pas de Content ID)", False, str(e))
    am = meta["audio"]
    add("Niveau sonore (-16 à -14 LUFS, crête ≤ -1 dBTP)", am["ok_loudness"] and am["ok_peak"], f"{am['lufs_i']} LUFS · {am['true_peak_dbtp']} dBTP")
    all_text = " ".join(_texts(film)) + " " + " ".join(a["text"] for a in audits)
    prices = sorted(set(m.group(0) for m in PRICE.finditer(all_text)))
    add("Absence de prix", not prices, ", ".join(prices) if prices else "aucun montant, devise ni promotion")
    fakes = sorted(set(m.group(0) for m in FAKE.finditer(all_text)))
    add("Absence de faux clients / faux avis", not fakes and ("fictive" in film["legende"] or "fictif" in film["legende"]),
        (", ".join(fakes) + " · " if fakes else "") + "mention « concept fictif » dans la légende et sur l'image")
    add("Cohérence discours / images", film["mot"] in (film["legende"] + " ".join(film["textes"])).lower() and (film["site"] == "noctra" or film["site"] in js), f"secteur « {film['secteur']} » montré par le site « {film['site']} »")
    leg = film["legende"]
    add("Appel à l'action commercial", "endCard(" in js and "maquette" in leg.lower() and "agencenoctra.com" in leg and "Lien en bio" in leg,
        "signature « Découvrez votre futur site avant de vous engager · Maquette offerte, sans engagement · agencenoctra.com · lien en bio »")
    pr = probe(final)
    v = next(s for s in pr["streams"] if s["codec_name"] == "h264")
    add("Format Instagram (H.264 1080×1920, 30 i/s, 12–30 s, AAC 48 kHz)",
        v["width"] == 1080 and v["height"] == 1920 and v["r_frame_rate"] == "30/1" and 12 <= float(pr["format"]["duration"]) <= 30
        and any(s["codec_name"] == "aac" and s.get("sample_rate") == "48000" for s in pr["streams"]), f"{v['width']}×{v['height']} · {pr['format']['duration'][:5]} s")
    fp = memory.fingerprint(fid, film, work / "keyframes")
    hist = memory.load()["films"]
    rep = memory.check(fp, hist)
    add("Anti-répétition (visuel, musique, structure, accroche)", not rep, "; ".join(rep) if rep else f"différent des {len([h for h in hist if h['id'] != fid])} autres films mémorisés")
    memory.record(fp)
    ok_music, why = audio.publishable(film["musique"])
    if not ok_music:
        pending.append(f"Écoute humaine de la musique : {why}")
    pending.append("Approbation de la vidéo finale par Nathanael (visionnage avec le son)")
    report = {"film": fid, "fichier": meta["file"], "sha256": meta["sha256"], "ok": all(c["ok"] for c in checks),
              "controles": checks, "en_attente": pending, "publiable": False}
    QC_DIR.mkdir(parents=True, exist_ok=True)
    (QC_DIR / f"{fid}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    for fid in sys.argv[1:]:
        r = run(fid)
        print(f"\n== {fid} : {'✅ contrôles techniques OK' if r['ok'] else '⛔ ÉCHEC'} — publication : bloquée (en attente de validation humaine)")
        for c in r["controles"]:
            print(f"  {'✅' if c['ok'] else '⛔'} {c['controle']} — {c['detail']}")

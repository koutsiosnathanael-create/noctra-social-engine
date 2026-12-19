"""NOCTRA SOCIAL PROSPECTOR — jusqu'à 20 prospects professionnels qualifiés par jour, AUCUN envoi automatique.

Source autorisée : OpenStreetMap (API Overpass, données ouvertes sous licence ODbL — attribution
« © les contributeurs d'OpenStreetMap »). On n'y lit que des fiches d'ENTREPRISES publiées volontairement
(nom, activité, ville, site, compte Instagram, téléphone/e-mail professionnels).
Interdits, par conception : aspiration d'Instagram, connexion à un compte, abonnement, j'aime, message
automatique. Le compte Instagram du prospect est seulement mentionné tel que publié dans OSM.

Qualification (0–100, constats vérifiés uniquement) :
  * aucun site renseigné → opportunité principale ;
  * site daté : pas de HTTPS, pas d'affichage mobile (balise viewport), copyright ancien, technologies anciennes ;
  * présence Instagram déclarée (l'activité réelle est à vérifier à la main avant contact) ;
  * secteur premium où NOCTRA a déjà une démonstration ;
  * moyen de contact professionnel disponible.
Chaînes et franchises (tag brand) exclues. Jamais deux fois la même entreprise (historique chiffré).

Sortie : messages personnalisés (DM Instagram + e-mail) en BROUILLON, ton validé par Nathanael : positif,
humain, élégant, on valorise d'abord l'entreprise, jamais de critique, aucun prix, aucune promesse de résultat,
argument clé « Découvrez votre futur site internet avant même de vous engager ».
Les données sont chiffrées (clé NOCTRA_CRM_KEY dans les Secrets GitHub) car le dépôt est public :
sans clé, rien de nominatif n'est écrit dans le dépôt.
"""
from __future__ import annotations

import base64
import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "crm" / "prospects.enc"
PUBLIC = ROOT / "data" / "crm" / "prospects-resume.json"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]       # instances publiques gratuites, essayées dans l'ordre
NOT_OWN_SITE = ("facebook.com", "instagram.com", "linktr.ee", "salonkee.", "treatwell.", "sites.google.", "business.site",
                "tripadvisor.", "thefork.", "planity.", "booksy.")
UA = "NOCTRA-Prospector/1.0 (+https://agencenoctra.com ; contact via le site)"
MAX_PER_DAY = 20

# Villes parcourues à tour de rôle (Belgique d'abord, comme NOCTRA GROWTH), une zone par jour.
ZONES = ["Liège", "Namur", "Verviers", "Huy", "Charleroi", "Mons", "Spa", "Waterloo", "Wavre", "Dinant",
         "Seraing", "Herve", "Malmedy", "Arlon", "Bruxelles", "Louvain-la-Neuve", "Tournai", "Nivelles"]

# Activités visées → (univers NOCTRA, libellé, film de démonstration existant ou None)
SECTORS = {
    ("shop", "clothes"): ("mode", "boutique de mode", "verane"), ("shop", "boutique"): ("mode", "boutique", "verane"),
    ("craft", "dressmaker"): ("mode", "atelier de couture", "verane"), ("shop", "fashion_accessories"): ("mode", "boutique d'accessoires", "verane"),
    ("shop", "bakery"): ("gastronomie", "boulangerie", "ferrand"), ("shop", "pastry"): ("gastronomie", "pâtisserie", "ferrand"),
    ("amenity", "restaurant"): ("gastronomie", "restaurant", "oree"), ("amenity", "cafe"): ("gastronomie", "café", "oree"),
    ("shop", "chocolate"): ("gastronomie", "chocolaterie", "ferrand"), ("shop", "wine"): ("gastronomie", "cave à vins", "oree"),
    ("shop", "car"): ("automobile", "garage automobile", "arden"), ("shop", "car_repair"): ("automobile", "garage", "arden"),
    ("office", "estate_agent"): ("immobilier", "agence immobilière", "aurelle"),
    ("shop", "beauty"): ("beaute", "institut de beauté", "seve"), ("shop", "hairdresser"): ("beaute", "salon de coiffure", "seve"),
    ("leisure", "spa"): ("bien-etre", "spa", "seve"), ("shop", "massage"): ("bien-etre", "espace bien-être", "seve"),
    ("office", "architect"): ("architecture", "bureau d'architecture", "halde"),
    ("shop", "interior_decoration"): ("decoration", "boutique de décoration", "halde"),
    ("shop", "furniture"): ("decoration", "magasin de mobilier", "halde"),
    ("tourism", "hotel"): ("hotellerie", "hôtel", None), ("tourism", "guest_house"): ("hotellerie", "maison d'hôtes", None),
    ("shop", "jewelry"): ("bijouterie", "bijouterie", None), ("shop", "florist"): ("fleuriste", "fleuriste", None),
    ("leisure", "fitness_centre"): ("fitness", "salle de sport", None), ("craft", "photographer"): ("photographie", "studio photo", None),
    ("shop", "photo"): ("photographie", "studio photo", None), ("office", "lawyer"): ("liberal", "cabinet d'avocats", None),
    ("office", "notary"): ("liberal", "étude notariale", None), ("craft", "carpenter"): ("renovation", "menuiserie", None),
    ("craft", "builder"): ("renovation", "entreprise de rénovation", None), ("shop", "optician"): ("commerce", "opticien", None),
    ("shop", "gift"): ("commerce", "boutique cadeaux", None), ("shop", "bicycle"): ("commerce", "magasin de vélos", None),
}
PREMIUM = {"mode", "gastronomie", "immobilier", "beaute", "architecture", "hotellerie", "bijouterie", "decoration", "bien-etre"}

# Phrase de valorisation par univers (jamais de critique).
COMPLIMENT = {
    "mode": "l'univers et le soin apporté à vos pièces", "gastronomie": "votre savoir-faire et l'accueil que l'on devine chez vous",
    "automobile": "le sérieux et la précision de votre atelier", "immobilier": "la qualité des biens que vous accompagnez",
    "beaute": "l'attention que vous portez à vos clientes et clients", "bien-etre": "l'atmosphère apaisante que vous proposez",
    "architecture": "la cohérence et l'exigence de vos projets", "decoration": "le regard que vous portez sur les intérieurs",
    "hotellerie": "l'hospitalité et le cadre de votre établissement", "bijouterie": "la finesse de vos créations",
    "fleuriste": "la créativité de vos compositions", "fitness": "l'énergie et l'accompagnement de votre salle",
    "photographie": "la sensibilité de vos images", "liberal": "le sérieux et la proximité de votre cabinet",
    "renovation": "la qualité de vos réalisations", "commerce": "la personnalité de votre boutique",
}
DEMO_LABEL = {"verane": "marques de mode", "ferrand": "boulangeries-pâtisseries", "oree": "restaurants", "arden": "garages",
              "aurelle": "agences immobilières de prestige", "seve": "instituts de beauté", "halde": "bureaux d'architecture"}


# --- source autorisée : OpenStreetMap ----------------------------------------------------------------------
def query(zone: str) -> str:
    sel = []
    for k in sorted({k for k, _ in SECTORS}):
        vals = "|".join(sorted(v for kk, v in SECTORS if kk == k))
        sel.append(f'nwr["{k}"~"^({vals})$"]["name"][!"brand"](area.z);')
    return (f'[out:json][timeout:60];area["name"="{zone}"]["boundary"="administrative"]["admin_level"="8"]->.z;('
            + "".join(sel) + ");out center tags 1500;")


def fetch(zone: str, post=None) -> list[dict]:
    if post:
        return (post(query(zone)) or {}).get("elements", [])
    import requests
    err = None
    for url in OVERPASS:
        try:
            r = requests.post(url, data={"data": query(zone)}, headers={"User-Agent": UA}, timeout=90)
            if r.ok and r.text.lstrip().startswith("{"):
                return r.json().get("elements", [])
            err = f"{url} → {r.status_code}"
        except Exception as e:  # noqa: BLE001
            err = f"{url} → {type(e).__name__}"
    raise RuntimeError(err or "aucune instance Overpass disponible")


def candidates(elements: list[dict], zone: str) -> list[dict]:
    out = []
    for e in elements:
        t = e.get("tags") or {}
        sec = next((SECTORS[(k, t[k])] for k in ("shop", "amenity", "craft", "office", "leisure", "tourism")
                    if (k, t.get(k)) in SECTORS), None)
        if not sec or t.get("brand") or not t.get("name"):
            continue
        ig = t.get("contact:instagram") or t.get("instagram") or ""
        handle = ""
        if ig:
            m = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", ig)
            handle = (m.group(1) if m else ig.lstrip("@")).strip("/").split("?")[0]
        site = t.get("website") or t.get("contact:website") or t.get("url") or ""
        out.append({"id": f"osm-{e.get('type', 'n')[0]}{e.get('id')}", "nom": t["name"], "univers": sec[0], "activite": sec[1],
                    "demo": sec[2], "ville": t.get("addr:city") or zone, "instagram": handle, "site": site,
                    "email": t.get("email") or t.get("contact:email") or "", "telephone": t.get("phone") or t.get("contact:phone") or "",
                    "source": "OpenStreetMap (ODbL)", "source_url": f"https://www.openstreetmap.org/{e.get('type')}/{e.get('id')}"})
    return out


# --- constats vérifiés sur le site existant (une seule page d'accueil, lecture simple) ---------------------
def audit_site(url: str, get=None) -> dict:
    if not url:
        return {"etat": "aucun site", "constats": ["Aucun site internet renseigné"]}
    host = urlparse(url if "://" in url else "http://" + url).netloc.lower()
    if any(k in host for k in NOT_OWN_SITE):
        return {"etat": "aucun site", "constats": [f"Pas de site propre : la présence en ligne passe par {host}"]}
    if not url.startswith("http"):
        url = "http://" + url
    import requests
    get = get or (lambda u: requests.get(u, headers={"User-Agent": UA}, timeout=7, allow_redirects=True))
    try:
        r = get(url)
        html, final, code = r.text[:400_000], str(r.url), r.status_code
    except Exception as e:  # noqa: BLE001
        return {"etat": "inaccessible", "constats": [f"Site inaccessible lors du contrôle ({type(e).__name__})"]}
    if code >= 400:
        return {"etat": "inaccessible", "constats": [f"Le site répond avec une erreur {code}"]}
    c = []
    if not final.startswith("https://"):
        c.append("Le site ne s'ouvre pas en connexion sécurisée (HTTPS)")
    if not re.search(r'<meta[^>]+name=["\']viewport', html, re.I):
        c.append("Le site n'est pas adapté à l'affichage sur smartphone (aucune mise en page mobile)")
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})", html, re.I)]
    if years and max(years) <= date.today().year - 5:
        c.append(f"La mention de copyright du site date de {max(years)}")
    if re.search(r"jquery[.-]1\.\d|\.swf\b|<frameset|<marquee|<font\b", html, re.I):
        c.append("Le site repose sur des technologies web anciennes")
    if re.search(r"<table[^>]*(width|cellpadding)", html, re.I) and not re.search(r"display:\s*(flex|grid)", html, re.I):
        c.append("La mise en page utilise d'anciens tableaux de structure")
    return {"etat": "date" if c else "recent", "constats": c, "url_finale": final}


def score(p: dict) -> int:
    s = 0
    etat = p["audit"]["etat"]
    s += {"aucun site": 40, "inaccessible": 35, "date": 20 + 5 * min(3, len(p["audit"]["constats"])), "recent": 0}[etat]
    s += 15 if p.get("instagram") else 0
    s += 15 if p["univers"] in PREMIUM else 5
    s += 10 if p.get("demo") else 0
    s += 10 if (p.get("email") or p.get("telephone") or p.get("instagram")) else 0
    return min(100, s)


# --- messages (brouillons uniquement) ----------------------------------------------------------------------
def messages(p: dict) -> dict:
    comp = COMPLIMENT.get(p["univers"], "votre activité")
    demo = (f" Nous avons d'ailleurs réalisé une démonstration pour les {DEMO_LABEL[p['demo']]}, visible sur notre Instagram @noctra.websolutions."
            if p.get("demo") in DEMO_LABEL else "")
    etat = p["audit"]["etat"]
    if etat in ("aucun site", "inaccessible"):
        opp = (("Un site à votre image pourrait prolonger ce que vous montrez déjà sur Instagram : " if p.get("instagram")
                else "Un site à votre image pourrait présenter ") +
               "vos réalisations, vos informations pratiques et une prise de contact simple, aussi agréable sur téléphone que sur ordinateur.")
    else:
        first = p["audit"]["constats"][0].lower().replace("le site ", "votre site ")
        opp = (f"En découvrant votre site, j'ai noté une belle opportunité : {first}. "
               "Une version actuelle pourrait mettre encore mieux en valeur votre travail, en particulier sur smartphone.")
    dm = (f"Bonjour {p['nom']} ✨ J'ai beaucoup apprécié {comp}. {opp}{demo} "
          "Chez NOCTRA, nous préparons une maquette personnalisée de votre futur site, offerte et sans engagement : "
          "vous découvrez votre futur site avant même de vous engager. Cela vous intéresserait-il ? — Nathanael, NOCTRA")
    email = {
        "objet": f"{p['nom']} — une maquette de votre futur site, offerte",
        "corps": (f"Bonjour,\n\nJe me permets de vous écrire après avoir découvert {p['nom']} à {p['ville']}. "
                  f"J'ai beaucoup apprécié {comp}.\n\n{opp}{demo}\n\n"
                  "Chez NOCTRA, nous créons des sites internet premium, et nous commençons toujours par une maquette "
                  "personnalisée, offerte et sans engagement : vous découvrez votre futur site internet avant même de vous engager.\n\n"
                  "Si l'idée vous plaît, il suffit de me répondre ; je vous prépare une proposition à votre image.\n\n"
                  "Belle journée,\nNathanael\nNOCTRA — Création de sites internet premium\nagencenoctra.com"),
    }
    return {"dm_instagram": dm, "email": email, "statut": "brouillon — à relire et envoyer manuellement"}


# --- stockage chiffré (dépôt public) -----------------------------------------------------------------------
def _box():
    k = os.environ.get("NOCTRA_CRM_KEY")
    if not k:
        return None
    from nacl.secret import SecretBox
    return SecretBox(base64.b64decode(k))


def load() -> dict:
    box = _box()
    if box and STORE.exists():
        return json.loads(box.decrypt(base64.b64decode(STORE.read_bytes())).decode())
    return {"prospects": {}, "jours": {}}


def save(db: dict) -> bool:
    box = _box()
    if not box:
        return False
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_bytes(base64.b64encode(box.encrypt(json.dumps(db, ensure_ascii=False).encode())))
    return True


def run(day: date | None = None, fetcher=fetch, auditor=audit_site, db: dict | None = None, log=print) -> dict:
    day = day or date.today()
    db = db if db is not None else load()
    zone = ZONES[day.toordinal() % len(ZONES)]
    if day.isoformat() in db["jours"]:
        log(f"Prospection déjà faite le {day} ({db['jours'][day.isoformat()]['zone']}).")
        return db["jours"][day.isoformat()]
    try:
        cands = candidates(fetcher(zone), zone)
    except Exception as e:  # noqa: BLE001
        return {"zone": zone, "erreur": f"source OpenStreetMap indisponible : {str(e)[:160]}", "retenus": []}
    known = set(db["prospects"])
    names = {(v["nom"].lower(), v["ville"].lower()) for v in db["prospects"].values()}
    fresh = [c for c in cands if c["id"] not in known and (c["nom"].lower(), c["ville"].lower()) not in names]
    fresh.sort(key=lambda c: (bool(c["instagram"]), not c["site"], c["univers"] in PREMIUM), reverse=True)
    kept = []
    for c in fresh[:40]:                                        # au plus 40 sites contrôlés par jour (passage < 10 min)
        c["audit"] = auditor(c["site"])
        if c["audit"]["etat"] == "recent":
            continue                                            # site récent : pas un prospect prioritaire
        c["score"] = score(c)
        if c["score"] < 45:
            continue
        c.update(messages(c))
        c.update(trouve_le=day.isoformat(), zone=zone, statut_crm="nouveau", assigne="", historique=[])
        kept.append(c)
        if len(kept) >= MAX_PER_DAY:
            break
    kept.sort(key=lambda c: c["score"], reverse=True)
    for c in kept:
        db["prospects"][c["id"]] = c
    top = [{"id": c["id"], "nom": c["nom"], "score": c["score"], "pourquoi": "; ".join(c["audit"]["constats"][:2])
            + (f" ; Instagram @{c['instagram']}" if c["instagram"] else "")} for c in kept[:3]]
    res = {"zone": zone, "candidats": len(cands), "retenus": [c["id"] for c in kept], "top3": top,
           "genere_le": datetime.now(timezone.utc).isoformat(timespec="minutes")}
    db["jours"][day.isoformat()] = res
    log(f"Prospection {day} · {zone} : {len(cands)} fiches, {len(kept)} prospects qualifiés, top 3 : "
        + ", ".join(t["nom"] for t in top))
    return res


def public_summary(db: dict) -> dict:
    """Seule trace publique : des compteurs, aucun nom ni coordonnée."""
    pros = db["prospects"].values()
    return {"total": len(db["prospects"]), "par_statut": {s: sum(1 for p in pros if p.get("statut_crm") == s)
                                                       for s in ("nouveau", "contacte", "maquette", "gagne", "perdu")},
            "jours": {d: {"zone": j.get("zone"), "retenus": len(j.get("retenus", []))} for d, j in list(db["jours"].items())[-14:]}}


if __name__ == "__main__":
    import sys
    db = load()
    res = run(db=db)
    if save(db):
        PUBLIC.parent.mkdir(parents=True, exist_ok=True)
        PUBLIC.write_text(json.dumps(public_summary(db), ensure_ascii=False, indent=1), encoding="utf-8")
        print("Base prospects chiffrée mise à jour.")
    else:
        print("⚠️ NOCTRA_CRM_KEY absent : résultats NON enregistrés (le dépôt est public, aucune donnée nominative en clair).")
        sys.exit(0)

"""Demandes de maquette attribuées aux publications (sans aucune donnée personnelle).

Le site NOCTRA expose (après application du site-patch) un flux protégé :
GET {LEADS_FEED_URL}?since=ISO  avec l'en-tête  Authorization: Bearer {LEADS_FEED_TOKEN}
→ [{"at": "...", "type": "maquette"|"devis"|"contact", "utm_source": "...", "utm_content": "..."}]
Seuls la date, le type et l'origine sont transmis ; noms, e-mails et téléphones restent sur le site.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "leads.json"


def load() -> dict:
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {"events": [], "last_sync": None}


def sync(get=None) -> dict:
    url, tok = os.environ.get("LEADS_FEED_URL"), os.environ.get("LEADS_FEED_TOKEN")
    store = load()
    if not (url and tok):
        store["status"] = "flux du site non configuré"
        return store
    import requests
    get = get or (lambda u, **kw: requests.get(u, timeout=20, **kw).json())
    try:
        events = get(url, headers={"Authorization": f"Bearer {tok}"}, params={"since": store.get("last_sync") or ""})
    except Exception as e:  # noqa: BLE001
        store["status"] = f"flux indisponible : {str(e)[:120]}"
        return store
    seen = {(e["at"], e.get("utm_content"), e.get("type")) for e in store["events"]}
    allowed = {"at", "type", "utm_source", "utm_medium", "utm_campaign", "utm_content"}
    for e in events if isinstance(events, list) else []:
        clean = {k: str(v)[:120] for k, v in e.items() if k in allowed}   # filtre : jamais de donnée personnelle
        k = (clean.get("at"), clean.get("utm_content"), clean.get("type"))
        if clean.get("at") and k not in seen:
            store["events"].append(clean)
            seen.add(k)
    store["last_sync"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    store["status"] = "ok"
    STORE.parent.mkdir(exist_ok=True)
    STORE.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    return store


def attribute(state: dict, store: dict | None = None) -> None:
    """Ajoute à chaque publication le nombre de demandes de maquette venues de son lien."""
    store = store or load()
    counts = {}
    for e in store.get("events", []):
        if e.get("type") == "maquette" and e.get("utm_campaign", "social_engine") == "social_engine":
            k = (e.get("utm_source"), e.get("utm_content"))
            counts[k] = counts.get(k, 0) + 1
    import re
    pubs = state.get("published", [])
    for p in pubs:
        c = re.sub(r"[^a-z0-9-]", "-", p["key"].lower())
        p["leads"] = counts.get((p.get("platform"), c), 0)
    # Instagram n'autorise pas de lien dans les publications : le lien de la bio porte utm_content=bio.
    # Une demande venue de la bio est attribuée à la dernière publication Instagram des 7 jours précédents.
    ig = sorted((p for p in pubs if p.get("platform") == "instagram"), key=lambda p: p["date"])
    for e in store.get("events", []):
        if e.get("type") == "maquette" and e.get("utm_source") == "instagram" and e.get("utm_content") == "bio":
            day = e["at"][:10]
            cands = [p for p in ig if p["date"] <= day and (_d(day) - _d(p["date"])).days <= 7]
            if cands:
                cands[-1]["leads"] = cands[-1].get("leads", 0) + 1


def _d(s):
    from datetime import date
    return date.fromisoformat(s[:10])

"""Flux CRM pour NOCTRA Control Center (prospects, publications, statistiques, tâches commerciales, alertes).

Le dépôt GitHub est public : le flux est CHIFFRÉ (XSalsa20-Poly1305, PyNaCl SecretBox) avec la clé NOCTRA_CRM_KEY,
présente uniquement dans les Secrets GitHub et dans les variables d'environnement Netlify du Control Center.
Le Control Center le déchiffre côté serveur (fonction Netlify fournie dans integrations/control-center/) et filtre
selon le rôle : Nathanael (admin) voit tout ; Kevin (rôle limité) voit prospects, top 3, tâches et publications,
jamais les alertes techniques ni l'état du système.
Aucune donnée de paiement, aucune commande Stripe : le Control Center garde ses propres sources pour cela.
"""
from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEED = ROOT / "data" / "crm" / "control-center.enc"
ROLES = {"admin": ["prospects", "top3", "taches", "publications", "statistiques", "alertes", "systeme"],
         "kevin": ["prospects", "top3", "taches", "publications"]}


def derive(secret: str) -> bytes:
    """Clé 32 octets : base64 de 32 octets tel quel, sinon SHA-256 de la phrase secrète (n'importe quel texte long)."""
    import hashlib
    try:
        raw = base64.b64decode(secret, validate=True)
        if len(raw) == 32:
            return raw
    except Exception:  # noqa: BLE001
        pass
    return hashlib.sha256(secret.encode()).digest()


def key() -> bytes | None:
    k = (os.environ.get("NOCTRA_CRM_KEY") or "").strip()
    return derive(k) if k else None


def encrypt(obj, k: bytes) -> bytes:
    from nacl.secret import SecretBox
    return base64.b64encode(SecretBox(k).encrypt(json.dumps(obj, ensure_ascii=False).encode()))


def decrypt(blob: bytes, k: bytes):
    from nacl.secret import SecretBox
    return json.loads(SecretBox(k).decrypt(base64.b64decode(blob)).decode())


def build(st: dict, db: dict, cfg: dict) -> dict:
    from . import pause
    from .studio import daily
    sd = st.get("studio") or {}
    today = max(db.get("jours") or {"": None})
    top = (db.get("jours", {}).get(today) or {}).get("top3", [])
    taches = [{"id": f"contact-{t['id']}", "titre": f"Contacter {t['nom']} (DM et e-mail prêts dans la fiche)",
               "priorite": "haute", "prospect": t["id"], "pour": ["admin", "kevin"]} for t in top]
    try:
        left = len(daily.stock(st))
    except Exception:  # noqa: BLE001
        left = None
    sv = cfg.get("studio_v6") or {}
    if left is not None and left < int(sv.get("renouvellement_sous_jours", 21)):
        taches.append({"id": "studio-stock", "titre": f"Réserve Instagram : {left} jour(s) sur {sv.get('reserve_cible_jours', 30)} — "
                       "valider le prochain lot de contenus", "priorite": "haute" if left < daily.STOCK_ALERT + 4 else "normale",
                       "pour": ["admin"]})
    pubs = [{"date": p.get("date"), "titre": p.get("title"), "format": p.get("format"), "lien": p.get("link"),
             "statistiques": p.get("metrics") or {}, "demandes_maquette": p.get("leads", 0)}
            for p in (st.get("published") or [])[-60:]]
    stats = {"publications_30j": sum(1 for p in pubs if (p["date"] or "") >= _days_ago(30)),
             "demandes_maquette_attribuees": sum(int(p["demandes_maquette"] or 0) for p in pubs),
             "prospects_total": len(db.get("prospects", {})),
             "prospects_par_statut": _by_status(db)}
    return {
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "roles": ROLES,
        "prospects": list(db.get("prospects", {}).values())[-400:],
        "top3": top,
        "taches": taches,
        "publications": pubs,
        "statistiques": stats,
        "alertes": (st.get("alerts") or [])[-30:],
        "systeme": {"publication_auto": bool((cfg.get("studio_v6") or {}).get("publication_auto")),
                    "arret_urgence": pause.is_paused() or None, "stock_contenus": left,
                    "dernier_film": (sd.get("historique") or [{}])[-1].get("film"),
                    "file_buffer": sd.get("file_buffer")},
    }


def _days_ago(n):
    from datetime import date, timedelta
    return (date.today() - timedelta(days=n)).isoformat()


def _by_status(db):
    out = {}
    for p in db.get("prospects", {}).values():
        out[p.get("statut_crm", "nouveau")] = out.get(p.get("statut_crm", "nouveau"), 0) + 1
    return out


def for_role(feed: dict, role: str) -> dict:
    allowed = ROLES.get(role, [])
    return {k: v for k, v in feed.items() if k in allowed or k == "genere_le"}


def write(st: dict, db: dict, cfg: dict) -> bool:
    k = key()
    if not k:
        return False
    FEED.parent.mkdir(parents=True, exist_ok=True)
    FEED.write_bytes(encrypt(build(st, db, cfg), k))
    return True

"""Publication du kit de lancement via Buffer (après validation) : posts dans l'ordre de la grille, puis Stories
des bulles à la une par lots (offre gratuite : 10 publications programmées maximum par chaîne)."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Brussels")

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "docs" / "v5"          # kit de lancement V5 (direction artistique premium, zéro prix)
ALLOWED_PRICES = {"490", "790", "1 290", "592,90", "955,90", "1 560,90", "29", "59", "129"}


def manifest() -> dict:
    return json.loads((KIT / "manifest.json").read_text(encoding="utf-8"))


def price_check(text: str) -> list[str]:
    """Directive du 15/12/2026 : aucun prix sur Instagram (bloque tout montant, devise ou promotion)."""
    from engine.guard import commercial_amounts
    return [f"prix interdit : {p}" for p in commercial_amounts(text)]


def _wait_sent(api, pid: str, timeout=900) -> dict:
    end, last = time.time() + timeout, {}
    while time.time() < end:
        time.sleep(30)
        last = api.post_status(pid)
        if last.get("status") in ("sent", "error"):
            return last
    return last


def run(api, st: dict, part: str, url, dry=False, log=print) -> dict:
    """part = « posts » ou « stories ». Reprend là où la dernière exécution s'est arrêtée."""
    man = manifest()
    prog = st.setdefault("launch", {"done": {}})
    done = prog["done"]
    if part == "posts":
        for item in man["posts"]:
            if (done.get(item["id"]) or {}).get("status") == "sent":
                continue
            bad = price_check(item["caption"])
            if bad:
                raise RuntimeError(f"{item['id']} bloqué par le contrôle qualité : {bad}")
            if item["format"] == "reel":
                r = api.publish("reel", item["caption"], [], url(item["video"]))
            else:
                r = api.publish("carousel", item["caption"], [url(p) for p in item["images"]])
            log(f"  {item['id']} : créé dans Buffer ({r.get('id')}, type {r.get('type')})")
            s = {"status": "sent"} if dry else _wait_sent(api, r["id"])
            done[item["id"]] = {"buffer_id": r.get("id"), "status": s.get("status"), "link": s.get("externalLink")}
            log(f"  {item['id']} : {s.get('status')} {s.get('externalLink') or ''}")
            if s.get("status") != "sent":
                raise RuntimeError(f"{item['id']} non publié (statut {s.get('status')}) : lancement interrompu, relançable.")
    else:
        todo = [s for s in man["stories"] if (done.get(s["id"]) or {}).get("status") != "sent"]
        for i in range(0, len(todo), 8):
            batch, ids = todo[i:i + 8], []
            for k, sto in enumerate(batch):
                r = api.story(image_url=url(sto["image"]), due_in=2 + k)
                ids.append((sto, r))
                log(f"  {sto['id']} : programmée ({r.get('id')})")
            for sto, r in ids:
                s = {"status": "sent"} if dry else _wait_sent(api, r["id"])
                done[sto["id"]] = {"buffer_id": r.get("id"), "status": s.get("status")}
                if s.get("status") != "sent":
                    raise RuntimeError(f"{sto['id']} non publiée (statut {s.get('status')}) : relançable.")
    return done


# --- lancement progressif et autonome -------------------------------------------------------------------
def active() -> bool:
    return (KIT / "manifest.json").exists()


def in_progress(st: dict) -> bool:
    if not active():
        return False
    man, done = manifest(), st.get("launch", {}).get("done", {})
    return any((done.get(x["id"]) or {}).get("status") != "sent" for x in man["posts"] + man["stories"])


def posts_done(st: dict) -> bool:
    done = st.get("launch", {}).get("done", {})
    return all((done.get(x["id"]) or {}).get("status") == "sent" for x in manifest()["posts"])


def first_slot(now: datetime, hour=7, minute=30) -> datetime:
    """Premier départ : 07:30 (Bruxelles) le jour même si on est avant 07:00, sinon dans 5 minutes."""
    loc = now.astimezone(TZ)
    start = loc.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if loc > start - timedelta(minutes=30):
        start = loc + timedelta(minutes=5)
    return start


def schedule_posts(api, st: dict, url, now=None, spacing=45, log=print) -> list:
    """Programme les 9 posts dans Buffer, un toutes les `spacing` minutes, dans l'ordre de la grille.
    9 ≤ 10 publications programmées : compatible avec l'offre gratuite."""
    now = now or datetime.now(timezone.utc)
    man = manifest()
    done = st.setdefault("launch", {"done": {}}).setdefault("done", {})
    start = first_slot(now)
    planned = []
    for item in man["posts"]:                  # posts annulés entre-temps (arrêt d'urgence) : à reprogrammer
        rec = done.get(item["id"]) or {}
        if rec.get("buffer_id") and rec.get("status") == "scheduled" and hasattr(api, "post_status"):
            try:
                live = api.post_status(rec["buffer_id"]) or {}
            except Exception:  # noqa: BLE001
                live = {}
            if live.get("status") not in ("scheduled", "sending", "sent"):
                done.pop(item["id"], None)
    if not any((done.get(x["id"]) or {}).get("buffer_id") for x in man["posts"]):
        try:                                   # reprise après une coupure : pas de doublon dans Buffer
            existing = api.list_scheduled()
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"Impossible de vérifier les posts déjà programmés dans Buffer ({e}) : "
                               "lancement suspendu pour éviter tout doublon.") from e
        for item in man["posts"]:
            key = item["caption"].strip()[:60]
            hit = next((e for e in existing if (e.get("text") or "").strip()[:60] == key), None)
            if hit:
                done[item["id"]] = {"buffer_id": hit["id"], "status": "scheduled", "due": hit.get("dueAt"), "recovered": True}
                log(f"  {item['id']} : déjà programmé dans Buffer ({hit.get('dueAt')}), repris sans doublon")
    for i, item in enumerate(man["posts"]):
        if (done.get(item["id"]) or {}).get("status") in ("scheduled", "sent", "sending"):
            continue
        bad = price_check(item["caption"])
        if bad:
            raise RuntimeError(f"{item['id']} bloqué par le contrôle qualité : {bad}")
        if item["id"].startswith("v5-"):          # V5 : contrôle complet (légende, hashtags, visuels, doublons)
            from engine.preflight import post_problems
            probs = post_problems(item, man["posts"])
            if probs:
                raise RuntimeError(f"{item['id']} bloqué par le contrôle qualité : {'; '.join(probs)}")
        due = start + timedelta(minutes=spacing * i)
        if item.get("due"):                    # V5 : diffusion espacée sur plusieurs jours, horaire fixé dans le manifeste
            due = datetime.fromisoformat(item["due"])
            if due < now + timedelta(minutes=10):
                due = now + timedelta(minutes=10 + 20 * i)
        due_in = max((due - now).total_seconds() / 60, 2)
        if item["format"] == "reel":
            r = api.publish("reel", item["caption"], [], url(item["video"]), due_in=due_in)
        else:
            r = api.publish("carousel", item["caption"], [url(p) for p in item["images"]], due_in=due_in)
        done[item["id"]] = {"buffer_id": r.get("id"), "status": "scheduled", "due": due.isoformat(timespec="minutes"),
                            "type": r.get("type")}
        planned.append((item["id"], due))
        log(f"  {item['id']} : programmé pour {due:%d/%m %H:%M} ({r.get('type')})")
    return planned


def refresh(api, st: dict, log=print) -> None:
    """Met à jour le statut réel (Buffer) des posts de lancement et les inscrit dans l'historique une fois publiés."""
    man = {x["id"]: x for x in manifest()["posts"]}
    done = st.setdefault("launch", {"done": {}}).setdefault("done", {})
    for pid, item in man.items():
        rec = done.get(pid) or {}
        if not rec.get("buffer_id") or rec.get("status") == "sent":
            continue
        s = api.post_status(rec["buffer_id"])
        rec["status"], rec["link"] = s.get("status") or rec.get("status"), s.get("externalLink")
        if rec["status"] == "error":
            st.setdefault("alerts", []).append({"date": datetime.now(TZ).date().isoformat(),
                                                "msg": f"Lancement : « {item['titre']} » refusé par Buffer/Instagram."})
        if rec["status"] == "sent":
            sent = (s.get("sentAt") or datetime.now(timezone.utc).isoformat())[:19]
            day = datetime.fromisoformat(sent).replace(tzinfo=timezone.utc).astimezone(TZ)
            st.setdefault("published", []).append({
                "kind": "post", "key": f"launch-{pid}", "base_key": f"launch-{pid}", "theme": "lancement", "sector": None,
                "format": item["format"], "title": item["titre"], "text": item["caption"][:200], "fingerprint": f"launch-{pid}",
                "images": item.get("images") or [item.get("cover")], "video": item.get("video"), "date": day.date().isoformat(),
                "slot": day.strftime("%H:%M"), "platform": "instagram", "id": rec["buffer_id"], "dry_run": False,
                "metrics": {}, "leads": 0, "link": rec.get("link")})
            log(f"  {pid} : publié {rec.get('link') or ''}")
        done[pid] = rec


def advance(api, st: dict, url, log=print) -> str:
    """Appelé à chaque créneau tant que le lancement n'est pas fini : suit les posts, puis publie les Stories."""
    refresh(api, st, log)
    if not posts_done(st):
        n = sum(1 for x in manifest()["posts"] if (st["launch"]["done"].get(x["id"]) or {}).get("status") == "sent")
        if not any((st["launch"]["done"].get(x["id"]) or {}).get("buffer_id") for x in manifest()["posts"]):
            schedule_posts(api, st, url, log=log)
        return f"posts de lancement publiés : {n}/9"
    run(api, st, "stories", url, log=log)
    return "lancement terminé : posts et Stories publiés"

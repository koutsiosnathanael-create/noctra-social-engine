"""Garde de publication permanente — règle NOCTRA du 15/12/2026.

« Ne considère jamais une publication comme réussie sans confirmation effective. »

À chaque passage (toutes les ~15 min via .github/workflows/watchdog.yml) :
  1. relit dans Buffer le statut réel de chaque publication programmée dont l'heure est passée ;
  2. une publication n'est « confirmée » que si Instagram a renvoyé son lien (permalink) ET, quand la page
     publique est lisible, que la légende y apparaît ;
  3. en cas d'échec (erreur Buffer/Instagram, post disparu, post bloqué en « scheduled » trop longtemps) :
     corrige et reprogramme dans 10 min, au maximum 3 tentatives, SANS DOUBLON (vérifie d'abord la file Buffer,
     retire l'ancien post bloqué seulement s'il n'est pas publié) ;
  4. objectif du jour : au moins 3 publications confirmées (idéalement toutes celles prévues) — alerte sinon.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Brussels")
MAX_ATTEMPTS = 3
STUCK_AFTER = timedelta(minutes=45)      # toujours « scheduled » 45 min après l'heure prévue → bloqué
SENDING_ALERT = timedelta(minutes=120)
DAILY_MIN = 3
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")


def _norm(s: str) -> str:
    return re.sub(r"\W+", " ", html.unescape(s or "")).strip().lower()


def public_check(get, link: str, caption: str) -> str:
    """« visible » (légende trouvée sur la page publique), « absent » (404) ou « inconnu » (page non lisible)."""
    if not link or not link.startswith("https://www.instagram.com/"):
        return "inconnu"
    try:
        r = get(link)
    except Exception:  # noqa: BLE001
        return "inconnu"
    if r is None:
        return "inconnu"
    code, body = r
    if code == 404:
        return "absent"
    m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', body or "")
    if m and _norm(caption)[:40] and _norm(caption)[:40] in _norm(m.group(1)):
        return "visible"
    return "inconnu"


def default_get(url: str):
    import requests
    r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "fr-BE,fr;q=0.9"}, timeout=30,
                     allow_redirects=True)
    if "/accounts/login" in r.url:
        return None
    return r.status_code, r.text


def _due(rec) -> datetime | None:
    try:
        d = datetime.fromisoformat(rec["due"])
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        return None


def _alert(st, msg, log):
    today = datetime.now(TZ).date().isoformat()
    alerts = st.setdefault("alerts", [])
    if not any(a.get("msg") == msg and a.get("date") == today for a in alerts):
        alerts.append({"date": today, "msg": msg})
    log(f"  ⚠️ {msg}")


def _republish(api, st, item, rec, url, now, reason, log) -> bool:
    """Reprogramme un post en échec dans 10 min, sans doublon. Retourne True si une nouvelle tentative est lancée."""
    attempts = int(rec.get("attempts") or 1)
    if attempts >= MAX_ATTEMPTS:
        _alert(st, f"« {item['titre']} » : échec définitif après {attempts} tentatives ({reason}).", log)
        rec["status"] = "failed"
        return False
    key = item["caption"].strip()[:60]
    try:
        queued = api.list_scheduled()
    except Exception as e:  # noqa: BLE001
        _alert(st, f"« {item['titre']} » : file Buffer illisible ({e}), reprise reportée pour éviter un doublon.", log)
        return False
    hit = next((q for q in queued if (q.get("text") or "").strip()[:60] == key and q.get("id") != rec.get("buffer_id")),
               None)
    rec.setdefault("history", []).append({"buffer_id": rec.get("buffer_id"), "status": rec.get("status"),
                                          "reason": reason, "at": now.isoformat(timespec="minutes")})
    if hit:                                     # une copie est déjà programmée : on la reprend, on n'en crée pas
        rec.update(buffer_id=hit["id"], status="scheduled", due=hit.get("dueAt"), link=None)
        log(f"  {item['id']} : copie déjà programmée reprise ({hit.get('dueAt')}), aucun doublon")
        return True
    if item["format"] == "reel":
        r = api.publish("reel", item["caption"], [], url(item["video"]), due_in=10)
    else:
        r = api.publish("carousel", item["caption"], [url(p) for p in item["images"]], due_in=10)
    due = now + timedelta(minutes=10)
    rec.update(buffer_id=r.get("id"), status="scheduled", due=due.isoformat(timespec="minutes"), link=None,
               attempts=attempts + 1, confirmed=None)
    _alert(st, f"« {item['titre']} » : {reason} → corrigé, nouvelle tentative {attempts + 1}/{MAX_ATTEMPTS} "
               f"à {due.astimezone(TZ):%H:%M}.", log)
    return True


def run(api, st: dict, url, now=None, get=default_get, log=print) -> dict:
    from .kit import launch
    now = now or datetime.now(timezone.utc)
    man = launch.manifest()
    done = st.setdefault("launch", {"done": {}}).setdefault("done", {})
    for item in man["posts"]:
        rec = done.get(item["id"])
        if not rec or not rec.get("buffer_id") or rec.get("confirmed") == "instagram" or rec.get("status") == "failed":
            continue
        due = _due(rec)
        if due and due > now and rec.get("status") == "scheduled":
            continue                            # pas encore l'heure
        if rec.get("status") == "sent" and rec.get("confirmed") == "permalink" and rec.get("checks", 0) >= 6:
            continue                            # lien Instagram reçu, page publique illisible depuis le serveur
        try:
            s = api.post_status(rec["buffer_id"]) or {}
        except Exception as e:  # noqa: BLE001
            msg = str(e).lower()
            s = {"status": "missing"} if ("not found" in msg or "introuvable" in msg) else None
            if s is None:
                log(f"  {item['id']} : statut Buffer illisible ({e}), nouvel essai au prochain passage")
                continue
        status = s.get("status") or "missing"
        rec["status"] = status
        if status == "sent":
            rec["link"] = s.get("externalLink") or rec.get("link")
            if not rec["link"]:
                sent = datetime.fromisoformat((s.get("sentAt") or now.isoformat())[:19]).replace(tzinfo=timezone.utc)
                if now - sent > timedelta(minutes=60):
                    _alert(st, f"« {item['titre']} » : envoyé par Buffer mais aucun lien Instagram après 1 h.", log)
                continue
            vis = public_check(get, rec["link"], item["caption"])
            rec["checks"] = int(rec.get("checks") or 0) + 1
            if vis == "visible":
                rec["confirmed"], rec["verified_at"] = "instagram", now.isoformat(timespec="minutes")
                log(f"  ✅ {item['id']} : visible sur Instagram {rec['link']}")
            elif vis == "absent":
                rec["confirmed"] = None
                _alert(st, f"« {item['titre']} » : lien {rec['link']} introuvable sur Instagram (404).", log)
            else:
                rec["confirmed"] = "permalink"
                log(f"  ✅ {item['id']} : lien Instagram reçu {rec['link']} (page publique non lisible depuis le serveur)")
        elif status in ("error", "missing"):
            _republish(api, st, item, rec, url, now, "refusé par Buffer/Instagram" if status == "error"
                       else "disparu de la file Buffer", log)
        elif status == "scheduled" and due and now - due > STUCK_AFTER:
            if api.cancel_one(rec["buffer_id"]):
                _republish(api, st, item, rec, url, now, "bloqué dans Buffer", log)
        elif status == "sending" and due and now - due > SENDING_ALERT:
            _alert(st, f"« {item['titre']} » : toujours « en cours d'envoi » 2 h après l'heure prévue.", log)
        done[item["id"]] = rec
    return summary(st, now, log)


def summary(st: dict, now=None, log=print) -> dict:
    """Bilan du jour (heure de Bruxelles) : publications confirmées, en attente, en échec."""
    from .kit import launch
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(TZ).date()
    done = (st.get("launch") or {}).get("done") or {}
    out = {"date": today.isoformat(), "at": now.isoformat(timespec="minutes"), "confirmed": [], "pending": [], "failed": []}
    for item in launch.manifest()["posts"]:
        rec = done.get(item["id"]) or {}
        d = _due(rec) if rec.get("due") else None
        if rec.get("confirmed") and rec.get("link"):
            vd = datetime.fromisoformat(rec.get("verified_at") or rec.get("due") or now.isoformat())
            if (d and d.astimezone(TZ).date() == today) or (vd.astimezone(TZ).date() == today):
                out["confirmed"].append({"id": item["id"], "link": rec["link"], "how": rec["confirmed"]})
        elif d and d.astimezone(TZ).date() == today:
            (out["failed"] if rec.get("status") == "failed" else out["pending"]).append(
                {"id": item["id"], "status": rec.get("status"), "due": rec.get("due")})
    local = now.astimezone(TZ)
    if local.hour >= 21 and len(out["confirmed"]) < DAILY_MIN:
        _alert(st, f"Objectif du jour non atteint : {len(out['confirmed'])}/{DAILY_MIN} publications confirmées.", log)
    st["watchdog"] = out
    log(f"Bilan {today} : {len(out['confirmed'])} confirmée(s), {len(out['pending'])} en attente, "
        f"{len(out['failed'])} en échec")
    for c in out["confirmed"]:
        log(f"  • {c['id']} → {c['link']}")
    return out

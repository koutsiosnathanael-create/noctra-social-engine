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


def _page_check(get, url: str, caption: str) -> str:
    try:
        r = get(url)
    except Exception:  # noqa: BLE001
        return "inconnu"
    if r is None:
        return "inconnu"
    code, body = r
    if code == 404:
        return "absent"
    key = _norm(caption)[:40]
    m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', body or "")
    if key and m and key in _norm(m.group(1)):
        return "visible"
    if key and "/embed" in url and key in _norm(re.sub(r"<[^>]+>", " ", body or "")):
        return "visible"               # page d'intégration publique : la légende y est affichée
    return "inconnu"


def public_check(get, link: str, caption: str) -> str:
    """« visible » (légende trouvée sur la page publique ou sa version intégrable), « absent » (404 sur les deux)
    ou « inconnu » (pages non lisibles depuis le serveur)."""
    if not link or not link.startswith("https://www.instagram.com/"):
        return "inconnu"
    a = _page_check(get, link, caption)
    if a == "visible":
        return a
    b = _page_check(get, link.rstrip("/") + "/embed/captioned/", caption)
    if b == "visible":
        return b
    return "absent" if a == b == "absent" else "inconnu"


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


def _republish(api, st, item, rec, url, now, reason, log, stuck=False) -> bool:
    """Reprogramme un post en échec dans 10 min, sans doublon. Retourne True si une nouvelle tentative est lancée."""
    attempts = int(rec.get("attempts") or 1)
    if attempts >= MAX_ATTEMPTS:
        _alert(st, f"« {item['titre']} » : échec définitif après {attempts} tentatives ({reason}).", log)
        rec["status"] = "failed"
        return False
    from .kit import launch
    from .preflight import post_problems
    probs = post_problems(item, launch.manifest()["posts"])
    if probs:                                   # jamais de relance d'un contenu non conforme
        _alert(st, f"« {item['titre']} » : relance bloquée par le contrôle qualité ({'; '.join(probs)[:200]}).", log)
        rec["status"] = "blocked"
        return False
    key = item["caption"].strip()[:60]
    try:                                        # statut réel de TOUTES les publications de la chaîne avant de relancer
        try:
            posts = api.list_posts()
        except Exception:  # noqa: BLE001  (repli : file programmée + statut de chaque copie connue)
            posts = api.list_scheduled()
        if rec.get("status") == "error" and rec.get("buffer_id"):
            again = api.post_status(rec["buffer_id"]) or {}
            if again.get("status") in ("sent", "sending", "scheduled"):
                rec["status"], rec["link"] = again["status"], again.get("externalLink") or rec.get("link")
                log(f"  {item['id']} : statut réel « {again['status']} » au second contrôle, aucune relance")
                return False
    except Exception as e:  # noqa: BLE001
        _alert(st, f"« {item['titre']} » : statut Buffer illisible ({e}), relance reportée pour éviter un doublon.", log)
        return False
    hit = next((q for q in posts if (q.get("text") or "").strip()[:60] == key and q.get("id") != rec.get("buffer_id")
                and q.get("status") in ("scheduled", "sending", "sent", None)), None)
    if stuck and not api.cancel_one(rec["buffer_id"]):
        log(f"  {item['id']} : le post n'est plus « programmé » (publication en cours ?), aucune relance")
        return False
    rec.setdefault("history", []).append({"buffer_id": rec.get("buffer_id"), "status": rec.get("status"),
                                          "reason": reason, "at": now.isoformat(timespec="minutes")})
    if hit:                                     # une copie existe déjà (programmée ou publiée) : on la reprend
        rec.update(buffer_id=hit["id"], status=hit.get("status") or "scheduled", due=hit.get("dueAt") or rec.get("due"),
                   link=hit.get("externalLink"))
        log(f"  {item['id']} : copie existante reprise ({hit.get('status')}), aucun doublon")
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


def _record(st, item, rec, s, now):
    """Inscrit la publication confirmée dans l'historique (statistiques, rapport, anti-doublon) — une seule fois."""
    key = f"launch-{item['id']}"
    pub = st.setdefault("published", [])
    hit = next((p for p in pub if p.get("key") == key), None)
    sent = datetime.fromisoformat((s.get("sentAt") or now.isoformat())[:19]).replace(tzinfo=timezone.utc).astimezone(TZ)
    if hit:
        hit.update(id=rec["buffer_id"], link=rec.get("link"))
        return
    pub.append({"kind": "post", "key": key, "base_key": key, "theme": "lancement", "sector": None,
                "format": item["format"], "title": item["titre"], "text": item["caption"][:200], "fingerprint": key,
                "images": item.get("images") or [item.get("cover")], "video": item.get("video"),
                "date": sent.date().isoformat(), "slot": sent.strftime("%H:%M"), "platform": "instagram",
                "id": rec["buffer_id"], "dry_run": False, "metrics": {}, "leads": 0, "link": rec.get("link")})


def audit(st: dict, now=None, log=print) -> list[str]:
    """Une fois par jour : contrôle qualité de toutes les publications encore à venir (sans les modifier)."""
    from .kit import launch
    from .preflight import post_problems
    now = now or datetime.now(timezone.utc)
    day = now.astimezone(TZ).date().isoformat()
    if st.get("audit_day") == day:
        return []
    man = launch.manifest()["posts"]
    done = (st.get("launch") or {}).get("done") or {}
    found = []
    for item in man:
        if (done.get(item["id"]) or {}).get("status") == "sent":
            continue
        probs = post_problems(item, man)
        if probs:
            found.append(item["id"])
            _alert(st, f"Contrôle qualité : « {item['titre']} » non conforme ({'; '.join(probs)[:200]}).", log)
    st["audit_day"] = day
    log(f"Audit qualité du jour : {len(man)} publication(s) contrôlée(s), {len(found)} anomalie(s)")
    return found


def run(api, st: dict, url, now=None, get=default_get, log=print, allow_retry=True) -> dict:
    from .kit import launch
    now = now or datetime.now(timezone.utc)
    man = launch.manifest()
    done = st.setdefault("launch", {"done": {}}).setdefault("done", {})
    for item in man["posts"]:
        rec = done.get(item["id"])
        if not rec or not rec.get("buffer_id") or rec.get("confirmed") == "instagram" or rec.get("status") in ("failed", "blocked"):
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
            _record(st, item, rec, s, now)
            if vis == "visible":
                rec["confirmed"], rec["verified_at"] = "instagram", now.isoformat(timespec="minutes")
                log(f"  ✅ {item['id']} : visible sur Instagram {rec['link']}")
            elif vis == "absent":
                rec["confirmed"] = None
                _alert(st, f"« {item['titre']} » : lien {rec['link']} introuvable sur Instagram (404).", log)
            else:
                rec["confirmed"] = "permalink"
                log(f"  ✅ {item['id']} : lien Instagram reçu {rec['link']} (page publique non lisible depuis le serveur)")
        elif status in ("error", "missing", "scheduled", "sending") and not allow_retry:
            if status in ("error", "missing"):
                _alert(st, f"« {item['titre']} » : {status} — relance suspendue (mode prudent).", log)
        elif status in ("error", "missing"):
            _republish(api, st, item, rec, url, now, "refusé par Buffer/Instagram" if status == "error"
                       else "disparu de la file Buffer", log)
        elif status == "scheduled" and due and now - due > STUCK_AFTER:
            _republish(api, st, item, rec, url, now, "bloqué dans Buffer", log, stuck=True)
        elif status == "sending" and due and now - due > SENDING_ALERT:
            _alert(st, f"« {item['titre']} » : toujours « en cours d'envoi » 2 h après l'heure prévue.", log)
        done[item["id"]] = rec
    audit(st, now, log)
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
    planned = len(out["confirmed"]) + len(out["pending"]) + len(out["failed"])
    # 19/12/2026 : le rythme devient 1 Reel + 1 Story par jour (Studio V7) ; l'objectif « 3 par jour » ne vaut plus
    # que pour les journées où d'anciens contenus du kit de lancement étaient programmés.
    if local.hour >= 21 and planned and len(out["confirmed"]) < min(DAILY_MIN, planned):
        _alert(st, f"Objectif du jour non atteint : {len(out['confirmed'])}/{DAILY_MIN} publications confirmées.", log)
    st["watchdog"] = out
    log(f"Bilan {today} : {len(out['confirmed'])} confirmée(s), {len(out['pending'])} en attente, "
        f"{len(out['failed'])} en échec")
    for c in out["confirmed"]:
        log(f"  • {c['id']} → {c['link']}")
    return out

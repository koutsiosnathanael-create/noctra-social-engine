"""Publication quotidienne du Studio (mise en production V7, validée par Nathanael le 19/12/2026).

Un Reel premium par jour + une Story, uniquement à partir des contenus APPROUVÉS (verrou gate.py) :
  * choix du contenu : répartition éditoriale cible (50 % démonstrations, 20 % avant/après, 20 % conseils,
    10 % offre), jamais deux fois de suite le même format ni la même famille de mise en scène, jamais deux fois
    le même film ;
  * anti-doublon : un seul Reel par jour (état + lecture de la file Buffer avant tout envoi) ;
  * suivi : statut réel Buffer, lien Instagram, relance sans doublon (3 tentatives au maximum) ;
  * stock : alerte quand il reste moins de 3 contenus approuvés ; stock vide → rien n'est publié
    (« plutôt rien que du médiocre »), alerte dans le rapport.

Appelé à chaque passage de la garde (engine/main.py → cmd_watch), qui tourne en continu sur GitHub Actions :
aucun ordinateur allumé n'est nécessaire. Arrêt d'urgence : data/PAUSE, variable PUBLISHING_PAUSED ou « STOP »
sur l'issue des rapports (engine/pause.py), et config studio_v6.publication_auto: false.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import gate
from .render import catalog

TZ = ZoneInfo("Europe/Brussels")
MAX_ATTEMPTS = 3
STOCK_ALERT = 3


def _sd(st: dict) -> dict:
    sd = st.setdefault("studio", {})
    sd.setdefault("programmes", {})
    sd.setdefault("jours", {})
    sd.setdefault("historique", [])
    return sd


def _alert(st, msg, log):
    day = datetime.now(TZ).date().isoformat()
    al = st.setdefault("alerts", [])
    if not any(a.get("msg") == msg and a.get("date") == day for a in al):
        al.append({"date": day, "msg": msg})
    log(f"  ⚠️ {msg}")


def video(fid: str) -> str:
    return f"docs/studio/noctra-{fid}.mp4"


def story_image(fid: str) -> str:
    return f"docs/studio/noctra-{fid}-story.jpg"


def stock(st: dict, films: dict | None = None) -> list[str]:
    """Films approuvés (vidéo + Story) et jamais publiés."""
    films = films or catalog()
    done = {h["film"] for h in _sd(st)["historique"]}
    return [fid for fid in films if fid not in done and gate.check(video(fid))[0] and gate.check(story_image(fid))[0]]


def reserve(st: dict, cfg: dict, left: int, log=print) -> dict:
    """Réserve permanente : objectif 30 jours ; sous 21 jours, un lot de nouveaux contenus est demandé à l'avance."""
    sv = cfg.get("studio_v6") or {}
    cible, seuil, lot = int(sv.get("reserve_cible_jours", 30)), int(sv.get("renouvellement_sous_jours", 21)), int(sv.get("lot_taille", 10))
    r = {"jours": left, "cible": cible, "seuil": seuil, "lot_demande": left < seuil, "a_produire": max(0, min(lot, cible - left))}
    _sd(st)["reserve"] = r
    if r["lot_demande"]:
        _alert(st, f"Studio : réserve à {left} jour(s) (objectif {cible}) — prochain lot de {r['a_produire']} contenus à produire et valider.", log)
    return r


def choose(st: dict, cfg: dict, films: dict | None = None) -> str | None:
    films = films or catalog()
    avail = stock(st, films)
    if not avail:
        return None
    hist = _sd(st)["historique"]
    target = (cfg.get("studio_v6") or {}).get("repartition") or {"demonstration": .5, "avant-apres": .2, "conseils": .2, "offre": .1}
    n = len(hist) + 1
    counts = {k: sum(1 for h in hist if h.get("format") == k) for k in target}
    last_fmt = hist[-1]["format"] if hist else None
    last_fam = {h.get("famille") for h in hist[-2:]}
    order = list(films)

    def score(fid):
        f = films[fid]
        deficit = target.get(f["format"], 0) * n - counts.get(f["format"], 0)
        return (f["format"] != last_fmt, f.get("famille") not in last_fam, round(deficit, 3), -order.index(fid))
    return max(avail, key=score)


def run(api, st: dict, cfg: dict, url, now: datetime | None = None, log=print) -> dict | None:
    """Programme le Reel du jour (et sa Story) si l'heure est venue et que rien n'est encore parti aujourd'hui."""
    from .. import pause
    sv = cfg.get("studio_v6") or {}
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(TZ)
    day = local.date().isoformat()
    sd = _sd(st)
    if not sv.get("publication_auto"):
        log("Studio : publication automatique désactivée (config studio_v6.publication_auto).")
        return None
    if pause.is_paused():
        log("Studio : arrêt d'urgence actif, aucune programmation.")
        return None
    if day in sd["jours"]:
        return None                                            # anti-doublon : déjà fait aujourd'hui
    h, m = map(int, str(sv.get("creneau", "12:20")).split(":"))
    if (local.hour, local.minute) < (h, m) or local.hour >= 21:
        return None
    films = catalog()
    fid = choose(st, cfg, films)
    left = len(stock(st, films))
    if not fid:
        _alert(st, "Studio : plus aucun Reel approuvé en stock — aucun nouveau Reel aujourd'hui. "
                   "De nouveaux contenus doivent être validés par Nathanael.", log)
        # filet de sécurité : la Story d'un Reel déjà publié (contenu validé), jamais la même avant 21 jours
        last = sd.setdefault("rediffusions", {})
        olds = [h["film"] for h in sd["historique"] if gate.check(story_image(h["film"]))[0]
                and (not last.get(h["film"]) or (local.date() - datetime.fromisoformat(last[h["film"]]).date()).days >= 21)]
        if olds:
            old = min(olds, key=lambda f: last.get(f, ""))
            story = api.story(image_url=url(story_image(old)), due_in=3)
            last[old] = day
            sd["programmes"][f"{old}-story-{day}"] = {"buffer_id": story.get("id"), "approuve": True, "type": "story", "film": old,
                                                    "jour": day, "status": story.get("status") or "scheduled", "attempts": 1,
                                                    "due": story.get("dueAt") or (now + timedelta(minutes=3)).isoformat()}
            sd["jours"][day] = {"film": None, "raison": "stock vide", "story_rediffusion": old}
            log(f"  Studio : stock vide → Story de rediffusion « {old} »")
        else:
            sd["jours"][day] = {"film": None, "raison": "stock vide"}
        return None
    if left - 1 < STOCK_ALERT:
        _alert(st, f"Studio : stock bas — {left - 1} contenu(s) approuvé(s) restant(s) après aujourd'hui.", log)
    reserve(st, cfg, left - 1, log)
    f = films[fid]
    caption = f["legende"].strip()
    key = caption[:60]
    try:                                                       # anti-doublon : une copie existe déjà dans Buffer ?
        existing = next((p for p in api.list_posts() if (p.get("text") or "").strip()[:60] == key), None)
    except Exception as e:  # noqa: BLE001
        _alert(st, f"Studio : file Buffer illisible ({str(e)[:120]}), programmation reportée au prochain passage.", log)
        return None
    if existing:
        reel = {"id": existing["id"], "status": existing.get("status"), "dueAt": existing.get("dueAt")}
        log(f"  Studio : « {fid} » déjà présent dans Buffer ({existing.get('status')}), repris sans doublon")
    else:
        gate.require([video(fid)])
        reel = api.publish("reel", caption, [], url(video(fid)), due_in=3)
    sd["programmes"][fid] = {"buffer_id": reel.get("id"), "approuve": True, "type": "reel", "film": fid, "jour": day,
                             "due": reel.get("dueAt") or (now + timedelta(minutes=3)).isoformat(), "status": reel.get("status") or "scheduled",
                             "attempts": 1, "link": None}
    story = None
    try:
        gate.require([story_image(fid)])
        story = api.story(image_url=url(story_image(fid)), due_in=240)   # la Story suit le Reel dans l'après-midi
        sd["programmes"][f"{fid}-story"] = {"buffer_id": story.get("id"), "approuve": True, "type": "story", "film": fid,
                                            "jour": day, "status": story.get("status") or "scheduled", "attempts": 1,
                                            "due": story.get("dueAt") or (now + timedelta(minutes=240)).isoformat()}
    except Exception as e:  # noqa: BLE001
        _alert(st, f"Studio : Story du jour non programmée ({str(e)[:160]}).", log)
    sd["jours"][day] = {"film": fid, "reel": reel.get("id"), "story": (story or {}).get("id")}
    sd["historique"].append({"film": fid, "jour": day, "format": f["format"], "famille": f.get("famille"),
                             "secteur": f.get("secteur"), "musique": f.get("musique")})
    log(f"  🎬 Studio : Reel « {f['couverture']['titre']} » programmé ({reel.get('id')}) + Story")
    return sd["jours"][day]


def follow(api, st: dict, url, now: datetime | None = None, log=print) -> None:
    """Statut réel de chaque programmation du Studio ; relance sans doublon en cas d'échec."""
    now = now or datetime.now(timezone.utc)
    sd = _sd(st)
    films = None
    for k, rec in sd["programmes"].items():
        if rec.get("status") in ("sent", "failed") and (rec.get("link") or rec.get("type") == "story" or rec.get("status") == "failed"):
            continue
        try:
            due = datetime.fromisoformat(str(rec.get("due")).replace("Z", "+00:00"))
        except ValueError:
            due = now
        if due > now:
            continue
        try:
            s = api.post_status(rec["buffer_id"]) or {}
        except Exception as e:  # noqa: BLE001
            log(f"  Studio {k} : statut illisible ({str(e)[:100]}), nouvel essai au prochain passage")
            continue
        status = s.get("status") or "missing"
        rec["status"] = status
        if status == "sent":
            rec["link"] = s.get("externalLink") or rec.get("link")
            if rec["type"] == "reel" and not any(p.get("key") == f"studio-{rec['film']}" for p in st.setdefault("published", [])):
                films = films or catalog()
                f = films.get(rec["film"], {})
                st["published"].append({"kind": "post", "key": f"studio-{rec['film']}", "base_key": f"studio-{rec['film']}",
                                        "theme": f.get("format"), "sector": f.get("secteur"), "format": "reel",
                                        "title": (f.get("couverture") or {}).get("titre"), "text": (f.get("legende") or "")[:200],
                                        "fingerprint": f"studio-{rec['film']}", "images": [f"docs/studio/noctra-{rec['film']}-couverture.jpg"],
                                        "video": video(rec["film"]), "date": rec["jour"], "slot": "studio", "platform": "instagram",
                                        "id": rec["buffer_id"], "dry_run": False, "metrics": {}, "leads": 0, "link": rec["link"]})
            continue
        if status in ("error", "missing") or (status == "scheduled" and now - due > timedelta(minutes=90)):
            if int(rec.get("attempts") or 1) >= MAX_ATTEMPTS:
                rec["status"] = "failed"
                _alert(st, f"Studio : « {k} » en échec définitif après {rec['attempts']} tentatives.", log)
                continue
            if status == "scheduled" and not api.cancel_one(rec["buffer_id"]):
                continue
            films = films or catalog()
            f = films[rec["film"]]
            if rec["type"] == "reel":
                r = api.publish("reel", f["legende"].strip(), [], url(video(rec["film"])), due_in=10)
            else:
                r = api.story(image_url=url(story_image(rec["film"])), due_in=10)
            rec.setdefault("history", []).append({"buffer_id": rec["buffer_id"], "status": status, "at": now.isoformat(timespec="minutes")})
            rec.update(buffer_id=r.get("id"), status="scheduled", attempts=int(rec.get("attempts") or 1) + 1,
                       due=(now + timedelta(minutes=10)).isoformat())
            _alert(st, f"Studio : « {k} » {status} → relancé (tentative {rec['attempts']}/{MAX_ATTEMPTS}).", log)

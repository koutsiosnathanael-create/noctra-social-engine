"""NOCTRA SOCIAL ENGINE — Instagram uniquement.

Commandes :
  python -m engine.main veille        # tendances + concurrents (flux publics) → nouveaux sujets validés
  python -m engine.main prepare       # choisit le contenu + le créneau du jour, fabrique Reel/carrousel + story, contrôle qualité
  python -m engine.main publish       # publie si c'est le bon créneau (ou PUBLISH_NOW=true) et sans arrêt d'urgence
  python -m engine.main daily-report  # statistiques, visites du profil, demandes de maquette, optimisation, rapports
  python -m engine.main weekly-report # bilan de la semaine
  python -m engine.main token         # renouvelle le jeton Instagram (60 jours) si besoin
  python -m engine.main doctor        # permissions, sécurité, persistance
  python -m engine.main dashboard | cleanup | local
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import (brand, dashboard, demo, generator, ig_token, leads, optimizer, pause, qc, reel, report, schedule, slides,
               story, topic_factory, trends)
from .http import Http, SpendGuardError
from .publishers.buffer import Buffer, BufferError
from .publishers.instagram import Instagram

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MEDIA = ROOT / "docs" / "media"
STATE = DATA / "state.json"
BACKUP = DATA / "state.backup.json"
PENDING = DATA / "pending.json"
TZ = ZoneInfo("Europe/Brussels")


def load_cfg() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    if cfg.get("spending_cap_eur", 0) != 0:
        raise SpendGuardError("Plafond de dépenses différent de 0 € : exécution bloquée.")
    env = os.environ.get("DRY_RUN")
    if env is not None:
        cfg["publishing"]["dry_run"] = env.lower() in ("1", "true", "yes")
    return cfg


# --- persistance : écriture atomique + somme de contrôle + sauvegarde -----------------------------
def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_state() -> dict:
    for f in (STATE, BACKUP):
        if f.exists():
            try:
                st = json.loads(f.read_text(encoding="utf-8"))
                chk = st.pop("_checksum", None)
                if chk and chk != _digest(st):
                    raise ValueError("somme de contrôle invalide")
                if f is BACKUP:
                    st.setdefault("alerts", []).append({"date": today().isoformat(),
                                                        "msg": "state.json illisible : restauré depuis la sauvegarde."})
                return st
            except (ValueError, json.JSONDecodeError):
                continue
    return {"published": [], "simulations": [], "runs": []}


def save_state(st: dict):
    DATA.mkdir(exist_ok=True)
    body = {k: v for k, v in st.items() if k != "_checksum"}
    payload = json.dumps({**body, "_checksum": _digest(body)}, ensure_ascii=False, indent=2)
    if STATE.exists():
        shutil.copyfile(STATE, BACKUP)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, STATE)


def now() -> datetime:
    if os.environ.get("ENGINE_NOW"):
        return datetime.fromisoformat(os.environ["ENGINE_NOW"]).replace(tzinfo=TZ)
    return datetime.now(TZ)


def today() -> date:
    if os.environ.get("ENGINE_TODAY"):
        return date.fromisoformat(os.environ["ENGINE_TODAY"])
    return now().date()


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]


# ---------------------------------------------------------------------------------------------
def _render(post, cfg, folder: Path):
    if folder.exists():
        shutil.rmtree(folder)
    if post.format == "reel":
        vid = reel.render_reel(post, folder)
        return [folder / "cover.jpg"], vid
    if post.format == "demo":
        return demo.render_demo(post, cfg, folder), None
    return slides.render_post(post, cfg, folder), None


def day_strategy(cfg, d) -> dict:
    """Stratégie du jour : multiplicateurs généraux × ligne éditoriale de la semaine (lundi avant/après, etc.)."""
    base = dict(cfg.get("strategy", {}).get("instagram") or {})
    wd = (base.get("weekday") or {}).get(d.weekday()) or (base.get("weekday") or {}).get(str(d.weekday())) or {}
    out = {}
    for k in ("formats", "themes"):
        m = dict(base.get(k) or {})
        for key, v in (wd.get(k) or {}).items():
            m[key] = m.get(key, 1.0) * v
        out[k] = m
    return out


def cmd_prepare(cfg, st) -> dict | None:
    d = today()
    from .kit import launch
    if not cfg["publishing"]["dry_run"] and launch.in_progress(st):
        print("Lancement Instagram en cours : pas de contenu quotidien aujourd'hui (la grille de lancement reste intacte).")
        return None
    if not (cfg.get("strategy") or {}).get("daily_v5_ready", False):
        # Direction artistique V5 = standard permanent : l'ancien générateur quotidien est désactivé
        # tant que ses gabarits V5 ne sont pas livrés et validés (aucun retour aux anciens visuels).
        print("Contenu quotidien : en attente des gabarits V5 (aucun ancien visuel n'est produit).")
        return None
    dry = cfg["publishing"]["dry_run"]
    force_fmt = os.environ.get("FORCE_FORMAT", "").strip().lower()
    if PENDING.exists():
        pend = json.loads(PENDING.read_text(encoding="utf-8"))
        if pend["date"] == d.isoformat() and (not force_fmt or pend["post"].get("format") == force_fmt):
            if os.environ.get("STORY_ONLY", "").lower() in ("1", "true", "yes") and (pend.get("story") or {}).get("variant") != "offer":
                folder = ROOT / Path(pend["post"]["images"][0]).parent
                sp = story.render_story(None, "offer", None, folder / "story")   # Story seule : jamais de « Nouveau post »
                pend["story"] = {"kind": "story", "image": str(sp.relative_to(ROOT)), "variant": "offer",
                                 "qc": qc.check_image(sp, (1080, 1920))}
                PENDING.write_text(json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")
            print("Contenu du jour déjà préparé.")
            return pend
    if not dry and any(p["date"] == d.isoformat() and p.get("kind", "post") == "post" for p in st["published"]):
        print("Déjà publié aujourd'hui.")
        return None
    pool = st["published"] + (st.get("simulations", []) if dry else [])
    hist = {"published": [p for p in pool if p.get("kind", "post") == "post"]}
    weights = optimizer.compute_weights(st, cfg)
    rng = random.Random(f"{d.isoformat()}-{len(st['published'])}")
    try:
        post = generator.choose(hist, cfg, d, rng, weights, day_strategy(cfg, d))
    except generator.StockExhausted as e:
        st.setdefault("alerts", []).append({"date": d.isoformat(), "msg": str(e)})
        print(f"Pas de publication aujourd'hui : {e}")
        return None
    if force_fmt == "reel" and post.format != "reel":
        post = generator.as_reel(post)
    elif force_fmt == "carousel" and post.format not in ("carousel", "demo"):
        post = generator.as_carousel(post)
    brand.OVERFLOWS.clear()
    folder = MEDIA / f"{d.isoformat()}-{slug(post.key)}"
    images, vid = _render(post, cfg, folder)
    caption = generator.captions(post, cfg, prompt_index=len(hist["published"]))["instagram"]
    job = {"kind": "post", "key": post.key, "base_key": post.key.split("#")[0], "theme": post.theme, "sector": post.sector,
           "format": post.format, "title": post.title, "text": post.text(), "fingerprint": post.fingerprint(),
           "caption": caption, "images": [str(p.relative_to(ROOT)) for p in images],
           "video": str(vid.relative_to(ROOT)) if vid else None,
           "cover": str((folder / "cover.jpg").relative_to(ROOT)) if vid else None}
    job["qc"] = qc.run(job, cfg, ROOT)
    pend = {"date": d.isoformat(), "slot": schedule.choose_slot(st, cfg, d), "post": job}
    if cfg["instagram"].get("stories"):
        kind = "teaser" if d.toordinal() % 3 else "offer"     # 2 jours sur 3 : teaser du post, sinon l'offre
        if os.environ.get("STORY_ONLY", "").lower() in ("1", "true", "yes"):
            kind = "offer"
        sp = story.render_story(post, kind, ROOT / (job["cover"] or job["images"][0]), folder / "story")
        pend["story"] = {"kind": "story", "image": str(sp.relative_to(ROOT)), "variant": kind,
                         "qc": qc.check_image(sp, (1080, 1920))}
    PENDING.write_text(json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")
    status = "✅ QC ok" if not job["qc"] else "⛔ QC : " + "; ".join(job["qc"])
    print(f"Instagram [{post.format}] {post.title} — créneau {pend['slot']} — {status}")
    return pend


def _public_url(rel: str) -> str:
    base = os.environ.get("MEDIA_BASE_URL", "").rstrip("/")
    return f"{base}/{Path(rel).relative_to('docs').as_posix()}" if base else rel


def cmd_publish(cfg, st, log: list) -> list[dict]:
    from .kit import launch
    if not cfg["publishing"]["dry_run"] and launch.in_progress(st) and os.environ.get("BUFFER_API_KEY"):
        if pause.is_paused():
            print("⏸️  Arrêt d'urgence actif : lancement suspendu.")
            cmd_stop(cfg, st, log, reason="arrêt d'urgence")
            return []
        cmd_launch(cfg, st, log, "advance")
        return []
    if not PENDING.exists():
        print("Aucun contenu en attente.")
        return []
    pend = json.loads(PENDING.read_text(encoding="utf-8"))
    dry = cfg["publishing"]["dry_run"]
    force = os.environ.get("PUBLISH_NOW", "").lower() in ("1", "true", "yes")
    slot_now = schedule.current_slot(cfg, now().strftime("%H:%M"))
    if not force and not dry and slot_now != pend["slot"]:
        print(f"Créneau du jour : {pend['slot']} (exécution actuelle : {slot_now or 'hors créneau'}). Rien à faire.")
        return []
    why = pause.is_paused()
    if why:
        print(f"⏸️  Publication suspendue ({why}).")
        cmd_stop(cfg, st, log, reason=why)
        st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Publication suspendue : {why}."})
        return []
    env = os.environ
    http = Http(dry_run=dry, log=log)
    if cfg.get("publisher", "buffer") == "buffer":
        key = env.get("BUFFER_API_KEY")
        if not dry and not key:
            pend["post"]["result"] = {"skipped": "Buffer non connecté (secret BUFFER_API_KEY absent)"}
            PENDING.write_text(json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")
            return []
        api = Buffer(http, key or "SIMULATION", env.get("BUFFER_ORG_ID") or ("ORG" if dry else None),
                     env.get("BUFFER_CHANNEL_ID") or ("CHANNEL" if dry else None), st.setdefault("buffer_budget", {}))
    else:
        tok, ig = env.get("IG_ACCESS_TOKEN"), env.get("IG_USER_ID")
        if not dry and not (tok and ig):
            pend["post"]["result"] = {"skipped": "compte Instagram non connecté"}
            PENDING.write_text(json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")
            return []
        api = Instagram(http, ig or "SIMULATION", tok or "SIMULATION")
    if not dry and not env.get("MEDIA_BASE_URL"):
        raise RuntimeError("MEDIA_BASE_URL manquant : les médias doivent être publics.")
    done = []
    story_only = env.get("STORY_ONLY", "").lower() in ("1", "true", "yes")
    for key in ("post", "story"):
        job = pend.get(key)
        if story_only and key == "post":
            continue
        if not job or (job.get("result") or {}).get("id"):
            continue
        if job["qc"]:
            job["result"] = {"blocked": "contrôle qualité : " + "; ".join(job["qc"])}
            continue
        if key == "story" and not story_only and not (pend["post"].get("result") or {}).get("id"):
            continue                                         # la story suit toujours le post
        try:
            if key == "post":
                imgs = [_public_url(p) for p in job["images"]]
                vid = _public_url(job["video"]) if job["video"] else None
                if not dry:
                    http.wait_until_public(vid or imgs[-1])
                fmt = "carousel" if job["format"] == "demo" else job["format"]
                r = api.publish(fmt, job["caption"], imgs, vid, _public_url(job["cover"]) if job.get("cover") else None)
            else:
                url = _public_url(job["image"])
                if not dry:
                    http.wait_until_public(url)
                r = api.story(image_url=url)
            job["result"] = r
            print(f"  {key} : {'simulé' if dry else 'publié'} ({r.get('id')})")
        except Exception as e:  # noqa: BLE001
            job["result"] = {"error": str(e)[:300]}
            print(f"  {key} : ÉCHEC — {e}")
            if key == "story" and "STORIES" in str(e).upper():
                st.setdefault("alerts", []).append({"date": today().isoformat(),
                                                    "msg": "Story refusée : passez le compte en « Professionnel – Entreprise » (les comptes Créateur ne peuvent pas publier de story via l'API)."})
            continue
        entry = {k: job.get(k) for k in ("kind", "key", "base_key", "theme", "sector", "format", "title", "text",
                                         "fingerprint", "images", "video")}
        if key == "story":
            entry.update({"key": f"story-{pend['date']}", "format": "story", "title": f"Story ({job['variant']})",
                          "images": [job["image"]]})
        entry.update({"date": pend["date"], "slot": pend["slot"], "platform": "instagram", "id": r.get("id"),
                      "dry_run": dry, "metrics": {}, "leads": 0})
        (st.setdefault("simulations", []) if dry else st["published"]).append(entry)
        done.append(entry)
    st["simulations"] = st.get("simulations", [])[-180:]
    st.setdefault("days", {})[pend["date"]] = {k: (pend.get(k) or {}).get("result") for k in ("post", "story")}
    retry = any("error" in ((pend.get(k) or {}).get("result") or {}) for k in ("post", "story"))
    if retry and not dry:
        PENDING.write_text(json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        PENDING.unlink()
    return done


def cmd_analytics(cfg, st, log: list):
    env = os.environ
    if cfg.get("publisher", "buffer") == "buffer":
        if not env.get("BUFFER_API_KEY"):
            return
        api = Buffer(Http(dry_run=False, log=log), env["BUFFER_API_KEY"], env.get("BUFFER_ORG_ID"),
                     env.get("BUFFER_CHANNEL_ID"), st.setdefault("buffer_budget", {}))
        cutoff = today() - timedelta(days=30)
        ids = [p["id"] for p in st["published"] if p.get("id") and date.fromisoformat(p["date"]) >= cutoff]
        try:
            res = api.metrics_many(ids)
        except BufferError as e:
            st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Statistiques Buffer : {e}"})
            return
        for p in st["published"]:
            if p.get("id") in res:
                p["metrics"] = res[p["id"]]
                p["metrics_at"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
        return
    if not env.get("IG_ACCESS_TOKEN"):
        return
    api = Instagram(Http(dry_run=False, log=log), env.get("IG_USER_ID", "me"), env["IG_ACCESS_TOKEN"])
    cutoff = today() - timedelta(days=28)
    for p in st["published"]:
        if p.get("id") and date.fromisoformat(p["date"]) >= cutoff:
            p["metrics"] = api.metrics(p["id"], p["format"])
            p["metrics_at"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
    acc = api.account_insights()
    st["account"] = acc
    st.setdefault("account_daily", {})[today().isoformat()] = {k: v for k, v in acc.items() if k != "online_followers"}
    st["account_daily"] = dict(sorted(st["account_daily"].items())[-120:])


def cmd_veille(cfg, st):
    t = trends.fetch(cfg)
    r = topic_factory.run(today(), per_run=cfg.get("topics", {}).get("per_run", 4))
    st["veille"] = {"date": today().isoformat(), "sources": t["counts"], "errors": t["errors"],
                    "keywords": t["keywords"][:10], "competitor_keywords": t["competitor_keywords"][:10],
                    "hooks": t["hooks"], "added": r["added"], "rejected": r["rejected"], "approved_total": r["total_approved"]}
    print(f"Veille : {sum(t['counts'].values())} titres lus, {len(r['added'])} sujet(s) ajouté(s), "
          f"{len(r['rejected'])} refusé(s) par le contrôle qualité.")


def cmd_cleanup(keep_days=21):
    if not MEDIA.exists():
        return
    limit = today() - timedelta(days=keep_days)
    for d in MEDIA.iterdir():
        try:
            if date.fromisoformat(d.name[:10]) < limit:
                shutil.rmtree(d)
        except ValueError:
            continue


def cmd_stop(cfg, st, log: list, reason: str = "arrêt d'urgence") -> list[str]:
    """Arrêt d'urgence : supprime de Buffer tout ce qui est encore programmé sur Instagram."""
    if cfg.get("publisher", "buffer") != "buffer" or not os.environ.get("BUFFER_API_KEY"):
        return []
    env = os.environ
    api = Buffer(Http(dry_run=cfg["publishing"]["dry_run"], log=log), env["BUFFER_API_KEY"], env.get("BUFFER_ORG_ID"),
                 env.get("BUFFER_CHANNEL_ID"), st.setdefault("buffer_budget", {}))
    try:
        gone = api.cancel_scheduled()
    except Exception as e:  # noqa: BLE001
        print(f"Arrêt d'urgence : annulation Buffer impossible ({e}). Annulez à la main dans Buffer > Queue.")
        st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Annulation Buffer impossible : {str(e)[:150]}"})
        return []
    for rec in ((st.get("launch") or {}).get("done") or {}).values():   # un post annulé redevient « à publier »
        if rec.get("buffer_id") in gone:
            rec.clear()
    msg = f"Arrêt d'urgence ({reason}) : {len(gone)} publication(s) programmée(s) supprimée(s) de Buffer."
    print(msg)
    st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": msg})
    return gone


def cmd_verify(cfg, st, log: list):
    """Vérifie dans Buffer le statut réel des dernières publications (envoyée, en erreur…) et le lien Instagram."""
    env = os.environ
    if not env.get("BUFFER_API_KEY"):
        return
    api = Buffer(Http(dry_run=False, log=log), env["BUFFER_API_KEY"], env.get("BUFFER_ORG_ID"),
                 env.get("BUFFER_CHANNEL_ID"), st.setdefault("buffer_budget", {}))
    for p in [p for p in st["published"] if p.get("id")][-5:]:
        s = api.post_status(p["id"])
        p["buffer_status"], p["link"] = s.get("status"), s.get("externalLink") or p.get("link")
        print(f"  {p['date']} {p.get('format')} « {p.get('title')} » → Buffer : {s.get('status')}  {s.get('externalLink') or ''}")


def cmd_watch(cfg, st, log: list):
    """Garde de publication permanente (règle du 15/12/2026) : confirme chaque publication sur Instagram,
    corrige et relance sans doublon en cas d'échec."""
    from . import watchdog
    env = os.environ
    if cfg["publishing"]["dry_run"] or not env.get("BUFFER_API_KEY"):
        print("Garde de publication : simulation ou Buffer non connecté, rien à vérifier.")
        return
    if pause.is_paused():
        print("⏸️  Arrêt d'urgence actif : aucune relance.")
        watchdog.summary(st)
        return
    api = Buffer(Http(dry_run=False, log=log), env["BUFFER_API_KEY"], env.get("BUFFER_ORG_ID"),
                 env.get("BUFFER_CHANNEL_ID"), st.setdefault("buffer_budget", {}))

    def url(rel):
        u = _public_url(rel)
        api.h.wait_until_public(u)
        return u
    day = today().isoformat()
    if (st.get("health") or {}).get("day") != day:     # contrôle quotidien de l'accès réel à Buffer (lecture seule)
        try:
            n = len(api.list_posts())
            st["health"] = {"day": day, "buffer": f"ok ({n} publications lues)"}
        except Exception as e:  # noqa: BLE001
            st["health"] = {"day": day, "buffer": f"erreur : {str(e)[:160]}"}
            st.setdefault("alerts", []).append({"date": day, "msg": f"Lecture complète de la file Buffer impossible : {str(e)[:160]}"})
        print("Santé Buffer :", st["health"]["buffer"])
    safe = os.environ.get("TESTS_OUTCOME") == "failure"
    if safe:
        st.setdefault("alerts", []).append({"date": today().isoformat(),
                                            "msg": "Tests automatiques en échec : garde en mode prudent (contrôle sans relance)."})
    try:                                       # Studio V6 : aucune publication programmée sans approbation humaine
        from .studio import queue
        queue.guard(api, st)
    except Exception as e:  # noqa: BLE001
        st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Contrôle de la file Buffer impossible : {str(e)[:160]}"})
    try:                                       # Studio V7 : un Reel approuvé par jour + sa Story, suivi sans doublon
        from .studio import daily
        daily.follow(api, st, url)
        daily.run(api, st, cfg, url)
    except Exception as e:  # noqa: BLE001
        st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Studio : publication du jour en erreur : {str(e)[:200]}"})
    watchdog.run(api, st, url, allow_retry=not safe)
    local = datetime.now(ZoneInfo("Europe/Brussels"))
    if (local.hour, local.minute) >= (21, 30) and st.get("report_day") != local.date().isoformat():
        cmd_analytics(cfg, st, log)            # statistiques Buffer des 30 derniers jours
        report.daily(cfg, st, local.date())    # fichier reports/AAAA-MM-JJ.md + commentaire d'issue (e-mail GitHub)
        st["report_day"] = local.date().isoformat()


def cmd_launch(cfg, st, log: list, part: str):
    """Publie le kit de lancement validé (docs/launch) : « posts » puis « stories »."""
    from .kit import launch
    env = os.environ
    dry = cfg["publishing"]["dry_run"]
    if pause.is_paused():
        print("⏸️  Arrêt d'urgence actif : lancement suspendu.")
        return
    if not dry and not env.get("BUFFER_API_KEY"):
        raise RuntimeError("BUFFER_API_KEY manquant")
    api = Buffer(Http(dry_run=dry, log=log), env.get("BUFFER_API_KEY") or "SIMULATION", env.get("BUFFER_ORG_ID") or "ORG",
                 env.get("BUFFER_CHANNEL_ID") or "CHANNEL", st.setdefault("buffer_budget", {}))
    http = api.h

    def url(rel):
        u = _public_url(rel)
        if not dry:
            http.wait_until_public(u)
        return u
    if part == "posts":
        launch.schedule_posts(api, st, url, spacing=int(env.get("LAUNCH_SPACING", "45")))
    elif part == "stories":
        launch.run(api, st, "stories", url, dry=dry)
    else:
        print(launch.advance(api, st, url))


def cmd_prospect(cfg, st):
    """NOCTRA SOCIAL PROSPECTOR : prospects qualifiés du jour, brouillons personnalisés, top 3. Aucun envoi."""
    from . import crm, prospector
    if not os.environ.get("NOCTRA_CRM_KEY") and not st.get("crm_key_cree") and os.environ.get("GH_ADMIN_TOKEN") \
            and os.environ.get("GITHUB_REPOSITORY") and not cfg["publishing"]["dry_run"]:
        # première exécution : la clé de chiffrement est créée une seule fois et rangée directement dans les
        # Secrets GitHub (jamais écrite dans le dépôt ni affichée)
        import base64 as _b64
        from .ig_token import _put_github_secret
        k = _b64.b64encode(os.urandom(32)).decode()
        _put_github_secret(Http(dry_run=False, log=[]), os.environ["GITHUB_REPOSITORY"], os.environ["GH_ADMIN_TOKEN"], "NOCTRA_CRM_KEY", k)
        os.environ["NOCTRA_CRM_KEY"] = k
        st["crm_key_cree"] = today().isoformat()
    db = prospector.load()
    res = prospector.run(db=db)
    st["prospection"] = {"jour": today().isoformat(), "zone": res.get("zone"), "retenus": len(res.get("retenus", [])),
                         "erreur": res.get("erreur")}   # aucun nom ici : state.json est public
    if res.get("erreur"):
        st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Prospection : {res['erreur']}"})
    if prospector.save(db):
        prospector.PUBLIC.write_text(json.dumps(prospector.public_summary(db), ensure_ascii=False, indent=1), encoding="utf-8")
        crm.write(st, db, cfg)
    else:
        st.setdefault("alerts", []).append({"date": today().isoformat(),
                                            "msg": "Prospection : secret NOCTRA_CRM_KEY absent, résultats non enregistrés (dépôt public)."})


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "local"
    cfg = load_cfg()
    st = load_state()
    log: list = []
    done: list = []
    try:
        if cmd in ("veille", "local"):
            cmd_veille(cfg, st)
        if cmd in ("prepare", "local"):
            cmd_prepare(cfg, st)
        if cmd in ("publish", "local"):
            done = cmd_publish(cfg, st, log)
        if cmd == "token" or (cmd == "daily-report" and not cfg["publishing"]["dry_run"]
                              and cfg.get("publisher", "buffer") == "instagram"):
            print("Jeton Instagram :", ig_token.maybe_refresh(st, today=today()))
        if cmd in ("leads", "daily-report", "weekly-report", "local"):
            st["leads_status"] = leads.sync().get("status")
            leads.attribute(st)
        if cmd in ("daily-report", "weekly-report") and not cfg["publishing"]["dry_run"]:
            cmd_analytics(cfg, st, log)
        if cmd in ("report", "daily-report", "local"):
            report.daily(cfg, st, today())
        if cmd == "weekly-report" or (cmd == "daily-report" and today().weekday() == 0):
            report.weekly(cfg, st, today())
        if cmd == "doctor":
            from . import doctor
            if not doctor.run(cfg, st):
                sys.exit(1)
        if cmd in ("dashboard", "daily-report", "weekly-report", "local", "publish"):
            dashboard.build(cfg, st, today())
        if cmd == "cleanup":
            cmd_cleanup()
        if cmd == "stop":
            pause.FLAG.write_text("Arrêt d'urgence déclenché depuis GitHub Actions.\n", encoding="utf-8")
            cmd_stop(cfg, st, log, reason="commande stop")
        if cmd == "verify":
            cmd_verify(cfg, st, log)
        if cmd == "watch":
            cmd_watch(cfg, st, log)
        if cmd == "prospect" or (cmd == "watch" and (st.get("prospection") or {}).get("jour") != today().isoformat()
                                 and datetime.now(ZoneInfo("Europe/Brussels")).hour >= 7):
            cmd_prospect(cfg, st)            # NOCTRA SOCIAL PROSPECTOR : une fois par jour, dès 7 h
        if cmd in ("watch", "daily-report"):     # flux chiffré du Control Center (publications, alertes, tâches)
            try:
                from . import crm, prospector
                crm.write(st, prospector.load(), cfg)
            except Exception as e:  # noqa: BLE001
                st.setdefault("alerts", []).append({"date": today().isoformat(), "msg": f"Flux Control Center : {str(e)[:160]}"})
        if cmd == "launch":
            cmd_launch(cfg, st, log, argv[2] if len(argv) > 2 else "posts")
    finally:
        st.setdefault("runs", []).append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                          "cmd": cmd, "calls": len(log), "published": len(done)})
        st["runs"] = st["runs"][-120:]
        st["alerts"] = st.get("alerts", [])[-60:]
        save_state(st)
        (DATA / "last_http_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)

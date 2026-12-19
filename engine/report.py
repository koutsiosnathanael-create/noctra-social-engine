"""Rapports quotidien et hebdomadaire : fichier Markdown, résumé GitHub Actions et commentaire d'issue
(GitHub envoie alors une notification e-mail — gratuit)."""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from . import generator
from .optimizer import compute_weights, score
from .pause import ISSUE_TITLE, is_paused

ROOT = Path(__file__).resolve().parent.parent
FMT = {"reel": "Reel", "carousel": "Carrousel", "demo": "Démo avant/après", "single": "Visuel", "story": "Story"}


def _m(p, k):
    v = (p.get("metrics") or {}).get(k, 0)
    return v if isinstance(v, (int, float)) else 0


def _alerts(cfg, st, d) -> list[str]:
    out = [a["msg"] for a in st.get("alerts", []) if a.get("date") == d.isoformat()]
    why = is_paused()
    if why:
        out.insert(0, f"⏸️ Publications suspendues ({why}). Commentez « REPRENDRE » sur cette issue pour relancer.")
    tk = st.get("token") or {}
    last = tk.get("refreshed_at") or os.environ.get("IG_TOKEN_DATE")
    if last:
        age = (d - date.fromisoformat(last)).days
        if age >= 50:
            out.append(f"Jeton Instagram : {age} jours sans renouvellement (validité 60 jours). Vérifiez GH_ADMIN_TOKEN.")
    if tk.get("warning"):
        out.append(tk["warning"])
    pub = st.get("published", [])
    recent = {p["base_key"] for p in pub if p.get("base_key") and
              (d - date.fromisoformat(p["date"])).days < cfg["anti_repetition"]["recycle_after_days"]}
    stock = sum(1 for c in generator.all_candidates() if c.key not in recent)
    if stock < 15:
        out.append(f"Stock de sujets bas ({stock}) : la veille en ajoute chaque semaine.")
    if (st.get("leads_status") or "").startswith("flux indisponible"):
        out.append("Le flux des demandes de maquette du site ne répond pas.")
    return out


def _table(rows) -> list[str]:
    out = ["| Date | Format | Sujet | Vues | Partages | Enreg. | Visites profil | Maquettes |", "|---|---|---|---|---|---|---|---|"]
    for p in rows:
        out.append(f"| {p['date']} | {FMT.get(p['format'], p['format'])} | {p['title'][:44]} | {_m(p, 'views')} | "
                   f"{_m(p, 'shares')} | {_m(p, 'saved')} | {_m(p, 'profile_visits')} | {p.get('leads', 0)} |")
    return out


def daily(cfg, st, d: date) -> str:
    dry = cfg["publishing"]["dry_run"]
    L = [f"# Rapport Instagram du {d:%d/%m/%Y}", ""]
    if dry:
        L += ["> 🧪 **Mode simulation** : rien n'a été publié réellement. Variable GitHub `DRY_RUN` = `false` pour passer en réel.", ""]
    alerts = _alerts(cfg, st, d)
    if alerts:
        L += ["## ⚠️ À regarder"] + [f"- {a}" for a in alerts] + [""]
    sd = st.get("studio") or {}
    jour = (sd.get("jours") or {}).get(d.isoformat())
    if sd:
        L.append("## Studio (1 Reel premium + 1 Story par jour, contenus validés uniquement)")
        if jour and jour.get("film"):
            for k in (jour["film"], f"{jour['film']}-story"):
                r = (sd.get("programmes") or {}).get(k) or {}
                L.append(f"- {'Reel' if r.get('type') == 'reel' else 'Story'} « {jour['film']} » : {r.get('status', '—')} {r.get('link') or ''}")
        elif jour:
            L.append(f"- Aucune publication : {jour.get('raison')}")
        else:
            L.append("- Rien de programmé pour l'instant (créneau " + str((cfg.get("studio_v6") or {}).get("creneau", "12:20")) + ").")
        try:
            from .studio import daily as _d
            _sv = cfg.get("studio_v6") or {}
            L.append(f"- Réserve : **{len(_d.stock(st))} jour(s)** de contenus approuvés (objectif {_sv.get('reserve_cible_jours', 30)}, "
                     f"nouveau lot demandé sous {_sv.get('renouvellement_sous_jours', 21)})")
        except Exception:  # noqa: BLE001
            pass
        L.append("")
    pr = st.get("prospection") or {}
    if pr.get("jour") == d.isoformat():
        L += ["## Prospection (NOCTRA SOCIAL PROSPECTOR)",
              f"- Zone : {pr.get('zone')} · prospects qualifiés : **{pr.get('retenus', 0)}** · top 3 et messages dans le Control Center"
              + (f" · ⚠️ {pr['erreur']}" if pr.get("erreur") else ""),
              "- Aucun message n'est envoyé automatiquement : brouillons à relire et envoyer à la main.", ""]
    wd = st.get("watchdog") or {}
    if wd.get("date") == d.isoformat() and wd.get("confirmed"):
        pub = {p.get("key"): p for p in st.get("published", [])}
        conf = wd.get("confirmed", [])
        L += ["## Publications du jour (confirmées sur Instagram)",
              f"Objectif : au moins 3 publications réellement en ligne — **{len(conf)}** confirmée(s)"
              + (" ✅" if len(conf) >= 3 else " ⚠️"), ""]
        for c in conf:
            p = pub.get(f"launch-{c['id']}") or {}
            how = "visible sur la page publique" if c.get("how") == "instagram" else "lien renvoyé par Instagram"
            L.append(f"- ✅ **{p.get('title', c['id'])}** ({FMT.get(p.get('format'), p.get('format') or '')}) — {c['link']} — {how}")
            if p.get("metrics"):
                L.append(f"  - vues {_m(p, 'views')} · j'aime {_m(p, 'likes')} · commentaires {_m(p, 'comments')} · "
                         f"partages {_m(p, 'shares')} · enregistrements {_m(p, 'saved')} · portée {_m(p, 'reach')}")
        for x in wd.get("pending", []):
            L.append(f"- ⏳ {x['id']} : {x.get('status')} (prévu {str(x.get('due'))[11:16]})")
        for x in wd.get("failed", []):
            L.append(f"- ❌ {x['id']} : échec définitif après 3 tentatives")
        L.append("")
    lau = (st.get("launch") or {}).get("done") or {}
    if lau and not any(k.startswith("v5-") for k in lau):
        posts = [k for k in lau if k.startswith("p")]
        sent_p = sum(1 for k in posts if lau[k].get("status") == "sent")
        sent_s = sum(1 for k, v in lau.items() if k.startswith("bulle") and v.get("status") == "sent")
        L += ["## Lancement", f"- Posts de lancement publiés : **{sent_p}/9** · Stories des bulles : **{sent_s}/34**"]
        L += [f"- {k} : {v.get('status')} {v.get('link') or ''}" for k, v in sorted(lau.items()) if k.startswith("p")]
        if sent_s == 34:
            L.append("- 👉 À faire dans l'app : regrouper les Stories en 8 bulles à la une avec leurs couvertures (docs/launch/identite).")
        L.append("")
    runs = [r for r in st.get("runs", []) if r.get("at", "")[:10] == d.isoformat()]
    if runs:
        L += ["## Actions du moteur aujourd'hui"] + [f"- {r['at'][11:16]} UTC · {r['cmd']} · {r.get('calls', 0)} requête(s) · {r.get('published', 0)} publication(s)" for r in runs] + [""]
    L.append("## Aujourd'hui")
    day = st.get("days", {}).get(d.isoformat(), {})
    pool = st.get("simulations", []) if dry else st.get("published", [])
    todays = [p for p in pool if p["date"] == d.isoformat()]
    for p in todays:
        L.append(f"- ✅ {FMT.get(p['format'], p['format'])} — {p['title']} (créneau {p.get('slot', '—')})")
    for k, r in day.items():
        r = r or {}
        if r.get("blocked"):
            L.append(f"- ⛔ {k} bloqué par le contrôle qualité — {r['blocked'][:160]}")
        elif r.get("error"):
            L.append(f"- ❌ {k} : {r['error'][:160]} (nouvel essai au prochain créneau, sans doublon)")
        elif r.get("skipped"):
            L.append(f"- ⏸️ {k} : {r['skipped']}")
    if not todays and not day:
        L.append("- Rien de publié pour l'instant aujourd'hui.")
    L.append("")
    acc = (st.get("account_daily") or {}).get(d.isoformat())
    if acc:
        L.append("## Compte (aujourd'hui)")
        L.append(f"- Visites du profil : **{acc.get('profile_views', 0)}** · clics vers le site : **{acc.get('website_clicks', acc.get('profile_links_taps', 0))}** · "
                 f"portée : {acc.get('reach', 0)} · vues : {acc.get('views', 0)}")
        L.append("")
    pub = [p for p in st.get("published", []) if p.get("kind", "post") == "post"]
    week = [p for p in pub if (d - date.fromisoformat(p["date"])).days < 7]
    L.append("## 7 derniers jours")
    L += _table(sorted(week, key=lambda p: p["date"], reverse=True)) if week else ["Pas encore de publication réelle."]
    L += ["", f"Demandes de maquette attribuées à Instagram (7 j) : **{sum(p.get('leads', 0) for p in week)}**", ""]
    v = st.get("veille")
    if v:
        L.append("## Veille")
        L.append(f"- Mots-clés du moment : {', '.join(k for k, _ in v.get('keywords', [])[:8]) or '—'}")
        if v.get("competitor_keywords"):
            L.append(f"- Sujets des concurrents : {', '.join(k for k, _ in v['competitor_keywords'][:8])}")
        L.append(f"- Nouveaux sujets validés : {len(v.get('added', []))} · refusés : {len(v.get('rejected', []))}")
        L.append("")
    L.append("## Optimisation")
    L += [f"- {n}" for n in compute_weights(st, cfg)["notes"]]
    L += ["", "Garde-fous : plafond 0 € · aucune publicité · aucun abonnement, like ou message de prospection automatisé.",
          "Arrêt d'urgence : commentez **STOP** sur cette issue (REPRENDRE pour relancer)."]
    return _write(f"{d.isoformat()}.md", "\n".join(L))


def weekly(cfg, st, d: date) -> str:
    start = d - timedelta(days=7)
    pub = [p for p in st.get("published", []) if start <= date.fromisoformat(p["date"]) < d and p.get("kind", "post") == "post"]
    L = [f"# Bilan Instagram du {start:%d/%m} au {(d - timedelta(days=1)):%d/%m/%Y}", ""]
    if not pub:
        L.append("Aucune publication réelle cette semaine" + (" (mode simulation)." if cfg["publishing"]["dry_run"] else "."))
        return _write(f"semaine-{d.isoformat()}.md", "\n".join(L))
    tot = lambda k: sum(_m(p, k) for p in pub)
    acc = [v for k, v in (st.get("account_daily") or {}).items() if start.isoformat() <= k < d.isoformat()]
    L += [f"- Publications : **{len(pub)}** · vues : **{tot('views')}** · partages : **{tot('shares')}** · enregistrements : **{tot('saved')}**",
          f"- Visites du profil (compte) : **{sum(a.get('profile_views', 0) for a in acc)}** · clics vers le site : "
          f"**{sum(a.get('website_clicks', a.get('profile_links_taps', 0)) for a in acc)}**",
          f"- Demandes de maquette attribuées : **{sum(p.get('leads', 0) for p in pub)}**", ""]
    by_fmt = defaultdict(list)
    for p in pub:
        by_fmt[p["format"]].append(score(p))
    L += ["| Format | Posts | Score moyen |", "|---|---|---|"] + \
         [f"| {FMT.get(f, f)} | {len(v)} | {sum(v) / len(v):.0f} |" for f, v in by_fmt.items()]
    by_slot = defaultdict(list)
    for p in pub:
        by_slot[p.get("slot", "?")].append(score(p))
    L += ["", "| Créneau | Posts | Score moyen |", "|---|---|---|"] + \
         [f"| {k} | {len(v)} | {sum(v) / len(v):.0f} |" for k, v in sorted(by_slot.items())]
    best = sorted(pub, key=score, reverse=True)[:3]
    L += ["", "## Meilleurs contenus"] + [f"{i}. {p['title']} ({FMT.get(p['format'], p['format'])}, score {score(p):.0f})"
                                       for i, p in enumerate(best, 1)]
    return _write(f"semaine-{d.isoformat()}.md", "\n".join(L))


def _write(name: str, md: str) -> str:
    out = ROOT / "reports" / name
    out.parent.mkdir(exist_ok=True)
    out.write_text(md, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md + "\n")
    _post_issue(md)
    print(md)
    return md


def _post_issue(md: str):
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not (tok and repo):
        return
    import requests
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    try:
        issues = requests.get(f"{api}/issues", headers=h, params={"state": "open", "per_page": 50}, timeout=30).json()
        num = next((i["number"] for i in issues if i.get("title") == ISSUE_TITLE), None)
        if not num:
            num = requests.post(f"{api}/issues", headers=h, timeout=30, json={
                "title": ISSUE_TITLE,
                "body": "Rapports quotidiens et hebdomadaires en commentaires (notification e-mail GitHub).\n\n"
                        "**Arrêt d'urgence** : commentez `STOP`. Pour relancer : `REPRENDRE`."}).json()["number"]
        requests.post(f"{api}/issues/{num}/comments", headers=h, json={"body": md}, timeout=30)
    except Exception as e:  # noqa: BLE001
        print(f"Rapport non publié dans l'issue : {e}")

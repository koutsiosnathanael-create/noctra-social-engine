"""Diagnostic : permissions API, sécurité, persistance. `python -m engine.main doctor`

Chaque contrôle donne OK / ATTENTION / BLOQUANT. Un BLOQUANT empêche la mise en production.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

from .http import Http, SpendGuardError, _allowed
from .pause import is_paused

ROOT = Path(__file__).resolve().parent.parent
SECRET_PATTERNS = re.compile(r"IGAA[A-Za-z0-9_-]{40,}|IGQ[A-Za-z0-9_-]{40,}|EAA[A-Za-z0-9]{40,}|gh[pousr]_[A-Za-z0-9]{30,}|sk_(live|test)_[A-Za-z0-9]{20,}|"
                             r"xox[baprs]-[A-Za-z0-9-]{20,}|\b\d{8,10}:AA[A-Za-z0-9_-]{30,}")


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, level, what, detail=""):
        self.rows.append((level, what, detail))

    @property
    def blocking(self):
        return [r for r in self.rows if r[0] == "BLOQUANT"]


def run(cfg, st, http: Http | None = None) -> bool:
    c = Checks()
    env = os.environ
    need = "ATTENTION" if cfg["publishing"]["dry_run"] else "BLOQUANT"   # en production, un compte manquant bloque
    http = http or Http(dry_run=False, log=[])

    # --- budget & garde-fous -----------------------------------------------------------------
    c.add("OK" if cfg.get("spending_cap_eur") == 0 else "BLOQUANT", "Plafond de dépenses", f"{cfg.get('spending_cap_eur')} €")
    blocked = all(not _allowed(u) for u in ("https://graph.facebook.com/v21.0/act_1/campaigns",
                                            "https://graph.instagram.com/act_1/adcampaigns", "https://api.openai.com/v1/x"))
    c.add("OK" if blocked else "BLOQUANT", "Points d'accès payants bloqués", "publicité Meta, API payantes")
    from .http import FORBIDDEN_WRITE
    forb = all(FORBIDDEN_WRITE.search(p) for p in ("/1/likes", "/1/messages", "/1/comments", "/follow"))
    c.add("OK" if forb else "BLOQUANT", "Actions automatisées interdites", "abonnements, likes, commentaires et messages sortants")
    c.add("OK", "Mode", "simulation" if cfg["publishing"]["dry_run"] else "production")
    why = is_paused()
    c.add("ATTENTION" if why else "OK", "Arrêt d'urgence", why or "inactif (publication autorisée)")

    # --- secrets dans le dépôt ---------------------------------------------------------------------
    leaks = []
    for f in ROOT.rglob("*"):
        if f.is_file() and f.suffix in (".py", ".yml", ".yaml", ".json", ".md", ".txt", ".html", ".mjs", ".js", ".env") \
                and ".git" not in f.parts and f.stat().st_size < 2_000_000:
            if SECRET_PATTERNS.search(f.read_text(encoding="utf-8", errors="ignore")):
                leaks.append(str(f.relative_to(ROOT)))
    c.add("BLOQUANT" if leaks else "OK", "Aucun secret dans les fichiers", ", ".join(leaks) or "aucun jeton détecté")

    # --- persistance ------------------------------------------------------------------------------
    sf = ROOT / "data" / "state.json"
    try:
        raw = json.loads(sf.read_text(encoding="utf-8")) if sf.exists() else {}
        c.add("OK" if not sf.exists() or raw.get("_checksum") else "ATTENTION", "État (state.json)",
              f"{len(raw.get('published', []))} publications, somme de contrôle {'présente' if raw.get('_checksum') else 'absente'}")
    except json.JSONDecodeError:
        c.add("BLOQUANT", "État (state.json)", "fichier corrompu (la sauvegarde sera utilisée)")
    c.add("OK" if (ROOT / "data" / "state.backup.json").exists() else "ATTENTION", "Sauvegarde de l'état",
          "présente" if (ROOT / "data" / "state.backup.json").exists() else "créée au premier enregistrement")

    # --- Buffer (intermédiaire de publication, offre gratuite) ------------------------------------
    use_buffer = cfg.get("publisher", "buffer") == "buffer"
    if use_buffer:
        from .publishers.buffer import Buffer
        key = env.get("BUFFER_API_KEY")
        if not key:
            c.add(need, "Buffer", "secret BUFFER_API_KEY absent : publication non connectée")
        else:
            b = Buffer(http, key, env.get("BUFFER_ORG_ID"), env.get("BUFFER_CHANNEL_ID"), st.setdefault("buffer_budget", {}))
            try:
                ids = b.discover()
                info = getattr(b, "channel_info", {}) or {}
                c.add("OK", "Buffer : clé API valide", f"organisation {ids['organizationId']}")
                c.add("OK", "Buffer : chaîne Instagram", f"{info.get('displayName') or info.get('name') or ids['channelId']}"
                      + (" — FILE EN PAUSE" if info.get("isQueuePaused") else ""))
                if info.get("isQueuePaused"):
                    c.add("BLOQUANT", "Buffer : file d'attente", "la file Instagram est en pause dans Buffer")
                if not env.get("BUFFER_CHANNEL_ID"):
                    c.add("ATTENTION", "Buffer : identifiants", f"ajoutez les variables BUFFER_ORG_ID={ids['organizationId']} "
                          f"et BUFFER_CHANNEL_ID={ids['channelId']} (économise 2 requêtes par publication)")
            except Exception as e:  # noqa: BLE001
                c.add("BLOQUANT", "Buffer", str(e)[:160])
            used = st.get("buffer_budget", {}).get("requests", 0)
            c.add("OK" if used < 2000 else "ATTENTION", "Buffer : quota du mois", f"{used} requêtes utilisées (plafond moteur 2 400)")
    # --- Instagram (Instagram Login) -------------------------------------------------------------
    tok, ig = env.get("IG_ACCESS_TOKEN"), env.get("IG_USER_ID")
    if use_buffer:
        pass
    elif not (tok and ig):
        c.add(need, "Instagram", "IG_ACCESS_TOKEN / IG_USER_ID absents : compte non connecté")
    else:
        from .publishers.instagram import Instagram
        api = Instagram(http, ig, tok)
        try:
            me = api.me()
            c.add("OK", "Instagram : jeton valide", f"@{me.get('username')} ({me.get('account_type')})")
            if str(me.get("user_id", ig)) != str(ig):
                c.add("BLOQUANT", "Instagram : identifiant", "IG_USER_ID ne correspond pas au compte du jeton")
            c.add("OK" if me.get("account_type") == "BUSINESS" else "ATTENTION", "Instagram : stories via l'API",
                  "possibles" if me.get("account_type") == "BUSINESS" else "compte Créateur : passez en « Entreprise » pour les stories")
        except Exception as e:  # noqa: BLE001
            c.add("BLOQUANT", "Instagram : jeton", str(e)[:160])
        try:
            lim = api.publishing_limit()
            c.add("OK", "Permission publication", f"quota utilisé : {lim.get('quota_usage', 0)}")
        except Exception as e:  # noqa: BLE001
            c.add("BLOQUANT", "Permission publication (instagram_business_content_publish)", str(e)[:140])
        acc = api.account_insights()
        c.add("OK" if acc else "ATTENTION", "Permission statistiques (instagram_business_manage_insights)",
              ", ".join(k for k in acc if k != "online_followers") or "aucune métrique : permission absente ?")
        last = (st.get("token") or {}).get("refreshed_at") or env.get("IG_TOKEN_DATE")
        if last:
            age = (date.today() - date.fromisoformat(last)).days
            c.add("OK" if age < 50 else "BLOQUANT" if age >= 59 else "ATTENTION", "Jeton : âge", f"{age} j / 60")
        else:
            c.add("ATTENTION", "Jeton : âge", "variable IG_TOKEN_DATE absente (date de création du jeton)")
        c.add("OK" if env.get("GH_ADMIN_TOKEN") else "ATTENTION", "Renouvellement automatique du jeton",
              "actif" if env.get("GH_ADMIN_TOKEN") else "GH_ADMIN_TOKEN absent : renouvellement manuel tous les 60 jours")

    # --- GitHub & flux du site -------------------------------------------------------------------
    gt, repo = env.get("GITHUB_TOKEN"), env.get("GITHUB_REPOSITORY")
    if gt and repo:
        try:
            r = http.request("GET", f"https://api.github.com/repos/{repo}", mutate=False,
                             headers={"Authorization": f"Bearer {gt}"})
            c.add("OK" if not r.get("private") else "ATTENTION", "Dépôt public (Actions gratuites)",
                  "public" if not r.get("private") else "privé : minutes Actions limitées")
        except Exception as e:  # noqa: BLE001
            c.add("ATTENTION", "GitHub", str(e)[:140])
    c.add("OK" if env.get("LEADS_FEED_URL") else "ATTENTION", "Flux des demandes de maquette",
          "configuré" if env.get("LEADS_FEED_URL") else "absent : optimisation sur les clics uniquement")

    width = max(len(r[1]) for r in c.rows)
    print("\nDIAGNOSTIC NOCTRA SOCIAL ENGINE\n")
    for lvl, what, detail in c.rows:
        icon = {"OK": "✅", "ATTENTION": "⚠️ ", "BLOQUANT": "⛔"}[lvl]
        print(f"{icon} {what.ljust(width)}  {detail}")
    st["doctor"] = {"date": date.today().isoformat(), "rows": c.rows}
    warn = [r for r in c.rows if r[0] == "ATTENTION"]
    if c.blocking:
        verdict = f"{len(c.blocking)} point(s) bloquant(s) : pas de mise en production."
    elif warn:
        verdict = f"Aucun point bloquant, {len(warn)} point(s) à compléter avant la production."
    else:
        verdict = "PRÊT pour la production."
    print("\n" + verdict)
    return not c.blocking

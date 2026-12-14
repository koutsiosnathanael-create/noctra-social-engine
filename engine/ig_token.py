"""Renouvellement automatique du jeton Instagram (valable 60 jours, prolongeable tant qu'il est valide).

Chaque semaine : GET graph.instagram.com/refresh_access_token → nouveau jeton de 60 jours, rangé
- dans le secret GitHub IG_ACCESS_TOKEN (si le secret GH_ADMIN_TOKEN existe : jeton GitHub limité
  à ce dépôt, droit « Secrets : lecture/écriture » — chiffrement libsodium comme l'exige GitHub) ;
- et dans le coffre du site NOCTRA (si TOKEN_VAULT_URL existe), pour le répondeur de messages.
Sans GH_ADMIN_TOKEN, le rapport prévient 10 jours avant l'expiration pour une mise à jour manuelle.
"""
from __future__ import annotations

import base64
import os
from datetime import date

from .http import Http
from .publishers.instagram import Instagram


def _put_github_secret(http: Http, repo: str, admin: str, name: str, value: str):
    from nacl import encoding, public  # PyNaCl (gratuit)
    h = {"Authorization": f"Bearer {admin}", "Accept": "application/vnd.github+json"}
    key = http.request("GET", f"https://api.github.com/repos/{repo}/actions/secrets/public-key", mutate=False, headers=h)
    box = public.SealedBox(public.PublicKey(key["key"].encode(), encoding.Base64Encoder()))
    enc = base64.b64encode(box.encrypt(value.encode())).decode()
    http.request("PUT", f"https://api.github.com/repos/{repo}/actions/secrets/{name}", headers=h,
                 json={"encrypted_value": enc, "key_id": key["key_id"]})


def maybe_refresh(state: dict, http: Http | None = None, today: date | None = None, every_days: int = 7) -> str:
    env = os.environ
    tok, ig = env.get("IG_ACCESS_TOKEN"), env.get("IG_USER_ID", "me")
    today = today or date.today()
    info = state.setdefault("token", {})
    if not tok:
        return "aucun jeton Instagram configuré"
    last = info.get("refreshed_at") or env.get("IG_TOKEN_DATE")
    if last and (today - date.fromisoformat(last)).days < every_days:
        return f"jeton renouvelé le {last}"
    http = http or Http(dry_run=False, log=[])
    try:
        r = Instagram(http, ig, tok).refresh_token()
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)[:200]
        return f"renouvellement impossible : {str(e)[:120]}"
    new = r.get("access_token")
    if not new:
        return "réponse de renouvellement inattendue"
    saved = []
    repo, admin = env.get("GITHUB_REPOSITORY"), env.get("GH_ADMIN_TOKEN")
    if repo and admin:
        try:
            _put_github_secret(http, repo, admin, "IG_ACCESS_TOKEN", new)
            saved.append("secret GitHub")
        except Exception as e:  # noqa: BLE001
            info["error"] = f"secret GitHub : {str(e)[:150]}"
    vault, vtok = env.get("TOKEN_VAULT_URL"), env.get("LEADS_FEED_TOKEN")
    if vault and vtok:
        try:
            import requests
            rr = requests.post(vault, json={"token": new}, headers={"Authorization": f"Bearer {vtok}"}, timeout=20)
            if rr.ok:
                saved.append("coffre du site")
        except Exception:  # noqa: BLE001
            pass
    info.update({"refreshed_at": today.isoformat(), "expires_in_days": int(r.get("expires_in", 5184000)) // 86400,
                 "stored_in": saved})
    if not saved:
        info["warning"] = "Jeton prolongé mais pas enregistré : ajoutez GH_ADMIN_TOKEN pour l'automatiser."
    return "jeton prolongé de 60 jours" + (f" ({', '.join(saved)})" if saved else "")

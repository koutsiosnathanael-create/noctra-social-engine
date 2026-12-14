"""Arrêt d'urgence des publications. Trois interrupteurs, n'importe lequel suffit :

1. le fichier data/PAUSE dans le dépôt ;
2. la variable GitHub PUBLISHING_PAUSED = true (aussi pilotable depuis l'admin NOCTRA, voir site-patch) ;
3. un commentaire « STOP » sur l'issue « Rapport quotidien » (depuis l'application GitHub sur téléphone).
   Un commentaire « REPRENDRE » relance. Seuls le propriétaire et les collaborateurs sont écoutés.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLAG = ROOT / "data" / "PAUSE"
ISSUE_TITLE = "📊 Rapport quotidien — NOCTRA SOCIAL ENGINE"


def issue_command(get=None) -> str | None:
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not (tok and repo):
        return None
    import requests
    get = get or (lambda url, **kw: requests.get(url, timeout=20, **kw).json())
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    try:
        issues = get(f"{api}/issues", headers=h, params={"state": "open", "per_page": 50})
        num = next((i["number"] for i in issues if i.get("title") == ISSUE_TITLE), None)
        if not num:
            return None
        comments = get(f"{api}/issues/{num}/comments", headers=h, params={"per_page": 100})
    except Exception:  # noqa: BLE001
        return None
    for c in reversed(comments):
        if c.get("author_association") not in ("OWNER", "COLLABORATOR", "MEMBER"):
            continue
        body = (c.get("body") or "").strip().upper()
        if re.match(r"^(STOP|PAUSE)\b", body):
            return "STOP"
        if re.match(r"^(REPRENDRE|RESUME|GO)\b", body):
            return "REPRENDRE"
    return None


def is_paused(get=None) -> str | None:
    """Retourne la raison de la pause, ou None si la publication est autorisée."""
    if FLAG.exists():
        return "fichier data/PAUSE présent"
    if os.environ.get("PUBLISHING_PAUSED", "").lower() in ("1", "true", "yes", "oui"):
        return "variable PUBLISHING_PAUSED activée"
    if issue_command(get) == "STOP":
        return "commande STOP sur l'issue du rapport"
    return None

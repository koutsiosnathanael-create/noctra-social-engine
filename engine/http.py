"""Couche HTTP unique : liste blanche de domaines gratuits, mode simulation, journal."""
from __future__ import annotations

import re
import json
import time
from urllib.parse import urlparse

import requests

# Seuls ces domaines peuvent être appelés : API officielle Instagram (Instagram Login) + GitHub.
ALLOWED_HOSTS = (
    "api.buffer.com",             # publication via Buffer (offre gratuite)
    "uploads.buffer.com",
    "graph.instagram.com",
    "api.instagram.com",
    "rupload.facebook.com",       # envoi de vidéos volumineuses (API officielle)
    "api.github.com",
    ".github.io",
    "models.github.ai",           # facultatif, quota gratuit
)

class SpendGuardError(RuntimeError):
    pass


# Chemins liés à la publicité payante : toujours refusés (aucune campagne, aucun boost possible).
PAID_PATTERNS = re.compile(r"/act_\d+|/adaccounts|/adcampaigns|/adCampaign|/adAccounts|/ads\b|/promote|/boost", re.I)
# Actions interdites au moteur : abonnements, j'aime, commentaires ou messages sortants automatisés.
FORBIDDEN_WRITE = re.compile(r"/likes\b|/follow|/friendships|/messages\b|/comments\b|/replies\b|/mentions\b", re.I)


class ForbiddenActionError(RuntimeError):
    pass


def _allowed(url: str) -> bool:
    u = urlparse(url)
    host = u.hostname or ""
    if PAID_PATTERNS.search(u.path):
        return False
    return any(host == h or (h.startswith(".") and host.endswith(h)) for h in ALLOWED_HOSTS)


class Http:
    def __init__(self, dry_run: bool, log: list | None = None):
        self.dry_run = dry_run
        self.log = log if log is not None else []
        self.s = requests.Session()
        self._fake = 0

    def request(self, method: str, url: str, *, mutate: bool = True, **kw):
        if not _allowed(url):
            raise SpendGuardError(f"Domaine non autorisé (garde-fou 0 €) : {url}")
        if method.upper() != "GET" and FORBIDDEN_WRITE.search(urlparse(url).path):
            raise ForbiddenActionError(f"Action interdite (pas d'abonnement, de like ni de message automatisé) : {url}")
        safe_params = {k: ("***" if "token" in k.lower() else v) for k, v in (kw.get("params") or {}).items()}
        entry = {"method": method, "url": url.split("?")[0], "params": safe_params}
        if self.dry_run and mutate:
            self._fake += 1
            entry["dry_run"] = True
            self.log.append(entry)
            return {"id": f"DRYRUN-{self._fake}", "dry_run": True}
        for attempt in range(3):
            try:
                r = self.s.request(method, url, timeout=60, **kw)
            except requests.RequestException as e:
                if attempt == 2:
                    raise
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            entry["status"] = r.status_code
            self.log.append(entry)
            if r.status_code >= 400:
                raise RuntimeError(f"{method} {entry['url']} → {r.status_code} : {r.text[:400]}")
            if not r.content:
                return {"headers": dict(r.headers)}
            try:
                data = r.json()
            except json.JSONDecodeError:
                return {"text": r.text[:200], "headers": dict(r.headers)}
            if isinstance(data, dict):
                data.setdefault("_headers", dict(r.headers))
            return data
        raise RuntimeError("Échec réseau répété")

    def wait_until_public(self, url: str, timeout: int = 420):
        """Attend que GitHub Pages serve le fichier (après le push)."""
        if self.dry_run:
            return True
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.s.head(url, timeout=20, allow_redirects=True).status_code == 200:
                    return True
            except requests.RequestException:
                pass
            time.sleep(15)
        raise RuntimeError(f"Média non accessible publiquement : {url}")

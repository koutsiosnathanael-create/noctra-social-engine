"""Relais de la garde de publication (GitHub Actions), sans boucle possible.

GitHub n'exécute pas les planifications (cron) de ce dépôt : la garde tourne donc par « relais ».
Une exécution = un relais d'environ 5 h 20, avec un passage de contrôle toutes les 15 minutes ;
à la fin, elle lance le relais suivant. Les règles ci-dessous rendent toute boucle impossible :

  1. un relais ne passe la main qu'après au moins 4 h d'existence (s'il échoue avant, il attend) :
     au plus 6 relais par jour, quoi qu'il arrive ;
  2. il ne passe pas la main si une autre exécution de la garde existe déjà (en file ou en cours) ;
  3. il refuse si plus de 8 exécutions ont été créées dans les dernières 24 h (plafond absolu) ;
  4. au démarrage, un relais qui trouve une garde déjà en cours s'arrête aussitôt et ne relaie pas ;
  5. interrupteur : variable de dépôt WATCHDOG = off, fichier data/WATCHDOG_OFF ou arrêt d'urgence.

Bibliothèque standard uniquement : fonctionne même si l'installation des dépendances a échoué.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKFLOW = "watchdog.yml"
MIN_AGE = timedelta(hours=4)
DAILY_CAP = 8
ACTIVE = ("queued", "in_progress", "waiting", "pending", "requested")
ROOT = Path(__file__).resolve().parent.parent


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def is_duplicate(runs: list[dict], me: int) -> bool:
    """Une autre garde, plus ancienne, est déjà active : ce relais doit s'effacer."""
    mine = next((r for r in runs if r["id"] == me), None)
    if not mine:
        return False
    return any(r["id"] != me and r["status"] in ACTIVE and _ts(r["created_at"]) < _ts(mine["created_at"]) for r in runs)


def handoff_decision(runs: list[dict], me: int, now: datetime) -> tuple[str, float]:
    """('dispatch', 0) | ('wait', secondes) | ('skip', 0) | ('refuse', 0)."""
    mine = next((r for r in runs if r["id"] == me), None)
    if not mine:
        return "refuse", 0
    age = now - _ts(mine["created_at"])
    if age < MIN_AGE:
        return "wait", (MIN_AGE - age).total_seconds() + 30
    if any(r["id"] != me and r["status"] in ACTIVE for r in runs):
        return "skip", 0
    if sum(1 for r in runs if now - _ts(r["created_at"]) < timedelta(hours=24)) > DAILY_CAP:
        return "refuse", 0
    return "dispatch", 0


def switched_off() -> str | None:
    if (os.environ.get("WATCHDOG") or "").lower() == "off":
        return "variable WATCHDOG = off"
    if (ROOT / "data" / "WATCHDOG_OFF").exists():
        return "fichier data/WATCHDOG_OFF"
    if (ROOT / "data" / "PAUSE").exists():
        return "arrêt d'urgence"
    return None


def _api(path: str, data: dict | None = None):
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}{path}",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 method="POST" if data is not None else "GET",
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        return json.loads(body) if body else {}


def runs() -> list[dict]:
    for attempt in range(5):
        try:
            d = _api(f"/actions/workflows/{WORKFLOW}/runs?per_page=30")
            return [{"id": r["id"], "status": r["status"], "created_at": r["created_at"]} for r in d.get("workflow_runs", [])]
        except Exception as e:  # noqa: BLE001
            print(f"API GitHub indisponible ({e}), nouvel essai")
            time.sleep(30 * (attempt + 1))
    raise RuntimeError("API GitHub injoignable")


def main(argv):
    me = int(os.environ["GITHUB_RUN_ID"])
    out = os.environ.get("GITHUB_OUTPUT")
    if argv[1] == "guard":
        try:
            dup = is_duplicate(runs(), me)
        except Exception as e:  # noqa: BLE001
            print(f"Contrôle d'unicité impossible ({e}) : la garde démarre (la file GitHub évite les doublons).")
            dup = False
        print("Une garde est déjà en cours : ce relais s'arrête." if dup else "Garde unique : démarrage.")
        if out:
            with open(out, "a") as f:
                f.write(f"duplicate={'true' if dup else 'false'}\n")
        return
    if argv[1] == "handoff":
        off = switched_off()
        if off:
            print(f"Relais non transmis : {off}.")
            return
        while True:
            action, wait = handoff_decision(runs(), me, datetime.now(timezone.utc))
            if action != "wait":
                break
            print(f"Relais trop récent : attente de {wait / 60:.0f} min avant de passer la main (anti-boucle).")
            time.sleep(min(wait, 3600))
        print({"dispatch": "Relais suivant lancé.", "skip": "Une autre garde est déjà active : rien à lancer.",
               "refuse": "Plafond de sécurité atteint : relais refusé (alerte)."}[action])
        if action == "dispatch":
            for attempt in range(6):
                try:
                    _api(f"/actions/workflows/{WORKFLOW}/dispatches", {"ref": "main"})
                    return
                except Exception as e:  # noqa: BLE001
                    print(f"Lancement refusé ({e}), nouvel essai")
                    time.sleep(60 * (attempt + 1))
            sys.exit("Impossible de lancer le relais suivant")
        if action == "refuse":
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv)

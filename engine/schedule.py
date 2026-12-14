"""Choix de l'heure de publication parmi les créneaux configurés.

1. Si Instagram fournit les abonnés en ligne par heure (online_followers), on privilégie le créneau
   où ils sont les plus nombreux ;
2. sinon / en complément, on compare le score moyen des publications de chaque créneau ;
3. 20 % des jours, un créneau est tiré au hasard pour continuer à apprendre.
"""
from __future__ import annotations

import random
from datetime import date

from .optimizer import score


def choose_slot(state: dict, cfg: dict, d: date) -> str:
    slots = cfg["instagram"]["slots"]
    rng = random.Random(f"slot-{d.isoformat()}")
    if rng.random() < 0.20:
        return rng.choice(slots)
    online = (state.get("account") or {}).get("online_followers") or {}
    by = {s: [] for s in slots}
    for p in state.get("published", []):
        if not p.get("dry_run") and p.get("slot") in by and p.get("kind", "post") == "post":
            by[p["slot"]].append(score(p))
    def value(s):
        h = int(s.split(":")[0])
        on = float(online.get(str(h), online.get(h, 0)) or 0)
        perf = sum(by[s]) / len(by[s]) if len(by[s]) >= 3 else None
        return (perf if perf is not None else 0) + on / 10
    if not online and all(len(v) < 3 for v in by.values()):
        return slots[d.toordinal() % len(slots)]      # rotation tant qu'on n'a pas de données
    return max(slots, key=value)


def current_slot(cfg: dict, now_hhmm: str) -> str | None:
    """Créneau correspondant à l'exécution en cours (tolérance : GitHub peut décaler de ~1 h)."""
    def mins(x):
        h, m = x.split(":")
        return int(h) * 60 + int(m)
    n = mins(now_hhmm)
    best = min(cfg["instagram"]["slots"], key=lambda s: abs(mins(s) - n))
    return best if abs(mins(best) - n) <= 150 else None

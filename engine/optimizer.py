"""Optimisation orientée acquisition : demandes de maquette et clics d'abord, les likes ensuite.

Score d'un contenu Instagram = 50 × demandes de maquette attribuées
                             + 4 × visites du profil + 4 × partages + 3 × enregistrements
                             + 2 × commentaires + 0,5 × j'aime + 0,02 × vues
Les poids des formats et thèmes sont appris séparément pour chaque réseau.
"""
from __future__ import annotations

from collections import defaultdict

W = {"leads": 50, "profile_visits": 4, "shares": 4, "saved": 3, "comments": 2, "likes": 0.5, "views": 0.02}


def score(entry: dict) -> float:
    m = entry.get("metrics") or {}
    s = W["leads"] * entry.get("leads", 0)
    for k, w in W.items():
        if k != "leads":
            v = m.get(k, 0)
            s += w * (v if isinstance(v, (int, float)) else 0)
    return s


def compute_weights(state: dict, cfg: dict, platform: str | None = None) -> dict:
    base_f = dict(cfg["formats"])
    pub = [p for p in state.get("published", []) if not p.get("dry_run") and p.get("kind", "post") == "post"]
    out = {"formats": base_f, "themes": {}, "learning": False, "notes": []}
    need = cfg["optimisation"]["min_posts_before_learning"]
    label = "Instagram"
    if len(pub) < need:
        out["notes"].append(f"{label} : apprentissage en attente ({len(pub)}/{need} publications réelles).")
        return out
    scores = [score(p) for p in pub]
    mean = (sum(scores) / len(scores)) or 1.0
    by_f, by_t = defaultdict(list), defaultdict(list)
    for p, s in zip(pub, scores):
        by_f[p["format"]].append(s)
        by_t[p["theme"]].append(s)
    explore = cfg["optimisation"]["exploration_rate"]
    for f in list(base_f):
        vals = by_f.get(f, [])
        if len(vals) >= 3:
            ratio = (sum(vals) / len(vals)) / mean
            base_f[f] = round(base_f[f] * ((1 - explore) * min(max(ratio, 0.3), 2.5) + explore), 3)
    for t, vals in by_t.items():
        if len(vals) >= 2:
            out["themes"][t] = round(min(max((sum(vals) / len(vals)) / mean, 0.4), 2.5), 2)
    out["formats"], out["learning"] = base_f, True
    best = sorted(out["themes"].items(), key=lambda kv: -kv[1])[:3]
    if best:
        out["notes"].append(f"{label} : thèmes favorisés " + ", ".join(f"{t} (×{w})" for t, w in best))
    out["notes"].append(f"{label} : formats " + ", ".join(f"{k} {v}" for k, v in base_f.items()))
    return out

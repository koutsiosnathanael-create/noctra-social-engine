"""Contrôle de la file Buffer (Studio V6, 19/12/2026).

À chaque passage de la garde : toute publication encore « programmée » dans Buffer qui ne provient pas d'un
média approuvé par Nathanael est retirée de la file AVANT sa diffusion (ancienne vidéo à la bande-son défectueuse,
ancien visuel, programmation manuelle oubliée…). Ne touche jamais à une publication déjà en ligne.
"""
from __future__ import annotations


def guard(api, st: dict, log=print) -> list[str]:
    allowed = {rec.get("buffer_id") for rec in (st.get("studio") or {}).get("programmes", {}).values() if rec.get("approuve")}
    removed = []
    for post in api.list_scheduled():
        if post.get("id") in allowed:
            continue
        if api.cancel_one(post["id"]):
            removed.append(post["id"])
            txt = (post.get("text") or "").split("\n")[0][:70]
            st.setdefault("alerts", []).append({"date": (post.get("dueAt") or "")[:10] or "?",
                                                "msg": f"Studio V6 : publication programmée non approuvée retirée de Buffer avant diffusion (« {txt} »)."})
            log(f"  ⛔ retiré de la file Buffer (non approuvé) : {post['id']} « {txt} »")
    st.setdefault("studio", {})["file_buffer"] = {"controle": "ok", "retires": removed}
    return removed

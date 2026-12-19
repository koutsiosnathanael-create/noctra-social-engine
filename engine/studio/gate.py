"""Verrou de publication du Studio V6 (règle permanente du 19/12/2026).

Aucun média ne part vers Buffer / Instagram sans :
  1. une approbation explicite de Nathanael pour CE fichier précis (empreinte SHA-256) dans data/studio/approvals.json ;
  2. pour une vidéo : un morceau de la bibliothèque dont l'écoute humaine est validée (statut « valide ») ;
  3. un rapport de contrôle qualité sans échec.
Une génération technique réussie n'est jamais une validation. Les anciens contenus (V4/V5, nappe sonore générée)
n'ont pas d'approbation : ils sont donc bloqués d'office.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPROVALS = ROOT / "data" / "studio" / "approvals.json"
QC_DIR = ROOT / "data" / "studio" / "qc"
PAGES_PREFIX = "/noctra-social-engine/"


class PublicationBlocked(RuntimeError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approvals() -> dict:
    if APPROVALS.exists():
        return json.loads(APPROVALS.read_text(encoding="utf-8"))
    return {"regle": "Chaque média doit être approuvé par Nathanael (empreinte SHA-256) avant publication.", "media": {}}


def local_path(url_or_path: str) -> Path | None:
    """Retrouve le fichier du dépôt derrière une URL GitHub Pages (…/noctra-social-engine/<chemin sous docs>)."""
    s = str(url_or_path)
    if s.startswith("http"):
        if PAGES_PREFIX not in s:
            return None
        rel = s.split(PAGES_PREFIX, 1)[1].split("?")[0]
        return ROOT / "docs" / rel
    p = Path(s)
    return p if p.is_absolute() else ROOT / p


def check(url_or_path: str) -> tuple[bool, str]:
    p = local_path(url_or_path)
    if p is None or not p.exists():
        return False, f"média introuvable dans le dépôt : {url_or_path}"
    h = sha256(p)
    rec = approvals()["media"].get(h)
    if not rec or rec.get("approuve") is not True:
        return False, f"{p.name} : aucune approbation de Nathanael pour ce fichier"
    if p.suffix.lower() in (".mp4", ".mov"):
        from .audio import publishable
        ok, why = publishable(rec.get("musique", ""))
        if not ok:
            return False, f"{p.name} : musique non validée ({why})"
    qc = QC_DIR / f"{rec.get('film', '')}.json"
    if rec.get("film") and (not qc.exists() or json.loads(qc.read_text(encoding="utf-8")).get("ok") is not True):
        return False, f"{p.name} : contrôle qualité absent ou en échec"
    return True, "approuvé"


def require(urls: list[str]) -> None:
    """Dernier verrou, appelé juste avant tout envoi à Buffer."""
    problems = [why for ok, why in (check(u) for u in urls if u) if not ok]
    if problems:
        raise PublicationBlocked("Publication bloquée (Studio V6) : " + " ; ".join(problems))


def approve(film: str, path: str, by: str, music: str) -> dict:
    """À n'utiliser que sur instruction explicite de Nathanael, après visionnage avec le son."""
    data = approvals()
    p = local_path(path)
    h = sha256(p)
    data["media"][h] = {"film": film, "fichier": str(p.relative_to(ROOT)), "musique": music, "approuve": True, "par": by}
    APPROVALS.parent.mkdir(parents=True, exist_ok=True)
    APPROVALS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data["media"][h]

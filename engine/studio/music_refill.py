"""Complète la bibliothèque musicale à partir du catalogue (GitHub Actions, accès internet complet).

Pour chaque morceau « a_telecharger » : relit la page Pixabay (licence, absence de « Content ID Registered »),
télécharge le fichier, enregistre l'empreinte SHA-256 et la date (preuve), découpe un extrait de 32 s sans
réencodage, puis passe le morceau en « a_ecouter ». Un morceau devenu « Content ID Registered » est écarté.
Rien n'est utilisable avant l'écoute humaine de Nathanael (statut « valide »).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "assets" / "music" / "library.yaml"
UA = {"User-Agent": "Mozilla/5.0 (NOCTRA music library check)"}


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def main(limit: int = 6):
    data = yaml.safe_load(LIB.read_text(encoding="utf-8"))
    proofs, done = {}, 0
    for key, t in (data.get("catalogue") or {}).items():
        if t.get("statut") != "a_telecharger" or done >= limit:
            continue
        try:
            html = _get(t["source"]).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"{key} : page illisible ({e})"); continue
        if "Content ID Registered" in html or "Pixabay Content License" not in html:
            t["statut"] = "ecarte"; t["raison"] = "Content ID ou licence non confirmée sur la page"; continue
        mp3 = t.get("fichier_source") or (re.search(r"https://cdn\.pixabay\.com/download/audio/[^\"' ]+\.mp3", html) or [None])[0]
        if not mp3:
            print(f"{key} : fichier introuvable"); continue
        raw = _get(mp3)
        out = ROOT / "assets" / "music" / "tracks" / f"{key}.mp3"
        full = out.with_suffix(".full.mp3"); full.write_bytes(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "20", "-t", "32", "-i", str(full), "-c", "copy", str(out)], check=True)
        full.unlink()
        t.update({"fichier_source": mp3, "fichier": str(out.relative_to(ROOT)), "sha256_fichier_complet": hashlib.sha256(raw).hexdigest(),
                  "preuve": f"assets/music/proof/refill-{time.strftime('%Y-%m-%d')}.json#{key}", "statut": "a_ecouter",
                  "restrictions": "Pas de revente du morceau seul ; ne pas l'enregistrer dans Content ID."})
        proofs[key] = {"page": t["source"], "mp3": mp3, "sha256": t["sha256_fichier_complet"], "bytes": len(raw), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        done += 1
    if proofs:
        (ROOT / "assets" / "music" / "proof" / f"refill-{time.strftime('%Y-%m-%d')}.json").write_text(json.dumps(proofs, indent=1), encoding="utf-8")
    LIB.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    print(f"{done} morceau(x) ajouté(s), à écouter avant tout usage.")


if __name__ == "__main__":
    main()

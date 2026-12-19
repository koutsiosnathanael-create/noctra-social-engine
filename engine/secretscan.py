"""Anti-fuite (dépôt public) : refuse tout enregistrement contenant une clé, un jeton ou un identifiant.

Deux contrôles : 1) motifs connus de clés (Instagram/Meta, GitHub, Stripe, ElevenLabs, Google, AWS, Slack,
Telegram, clés privées, en-têtes Authorization) ; 2) valeurs exactes des secrets présents dans l'environnement
(BUFFER_API_KEY, etc.) — même une clé au format inconnu est donc bloquée. Le secret n'est jamais affiché.
Utilisation : python -m engine.secretscan --staged   (fichiers prêts à être enregistrés)
              python -m engine.secretscan <fichiers…>
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = re.compile(
    r"IGAA[A-Za-z0-9_-]{40,}|IGQ[A-Za-z0-9_-]{40,}|EAA[A-Za-z0-9]{40,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|"
    r"sk_(?:live|test)_[A-Za-z0-9]{20,}|rk_live_[A-Za-z0-9]{20,}|whsec_[A-Za-z0-9]{20,}|sk_[a-f0-9]{40,}|sk-[A-Za-z0-9_-]{30,}|"
    r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{20,}|\b\d{8,10}:AA[A-Za-z0-9_-]{30,}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|[Aa]uthorization\"?\s*[:=]\s*\"?(?:Bearer|token|Basic)\s+[A-Za-z0-9._~+/=-]{16,}")
SECRET_ENV = ("BUFFER_API_KEY", "IG_ACCESS_TOKEN", "GH_ADMIN_TOKEN", "LEADS_FEED_TOKEN", "GITHUB_TOKEN", "PEXELS_API_KEY",
              "ELEVENLABS_API_KEY", "STRIPE_SECRET_KEY", "NOCTRA_CRM_KEY")
TEXT = (".py", ".yml", ".yaml", ".json", ".md", ".txt", ".html", ".mjs", ".js", ".env", ".csv", ".toml", ".cfg", ".ini", "")


def leaks_in(text: str, env=None) -> list[str]:
    env = os.environ if env is None else env
    found = ["motif de clé" for _ in PATTERNS.finditer(text)][:1]
    found += [name for name in SECRET_ENV if len(env.get(name) or "") >= 12 and env[name] in text]
    return found


def scan(paths, env=None) -> dict[str, list[str]]:
    hits = {}
    for p in map(Path, paths):
        if not p.is_file() or p.suffix.lower() not in TEXT or p.stat().st_size > 5_000_000:
            continue
        found = leaks_in(p.read_text(encoding="utf-8", errors="ignore"), env)
        if found:
            hits[str(p)] = found
    return hits


def main(argv):
    if argv[1:2] == ["--staged"]:
        paths = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                               capture_output=True, text=True).stdout.split()
    else:
        paths = argv[1:]
    hits = scan(paths)
    for f, what in hits.items():
        print(f"⛔ Fuite bloquée dans {f} : {', '.join(what)} (valeur non affichée)")
    if hits:
        sys.exit(1)
    print(f"Anti-fuite : {len(paths)} fichier(s) contrôlé(s), aucun secret.")


if __name__ == "__main__":
    main(sys.argv)

"""Garde-fou « zéro prix sur Instagram » (directive permanente du 15/12/2026).

Aucun montant, aucune devise, aucun tarif, aucune promotion tarifaire : ni dans les légendes, ni dans les
textes des visuels, ni dans les pages de sites fictifs filmées, quelle que soit la langue.
Seule exception : la maquette gratuite / offerte / sans engagement (« free mockup »).
"""
from __future__ import annotations

import re

_CUR = r"(?:€|\$|£|¥|₣|₹|₽|₺|₩|CHF|EUR|USD|GBP|CAD|AUD|MAD|XOF|euros?|dollars?|d[oó]lares?|pounds?|francs?|yens?|yuans?|reais)"
_NUM = r"\d[\d\s.,' ]*"
PATTERNS = [
    re.compile(rf"{_NUM}\s*{_CUR}(?![A-Za-z])", re.I),                 # 490 €, 1 290 EUR, 99 euros
    re.compile(rf"(?<![A-Za-z]){_CUR}\s*{_NUM}", re.I),                # €490, $99, CHF 120
    re.compile(r"\b(?:HTVA|TVAC|HT|TTC|hors\s?TVA|TVA\s?comprise|excl\.?\s?VAT|incl\.?\s?VAT|BTW|MwSt|IVA)\b"),
    re.compile(r"\b(?:prix|tarifs?|tarification|grille\s+tarifaire|co[uû]ts?|devis\s+à\s+partir|à\s+partir\s+de\s+\d+(?!\s?h)|dès\s+\d+(?!\s?h)|"
               r"prices?|pricing|cost(?:s|ing)?|rates?\s+from|starting\s+at\s+\d|from\s+\d|"
               r"prijs(?:zen)?|tarie(?:f|ven)|kosten|preis(?:e)?|precio|precios|prezzo|prezzi|preço)\b", re.I),
    re.compile(r"\b(?:promo(?:tion)?s?|rabais|soldes?|black\s*friday|code\s+promo|discount|on\s+sale|"
               r"%\s*off|korting|rabatt|angebot|descuento|oferta|sconto|offerta)\b", re.I),
    re.compile(r"(?:réduction|remise)\s+(?:de\s+)?\d+|[-–−]\s?\d{1,2}\s?%|\d{1,2}\s?%\s?(?:de\s+)?(?:réduction|remise|off|korting|rabatt|descuento|sconto)", re.I),
    re.compile(rf"\d\s*{_CUR}?\s*(?:/|par\s|per\s|pro\s)\s?(?:mois|month|mo|maand|monat|mes|mese|an|year|jaar|jahr)\b", re.I),
]
ALLOWED = re.compile(r"\b(?:maquette|mockup|preview)\s+(?:gratuite?|offerte?|free|gratis|kostenlos)\b|"
                     r"\b(?:gratuite?|offerte?|free|gratis)\b", re.I)


def commercial_amounts(text: str) -> list[str]:
    """Liste des passages interdits trouvés (vide = texte accepté)."""
    if not text:
        return []
    found = []
    for p in PATTERNS:
        for m in p.finditer(text):
            frag = m.group(0).strip()
            if frag and not ALLOWED.fullmatch(frag):
                found.append(frag)
    return sorted(set(found))


def check_all(*texts) -> list[str]:
    """Vérifie une liste de textes (ou de structures imbriquées : listes, tuples, dictionnaires)."""
    out: list[str] = []

    def walk(x):
        if isinstance(x, str):
            out.extend(commercial_amounts(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple, set)):
            for v in x:
                walk(v)
    for t in texts:
        walk(t)
    return sorted(set(out))


class PriceBlocked(Exception):
    """Contenu bloqué : il contient un prix, une devise ou une promotion."""

"""Vérifie votre jeton Instagram — à lancer sur VOTRE ordinateur (le jeton n'est jamais affiché).

    python tools/instagram_check.py

Affiche l'identifiant à copier dans le secret IG_USER_ID, le type de compte (Entreprise requis pour les
stories) et teste les permissions de publication et de statistiques.
"""
from getpass import getpass

import requests

G = "https://graph.instagram.com"
tok = getpass("Collez votre jeton Instagram (il reste masqué) : ").strip()
me = requests.get(f"{G}/me", params={"fields": "user_id,username,account_type,followers_count", "access_token": tok}, timeout=30).json()
if "error" in me:
    raise SystemExit(f"Jeton refusé : {me['error'].get('message')}")
print(f"\nCompte : @{me.get('username')}  ·  type : {me.get('account_type')}  ·  abonnés : {me.get('followers_count')}")
print(f"IG_USER_ID = {me.get('user_id')}")
lim = requests.get(f"{G}/{me['user_id']}/content_publishing_limit", params={"access_token": tok}, timeout=30).json()
print("Publication :", "OK" if "data" in lim else f"refusée ({lim.get('error', {}).get('message')})")
ins = requests.get(f"{G}/{me['user_id']}/insights", params={"metric": "reach", "period": "day", "metric_type": "total_value",
                                                             "access_token": tok}, timeout=30).json()
print("Statistiques :", "OK" if "data" in ins else f"refusées ({ins.get('error', {}).get('message')})")
if me.get("account_type") != "BUSINESS":
    print("\n⚠️  Compte Créateur : passez-le en « Professionnel – Entreprise » pour publier des stories via l'API.")

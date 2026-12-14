"""Données de veille factices pour les essais hors ligne."""
RSS = '''<rss><channel><title>flux</title>
<item><title>Soldes d'hiver : les commerçants liégeois se préparent</title></item>
<item><title>Prime rénovation : ce qui change pour les propriétaires</title></item>
<item><title>Accidents sur l'E40 ce matin</title></item>
<item><title>Les indépendants wallons misent sur le numérique</title></item></channel></rss>'''
SITEMAP = '''<urlset><url><loc>https://agence-x.be/blog/creer-site-vitrine-artisan</loc></url>
<url><loc>https://agence-x.be/blog/referencement-local-google</loc></url></urlset>'''


def fake_get(url):
    return SITEMAP if "agence-x" in url else RSS

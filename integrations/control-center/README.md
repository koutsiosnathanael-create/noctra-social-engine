# NOCTRA Control Center × NOCTRA SOCIAL ENGINE

Module prêt à intégrer au projet Netlify du Control Center (pas déployé : nécessite l'accord de Nathanael et
l'accès au projet Control Center). Ne touche ni au site public, ni à Stripe, ni aux autres automatisations.

1. Copier `netlify/functions/social-engine.mjs` dans le dossier des fonctions du Control Center,
   ajouter les dépendances `tweetnacl` et `@netlify/blobs` (gratuites).
2. Variables Netlify : `NOCTRA_CRM_KEY` (même valeur que le Secret GitHub) et `SOCIAL_FEED_URL`.
3. Adapter `getRole()` à l'authentification du Control Center (admin = Nathanael, kevin = rôle limité).
4. Dans l'interface : onglet « Prospection » (top 3 du jour, fiches, DM et e-mail prêts à copier, boutons de statut),
   onglet « Instagram » (publications, liens, statistiques), « Tâches » et « Alertes » (admin uniquement).

Kevin ne voit jamais les alertes techniques ni l'état du système. Aucun message n'est envoyé par le module :
les brouillons sont copiés et envoyés à la main.

# La Fifoutheque — seuil initial côté navigateur

La boutique refuse maintenant d'afficher et de restaurer un panier lorsque moins de 100 fiches passent la validation. Le seuil porte sur les fiches après exclusion des doublons et des fiches invalides, pas sur la longueur brute du fichier. Le script de recette Chromium hors réseau comporte un cas supplémentaire à 99 fiches, et ses sélecteurs de formats, supports et finitions utilisent désormais les libellés, conformément au code actuel.

- Code : e0cf0bb093227fb5fc3652cafb5cf38cde3ef293 ; recette : b32341dcc20ddd712b3a927baa3bc9b5a650aaf3. Fichiers relus après écriture.
- 6 assertions JavaScript synthétiques réussies sur la fonction exacte du seuil (0, 99, 100, 500, null et objet non tableau).
- Chromium local : test minimal isolé d'un document HTML réussi. Aucun test intégral de l'application sur cette révision, aucun test public.
- CMA : politique CC0 et documentation API v5 consultées le 23 décembre 2026 : https://www.clevelandart.org/open-access ; https://openaccess-api.clevelandart.org/api/docs . Requête locale DNS en échec, requête web directe également inaccessible.
- Dix notices AIC du dépôt de données institutionnel relues en lecture seule, déjà présentes dans le dossier préparatoire. Pas de nouvelle validation d'image, aucun catalogue promu.
- Aucun déploiement, aucun workflow ajouté ou lancé volontairement, aucun changement de Render ou main, aucune dépense. IA suspendue.

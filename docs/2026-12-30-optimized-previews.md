# La Fifoutheque — aperçus optimisés, 30 décembre 2026

## Changements
- 0a9c6c4705b644c8fd8cf1e20a920e3e561802cf : affichage optionnel d'un WebP local à chemin dérivé de son SHA-256 ; contrôle de la cohérence avec l'audit source, dimensions et proportions. Le navigateur vérifie les dimensions décodées, pas le SHA-256 des octets reçus.
- 9430490cff7c986ce07eb0bed6c0414b49c1b2e0 : outil hors ligne `v2-tools/optimize-previews.py`, dépendance Pillow avec WebP. Exemple : `python3 v2-tools/optimize-previews.py catalogue-validated.json audited-images staging`. Les fichiers source sont nommés par leur SHA-256 sans extension. Le dossier staging doit être neuf. L'outil ne valide pas les droits lui-même et ne doit recevoir que des notices déjà auditées. Il ne modifie pas le catalogue actif. Les WebP (1000 px maximum, qualité 82) sont uniquement des aperçus, jamais des fichiers de production. L'activation nécessite encore la recette et l'intégration manuelle des fichiers et du manifeste après validation. Aucun fichier de test dans le catalogue actif.

## Vérifications réellement effectuées
- JavaScript : 23 assertions sur les fonctions exactes extraites du HTML, avec données synthétiques ; sélection locale, refus chemins non conformes, incohérences d'empreinte, dimensions et retour à la source.
- Python/Pillow local : création effective d'un WebP synthétique de 1000 × 500 px à partir d'un PNG de 1600 × 800 px ; empreinte de sortie, conservation de l'audit source, absence de catalogue actif, refus des droits non validés, dimensions et taille d'octets incohérentes, absence de staging après erreur et refus d'écrasement. Aucun fichier synthétique conservé dans GitHub.
- Navigateur local : nouvelle tentative Chromium minimale expirée (code 124), donc pas de recette V2. Aucun test public.
- Réseau : DNS local AIC échec curl 6 ; téléchargement de l'aperçu Met 436535 impossible. Politique ouverte Met consultée : https://www.metmuseum.org/hubs/open-access ; documentation API https://metmuseum.github.io/. Aucun octet institutionnel validé par cette exécution.
- Aucun déploiement, aucune dépense, aucune modification de main ou Render, aucune transaction. IA suspendue. La V2 n'est pas déclarée prête.

Les 100 œuvres authentiques entièrement vérifiées restent le premier seuil obligatoire. Aucun candidat promu pendant cette exécution.

# La Fifoutheque — contrôle local du 18 décembre 2026

Node v22.16.0. Commande : `node master-print-gate.test.mjs`. Sortie : `5 checks passed`, code 0.

Les fichiers locaux ont été reconstruits à partir des contenus lus sur la branche fifoutheque-v2. `git hash-object` confirme les empreintes exactes : module 0392c5e4915d80c9fe9c2141d2b88dd872efa879 ; test 6503e38d146a4b5666150adf239fada72186c330.

Tests unitaires uniquement, données fictives. Aucun test navigateur local/public, aucune validation d’œuvre. Seuil 150 dpi provisoire. Le recadrage et les fonds perdus restent à contrôler.

Documentation institutionnelle revue le 18 décembre : https://api.artic.edu/docs/ . Chicago limite les tailles IIIF publiques à 1686 px de large et recommande 843 px pour les aperçus ; ne pas assimiler ces fichiers à des masters HD. Pour 20 000 références, utiliser les exports de métadonnées plutôt que la pagination de recherche limitée à 10 000. Respecter une requête par seconde, sans parallélisme, pour les collectes Chicago.

Aucun déploiement ni workflow lancé volontairement. Ancien site et Render non modifiés.

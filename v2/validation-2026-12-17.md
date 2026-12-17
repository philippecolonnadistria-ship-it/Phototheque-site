# La Fifoutheque — validation du 17 décembre 2026

## Tests locaux
Node.js 22.16.0 : `node browse.test.mjs` exécuté avec succès (7 assertions, données fictives). Les deux fichiers ont été recopiés depuis la branche fifoutheque-v2 dans un répertoire temporaire. Empreintes Git locales : browse.mjs f0c570a0be7eb6a93650f35195dbc995a899a546 ; browse.test.mjs ab1057c4591735280b01dc7c8fd150f359304958.

## Collecte institutionnelle
Documentation Art Institute of Chicago : https://api.artic.edu/docs/ . Filtrer is_public_domain=true, vérifier image_id, utiliser les tailles IIIF 400 pour les vignettes et 843 pour les aperçus ; 1686 seulement si nécessaire. Respecter une requête par seconde, sans parallélisme. Pour 20 000 références, utiliser les dumps de métadonnées plutôt que dépasser la limite de pagination de recherche de 10 000. Ne pas assimiler le lieu de création au lieu représenté.

Le test réseau local vers api.artic.edu a échoué à la résolution DNS. Aucune image réelle vérifiée ni nouvelle référence publiée. Le moteur actuel accepte uniquement les références Met : intégrer Chicago après adaptation et tests du validateur. Les dimensions des aperçus ne garantissent pas la qualité d'impression grand format.

## Statut
Tests unitaires locaux : réussis pour browse. Navigateur local : non testé. Navigateur public : non testé. Aucun déploiement, aucune transaction, IA suspendue. Aucun changement de Render ou de la branche principale.

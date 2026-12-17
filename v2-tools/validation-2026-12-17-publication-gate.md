# La Fifoutheque — validation locale du 17 décembre 2026

Node.js v22.16.0 : `node --test catalogue-publication-gate.test.mjs`.

Empreintes Git vérifiées avant exécution :
- module : `8e92986a3ffdb5e7ba9dfbc470f2721446356f63`
- tests : `0e0b0eeb29f12edb2c904a6292471992533b0a2b`

Résultat TAP : 8 tests, 8 réussites, 0 échec, 0 ignoré. Durée totale 153,378 ms. Contrôles : fiche complète, droits et image, HTTPS, dimensions, géographie, cinéma, doublons d'identifiant, seuil de 100.

Limite importante : les fixtures synthétiques passent le contrôle structurel, qui ne constitue donc pas une preuve d'authenticité. Ne jamais les importer. Le test du seuil réutilise la même URL sous des identifiants différents : la déduplication par source reste à renforcer.

Aucune œuvre réelle validée ; navigateur local et public non testés. Aucun déploiement. IA suspendue.

Source institutionnelle revue le 17 décembre : https://www.metmuseum.org/hubs/open-access ; https://metmuseum.github.io/ . La licence CC0 concerne les images désignées Open Access, pas toutes les images du musée.

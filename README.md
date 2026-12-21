# La Fifoutheque — V2 statique indépendante

Branche de travail `fifoutheque-v2-static`, créée le 21 décembre 2026 à partir de la révision V2 354162804bfdec2ca6e1cdf6c4f3d1f97e444114. L'ancienne branche V2 et la branche principale sont conservées. Cette arborescence ne contient aucun workflow GitHub Actions, aucun pipeline historique ni configuration Render. Ne pas fusionner vers main et ne pas configurer de déploiement automatique.

## Démarrage local (hors IA)
```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory v2
```
Ouvrir http://127.0.0.1:8765/ dans un navigateur local. Les données en v2/review ne sont pas un catalogue publiable. Ne pas créer de catalogue validé avec des données fictives. Les scripts de test et d'import sont conservés dans tools, v2-tools et v2/tools.

## Contrôle du 21 décembre 2026
- Séparation du code et des outils V2 dans une arborescence sans pipeline historique.
- Source CMA : https://www.clevelandart.org/open-access et https://openaccess-api.clevelandart.org/api/docs ; seules les images explicitement CC0 sont candidates.
- Tentative de lecture de 100 références CMA : DNS local indisponible. Les requêtes groupées CMA et AIC via la recherche web n'ont pas livré les données.
- Aucun catalogue de 100 œuvres validées, aucun test unitaire ou navigateur réalisé sur cette révision. Aucun déploiement ni transaction. IA suspendue.
- Les futures modifications V2 doivent cibler cette branche indépendante, sans workflow. Hébergement non configuré. Les outils de préparation et de contrôle ne prouvent pas à eux seuls la disponibilité des œuvres.

Les conditions de validation sont dans docs/acceptance-gates-v2.md.

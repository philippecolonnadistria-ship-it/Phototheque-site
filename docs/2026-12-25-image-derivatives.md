# La Fifoutheque — dérivés d'images, 25 décembre 2026

Commit code : 20915d86f21d7f37ae1f9640cc0993cc84ec167c.
L'outil v2/tools/optimize_audited.py produit deux aperçus WebP (400 et 843 px maximum) à partir de fichiers locaux dont le SHA-256 correspond au manifeste d'audit. Les originaux ne sont pas modifiés. Les aperçus ne servent pas à la production imprimée. Aucun droit n'est déduit de l'empreinte; le manifeste doit provenir d'un contrôle indépendant. Les dérivés ne sont pas encore reliés à l'interface.

Tests locaux Python/Pillow, image RGBA synthétique de 1200 × 600 : 6 contrôles réussis (dimensions des deux aperçus, conservation de l'original, rejet d'une empreinte erronée, d'un identifiant et d'un chemin hors dossier, d'un dossier de sortie identique). Aucune œuvre réelle traitée. Aucune validation commerciale nouvelle.

Réseau : nouvelle tentative de lecture CMA via curl : résolution DNS impossible. L'outil de consultation web ne peut pas ouvrir l'endpoint de recherche JSON; la documentation officielle reste accessible. CMA API v5 publiée le 17 décembre 2026 selon https://openaccess-api.clevelandart.org/ ; documentation actuelle https://openaccess-api.clevelandart.org/api/docs . Vérifier la compatibilité des importateurs avant import réel. Politique CC0 des images : https://www.clevelandart.org/open-access .

Navigateur local : Chromium headless n'a pas terminé une navigation de contrôle minimale, sur serveur local puis fichier local (timeouts). Aucun test navigateur V2 réussi ni public. Le seuil de 100 images vérifiées n'est pas atteint. Pas de déploiement, paiement, modification Render/main ou activation IA. Aucun workflow push signalé pour le commit code. Les contrôles unitaires synthétiques ne sont pas une recette de la boutique.

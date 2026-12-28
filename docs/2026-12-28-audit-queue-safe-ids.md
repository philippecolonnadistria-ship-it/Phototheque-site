# La Fifoutheque — préparation de la file d'audit, 28 décembre 2026

Le nouvel outil `v2/tools/prepare-audit-queue.py` (commit 35c8814c7a5109679625751fd5beac069c699cdc) transforme l'inventaire des notices sans conflit en un tableau complet, utilisable pour un nouvel audit des images. Il résout l'incompatibilité entre les identifiants institutionnels contenant « : » (par exemple parismusees:PPD3577) et les outils de cache et d'optimisation qui exigent des noms de fichiers sûrs.

Les identifiants déjà compatibles sont conservés. Les autres deviennent ref- suivi du SHA-256 de l'identifiant d'origine, conservé dans institutional_record_id dans la file et le catalogue avant staging. Le numéro d'inventaire et le lien de notice restent inchangés. Cette décision technique est limitée à une nouvelle file de travail ; ne pas la mélanger avec les anciennes preuves d'image. Aucun droit ni titre n'est approuvé par le programme, aucune fiche source modifiée.

## Contrôles effectués
- 9 assertions synthétiques locales réussies, notamment rejet d'une notice modifiée, droits non validés, doublon et réutilisation d'ancienne preuve.
- Blob local calculé avec git hash-object : d25c68456ce01da7281436bfb349f213e2eaf037 ; identique au blob relu sur GitHub après le commit.
- Exécution intégrée sur l'ensemble des notices réelles : non effectuée dans ce conteneur (fichiers du dépôt non montés).
- Chromium 144.0.7559.96 via Playwright : affichage d'un DOM minimal réussi ; navigation HTTP sur un serveur local de test refusée par ERR_BLOCKED_BY_ADMINISTRATOR. Ce n'est pas une recette de la boutique.
- API CMA : nouvelle tentative curl en échec DNS ; politique d'accès ouvert confirmée via https://www.clevelandart.org/open-access et documentation v5 via https://openaccess-api.clevelandart.org/api/docs. Aucune nouvelle image décodée, aucune promotion.
- Test public : aucun. Le catalogue initial validé demeure absent.
- GitHub Actions : aucun run push trouvé pour le commit de code au moment de la vérification. La branche ne contenait pas de workflow dans l'arbre consulté. Aucune modification de main ou Render, aucune dépense, aucune publication. IA suspendue.

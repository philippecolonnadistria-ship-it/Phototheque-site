# La Fifoutheque — contrôle du 25 décembre 2026

Révision de l'outil : cc8a337ea1aeff2bdfecd3d20793389aa39d9f2f.
Fichier : tools/audit_institutional_previews.py.
Comparaison entre copie locale testée et copie relue depuis GitHub : 5630 caractères, FNV-1a 1901010228 ; SHA-256 de la copie locale faa75a31642040be63c4d9a33ddc0bf750331bf0f68ebbb065dd6965d4ba54d2.

L'outil télécharge au plus le nombre demandé d'aperçus JPEG, séquentiellement, avec pause d'une seconde. Il limite les hôtes, chemins, redirections, taille et pixels, décode entièrement avec Pillow et calcule une empreinte SHA-256. Les identifiants, URL et empreintes en doublon sont signalés. Aucun catalogue validé n'est écrit ; un rapport de décodage ne constitue ni une vérification des droits ni une identification visuelle de l'œuvre.

Exécution locale, tests unitaires avec JPEG synthétique : contrôles de l'hôte et du format d'URL, rejet des requêtes avec paramètres, JPEG valide 200 × 300, rejet HTML/JPEG tronqué/fichier vide, doublons de contenu et d'identifiant ou d'URL, limite de requêtes, redirection étrangère et erreur DNS simulée. Tous les contrôles exécutés ont réussi. Aucune image institutionnelle validée.

Tentative réelle sur aic-24645, https://www.artic.edu/iiif/2/b3974542-b9b4-7568-fc4b-966738f61d78/full/843,/0/default.jpg : échec DNS le 25 décembre 2026 à 00:13 UTC. Nouvelle tentative API CMA en échec DNS. Documentation officielle CMA v5 consultée : https://openaccess-api.clevelandart.org/api/docs ; politique : https://www.clevelandart.org/open-access ; documentation AIC : https://api.artic.edu/docs/. Ouverture web des notices AIC 21720, 87008, 2914 et de la politique image refusée. Aucun droit individuel promu sur cette base.

Navigateur : test de démarrage Chromium/Playwright en mode single-process et set_content sur HTML minimal réussi (titre et texte lus) ; navigation Chromium headless ordinaire sur data: expirée (124). Ni test navigateur du code V2 dans cette exécution, ni test HTTP local V2, ni test public. Le code V2 et les 100 candidats restent non publiables. Aucun déploiement, aucun changement de Render ou main, aucune dépense, IA suspendue. Aucun motif de notification de disponibilité.

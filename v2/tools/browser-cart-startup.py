#!/usr/bin/env python3
"""La Fifoutheque — recette ciblée Chromium de la restauration du panier.

Exécution manuelle : python3 v2/tools/browser-cart-startup.py
Prérequis locaux : Playwright Python et Chromium (CHROMIUM_PATH optionnel).
Aucune requête externe, aucun catalogue fictif enregistré, aucun workflow.

Journal 2026-12-25 : modification index d98aa36945298a548e6d1abc0322a61b6d154a36.
Cinq contrôles JS synthétiques réussis (affichage avant résolution, restauration,
rejet, panier vide, gardes de mutation). Extrait relu depuis GitHub, 591 caractères,
FNV-1a 189984701 ; cinq assertions Chromium réussies avec ce même extrait et DOM
synthétique. Ce n'est pas une recette navigateur de la boutique complète.
API CMA : nouvelle tentative locale en échec DNS ; ouverture directe de l'API
via recherche web également indisponible. Politique CC0 institutionnelle confirmée
https://www.clevelandart.org/open-access ; documentation API v5
https://openaccess-api.clevelandart.org/. Aucun nouvel aperçu institutionnel
décodé ni catalogue promu. Aucun test public, déploiement, frais ou IA.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

html = (Path(__file__).resolve().parents[1] / 'index.html').read_text(encoding='utf-8')
snippet = html[html.index('async function activateCatalogue(){'):html.index("try{const response=await fetch('./catalogue-validated.json');")]

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/chromium'),
        headless=True,
        args=['--no-sandbox', '--disable-dev-shm-usage', '--single-process', '--no-zygote'],
        timeout=8000,
    )
    try:
        page = browser.new_page()
        page.set_content('<main id="grid"></main><button id="order">Simulation</button><p id="confirmation"></p>')
        page.evaluate('''(snippet)=>{
          const run=new Function(`let cartRestoring=false,orderChecking=false;
          const records=[{}],cart=[];const $=id=>document.getElementById(id);
          const populateFilters=()=>{};
          const render=()=>{$('grid').textContent='Catalogue fixture'};
          const updateCart=()=>{$('confirmation').textContent='Restauré'};
          const restoreCart=()=>new Promise((resolve,reject)=>{window.resolveCart=resolve;window.rejectCart=reject});
          ${snippet};window.start=activateCatalogue;window.readCart=()=>cart.length;`);
          run();window.start();
        }''', snippet)
        assert page.locator('#grid').inner_text() == 'Catalogue fixture'
        assert page.locator('#order').is_disabled()
        assert 'consultables' in page.locator('#confirmation').inner_text()
        page.evaluate('resolveCart([{id:"synthetic"}])')
        page.wait_for_function('readCart()===1')
        assert page.locator('#order').is_enabled()
        assert page.locator('#confirmation').inner_text() == 'Restauré'
        print('Chromium : 5 assertions sur DOM synthétique réussies.')
    finally:
        browser.close()

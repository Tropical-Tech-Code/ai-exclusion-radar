"""Test 12 : contrôles statiques de site/index.html (spécification, sections 8 et 11).

Lecture seule, aucun navigateur, aucun réseau : on lit le fichier comme du texte.
Ces contrôles ne remplacent pas un essai de la page dans un navigateur.
"""

import csv
import re
from pathlib import Path

import pytest

import build_site_data as bsd

RACINE = Path(__file__).resolve().parent.parent
INDEX = RACINE / "site" / "index.html"

# Liste blanche explicite (décision du 01/12/2026) : seuls les domaines vorplabs.com (crédit) et
# creativecommons.org (licence CC BY 4.0), github.com (lien du dépôt, étape I-1).
DOMAINES_PREVUS = {"vorplabs.com", "creativecommons.org", "github.com"}
LIENS_PREVUS = {
    "https://vorplabs.com/ai-insurance-exclusions",
    "https://creativecommons.org/licenses/by/4.0/",
    "https://github.com/Tropical-Tech-Code/ai-exclusion-radar",
}


@pytest.fixture(scope="module")
def html():
    return INDEX.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def sans_style(html):
    return re.sub(r"<style>.*?</style>", "", html, flags=re.S)


@pytest.fixture(scope="module")
def chiffres_cles():
    """Valeurs que la page ne doit jamais écrire à la main : elles viennent de data.json."""
    def lire(nom):
        with open(RACINE / "data" / "processed" / nom, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    data, rows = bsd.build(lire("corpus.csv"), lire("classification.csv"), "2026-11-26")
    return {
        "nombres": sorted({data["meta"]["n_clauses"], data["meta"]["n_insurers"],
                           data["meta"]["n_ambiguous_scope"], len(data["clauses"]), len(rows)}),
        "textes": [data["classification"]["reference_cases_consistent"], data["meta"]["corpus_frozen_on"],
                   data["classification"]["classified_on"], data["classification"]["model"]],
    }


def test_aucun_innerhtml_ni_equivalent(html):
    for interdit in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(",
                     "new Function", "setAttribute(\"on", "onclick="):
        assert interdit not in html, interdit
    assert "textContent" in html


def test_aucune_regle_metier_en_javascript(html):
    # Matrice (6.3) et constats (7.4) sont calculés en Python ; la page n'ordonne ni ne classe rien.
    assert "sort(" not in html
    assert "function widest" not in html and "RANK_" not in html


def test_http_seulement_dans_les_liens_prevus(html):
    urls = set(re.findall(r"https?://[^\s\"'<>)]+", html))
    assert urls == LIENS_PREVUS
    assert {u.split("/")[2] for u in urls} == DOMAINES_PREVUS
    assert html.count("http") == len(re.findall(r"https?://", html))  # aucun « http » hors adresses


def test_un_seul_fetch_de_data_json_et_rien_d_externe(html):
    assert html.count("fetch(") == 1
    assert 'fetch("data.json")' in html
    for interdit in ("XMLHttpRequest", "WebSocket", "sendBeacon", "import(", "@import", "<link", "<iframe"):
        assert interdit not in html, interdit
    assert "<script src" not in html and "src=" not in html


def test_aucun_chiffre_cle_ecrit_en_dur(sans_style, chiffres_cles):
    assert chiffres_cles["nombres"] and all(n >= 10 for n in chiffres_cles["nombres"])
    for nombre in chiffres_cles["nombres"]:
        assert not re.search(rf"(?<![\w.#-]){nombre}(?![\w.%-])", sans_style), nombre
    for texte in chiffres_cles["textes"]:
        assert texte not in sans_style, texte


def test_mentions_obligatoires(html):
    for texte in ("Not legal or insurance advice", "© 2026 Tropical-Tech-Code", 'href="corpus.csv"',
                  "Vorp Labs", "CC BY 4.0", "following a published rulebook; ", "not reviewed by a human",
                  "machine-translated", "editorial judgment", "not a measure of accuracy"):
        assert texte in html, texte
    assert "TODO" not in html  # lien du dépôt en place
    assert 'href="https://github.com/Tropical-Tech-Code/ai-exclusion-radar"' in html
    assert '"AI-classified by " + c.model + ", " + passes + ", following a published rulebook; "' in html
    assert "AI-classified (" not in html  # plus de parenthèse autour du modèle
    assert "Classified on " in html and " following the published rulebook. No human labelling, agreement rate or stability measure; " in html
    assert "in one pass" not in html  # pas de redite dans Method


def test_page_en_anglais_et_textes_demandes(html):
    for texte in ("and where they leave gaps",
                  "Most of these clauses were filed with US state regulators; some are known only from public reports. "
                  "Each shows its evidence level.",
                  "Mostly US admitted-market filings; clauses known from press reports may concern other markets. "
                  "A count of clauses is not a market share.",
                  "may reach all AI: the definition can reach more than generative AI"):
        assert texte in html, texte
    assert html.count("may reach all AI") == 3  # matrice, Standard forms, légende : même formule
    assert "wording may reach" not in html
    assert "on which lines the gap is widest" not in html


def test_navigation_et_blocs_replies(html):
    assert '<nav class="top"' in html
    for ancre in ('href="#matrix"', 'href="#simulator"', 'href="#method"'):
        assert ancre in html
    for identifiant in ("standard", "method"):  # <details> natifs, fermés par défaut
        assert re.search(rf'<details class="fold" id="{identifiant}">', html)
    assert not re.search(r"<details[^>]*\bopen\b", html)


def test_pas_de_mot_coupe_et_cellules_sans_debordement(html):
    assert "overflow-wrap:anywhere" not in html and "word-break:break-all" not in html
    assert "overflow-wrap:break-word" in html
    assert "#relevance th:first-child" in html  # première colonne de la table de pertinence
    # À 800 px de large le cadre mesure 768 px : première colonne + 4 colonnes doivent y tenir.
    em = 16
    # `min-width` inclut le remplissage (box-sizing:border-box) ; 2 px de bordure du cadre en plus.
    matrice = 8.5 * em + 4 * 128 + 2
    pertinence = 10.5 * em + 4 * 135 + 2
    assert matrice <= 768 and pertinence <= 768, (matrice, pertinence)
    assert "min-width:128px" in html and "td.cell{min-width:135px}" in html and "min-width:8.5em" in html
    assert "#mx{min-width:640px}" in html and "#relevance{min-width:690px}" in html
    assert "flex-wrap:wrap" in html


def test_sections_dans_l_ordre(html):
    positions = [html.index(marqueur) for marqueur in (
        "<h1>", 'id="standard"', 'id="matrix"', 'id="simulator"', 'id="method"', "<footer>")]
    assert positions == sorted(positions)
    assert html.index("What this page does not show") > html.index('id="method"')


def test_mise_en_page_et_modes(html):
    assert 'name="viewport"' in html
    assert "prefers-color-scheme: dark" in html
    assert "overflow-x:auto" in html  # la matrice défile dans son cadre
    assert '<html lang="en">' in html

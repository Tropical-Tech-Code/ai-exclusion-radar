"""Tests 9 et 10 de la spécification (section 12) sur data/processed/classification.csv.

Aucun réseau, aucun fichier écrit : lecture seule de corpus.csv et classification.csv.
"""

import csv
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
CORPUS = RACINE / "data" / "processed" / "corpus.csv"
CLASSIFICATION = RACINE / "data" / "processed" / "classification.csv"

COLONNES = [
    "id", "categorie", "portee_litterale", "portee_potentielle", "exceptions",
    "declencheurs", "garanties", "justification", "confiance", "commentaire",
]
CATEGORIES = {"exclusion", "conditionnelle", "sous-limite"}
PORTEES = {"ia_generative", "toute_ia", "non_precisee"}
EXCEPTIONS = {"garantie_A", "titres", "actionnaires", "actionnaires_sous_condition", "autre"}
GARANTIES = {"do", "epl", "fiduciaire"}
CONFIANCES = {"haute", "moyenne", "basse"}
DECLENCHEURS = {str(n) for n in range(1, 8)}
NB_CLAUSES = 42
MOTS_MAX = 40


def lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        lecteur = csv.DictReader(f)
        return lecteur.fieldnames, list(lecteur)


def liste(valeur):
    """Découpe une liste séparée par « ; » ; vide si aucune valeur."""
    return [v for v in valeur.split(";") if v]


@pytest.fixture(scope="module")
def corpus():
    return lire(CORPUS)[1]


@pytest.fixture(scope="module")
def champs_et_lignes():
    return lire(CLASSIFICATION)


@pytest.fixture(scope="module")
def lignes(champs_et_lignes):
    return champs_et_lignes[1]


@pytest.fixture(scope="module")
def par_id(lignes):
    return {ligne["id"]: ligne for ligne in lignes}


# --- Test 9 : schéma de classification.csv ---------------------------------------

def test_colonnes_de_la_section_3_3(champs_et_lignes):
    assert champs_et_lignes[0] == COLONNES


def test_42_lignes_et_id_uniques(lignes):
    ids = [ligne["id"] for ligne in lignes]
    assert len(ids) == NB_CLAUSES
    assert len(set(ids)) == len(ids)


def test_id_presents_dans_le_corpus_et_exclusions(lignes, corpus):
    ids_corpus = {ligne["id"] for ligne in corpus}
    ids = {ligne["id"] for ligne in lignes}
    assert ids <= ids_corpus
    # Spécimen et clause retirée absents.
    assert "AIX-043" not in ids
    assert "AIX-018" not in ids


def test_ensemble_classe_egal_aux_lignes_classables(lignes, corpus):
    classables = {
        ligne["id"]
        for ligne in corpus
        if not ligne["type_instrument"].strip().startswith("spécimen")
        and not ligne["statut_marche"].strip().startswith("retiré")
    }
    assert {ligne["id"] for ligne in lignes} == classables


def test_valeurs_dans_les_listes_fermees(lignes):
    for ligne in lignes:
        assert ligne["categorie"] in CATEGORIES, ligne["id"]
        assert ligne["portee_litterale"] in PORTEES, ligne["id"]
        assert ligne["portee_potentielle"] in PORTEES, ligne["id"]
        assert ligne["confiance"] in CONFIANCES, ligne["id"]
        assert set(liste(ligne["exceptions"])) <= EXCEPTIONS, ligne["id"]
        assert set(liste(ligne["garanties"])) <= GARANTIES, ligne["id"]


def test_declencheurs_entre_1_et_7_liste_vide_acceptee(lignes):
    for ligne in lignes:
        valeurs = liste(ligne["declencheurs"])
        assert set(valeurs) <= DECLENCHEURS, ligne["id"]
        assert len(valeurs) == len(set(valeurs)), ligne["id"]


def test_portee_potentielle_jamais_plus_etroite(lignes):
    for ligne in lignes:
        litterale, potentielle = ligne["portee_litterale"], ligne["portee_potentielle"]
        if litterale == "toute_ia":
            assert potentielle == "toute_ia", ligne["id"]
        if litterale == "ia_generative":
            assert potentielle in {"ia_generative", "toute_ia"}, ligne["id"]


def test_garanties_vides_hors_d_and_o(lignes, corpus):
    branche = {ligne["id"]: ligne["branche"] for ligne in corpus}
    for ligne in lignes:
        if branche[ligne["id"]] != "D&O":
            assert liste(ligne["garanties"]) == [], ligne["id"]


def test_textes_presents_et_longueurs_maximales(lignes):
    for ligne in lignes:
        assert ligne["justification"].strip(), ligne["id"]
        assert ligne["commentaire"].strip(), ligne["id"]
        assert len(ligne["justification"].split()) <= MOTS_MAX, ligne["id"]
        assert len(ligne["commentaire"].split()) <= MOTS_MAX, ligne["id"]


# --- Test 10 : cas de référence (taxonomie, section 7) ---------------------------
# Les cas sont retrouvés par id. Correspondance avec le tableau de la taxonomie :
#   AIX-001 = ISO CG 40 47          AIX-002 = ISO CG 40 48
#   AIX-010 = Berkley PC 51380      AIX-044 = Berkley PC 51381
#   AIX-045 = Berkley PC 51382      AIX-019 = Cincinnati ML 3019
#   AIX-033 = Chubb (événements généralisés, niveau C)
#   AIX-041 = QBE (détournement d'accès à des modèles, niveau C)
# Déclencheurs : None quand le tableau dit « selon la source » (non testés).

TOUS = {"1", "2", "3", "4", "5", "6", "7"}
RC_G = {"1", "2", "3", "4", "7"}
D_O_EPL_FID = {"do", "epl", "fiduciaire"}

CAS_DE_REFERENCE = {
    "AIX-001": ("exclusion", "ia_generative", "toute_ia", set(), RC_G, set()),
    "AIX-002": ("exclusion", "ia_generative", "toute_ia", set(), RC_G, set()),
    "AIX-010": ("exclusion", "toute_ia", "toute_ia", set(), TOUS, D_O_EPL_FID),
    "AIX-044": ("exclusion", "toute_ia", "toute_ia", {"garantie_A"}, TOUS, D_O_EPL_FID),
    "AIX-045": ("exclusion", "toute_ia", "toute_ia", {"titres", "actionnaires"}, TOUS, D_O_EPL_FID),
    "AIX-019": (
        "exclusion", "ia_generative", "toute_ia",
        {"actionnaires_sous_condition", "garantie_A"}, TOUS, {"do"},
    ),
    "AIX-033": ("conditionnelle", "non_precisee", "non_precisee", set(), None, set()),
    "AIX-041": ("sous-limite", "non_precisee", "non_precisee", set(), None, set()),
}

# Repère dans le corpus pour vérifier que l'id désigne bien la clause attendue.
REPERES_CORPUS = {
    "AIX-001": ("numero_formulaire", "CG 40 47"),
    "AIX-002": ("numero_formulaire", "CG 40 48"),
    "AIX-010": ("numero_formulaire", "PC 51380"),
    "AIX-044": ("numero_formulaire", "PC 51381"),
    "AIX-045": ("numero_formulaire", "PC 51382"),
    "AIX-019": ("numero_formulaire", "ML 3019"),
    "AIX-033": ("assureur", "Chubb"),
    "AIX-041": ("assureur", "QBE"),
}


@pytest.mark.parametrize("id_", sorted(CAS_DE_REFERENCE))
def test_cas_de_reference(id_, par_id):
    categorie, litterale, potentielle, exceptions, declencheurs, garanties = CAS_DE_REFERENCE[id_]
    ligne = par_id[id_]
    assert ligne["categorie"] == categorie
    assert ligne["portee_litterale"] == litterale
    assert ligne["portee_potentielle"] == potentielle
    assert set(liste(ligne["exceptions"])) == exceptions
    assert set(liste(ligne["garanties"])) == garanties
    if declencheurs is not None:
        assert set(liste(ligne["declencheurs"])) == declencheurs


@pytest.mark.parametrize("id_", sorted(REPERES_CORPUS))
def test_id_designe_la_bonne_clause(id_, corpus):
    colonne, repere = REPERES_CORPUS[id_]
    ligne = next(l for l in corpus if l["id"] == id_)
    assert repere in ligne[colonne]

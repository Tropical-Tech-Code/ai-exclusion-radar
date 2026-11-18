"""Tests de src/check_corpus.py : jeux fictifs en mémoire, aucun réseau, aucun fichier écrit."""

import pytest

import check_corpus as cc


# --- Outils pour construire de petits jeux fictifs -------------------------------

def ligne_corpus(id_="AIX-001", **valeurs):
    ligne = {c: "" for c in cc.COLONNES_CORPUS}
    ligne.update(
        id=id_, branche="RC G", type_instrument="exclusion",
        niveau_preuve="A", statut_verif="vérifié",
    )
    ligne.update(valeurs)
    return ligne


def ligne_etiquette(id_="AIX-001", **valeurs):
    ligne = {c: "" for c in cc.COLONNES_ETIQUETTES}
    ligne.update(
        id=id_, categorie="exclusion", portee_litterale="ia_generative",
        portee_potentielle="toute_ia", declencheurs="1;2",
    )
    ligne.update(valeurs)
    return ligne


BRANCHES = {"AIX-001": "RC G", "AIX-002": "D&O"}
IDS = ["AIX-001", "AIX-002"]


def verifier(etiquettes):
    return cc.valider_etiquettes(etiquettes, IDS, BRANCHES)


# --- Corpus réel (test 1 de la spécification) -----------------------------------

@pytest.fixture(scope="module")
def vrai_corpus():
    return cc.lire_csv(cc.CHEMIN_CORPUS)


def test_vrai_corpus_valide(vrai_corpus):
    assert cc.valider_corpus(vrai_corpus) == []


def test_vrai_corpus_clauses_classees(vrai_corpus):
    ids = cc.clauses_classees(vrai_corpus)
    assert len(ids) == 42
    assert "AIX-043" not in ids
    assert "AIX-018" not in ids
    assert "AIX-010" in ids


# --- valider_corpus sur jeux fictifs --------------------------------------------

def test_corpus_fictif_valide():
    assert cc.valider_corpus([ligne_corpus("AIX-001"), ligne_corpus("AIX-002")]) == []


def test_corpus_specimen_accepte():
    ligne = ligne_corpus(type_instrument="spécimen, reprend PC 51380")
    assert cc.valider_corpus([ligne]) == []


def test_corpus_id_en_double():
    erreurs = cc.valider_corpus([ligne_corpus("AIX-001"), ligne_corpus("AIX-001")])
    assert any("double" in e for e in erreurs)


def test_corpus_mauvais_format_id():
    erreurs = cc.valider_corpus([ligne_corpus("X-1")])
    assert any("format" in e for e in erreurs)


def test_corpus_colonne_manquante():
    ligne = ligne_corpus()
    del ligne["summary_en"]
    erreurs = cc.valider_corpus([ligne])
    assert any("summary_en" in e for e in erreurs)


@pytest.mark.parametrize(
    "champ", ["branche", "niveau_preuve", "statut_verif", "type_instrument"]
)
def test_corpus_valeur_hors_liste(champ):
    erreurs = cc.valider_corpus([ligne_corpus(**{champ: "n'importe quoi"})])
    assert any(champ in e for e in erreurs)


# --- clauses_classees (spécification 3.1) ---------------------------------------

def test_clauses_classees_ecarte_specimen_et_retiree():
    lignes = [
        ligne_corpus("AIX-001"),
        ligne_corpus("AIX-002", type_instrument="spécimen, reprend X"),
        ligne_corpus("AIX-003", statut_marche="retiré"),
        ligne_corpus("AIX-004", statut_marche="  retiré le 01/01/2026"),
    ]
    assert cc.clauses_classees(lignes) == ["AIX-001"]


def test_clause_enregistree_avec_depot_jumeau_retire_reste_classee():
    statut = "enregistré (06-24) ; dépôt jumeau retiré le 01/09/2024"
    lignes = [ligne_corpus("AIX-001", statut_marche=statut)]
    assert cc.clauses_classees(lignes) == ["AIX-001"]


# --- valider_etiquettes (test 3 de la spécification) ----------------------------

def test_etiquettes_ligne_vide_acceptee():
    etiquettes = [
        ligne_etiquette("AIX-001"),
        {c: "" for c in cc.COLONNES_ETIQUETTES} | {"id": "AIX-002"},
    ]
    erreurs, remplies = verifier(etiquettes)
    assert erreurs == []
    assert remplies == 1


def test_etiquettes_ligne_valide_comptee():
    erreurs, remplies = verifier([ligne_etiquette("AIX-001"), ligne_etiquette("AIX-002")])
    assert erreurs == []
    assert remplies == 2


def test_etiquettes_valeur_hors_liste():
    erreurs, _ = verifier([ligne_etiquette("AIX-001", categorie="totale"), ligne_etiquette("AIX-002")])
    assert any("categorie" in e for e in erreurs)


def test_etiquettes_exception_hors_liste():
    erreurs, _ = verifier([ligne_etiquette("AIX-001", exceptions="bidon"), ligne_etiquette("AIX-002")])
    assert any("exceptions" in e for e in erreurs)


def test_etiquettes_portee_potentielle_plus_etroite():
    ligne = ligne_etiquette("AIX-001", portee_litterale="toute_ia", portee_potentielle="ia_generative")
    erreurs, _ = verifier([ligne, ligne_etiquette("AIX-002")])
    assert any("plus étroite" in e for e in erreurs)


def test_etiquettes_non_precisee_non_comparee():
    ligne = ligne_etiquette("AIX-001", portee_litterale="toute_ia", portee_potentielle="non_precisee")
    erreurs, _ = verifier([ligne, ligne_etiquette("AIX-002")])
    assert erreurs == []


def test_etiquettes_declencheur_8_refuse():
    erreurs, _ = verifier([ligne_etiquette("AIX-001", declencheurs="1;8"), ligne_etiquette("AIX-002")])
    assert any("declencheurs" in e for e in erreurs)


def test_etiquettes_declencheur_en_double_refuse():
    erreurs, _ = verifier([ligne_etiquette("AIX-001", declencheurs="1;1"), ligne_etiquette("AIX-002")])
    assert any("double" in e for e in erreurs)


def test_etiquettes_garanties_sur_clause_non_do_refusees():
    # AIX-001 est en RC G, AIX-002 en D&O
    erreurs, _ = verifier(
        [ligne_etiquette("AIX-001", garanties="do"), ligne_etiquette("AIX-002", garanties="do;epl")]
    )
    assert len(erreurs) == 1
    assert erreurs[0].startswith("AIX-001")


def test_etiquettes_id_manquant():
    erreurs, _ = verifier([ligne_etiquette("AIX-001")])
    assert any(e.startswith("AIX-002") for e in erreurs)


def test_etiquettes_id_inconnu():
    erreurs, _ = verifier(
        [ligne_etiquette("AIX-001"), ligne_etiquette("AIX-002"), ligne_etiquette("AIX-099")]
    )
    assert any(e.startswith("AIX-099") for e in erreurs)


def test_etiquettes_id_en_double():
    erreurs, _ = verifier(
        [ligne_etiquette("AIX-001"), ligne_etiquette("AIX-001"), ligne_etiquette("AIX-002")]
    )
    assert any("double" in e for e in erreurs)


def test_etiquettes_en_tete_incorrect():
    ligne = ligne_etiquette("AIX-001")
    del ligne["commentaire"]
    erreurs, remplies = verifier([ligne])
    assert any("en-tête" in e for e in erreurs)
    assert remplies == 0


# --- Fichier réel d'étiquettes, s'il existe -------------------------------------

def test_vrai_fichier_etiquettes_valide(vrai_corpus):
    if not cc.CHEMIN_ETIQUETTES.exists():
        pytest.skip("labels_manuels.csv absent")
    etiquettes = cc.lire_csv(cc.CHEMIN_ETIQUETTES)
    branches = {ligne["id"]: ligne["branche"] for ligne in vrai_corpus}
    erreurs, _ = cc.valider_etiquettes(etiquettes, cc.clauses_classees(vrai_corpus), branches)
    assert erreurs == []

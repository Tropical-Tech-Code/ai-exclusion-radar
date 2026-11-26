"""Tests 2 (anti-fuite) et 8 (format de data.json) de la spécification, sur build() en mémoire.

Rien n'est écrit : build(), to_json() et rows_to_csv() ne touchent à aucun fichier.
Les listes de colonnes et de clés ci-dessous sont recopiées des sections 9 et 10, volontairement
sans importer celles de build_site_data.py, pour que le test contrôle le module.
"""

import csv
import io
import json
from pathlib import Path

import pytest

import build_site_data as bsd
import simulateur as sim

RACINE = Path(__file__).resolve().parent.parent
GENERATED_ON = "2026-11-26"

COLONNES_SECTION_10 = [
    "id", "insurer", "line", "sub_line", "coverages", "form_number", "title", "instrument_type",
    "market_status", "source", "url", "date", "date_type", "jurisdiction", "short_quote", "summary",
    "evidence_level", "verification_status", "category", "scope_literal", "scope_potential",
    "carvebacks", "triggers",
]
CLES_RACINE = ["meta", "classification", "triggers", "profiles", "relevance", "standard_forms", "clauses"]
CLES_META = ["corpus_frozen_on", "generated_on", "n_clauses", "n_insurers", "n_unspecified_line",
             "n_ambiguous_scope"]
CLES_CLASSIFICATION = ["method", "model", "classified_on", "human_reviewed", "reference_cases_consistent"]
CLES_CLAUSE = ["id", "insurer", "line", "sub_line", "coverages", "form", "category", "scope_literal",
               "scope_potential", "carvebacks", "triggers", "evidence", "status", "summary", "source",
               "url"]
CLES_FORMULAIRE_STANDARD = ["id", "form", "line", "sub_line", "scope_literal", "scope_potential",
                            "status", "evidence"]
CLES_PROFIL = ["name", "triggers", "ai_type_default", "ai_types"]

# Codes anglais de la section 9.
CATEGORIES = {"exclusion", "conditional", "sub-limit", "not-adopted"}
PORTEES = {"genai", "all_ai", "unspecified"}
TYPES_IA = {"generative", "predictive", "agentic", "n/a"}
NIVEAUX = {"primary", "secondary", "out-of-scope"}
EXCEPTIONS = {"side_a", "securities", "securityholders", "securityholders_conditional", "other"}
GARANTIES = {"do", "epl", "fiduciary"}
BRANCHES = {"GL", "D&O", "E&O", "Cyber"}
BRANCHES_AVEC_NON_PRECISEE = BRANCHES | {"unspecified"}


def _lire(nom):
    with open(RACINE / "data" / "processed" / nom, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def corpus():
    return _lire("corpus.csv")


@pytest.fixture(scope="module")
def classification():
    return _lire("classification.csv")


@pytest.fixture(scope="module")
def construit(corpus, classification):
    return bsd.build(corpus, classification, GENERATED_ON)


@pytest.fixture(scope="module")
def data(construit):
    return construit[0]


@pytest.fixture(scope="module")
def lignes(construit):
    return construit[1]


def _chaines(valeur, sauf=()):
    """Toutes les chaînes d'une structure JSON (valeurs seulement), sauf les clés listées dans `sauf`."""
    if isinstance(valeur, str):
        yield valeur
    elif isinstance(valeur, dict):
        for cle, v in valeur.items():
            if cle not in sauf:
                yield from _chaines(v, sauf)
    elif isinstance(valeur, (list, tuple)):
        for v in valeur:
            yield from _chaines(v, sauf)


# --- Test 2 : anti-fuite, liste blanche --------------------------------------------

def test_colonnes_de_corpus_rows_exactement_la_section_10(lignes):
    assert lignes
    for ligne in lignes:
        assert list(ligne) == COLONNES_SECTION_10


def test_cles_de_data_exactement_la_section_9_a_chaque_niveau(data):
    assert list(data) == CLES_RACINE
    assert list(data["meta"]) == CLES_META
    assert list(data["classification"]) == CLES_CLASSIFICATION
    for clause in data["clauses"]:
        assert list(clause) == CLES_CLAUSE
    for formulaire in data["standard_forms"]:
        assert list(formulaire) == CLES_FORMULAIRE_STANDARD
    for profil in data["profiles"]:
        assert list(profil) == CLES_PROFIL
    for lignes_pertinence in data["relevance"].values():
        for cellule in lignes_pertinence.values():
            assert list(cellule) == ["level", "why"]
    for declencheur in data["triggers"].values():
        assert list(declencheur) == ["label", "definition"]


def test_aucune_valeur_de_texte_reformule_ni_de_note(corpus, data, lignes):
    sorties = list(_chaines(data)) + list(_chaines(lignes))
    sorties += [bsd.to_json(data), bsd.rows_to_csv(lignes)]
    interdites = [v for ligne in corpus for v in (ligne["texte_reformule"], ligne["note"]) if v.strip()]
    assert interdites  # le contrôle porte sur des valeurs réelles
    for valeur in interdites:
        assert not any(valeur in sortie for sortie in sorties), valeur[:40]


def test_justification_et_commentaire_ne_sortent_pas(classification, data, lignes):
    # Les champs `summary` sont écartés : un résumé peut, par coïncidence, reprendre la même phrase
    # anglaise qu'une justification (cas d'AIX-007) sans que ce soit une fuite.
    sorties = list(_chaines(data, sauf=("summary",))) + list(_chaines(lignes, sauf=("summary",)))
    for ligne in classification:
        for champ in ("justification", "commentaire"):
            assert not any(ligne[champ] in sortie for sortie in sorties), (ligne["id"], champ)


def test_short_quote_25_mots_au_plus(lignes):
    for ligne in lignes:
        assert len(ligne["short_quote"].split()) <= 25, ligne["id"]


# --- Test 8 : format de data.json ---------------------------------------------------

def test_types_attendus(data):
    meta = data["meta"]
    for cle in ("n_clauses", "n_insurers", "n_unspecified_line", "n_ambiguous_scope"):
        assert type(meta[cle]) is int
    for cle in ("corpus_frozen_on", "generated_on"):
        assert isinstance(meta[cle], str)
    classification = data["classification"]
    assert classification["human_reviewed"] is False
    for cle in ("method", "model", "classified_on", "reference_cases_consistent"):
        assert isinstance(classification[cle], str) and classification[cle]
    assert isinstance(data["profiles"], list)
    assert isinstance(data["standard_forms"], list)
    assert isinstance(data["clauses"], list)
    assert isinstance(data["triggers"], dict) and isinstance(data["relevance"], dict)
    for clause in data["clauses"]:
        for cle in ("coverages", "carvebacks", "triggers"):
            assert isinstance(clause[cle], list)
        assert all(type(t) is int for t in clause["triggers"])
        for cle in ("id", "insurer", "sub_line", "form", "status", "summary", "source", "url"):
            assert isinstance(clause[cle], str)
    for profil in data["profiles"]:
        assert isinstance(profil["triggers"], list) and all(type(t) is int for t in profil["triggers"])
        assert isinstance(profil["ai_types"], list)


def test_codes_anglais_de_la_section_9_uniquement(data):
    for clause in data["clauses"]:
        assert clause["category"] in CATEGORIES, clause["id"]
        assert clause["scope_literal"] in PORTEES and clause["scope_potential"] in PORTEES, clause["id"]
        assert clause["line"] in BRANCHES_AVEC_NON_PRECISEE, clause["id"]
        assert set(clause["carvebacks"]) <= EXCEPTIONS, clause["id"]
        assert set(clause["coverages"]) <= GARANTIES, clause["id"]
        assert set(clause["triggers"]) <= set(range(1, 8)), clause["id"]
        assert clause["evidence"] in {"A", "B", "C", "D"}, clause["id"]
    for formulaire in data["standard_forms"]:
        assert formulaire["scope_literal"] in PORTEES and formulaire["scope_potential"] in PORTEES
        assert formulaire["line"] in BRANCHES_AVEC_NON_PRECISEE
    for profil in data["profiles"]:
        assert profil["ai_type_default"] in TYPES_IA
        assert set(profil["ai_types"]) <= TYPES_IA
    assert sorted(data["triggers"]) == ["1", "2", "3", "4", "5", "6", "7"]
    for nom, lignes_pertinence in data["relevance"].items():
        assert set(lignes_pertinence) == BRANCHES, nom
        for cellule in lignes_pertinence.values():
            assert cellule["level"] in NIVEAUX and cellule["why"]


def test_profils_et_pertinence_viennent_des_tables_du_simulateur(data):
    assert data["profiles"] == sim.PROFILES
    assert data["relevance"] == sim.RELEVANCE
    assert data["triggers"] == {str(n): t for n, t in sim.TRIGGERS.items()}


def test_cas_de_reference_8_sur_8(data):
    assert data["classification"]["reference_cases_consistent"] == "8/8"


def test_bloc_classification_et_dates(data):
    assert data["meta"]["corpus_frozen_on"] == "2026-11-17"
    assert data["meta"]["generated_on"] == GENERATED_ON
    assert data["classification"]["classified_on"] == "2026-11-26"
    assert data["classification"]["human_reviewed"] is False
    assert data["classification"]["method"] == "single pass, Claude Code session, published rulebook"


def test_decomptes_coherents(data, classification):
    meta = data["meta"]
    assert meta["n_clauses"] == len(classification) == 42
    assert meta["n_clauses"] == len(data["clauses"]) + len(data["standard_forms"])
    assert {f["id"] for f in data["standard_forms"]} == {f"AIX-00{i}" for i in range(1, 10)}
    assert meta["n_insurers"] == len({c["insurer"] for c in data["clauses"]}) == 26
    assert meta["n_unspecified_line"] == 1
    assert meta["n_ambiguous_scope"] == 14
    ids = [c["id"] for c in data["clauses"]] + [f["id"] for f in data["standard_forms"]]
    assert len(ids) == len(set(ids))
    assert not {c["insurer"] for c in data["clauses"]} & set(bsd.groupes.STANDARD_BODIES)


def test_non_adoptee_dans_la_matrice_avec_son_statut(data):
    par_id = {c["id"]: c for c in data["clauses"]}
    assert par_id["AIX-036"]["category"] == "not-adopted"


# --- corpus_rows : toutes les lignes, spécimen compris ----------------------------

def test_44_lignes_dont_specimen_et_retiree(corpus, lignes):
    assert len(lignes) == len(corpus) == 44
    par_id = {ligne["id"]: ligne for ligne in lignes}
    assert par_id["AIX-043"]["instrument_type"].startswith("spécimen")
    assert par_id["AIX-043"]["category"] == ""  # non classé
    assert par_id["AIX-018"]["category"] == ""  # retiré, non classé
    assert par_id["AIX-010"]["category"] == "exclusion"
    assert par_id["AIX-010"]["coverages"] == "do;epl;fiduciary"


def test_summary_en_non_vide_pour_les_44_lignes(corpus, lignes):
    assert all(ligne["summary_en"].strip() for ligne in corpus)
    assert all(ligne["summary"].strip() for ligne in lignes)


# --- Sérialisation en mémoire ----------------------------------------------------

def test_json_aller_retour(data):
    assert json.loads(bsd.to_json(data)) == data


def test_csv_aller_retour(lignes):
    texte = bsd.rows_to_csv(lignes)
    relu = list(csv.DictReader(io.StringIO(texte)))
    assert relu == lignes
    assert list(csv.reader(io.StringIO(texte)))[0] == COLONNES_SECTION_10

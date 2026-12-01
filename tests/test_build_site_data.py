"""Tests 2 (anti-fuite) et 8 (format de data.json) de la spécification, sur build() en mémoire.

Rien n'est écrit : build(), to_json() et rows_to_csv() ne touchent à aucun fichier.
Les listes de colonnes et de clés ci-dessous sont recopiées des sections 9 et 10, volontairement
sans importer celles de build_site_data.py, pour que le test contrôle le module.
"""

import csv
import io
import json
import re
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
CLES_RACINE = ["meta", "classification", "triggers", "profiles", "relevance", "standard_forms",
               "clauses", "matrix", "findings"]
CLES_LIGNE_MATRICE = ["insurer", "cells"]
CLES_CASE_MATRICE = ["id", "category", "evidence", "scope_literal", "wider_potential",
                     "has_carvebacks", "form", "sub_line", "more"]
CLES_META = ["corpus_frozen_on", "generated_on", "n_clauses", "n_insurers", "n_unspecified_line",
             "n_ambiguous_scope"]
CLES_CLASSIFICATION = ["method", "model", "classified_on", "human_reviewed", "reference_cases_consistent"]
CLES_CLAUSE = ["id", "insurer", "line", "sub_line", "coverages", "form", "category", "scope_literal",
               "scope_potential", "carvebacks", "triggers", "evidence", "status", "summary", "source",
               "url"]
CLES_FORMULAIRE_STANDARD = ["id", "form", "line", "sub_line", "scope_literal", "scope_potential",
                            "wider_potential", "status", "evidence"]
CLES_PROFIL = ["name", "triggers", "ai_type_default", "ai_types"]
CLES_CONSTAT = ["column", "relevance", "out_of_scope", "secondary", "small_sample", "n", "counts",
                "sentence", "may_also_apply_sentence", "outside_scope_message", "secondary_message",
                "empty_message", "kept_clauses"]
CLES_CLAUSE_RETENUE = ["insurer", "id", "form", "result", "evidence", "note"]
CLES_DECOMPTES = ["exclude", "partly", "cap", "carve_back", "may_apply", "not_triggered"]
RESULTATS_DE_CLAUSE = {"exclude", "partly", "cap", "carve_back", "may_apply"}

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
    for ligne in data["matrix"]:
        assert list(ligne) == CLES_LIGNE_MATRICE
        assert list(ligne["cells"]) == ["GL", "D&O", "E&O", "Cyber"]
        for case in ligne["cells"].values():
            assert case is None or list(case) == CLES_CASE_MATRICE
    for profil in data["profiles"]:
        assert list(profil) == CLES_PROFIL
    for lignes_pertinence in data["relevance"].values():
        for cellule in lignes_pertinence.values():
            assert list(cellule) == ["level", "why"]
    for declencheur in data["triggers"].values():
        assert list(declencheur) == ["label", "definition"]
    for types in data["findings"].values():
        for branches in types.values():
            for constat in branches.values():
                assert list(constat) == CLES_CONSTAT
                for retenue in constat["kept_clauses"]:
                    assert list(retenue) == CLES_CLAUSE_RETENUE
                if constat["counts"] is not None:
                    assert list(constat["counts"]) == CLES_DECOMPTES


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


def test_findings_un_constat_par_profil_type_et_branche(data):
    assert list(data["findings"]) == [p["name"] for p in sim.PROFILES]
    total = 0
    for profil in sim.PROFILES:
        attendus = profil["ai_types"] or [profil["ai_type_default"]]
        types = data["findings"][profil["name"]]
        assert list(types) == attendus
        for branches in types.values():
            assert list(branches) == ["GL", "D&O", "E&O", "Cyber"]
            total += len(branches)
    assert total == 40  # 10 couples (profil, type d'IA) x 4 branches


def test_findings_types_et_codes(data):
    for types in data["findings"].values():
        for branches in types.values():
            for ligne, c in branches.items():
                assert c["relevance"] in NIVEAUX
                assert type(c["out_of_scope"]) is bool and type(c["secondary"]) is bool
                assert type(c["small_sample"]) is bool
                assert c["out_of_scope"] == (c["relevance"] == "out-of-scope")
                assert c["secondary"] == (c["relevance"] == "secondary")
                assert isinstance(c["column"], str) and c["column"].startswith(ligne)
                assert isinstance(c["kept_clauses"], list)
                if c["out_of_scope"]:
                    assert c["n"] is None and c["counts"] is None and c["sentence"] is None
                    assert c["outside_scope_message"] == "Outside this line's scope — not counted"
                    assert c["kept_clauses"] == []
                else:
                    assert type(c["n"]) is int and c["n"] >= 0
                    assert all(type(v) is int for v in c["counts"].values())
                    assert sum(c["counts"].values()) == c["n"]
                    assert c["outside_scope_message"] is None
                for retenue in c["kept_clauses"]:
                    assert retenue["result"] in RESULTATS_DE_CLAUSE
                    assert retenue["evidence"] in {"A", "B", "C", "D"}


def test_findings_identiques_a_line_finding(data):
    for profil in sim.PROFILES:
        for type_ia in (profil["ai_types"] or [profil["ai_type_default"]]):
            for ligne in sim.LINES:
                attendu = sim.line_finding(profil["name"], type_ia, ligne, data["clauses"])
                publie = data["findings"][profil["name"]][type_ia][ligne]
                assert publie["n"] == attendu["n"]
                assert publie["counts"] == attendu["counts"]
                assert publie["sentence"] == attendu["sentence"]
                assert publie["may_also_apply_sentence"] == attendu["may_also_apply_sentence"]
                assert publie["small_sample"] == attendu["small_sample"]
                assert publie["column"] == attendu["column"]
                assert len(publie["kept_clauses"]) == sum(len(a["clauses"]) for a in attendu["insurers"])


def test_findings_constats_de_reference(data):
    investisseurs = data["findings"]["AI strategy told to investors"]["n/a"]
    assert investisseurs["D&O"]["sentence"] == "Of 2: 1 would exclude it, 1 would cover it only partly."
    assert investisseurs["GL"]["out_of_scope"] is True
    emploi = data["findings"]["Automated hiring or credit decisions"]["predictive"]
    assert emploi["D&O"]["column"] == "D&O / EPL"
    assert emploi["D&O"]["sentence"] == "Of 1: 1 would exclude it."
    assert emploi["GL"]["secondary_message"] == "Secondary exposure for this use"
    assert emploi["GL"]["may_also_apply_sentence"] == "+ 12 more may also apply (ambiguous wording)"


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


def test_matrice_calculee_en_python_selon_6_3(data):
    par_id = {c["id"]: c for c in data["clauses"]}
    noms = [ligne["insurer"] for ligne in data["matrix"]]
    assert noms == sorted(noms, key=str.casefold) and len(noms) == len(set(noms))
    # Chaque case = widest_clause des clauses de l'assureur sur la branche ; « more » = les autres.
    vues = 0
    for ligne in data["matrix"]:
        for branche, case in ligne["cells"].items():
            liste = [c for c in data["clauses"] if c["insurer"] == ligne["insurer"] and c["line"] == branche]
            if not liste:
                assert case is None
                continue
            vues += len(liste)
            retenue = sim.widest_clause(liste)
            assert case["id"] == retenue["id"]
            assert case["more"] == len(liste) - 1
            assert case["category"] == retenue["category"]
            assert case["wider_potential"] == (retenue["scope_potential"] != retenue["scope_literal"])
            assert case["has_carvebacks"] == bool(retenue["carvebacks"])
    # Toutes les clauses de la matrice à branche précisée sont représentées (aucune perdue).
    assert vues == sum(1 for c in data["clauses"] if c["line"] in sim.LINES)
    assert par_id["AIX-036"]["category"] == "not-adopted"


def test_non_adoptee_dans_la_matrice_avec_son_statut(data):
    par_id = {c["id"]: c for c in data["clauses"]}
    assert par_id["AIX-036"]["category"] == "not-adopted"


# --- corpus_rows : toutes les lignes, spécimen compris ----------------------------

def test_44_lignes_dont_specimen_et_retiree(corpus, lignes):
    assert len(lignes) == len(corpus) == 44
    par_id = {ligne["id"]: ligne for ligne in lignes}
    assert par_id["AIX-043"]["instrument_type"].startswith("specimen")
    assert par_id["AIX-043"]["category"] == ""  # non classé
    assert par_id["AIX-018"]["category"] == ""  # retiré, non classé
    assert par_id["AIX-010"]["category"] == "exclusion"
    assert par_id["AIX-010"]["coverages"] == "do;epl;fiduciary"


def test_summary_en_non_vide_pour_les_44_lignes(corpus, lignes):
    assert all(ligne["summary_en"].strip() for ligne in corpus)
    assert all(ligne["summary"].strip() for ligne in lignes)


# --- Anglais partout : tables de traduction ----------------------------------------

CHAMPS_TRADUITS = {  # colonne publique <- (colonne du corpus, table)
    "sub_line": ("sous_branche", bsd.SUB_LINES),
    "instrument_type": ("type_instrument", bsd.INSTRUMENT_TYPES),
    "market_status": ("statut_marche", bsd.MARKET_STATUSES),
    "date_type": ("type_date", bsd.DATE_TYPES),
    "verification_status": ("statut_verif", bsd.VERIFICATION_STATUSES),
    "jurisdiction": ("juridiction", bsd.JURISDICTIONS),
    "title": ("intitule", bsd.TITLES),
    "source": ("source", bsd.SOURCES),
}

# Exceptions explicites à l'ASCII : titres officiels anglais de formulaires, publiés tels quels
# (ils contiennent un tiret demi-cadratin « – »). Aucune autre valeur non ASCII n'est admise.
EXCEPTIONS_ASCII = {
    "Exclusion – Artificial Intelligence",
    "Exclusion – Generative Artificial Intelligence",
    "Exclusion – Generative Artificial Intelligence (Coverage B Only)",
    "Exclusion – Generative Artificial Intelligence (Coverage I Only)",
    "Generative Artificial Intelligence – Exclusion",
}


def test_chaque_valeur_du_corpus_est_une_cle_de_sa_table(corpus):
    for colonne, (source, table) in CHAMPS_TRADUITS.items():
        manquantes = {ligne[source] for ligne in corpus} - set(table)
        assert not manquantes, (colonne, sorted(manquantes))


def test_aucune_entree_de_table_inutilisee(corpus):
    for colonne, (source, table) in CHAMPS_TRADUITS.items():
        assert set(table) <= {ligne[source] for ligne in corpus}, colonne


def test_valeurs_publiees_traduites_et_sans_accent(lignes, data):
    for colonne, (source, table) in CHAMPS_TRADUITS.items():
        publiees = {ligne[colonne] for ligne in lignes}
        assert publiees <= set(table.values()), colonne
        non_ascii = {v for v in publiees if not v.isascii()}
        assert non_ascii <= EXCEPTIONS_ASCII, (colonne, sorted(non_ascii - EXCEPTIONS_ASCII))
        if colonne != "title":
            assert not non_ascii, colonne
    assert {v for v in bsd.TITLES.values() if not v.isascii()} == EXCEPTIONS_ASCII  # aucune exception inutile
    for clause in data["clauses"]:
        assert clause["source"] in bsd.SOURCES.values() and clause["source"].isascii()
    for clause in data["clauses"]:
        assert clause["sub_line"] in bsd.SUB_LINES.values()
        assert clause["status"] in bsd.MARKET_STATUSES.values()
    for formulaire in data["standard_forms"]:
        assert formulaire["sub_line"] in bsd.SUB_LINES.values()
        assert formulaire["status"] in bsd.MARKET_STATUSES.values()


def test_dates_au_format_iso(corpus, lignes):
    for ligne in lignes:
        assert re.fullmatch(r"(\d{4}(-\d{2}(-\d{2})?)?)?", ligne["date"]), ligne["id"]
    assert {ligne["id"]: ligne["date"] for ligne in lignes} == {ligne["id"]: ligne["date"] for ligne in corpus}
    with pytest.raises(ValueError):
        bsd.check_date("17/11/2026")


def test_valeur_sans_traduction_refusee():
    with pytest.raises(ValueError):
        bsd._translate("sub_line", "valeur inconnue")
    with pytest.raises(ValueError):
        bsd.translate_form("formulaire à confirmer")


def test_numeros_de_formulaire_traduits(corpus, lignes, data):
    for source, publie in zip(sorted(corpus, key=lambda r: r["id"]), sorted(lignes, key=lambda r: r["id"])):
        assert publie["form_number"] == bsd.translate_form(source["numero_formulaire"])
        assert publie["form_number"].isascii()
        for mention in ("non détaillé", "non communiqué", "adoption", "rapport"):
            assert mention not in publie["form_number"]
    par_id = {ligne["id"]: ligne["form_number"] for ligne in lignes}
    assert par_id["AIX-016"].endswith("(reported)")
    assert par_id["AIX-027"].endswith("(adopted)")
    assert par_id["AIX-032"].endswith("(adopted, reported)")
    publies = {c["form"] for c in data["clauses"]} | {f["form"] for f in data["standard_forms"]}
    assert all(f.isascii() for f in publies)


def test_note_garantie_a_seule_dans_les_clauses_retenues(data):
    notes = {k["id"]: k["note"] for types in data["findings"].values() for branches in types.values()
             for c in branches.values() for k in c["kept_clauses"]}
    assert notes["AIX-044"] == sim.SIDE_A_NOTE == "Side A carve-back only (not relevant to the company)"
    assert notes["AIX-010"] is None


def test_matrice_formulaires_et_constats_en_anglais(data):
    for ligne in data["matrix"]:
        for case in ligne["cells"].values():
            if case:
                assert case["form"].isascii() and case["sub_line"] in bsd.SUB_LINES.values()
    for types in data["findings"].values():
        for branches in types.values():
            for c in branches.values():
                assert all(k["form"].isascii() for k in c["kept_clauses"])


# --- Sérialisation en mémoire ----------------------------------------------------

def test_json_aller_retour(data):
    assert json.loads(bsd.to_json(data)) == data


def test_csv_aller_retour(lignes):
    texte = bsd.rows_to_csv(lignes)
    relu = list(csv.DictReader(io.StringIO(texte)))
    assert relu == lignes
    assert list(csv.reader(io.StringIO(texte)))[0] == COLONNES_SECTION_10

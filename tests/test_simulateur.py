"""Tests 4, 5, 6 et 7 de la spécification (section 12) sur src/simulateur.py.

Tests 4 à 6 : cas écrits à la main, corpus fictif en mémoire.
Test 7 : cas de référence réels de la taxonomie (section 7), retrouvés par id.
Aucun réseau, aucun fichier écrit.
"""

import csv
from pathlib import Path

import pytest

import simulateur as sim

RACINE = Path(__file__).resolve().parent.parent
CORPUS = RACINE / "data" / "processed" / "corpus.csv"
CLASSIFICATION = RACINE / "data" / "processed" / "classification.csv"


def clause(id_="X-1", insurer="A", line="D&O", category="exclusion", literal="all_ai",
           potential=None, carvebacks=(), triggers=(1,), coverages=(), evidence="A"):
    """Petite clause fictive, au format de simulateur.build_clause."""
    return {
        "id": id_, "insurer": insurer, "line": line, "sub_line": "", "coverages": list(coverages),
        "form": id_, "category": category, "scope_literal": literal,
        "scope_potential": potential or literal, "carvebacks": list(carvebacks),
        "triggers": list(triggers), "evidence": evidence, "status": "", "summary": "",
        "source": "", "url": "",
    }


# --- Test 4 : ordre « la plus large » (6.3) ---------------------------------------

def test_widest_liste_vide():
    assert sim.widest_clause([]) is None


def test_widest_categorie_exclusion_avant_conditionnelle_avant_sous_limite_avant_non_adopte():
    classement = ["exclusion", "conditional", "sub-limit", "not-adopted"]
    clauses = [clause(id_=f"X-{i}", category=c) for i, c in enumerate(reversed(classement))]
    for rang, categorie in enumerate(classement):
        restantes = [c for c in clauses if c["category"] in classement[rang:]]
        assert sim.widest_clause(restantes)["category"] == categorie


def test_widest_la_categorie_prime_sur_les_exceptions():
    exclusion_avec_exceptions = clause(id_="X-2", carvebacks=["side_a", "securities"])
    conditionnelle_sans_exception = clause(id_="X-1", category="conditional")
    assert sim.widest_clause([conditionnelle_sans_exception, exclusion_avec_exceptions])["id"] == "X-2"


def test_widest_moins_d_exceptions_d_abord():
    aucune = clause(id_="X-3")
    une = clause(id_="X-2", carvebacks=["side_a"])
    plusieurs = clause(id_="X-1", carvebacks=["side_a", "securities"])
    assert sim.widest_clause([plusieurs, une, aucune])["id"] == "X-3"
    assert sim.widest_clause([plusieurs, une])["id"] == "X-2"


def test_widest_deux_ou_trois_exceptions_sont_a_egalite():
    deux = clause(id_="X-2", carvebacks=["a", "b"], literal="all_ai")
    trois = clause(id_="X-1", carvebacks=["a", "b", "c"], literal="genai")
    # Égalité sur les exceptions : la portée littérale tranche (toute IA > IA générative).
    assert sim.widest_clause([trois, deux])["id"] == "X-2"


def test_widest_portee_litterale():
    clauses = [clause(id_="X-1", literal="unspecified"), clause(id_="X-2", literal="genai"),
               clause(id_="X-3", literal="all_ai")]
    assert sim.widest_clause(clauses)["scope_literal"] == "all_ai"
    assert sim.widest_clause(clauses[:2])["scope_literal"] == "genai"


def test_widest_niveau_de_preuve():
    clauses = [clause(id_="X-1", evidence="D"), clause(id_="X-2", evidence="C"),
               clause(id_="X-3", evidence="B"), clause(id_="X-4", evidence="A")]
    for rang, lettre in enumerate("ABCD"):
        assert sim.widest_clause(clauses[::-1][rang:])["evidence"] == lettre


def test_widest_id_le_plus_petit_a_egalite():
    assert sim.widest_clause([clause(id_="X-9"), clause(id_="X-2"), clause(id_="X-5")])["id"] == "X-2"


# --- Test 5 : application de la portée (7.2), une ligne de la table par cas -------

TABLE_7_2 = [
    # (type d'IA, portée littérale, portée potentielle, résultat attendu)
    ("generative", "genai", "genai", "applies"),
    ("generative", "genai", "all_ai", "applies"),
    ("generative", "all_ai", "all_ai", "applies"),
    ("generative", "unspecified", "unspecified", "may_also_apply"),
    ("predictive", "all_ai", "all_ai", "applies"),
    ("predictive", "genai", "all_ai", "may_also_apply"),
    ("predictive", "genai", "genai", "not_applicable"),
    ("predictive", "unspecified", "unspecified", "may_also_apply"),
    ("agentic", "all_ai", "all_ai", "applies"),
    ("agentic", "genai", "genai", "may_also_apply"),
    ("agentic", "genai", "all_ai", "may_also_apply"),
    ("agentic", "unspecified", "unspecified", "may_also_apply"),
    ("n/a", "genai", "genai", "applies"),
    ("n/a", "all_ai", "all_ai", "applies"),
    ("n/a", "unspecified", "unspecified", "applies"),
]


@pytest.mark.parametrize("ai_type, literal, potential, attendu", TABLE_7_2)
def test_scope_result(ai_type, literal, potential, attendu):
    assert sim.scope_result(ai_type, literal, potential) == attendu


def test_scope_result_type_inconnu():
    with pytest.raises(ValueError):
        sim.scope_result("quantum", "genai", "genai")


# --- Tables fixes ------------------------------------------------------------------

def test_tables_fixes():
    assert sorted(sim.TRIGGERS) == [1, 2, 3, 4, 5, 6, 7]
    assert all(t["label"] and t["definition"] for t in sim.TRIGGERS.values())
    assert [p["name"] for p in sim.PROFILES] == [
        "Customer-service chatbot", "AI-generated marketing", "AI built into a product",
        "Automated hiring or credit decisions", "AI strategy told to investors",
    ]
    for p in sim.PROFILES:
        assert set(sim.RELEVANCE[p["name"]]) == set(sim.LINES)
        assert p["ai_type_default"] in {"generative", "predictive", "n/a"}
        for cellule in sim.RELEVANCE[p["name"]].values():
            assert cellule["level"] in {"primary", "secondary", "out-of-scope"}
            assert cellule["why"]


# --- Test 6 : constat par branche (7.4), corpus fictif ----------------------------

def test_hors_champ_sans_decompte():
    r = sim.line_finding(sim.INVESTORS, "n/a", "GL", [clause(line="GL")])
    assert r["out_of_scope"] is True
    assert r["message"] == "Outside this line's scope — not counted"
    assert r["n"] is None and r["counts"] is None and r["sentence"] is None


def test_chaque_resultat_et_phrase():
    clauses = [
        clause(id_="X-1", insurer="A", triggers=(5,)),                                    # exclude
        clause(id_="X-2", insurer="B", category="conditional", triggers=(6,)),            # partly
        clause(id_="X-3", insurer="C", category="sub-limit", triggers=(5,)),              # cap
        clause(id_="X-4", insurer="D", carvebacks=["securities"], triggers=(5,)),         # carve back
        clause(id_="X-5", insurer="E", triggers=(1,)),                                    # not triggered
        clause(id_="X-6", insurer="F", carvebacks=["securityholders_conditional"],
               triggers=(5,)),                                                            # partly
    ]
    r = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)
    assert r["n"] == 6
    assert r["counts"] == {"exclude": 1, "partly": 2, "cap": 1, "carve_back": 1,
                           "may_apply": 0, "not_triggered": 1}
    assert r["sentence"] == ("Of 6: 1 would exclude it, 2 would cover it only partly, 1 would cap it, "
                             "1 would carve it back, 1 would not be triggered.")
    assert r["may_also_apply_sentence"] is None
    assert r["relevance"] == "primary" and r["secondary"] is False


def test_termes_a_zero_omis():
    clauses = [clause(id_="X-1", insurer="A", triggers=(5,)), clause(id_="X-2", insurer="B", triggers=(6,))]
    r = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)
    assert r["sentence"] == "Of 2: 2 would exclude it."


def test_may_also_apply_compte_a_part():
    clauses = [
        clause(id_="X-1", insurer="A", line="GL", triggers=(2,)),
        clause(id_="X-2", insurer="B", line="GL", literal="unspecified", triggers=(2,)),
        clause(id_="X-3", insurer="C", line="GL", literal="genai", triggers=(1,)),
    ]
    r = sim.line_finding(sim.CHATBOT, "generative", "GL", clauses)
    assert r["n"] == 3
    assert r["counts"]["exclude"] == 2 and r["counts"]["may_apply"] == 1
    assert r["sentence"] == "Of 3: 2 would exclude it."
    assert r["may_also_apply_sentence"] == "+ 1 more may also apply (ambiguous wording)"
    assert r["small_sample"] is False


def test_phrase_sans_resultat_net():
    r = sim.line_finding(sim.CHATBOT, "generative", "GL",
                         [clause(line="GL", literal="unspecified", triggers=(2,))])
    assert r["sentence"] == "Of 1: no clause clearly applies."
    assert r["may_also_apply_sentence"] == "+ 1 more may also apply (ambiguous wording)"


def test_small_sample_et_aucune_clause():
    deux = [clause(id_="X-1", insurer="A", triggers=(5,)), clause(id_="X-2", insurer="B", triggers=(5,))]
    trois = deux + [clause(id_="X-3", insurer="C", triggers=(5,))]
    assert sim.line_finding(sim.INVESTORS, "n/a", "D&O", deux)["small_sample"] is True
    assert sim.line_finding(sim.INVESTORS, "n/a", "D&O", trois)["small_sample"] is False
    vide = sim.line_finding(sim.INVESTORS, "n/a", "D&O", [])
    assert vide["n"] == 0
    assert vide["empty_message"] == "No AI clause found on this line in the corpus."
    assert vide["sentence"] is None


def test_branche_secondaire():
    r = sim.line_finding(sim.CHATBOT, "generative", "D&O", [clause(triggers=(2,))])
    assert r["relevance"] == "secondary" and r["secondary"] is True
    assert r["secondary_message"] == "Secondary exposure for this use"
    principale = sim.line_finding(sim.CHATBOT, "generative", "GL", [clause(line="GL", triggers=(2,))])
    assert principale["secondary_message"] is None


def test_non_adoptees_et_organismes_de_normalisation_non_comptes():
    clauses = [
        clause(id_="X-1", insurer="A", triggers=(5,)),
        clause(id_="X-2", insurer="B", category="not-adopted", triggers=(5,)),
        clause(id_="X-3", insurer="ISO / Verisk", triggers=(5,)),
        clause(id_="X-4", insurer="AAIS", triggers=(5,)),
    ]
    r = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)
    assert r["n"] == 1 and [a["insurer"] for a in r["insurers"]] == ["A"]


def test_colonne_dno_epl():
    clauses = [
        clause(id_="X-1", insurer="A", coverages=["do", "epl"], triggers=(4,)),
        clause(id_="X-2", insurer="B", coverages=["do"], triggers=(4,)),
    ]
    emploi = sim.line_finding(sim.HIRING, "predictive", "D&O", clauses)
    assert emploi["column"] == "D&O / EPL"
    assert emploi["n"] == 1 and emploi["insurers"][0]["insurer"] == "A"
    autre = sim.line_finding(sim.CHATBOT, "generative", "D&O", [{**c, "triggers": [2]} for c in clauses])
    assert autre["column"] == "D&O" and autre["n"] == 2


def test_resultat_de_l_assureur_est_le_premier_de_l_ordre():
    # exclude > partly > cap > carve back
    clauses = [
        clause(id_="X-1", insurer="A", carvebacks=["securities"], triggers=(5,)),
        clause(id_="X-2", insurer="A", triggers=(5,)),
    ]
    r = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)
    assert r["insurers"][0]["result"] == "exclude"
    assert len(r["insurers"][0]["clauses"]) == 2
    clauses = [
        clause(id_="X-1", insurer="A", category="sub-limit", triggers=(5,)),
        clause(id_="X-2", insurer="A", carvebacks=["securities"], triggers=(5,)),
        clause(id_="X-3", insurer="A", category="conditional", triggers=(5,)),
    ]
    assert sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)["insurers"][0]["result"] == "partly"
    assert sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses[:2])["insurers"][0]["result"] == "cap"


def test_garantie_a_ne_vise_aucun_profil():
    r = sim.clause_result(sim.INVESTORS, "n/a", clause(carvebacks=["side_a"], triggers=(5,)))
    assert r == "exclude"


def test_note_garantie_a_seule_dans_la_liste_des_clauses_retenues():
    # Règle 7.4.4 : la note n'apparaît que si la garantie A est la seule exception.
    clauses = [clause(id_="X-1", insurer="A", carvebacks=["side_a"], triggers=(5,)),
               clause(id_="X-2", insurer="B", carvebacks=["side_a", "securities"], triggers=(5,)),
               clause(id_="X-3", insurer="C", triggers=(5,))]
    f = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses)
    notes = {c["id"]: c["note"] for a in f["insurers"] for c in a["clauses"]}
    assert notes == {"X-1": "Side A carve-back only (not relevant to the company)", "X-2": None, "X-3": None}


def test_type_d_ia_non_propose():
    with pytest.raises(ValueError):
        sim.line_finding(sim.CHATBOT, "predictive", "GL", [])
    with pytest.raises(ValueError):
        sim.line_finding("Profil inconnu", "generative", "GL", [])


# --- Test 7 : cas de référence réels (taxonomie, section 7), par id ----------------
# Correspondance : AIX-010 = Berkley PC 51380 ; AIX-044 = PC 51381 ; AIX-045 = PC 51382 ;
# AIX-019 = Cincinnati ML 3019 ; AIX-001 = ISO CG 40 47 ; AIX-002 = ISO CG 40 48.

def _lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def clauses_reelles():
    corpus = {ligne["id"]: ligne for ligne in _lire(CORPUS)}
    return [sim.build_clause(corpus[c["id"]], c) for c in _lire(CLASSIFICATION)]


@pytest.fixture(scope="module")
def par_id(clauses_reelles):
    return {c["id"]: c for c in clauses_reelles}


def test_investisseurs_dno_clause_par_clause(par_id):
    resultat = {i: sim.clause_result(sim.INVESTORS, "n/a", par_id[i])
                for i in ("AIX-010", "AIX-044", "AIX-045", "AIX-019")}
    assert resultat == {
        "AIX-010": "exclude",     # Berkley PC 51380
        "AIX-044": "exclude",     # Berkley PC 51381
        "AIX-045": "carve_back",  # Berkley PC 51382
        "AIX-019": "partly",      # Cincinnati ML 3019
    }


def test_investisseurs_dno_constat(clauses_reelles):
    r = sim.line_finding(sim.INVESTORS, "n/a", "D&O", clauses_reelles)
    assert r["n"] == 2
    assert r["counts"]["exclude"] == 1 and r["counts"]["partly"] == 1
    assert {a["insurer"]: a["result"] for a in r["insurers"]} == {
        "W. R. Berkley": "exclude", "Cincinnati Insurance": "partly"}
    assert r["sentence"] == "Of 2: 1 would exclude it, 1 would cover it only partly."


def test_decisions_predictif_dno_epl_seul_berkley_compte(clauses_reelles):
    r = sim.line_finding(sim.HIRING, "predictive", "D&O", clauses_reelles)
    assert r["column"] == "D&O / EPL"
    assert [a["insurer"] for a in r["insurers"]] == ["W. R. Berkley"]  # Cincinnati : pas d'EPL
    assert r["counts"]["exclude"] == 1 and r["n"] == 1
    assert r["sentence"] == "Of 1: 1 would exclude it."


def test_decisions_predictif_rc_g_formulaires_iso_en_may_also_apply(clauses_reelles, par_id):
    assert sim.clause_result(sim.HIRING, "predictive", par_id["AIX-001"]) == "may_apply"
    assert sim.clause_result(sim.HIRING, "predictive", par_id["AIX-002"]) == "may_apply"
    r = sim.line_finding(sim.HIRING, "predictive", "GL", clauses_reelles)
    assert r["relevance"] == "secondary" and r["secondary_message"] == "Secondary exposure for this use"
    great_american = next(a for a in r["insurers"] if a["insurer"] == "Great American")
    assert great_american["result"] == "may_apply"  # UMS 20 05 et UMU 20 45 reprennent la définition ISO
    # Décompte vérifié clause par clause : 20 assureurs, 1 exclut (Frederick Mutual, toute IA),
    # 12 « may also apply », 7 non déclenchés ; ISO / Verisk et AAIS sont hors matrice.
    assert r["n"] == 20
    assert r["counts"] == {"exclude": 1, "partly": 0, "cap": 0, "carve_back": 0,
                           "may_apply": 12, "not_triggered": 7}
    assert r["sentence"] == "Of 20: 1 would exclude it, 7 would not be triggered."
    assert r["may_also_apply_sentence"] == "+ 12 more may also apply (ambiguous wording)"

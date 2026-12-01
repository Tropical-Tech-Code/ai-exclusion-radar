"""Règles du simulateur (spécification 7, taxonomie 5 et 6).

Déterministe, sans réseau, sans écriture de fichier. Codes internes en anglais
(spécification 9). Les tables ci-dessous sont publiées dans data.json ; la page ne calcule rien.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

import groupes

Clause = dict[str, Any]

# --- Tables fixes ----------------------------------------------------------------

# Taxonomie 5.1 : liste fermée des 7 déclencheurs.
TRIGGERS: dict[int, dict[str, str]] = {
    1: {
        "label": "AI-generated content",
        "definition": "Damage caused by text, images, sound, video or code produced by AI, "
        "including harm to reputation or copyright.",
    },
    2: {
        "label": "Conversational agent",
        "definition": "Statements, promises or commitments made by a chatbot or virtual assistant.",
    },
    3: {
        "label": "AI in a product or service sold",
        "definition": "The insured's products or services that embed AI.",
    },
    4: {
        "label": "Automated decisions",
        "definition": "Decisions or recommendations made or assisted by AI "
        "(hiring, credit, diagnosis, pricing...).",
    },
    5: {
        "label": "AI governance and disclosures",
        "definition": "How the company oversees AI (policies, procedures, training) and what it "
        "says about AI to investors or the public.",
    },
    6: {
        "label": "Non-compliance with AI laws",
        "definition": "Breach of laws or regulations governing AI, and requests or orders from "
        "authorities linked to AI.",
    },
    7: {
        "label": "Failure to detect third-party AI",
        "definition": "Failure by the insured to spot AI-produced content from a third party "
        "(deepfake, forged document, impersonation fraud) where the loss results from it.",
    },
}

CHATBOT = "Customer-service chatbot"
MARKETING = "AI-generated marketing"
PRODUCT = "AI built into a product"
HIRING = "Automated hiring or credit decisions"
INVESTORS = "AI strategy told to investors"

# Spécification 7.1. `ai_types` vide = aucun sélecteur.
PROFILES: list[dict[str, Any]] = [
    {"name": CHATBOT, "triggers": [2, 1], "ai_type_default": "generative",
     "ai_types": ["generative", "agentic"]},
    {"name": MARKETING, "triggers": [1], "ai_type_default": "generative",
     "ai_types": ["generative"]},
    {"name": PRODUCT, "triggers": [3, 1], "ai_type_default": "generative",
     "ai_types": ["generative", "predictive", "agentic"]},
    {"name": HIRING, "triggers": [4, 6], "ai_type_default": "predictive",
     "ai_types": ["predictive", "generative", "agentic"]},
    {"name": INVESTORS, "triggers": [5, 6], "ai_type_default": "n/a", "ai_types": []},
]
PROFILES_BY_NAME: dict[str, dict[str, Any]] = {p["name"]: p for p in PROFILES}

LINES: tuple[str, ...] = ("GL", "D&O", "E&O", "Cyber")


def _cell(level: str, why: str) -> dict[str, str]:
    return {"level": level, "why": why}


# Taxonomie 6.2 : jugement éditorial, publié avec ses justifications.
RELEVANCE: dict[str, dict[str, dict[str, str]]] = {
    CHATBOT: {
        "GL": _cell("primary", "Coverage B (personal and advertising injury) covers defamation and "
                    "privacy harm caused by the chatbot's statements."),
        "D&O": _cell("secondary", "A claim against the entity over commitments made in its name is "
                     "possible but rare."),
        "E&O": _cell("primary", "Bad advice given to a client by the chatbot is a professional error."),
        "Cyber": _cell("primary", "A chatbot can leak personal data or be manipulated into doing so."),
    },
    MARKETING: {
        "GL": _cell("primary", "Advertising injury and copyright infringement in an advertisement."),
        "D&O": _cell("out-of-scope", "No typical management claim."),
        "E&O": _cell("secondary", "Mostly for agencies and content providers."),
        "Cyber": _cell("secondary", "The media liability cover of some cyber policies covers "
                       "published content."),
    },
    PRODUCT: {
        "GL": _cell("primary", "Products liability covers bodily injury and property damage caused "
                    "by the product."),
        "D&O": _cell("out-of-scope", "Falls under the investor profile if the company communicates "
                     "about this product."),
        "E&O": _cell("primary", "Technology E&O covers a product or service that fails to perform."),
        "Cyber": _cell("secondary", "Security flaw or data leak through the product."),
    },
    HIRING: {
        "GL": _cell("secondary", "Bodily injury or property damage caused by automated equipment."),
        "D&O": _cell("primary", "Hiring discrimination falls under EPL; only clauses covering EPL "
                     "are counted."),
        "E&O": _cell("primary", "A wrong credit decision or recommendation for a client."),
        "Cyber": _cell("secondary", "Personal data processing and penalties under AI laws."),
    },
    INVESTORS: {
        "GL": _cell("out-of-scope", "No bodily injury, property damage or advertising injury."),
        "D&O": _cell("primary", "Shareholder actions for AI-washing, the core AI risk in D&O."),
        "E&O": _cell("out-of-scope", "No service rendered to a client."),
        "Cyber": _cell("out-of-scope", "Not a cyber exposure for this use. Borderline case not "
                       "covered by the corpus: fiduciary liability if AI is used to run a pension plan."),
    },
}

# --- Messages et libellés --------------------------------------------------------

OUT_OF_SCOPE_MESSAGE = "Outside this line's scope — not counted"
SECONDARY_MESSAGE = "Secondary exposure for this use"
NO_CLAUSE_MESSAGE = "No AI clause found on this line in the corpus."
SIDE_A_NOTE = "Side A carve-back only (not relevant to the company)"
DNO_EPL_COLUMN = "D&O / EPL"

RESULT_PHRASES: dict[str, str] = {
    "exclude": "would exclude it",
    "partly": "would cover it only partly",
    "cap": "would cap it",
    "carve_back": "would carve it back",
    "not_triggered": "would not be triggered",
}
# Ordre de priorité du résultat d'un assureur (7.4, point 3).
RESULT_ORDER: tuple[str, ...] = ("exclude", "partly", "cap", "carve_back", "may_apply")

# Exceptions qui visent un profil (7.4, point 4) : seul le profil investisseurs.
UNCONDITIONAL_CARVEBACKS: dict[str, frozenset[str]] = {
    INVESTORS: frozenset({"securities", "securityholders"}),
}
CONDITIONAL_CARVEBACKS: dict[str, frozenset[str]] = {
    INVESTORS: frozenset({"securityholders_conditional"}),
}

# --- Conversion corpus.csv + classification.csv -> clause (codes anglais) ---------

LINE_CODES = {"RC G": "GL", "D&O": "D&O", "E&O": "E&O", "Cyber": "Cyber",
              "non précisée": "unspecified"}
CATEGORY_CODES = {"exclusion": "exclusion", "conditionnelle": "conditional",
                  "sous-limite": "sub-limit"}
SCOPE_CODES = {"ia_generative": "genai", "toute_ia": "all_ai", "non_precisee": "unspecified"}
CARVEBACK_CODES = {"garantie_A": "side_a", "titres": "securities", "actionnaires": "securityholders",
                   "actionnaires_sous_condition": "securityholders_conditional", "autre": "other"}
COVERAGE_CODES = {"do": "do", "epl": "epl", "fiduciaire": "fiduciary"}


def _split(valeur: str) -> list[str]:
    return [v for v in valeur.split(";") if v]


def build_clause(corpus_row: Mapping[str, str], classification_row: Mapping[str, str]) -> Clause:
    """Clause aux codes anglais, au format des entrées `clauses` de data.json (spécification 9).

    Une clause dont `statut_marche` contient « non adopté » reçoit la catégorie `not-adopted` :
    le statut issu des données l'emporte sur la classification (taxonomie, section 1).
    """
    statut = corpus_row["statut_marche"]
    category = "not-adopted" if "non adopté" in statut else CATEGORY_CODES[classification_row["categorie"]]
    return {
        "id": corpus_row["id"],
        "insurer": groupes.group_of(corpus_row["assureur"]),
        "line": LINE_CODES[corpus_row["branche"]],
        "sub_line": corpus_row["sous_branche"],
        "coverages": [COVERAGE_CODES[c] for c in _split(classification_row["garanties"])],
        "form": corpus_row["numero_formulaire"],
        "category": category,
        "scope_literal": SCOPE_CODES[classification_row["portee_litterale"]],
        "scope_potential": SCOPE_CODES[classification_row["portee_potentielle"]],
        "carvebacks": [CARVEBACK_CODES[c] for c in _split(classification_row["exceptions"])],
        "triggers": [int(t) for t in _split(classification_row["declencheurs"])],
        "evidence": corpus_row["niveau_preuve"],
        "status": statut,
        "summary": corpus_row["summary_en"],
        "source": corpus_row["source"],
        "url": corpus_row["url"],
    }


# --- Cas de référence (taxonomie, section 7) ---------------------------------------
# Valeurs attendues, aux codes anglais, des clauses retrouvées par id :
#   AIX-001 = ISO CG 40 47          AIX-002 = ISO CG 40 48
#   AIX-010 = Berkley PC 51380      AIX-044 = Berkley PC 51381
#   AIX-045 = Berkley PC 51382      AIX-019 = Cincinnati ML 3019
#   AIX-033 = Chubb (événements généralisés, niveau C)
#   AIX-041 = QBE (détournement d'accès à des modèles, niveau C)
# `triggers` vaut None quand le tableau dit « selon la source » (non testé).

_GL_TRIGGERS = frozenset({1, 2, 3, 4, 7})
_ALL_TRIGGERS = frozenset({1, 2, 3, 4, 5, 6, 7})
_DNO_COVERAGES = frozenset({"do", "epl", "fiduciary"})

REFERENCE_CASES: dict[str, dict[str, Any]] = {
    "AIX-001": {"category": "exclusion", "scope_literal": "genai", "scope_potential": "all_ai",
                "carvebacks": frozenset(), "triggers": _GL_TRIGGERS, "coverages": frozenset()},
    "AIX-002": {"category": "exclusion", "scope_literal": "genai", "scope_potential": "all_ai",
                "carvebacks": frozenset(), "triggers": _GL_TRIGGERS, "coverages": frozenset()},
    "AIX-010": {"category": "exclusion", "scope_literal": "all_ai", "scope_potential": "all_ai",
                "carvebacks": frozenset(), "triggers": _ALL_TRIGGERS, "coverages": _DNO_COVERAGES},
    "AIX-044": {"category": "exclusion", "scope_literal": "all_ai", "scope_potential": "all_ai",
                "carvebacks": frozenset({"side_a"}), "triggers": _ALL_TRIGGERS,
                "coverages": _DNO_COVERAGES},
    "AIX-045": {"category": "exclusion", "scope_literal": "all_ai", "scope_potential": "all_ai",
                "carvebacks": frozenset({"securities", "securityholders"}),
                "triggers": _ALL_TRIGGERS, "coverages": _DNO_COVERAGES},
    "AIX-019": {"category": "exclusion", "scope_literal": "genai", "scope_potential": "all_ai",
                "carvebacks": frozenset({"securityholders_conditional", "side_a"}),
                "triggers": _ALL_TRIGGERS, "coverages": frozenset({"do"})},
    "AIX-033": {"category": "conditional", "scope_literal": "unspecified",
                "scope_potential": "unspecified", "carvebacks": frozenset(), "triggers": None,
                "coverages": frozenset()},
    "AIX-041": {"category": "sub-limit", "scope_literal": "unspecified",
                "scope_potential": "unspecified", "carvebacks": frozenset(), "triggers": None,
                "coverages": frozenset()},
}


def matches_reference(clause: Clause) -> bool:
    """Vrai si la clause porte exactement les valeurs attendues de son cas de référence."""
    attendu = REFERENCE_CASES[clause["id"]]
    return (
        clause["category"] == attendu["category"]
        and clause["scope_literal"] == attendu["scope_literal"]
        and clause["scope_potential"] == attendu["scope_potential"]
        and set(clause["carvebacks"]) == attendu["carvebacks"]
        and set(clause["coverages"]) == attendu["coverages"]
        and (attendu["triggers"] is None or set(clause["triggers"]) == attendu["triggers"])
    )


def reference_consistency(clauses: Iterable[Clause]) -> tuple[int, int]:
    """(nombre de cas de référence conformes, nombre de cas de référence), par id."""
    par_id = {c["id"]: c for c in clauses}
    conformes = sum(1 for id_ in REFERENCE_CASES if id_ in par_id and matches_reference(par_id[id_]))
    return conformes, len(REFERENCE_CASES)


# --- 7.2 : application de la portée ----------------------------------------------

AI_TYPES = ("generative", "predictive", "agentic", "n/a")


def scope_result(ai_type: str, literal: str, potential: str) -> str:
    """Résultat de portée : « applies », « may_also_apply » ou « not_applicable » (7.2)."""
    if ai_type not in AI_TYPES:
        raise ValueError(f"type d'IA inconnu : {ai_type!r}")
    if ai_type == "n/a":
        return "applies"
    if ai_type == "generative":
        return "may_also_apply" if literal == "unspecified" else "applies"
    if ai_type == "predictive":
        if literal == "all_ai":
            return "applies"
        if literal == "genai":
            return "may_also_apply" if potential == "all_ai" else "not_applicable"
        return "may_also_apply"
    # agentic
    return "applies" if literal == "all_ai" else "may_also_apply"


# --- 6.3 : clause la plus large ---------------------------------------------------

_CATEGORY_RANK = {"exclusion": 0, "conditional": 1, "sub-limit": 2, "not-adopted": 3}
_SCOPE_RANK = {"all_ai": 0, "genai": 1, "unspecified": 2}
_EVIDENCE_RANK = {"A": 0, "B": 1, "C": 2, "D": 3}


def widest_clause(clauses: Sequence[Clause]) -> Clause | None:
    """La clause la plus large d'un assureur sur une branche (6.3) ; None si la liste est vide."""
    if not clauses:
        return None

    def cle(c: Clause) -> tuple[int, int, int, int, str]:
        return (
            _CATEGORY_RANK[c["category"]],
            min(len(c["carvebacks"]), 2),  # aucune < une < plusieurs
            _SCOPE_RANK[c["scope_literal"]],
            _EVIDENCE_RANK[c["evidence"]],
            c["id"],
        )

    return min(clauses, key=cle)


# --- 7.4 : constat par branche ----------------------------------------------------

def _profile(name: str) -> dict[str, Any]:
    try:
        return PROFILES_BY_NAME[name]
    except KeyError:
        raise ValueError(f"profil inconnu : {name!r}") from None


def _check_ai_type(profile: Mapping[str, Any], ai_type: str) -> None:
    allowed = {profile["ai_type_default"], *profile["ai_types"]}
    if ai_type not in allowed:
        raise ValueError(f"type d'IA {ai_type!r} non proposé pour le profil {profile['name']!r}")


def clause_result(profile_name: str, ai_type: str, clause: Clause) -> str | None:
    """Résultat d'une clause pour un profil : exclude, partly, cap, carve_back, may_apply, ou None.

    None = la clause ne vise pas le profil (déclencheurs sans croisement, portée non applicable,
    ou clause non adoptée).
    """
    profile = _profile(profile_name)
    if clause["category"] == "not-adopted":
        return None
    if not set(profile["triggers"]) & set(clause["triggers"]):
        return None
    portee = scope_result(ai_type, clause["scope_literal"], clause["scope_potential"])
    if portee == "not_applicable":
        return None
    if portee == "may_also_apply":
        return "may_apply"
    if clause["category"] == "conditional":
        return "partly"
    if clause["category"] == "sub-limit":
        return "cap"
    carvebacks = set(clause["carvebacks"])
    if carvebacks & UNCONDITIONAL_CARVEBACKS.get(profile_name, frozenset()):
        return "carve_back"
    if carvebacks & CONDITIONAL_CARVEBACKS.get(profile_name, frozenset()):
        return "partly"
    return "exclude"


def _sentence(n: int, counts: Mapping[str, int]) -> str:
    termes = [f"{counts[code]} {RESULT_PHRASES[code]}"
              for code in ("exclude", "partly", "cap", "carve_back", "not_triggered")
              if counts[code]]
    if not termes:
        return f"Of {n}: no clause clearly applies."
    return f"Of {n}: " + ", ".join(termes) + "."


def line_finding(profile_name: str, ai_type: str, line: str, clauses: Iterable[Clause]) -> dict[str, Any]:
    """Constat d'un profil sur une branche (7.4).

    `clauses` : clauses au format de `build_clause`. La fonction écarte elle-même les clauses
    d'une autre branche, les clauses « non adoptées » et les organismes de normalisation.
    Pour le profil « Automated hiring or credit decisions » en D&O, seules comptent les clauses
    dont `coverages` contient `epl` (colonne « D&O / EPL »).
    """
    profile = _profile(profile_name)
    _check_ai_type(profile, ai_type)
    cell = RELEVANCE[profile_name][line]
    column = DNO_EPL_COLUMN if (profile_name == HIRING and line == "D&O") else line

    resultat: dict[str, Any] = {
        "profile": profile_name, "ai_type": ai_type, "line": line, "column": column,
        "relevance": cell["level"], "why": cell["why"],
        "out_of_scope": False, "message": None,
        "secondary": cell["level"] == "secondary",
        "secondary_message": SECONDARY_MESSAGE if cell["level"] == "secondary" else None,
        "n": None, "counts": None, "insurers": [],
        "sentence": None, "may_also_apply_sentence": None,
        "small_sample": False, "empty_message": None,
    }
    if cell["level"] == "out-of-scope":
        resultat["out_of_scope"] = True
        resultat["message"] = OUT_OF_SCOPE_MESSAGE
        return resultat

    retenues = [c for c in clauses
                if c["line"] == line
                and c["category"] != "not-adopted"
                and not groupes.is_standard_body(c["insurer"])]
    if column == DNO_EPL_COLUMN:
        retenues = [c for c in retenues if "epl" in c["coverages"]]

    par_assureur: dict[str, list[Clause]] = {}
    for c in retenues:
        par_assureur.setdefault(c["insurer"], []).append(c)

    counts = {code: 0 for code in (*RESULT_ORDER, "not_triggered")}
    assureurs: list[dict[str, Any]] = []
    for nom in sorted(par_assureur):
        details = []
        for c in sorted(par_assureur[nom], key=lambda x: x["id"]):
            r = clause_result(profile_name, ai_type, c)
            if r is not None:
                # Règle 7.4.4 : garantie A seule = point de vue des assurés dirigeants, pas de l'entreprise.
                note = SIDE_A_NOTE if list(c["carvebacks"]) == ["side_a"] else None
                details.append({"id": c["id"], "form": c["form"], "result": r,
                                "evidence": c["evidence"], "note": note})
        presents = {d["result"] for d in details}
        final = next((code for code in RESULT_ORDER if code in presents), "not_triggered")
        counts[final] += 1
        assureurs.append({"insurer": nom, "result": final, "clauses": details})

    n = len(assureurs)
    resultat["n"] = n
    resultat["counts"] = counts
    resultat["insurers"] = assureurs
    if n == 0:
        resultat["empty_message"] = NO_CLAUSE_MESSAGE
        return resultat
    resultat["sentence"] = _sentence(n, counts)
    if counts["may_apply"]:
        resultat["may_also_apply_sentence"] = (
            f"+ {counts['may_apply']} more may also apply (ambiguous wording)"
        )
    resultat["small_sample"] = n < 3
    return resultat

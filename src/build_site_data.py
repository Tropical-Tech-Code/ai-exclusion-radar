"""Produit site/data.json (spécification 9) et site/corpus.csv (spécification 10).

Déterministe, sans réseau. `build()` ne lit ni n'écrit aucun fichier ; seul `main()` écrit.
Liste blanche : seules les colonnes et les clés des sections 9 et 10 sont exportées. Les
colonnes `texte_reformule` et `note` du corpus, et les champs `justification` et
`commentaire` de la classification, ne sortent jamais.
Le script est lancé à la main par l'auteur : il n'affiche que des comptages.
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

import groupes
import simulateur as sim

RACINE = Path(__file__).resolve().parent.parent
CORPUS_CSV = RACINE / "data" / "processed" / "corpus.csv"
CLASSIFICATION_CSV = RACINE / "data" / "processed" / "classification.csv"
SITE_DIR = RACINE / "site"

# Notés dans CLAUDE.md (Décisions du 26/11/2026).
CORPUS_FROZEN_ON = "2026-11-17"
CLASSIFIED_ON = "2026-11-26"
CLASSIFICATION_METHOD = "single pass, Claude Code session, published rulebook"
CLASSIFICATION_MODEL = "Claude Sonnet 5.5 (claude-sonnet-5-5)"  # id confirmé par /status le 01/12/2026

# Spécification 10 : liste blanche de site/corpus.csv.
SITE_CORPUS_COLUMNS: list[str] = [
    "id", "insurer", "line", "sub_line", "coverages", "form_number", "title", "instrument_type",
    "market_status", "source", "url", "date", "date_type", "jurisdiction", "short_quote", "summary",
    "evidence_level", "verification_status", "category", "scope_literal", "scope_potential",
    "carvebacks", "triggers",
]

# Colonnes du corpus recopiées telles quelles : colonne du site <- colonne du corpus.
_COPIED: dict[str, str] = {
    "sub_line": "sous_branche", "form_number": "numero_formulaire", "title": "intitule",
    "instrument_type": "type_instrument", "market_status": "statut_marche", "source": "source",
    "url": "url", "date": "date", "date_type": "type_date", "jurisdiction": "juridiction",
    "short_quote": "extrait_court", "summary": "summary_en", "evidence_level": "niveau_preuve",
    "verification_status": "statut_verif",
}

# Spécification 9 : clés de data.json.
DATA_KEYS: list[str] = ["meta", "classification", "triggers", "profiles", "relevance",
                        "standard_forms", "clauses", "matrix", "findings"]
META_KEYS: list[str] = ["corpus_frozen_on", "generated_on", "n_clauses", "n_insurers",
                        "n_unspecified_line", "n_ambiguous_scope"]
CLASSIFICATION_KEYS: list[str] = ["method", "model", "classified_on", "human_reviewed",
                                  "reference_cases_consistent"]
STANDARD_FORM_KEYS: list[str] = ["id", "form", "line", "sub_line", "scope_literal",
                                 "scope_potential", "wider_potential", "status", "evidence"]
CLAUSE_KEYS: list[str] = ["id", "insurer", "line", "sub_line", "coverages", "form", "category",
                          "scope_literal", "scope_potential", "carvebacks", "triggers", "evidence",
                          "status", "summary", "source", "url"]

# Spécification 9 : un constat par profil, type d'IA proposé et branche (résultat de line_finding).
FINDING_KEYS: list[str] = ["column", "relevance", "out_of_scope", "secondary", "small_sample", "n",
                           "counts", "sentence", "may_also_apply_sentence", "outside_scope_message",
                           "secondary_message", "empty_message", "kept_clauses"]
KEPT_CLAUSE_KEYS: list[str] = ["insurer", "id", "form", "result", "evidence", "note"]

# Spécification 9 : une case de la matrice (clause la plus large, 6.3).
MATRIX_CELL_KEYS: list[str] = ["id", "category", "evidence", "scope_literal", "wider_potential",
                               "has_carvebacks", "form", "sub_line", "more"]

Row = Mapping[str, str]

# --- Traductions (livrables publics en anglais) -------------------------------------------------
# Une table par champ public issu du corpus (en français). Clé = valeur du corpus, valeur = texte
# publié. Une valeur absente de sa table lève une erreur : aucune valeur non traduite ne passe.

SUB_LINES: dict[str, str] = {
    "Cyber": "Cyber",
    "Cyber ; réglementaire": "Cyber; regulatory",
    "D&O : 7 polices (sociétés cotées et non cotées, associations, copropriétés, institutions "
    "financières, santé, enseignement)":
        "D&O: 7 policies (listed and private companies, associations, condominiums, financial "
        "institutions, healthcare, education)",
    "D&O, EPL, fiduciaire": "D&O, EPL, fiduciary",
    "D&O, EPL, fiduciaire (police PC 51000)": "D&O, EPL, fiduciary (policy PC 51000)",
    "E&O technologie et cyber intégrés ; RC média": "Tech E&O with built-in cyber; media liability",
    "Excess": "Excess",
    "Multirisque PME (BOP)": "Small-business package (BOP)",
    "Multirisque artisans (BOP)": "Artisan contractors package (BOP)",
    "Package commercial": "Commercial package",
    "Produits / après livraison": "Products / completed operations",
    "RC agricole (programme AgriPak)": "Farm liability (AgriPak program)",
    "RC agricole, garantie I seule": "Farm liability, coverage I only",
    "RC générale": "General liability",
    "RC générale ; BOP": "General liability; BOP",
    "RC générale ; umbrella ; BOP": "General liability; umbrella; BOP",
    "RC générale, garantie B seule": "General liability, coverage B only",
    "RC générale, garanties A et B": "General liability, coverages A and B",
    "RC générale, umbrella, package": "General liability, umbrella, package",
    "RC média": "Media liability",
    "RC professionnelle": "Professional liability",
    "Umbrella": "Umbrella",
    "Umbrella (Commercial Umbrella Policy)": "Umbrella (Commercial Umbrella Policy)",
    "Umbrella (Specialty Umbrella Policy)": "Umbrella (Specialty Umbrella Policy)",
    "Umbrella ; BOP": "Umbrella; BOP",
    "Umbrella et excess": "Umbrella and excess",
    "Umbrella, garantie B seule": "Umbrella, coverage B only",
    "Umbrella, garanties A et B": "Umbrella, coverages A and B",
    "non précisée": "not specified",
}

# Mentions écrites à la place (ou à la suite) du numéro de formulaire ; un numéro seul est publié tel quel.
FORM_MENTIONS: dict[str, str] = {          # valeur entière
    "": "",                                # la page affiche « no form number »
    "non détaillé": "not detailed",
    "non communiqué": "not disclosed",
}
FORM_SUFFIXES: dict[str, str] = {          # fin de valeur, après le numéro
    "(adoption)": "(adopted)",
    "(adoption, rapportée)": "(adopted, reported)",
    "(rapporté)": "(reported)",
}

INSTRUMENT_TYPES: dict[str, str] = {
    "exclusion": "exclusion",
    "exclusion (adoption ISO)": "exclusion (ISO form adopted)",
    "exclusion ciblée (événement systémique)": "targeted exclusion (systemic event)",
    "sous-limite": "sub-limit",
    "spécimen (reprend PC 51380)": "specimen (reuses PC 51380)",
}

DATE_TYPES: dict[str, str] = {
    "données au": "data as of",
    "décision (MI)": "decision (MI)",
    "décision (WA)": "decision (WA)",
    "dépôt (MI)": "filing (MI)",
    "dépôt (année)": "filing (year)",
    "inconnue": "unknown",
    "publication": "publication",
    "vu dans la base": "seen in database",
    "édition": "edition",
    "édition (rapportée)": "edition (reported)",
}

VERIFICATION_STATUSES: dict[str, str] = {
    "vérifié": "verified",
    "à vérifier": "to be verified",
}

MARKET_STATUSES: dict[str, str] = {
    "approuvé (MI, 2025-07-31)": "approved (MI, 2025-07-31)",
    "approuvé (MI, 2025-07-31) ; en attente (TX, 2026-06)":
        "approved (MI, 2025-07-31); pending (TX, 2026-06)",
    "approuvé (MI, 2026-02-17)": "approved (MI, 2026-02-17)",
    "approuvé (MI, 2026-03-18)": "approved (MI, 2026-03-18)",
    "approuvé (MI, 2026-06-03)": "approved (MI, 2026-06-03)",
    "approuvé (MI, 2026-06-08)": "approved (MI, 2026-06-08)",
    "approuvé (MI, 2026-07-02)": "approved (MI, 2026-07-02)",
    "approuvé (MI, 2026-09-14)": "approved (MI, 2026-09-14)",
    "approuvé (WA, 2025-11-14 ; MI, 2025-11-05)": "approved (WA, 2025-11-14; MI, 2025-11-05)",
    "approuvé (WA, 2025-11-14)": "approved (WA, 2025-11-14)",
    "approuvé (rapporté)": "approved (reported)",
    "approuvé ou enregistré dans 12 États (CT, FL, GA, IA, IL, IN, MA, MD, NC, OH, PA, WI), "
    "du 21/08 au 13/11/2025 ; variante ML 3019 IL":
        "approved or registered in 12 states (CT, FL, GA, IA, IL, IN, MA, MD, NC, OH, PA, WI), "
        "from 2025-08-21 to 2025-11-13; variant ML 3019 IL",
    "contradictoire : non-adoption ISO en MI": "contradictory sources: ISO non-adoption in MI",
    "contradictoire : report d'adoption ISO en MI (2025-11-03)":
        "contradictory sources: ISO adoption postponed in MI (2025-11-03)",
    "déposé": "filed",
    "déposé (CA)": "filed (CA)",
    "déposé (rapporté)": "filed (reported)",
    "déposé ; mise en œuvre non prévue à court terme": "filed; no short-term rollout planned",
    "en attente (MI)": "pending (MI)",
    "en développement (non appliqué)": "in development (not applied)",
    "enregistré (CT, 16/01/2025, MRTN-134295516) ; autres États non vérifiés":
        "registered (CT, 2025-01-16, MRTN-134295516); other states not verified",
    "enregistré (CT, 16/01/2025, dépôt EPL MRTN-134295516) ; dépôt D&O jumeau MRTN-134295476 retiré "
    "le 12/09/2025 après une objection portant sur la période de déclaration prolongée, sans lien "
    "avec l'exclusion IA ; autres États non vérifiés":
        "registered (CT, 2025-01-16, EPL filing MRTN-134295516); twin D&O filing MRTN-134295476 "
        "withdrawn on 2025-09-12 after an objection about the extended reporting period, unrelated "
        "to the AI exclusion; other states not verified",
    "non adopté (rapporté)": "not adopted (reported)",
    "négocié avec des courtiers": "negotiated with brokers",
    "proposé (rédaction rapportée)": "proposed (wording reported)",
    "présenté au marché (pas un assureur)": "presented to the market (not an insurer)",
    "rejeté (MI, 2026-01-06) ; déposé ailleurs": "rejected (MI, 2026-01-06); filed elsewhere",
    "retiré": "withdrawn",
}

JURISDICTIONS: dict[str, str] = {
    "UK (Lloyd's)": "UK (Lloyd's)",
    "UK (marché de Londres)": "UK (London market)",
    "US": "US",
    "US (10 États selon Risklytics)": "US (10 states according to Risklytics)",
    "US (11 États selon Risklytics)": "US (11 states according to Risklytics)",
    "US (12 États selon Risklytics)": "US (12 states according to Risklytics)",
    "US (12 États)": "US (12 states)",
    "US (36 États selon Risklytics)": "US (36 states according to Risklytics)",
    "US (40 États selon Risklytics)": "US (40 states according to Risklytics)",
    "US (multiétats)": "US (multistate)",
    "US (État non précisé)": "US (state not specified)",
    "US ; CT vérifié": "US; CT verified",
    "US-CA": "US-CA",
    "US-CT": "US-CT",
    "US-IL": "US-IL",
    "US-MI": "US-MI",
    "US-MI (dépôt multiétats)": "US-MI (multistate filing)",
    "US-WA, US-MI": "US-WA, US-MI",
    "non précisée": "not specified",
    "à vérifier (marché de Londres / international)": "to be verified (London market / international)",
}

# Titres : un titre officiel anglais reste tel quel (les tirets « – » des formulaires sont conservés).
TITLES: dict[str, str] = {
    "Exclusion IA (non détaillée)": "AI exclusion (not detailed)",
    "Exclusion des incidents IA généralisés": "Exclusion of widespread AI incidents",
    "Exclusion – Artificial Intelligence": "Exclusion – Artificial Intelligence",
    "Exclusion – Generative Artificial Intelligence": "Exclusion – Generative Artificial Intelligence",
    "Exclusion – Generative Artificial Intelligence (Coverage B Only)":
        "Exclusion – Generative Artificial Intelligence (Coverage B Only)",
    "Exclusion – Generative Artificial Intelligence (Coverage I Only)":
        "Exclusion – Generative Artificial Intelligence (Coverage I Only)",
    "Exclusions IA (approbations rapportées)": "AI exclusions (approvals reported)",
    "Exclusions IA approuvées puis non adoptées": "AI exclusions approved then not adopted",
    "Exclusions IA propres (en remplacement des formulaires ISO)":
        "Insurer's own AI exclusions (replacing ISO forms)",
    "Exclusions d'IA générative fondées sur ISO": "ISO-based generative AI exclusions",
    "Generative AI exclusion (version retirée)": "Generative AI exclusion (withdrawn version)",
    "Generative Artificial Intelligence Exclusion and Non-Recognition of Erosion of Underlying Limits (Limited)":
        "Generative Artificial Intelligence Exclusion and Non-Recognition of Erosion of Underlying Limits (Limited)",
    "Generative Artificial Intelligence – Exclusion": "Generative Artificial Intelligence – Exclusion",
    "ISO 2025 et modifications propres": "ISO 2025 and own modifications",
    "Limitation des pertes IA liées à des violations réglementaires":
        "Limitation of AI losses linked to regulatory violations",
    "Artificial Intelligence Exclusion": "Artificial Intelligence Exclusion",
    "Artificial Intelligence Exclusion (Absolute)": "Artificial Intelligence Exclusion (Absolute)",
    "Artificial Intelligence Exclusion (Securities Claim and Securityholder Carve Back)":
        "Artificial Intelligence Exclusion (Securities Claim and Securityholder Carve Back)",
    "Artificial Intelligence Exclusion (Side A Carve Back)":
        "Artificial Intelligence Exclusion (Side A Carve Back)",
    "Artificial intelligence exclusion": "Artificial intelligence exclusion",
    "Generative AI content exclusion": "Generative AI content exclusion",
    "Generative Artificial Intelligence Exclusion": "Generative Artificial Intelligence Exclusion",
    "Sous-limite LLMjacking": "LLMjacking sub-limit",
    "Specimen absolute exclusion for AI risks": "Specimen absolute exclusion for AI risks",
}

# Sources : les noms propres (éditeurs, numéros de dépôt SERFF) sont conservés ; seules les mentions
# françaises sont traduites.
SOURCES: dict[str, str] = {
    "Beinsure ; PYMNTS (d'après le FT)": "Beinsure; PYMNTS (citing the FT)",
    "FilingFocus (mises à jour récentes)": "FilingFocus (recent updates)",
    "Life Insurance International (d'après le FT)": "Life Insurance International (citing the FT)",
    "Présentation DAC Beachcroft au LMA Wordings Forum":
        "DAC Beachcroft presentation at the LMA Wordings Forum",
    "Risklytics (tracker et page Michigan)": "Risklytics (tracker and Michigan page)",
    "Risklytics, page Michigan (données SERFF au 16/09/2026)":
        "Risklytics, Michigan page (SERFF data as of 2026-09-16)",
    "Tom's Hardware ; The Outpost (d'après le FT)": "Tom's Hardware; The Outpost (citing the FT)",
    "Vorp Labs, registre des exclusions IA (sept. 2026)": "Vorp Labs, AI exclusions register (Sept. 2026)",
    "FilingFocus": "FilingFocus",
    "Hunton Andrews Kurth (Law360)": "Hunton Andrews Kurth (Law360)",
    "Hunton Andrews Kurth ; National Law Review": "Hunton Andrews Kurth; National Law Review",
    "Risklytics (tracker)": "Risklytics (tracker)",
    "SERFF CT MRTN-134295516": "SERFF CT MRTN-134295516",
    "SERFF OH CNNA-134641044 ; Risklytics ; FilingFocus": "SERFF OH CNNA-134641044; Risklytics; FilingFocus",
    "The Information (payant) ; Risklytics": "The Information (paywalled); Risklytics",
    "The Information (payant), repris par Vorp Labs": "The Information (paywalled), picked up by Vorp Labs",
    "The Insurer, via Reuters (oct. 2025)": "The Insurer, via Reuters (Oct. 2025)",
    "Vorp Labs ; National Law Review (Hunton) ; SERFF CT MRTN-134295516":
        "Vorp Labs; National Law Review (Hunton); SERFF CT MRTN-134295516",
    "Vorp Labs ; Risklytics Michigan": "Vorp Labs; Risklytics Michigan",
    "Vorp Labs ; SERFF Washington GACX-134710006": "Vorp Labs; SERFF Washington GACX-134710006",
}

# Colonne publique du site <- table de traduction (le numéro de formulaire a sa propre fonction).
_TABLES: dict[str, dict[str, str]] = {
    "sub_line": SUB_LINES, "instrument_type": INSTRUMENT_TYPES, "market_status": MARKET_STATUSES,
    "date_type": DATE_TYPES, "verification_status": VERIFICATION_STATUSES,
    "jurisdiction": JURISDICTIONS, "title": TITLES, "source": SOURCES,
}

# Dates : format ISO AAAA-MM-JJ ; une date connue seulement au mois ou à l'année reste AAAA-MM ou AAAA.
_DATE_ISO = re.compile(r"\d{4}(-\d{2}(-\d{2})?)?")


def check_date(valeur: str) -> str:
    if valeur and not _DATE_ISO.fullmatch(valeur):
        raise ValueError(f"date hors format ISO : {valeur!r}")
    return valeur


def _translate(champ: str, valeur: str) -> str:
    try:
        return _TABLES[champ][valeur]
    except KeyError:
        raise ValueError(f"valeur sans traduction pour {champ} : {valeur!r}") from None


def translate_form(valeur: str) -> str:
    """Numéro de formulaire publié : mentions et suffixes traduits, numéro conservé."""
    if valeur in FORM_MENTIONS:
        return FORM_MENTIONS[valeur]
    for suffixe, traduit in FORM_SUFFIXES.items():
        if valeur.endswith(suffixe):
            return valeur[: -len(suffixe)] + traduit
    if not valeur.isascii():  # une mention française accentuée non prévue
        raise ValueError(f"numéro de formulaire sans traduction : {valeur!r}")
    return valeur


def _publish(clause: sim.Clause) -> sim.Clause:
    """Copie d'une clause avec les champs publics en anglais (sub_line, form, status)."""
    return {**clause,
            "sub_line": _translate("sub_line", clause["sub_line"]),
            "form": translate_form(clause["form"]),
            "status": _translate("market_status", clause["status"]),
            "source": _translate("source", clause["source"])}


def _findings(clauses: Sequence[sim.Clause]) -> dict[str, dict[str, dict[str, dict[str, Any]]]]:
    """Constats du simulateur : findings[profil][type d'IA][branche], calculés ici, jamais par la page."""
    resultat: dict[str, dict[str, dict[str, dict[str, Any]]]] = {}
    for profil in sim.PROFILES:
        nom = profil["name"]
        types = profil["ai_types"] or [profil["ai_type_default"]]  # sans sélecteur : type par défaut
        resultat[nom] = {}
        for type_ia in types:
            resultat[nom][type_ia] = {}
            for ligne in sim.LINES:
                f = sim.line_finding(nom, type_ia, ligne, clauses)
                resultat[nom][type_ia][ligne] = {
                    "column": f["column"],
                    "relevance": f["relevance"],
                    "out_of_scope": f["out_of_scope"],
                    "secondary": f["secondary"],
                    "small_sample": f["small_sample"],
                    "n": f["n"],
                    "counts": dict(f["counts"]) if f["counts"] is not None else None,
                    "sentence": f["sentence"],
                    "may_also_apply_sentence": f["may_also_apply_sentence"],
                    "outside_scope_message": f["message"],
                    "secondary_message": f["secondary_message"],
                    "empty_message": f["empty_message"],
                    "kept_clauses": [
                        {"insurer": a["insurer"], "id": c["id"], "form": c["form"],
                         "result": c["result"], "evidence": c["evidence"], "note": c["note"]}
                        for a in f["insurers"] for c in a["clauses"]
                    ],
                }
    return resultat


def _matrix(clauses: Sequence[sim.Clause]) -> list[dict[str, Any]]:
    """Matrice assureur × branche (spécification 6.3) : la clause la plus large de chaque case.

    Un assureur par ligne, triés par nom ; une case vide vaut None. La page affiche sans recalcul.
    """
    assureurs = sorted({c["insurer"] for c in clauses if c["line"] in sim.LINES}, key=str.casefold)
    lignes: list[dict[str, Any]] = []
    for nom in assureurs:
        cases: dict[str, dict[str, Any] | None] = {}
        for branche in sim.LINES:
            liste = [c for c in clauses if c["insurer"] == nom and c["line"] == branche]
            retenue = sim.widest_clause(liste)
            cases[branche] = None if retenue is None else {
                "id": retenue["id"],
                "category": retenue["category"],
                "evidence": retenue["evidence"],
                "scope_literal": retenue["scope_literal"],
                "wider_potential": retenue["scope_potential"] != retenue["scope_literal"],
                "has_carvebacks": bool(retenue["carvebacks"]),
                "form": retenue["form"],
                "sub_line": retenue["sub_line"],
                "more": len(liste) - 1,
            }
        lignes.append({"insurer": nom, "cells": cases})
    return lignes


def _site_row(row: Row, clause: sim.Clause | None) -> dict[str, str]:
    """Une ligne de site/corpus.csv ; les champs de classification sont vides si la ligne n'est pas classée."""
    site = {"id": row["id"],
            "insurer": groupes.group_of(row["assureur"]),
            "line": sim.LINE_CODES[row["branche"]]}
    for colonne_site, colonne_corpus in _COPIED.items():
        valeur = row[colonne_corpus]
        if colonne_site in _TABLES:
            valeur = _translate(colonne_site, valeur)
        elif colonne_site == "date":
            valeur = check_date(valeur)
        site[colonne_site] = valeur
    site["form_number"] = translate_form(row["numero_formulaire"])
    if clause is None:
        site.update(coverages="", category="", scope_literal="", scope_potential="",
                    carvebacks="", triggers="")
    else:
        site.update(
            coverages=";".join(clause["coverages"]), category=clause["category"],
            scope_literal=clause["scope_literal"], scope_potential=clause["scope_potential"],
            carvebacks=";".join(clause["carvebacks"]),
            triggers=";".join(str(t) for t in clause["triggers"]),
        )
    return {colonne: site[colonne] for colonne in SITE_CORPUS_COLUMNS}


def build(corpus: Sequence[Row], classification: Sequence[Row],
          generated_on: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Renvoie (data pour data.json, lignes pour corpus.csv) sans rien écrire."""
    classes = {ligne["id"]: ligne for ligne in classification}
    inconnus = set(classes) - {ligne["id"] for ligne in corpus}
    if inconnus:
        raise ValueError(f"identifiants classés absents du corpus : {sorted(inconnus)}")

    clauses_toutes: list[sim.Clause] = []
    corpus_rows: list[dict[str, str]] = []
    for row in sorted(corpus, key=lambda r: r["id"]):
        classe = classes.get(row["id"])
        clause = _publish(sim.build_clause(row, classe)) if classe is not None else None
        corpus_rows.append(_site_row(row, clause))
        if clause is not None:
            clauses_toutes.append(clause)

    formulaires = [c for c in clauses_toutes if groupes.is_standard_body(c["insurer"])]
    matrice = [c for c in clauses_toutes if not groupes.is_standard_body(c["insurer"])]

    conformes, total = sim.reference_consistency(clauses_toutes)
    data: dict[str, Any] = {
        "meta": {
            "corpus_frozen_on": CORPUS_FROZEN_ON,
            "generated_on": generated_on,
            "n_clauses": len(clauses_toutes),
            "n_insurers": len({c["insurer"] for c in matrice}),
            "n_unspecified_line": sum(1 for c in clauses_toutes if c["line"] == "unspecified"),
            "n_ambiguous_scope": sum(1 for c in clauses_toutes
                                     if c["scope_literal"] != c["scope_potential"]),
        },
        "classification": {
            "method": CLASSIFICATION_METHOD,
            "model": CLASSIFICATION_MODEL,
            "classified_on": CLASSIFIED_ON,
            "human_reviewed": False,
            "reference_cases_consistent": f"{conformes}/{total}",
        },
        "triggers": {str(numero): dict(t) for numero, t in sim.TRIGGERS.items()},
        "profiles": [dict(p) for p in sim.PROFILES],
        "relevance": {nom: {ligne: dict(cellule) for ligne, cellule in lignes.items()}
                      for nom, lignes in sim.RELEVANCE.items()},
        "standard_forms": [
            {"id": c["id"], "form": c["form"], "line": c["line"], "sub_line": c["sub_line"],
             "scope_literal": c["scope_literal"], "scope_potential": c["scope_potential"],
             "wider_potential": c["scope_potential"] != c["scope_literal"],
             "status": c["status"], "evidence": c["evidence"]}
            for c in formulaires
        ],
        "clauses": [{cle: c[cle] for cle in CLAUSE_KEYS} for c in matrice],
        "matrix": _matrix(matrice),
        "findings": _findings(clauses_toutes),
    }
    return data, corpus_rows


def to_json(data: Mapping[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def rows_to_csv(rows: Sequence[Mapping[str, str]]) -> str:
    sortie = io.StringIO()
    ecrivain = csv.DictWriter(sortie, fieldnames=SITE_CORPUS_COLUMNS, lineterminator="\n")
    ecrivain.writeheader()
    ecrivain.writerows(rows)
    return sortie.getvalue()


def _read(chemin: Path) -> list[dict[str, str]]:
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(generated_on: str | None = None, out_dir: Path = SITE_DIR) -> None:
    """Écrit site/data.json et site/corpus.csv. N'affiche que des comptages."""
    data, rows = build(_read(CORPUS_CSV), _read(CLASSIFICATION_CSV),
                       generated_on or date.today().isoformat())
    out_dir.mkdir(exist_ok=True)
    (out_dir / "data.json").write_text(to_json(data), encoding="utf-8")
    (out_dir / "corpus.csv").write_text(rows_to_csv(rows), encoding="utf-8", newline="")
    meta = data["meta"]
    print(f"site/data.json : {meta['n_clauses']} clauses classées, {meta['n_insurers']} assureurs, "
          f"{len(data['standard_forms'])} formulaires standard, {len(data['clauses'])} clauses en matrice ; "
          f"cas de référence {data['classification']['reference_cases_consistent']}")
    print(f"site/corpus.csv : {len(rows)} lignes, {len(SITE_CORPUS_COLUMNS)} colonnes")


if __name__ == "__main__":
    main()

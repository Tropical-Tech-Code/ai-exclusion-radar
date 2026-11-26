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
CLASSIFICATION_MODEL = "Claude Sonnet 5.5 (claude-sonnet-5-5)"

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
                        "standard_forms", "clauses"]
META_KEYS: list[str] = ["corpus_frozen_on", "generated_on", "n_clauses", "n_insurers",
                        "n_unspecified_line", "n_ambiguous_scope"]
CLASSIFICATION_KEYS: list[str] = ["method", "model", "classified_on", "human_reviewed",
                                  "reference_cases_consistent"]
STANDARD_FORM_KEYS: list[str] = ["id", "form", "line", "sub_line", "scope_literal",
                                 "scope_potential", "status", "evidence"]
CLAUSE_KEYS: list[str] = ["id", "insurer", "line", "sub_line", "coverages", "form", "category",
                          "scope_literal", "scope_potential", "carvebacks", "triggers", "evidence",
                          "status", "summary", "source", "url"]

Row = Mapping[str, str]


def _site_row(row: Row, clause: sim.Clause | None) -> dict[str, str]:
    """Une ligne de site/corpus.csv ; les champs de classification sont vides si la ligne n'est pas classée."""
    site = {"id": row["id"],
            "insurer": groupes.group_of(row["assureur"]),
            "line": sim.LINE_CODES[row["branche"]]}
    for colonne_site, colonne_corpus in _COPIED.items():
        site[colonne_site] = row[colonne_corpus]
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
        clause = sim.build_clause(row, classe) if classe is not None else None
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
             "status": c["status"], "evidence": c["evidence"]}
            for c in formulaires
        ],
        "clauses": [{cle: c[cle] for cle in CLAUSE_KEYS} for c in matrice],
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

"""Contrôle du corpus et de l'étiquetage manuel (étape 1 de la spécification).

Bibliothèque standard uniquement. Lecture seule : aucun fichier n'est écrit.
Le rapport n'affiche que des identifiants, des noms de colonnes et des comptages,
jamais le contenu des lignes.
"""

import csv
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CHEMIN_CORPUS = RACINE / "data" / "processed" / "corpus.csv"
CHEMIN_ETIQUETTES = RACINE / "data" / "processed" / "labels_manuels.csv"

# Spécification 2.1
COLONNES_CORPUS = [
    "id", "assureur", "branche", "sous_branche", "numero_formulaire", "intitule",
    "type_instrument", "statut_marche", "source", "url", "date", "type_date",
    "juridiction", "extrait_court", "texte_reformule", "niveau_preuve",
    "statut_verif", "note", "summary_en",
]
BRANCHES = {"RC G", "D&O", "E&O", "Cyber", "non précisée"}
NIVEAUX_PREUVE = {"A", "B", "C", "D"}
STATUTS_VERIF = {"à vérifier", "vérifié"}
TYPES_INSTRUMENT = {
    "exclusion",
    "exclusion (adoption ISO)",
    "exclusion ciblée (événement systémique)",
    "sous-limite",
}
PREFIXE_SPECIMEN = "spécimen"
PREFIXE_RETIRE = "retiré"
FORMAT_ID = re.compile(r"^AIX-\d{3}$")

# Spécification 2.2
COLONNES_ETIQUETTES = [
    "id", "categorie", "portee_litterale", "portee_potentielle",
    "exceptions", "declencheurs", "garanties", "commentaire",
]
CATEGORIES = {"exclusion", "conditionnelle", "sous-limite"}
PORTEES = {"ia_generative", "toute_ia", "non_precisee"}
ORDRE_PORTEE = {"ia_generative": 0, "toute_ia": 1}  # non_precisee : hors comparaison
EXCEPTIONS = {"garantie_A", "titres", "actionnaires", "actionnaires_sous_condition", "autre"}
DECLENCHEURS = {str(n) for n in range(1, 8)}
GARANTIES = {"do", "epl", "fiduciaire"}


def lire_csv(chemin: Path) -> list[dict[str, str]]:
    """Lit un CSV UTF-8 et renvoie une liste de dictionnaires (une par ligne)."""
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _separer(valeur: str) -> list[str]:
    """Découpe une valeur multiple séparée par « ; » (vide -> liste vide)."""
    return [v.strip() for v in valeur.split(";") if v.strip()]


def est_specimen(ligne: dict[str, str]) -> bool:
    return ligne.get("type_instrument", "").startswith(PREFIXE_SPECIMEN)


def est_retiree(ligne: dict[str, str]) -> bool:
    """Retirée seulement si le statut COMMENCE par « retiré » (espaces initiaux ignorés).

    Un statut qui mentionne un dépôt jumeau retiré ne retire pas la clause elle-même.
    """
    return ligne.get("statut_marche", "").lstrip().startswith(PREFIXE_RETIRE)


def valider_corpus(lignes: list[dict[str, str]]) -> list[str]:
    """Contrôle le corpus selon la spécification 2.1. Renvoie les messages d'erreur."""
    if not lignes:
        return ["corpus vide"]
    erreurs: list[str] = []
    colonnes = list(lignes[0].keys())
    if colonnes != COLONNES_CORPUS:
        manquantes = [c for c in COLONNES_CORPUS if c not in colonnes]
        en_trop = [c for c in colonnes if c not in COLONNES_CORPUS]
        detail = f"manquantes {manquantes}, en trop {en_trop}"
        if not manquantes and not en_trop:
            detail = "ordre différent"
        erreurs.append(f"colonnes : {len(colonnes)} au lieu de {len(COLONNES_CORPUS)} ({detail})")
        return erreurs

    vus: set[str] = set()
    for numero, ligne in enumerate(lignes, start=2):  # ligne 1 = en-tête
        id_ = ligne["id"]
        nom = id_ if id_ else f"ligne {numero}"
        if not FORMAT_ID.match(id_):
            erreurs.append(f"{nom} : id au mauvais format (attendu AIX-000)")
        if id_ in vus:
            erreurs.append(f"{nom} : id en double")
        vus.add(id_)
        if ligne["branche"] not in BRANCHES:
            erreurs.append(f"{nom} : branche hors liste")
        if ligne["niveau_preuve"] not in NIVEAUX_PREUVE:
            erreurs.append(f"{nom} : niveau_preuve hors liste")
        if ligne["statut_verif"] not in STATUTS_VERIF:
            erreurs.append(f"{nom} : statut_verif hors liste")
        if not est_specimen(ligne) and ligne["type_instrument"] not in TYPES_INSTRUMENT:
            erreurs.append(f"{nom} : type_instrument hors liste")
    return erreurs


def clauses_classees(lignes: list[dict[str, str]]) -> list[str]:
    """Ids classés (spécification 3.1) : sans spécimens ni clauses retirées."""
    return [
        ligne["id"]
        for ligne in lignes
        if not est_specimen(ligne) and not est_retiree(ligne)
    ]


def valider_etiquettes(
    etiquettes: list[dict[str, str]],
    ids_classes: list[str],
    branches_par_id: dict[str, str],
) -> tuple[list[str], int]:
    """Contrôle l'étiquetage (spécification 2.2). Renvoie (erreurs, nb_remplies).

    Une ligne est « remplie » si `categorie` n'est pas vide. Les lignes vides
    ne sont contrôlées que pour la présence de leur id.
    """
    erreurs: list[str] = []
    if etiquettes and list(etiquettes[0].keys()) != COLONNES_ETIQUETTES:
        erreurs.append(f"en-tête : attendu {COLONNES_ETIQUETTES}")
        return erreurs, 0

    attendus = set(ids_classes)
    vus: set[str] = set()
    nb_remplies = 0
    for ligne in etiquettes:
        id_ = ligne["id"]
        if id_ in vus:
            erreurs.append(f"{id_} : id en double")
            continue
        vus.add(id_)
        if id_ not in attendus:
            erreurs.append(f"{id_} : id inconnu ou non classé")
            continue
        if not ligne["categorie"]:
            continue  # ligne pas encore remplie : acceptée
        nb_remplies += 1
        erreurs.extend(_valider_ligne_remplie(ligne, branches_par_id.get(id_, "")))

    for id_ in ids_classes:
        if id_ not in vus:
            erreurs.append(f"{id_} : clause classée sans ligne d'étiquetage")
    return erreurs, nb_remplies


def _valider_ligne_remplie(ligne: dict[str, str], branche: str) -> list[str]:
    id_ = ligne["id"]
    erreurs: list[str] = []
    if ligne["categorie"] not in CATEGORIES:
        erreurs.append(f"{id_} : categorie hors liste")
    litterale, potentielle = ligne["portee_litterale"], ligne["portee_potentielle"]
    if litterale not in PORTEES:
        erreurs.append(f"{id_} : portee_litterale hors liste")
    if potentielle not in PORTEES:
        erreurs.append(f"{id_} : portee_potentielle hors liste")
    if (
        litterale in ORDRE_PORTEE
        and potentielle in ORDRE_PORTEE
        and ORDRE_PORTEE[potentielle] < ORDRE_PORTEE[litterale]
    ):
        erreurs.append(f"{id_} : portée potentielle plus étroite que la littérale")

    exceptions = _separer(ligne["exceptions"])
    if any(e not in EXCEPTIONS for e in exceptions):
        erreurs.append(f"{id_} : exceptions hors liste")

    declencheurs = _separer(ligne["declencheurs"])
    if not declencheurs:
        erreurs.append(f"{id_} : declencheurs vide")
    if any(d not in DECLENCHEURS for d in declencheurs):
        erreurs.append(f"{id_} : declencheurs hors de 1 à 7")
    if len(declencheurs) != len(set(declencheurs)):
        erreurs.append(f"{id_} : declencheurs en double")

    garanties = _separer(ligne["garanties"])
    if any(g not in GARANTIES for g in garanties):
        erreurs.append(f"{id_} : garanties hors liste")
    if garanties and branche != "D&O":
        erreurs.append(f"{id_} : garanties renseignées pour une clause non D&O")
    return erreurs


def main() -> int:
    erreurs_total = 0

    lignes = lire_csv(CHEMIN_CORPUS)
    erreurs = valider_corpus(lignes)
    print(f"corpus.csv : {len(lignes)} lignes, {len(erreurs)} erreur(s)")
    for message in erreurs:
        print(f"  - {message}")
    erreurs_total += len(erreurs)

    if not CHEMIN_ETIQUETTES.exists():
        print("labels_manuels.csv absent")
    elif erreurs:
        print("labels_manuels.csv : non contrôlé (corpus invalide)")
    else:
        ids_classes = clauses_classees(lignes)
        branches = {ligne["id"]: ligne["branche"] for ligne in lignes}
        etiquettes = lire_csv(CHEMIN_ETIQUETTES)
        erreurs, remplies = valider_etiquettes(etiquettes, ids_classes, branches)
        print(f"labels_manuels.csv : {len(etiquettes)} lignes, {len(erreurs)} erreur(s)")
        for message in erreurs:
            print(f"  - {message}")
        print(f"Étiquetage : {remplies} / {len(ids_classes)} clauses remplies")
        erreurs_total += len(erreurs)

    return 1 if erreurs_total else 0


if __name__ == "__main__":
    sys.exit(main())

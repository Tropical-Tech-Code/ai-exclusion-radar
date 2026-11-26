"""Tests de src/groupes.py : table assureur -> groupe (spécification 6.2). Lecture seule, sans réseau."""

import csv
from pathlib import Path

import pytest

import groupes

CORPUS = Path(__file__).resolve().parent.parent / "data" / "processed" / "corpus.csv"


def test_standard_bodies():
    assert groupes.STANDARD_BODIES == ("ISO / Verisk", "AAIS")
    assert groupes.is_standard_body("ISO / Verisk") and groupes.is_standard_body("AAIS")
    assert not groupes.is_standard_body("Chubb")


def test_tous_les_assureurs_classes_ont_un_groupe():
    with open(CORPUS, newline="", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    for ligne in lignes:
        if ligne["type_instrument"].startswith("spécimen"):
            continue  # le spécimen n'est pas un assureur et n'est pas classé
        groupes.group_of(ligne["assureur"])


def test_groupes_fusionnes_et_exemple_de_la_specification():
    assert groupes.group_of("Liberty Insurance Corporation (Liberty Mutual)") == "Liberty Mutual"
    assert groupes.group_of("Tokio Marine America") == groupes.group_of(
        "Philadelphia Indemnity Insurance Company (Tokio Marine)") == "Tokio Marine"


def test_assureur_inconnu_leve_une_erreur():
    with pytest.raises(KeyError):
        groupes.group_of("Assureur inventé")

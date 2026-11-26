"""Table assureur -> groupe (spécification 6.2), écrite à la main et publiée dans le dépôt.

Une clé = la valeur exacte de la colonne `assureur` de corpus.csv.
Une valeur = le nom du groupe affiché dans la matrice.
Un nom inconnu lève une erreur : on n'invente jamais un groupe.
"""

from __future__ import annotations

# Organismes de normalisation : leurs lignes vont dans le bloc « Standard forms »,
# hors matrice et hors décompte du simulateur (spécification 6.1).
STANDARD_BODIES: tuple[str, ...] = ("ISO / Verisk", "AAIS")

GROUPES: dict[str, str] = {
    # Organismes de normalisation
    "ISO / Verisk": "ISO / Verisk",
    "AAIS": "AAIS",
    # Assureurs
    "Berkley Insurance Company (W. R. Berkley)": "W. R. Berkley",
    "Great American Insurance Group": "Great American",
    "Hamilton Select Insurance (Hamilton Insurance Group)": "Hamilton",
    "Philadelphia Indemnity Insurance Company (Tokio Marine)": "Tokio Marine",
    "The Cincinnati Insurance Company": "Cincinnati Insurance",
    "Frederick Mutual Insurance Company": "Frederick Mutual",
    "Liberty Insurance Corporation (Liberty Mutual)": "Liberty Mutual",
    "Allianz Global Risks US Insurance Company": "Allianz",
    "State Farm Fire and Casualty Company": "State Farm",
    "AmTrust Financial Services Group": "AmTrust",
    "Vantage Group": "Vantage",
    "TruStage (CUNA Mutual)": "TruStage",
    "Accelerant Holdings Group": "Accelerant",
    "Tokio Marine America": "Tokio Marine",
    "Utica National Insurance Group": "Utica National",
    "The Hartford": "The Hartford",
    "Zurich North America": "Zurich",
    "AIG (National Union Fire Insurance)": "AIG",
    "Chubb": "Chubb",
    "Berkshire Hathaway (filiales)": "Berkshire Hathaway",
    "Travelers (filiales)": "Travelers",
    "Crum & Forster (Fairfax Financial)": "Crum & Forster",
    "AXA XL": "AXA XL",
    "Intact Insurance Specialty Solutions (Intact Financial)": "Intact",
    "Selective Insurance Group": "Selective",
    "QBE": "QBE",
    "Beazley": "Beazley",
    # Spécimen (ni assureur, ni clause classée) : nécessaire pour la colonne `insurer` de site/corpus.csv
    "Spécimen DAC Beachcroft (LMA Wordings Forum)": "DAC Beachcroft (LMA Wordings Forum)",
}


def group_of(assureur: str) -> str:
    """Nom du groupe d'un assureur ; KeyError si l'assureur n'est pas dans la table."""
    try:
        return GROUPES[assureur]
    except KeyError:
        raise KeyError(f"assureur absent de la table des groupes : {assureur!r}") from None


def is_standard_body(groupe: str) -> bool:
    """Vrai si le groupe est un organisme de normalisation."""
    return groupe in STANDARD_BODIES

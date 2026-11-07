# ai-exclusion-radar

## Objectif

Pilote de portfolio en 5 jours (environ 6 h/jour) : « Radar des exclusions IA + Simulateur de trou de couverture ».

1. Corpus de 30 à 50 clauses d'exclusion IA publiques.
2. Classification de leur largeur (exclusion totale / sous-limite / couverture conditionnelle).
3. Carte « qui exclut quoi, sur quelle branche ».
4. Simulateur : profil d'usage IA → exclusions déclenchées → score de trou de couverture.
5. Page de présentation portfolio.

## Règles du projet

- Périmètre gelé ; toute nouvelle idée va en V2.
- Sources publiques uniquement ; pour chaque clause : source, URL, date, assureur, branche.
- Aucun wording propriétaire reproduit dans les livrables publics : extraits courts, métadonnées, reformulations.
- Toute information incertaine (date d'effet, statut d'un dépôt) est signalée, jamais devinée.

## Décisions

- 05/11/2026 : corpus = data/processed/corpus.csv (hors data/raw/ pour rester lisible ; données publiques, sans donnée personnelle). Jamais copié dans le Projet claude.ai : seuls le schéma, les effectifs et les agrégats y passent.
- 05/11/2026 : schéma de 18 colonnes : id, assureur, branche, sous_branche, numero_formulaire, intitule, type_instrument, statut_marche, source, url, date, type_date, juridiction, extrait_court, texte_reformule, niveau_preuve, statut_verif, note.
- 05/11/2026 : branches = RC G / D&O / E&O / Cyber ; umbrella, excess, BOP et produits rangés en RC G (précisés dans sous_branche) ; RC employeur et fiduciaire rangées en D&O.
- 05/11/2026 : type_date distingue édition, dépôt, décision, publication et date vue dans une base ; une édition n'est jamais présentée comme une date d'effet.
- 05/11/2026 : niveau_preuve : A = texte du formulaire accessible ; B = métadonnées SERFF via un agrégateur ; C = presse ou avocats ; D = source unique ou payante.
- 05/11/2026 : aucun texte ISO ni LMA reproduit dans les livrables ni dans les notes ; reformulations uniquement ; extrait_court réservé aux formulations d'assureurs, onze mots au plus, une source par extrait.
- 05/11/2026 : taxonomie.md dans docs/ (source de vérité).
- 06/11/2026 : nom du projet = ai-exclusion-radar (dossier et dépôt GitHub).

## Avancement

Jour 1/5 (05/11/2026), environ 15 % du pilote.

- Fait : sources publiques classées par rendement et effort ; schéma du corpus ; corpus.csv de 43 lignes (RC G 32, D&O 4, E&O 3, Cyber 3, non précisée 1 ; preuve A 6, B 25, C 9, D 3) ; liste des trous.
- Toutes les lignes sont en statut_verif = « à vérifier » : aucune n'a encore été contrôlée à la source primaire.
- Trous connus :
  - sous-limites (2) et couverture conditionnelle (2) sous-représentées par rapport aux exclusions totales ;
  - E&O et D&O minces ;
  - Europe, France et Lloyd's absents (pas de modèle LMA d'exclusion IA) ;
  - aucune date d'effet sur police ;
  - marché non admis absent.
- Contradictions à lever :
  - Berkley PC 51380 : RC employeur selon le texte, E&O selon la presse ;
  - Zurich, Selective et Intact : comptés comme excluants par le tracker, mais non-adoption ou rejet au Michigan ;
  - doublons de groupe possibles (Liberty, AIG).
- V2 : produits de couverture affirmative ; collecte SERFF exhaustive des 50 États ; jurisprudence ; marché non admis.

## Reprise

1. Vider extrait_court de la ligne AIX-001 de corpus.csv (définition ISO, contraire aux Décisions).
2. Vérifier les 6 lignes A à la source primaire (CG 40 47, CG 40 48, CG 35 08, PC 51380, UMS 20 05, spécimen DAC Beachcroft), puis une dizaine de lignes B dans SERFF (recherche par numéro de suivi sur serff-sfa.naic.org) ; passer statut_verif à « vérifié » ligne par ligne.
3. Lever les contradictions listées dans Avancement.
4. Écrire docs/taxonomie.md (exclusion totale / sous-limite / couverture conditionnelle, avec critères de décision), puis lancer la classification du jour 2.

## Points ouverts

- Cadrage de METHODE.md section 3 à faire avec Opus (question, public, livrable, agents, maquette).
- Décider si data/processed/corpus.csv est versionné.

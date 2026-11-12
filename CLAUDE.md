# ai-exclusion-radar

## Objectif

Pilote de portfolio « Radar des exclusions IA + simulateur de trou de couverture », environ 6 h par jour de travail, sans date de fin fixe :
1. corpus de 30 à 50 clauses d'exclusion IA publiques ;
2. classification de leur largeur (exclusion totale / sous-limite / couverture conditionnelle) ;
3. matrice « qui exclut quoi, sur quelle branche » ;
4. simulateur : profil d'usage de l'IA → clauses déclenchées → constat par branche (n assureurs sur N) ;
5. page de présentation publique.

## Règles du projet

- Périmètre gelé ; toute nouvelle idée va en V2.
- Sources publiques uniquement ; pour chaque clause : source, URL, date, assureur, branche.
- Aucun wording propriétaire reproduit dans les livrables publics : extraits courts, métadonnées, reformulations ; aucun texte ISO ni LMA, même dans les notes.
- Toute information incertaine (date d'effet, statut d'un dépôt) est signalée, jamais devinée.
- Livrables publics en anglais ; notes de travail en français.

## Décisions

- 05/11/2026 : corpus = data/processed/corpus.csv (hors data/raw/ pour rester lisible ; données publiques, sans donnée personnelle). Jamais copié dans le Projet claude.ai : seuls le schéma, les effectifs et les agrégats y passent.
- 05/11/2026 : schéma de 18 colonnes : id, assureur, branche, sous_branche, numero_formulaire, intitule, type_instrument, statut_marche, source, url, date, type_date, juridiction, extrait_court, texte_reformule, niveau_preuve, statut_verif, note.
- 05/11/2026 : branches = RC G / D&O / E&O / Cyber ; umbrella, excess, BOP et produits rangés en RC G (précisés dans sous_branche) ; EPL et fiduciaire rangées en D&O.
- 05/11/2026 : type_date distingue édition, dépôt, décision, publication et date vue dans une base ; une édition n'est jamais présentée comme une date d'effet.
- 05/11/2026 : niveau_preuve : A = texte du formulaire lu ; B = métadonnées SERFF via un agrégateur ; C = presse ou avocats ; D = source unique ou payante.
- 05/11/2026 : extrait_court réservé aux formulations d'assureurs, onze mots au plus, une source par extrait ; jamais de texte ISO.
- 05/11/2026 : taxonomie.md dans docs/ (source de vérité).
- 06/11/2026 : nom du projet = ai-exclusion-radar (dossier et dépôt GitHub).
- 10/11/2026 : durée allongée (6 h par jour de travail, sans date de fin fixe) ; périmètre inchangé.
- 10/11/2026 : question : « Pour une entreprise qui utilise l'IA, quelles garanties de RC générale, D&O, E&O et cyber les assureurs américains retirent-ils déjà, et sur quelles branches le trou est-il le plus large ? » (provisoire). Résultat attendu : la RC générale et l'umbrella concentrent les exclusions (formulaires ISO) ; en D&O domine une exclusion très large (Berkley) ; en cyber, l'IA est plutôt plafonnée qu'exclue. Limite : corpus dominé par la RC G par construction.
- 10/11/2026 : public = recruteurs et managers d'assureurs et de réassureurs (souscription, wording, produit, innovation) ; 2 à 3 minutes ; ordinateur surtout, téléphone via LinkedIn. Parcours : accroche et chiffres clés → modèles ISO → matrice → simulateur → méthode et limites → liens.
- 10/11/2026 : simulateur à 5 profils prêts à l'emploi : chatbot service client ; marketing généré par IA ; IA intégrée à un produit ; décisions automatisées (recrutement, crédit) ; stratégie IA communiquée aux investisseurs.
- 10/11/2026 : livrable = page statique (HTML + JavaScript lisant un JSON produit par le pipeline), publiée par GitHub Pages depuis site/ via GitHub Actions ; docs/ réservé aux notes ; dépôt public nécessaire (procédure CADRE.md section 7).
- 10/11/2026 : « carte » = matrice assureurs × branches ; carte géographique en V2.
- 10/11/2026 : agents : un seul appel LLM par clause, boucle Python simple, sans framework ; sortie JSON imposée : categorie, portee (IA générative / toute IA), declencheurs, justification + confiance ; température 0, réponses brutes dans data/interim/ ; tout le reste en code déterministe. Vérification à la source avant la classification.
- 10/11/2026 : déclencheurs (liste fermée) : 1 contenus générés ; 2 agent conversationnel ; 3 IA intégrée à un produit ou service vendu ; 4 décisions automatisées ou aide à la décision ; 5 gouvernance et déclarations sur l'IA ; 6 non-respect de lois sur l'IA ; 7 défaut de détection de contenus IA de tiers.
- 10/11/2026 : sources : crédit Vorp Labs (CC BY 4.0) ; Risklytics et FilingFocus utilisés comme pistes, sans republier leurs tableaux ; formulaires ISO résumés, jamais republiés ; téléchargements par moi dans data/raw/ ; vérification à l'œil par moi, report par Claude Code ; date de gel du corpus affichée.
- 10/11/2026 : fonctionnalités indispensables : corpus publiable ; classification + mesure d'accord ; matrice ; simulateur ; page ; dépôt public avec README anglais. Souhaitables : profil sur mesure, filtres, détail d'une clause au clic, double lecture entreprise / assureur.
- 10/11/2026 : la page nomme l'assureur et le formulaire (« Berkley – PC 51380 »).
- 11/11/2026 : relecture critique externe de la maquette (Max), corrections adoptées :
  - titre « What AI could your liability insurance stop covering? », sous-titre « filed to remove AI-related cover » ;
  - score sur 100 supprimé, remplacé par un constat par branche (« Of N: x would exclude it… ») avec effectif et mention « small sample » sous 3 ;
  - formulaires ISO présentés à part, hors matrice ; adoption signalée chez l'assureur ;
  - portée (GenAI / All AI), sous-branche et niveau de preuve (D hachuré) affichés dans chaque case ;
  - sous-limite présentée comme garantie plafonnée (style distinct) ; statut « Not adopted » ;
  - note sur D&O et Cyber : grands comptes souvent hors dépôts, case vide peu informative ;
  - validation : étiquetage manuel des 43 clauses, kappa, matrice de confusion, 3 passages pour la stabilité ;
  - section « What this page does not show » ; contraste corrigé ; DOM construit avec textContent.
- 11/11/2026 : AIX-043 (spécimen DAC Beachcroft) gardé dans le CSV comme « spécimen, reprend PC 51380 », exclu de la matrice et de la classification, cité comme signe de diffusion à Londres.

## Avancement

État au 12/11/2026, environ 27 % du pilote.
- Dépôt créé, privé, premier commit signé et poussé.
- Corpus : 43 lignes (RC G 32, D&O 4, E&O 3, Cyber 3, non précisée 1).
- Cadrage : points 1 à 7 faits ; maquette v2 dans docs/maquette.html ; restent la spécification, la durée et le découpage (point 8), la publication (point 9).
- Vérifié à la source le 11/11 et reporté dans corpus.csv : AIX-001, 002, 003 (formulaires ISO), 010 (Berkley), 012 et 013 (Great American), 043 (spécimen).
- Constats : PC 51380 modifie PC 51000 DO, EPL et FLI (pas d'E&O) ; UMS 20 05 (Specialty Umbrella) exclut toute responsabilité liée à l'IA générative, UMU 20 45 (Commercial Umbrella) seulement dommages corporels, matériels et atteintes personnelles ou publicitaires.
- V2 : couverture affirmative ; carte géographique ; collecte SERFF des 50 États et adoption par État ; frise chronologique des dépôts ; usage par l'assuré ou par un tiers ; colonnes supplémentaires (EPL, produits, média) ; jurisprudence ; marché non admis, Londres, Europe ; plus de 50 clauses.

## Reprise

1. Écrire docs/specification.md dans claude.ai : écrans, format JSON, règles du simulateur, formule du constat par branche.
2. Cadrage, points 8 (durée et découpage) et 9 (publication).
3. Vérifier une dizaine de lignes B dans SERFF, dont AIX-011 (Connecticut, doublon possible de AIX-010).
4. Écrire docs/taxonomie.md, étiqueter les 43 clauses à la main, puis lancer la classification.

## Points ouverts

- Max second annotateur des 43 clauses : à demander (non bloquant).
- Contradictions : Zurich, Selective, Intact (comptés comme excluants, mais non-adoption ou rejet au Michigan) ; doublons de groupe possibles (Liberty, AIG).
- Clé API Anthropic à créer avant la classification (seulement dans .env).
- Décider si data/processed/corpus.csv est versionné (après nettoyage et passage des colonnes en anglais).

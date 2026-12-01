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
- 10/11/2026 (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : agents : un seul appel LLM par clause, boucle Python simple, sans framework ; sortie JSON imposée : categorie, portee (IA générative / toute IA), declencheurs, justification + confiance ; température 0, réponses brutes dans data/interim/ ; tout le reste en code déterministe. Vérification à la source avant la classification.
- 10/11/2026 : déclencheurs (liste fermée) : 1 contenus générés ; 2 agent conversationnel ; 3 IA intégrée à un produit ou service vendu ; 4 décisions automatisées ou aide à la décision ; 5 gouvernance et déclarations sur l'IA ; 6 non-respect de lois sur l'IA ; 7 défaut de détection de contenus IA de tiers.
- 10/11/2026 : sources : crédit Vorp Labs (CC BY 4.0) ; Risklytics et FilingFocus utilisés comme pistes, sans republier leurs tableaux ; formulaires ISO résumés, jamais republiés ; téléchargements par moi dans data/raw/ ; vérification à l'œil par moi, report par Claude Code ; date de gel du corpus affichée.
- 10/11/2026 : fonctionnalités indispensables : corpus publiable ; classification par LLM, sans mesure d'accord ; matrice ; simulateur ; page ; dépôt public avec README anglais. Souhaitables : profil sur mesure, filtres, détail d'une clause au clic, double lecture entreprise / assureur.
- 10/11/2026 : la page nomme l'assureur et le formulaire (« Berkley – PC 51380 »).
- 11/11/2026 : relecture critique de la maquette par un autre assistant IA (Max), corrections adoptées :
  - titre « What AI could your liability insurance stop covering? », sous-titre « filed to remove AI-related cover » ;
  - score sur 100 supprimé, remplacé par un constat par branche (« Of N: x would exclude it… ») avec effectif et mention « small sample » sous 3 ;
  - formulaires ISO présentés à part, hors matrice ; adoption signalée chez l'assureur ;
  - portée (GenAI / All AI), sous-branche et niveau de preuve (D hachuré) affichés dans chaque case ;
  - sous-limite présentée comme garantie plafonnée (style distinct) ; statut « Not adopted » ;
  - note sur D&O et Cyber : grands comptes souvent hors dépôts, case vide peu informative ;
  - validation (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : étiquetage manuel des 43 clauses, kappa, matrice de confusion, 3 passages pour la stabilité ;
  - section « What this page does not show » ; contraste corrigé ; DOM construit avec textContent.
- 11/11/2026 : AIX-043 (spécimen DAC Beachcroft) gardé dans le CSV comme « spécimen, reprend PC 51380 », exclu de la matrice et de la classification, cité comme signe de diffusion à Londres.
- 12/11/2026 : spécification v0.2 dans docs/specification.md, seule source qui fait foi pour le développement.
- 12/11/2026 (REMPLACÉE le 26/11/2026, voir plus bas) : la page affiche l'étiquette manuelle de chaque clause ; la classification du LLM est présentée comme un résultat évalué (accord avec intervalle de Wilson, kappa, matrice de confusion, portée, Jaccard des déclencheurs, stabilité sur 3 passages).
- 12/11/2026 : colonne summary_en ajoutée en 19e position du corpus, rédigée avec claude.ai et relue par moi ; seul texte descriptif publié.
- 12/11/2026 : clauses de niveau D gardées dans la matrice (hachurées) et dans le constat par branche.
- 16/11/2026 (étapes C et F et règle d'étiquetage manuel REMPLACÉES le 26/11/2026, voir plus bas) : découpage, environ 18 h : A lignes B dans SERFF et contradictions (2 h) ; B docs/taxonomie.md (1 h) ; C étiquetage manuel et résumés anglais (3 h) ; D projet uv, check_corpus.py, premiers tests (1,5 h) ; E classify.py, tests sans réseau, 3 passages (2 h) ; F evaluate.py (1 h) ; G build_site_data.py, table des groupes, test anti-fuite (2 h) ; H site/index.html (2 h) ; I publication et contrôle final (2,5 h). Règle : l'étiquetage manuel (C) précède la classification (E).
- 16/11/2026 (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : dépendances : livrable aucune ; pipeline bibliothèque standard ; agents anthropic ; dev pytest. anthropic non utilisé dans le pilote ; décision de le retirer ou non à l'étape I.
- 16/11/2026 (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : publication selon CADRE.md section 7 ; data/processed/ versionné (corpus, étiquettes, classification, évaluation) ; data/raw/ et data/interim/ non versionnés ; test anti-fuite étendu à data/processed/ ; colonne note relue avant le passage en public.
- 17/11/2026 : étape A réduite aux lignes qui changent un résultat (AIX-019, AIX-011) ; les autres lignes B restent « à vérifier » et sont affichées avec leur niveau de preuve.
- 17/11/2026 : AIX-011 fusionnée dans AIX-010 ; variantes Berkley PC 51381 et PC 51382 ajoutées (AIX-044, AIX-045).
- 17/11/2026 : taxonomie v0.3 (docs/taxonomie.md) : exceptions enregistrées à part et appliquées par le simulateur, « conditionnelle » rare = convention de classement ; portée littérale et potentielle, lecture stricte par défaut, « may also apply » compté à part ; définition ISO : portée potentielle « toute IA » ; clause générique : déclencheurs 1 à 7 en D&O, E&O, Cyber, 1-2-3-4-7 en RC G ; type d'IA par profil avec sélecteur ; pertinence à trois niveaux ; EPL via le champ garanties, matrice à quatre colonnes.
- 17/11/2026 (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : spécification v0.4 : six champs d'étiquetage, sept résultats possibles dans le simulateur, onze tests.
- 18/11/2026 (REMPLACÉE le 26/11 par l'option express (spécification v0.6)) : plan initial maintenu (étapes C à I, sélecteur compris).
- 18/11/2026 : « Max » est un autre assistant IA : jamais présenté comme expert ni comme humain ; une IA ne peut ni étiqueter la référence ni servir de second annotateur ; la table de pertinence n'est dite « relue » qu'après relecture par un humain du métier.
- 18/11/2026 : Python 3.11 conservé ; requires-python >=3.11.
- 26/11/2026 : pas d'étiquetage ni de relecture humaine dans le pilote ; la page affiche la classification du LLM, avec la mention « AI-classified (<modèle>, single pass) following a published rulebook; not reviewed by a human » ; aucun taux d'accord ni kappa ; vérification humaine en V2. Remplace les décisions du 12/11 et du 16/11 sur l'étiquette manuelle.
- 26/11/2026 : option express (spécification v0.6) : classification par Claude Code en session, un passage, sans API ni clé ni stabilité ; sortie data/processed/classification.csv ; contrôles = schéma + cohérence avec les cas de référence (jamais présentée comme exactitude). Classification par API (3 passages, stabilité) en V2. Étape F supprimée.
- 26/11/2026 : summary_en traduite par Claude Code, signalée « machine-translated ».
- 26/11/2026 : test anti-fuite par liste blanche de colonnes et de clés + longueurs maximales (spécification, test 2) ; plus de liste noire.
- 26/11/2026 : étape E faite. 42 clauses classées par Claude Code (modèle : Claude Sonnet 5.5, claude-sonnet-5-5, d'après le contexte de session ; /status à confirmer), un passage, le 26/11/2026. Taxonomie v0.5 : clauses non adoptées classées, statut issu des données prioritaire à l'affichage.
- 26/11/2026 : commit de l'étape E : ef32afb (poussé par moi).
- 26/11/2026 : découpage de G (décidé dans claude.ai) : G1 = summary_en, src/groupes.py, src/simulateur.py et tests 4, 5, 6, 7 ; G2 = src/build_site_data.py (site/data.json section 9, site/corpus.csv section 10, par liste blanche) et tests 2 et 8 ; le script G2 est lancé par moi, car il écrit des fichiers.
- 26/11/2026 : corpus gelé au 17/11/2026 (contenu des clauses) ; summary_en ajouté le 26/11, sans changement de contenu ; la page affiche 2026-11-17.
- 26/11/2026 : simplification (étape H) : les constats du simulateur sont calculés en Python et publiés dans data.json (clé « findings » : par profil, type d'IA proposé et branche) ; la page les affiche sans recalcul ; le test 11 (concordance Python / JavaScript) est supprimé. (Le choix de la clause la plus large par case, laissé à JavaScript ce jour-là, est repris en Python le 01/12 : voir ci-dessous.)
- 01/12/2026 : la matrice aussi est calculée en Python : `widest_clause` (test 4) alimente la clé « matrix » de data.json (assureur × branche : clause retenue, « more », champs de 6.3) ; la page affiche sans recalcul, aucune règle métier en JavaScript ; test 12 : aucun `sort(`. Spécification sections 9, 11 et 12 mises à jour ; tests 2 et 8 étendus.
- 01/12/2026 : modèle de l'étape E confirmé par /status (claude-sonnet-5-5) ; CLASSIFICATION_MODEL = « Claude Sonnet 5.5 (claude-sonnet-5-5) ».
- 01/12/2026 : relecture de la page : (a) anglais partout : tables de traduction dans build_site_data.py pour sub_line, mentions de formulaire, instrument_type, market_status, date_type, verification_status ; valeur inconnue refusée (test) ; title, source, jurisdiction et date restent en français, à traiter ; (b) sous-titre, texte « Not representative » et styles de catégories (Exclusion le plus marqué, Not adopted discret, contrastes ≥ 4,5:1 vérifiés) ; (c) matrice : case en 3 lignes, colonnes à largeur minimale, aucun mot coupé ; (d) barre de liens, Standard forms et Method en `<details>` fermés ; (e) légende de preuve A à D dans la page, une seule constante ; (f) formulaires standard : « wording may reach all AI » ; (g) clause à garantie A seule : note « Side A carve-back only (not relevant to the company) » calculée en Python (clé `note`). Spécification sections 6.3, 7.4, 9, 10, 11, 12 mises à jour.
- 01/12/2026 (étape I-1) : préparation de la publication, rien de public : `anthropic` n'a jamais été déclaré dans pyproject.toml ni uv.lock, donc rien à retirer (à déclarer en V2 avec l'API, groupe `agents`) ; LICENSE (MIT) et LICENSE-DATA.md (CC BY 4.0, crédit Vorp Labs) ; README.md anglais ; lien du dépôt dans le pied de page (github.com ajouté à la liste blanche du test 12) ; .github/workflows/pages.yml (jobs build et deploy, site/ seul, actions checkout v6, configure-pages v5, upload-pages-artifact v4, deploy-pages v4, concurrency « pages » sans annulation, permissions contents: read en général, pages: write et id-token: write sur le job deploy) ; git grep : aucun chemin absolu, nom de session ni e-mail dans les fichiers suivis (contrôle du 01/12/2026). V2 : épingler les actions par SHA. Pas de gh ni d'appel à GitHub depuis Claude Code (CADRE.md, section 4).
- 01/12/2026 : traduction étendue à jurisdiction (table stricte), title (titre officiel anglais conservé) et source (noms propres conservés, mentions françaises traduites) ; date au format ISO vérifié (AAAA-MM-JJ, ou AAAA-MM / AAAA si connue seulement au mois ou à l'année) ; test : valeurs publiées en ASCII, avec cinq exceptions explicites (titres officiels à tiret « – »). Formule unique « may reach all AI » (matrice, Standard forms, légende). Numéro de test « 8bis » conservé.
- 01/12/2026 : matrice et table de pertinence : les 4 colonnes tiennent sans défilement dès 800 px de large (largeurs minimales réduites, vérifiées par calcul dans le test 12 ; à confirmer dans un navigateur) ; mention du modèle reformulée « AI-classified by Claude Sonnet 5.5 (claude-sonnet-5-5), single pass, following a published rulebook; not reviewed by a human. » ; Method, Classification : une seule phrase sans redite. Spécification section 11 mise à jour.
- 01/12/2026 : liens externes de la page validés : vorplabs.com (crédit Vorp Labs) et creativecommons.org (licence CC BY 4.0), par liste blanche explicite de domaines dans le test 12 ; lien du dépôt : TODO jusqu'à l'étape I.
- 01/12/2026 : publication faite (étape I) : dépôt public, GitHub Pages, archive Software Heritage (identifiant swh:1:snp:ca80fd07330bbed174c39225901cbb2a21e72563, reporté dans le README).
- 26/11/2026 : phrase du constat sans résultat net (spécification 7.4, point 5) : « Of N: no clause clearly applies. » ; la ligne « + m more may also apply (ambiguous wording) » est inchangée. À reporter dans la spécification (7.4) au commit de G2.
- 26/11/2026 : choix de G1 validés : build_clause dans src/simulateur.py (conversion corpus + classification vers les codes anglais de data.json) ; line_finding écarte les clauses non adoptées et les organismes de normalisation ; « small sample » seulement pour N = 1 ou 2 ; Philadelphia Indemnity et Tokio Marine America fusionnés dans le groupe « Tokio Marine » (src/groupes.py).
- 26/11/2026 : AIX-033 (Chubb), branche « non précisée » : déclencheurs 1;2;3;4;7 conservés ; hors matrice et hors simulateur (spécification 6.1). AIX-041 : liste de déclencheurs vide. Test 9 accepte une liste vide.

## Avancement

Pilote terminé et publié le 01/12/2026 (100 %). Étapes faites : cadrage, A, B, D, 0, E, G1, G2, H, I. Étapes C (étiquetage humain) et F (stabilité) reportées en V2.
Historique : état au 26/11/2026 : spécification v0.6 (express) et taxonomie v0.5 en place ; étape E faite (data/processed/classification.csv, 42 clauses ; tests 9 et 10 dans tests/test_classification.py, 51 tests verts). G1 faite : summary_en rempli pour les 44 lignes (machine-translated, niveaux C et D « reportedly »), src/groupes.py, src/simulateur.py, tests 4, 5, 6, 7 (96 tests verts, 1 ignoré). G2 écrite : src/build_site_data.py (build(), to_json(), rows_to_csv(), main()), REFERENCE_CASES dans src/simulateur.py, tests 2 et 8 dans tests/test_build_site_data.py (113 tests verts, 1 ignoré) ; site/ pas encore produit (script à lancer par moi). H écrite : clé « findings » dans data.json (spécification 9 et 12 mises à jour), site/index.html, test 12 (tests/test_index_html.py) ; 124 tests verts, 1 ignoré ; la page n'a pas encore été essayée dans un navigateur. Au 01/12/2026 : clé « matrix » ajoutée (calcul en Python), page sans `sort(`, modèle fixé ; relecture de la page appliquée (traductions anglaises, mise en page, <details>, note Side A), puis traductions de jurisdiction, title et source (01/12), 138 tests verts, 1 ignoré ; G2 et H non commitées. (Le reste à faire de l'époque est fait : script relancé, page essayée, publication.)
Acquis au 16/11/2026 (environ 32 % du pilote à l'époque) :
- Cadrage terminé (points 1 à 9) ; maquette v2 dans docs/maquette.html ; spécification dans docs/specification.md.
- Dépôt privé ; corpus versionné : 44 lignes, 19 colonnes (summary_en vide), 10 vérifiées à la source (AIX-001, 002, 003, 010, 012, 013, 019, 043, 044, 045).
- Constats : PC 51380 modifie PC 51000 DO, EPL et FLI (pas d'E&O) ; UMS 20 05 (Specialty Umbrella) exclut toute responsabilité liée à l'IA générative, UMU 20 45 (Commercial Umbrella) seulement dommages corporels, matériels et atteintes personnelles ou publicitaires.
- V2 : couverture affirmative ; carte géographique ; collecte SERFF des 50 États et adoption par État ; frise chronologique des dépôts ; usage par l'assuré ou par un tiers ; colonnes supplémentaires (EPL, produits, média) ; jurisprudence ; marché non admis, Londres, Europe ; plus de 50 clauses.
- Constat du 17/11 : un même modèle d'exclusion IA circule (Berkley 06-24, Cincinnati 05-25, présentation LMA 04-26) ; Berkley le décline en trois largeurs (absolue, exception garantie A, exception titres et actionnaires).

## Reprise

Rien en cours. Prochaines pistes : liste V2. Points de maintenance : alertes Dependabot (trier sans jamais les rejeter sans discussion, CADRE.md 7.5) ; pour toute modification des données, relancer uv run python src/build_site_data.py puis uv run pytest, et pousser (la page se redéploie seule).

## Points ouverts

- Relecture humaine (courtier ou souscripteur) de la table de pertinence.
- Clé API Anthropic, choix du modèle et coût : déplacés en V2 (coût estimé environ 2,40 $ avec Sonnet 5.5).
- Test anti-fuite : liste noire supprimée, remplacée par liste blanche et longueurs maximales (spécification, test 2).
- Avant le passage en public : relire les colonnes `texte_reformule` et `note` de data/processed/corpus.csv (notes de travail en français, couvertes par LICENSE-DATA.md) ; envisager de ne versionner que les colonnes publiables.
- V2 : vérifier à la source AIX-021 et AIX-023 (reprise éventuelle de la définition ISO).
- V2 : liens des formulaires ISO vers SERFF ou le registre Vorp Labs plutôt que vers des copies PDF de tiers.
- V2 : épinglage des actions GitHub par SHA.
- V2 : colonne Cyber de la table de pertinence rognée à l'impression.

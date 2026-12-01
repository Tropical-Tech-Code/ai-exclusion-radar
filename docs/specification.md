# Spécification — ai-exclusion-radar

Version 0.6 du 26/11/2026 (option express : classification par Claude Code, un passage, sans API). Ce document seul fait foi pour le développement (`METHODE.md`, section 3). Les critères de classement sont dans `docs/taxonomie.md` (v0.5) ; la maquette `docs/maquette.html` illustre la page. En cas d'écart, la spécification l'emporte sur la maquette, et la taxonomie sur la spécification pour tout ce qui touche au classement. Les décisions de cadrage sont dans `CLAUDE.md`.

## 1. Vue d'ensemble

Chaîne en trois étapes, toutes lancées en local, dans cet ordre :

| Étape | Outil | Entrée | Sortie |
|---|---|---|---|
| 1. Contrôle du corpus | `src/check_corpus.py` | `data/processed/corpus.csv` | rapport à l'écran (aucun fichier) |
| 2. Classification | Claude Code, dans une session (pas de script) | `docs/taxonomie.md`, `corpus.csv` | `data/processed/classification.csv` |
| 3. Données de la page | `src/build_site_data.py` | `corpus.csv`, `classification.csv`, `src/simulateur.py` (tables fixes) | `site/data.json`, `site/corpus.csv` |

La page `site/index.html` lit seulement `site/data.json`. Aucun appel au LLM pendant la visite. GitHub Actions publie le dossier `site/` seul.

Seule l'étape 2 fait intervenir un LLM, et sans API ni clé. Les étapes 1 et 3 sont déterministes et testées. La classification reproductible par API (script, trois passages, température 0, mesure de stabilité) est prévue en V2.

## 2. Données d'entrée

### 2.1 `corpus.csv` (interne, français)

19 colonnes : les 18 définies dans `CLAUDE.md`, plus `summary_en` (traduction anglaise de `texte_reformule`, faite par Claude Code, sans citer le wording ; seul texte descriptif publié ; la méthode la signale « machine-translated »).

Valeurs autorisées (contrôlées à l'étape 1) :

- `branche` : `RC G`, `D&O`, `E&O`, `Cyber`, `non précisée`
- `niveau_preuve` : `A`, `B`, `C`, `D`
- `statut_verif` : `à vérifier`, `vérifié`
- `type_instrument` : `exclusion`, `exclusion (adoption ISO)`, `exclusion ciblée (événement systémique)`, `sous-limite`, ou une valeur commençant par `spécimen`
- `id` : unique, au format `AIX-000`

### 2.2 Étiquetage humain : reporté en V2

Décision du 26/11/2026 : le pilote ne comporte ni étiquetage manuel ni relecture humaine des classifications. Les valeurs affichées sont celles du LLM (section 5). Le schéma prévu pour un étiquetage humain (`labels_manuels.csv` : `id`, `categorie`, `portee_litterale`, `portee_potentielle`, `exceptions`, `declencheurs`, `garanties`, `commentaire`) est conservé pour la V2, ainsi que sa validation dans `src/check_corpus.py`, qui reste inactive tant que le fichier est absent.

Le champ `garanties` (codes `do`, `epl`, `fiduciaire`, clauses D&O seulement) n'est plus saisi à la main : il est demandé au LLM (section 3.2).

## 3. Classification (étape 2)

### 3.1 Clauses classées

Toutes les lignes sauf :
- `type_instrument` commençant par `spécimen` ;
- `statut_marche` commençant par `retiré` (espaces initiaux ignorés). Une clause dont le statut mentionne seulement un dépôt jumeau retiré reste classée (cas de AIX-010).

Avec le corpus du 17/11/2026 : 42 clauses classées (44 lignes, moins le spécimen AIX-043 et la clause retirée AIX-018).

### 3.2 Procédure (option express)

- Classement fait par Claude Code dans une session, en **un seul passage**, par lots d'environ 10 clauses, chaque lot montré avant le suivant.
- Claude Code lit `docs/taxonomie.md` en entier, puis `corpus.csv`. Pour classer, il ne s'appuie que sur `intitule`, `type_instrument`, `branche`, `sous_branche`, `texte_reformule`. Jamais `extrait_court` ni `note`.
- Règles appliquées : sections 2 à 5 et 7 de la taxonomie ; les cas de référence (section 7) servent d'exemples.
- `garanties` : rempli seulement pour une clause dont la branche est `D&O`, d'après sa sous-branche ; vide sinon.
- Écriture du fichier par l'outil d'édition (Write/Edit), jamais par un script ni une redirection. Aucun appel API, aucune clé.
- Le modèle utilisé (relevé par `/status`) et la date de classement sont notés dans `CLAUDE.md` et repris dans `data.json` (section 9).
- Valeur invalide (hors liste, déclencheur hors 1 à 7, portée potentielle plus étroite que la littérale, `garanties` rempli pour une clause non D&O) : le test de la section 12 échoue, la ligne est corrigée par Claude Code. Jamais de valeur complétée par le code de `build_site_data.py`.

### 3.3 `classification.csv`

Une ligne par clause classée : `id`, `categorie`, `portee_litterale`, `portee_potentielle`, `exceptions`, `declencheurs`, `garanties`, `justification`, `confiance`, `commentaire`.

- Listes (`exceptions`, `declencheurs`, `garanties`) séparées par `;`, vides si aucune valeur (ex. `1;2;7`).
- `justification` : une phrase **en anglais**, sans citer le wording (le fichier est versionné, donc public).
- `confiance` : `haute`, `moyenne` ou `basse`.
- `commentaire` : français, incertitudes et niveau de source C ou D ; aucun extrait de wording.

## 4. Contrôles (à la place de l'évaluation)

Sans référence humaine ni passages multiples, il n'y a ni taux d'accord, ni kappa, ni mesure de stabilité. Deux contrôles seulement :

- **schéma** : valeurs dans les listes fermées, 42 lignes, identifiants présents dans le corpus, spécimen et clause retirée absents, cohérence des portées, `garanties` réservé au D&O (section 12, test 9) ;
- **cohérence avec les règles** : les clauses des cas de référence (taxonomie, section 7) portent les valeurs du tableau (section 12, test 10). La page le présente comme un contrôle de cohérence avec le règlement publié, **jamais comme une mesure d'exactitude** : ces cas figurent dans la consigne.

## 5. Valeur affichée sur la page

**La page affiche la classification du LLM**, présentée comme telle :
- mention permanente près de la matrice et du simulateur : « AI-classified (<modèle>, single pass) following a published rulebook (docs/taxonomie.md); not reviewed by a human » ;
- la méthode décrit la procédure (section 3.2), les deux contrôles (section 4) et renvoie à la taxonomie.

La vérification humaine des classifications (étiquetage indépendant ou relecture) est une amélioration prévue en V2.

## 6. Règles de la matrice

### 6.1 Lignes retenues

- **Bloc « Standard forms »**, au-dessus de la matrice : lignes dont `assureur` est un organisme de normalisation (`ISO / Verisk`, `AAIS`).
- **Matrice** : toutes les autres clauses classées, plus les lignes dont `statut_marche` contient `non adopté` (affichées « Not adopted »).
- Exclues partout : spécimens, clauses retirées.
- La branche `non précisée` n'a pas de colonne ; le nombre de ses clauses est donné en note.

### 6.2 Assureurs

Un assureur = la valeur de `assureur`, ramenée au nom du groupe par une table écrite à la main dans `src/groupes.py` (ex. « Liberty Insurance Corporation (Liberty Mutual) » → « Liberty Mutual »). La table est publiée dans le dépôt.

### 6.3 Contenu d'une case (assureur × branche)

Quand l'assureur a plusieurs clauses sur la branche, la case montre **la plus large**, selon cet ordre :

1. catégorie : exclusion > conditionnelle > sous-limite > non adopté ;
2. à égalité, moins d'exceptions d'abord (aucune > une > plusieurs) ;
3. à égalité, portée littérale : toute IA > IA générative > non précisée ;
4. à égalité, niveau de preuve le plus fort (A > B > C > D) ;
5. à égalité, `id` le plus petit.

La case tient en **trois lignes** (décision du 01/12/2026) : (1) catégorie et lettre de preuve ; (2) portée littérale, suivie de « (may reach all AI) » si la portée potentielle est plus large, puis de « · carve-backs » si la clause a des exceptions ; (3) en petit, sur une seule ligne : numéro de formulaire, suivi de « (+n) » s'il existe d'autres clauses, puis « · » et la sous-branche. Case sans clause : un tiret.

## 7. Règles du simulateur

Les tables de cette section sont écrites dans `src/simulateur.py`, publiées dans `data.json` et reprises dans la méthode de la page, avec la justification d'une ligne de chaque case de pertinence.

### 7.1 Profils et type d'IA

| Profil (affiché en anglais) | Déclencheurs | Type d'IA par défaut | Types proposés au sélecteur |
|---|---|---|---|
| Customer-service chatbot | 2, 1 | générative | générative, agentique |
| AI-generated marketing | 1 | générative | générative |
| AI built into a product | 3, 1 | générative | générative, prédictive, agentique |
| Automated hiring or credit decisions | 4, 6 | prédictive | prédictive, générative, agentique |
| AI strategy told to investors | 5, 6 | sans objet | aucun sélecteur |

Le visiteur choisit le profil, puis peut changer le type d'IA dans un sélecteur placé sous le profil. Sous chaque profil, la page affiche le libellé des déclencheurs.

### 7.2 Application de la portée selon le type d'IA

Pour une clause dont les déclencheurs croisent ceux du profil :

| Type d'IA du profil | Portée littérale de la clause | Résultat de portée |
|---|---|---|
| générative | `ia_generative` ou `toute_ia` | s'applique |
| générative | `non_precisee` | « may also apply » |
| prédictive | `toute_ia` | s'applique |
| prédictive | `ia_generative`, portée potentielle `toute_ia` | « may also apply » |
| prédictive | `ia_generative`, portée potentielle `ia_generative` | ne s'applique pas |
| prédictive | `non_precisee` | « may also apply » |
| agentique | `toute_ia` | s'applique |
| agentique | `ia_generative` ou `non_precisee` | « may also apply » |
| sans objet | toute valeur | s'applique |

### 7.3 Pertinence branche × profil

Trois niveaux : **principale**, **secondaire**, **hors champ**. Table et justifications : `docs/taxonomie.md`, section 6.2. Le profil « Automated hiring or credit decisions » est évalué en D&O **sur les seules clauses dont `garanties` contient `epl`**, et la colonne est alors intitulée « D&O / EPL ».

### 7.4 Constat par branche

Pour un profil P (avec son type d'IA) et une branche B :

1. **Hors champ** : si P est hors champ pour B, la branche est affichée grisée avec « Outside this line's scope — not counted ». Aucun décompte, ni zéro ni exclusion.
2. **N** = nombre d'assureurs ayant au moins une clause de la matrice sur B, hors « non adopté » (pour D&O / EPL : au moins une clause visant `epl`).
3. Pour chaque assureur, on garde ses clauses sur B dont les déclencheurs croisent ceux de P, puis on applique la portée (7.2) et les exceptions. Le résultat de l'assureur est le premier qui s'applique dans cet ordre :

| Résultat | Condition |
|---|---|
| *would exclude it* | une exclusion s'applique (7.2) et aucune de ses exceptions ne vise P |
| *would cover it only partly* | une clause conditionnelle s'applique, ou une exclusion dont une exception `actionnaires_sous_condition` vise P |
| *would cap it* | une sous-limite s'applique |
| *would carve it back* | une exclusion s'applique, mais une exception sans condition (`titres` ou `actionnaires`) vise P |
| *may also apply* | une clause n'est déclenchée que par la portée potentielle ou une portée non précisée (7.2) |
| *not triggered* | aucune clause ne vise P |

4. Exceptions qui visent un profil : `titres`, `actionnaires` et `actionnaires_sous_condition` visent le profil « AI strategy told to investors ». `garantie_A` ne vise aucun profil (point de vue de l'entreprise) ; elle est signalée dans le détail de la clause. `autre` : décidé au cas par cas dans `docs/taxonomie.md`.
5. Phrase affichée : « Of N: x would exclude it, y would cover it only partly, z would cap it, v would carve it back, w would not be triggered. » Les termes à zéro sont omis. Si aucun terme ne reste (aucune clause ne s'applique nettement), la phrase est : « Of N: no clause clearly applies. » (décision du 26/11/2026). Les clauses « may also apply » sont comptées à part, sur une ligne distincte : « + m more may also apply (ambiguous wording) ».
6. Si la branche est **secondaire** pour P, la mention « Secondary exposure for this use » s'affiche au-dessus du constat.
7. Mentions : « small sample » si N < 3 ; si N = 0 : « No AI clause found on this line in the corpus. » ; rappel permanent : les assureurs sans clause IA connue ne sont pas comptés.
8. Liste des clauses retenues : assureur, formulaire, résultat, niveau de preuve ; si la seule exception de la clause est `garantie_A`, la ligne ajoute « Side A carve-back only (not relevant to the company) » (règle du point 4 ; texte calculé en Python, publié dans `note`, `null` sinon).

Il n'y a ni score global, ni pondération, ni moyenne entre branches.

### 7.5 Légende du simulateur

La légende dit explicitement :
- une branche grisée n'est comptée ni comme zéro, ni comme une exclusion ;
- « not triggered » signifie qu'aucune clause connue ne vise cet usage, pas que l'usage est garanti ;
- la table de pertinence est un jugement éditorial, publié avec ses justifications.

## 8. Chiffres clés

| Chiffre | Calcul |
|---|---|
| Clauses classées | lignes classées (section 3.1) |
| Assureurs | groupes distincts de la matrice, hors organismes de normalisation |
| Branches | 4 (fixe) |
| Classification | texte fixe tiré de `data.json` : « AI-classified, single pass, not human-reviewed » |

Tous les chiffres viennent de `data.json`. Aucun n'est écrit à la main dans `index.html`. La méthode indique aussi le nombre de clauses ambiguës (portée potentielle plus large que la littérale).

## 9. Format de `site/data.json`

```json
{
  "meta": {
    "corpus_frozen_on": "2026-11-xx", "generated_on": "2026-11-xx",
    "n_clauses": 0, "n_insurers": 0, "n_unspecified_line": 0, "n_ambiguous_scope": 0
  },
  "classification": {
    "method": "single pass, Claude Code session, published rulebook",
    "model": "...", "classified_on": "2026-11-xx",
    "human_reviewed": false, "reference_cases_consistent": "8/8"
  },
  "triggers": {"1": {"label": "AI-generated content", "definition": "..."}},
  "profiles": [
    {"name": "Customer-service chatbot", "triggers": [2, 1],
     "ai_type_default": "generative", "ai_types": ["generative", "agentic"]}
  ],
  "relevance": {
    "Customer-service chatbot": {"GL": {"level": "primary", "why": "..."}, "D&O": {"level": "secondary", "why": "..."}}
  },
  "standard_forms": [
    {"id": "AIX-001", "form": "CG 40 47 01 26", "line": "GL", "sub_line": "...",
     "scope_literal": "genai", "scope_potential": "all_ai", "wider_potential": true,
     "status": "...", "evidence": "A"}
  ],
  "clauses": [
    {"id": "AIX-010", "insurer": "W. R. Berkley", "line": "D&O", "sub_line": "D&O, EPL, fiduciary",
     "coverages": ["do", "epl", "fiduciary"], "form": "PC 51380 00 (06-24)", "category": "exclusion",
     "scope_literal": "all_ai", "scope_potential": "all_ai", "carvebacks": [],
     "triggers": [1,2,3,4,5,6,7], "evidence": "A", "status": "...", "summary": "...",
     "source": "...", "url": "..."}
  ],
  "matrix": [
    {"insurer": "W. R. Berkley",
     "cells": {"GL": null,
               "D&O": {"id": "AIX-010", "category": "exclusion", "evidence": "A", "scope_literal": "all_ai",
                       "wider_potential": false, "has_carvebacks": false, "form": "PC 51380 00 (06-24)",
                       "sub_line": "D&O, EPL, fiduciary", "more": 2},
               "E&O": null, "Cyber": null}}
  ],
  "findings": {
    "Customer-service chatbot": {
      "generative": {
        "GL": {"column": "GL", "relevance": "primary", "out_of_scope": false, "secondary": false,
               "small_sample": false, "n": 0,
               "counts": {"exclude": 0, "partly": 0, "cap": 0, "carve_back": 0, "may_apply": 0, "not_triggered": 0},
               "sentence": "Of N: ...", "may_also_apply_sentence": "+ m more may also apply (ambiguous wording)",
               "outside_scope_message": null, "secondary_message": null, "empty_message": null,
               "kept_clauses": [{"insurer": "...", "id": "AIX-010", "form": "...", "result": "exclude", "evidence": "A", "note": null}]}
      }
    }
  }
}
```

Codes internes en anglais : catégories `exclusion`, `conditional`, `sub-limit`, `not-adopted` ; portées `genai`, `all_ai`, `unspecified` ; types d'IA `generative`, `predictive`, `agentic`, `n/a` ; pertinence `primary`, `secondary`, `out-of-scope` ; exceptions `side_a`, `securities`, `securityholders`, `securityholders_conditional`, `other`. Les libellés affichés sont fixés dans `index.html`. Les constats du simulateur (règles 7.2 à 7.4) sont **calculés en Python** par `src/simulateur.py` et publiés dans `findings` (décision du 26/11/2026) ; la page les affiche sans recalcul. `findings[profil][type d'IA][branche]` existe pour chaque profil, chaque type d'IA proposé (le type par défaut pour un profil sans sélecteur) et chacune des quatre branches ; il contient : `column` (« D&O / EPL » pour le profil des décisions automatisées en D&O, sinon la branche), `relevance` (`primary`, `secondary`, `out-of-scope`), `out_of_scope`, `secondary`, `small_sample` (booléens), `n` et `counts` (`exclude`, `partly`, `cap`, `carve_back`, `may_apply`, `not_triggered` ; `null` si la branche est hors champ), `sentence` et `may_also_apply_sentence` (7.4, point 5 ; `null` si absentes), `outside_scope_message`, `secondary_message`, `empty_message` (textes de 7.4, `null` si non applicables) et `kept_clauses` (clauses retenues : `insurer`, `id`, `form`, `result`, `evidence`, `note` ; `note` vaut le texte de 7.4 point 8 ou `null`). `wider_potential` des formulaires standard : portée potentielle plus large que la littérale (la page ajoute alors « · may reach all AI »). Les résultats d'une clause sont codés `exclude`, `partly`, `cap`, `carve_back`, `may_apply` ; leurs libellés affichés sont fixés dans `index.html`. La matrice est elle aussi **calculée en Python** (décision du 01/12/2026) : `matrix` contient une ligne par assureur de la matrice (hors organismes de normalisation, au moins une clause sur l'une des quatre branches), triée par nom sans tenir compte de la casse ; `cells` a les quatre branches dans l'ordre `GL`, `D&O`, `E&O`, `Cyber`, `null` pour une case vide. Une case est la clause la plus large (6.3, `widest_clause`) avec : `id`, `category`, `evidence`, `scope_literal`, `wider_potential` (portée potentielle plus large que la littérale), `has_carvebacks`, `form`, `sub_line` et `more` (nombre des autres clauses de l'assureur sur la branche, pour « (+n) »). La page n'ordonne, ne trie ni ne choisit rien : aucune règle métier en JavaScript.

## 10. Corpus publié (`site/corpus.csv`)

Colonnes anglaises : `id`, `insurer`, `line`, `sub_line`, `coverages`, `form_number`, `title`, `instrument_type`, `market_status`, `source`, `url`, `date`, `date_type`, `jurisdiction`, `short_quote`, `summary`, `evidence_level`, `verification_status`, `category`, `scope_literal`, `scope_potential`, `carvebacks`, `triggers`.

Non publiées : `texte_reformule` (remplacée par `summary`) et `note` (notes de travail en français). Toutes les lignes sont publiées, spécimen compris, avec leur `instrument_type`.

**Anglais partout** (décision du 01/12/2026) : `build_site_data.py` traduit les valeurs françaises du corpus par des tables écrites à la main : `SUB_LINES` (`sub_line`, y compris dans `data.json`), `INSTRUMENT_TYPES`, `MARKET_STATUSES` (aussi `status` dans `data.json`), `DATE_TYPES`, `VERIFICATION_STATUSES`, et, pour `form_number` (aussi `form`), `FORM_MENTIONS` (« non détaillé » → « not detailed », « non communiqué » → « not disclosed ») et `FORM_SUFFIXES` (« (adoption) » → « (adopted) », « (adoption, rapportée) » → « (adopted, reported) », « (rapporté) » → « (reported) »). Une valeur absente d'une table lève une erreur : aucune valeur non traduite n'est publiée. Même règle (décision du 01/12/2026) pour `JURISDICTIONS` (`jurisdiction`), `TITLES` (`title` : un titre officiel anglais reste tel quel, tirets « – » compris) et `SOURCES` (`source`, aussi dans `data.json` : les noms propres et numéros de dépôt SERFF sont conservés, seules les mentions françaises sont traduites). `date` reste au format ISO : `check_date` n'accepte que AAAA-MM-JJ, ou AAAA-MM et AAAA quand la date n'est connue qu'au mois ou à l'année, et refuse tout autre format.

Ces colonnes forment la **liste blanche** de `build_site_data.py` : aucune autre colonne n'est exportée, ni dans `site/corpus.csv`, ni dans `site/data.json`.

## 11. Page (`site/index.html`)

Structure et textes : ceux de la maquette v2, dans cet ordre, avec les ajouts de la v0.4 :
1. bandeau de titre et sous-titre, avertissement sur « filed », chiffres clés ;
2. Standard forms ;
3. matrice (lue dans `matrix`, sans recalcul), avec légende (dont l'indication d'ambiguïté de portée et la mention « carve-backs ») et note sur D&O et Cyber ;
4. simulateur : profils, sélecteur de type d'IA, constat par branche (7.4, lu dans `findings` sans recalcul), légende (7.5) ;
5. Method and limits : mention « AI-classified, single pass, not human-reviewed », modèle et date ; contrôle de cohérence sur les cas de référence (présenté comme tel) ; « summaries machine-translated » ; définitions des sept déclencheurs ; règles R1 à R3 de la taxonomie, dont la mention que la rareté de la catégorie « conditional » est une convention de classement ; table de pertinence avec ses justifications et la mention de sa relecture ; nombre de clauses ambiguës ; puis What this page does not show ;
6. pied de page : mention « Not legal or insurance advice », lien vers le dépôt, lien vers `corpus.csv`, crédit Vorp Labs (CC BY 4.0), date de gel du corpus.

Mise en page (décision du 01/12/2026) :
- barre de liens en haut : Matrix · Simulator · Method ; les blocs « Standard forms » et « Method and limits » sont des `<details>` natifs, fermés par défaut (un lien vers l'un d'eux l'ouvre) ;
- sous-titre : « … filed to remove AI-related cover, and where they leave gaps. » ; sous le titre : « Most of these clauses were filed with US state regulators; some are known only from public reports. Each shows its evidence level. » ;
- Method, « Not representative » : « Mostly US admitted-market filings; clauses known from press reports may concern other markets. A count of clauses is not a market share. » ;
- styles des catégories, du plus marqué au plus discret : Exclusion (fond rosé, texte foncé, gras, bordure pleine épaisse) > Conditional (fond ambré, texte foncé, semi-gras) > Sub-limit (sans fond, bordure en tirets) > Not adopted (gris, léger, petite taille) ; contraste texte / fond d'au moins 4,5:1 vérifié en modes clair et sombre (minimum mesuré : 4,90) ;
- matrice : case en trois lignes (6.3), badges qui passent à la ligne, aucun mot coupé (`overflow-wrap:break-word`, jamais `anywhere`) ; **les quatre colonnes (GL, D&O, E&O, Cyber) de la matrice et de la table de pertinence tiennent sans défilement horizontal dès 800 px de large** (cadre de 768 px) : largeurs minimales de 128 px par colonne de la matrice (première colonne 8,5 em) et de 135 px par colonne de la table de pertinence (première colonne 10,5 em) ; en dessous de 800 px, le cadre défile (décision du 01/12/2026) ;
- mention du modèle, partout : « AI-classified by Claude Sonnet 5.5 (claude-sonnet-5-5), single pass, following a published rulebook; not reviewed by a human. » (sans parenthèses imbriquées) ; dans Method, « Classification » : « Classified on <date> in a single pass by Claude Sonnet 5.5 following the published rulebook. No human labelling, agreement rate or stability measure; human verification is planned for a later version. » ;
- légende des niveaux de preuve A à D près de la matrice, avec les mêmes définitions que la méthode (une seule constante dans la page) ;
- même formule partout : « may reach all AI » (matrice, Standard forms avec « · » devant, légende : « may reach all AI: the definition can reach more than generative AI ») ;
- Standard forms : « · may reach all AI » quand `wider_potential` ; carte « AI-classified » aux dimensions adaptées ;
- liste des clauses du simulateur : `note` affichée à la suite de la ligne (7.4 point 8).

Contraintes :
- un seul fichier HTML, CSS et JavaScript intégrés, aucune bibliothèque externe ;
- DOM construit avec `textContent` uniquement, jamais `innerHTML` avec des données ;
- lisible à 360 px de large sans défilement horizontal de la page (la matrice défile dans son cadre) ;
- contraste d'au moins 4,5:1 pour le texte ;
- modes clair et sombre.

## 12. Tests (`tests/`, lancés par `uv run pytest -q`)

1. `corpus.csv` : 19 colonnes, `id` uniques, valeurs autorisées (section 2.1).
2. Anti-fuite, sans liste noire ni texte ISO dans le dépôt : `site/corpus.csv` a exactement les colonnes de la section 10 ; chaque objet de `site/data.json` n'a que les clés de la section 9 (`matrix` et `findings` compris) ; aucune valeur de `texte_reformule` ni de `note` du corpus n'apparaît dans `site/` ; `short_quote` fait 25 mots au plus ; `justification` et `commentaire` de `classification.csv` font 40 mots au plus.
3. `labels_manuels.csv` (V2) : validation conservée, ignorée tant que le fichier est absent.
4. Ordre « la plus large » (6.3) sur des cas écrits à la main.
5. Application de la portée (7.2) : chaque ligne de la table, testée.
6. Constat par branche (7.4) sur un petit corpus fictif : hors champ, N, chaque résultat (dont *carve it back* et *may also apply*), phrase, « small sample », branche secondaire, colonne D&O / EPL.
7. Cas de référence de `docs/taxonomie.md` (section 7) : résultats attendus pour le profil investisseurs en D&O (Berkley PC 51380 et 51381 : exclut ; PC 51382 : rétablit ; Cincinnati ML 3019 : en partie).
8. Anglais (section 10) : chaque valeur du corpus pour `sub_line`, `instrument_type`, `market_status`, `date_type`, `verification_status`, `jurisdiction`, `title`, `source` est une clé de sa table ; chaque valeur publiée est une valeur de la table et reste ASCII, aux seules exceptions explicites écrites dans le test (cinq titres officiels anglais à tiret « – », sans exception inutile) ; dates au format ISO ; numéros de formulaire traduits ; valeur inconnue refusée.
8bis. `data.json` conforme au format de la section 9, `matrix` et `findings` compris (`matrix` : chaque case égale à `widest_clause`, « more » exact, aucune clause perdue, assureurs triés ; `findings` : un constat par profil, type d'IA proposé et branche, identique à `line_finding`).
9. `classification.csv` (schéma) : colonnes de la section 3.3 ; valeurs dans les listes fermées ; déclencheurs entre 1 et 7 ; 42 lignes, `id` uniques et présents dans le corpus ; AIX-043 et AIX-018 absents ; portée potentielle jamais plus étroite que la littérale ; `garanties` vide hors D&O.
10. Cas de référence (taxonomie, section 7) : les clauses correspondantes du corpus, retrouvées par leur numéro de formulaire, portent les valeurs du tableau (déclencheurs non testés quand le tableau dit « selon la source »).
11. *(Supprimé le 26/11/2026 : les constats sont calculés en Python et publiés dans `findings`, la page ne recalcule rien ; plus de concordance Python / JavaScript à tester.)*
12. `site/index.html` : aucun `innerHTML`, aucun `sort(` (aucune règle métier en JavaScript), aucune adresse `http` hors liste blanche explicite de domaines (`vorplabs.com`, `creativecommons.org` ; le lien du dépôt s'ajoutera à l'étape I), aucun chiffre clé ni date de gel ni modèle écrit en dur ; un seul `fetch("data.json")`.

## 13. Hors périmètre

Voir la liste V2 de `CLAUDE.md`. En particulier : pas de score, pas de carte géographique, pas de dimension par État, pas de frise chronologique, pas de colonne EPL distincte dans la matrice, pas de profil entièrement personnalisé.

## 14. Décisions et points ouverts

Tranché le 12/11/2026 :
1. La valeur affichée est mon étiquette manuelle ; le LLM est présenté comme un résultat évalué (section 5). Remplacé par le point 6.
2. `summary_en` est rédigée avec claude.ai, puis relue par moi (section 2.1).
3. Les clauses de niveau D restent dans la matrice (hachurées) et dans le constat.

Tranché le 17/11/2026 (taxonomie v0.3) :
4. Exceptions enregistrées à part et appliquées par le simulateur ; deux champs de portée ; déclencheurs des clauses génériques selon la branche.
5. Type d'IA par profil avec sélecteur ; type agentique ; table de pertinence à trois niveaux ; EPL traitée par le champ `garanties`, matrice à quatre colonnes.

Tranché le 26/11/2026 :
6. Pas d'étiquetage ni de relecture humaine dans le pilote ; la page affiche la classification du LLM, présentée comme non relue ; vérification humaine en V2.
7. Option express (17 h) : classification par Claude Code, un passage, sans API ; plus de `classify.py`, d'`evaluate.py` ni de mesure de stabilité dans le pilote (V2, coût estimé environ 2,40 $ avec Sonnet 5.5).
8. `summary_en` traduite par Claude Code, signalée « machine-translated » (remplace le point 2).
9. Test anti-fuite par liste blanche de colonnes et longueur maximale (section 12, test 2), sans liste noire.

Ouvert :
10. Relecture de la table de pertinence par un courtier ou un souscripteur (V2) ; d'ici là, la page la présente comme un jugement éditorial non relu.

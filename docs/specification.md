# Spécification — ai-exclusion-radar

Version 0.4 du 17/11/2026. Ce document seul fait foi pour le développement (`METHODE.md`, section 3). Les critères de classement sont dans `docs/taxonomie.md` (v0.3) ; la maquette `docs/maquette.html` illustre la page. En cas d'écart, la spécification l'emporte sur la maquette, et la taxonomie sur la spécification pour tout ce qui touche au classement. Les décisions de cadrage sont dans `CLAUDE.md`.

## 1. Vue d'ensemble

Chaîne en quatre étapes, toutes lancées en local, dans cet ordre :

| Étape | Script | Entrée | Sortie |
|---|---|---|---|
| 1. Contrôle du corpus | `src/check_corpus.py` | `data/processed/corpus.csv`, `data/processed/labels_manuels.csv` | rapport à l'écran (aucun fichier) |
| 2. Classification | `src/classify.py` | `corpus.csv` | `data/interim/llm/run{1,2,3}/<id>.json` puis `data/processed/classification.csv` |
| 3. Évaluation | `src/evaluate.py` | `classification.csv`, `labels_manuels.csv` | `data/processed/evaluation.json` |
| 4. Données de la page | `src/build_site_data.py` | `corpus.csv`, `classification.csv`, `labels_manuels.csv`, `evaluation.json`, `src/simulateur.py` (tables fixes) | `site/data.json`, `site/corpus.csv` |

La page `site/index.html` lit seulement `site/data.json`. Aucun appel au LLM pendant la visite. GitHub Actions publie le dossier `site/` seul.

Seule l'étape 2 appelle le LLM. Les étapes 1, 3 et 4 sont déterministes et testées.

## 2. Données d'entrée

### 2.1 `corpus.csv` (interne, français)

19 colonnes : les 18 définies dans `CLAUDE.md`, plus `summary_en` (traduction anglaise de `texte_reformule`, rédigée avec claude.ai et relue par moi ; seul texte descriptif publié).

Valeurs autorisées (contrôlées à l'étape 1) :

- `branche` : `RC G`, `D&O`, `E&O`, `Cyber`, `non précisée`
- `niveau_preuve` : `A`, `B`, `C`, `D`
- `statut_verif` : `à vérifier`, `vérifié`
- `type_instrument` : `exclusion`, `exclusion (adoption ISO)`, `exclusion ciblée (événement systémique)`, `sous-limite`, ou une valeur commençant par `spécimen`
- `id` : unique, au format `AIX-000`

### 2.2 `labels_manuels.csv` (interne)

Mon étiquetage, fait avant de lancer le LLM et sans voir ses réponses, selon `docs/taxonomie.md`.

| Colonne | Valeurs |
|---|---|
| `id` | identifiant du corpus |
| `categorie` | `exclusion`, `conditionnelle`, `sous-limite` |
| `portee_litterale` | `ia_generative`, `toute_ia`, `non_precisee` |
| `portee_potentielle` | mêmes valeurs ; jamais plus étroite que la portée littérale |
| `exceptions` | codes séparés par `;` parmi `garantie_A`, `titres`, `actionnaires`, `actionnaires_sous_condition`, `autre` ; vide si aucune |
| `declencheurs` | numéros de 1 à 7 séparés par `;` |
| `garanties` | pour les clauses `D&O` seulement : codes séparés par `;` parmi `do`, `epl`, `fiduciaire` ; vide pour les autres branches |
| `commentaire` | texte libre |

`garanties` est rempli à la main à partir de `sous_branche` ; il n'est pas demandé au LLM.

## 3. Classification (étape 2)

### 3.1 Clauses classées

Toutes les lignes sauf :
- `type_instrument` commençant par `spécimen` ;
- `statut_marche` contenant `retiré` pour la clause elle-même.

### 3.2 Appel au LLM

- Une requête par clause, trois passages complets (`run1`, `run2`, `run3`).
- Entrée envoyée : `intitule`, `type_instrument`, `branche`, `sous_branche`, `texte_reformule`. Jamais `extrait_court` ni `note`.
- Consigne : sections 2 à 5 et 7 de `docs/taxonomie.md`, recopiées dans le prompt système.
- Température 0. Modèle léger de l'API Anthropic. Clé lue dans `.env`.
- Sortie JSON imposée :

```json
{
  "categorie": "exclusion | conditionnelle | sous-limite",
  "portee_litterale": "ia_generative | toute_ia | non_precisee",
  "portee_potentielle": "ia_generative | toute_ia | non_precisee",
  "exceptions": ["garantie_A", "titres"],
  "declencheurs": [1, 2, 3],
  "justification": "une phrase",
  "confiance": "haute | moyenne | basse"
}
```

- Réponse invalide (JSON illisible, valeur hors liste, déclencheur hors 1 à 7, portée potentielle plus étroite que la littérale) : une seule relance, puis la clause est marquée `erreur` et signalée. Jamais de valeur inventée par le code.
- Une réponse déjà enregistrée dans `data/interim/llm/runN/<id>.json` n'est pas redemandée : relancer le script ne coûte rien.

### 3.3 `classification.csv`

Une ligne par clause classée : `id`, `categorie`, `portee_litterale`, `portee_potentielle`, `exceptions`, `declencheurs`, `justification`, `confiance`, `stable`.

- Valeurs retenues : celles de `run1`.
- `stable` = `oui` si les trois passages donnent les mêmes valeurs pour tous les champs sauf `justification` et `confiance` ; sinon `non`.

## 4. Évaluation (étape 3)

Comparaison entre `labels_manuels.csv` (référence) et `classification.csv` :

- catégorie : taux d'accord avec intervalle de confiance à 95 % (méthode de Wilson), kappa de Cohen, matrice de confusion 3 × 3 ;
- portée littérale et portée potentielle : taux d'accord, chacune ;
- exceptions : indice de Jaccard moyen ;
- déclencheurs : indice de Jaccard moyen ;
- stabilité : part des clauses `stable = oui`.

Sortie `evaluation.json`, reprise telle quelle par la page.

## 5. Valeur affichée sur la page

**Pour chaque clause, la page affiche mon étiquette manuelle.** La classification du LLM est montrée comme un résultat évalué : chiffres de la section 4 et, au clic sur une clause (fonctionnalité souhaitable), la valeur du LLM quand elle diffère.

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

La case affiche : catégorie ; lettre de preuve ; portée littérale, suivie de « (wording may reach all AI) » si la portée potentielle est plus large ; mention « carve-backs » si la clause a des exceptions ; numéro de formulaire suivi de « (+n) » s'il existe d'autres clauses ; sous-branche. Case sans clause : un tiret.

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
5. Phrase affichée : « Of N: x would exclude it, y would cover it only partly, z would cap it, v would carve it back, w would not be triggered. » Les termes à zéro sont omis. Les clauses « may also apply » sont comptées à part, sur une ligne distincte : « + m more may also apply (ambiguous wording) ».
6. Si la branche est **secondaire** pour P, la mention « Secondary exposure for this use » s'affiche au-dessus du constat.
7. Mentions : « small sample » si N < 3 ; si N = 0 : « No AI clause found on this line in the corpus. » ; rappel permanent : les assureurs sans clause IA connue ne sont pas comptés.
8. Liste des clauses retenues : assureur, formulaire, résultat, niveau de preuve.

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
| Accord LLM | kappa de Cohen sur la catégorie, avec n |

Tous les chiffres viennent de `data.json`. Aucun n'est écrit à la main dans `index.html`. La méthode indique aussi le nombre de clauses ambiguës (portée potentielle plus large que la littérale).

## 9. Format de `site/data.json`

```json
{
  "meta": {
    "corpus_frozen_on": "2026-11-xx", "generated_on": "2026-11-xx",
    "n_clauses": 0, "n_insurers": 0, "n_unspecified_line": 0, "n_ambiguous_scope": 0
  },
  "evaluation": {
    "n": 0, "accuracy": 0.0, "accuracy_ci95": [0.0, 0.0],
    "kappa": 0.0, "confusion": [[0,0,0],[0,0,0],[0,0,0]],
    "labels": ["exclusion", "conditional", "sub-limit"],
    "scope_literal_agreement": 0.0, "scope_potential_agreement": 0.0,
    "carveback_jaccard": 0.0, "trigger_jaccard": 0.0, "stability": 0.0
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
     "scope_literal": "genai", "scope_potential": "all_ai", "status": "...", "evidence": "A"}
  ],
  "clauses": [
    {"id": "AIX-010", "insurer": "W. R. Berkley", "line": "D&O", "sub_line": "D&O, EPL, fiduciary",
     "coverages": ["do", "epl", "fiduciary"], "form": "PC 51380 00 (06-24)", "category": "exclusion",
     "scope_literal": "all_ai", "scope_potential": "all_ai", "carvebacks": [],
     "triggers": [1,2,3,4,5,6,7], "evidence": "A", "status": "...", "summary": "...",
     "source": "...", "url": "...", "llm": {"category": "exclusion", "differs": false}}
  ]
}
```

Codes internes en anglais : catégories `exclusion`, `conditional`, `sub-limit`, `not-adopted` ; portées `genai`, `all_ai`, `unspecified` ; types d'IA `generative`, `predictive`, `agentic`, `n/a` ; pertinence `primary`, `secondary`, `out-of-scope` ; exceptions `side_a`, `securities`, `securityholders`, `securityholders_conditional`, `other`. Les libellés affichés sont fixés dans `index.html`. Le simulateur calcule dans le navigateur à partir de ces données et des règles 7.2 à 7.4, recopiées en JavaScript ; les tests de la section 12 vérifient que Python et JavaScript donnent les mêmes résultats sur les cas de référence.

## 10. Corpus publié (`site/corpus.csv`)

Colonnes anglaises : `id`, `insurer`, `line`, `sub_line`, `coverages`, `form_number`, `title`, `instrument_type`, `market_status`, `source`, `url`, `date`, `date_type`, `jurisdiction`, `short_quote`, `summary`, `evidence_level`, `verification_status`, `category`, `scope_literal`, `scope_potential`, `carvebacks`, `triggers`.

Non publiées : `texte_reformule` (remplacée par `summary`) et `note` (notes de travail en français). Toutes les lignes sont publiées, spécimen compris, avec leur `instrument_type`.

## 11. Page (`site/index.html`)

Structure et textes : ceux de la maquette v2, dans cet ordre, avec les ajouts de la v0.4 :
1. bandeau de titre et sous-titre, avertissement sur « filed », chiffres clés ;
2. Standard forms ;
3. matrice, avec légende (dont l'indication d'ambiguïté de portée et la mention « carve-backs ») et note sur D&O et Cyber ;
4. simulateur : profils, sélecteur de type d'IA, constat par branche (7.4), légende (7.5) ;
5. Method and limits : définitions des sept déclencheurs ; règles R1 à R3 de la taxonomie, dont la mention que la rareté de la catégorie « conditional » est une convention de classement ; table de pertinence avec ses justifications et la mention de sa relecture ; nombre de clauses ambiguës ; puis What this page does not show ;
6. pied de page : mention « Not legal or insurance advice », lien vers le dépôt, lien vers `corpus.csv`, crédit Vorp Labs (CC BY 4.0), date de gel du corpus.

Contraintes :
- un seul fichier HTML, CSS et JavaScript intégrés, aucune bibliothèque externe ;
- DOM construit avec `textContent` uniquement, jamais `innerHTML` avec des données ;
- lisible à 360 px de large sans défilement horizontal de la page (la matrice défile dans son cadre) ;
- contraste d'au moins 4,5:1 pour le texte ;
- modes clair et sombre.

## 12. Tests (`tests/`, lancés par `uv run pytest -q`)

1. `corpus.csv` : 19 colonnes, `id` uniques, valeurs autorisées (section 2.1).
2. Aucune sortie publique (`site/data.json`, `site/corpus.csv`) ne contient de chaîne de la liste noire `tests/forbidden_strings.txt` (passages de définitions ISO, colonnes `note` et `texte_reformule`) ; les fichiers versionnés de `data/processed/` ne contiennent aucun passage de définition ISO de cette liste.
3. `labels_manuels.csv` : un `id` par clause classée, valeurs autorisées (2.2), portée potentielle jamais plus étroite que la littérale, `garanties` rempli seulement pour les clauses D&O.
4. Ordre « la plus large » (6.3) sur des cas écrits à la main.
5. Application de la portée (7.2) : chaque ligne de la table, testée.
6. Constat par branche (7.4) sur un petit corpus fictif : hors champ, N, chaque résultat (dont *carve it back* et *may also apply*), phrase, « small sample », branche secondaire, colonne D&O / EPL.
7. Cas de référence de `docs/taxonomie.md` (section 7) : résultats attendus pour le profil investisseurs en D&O (Berkley PC 51380 et 51381 : exclut ; PC 51382 : rétablit ; Cincinnati ML 3019 : en partie).
8. `data.json` conforme au format de la section 9.
9. Évaluation (section 4) sur des données fictives dont le résultat est connu (accord 100 %, accord nul).
10. `classify.py` testé sans appel réseau : réponses du LLM simulées, y compris une réponse invalide.
11. Concordance Python / JavaScript du simulateur sur les cas des tests 6 et 7.

## 13. Hors périmètre

Voir la liste V2 de `CLAUDE.md`. En particulier : pas de score, pas de carte géographique, pas de dimension par État, pas de frise chronologique, pas de colonne EPL distincte dans la matrice, pas de profil entièrement personnalisé.

## 14. Décisions et points ouverts

Tranché le 12/11/2026 :
1. La valeur affichée est mon étiquette manuelle ; le LLM est présenté comme un résultat évalué (section 5).
2. `summary_en` est rédigée avec claude.ai, puis relue par moi (section 2.1).
3. Les clauses de niveau D restent dans la matrice (hachurées) et dans le constat.

Tranché le 17/11/2026 (taxonomie v0.3) :
4. Exceptions enregistrées à part et appliquées par le simulateur ; deux champs de portée ; déclencheurs des clauses génériques selon la branche.
5. Type d'IA par profil avec sélecteur ; type agentique ; table de pertinence à trois niveaux ; EPL traitée par le champ `garanties`, matrice à quatre colonnes.

Ouvert :
6. Modèle LLM exact et coût estimé, à fixer avant l'étape 2.
7. Relecture de la table de pertinence par un courtier ou un souscripteur, avant de la présenter comme vérifiée.

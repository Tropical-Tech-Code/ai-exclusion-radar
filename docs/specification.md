# Spécification — ai-exclusion-radar

Version 0.3 du 16/11/2026. Ce document seul fait foi pour le développement (`METHODE.md`, section 3). La maquette `docs/maquette.html` illustre la page ; en cas d'écart, la spécification l'emporte. Les décisions de cadrage sont dans `CLAUDE.md`.

## 1. Vue d'ensemble

Chaîne en quatre étapes, toutes lancées en local, dans cet ordre :

| Étape | Script | Entrée | Sortie |
|---|---|---|---|
| 1. Contrôle du corpus | `src/check_corpus.py` | `data/processed/corpus.csv` | rapport à l'écran (aucun fichier) |
| 2. Classification | `src/classify.py` | `corpus.csv` | `data/interim/llm/run{1,2,3}/<id>.json` puis `data/processed/classification.csv` |
| 3. Évaluation | `src/evaluate.py` | `classification.csv`, `data/processed/labels_manuels.csv` | `data/processed/evaluation.json` |
| 4. Données de la page | `src/build_site_data.py` | `corpus.csv`, `classification.csv`, `labels_manuels.csv`, `evaluation.json` | `site/data.json`, `site/corpus.csv` |

La page `site/index.html` lit seulement `site/data.json`. Aucun appel au LLM pendant la visite. GitHub Actions publie le dossier `site/` seul.

Seule l'étape 2 appelle le LLM. Les étapes 1, 3 et 4 sont déterministes et testées.

## 2. Données d'entrée

### 2.1 `corpus.csv` (interne, français)

Schéma de 18 colonnes défini dans `CLAUDE.md`. Une colonne est ajoutée :

- `summary_en` : traduction anglaise de `texte_reformule`, écrite avec l'aide de claude.ai puis relue par moi. C'est le seul texte descriptif publié.

Valeurs autorisées (contrôlées à l'étape 1) :

- `branche` : `RC G`, `D&O`, `E&O`, `Cyber`, `non précisée`
- `niveau_preuve` : `A`, `B`, `C`, `D`
- `statut_verif` : `à vérifier`, `vérifié`
- `type_instrument` : `exclusion`, `exclusion (adoption ISO)`, `exclusion ciblée (événement systémique)`, `sous-limite`, `spécimen (reprend PC 51380)`
- `id` : unique, au format `AIX-000`

### 2.2 `labels_manuels.csv` (interne)

Mon étiquetage, fait avant de lancer le LLM et sans voir ses réponses. Colonnes : `id`, `categorie`, `portee`, `declencheurs` (numéros séparés par `;`), `commentaire`. Mêmes valeurs autorisées que la sortie du LLM (section 3.2).

## 3. Classification (étape 2)

### 3.1 Clauses classées

Toutes les lignes sauf :
- `type_instrument` commençant par `spécimen` ;
- `statut_marche` contenant `retiré`.

### 3.2 Appel au LLM

- Une requête par clause, trois passages complets (`run1`, `run2`, `run3`).
- Entrée envoyée : `intitule`, `type_instrument`, `sous_branche`, `texte_reformule`. Jamais `extrait_court` ni `note`.
- Consigne : les définitions et critères de `docs/taxonomie.md`, recopiés dans le prompt système.
- Température 0. Modèle léger de l'API Anthropic. Clé lue dans `.env`.
- Sortie JSON imposée :

```json
{
  "categorie": "exclusion | conditionnelle | sous-limite",
  "portee": "ia_generative | toute_ia | non_precisee",
  "declencheurs": [1, 2, 3],
  "justification": "une phrase",
  "confiance": "haute | moyenne | basse"
}
```

- Réponse invalide (JSON illisible, valeur hors liste, déclencheur hors 1 à 7) : une seule relance, puis la clause est marquée `erreur` et signalée. Jamais de valeur inventée par le code.
- Une réponse déjà enregistrée dans `data/interim/llm/runN/<id>.json` n'est pas redemandée : relancer le script ne coûte rien.

### 3.3 `classification.csv`

Une ligne par clause classée : `id`, `categorie`, `portee`, `declencheurs`, `justification`, `confiance`, `stable`.

- Valeurs retenues : celles de `run1`.
- `stable` = `oui` si les trois passages donnent la même catégorie, la même portée et les mêmes déclencheurs ; sinon `non`.

## 4. Évaluation (étape 3)

Comparaison entre `labels_manuels.csv` (référence) et `classification.csv`, sur la catégorie :

- taux d'accord, avec intervalle de confiance à 95 % (méthode de Wilson) ;
- kappa de Cohen ;
- matrice de confusion 3 × 3 ;
- accord sur la portée ;
- accord sur les déclencheurs : indice de Jaccard moyen ;
- taux de stabilité (part des clauses `stable = oui`).

Sortie `evaluation.json`, reprise telle quelle par la page.

## 5. Valeur affichée sur la page

**Pour chaque clause, la page affiche mon étiquette manuelle** (`labels_manuels.csv`). La classification du LLM est montrée comme un résultat évalué : chiffres de la section 4 et, au clic sur une clause (fonctionnalité souhaitable), la valeur du LLM quand elle diffère.

Raison : la page publique décrit des clauses d'assureurs nommés. Elle doit afficher la valeur la plus fiable, et le LLM est jugé sur elle.

## 6. Règles de la matrice

### 6.1 Lignes retenues

- **Bloc « Standard forms »**, au-dessus de la matrice : lignes dont `assureur` est un organisme de normalisation (`ISO / Verisk`, `AAIS`).
- **Matrice** : toutes les autres clauses classées, plus les lignes dont `statut_marche` contient `non adopté` (affichées « Not adopted »).
- Exclues partout : spécimens, clauses retirées.

### 6.2 Assureurs

Un assureur = la valeur de `assureur`, ramenée au nom du groupe par une table de correspondance écrite à la main dans `src/groupes.py` (ex. « Liberty Insurance Corporation (Liberty Mutual) » → « Liberty Mutual »). La table est publiée dans le dépôt.

### 6.3 Contenu d'une case (assureur × branche)

Quand l'assureur a plusieurs clauses sur la branche, la case montre **la plus large**, selon cet ordre :

1. catégorie : exclusion > conditionnelle > sous-limite > non adopté ;
2. à égalité, portée : toute IA > IA générative > non précisée ;
3. à égalité, niveau de preuve le plus fort (A > B > C > D) ;
4. à égalité, `id` le plus petit.

La case affiche : catégorie, lettre de preuve, portée, numéro de formulaire (suivi de « (+n) » s'il existe d'autres clauses), sous-branche. Case sans clause : un tiret.

La branche `non précisée` n'a pas de colonne : ses clauses n'entrent ni dans la matrice ni dans le constat, et leur nombre est donné en note.

## 7. Règles du simulateur

### 7.1 Profils

| Profil (affiché en anglais) | Déclencheurs |
|---|---|
| Customer-service chatbot | 2, 1 |
| AI-generated marketing | 1 |
| AI built into a product | 3, 1 |
| Automated hiring or credit decisions | 4, 6 |
| AI strategy told to investors | 5, 6 |

Sous chaque profil, la page affiche le libellé des déclencheurs.

### 7.2 Constat par branche

Pour un profil P et une branche B :

1. **N** = nombre d'assureurs ayant au moins une clause de la matrice sur B, hors « non adopté ».
2. Pour chacun de ces assureurs, on garde ses clauses sur B dont les déclencheurs ont au moins un élément commun avec ceux de P. S'il y en a, on retient la plus large (ordre 6.3) ; sinon, l'assureur est « non déclenché ».
3. On compte les assureurs par résultat : exclusion, conditionnelle, sous-limite, non déclenché.
4. Phrase affichée : « Of N: x would exclude it, y would cover it only partly, z would cap it, w would not be triggered. » Les termes à zéro sont omis.
5. Mentions :
   - « small sample » si N < 3 ;
   - si N = 0 : « No AI clause found on this line in the corpus. » ;
   - rappel permanent au-dessus des résultats : les assureurs sans clause IA connue ne sont pas comptés.
6. Liste des clauses retenues : assureur, formulaire, catégorie, niveau de preuve.

Il n'y a ni score global, ni pondération, ni moyenne entre branches.

## 8. Chiffres clés

| Chiffre | Calcul |
|---|---|
| Clauses classées | lignes classées (section 3.1) |
| Assureurs | groupes distincts de la matrice, hors organismes de normalisation |
| Branches | 4 (fixe) |
| Accord LLM | kappa de Cohen, avec n |

Tous les chiffres viennent de `data.json`. Aucun n'est écrit à la main dans `index.html`.

## 9. Format de `site/data.json`

```json
{
  "meta": {
    "corpus_frozen_on": "2026-11-xx",
    "generated_on": "2026-11-xx",
    "n_clauses": 0,
    "n_insurers": 0,
    "n_unspecified_line": 0
  },
  "evaluation": {
    "n": 0, "accuracy": 0.0, "accuracy_ci95": [0.0, 0.0],
    "kappa": 0.0, "confusion": [[0,0,0],[0,0,0],[0,0,0]],
    "labels": ["exclusion", "conditional", "sub-limit"],
    "scope_agreement": 0.0, "trigger_jaccard": 0.0, "stability": 0.0
  },
  "triggers": {"1": "AI-generated content", "2": "Chatbot statements", "...": "..."},
  "profiles": [{"name": "Customer-service chatbot", "triggers": [2, 1]}],
  "standard_forms": [
    {"id": "AIX-001", "form": "CG 40 47 01 26", "line": "GL", "sub_line": "...", "scope": "genai", "status": "...", "evidence": "A"}
  ],
  "clauses": [
    {"id": "AIX-010", "insurer": "W. R. Berkley", "line": "D&O", "sub_line": "D&O, EPL, fiduciary",
     "form": "PC 51380 00 (06-24)", "category": "exclusion", "scope": "all_ai", "triggers": [1,2,3,4,5,6,7],
     "evidence": "A", "status": "filed", "summary": "...", "source": "...", "url": "...",
     "llm_category": "exclusion"}
  ]
}
```

Les codes internes sont en anglais (`exclusion`, `conditional`, `sub-limit`, `not-adopted`, `genai`, `all_ai`, `unspecified`) ; les libellés affichés sont fixés dans `index.html`.

## 10. Corpus publié (`site/corpus.csv`)

Colonnes anglaises : `id`, `insurer`, `line`, `sub_line`, `form_number`, `title`, `instrument_type`, `market_status`, `source`, `url`, `date`, `date_type`, `jurisdiction`, `short_quote`, `summary`, `evidence_level`, `verification_status`, `category`, `scope`, `triggers`.

Non publiées : `texte_reformule` (remplacée par `summary`) et `note` (notes de travail en français). Toutes les lignes sont publiées, spécimen compris, avec leur `instrument_type`.

## 11. Page (`site/index.html`)

Structure et textes : ceux de la maquette v2, dans cet ordre :
1. bandeau de titre et sous-titre, avertissement sur « filed », chiffres clés ;
2. Standard forms ;
3. matrice, avec légende et note sur D&O et Cyber ;
4. simulateur ;
5. Method and limits, puis What this page does not show ;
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
3. Ordre « la plus large » (6.3) sur des cas écrits à la main.
4. Constat par branche (7.2) sur un petit corpus fictif : N, comptes, phrase, mention « small sample ».
5. `data.json` conforme au format de la section 9.
6. Évaluation (section 4) sur des données fictives dont le résultat est connu (accord 100 %, accord nul).
7. `classify.py` testé sans appel réseau : réponses du LLM simulées, y compris une réponse invalide.

## 13. Hors périmètre

Voir la liste V2 de `CLAUDE.md`. En particulier : pas de score, pas de carte géographique, pas de dimension par État, pas de frise chronologique.

## 14. Décisions et points ouverts

Tranché le 12/11/2026 :
1. La valeur affichée est mon étiquette manuelle ; le LLM est présenté comme un résultat évalué (section 5).
2. `summary_en` est rédigée avec claude.ai, puis relue par moi (section 2.1).
3. Les clauses de niveau D restent dans la matrice (hachurées) et dans le constat.

Ouvert :
4. Modèle LLM exact et coût estimé, à fixer avant l'étape 2.

# Taxonomie des clauses IA — ai-exclusion-radar

Version 0.5 du 26/11/2026. Ce document fixe les critères de classement. Il est recopié dans la consigne du LLM (étape E) et publié avec la page. Depuis le 26/11/2026, le pilote ne comporte pas d'étiquetage humain : les classifications affichées sont celles du LLM, présentées comme non relues ; la vérification humaine est prévue en V2 (section 8). Les règles de calcul du simulateur sont détaillées dans `docs/specification.md` (v0.6, section 7).

## 1. Ce qu'on classe

Une ligne du corpus = une clause, c'est-à-dire un formulaire ou une clause décrite par une source.

On ne classe pas :
- les spécimens (`type_instrument` commençant par « spécimen ») ;
- les clauses retirées (`statut_marche` contenant « retiré » pour la clause elle-même) ;

Les clauses non adoptées sont classées ; leur statut, issu des données, l'emporte à l'affichage et les exclut du décompte du simulateur.

Pour chaque clause, la classification remplit : **catégorie**, **portée littérale**, **portée potentielle**, **exceptions**, **déclencheurs**, **garanties** (clauses D&O seulement), plus une justification d'une phrase.

Point de vue retenu : celui de **l'entreprise assurée** (la personne morale), qui est le point de vue du simulateur.

## 2. Catégorie

### 2.1 Les trois catégories

| Catégorie | Définition | Question clé |
|---|---|---|
| **exclusion** | La clause retire la garantie pour les sinistres liés à l'IA qui entrent dans son champ. Pour ces sinistres, l'assureur ne paie rien. | Pour un usage ordinaire de l'IA par l'assuré, la garantie est-elle retirée ? |
| **conditionnelle** | Le risque IA reste couvert en principe. La garantie n'est retirée que dans des circonstances particulières définies par la clause (par exemple un événement touchant de nombreux assurés à la fois), ou bien elle est subordonnée à une condition que l'assuré doit remplir. | La garantie est-elle maintenue dans le cas ordinaire, et retirée seulement dans un cas particulier ou faute de condition remplie ? |
| **sous-limite** | La garantie IA est accordée, mais plafonnée à un montant inférieur à la limite de la police. | La clause fixe-t-elle un plafond chiffré pour les sinistres IA ? |

### 2.2 Arbre de décision

1. La clause fixe-t-elle un **plafond chiffré** pour les sinistres liés à l'IA ? → **sous-limite**.
2. Sinon : pour un **usage ordinaire** de l'IA par l'assuré, entrant dans le champ de la clause, la garantie est-elle **retirée** ?
   - oui → **exclusion**, même si la clause prévoit des exceptions (règle R1) ;
   - non, elle n'est retirée que dans des circonstances particulières, ou si une condition n'est pas remplie → **conditionnelle**.
3. Si la source ne permet pas de répondre (niveau C ou D, texte non lu) : on classe selon ce que la source décrit, et on le note dans `commentaire`.

### 2.3 Règle R1 : les exceptions sont enregistrées à part

Une exclusion qui rétablit la garantie dans certains cas reste une **exclusion**. Les cas rétablis sont enregistrés dans le champ **exceptions** (section 4), et le simulateur en tient compte (section 6).

**Ce que cette règle produit, et ce qu'elle ne dit pas.** Avec R1, la catégorie « conditionnelle » est peu remplie. C'est une **convention de classement**, pas un constat sur le marché : la méthode publiée le dit ainsi. La part réelle de garantie maintenue se lit dans les exceptions et dans le simulateur, pas dans le décompte des catégories.

### 2.4 Ce qui ne change pas la catégorie

La largeur d'une exclusion ne se lit pas seulement dans sa catégorie. Elle se lit aussi dans sa **portée** (section 3), ses **exceptions** (section 4), ses **déclencheurs** (section 5) et la **garantie** qu'elle modifie (`sous_branche` : garanties A et B, garantie B seule, umbrella…).

## 3. Portée

### 3.1 Deux champs

| Champ | Ce qu'il enregistre |
|---|---|
| **portée littérale** | Ce que dit la définition, lue strictement. |
| **portée potentielle** | Ce que la définition peut atteindre, lue largement. Jamais plus étroite que la portée littérale. |

Valeurs possibles pour chacun : **ia_generative** (IA qui produit du contenu ou des réponses), **toute_ia** (y compris l'IA qui prédit, recommande, décide ou agit), **non_precisee** (la source ne permet pas de savoir).

### 3.2 Règle R2 : ambiguïté visible, lecture stricte par défaut

- La clause est **ambiguë** quand les deux portées diffèrent. L'ambiguïté n'est pas un champ saisi : elle se déduit, et elle est **affichée dans la case** de la matrice.
- **Par défaut, le simulateur applique la portée littérale.** En droit américain, une exclusion s'interprète strictement et l'ambiguïté profite à l'assuré. Les clauses ambiguës que la lecture large déclencherait sont **comptées à part** (« may also apply »), jamais fondues dans le décompte principal.
- Quand le texte n'a pas été lu : un intitulé « Generative Artificial Intelligence » donne **ia_generative** pour la portée littérale et, sauf information contraire, **toute_ia** pour la portée potentielle si la clause reprend la définition ISO (voir 3.3) ; « Artificial Intelligence » seul donne **non_precisee**, sauf si la source décrit la définition.

**Contrôle de la règle sur tout le corpus.** Chaque clause reçoit les deux champs à la classification. La méthode publie le nombre de clauses où ils diffèrent (clauses ambiguës).

### 3.3 Le cas de la définition ISO

La définition ISO de l'IA générative vise des systèmes capables de produire du contenu **ou des réponses**. Une « réponse » peut être un score ou une décision. Pour les formulaires ISO et pour toutes les clauses qui reprennent cette définition (Great American UMS 20 05 et UMU 20 45, notamment) : portée littérale **ia_generative**, portée potentielle **toute_ia**. Ces clauses sont donc ambiguës.

## 4. Exceptions

Liste fermée, plusieurs valeurs possibles, vide si aucune :

| Code | Ce qui est rétabli |
|---|---|
| **garantie_A** | Les pertes relevant de la garantie A (dirigeants non indemnisés par la société). |
| **titres** | Les réclamations portant sur des titres (*securities claims*), sans condition. |
| **actionnaires** | Les actions d'actionnaires ou actions dérivées, sans condition. |
| **actionnaires_sous_condition** | Les mêmes, mais sous condition (par exemple : sans participation des dirigeants). |
| **autre** | Toute autre exception, décrite dans `commentaire`, et dont l'effet sur les profils est décidé ici, en section 9. |

## 5. Déclencheurs

### 5.1 Liste fermée

Ces définitions sont reprises telles quelles dans la méthode publiée.

| N° | Déclencheur | La clause le vise si elle couvre… |
|---|---|---|
| 1 | Contenus générés | les dommages causés par des textes, images, sons, vidéos ou codes produits par l'IA, y compris l'atteinte à la réputation ou aux droits d'auteur |
| 2 | Agent conversationnel | les propos, promesses ou engagements d'un chatbot ou d'un assistant virtuel |
| 3 | IA dans un produit ou service vendu | les produits ou services de l'assuré qui intègrent de l'IA |
| 4 | Décisions automatisées | les décisions ou recommandations prises ou assistées par l'IA (recrutement, crédit, diagnostic, tarification…) |
| 5 | Gouvernance et déclarations sur l'IA | la supervision de l'IA par l'entreprise (politiques, procédures, formation) et ce qu'elle déclare sur l'IA à ses investisseurs ou au public |
| 6 | Non-respect de lois sur l'IA | la violation de lois ou règlements encadrant l'IA, et les demandes ou injonctions d'autorités liées à l'IA |
| 7 | Défaut de détection d'IA de tiers | le fait que l'assuré n'ait pas repéré un contenu produit par l'IA **d'un tiers** (deepfake, faux document, fraude par usurpation), alors que le dommage en découle |

### 5.2 Règle R3 : clause à liste, clause générique, et branche

**Clause à liste** (elle énumère les usages visés, comme Berkley ou Cincinnati) : on coche les déclencheurs qui correspondent à un point de la liste, et seulement ceux-là. Exemple : chez Berkley, la gouvernance (5) est listée en toutes lettres, la conformité aux lois sur l'IA (6) aussi.

**Clause générique** (« toute responsabilité découlant de l'IA », sans liste) : les déclencheurs dépendent de la branche.
- **RC générale** (umbrella, excess, produits, BOP compris) : **1, 2, 3, 4 et 7**. La gouvernance et la conformité ne « découlent » pas de l'IA au sens d'un dommage corporel, matériel ou publicitaire.
- **D&O et E&O** : **1 à 7**. Une formule visant toute utilisation, tout déploiement ou tout développement de l'IA couvre la gouvernance et la conformité, qui sont le cœur de ces branches.
- **Cyber** : **1 à 7**, par prudence, sauf si la source dit autrement.

**Sous-limite** : on coche les déclencheurs des sinistres plafonnés.

On ne juge pas ici si le dommage relève de la garantie de base de la police. Cette question est traitée une seule fois, par la table de pertinence (section 6.2).

### 5.3 Garanties visées (clauses D&O)

Pour une clause rangée en D&O, on note les garanties qu'elle modifie, d'après son en-tête ou sa source : **do**, **epl**, **fiduciaire**. L'EPL n'est pas la D&O : elle a ses propres formulaires et exclusions. Le simulateur n'utilise une clause D&O pour un risque d'emploi que si elle vise **epl** (spécification, 7.3).

## 6. Effets sur le simulateur

Résumé des règles ; le détail du calcul est dans la spécification (section 7).

### 6.1 Type d'IA de chaque profil

Le visiteur choisit un profil, puis peut changer le type d'IA dans un sélecteur. Quatre types : **générative**, **prédictive**, **agentique** (générative à la base, mais qui agit au lieu de produire du contenu), **sans objet**.

| Profil | Déclencheurs | Type par défaut | Types proposés |
|---|---|---|---|
| Chatbot service client | 2, 1 | générative | générative, agentique |
| Marketing généré par IA | 1 | générative | générative |
| IA intégrée à un produit | 3, 1 | générative | générative, prédictive, agentique |
| Décisions automatisées (recrutement, crédit) | 4, 6 | prédictive | prédictive, générative, agentique |
| Stratégie IA communiquée aux investisseurs | 5, 6 | sans objet | aucun sélecteur |

Règles d'application (spécification, 7.2) :
- une clause **toute_ia** s'applique à tous les types ;
- une clause **ia_generative** s'applique au type générative ; pour un type prédictive, elle passe dans « may also apply » si sa portée potentielle est **toute_ia**, sinon elle ne s'applique pas ;
- pour le type **agentique**, une clause **ia_generative** passe toujours dans « may also apply » : c'est là que les définitions « génératives » sont les plus incertaines ;
- une clause **non_precisee** passe dans « may also apply », sauf pour le type sans objet.

Exemple : avec le type prédictif par défaut, le profil « décisions automatisées » fait apparaître les formulaires ISO dans « may also apply » (le mot « réponses » de leur définition), et non dans « would exclude it ».

### 6.2 Table de pertinence branche × profil

Trois niveaux : **principale** (exposition directe et fréquente), **secondaire** (exposition réelle mais moins typique), **hors champ** (la branche ne répond pas à ce risque). La table est un **jugement éditorial**, publié avec ses justifications. Elle doit être relue par un courtier ou un souscripteur avant d'être présentée comme vérifiée.

| Profil | RC G | D&O | E&O | Cyber |
|---|---|---|---|---|
| Chatbot service client | principale | secondaire | principale | principale |
| Marketing généré par IA | principale | hors champ | secondaire | secondaire |
| IA intégrée à un produit | principale | hors champ | principale | secondaire |
| Décisions automatisées | secondaire | principale (D&O / EPL) | principale | secondaire |
| Stratégie IA aux investisseurs | hors champ | principale | hors champ | hors champ |

Justifications, une ligne par case :

**Chatbot service client**
- RC G, principale : la garantie B couvre la diffamation et l'atteinte à la vie privée causées par les propos du chatbot.
- D&O, secondaire : une réclamation contre l'entité pour des engagements pris en son nom est possible, mais rare.
- E&O, principale : un mauvais conseil donné au client par le chatbot est une faute professionnelle.
- Cyber, principale : un chatbot peut divulguer des données personnelles ou être manipulé pour le faire.

**Marketing généré par IA**
- RC G, principale : atteinte publicitaire, contrefaçon de droits d'auteur dans une publicité.
- D&O, hors champ : pas de réclamation de gestion typique.
- E&O, secondaire : surtout pour les agences et prestataires de contenu.
- Cyber, secondaire : la RC média de certaines polices cyber couvre les contenus publiés.

**IA intégrée à un produit**
- RC G, principale : la RC produits couvre les dommages corporels et matériels causés par le produit.
- D&O, hors champ : relève du profil investisseurs si l'entreprise communique sur ce produit.
- E&O, principale : l'E&O technologique couvre le défaut de performance d'un produit ou service.
- Cyber, secondaire : faille ou fuite de données passant par le produit.

**Décisions automatisées**
- RC G, secondaire : dommage corporel ou matériel causé par un équipement automatisé.
- D&O / EPL, principale : la discrimination à l'embauche relève de l'EPL ; seules les clauses visant **epl** sont comptées.
- E&O, principale : une décision de crédit ou une recommandation erronée pour un client.
- Cyber, secondaire : traitement de données personnelles et sanctions au titre de lois sur l'IA.

**Stratégie IA communiquée aux investisseurs**
- RC G, hors champ : pas de dommage corporel, matériel ou publicitaire.
- D&O, principale : actions d'actionnaires pour *AI-washing*, cœur du risque IA en D&O.
- E&O, hors champ : pas de prestation à un client.
- Cyber, hors champ. Cas limite non couvert par le corpus : la RC fiduciaire, si l'IA sert à gérer un plan de retraite.

### 6.3 Résultats possibles, pour un assureur sur une branche

| Résultat affiché | Condition |
|---|---|
| *Outside this line's scope — not counted* | Profil hors champ pour la branche : branche grisée, sans décompte. Elle n'est comptée ni comme zéro, ni comme une exclusion, et la légende le dit. |
| *Would exclude it* | Une exclusion s'applique et aucune de ses exceptions ne vise le profil. |
| *Would cover it only partly* | Clause conditionnelle, ou exception sous condition qui vise le profil. |
| *Would cap it* | Sous-limite qui s'applique. |
| *Would carve it back* | Exclusion déclenchée, mais une exception sans condition vise le profil. |
| *May also apply* | Déclenchée seulement selon la portée potentielle ou une portée non précisée. Compté à part. |
| *Not triggered* | Aucune clause de l'assureur ne vise ce profil. Cela ne signifie pas que l'usage est garanti. |

Une branche **secondaire** affiche en plus la mention « Secondary exposure for this use ».

**Exceptions applicables à un profil :** **titres**, **actionnaires** et **actionnaires_sous_condition** visent le profil « Stratégie IA communiquée aux investisseurs » (les actions collectives pour *AI-washing* sont des réclamations sur titres ou d'actionnaires). **garantie_A** ne vise aucun profil, puisque le point de vue est celui de l'entreprise ; elle est seulement signalée dans le détail de la clause.

## 7. Cas de référence

Ces cas servent d'exemples dans la consigne du LLM. Ils reposent sur des formulaires lus (niveau A), sauf mention.

| Clause | Catégorie | Portée littérale | Portée potentielle | Exceptions | Déclencheurs | Garanties |
|---|---|---|---|---|---|---|
| Berkley PC 51380 (absolue) | exclusion | toute_ia | toute_ia | — | 1 à 7 | do, epl, fiduciaire |
| Berkley PC 51381 | exclusion | toute_ia | toute_ia | garantie_A | 1 à 7 | do, epl, fiduciaire |
| Berkley PC 51382 | exclusion | toute_ia | toute_ia | titres, actionnaires | 1 à 7 | do, epl, fiduciaire |
| Cincinnati ML 3019 | exclusion | ia_generative | toute_ia | actionnaires_sous_condition, garantie_A | 1 à 7 | do |
| ISO CG 40 47 | exclusion | ia_generative | toute_ia | — | 1, 2, 3, 4, 7 | — |
| ISO CG 40 48 | exclusion | ia_generative | toute_ia | — | 1, 2, 3, 4, 7 | — |
| Chubb, événements généralisés (niveau C) | conditionnelle | non_precisee | non_precisee | — | selon la source | — |
| QBE, détournement d'accès à des modèles (niveau C) | sous-limite | non_precisee | non_precisee | — | selon la source | — |

Résultats attendus, qui serviront de tests :
- **Profil « stratégie IA aux investisseurs », D&O** : Berkley PC 51380 et 51381 *would exclude it* ; PC 51382 *would carve it back* ; Cincinnati ML 3019 *would cover it only partly*.
- **Profil « décisions automatisées », type prédictif, D&O / EPL** : seules les clauses Berkley comptent (elles visent l'EPL) ; Cincinnati n'est pas compté (pas d'EPL).
- **Profil « décisions automatisées », type prédictif, RC G** : branche secondaire ; les formulaires ISO et ceux qui reprennent leur définition passent dans *may also apply*.

## 8. Vérification humaine (V2)

Le pilote publie des classifications faites par un LLM, sans relecture humaine. Une version suivante pourra ajouter :
- un étiquetage humain indépendant, fait avant de voir les réponses du LLM, puis la mesure de l'accord (kappa, matrice de confusion) ;
- ou, à défaut, une relecture clause par clause, avec le taux de correction ;
- la relecture de la table de pertinence (6.2) par un courtier ou un souscripteur.

## 9. Journal des règles

| Date | Règle | Statut |
|---|---|---|
| 17/11/2026 | R1 : catégorie « exclusion » malgré les exceptions ; exceptions enregistrées à part et appliquées par le simulateur ; « conditionnelle » rare = convention de classement | validée |
| 17/11/2026 | R2 : deux champs de portée ; ambiguïté déduite et affichée ; simulateur en lecture stricte, lecture large comptée à part ; contrôle sur tout le corpus | validée |
| 17/11/2026 | Définition ISO : portée littérale générative, potentielle « toute IA » (« réponses ») ; vaut pour les clauses qui la reprennent | validée |
| 17/11/2026 | R3 : clause à liste / clause générique ; générique en D&O, E&O, Cyber → 1 à 7 ; en RC G → 1, 2, 3, 4, 7 | validée |
| 17/11/2026 | Type d'IA par profil avec sélecteur ; type agentique ; règles d'application (6.1) | validée |
| 17/11/2026 | Table de pertinence à trois niveaux, avec justifications (6.2) | validée, relecture externe à faire |
| 17/11/2026 | EPL distincte de la D&O : champ « garanties » ; matrice à quatre colonnes, colonne « D&O / EPL » dans le simulateur | validée |
| 26/11/2026 | Pas d'étiquetage humain dans le pilote ; classifications du LLM affichées comme non relues ; vérification humaine en V2 | validée |
| 26/11/2026 | Clauses non adoptées classées ; statut issu des données prioritaire à l'affichage et exclu du décompte du simulateur | validée |

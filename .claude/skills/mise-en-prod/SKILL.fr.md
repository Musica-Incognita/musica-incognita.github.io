---
name: mise-en-prod
description: Mise en production d'une version majeure ou mineure de Musica Incognita (x.Y.0) - documentation, journal des versions, tests, captures, fusion de la branche de version dans main, tag, vérification du site en ligne, suppression de la branche. À utiliser dès que l'utilisateur dit « mets en prod », « mise en prod », « livre », « publie » ou « sors » une version (« mets la v3 en prod »), ou demande de fusionner une branche de version dans main.
---

# Mise en production d'une version

*[English](SKILL.md) · Français*

Argument facultatif : la version ou la branche (`3.0`, `v3`). Sans argument : la branche de version en cours. Parler à
l'utilisateur dans sa langue.

## Règles

- Une version majeure (X) ou mineure (Y) naît **seulement** de la fusion d'une branche de version dans `main`, avec un tag
  annoté `vX.Y.0` **sur le commit de fusion**. Le troisième chiffre compte seul les commits suivants : jamais de tag pour lui.
- La demande de mise en prod vaut accord pour toute la suite, sans redemander : commits de préparation, push de la
  branche, fusion, tag de cette version (déplacé de force si la version n'a jamais été en ligne), push de `main`,
  suppression de la branche de version, en local et sur GitHub. Pour rien d'autre : ni force-push de `main`, ni autre
  branche, ni autre tag.
- L'ordre compte : une étape en échec arrête la suite. La branche n'est supprimée qu'une fois le site vérifié en ligne.
- S'arrêter et demander si : plusieurs branches ou numéros de version sont possibles ; des changements non committés ne
  viennent pas de cette session ; un conflit avec `main` demande un choix ; un échec ne se corrige qu'en changeant un
  comportement voulu ; le tag `vX.Y.0` est déjà dans `main` (version déjà livrée).
- Ne jamais affaiblir un test ni contourner un contrôle pour livrer.

Suivre les étapes avec une liste de tâches. `B` = branche, `V` = `vX.Y.0`.

## 1. Point de départ

```sh
git status --short && git branch -a && git fetch origin
git log --oneline B..origin/main         # commits de main absents de la branche
git merge-base --is-ancestor V origin/main && echo "déjà livrée"
grep -n "^## " CHANGELOG.fr.md | head -3  # version annoncée
```

Si `main` a avancé : `git merge origin/main` dans la branche, avant tout le reste.

## 2. Documentation, en anglais et en français

L'anglais est la référence (`X.md`) ; chaque document existe aussi en français (`X.fr.md`), avec la même structure et le
même contenu. Relire les documents face à ce que la version change (`git diff --stat origin/main...B`, section du
journal), et corriger **les deux versions** de chacun :

- `README` : vérifier un par un les chiffres (artistes, sous-genres, familles, pays : `stats` de `data/db.json`), les
  langues, les adresses, les filtres, les fonctions, les commandes et l'arborescence ;
- `docs/` : `README`, `data`, `api` (et `VERSION` dans `scripts/api.py` si le format change), `languages`, `classical`, `classical-api`,
  `rankings-wanted`, `design-system/` ;
- `CLAUDE` : fichiers, commandes, chiffres, règles ; et ce skill si la marche à suivre change ;
- page « À propos » et page de l'API du site, dans chaque langue de l'interface (`src/i18n/`).

Chercher les restes : anciennes adresses, anciens noms de scripts, options retirées. Ne jamais toucher à la ligne
« Made with ♥ and Claude Code » du pied de page.

## 3. Journal des versions

`CHANGELOG.md` (anglais) et `CHANGELOG.fr.md` (français), mêmes entrées dans le même ordre :

- titre « Non publié : X.Y.0 (branche …) » / « Unreleased: X.Y.0 (… branch) » → `## X.Y.0 (AAAA-MM-JJ)`, date du jour ;
- relire `git log --oneline origin/main..B` : chaque évolution visible y figure, en bref, et rien n'y est annoncé qui ait
  été retiré depuis ;
- vérifier les chiffres cités.

## 4. Images et captures

```sh
python3 scripts/make.py images     # images d'aperçu : chiffres clés à jour
python3 scripts/make.py captures   # docs/design-system/screenshots/ et docs/screenshots/
```

**Regarder** les captures (outil Read), surtout celles des README : page entière, bonne langue, bon thème, rien de cassé.
Une page ou une fonction nouvelle mérite sa capture : l'ajouter à `CAPTURES` (`scripts/captures.py`) et au tableau de
`docs/design-system/README.md` (et `README.fr.md`) ; celles du site classique sont montrées dans `docs/classical.md` (et `classical.fr.md`).

## 5. Contrôles

```sh
python3 scripts/check.py; echo "code $?"   # vérification complète, jamais --fast ; environ 4 minutes
```

Continuer seulement si le code de sortie est **0** (l'absence de « FAIL » ne suffit pas). Relire aussi
`data/reports/build-warnings.txt`.

Ensuite tester les **quatre cas** sur le site servi en local : Musica Incognita et Musica Incognita Classique, chacun sur ordinateur (largeur 1400)
et sur mobile (largeur 400). Dans chacun, ouvrir l'accueil et chaque page que la version modifie, et les regarder. Un changement présent sur un
seul des deux sites doit être voulu.

Puis committer la préparation, en français, un commit par sujet, et vérifier que
`git status --short` est vide.

## 6. Fusion, tag, publication

```sh
git push origin B
git switch main && git pull --ff-only origin main
git merge --no-ff B -m "Version X.Y.0 : <résumé en une ligne>" -m "<liste courte des évolutions, et lignes d'attribution>"
git diff --stat B                                    # vide : main a exactement le contenu contrôlé
git tag -f -a V -m "Version X.Y.0 : <même résumé>"   # sur le commit de fusion
git describe --tags --long --match 'v[0-9]*'         # vX.Y.0-0-g…
git push --atomic origin main +refs/tags/V           # ensemble : la construction lit le tag pour afficher la version
```

## 7. Vérification du site en ligne

```sh
python3 scripts/verify_live.py; echo "code $?"   # publication GitHub, version et commit servis, pages, API
```

Le lancer en tâche de fond (jusqu'à 15 minutes). Code 0 exigé. Regarder aussi une ou deux pages touchées par la version.

En cas d'échec, garder la branche :

- publication refusée (l'ancien site reste en ligne) : lire le journal (`gh run view … --log-failed`), corriger sur `B`,
  refaire l'étape 5, puis l'étape 6 (nouvelle fusion, tag déplacé dessus) ;
- site en ligne mais cassé : prévenir tout de suite l'utilisateur et proposer soit un correctif, soit le retour en arrière
  (`git revert -m 1 <fusion>`). Le retour en arrière demande son accord.

## 8. Suppression de la branche

Seulement après l'étape 7 réussie :

```sh
git merge-base --is-ancestor B origin/main && git branch -d B && git push origin --delete B
git fetch --prune origin && git branch -a
```

`git branch -d`, jamais `-D` : son refus signale un commit non fusionné.

## 9. Compte rendu

Mettre à jour la mémoire du projet (branche livrée, tag désormais fixe : ne plus le déplacer). Puis dire à
l'utilisateur, en quelques lignes : version en ligne et adresse, résultat des contrôles, documents mis à jour, branche
supprimée, et ce qui a été laissé de côté.

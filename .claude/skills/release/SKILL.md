---
name: release
description: Release of a major or minor version of Musica Incognita (x.Y.0) - documentation, changelog, tests, screenshots, merge of the version branch into main, tag, verification of the online site, deletion of the branch. Use it as soon as the user says "mets en prod", "mise en prod", "livre", "publie", "sors", "release" or "ship" a version ("mets la v3 en prod"), or asks to merge a version branch into main.
---

# Releasing a version

Optional argument: the version or the branch (`3.0`, `v3`). Without an argument: the current version branch. Talk to the
user in their language.

## Rules

- A major (X) or minor (Y) version comes **only** from merging a version branch into `main`, with an annotated `vX.Y.0`
  tag **on the merge commit**. The third number counts the following commits by itself: never a tag for it.
- The request to release counts as agreement for everything that follows, without asking again: preparation commits, push
  of the branch, merge, tag of this version (moved by force if the version has never been online), push of `main`,
  deletion of the version branch, locally and on GitHub. For nothing else: no force-push of `main`, no other branch, no
  other tag.
- Order matters: a failed step stops what follows. The branch is deleted only once the site has been verified online.
- Stop and ask if: several branches or version numbers are possible; uncommitted changes do not come from this session; a
  conflict with `main` requires a choice; a failure can only be fixed by changing an intended behaviour; the `vX.Y.0` tag
  is already in `main` (version already released).
- Never weaken a test or get around a check in order to release.

Follow the steps with a task list. `B` = branch, `V` = `vX.Y.0`.

## 1. Starting point

```sh
git status --short && git branch -a && git fetch origin
git log --oneline B..origin/main         # commits in main missing from the branch
git merge-base --is-ancestor V origin/main && echo "already released"
grep -n "^## " CHANGELOG.md | head -3    # version announced
```

If `main` has moved on: `git merge origin/main` into the branch, before anything else.

## 2. Documentation, in English and in French

English is the reference; every document also exists in French (`docs/X.md` and `docs/fr/X.md`, `README.md` and `README.fr.md`), with the same structure and the same
content. Read the documents against what the version changes (`git diff --stat origin/main...B`, changelog section), and
correct **both versions** of each:

- `README`: check the figures one by one (artists, subgenres, families, countries: `stats` in `data/db.json`), the
  languages, the addresses, the filters, the features, the commands and the file tree;
- `docs/`: `README`, `data`, `api` (and `VERSION` in `scripts/api.py` if the format changes), `languages`, `classical`, `classical-api`,
  `rankings-wanted`, `design-system/`;
- `CLAUDE.md` (English only): files, commands, figures, rules; and this skill if the procedure changes;
- the site's “About” and API pages, in every language of the interface (`src/i18n/`).

Look for leftovers: old addresses, old script names, removed options. Never touch the “Made with ♥ and Claude Code” line
in the footer.

## 3. Changelog

`CHANGELOG.md` (English) and `CHANGELOG.fr.md` (French), same entries in the same order:

- title “Unreleased: X.Y.0 (… branch)” / « Non publié : X.Y.0 (branche …) » → `## X.Y.0 (YYYY-MM-DD)`, today's date;
- read `git log --oneline origin/main..B` again: every visible change is there, in brief, and nothing is announced that
  has since been removed;
- check the figures quoted.

## 4. Images and screenshots

```sh
python3 scripts/make.py images     # preview images: up-to-date key figures
python3 scripts/make.py screenshots   # docs/design-system/screenshots/ and docs/screenshots/
```

**Look at** the screenshots (Read tool), especially those of the READMEs: whole page, right language, right theme, nothing
broken. A new page or feature deserves its own screenshot: add it to `SCREENSHOTS` (`scripts/screenshots.py`) and to the table
in `docs/design-system/README.md` (and its version in `docs/fr/`); those of the classical site are shown in `docs/classical.md` (same).

## 5. Checks

```sh
python3 scripts/check.py; echo "code $?"   # complete check, never --fast; about 4 minutes
```

Continue only if the exit code is **0** (the absence of “FAIL” is not enough). Also read
`data/reports/build-warnings.txt`.

Then test the **four cases** on the site served locally: Musica Incognita and Musica Incognita Classical, each on desktop (width 1400)
and on mobile (width 400). In each one, open the home page and every page the version changes, and look at them. A change present on one
site only must be intended.

Then commit the preparation, in English, one commit per subject, and check that
`git status --short` is empty.

## 6. Merge, tag, publication

```sh
git push origin B
git switch main && git pull --ff-only origin main
git merge --no-ff B -m "Version X.Y.0: <one-line summary, in English>" -m "<short list of changes, and attribution lines>"
git diff --stat B                                    # empty: main has exactly the checked content
git tag -f -a V -m "Version X.Y.0: <same summary>"  # on the merge commit
git describe --tags --long --match 'v[0-9]*'         # vX.Y.0-0-g…
git push --atomic origin main +refs/tags/V           # together: the build reads the tag to display the version
```

## 7. Verifying the online site

```sh
python3 scripts/verify_live.py; echo "code $?"   # GitHub publication, version and commit served, pages, API
```

Run it in the background (up to 15 minutes). Exit code 0 required. Also look at one or two pages changed by the version.

If it fails, keep the branch:

- publication refused (the old site stays online): read the log (`gh run view … --log-failed`), fix it on `B`,
  do step 5 again, then step 6 (new merge, tag moved onto it);
- site online but broken: tell the user straight away and suggest either a fix or going back
  (`git revert -m 1 <merge>`). Going back requires their agreement.

## 8. Deleting the branch

Only after step 7 has succeeded:

```sh
git merge-base --is-ancestor B origin/main && git branch -d B && git push origin --delete B
git fetch --prune origin && git branch -a
```

`git branch -d`, never `-D`: its refusal signals an unmerged commit.

## 9. Report

Update the project memory (branch released, tag now fixed: no longer move it). Then tell the user, in a few lines: version
online and address, result of the checks, documents updated, branch deleted, and anything left aside.

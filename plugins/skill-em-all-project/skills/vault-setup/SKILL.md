---
name: vault-setup
description: Set up a project's folder in the owner's central docs vault (techne-vault, from DOCS_REPO) and link it - six standard folders, a row in the vault README with the project's code repos (one or several) and its GitHub Project board, and a pointer in each repo's CLAUDE.md. For a project already under way, it also migrates the repos' existing docs (README, docs/, ADRs) into the vault, reformatted and reclassified, file by file with the user's OK. Creates the vault if missing. Use whenever the user wants to add, link or attach a project to the vault or docs repo, set up its docs folder, add another code repo to a project, or move a repo's docs into the vault ("lie ce projet au vault", "range la doc de ce repo dans techne-vault", "set up the vault for my-app", "on a un projet en cours, crée sa doc"). Not for filing a new decision, doc or asset into a set-up project (that is vault-capture), or for creating a brand-new project's repo and board (that is project-setup).
---

# vault-setup

Give a project its place in the docs vault, link it to its code repos and board, and bring its existing docs in. A project can span several code repos (an API and a web app, say): they share one vault folder, because the product, the decisions and the brand are the same project. The vault is one private repo holding the docs of all the owner's projects, one folder per project; it feeds Techné, a studio for Product Engineers. Its rules (folders, types, frontmatter, statuses, full-path wikilinks) are in `assets/vault-README.md`, which becomes the vault's root README: read it before writing any vault document.

Everything is done by `scripts/vault_setup.py` (`uv run <skill-dir>/scripts/vault_setup.py <command> --help`). Each command prints its plan and writes nothing unless `--yes` is given. The owner wants to stay in control: show every plan, wait for the go-ahead, then run the same command with `--yes`. Nothing in the vault is ever overwritten: existing folders, rows and documents are kept and only what is missing is added; the only edit to an existing document is marking it `superseded` when a new one replaces it.

Everything written to the vault and the code repo is in English, even when the user speaks French.

## 1. Identify the project, its repos and the vault

- **Project already under way:** ask which code repos belong to this project (`owner/name`, one or several), because the links are permanent. Propose the repos you can see (the current folder's `origin`, other repos open in this session) as candidates and let the user confirm, remove or add; never pick for them, even when only one repo is in sight. Then the project folder name: with one repo, it takes the repo's name unless the user picks another kebab-case name; with several, propose a kebab-case name (often what the repos share, e.g. `room-booking` for `room-booking-api` and `room-booking-web`) and let the user confirm.
- **Adding a repo to a project already in the vault** (a new front end, a split service): same flow with the existing folder name; `init` adds the repo to the project's row and keeps the rest.
- **No code repo yet** (a project that is only an idea): the folder needs just a kebab-case name; repos can be linked later by running `init` again with `--repo`.
- **The vault** comes from `DOCS_REPO` (`owner/name`). If the user has a local clone of it, pass `--vault-dir` so their clone is used; otherwise a temporary clone is used.
- **No vault yet** (`DOCS_REPO` unset): explain in two lines what it is (one private repo for the docs of all their projects, one folder per project, code repos link to it), then let them choose to create it now (`--create-vault`, default name `techne-vault`, any kebab-case name works) or stop. Create it only on an explicit yes: it becomes the home of all their future docs. If `DOCS_REPO` is set but unreachable, do not offer to create one: it is probably a typo or an access problem.

## 2. Create the project's folder

```bash
uv run <skill-dir>/scripts/vault_setup.py init --project <name> --repo <owner/name> [--repo <owner/name> ...]
```

Give `--repo` once per code repo. The plan lists what is missing and will be added: the six folders (each with a `.gitkeep`), the project's row in the README's Projects table (or the repos added to an existing row), and, for a new vault, the vault and its README. The board linked to the code repos is found automatically when there is exactly one; with several, the plan lists them and you ask which one (`--board URL`); with none, there is no board link and you propose nothing. Show the plan and every `WARNING`, wait for the go-ahead, then re-run with `--yes`. If the vault was created, pass on the `export DOCS_REPO=...` line for the user's shell profile.

## 3. Bring the existing docs in (project under way)

```bash
uv run <skill-dir>/scripts/vault_setup.py scan --repo <owner/name>     # or --repo-dir <local clone>
```

Run the scan for each repo being linked now (a repo already migrated earlier needs no second pass). It lists the docs it found, with a hint of where each could go, and the files that stay in the code repo. Hints come from paths only: read every candidate before proposing anything. Then read `references/doc-formats.md` and propose the migration as one table for all the repos (source as `owner/name:path`, vault document, type, action: reformat, split, merge, extract or skip with the reason). With several repos, look for overlap: two READMEs often describe the same product, so merge them into one vault document rather than filing near-duplicates. Old docs are often organized and formatted differently, so reclassify by content and rewrite each document in the vault's format; never copy one as is.

Go file by file: show the full text of each new document (frontmatter included, `created`/`updated` dates set) and wait for the user's OK or corrections before writing it. Save the approved documents to a temporary folder, then:

```bash
uv run <skill-dir>/scripts/vault_setup.py write --project <name> --file /tmp/x/adr.md=decisions/0001-use-redis.md [--file ...]
```

`write` checks names and frontmatter against the vault rules and refuses to overwrite. Fix any `BLOCKED` line yourself and re-run the plan. With `--yes`, it commits the approved documents in one commit. The originals stay untouched in the code repo; mention that the user can delete them there once they are happy.

## 4. Point each code repo to the vault

```bash
uv run <skill-dir>/scripts/vault_setup.py pointer --project <name> --repo <owner/name>
```

Run it once per repo linked now, so an agent working in any of them finds the project's docs. It adds a short Documentation section to the repo's `CLAUDE.md` (or `AGENTS.md` if that is the only one), so agents write the docs in the vault instead of the repo and, at the end of a task where a real decision was made, propose filing it with `vault-capture`. If the repo already has an older version of the section, the plan shows its update. For a project under way this goes through a pull request (default), because the repo has a life of its own; for a repo created moments ago by `project-setup`, use `--direct`. Show the section, wait for the go-ahead, then `--yes`.

## 5. Report

Give the links the script printed (vault folder, documents, pull request), every `WARNING`, and what was skipped. On `BLOCKED`, say what blocks and the fix the script gives; nothing was written. On `FAILED`, pass on the error and the `HINT`, and say what was already done (each command commits on its own, so earlier steps stay). If your environment refuses to run the script or reach GitHub, say so and that nothing was written; do not work around it with other commands.

# vault-setup

Give a project its place in your central docs vault (`techne-vault` by default) and link it: six standard folders, a row in the vault README with the code repo and its board, and a pointer to the vault in the code repo's `CLAUDE.md`. For a project already under way, it also brings the repo's existing docs into the vault, reformatted and reclassified, one file at a time with your OK. It never overwrites anything in the vault.

## When it triggers

- "lie ce projet au vault"
- "on a un projet en cours, je voudrais qu'il ait sa place dans le vault"
- "range la doc existante de ce repo dans techne-vault"
- "set up acme in the vault, no code repo yet"

## What it does

1. **Asks which code repo to link** (`owner/name`) for a project under way, instead of guessing from the current folder. A project with no code repo yet only needs a kebab-case name. The vault comes from `DOCS_REPO`; without one, the skill explains what the vault is and offers to create it (private, `techne-vault` by default), only on your explicit yes.
2. **Creates the project's folder** (plan first, then your go-ahead): `product/`, `architecture/`, `decisions/`, `guides/`, `brand/`, `metrics/`, each with a `.gitkeep` until its first document. If the folder already exists, only what is missing is added. The project gets a row in the vault README's Projects table with its code repo and, when exactly one GitHub Project is linked to the repo, its board (several: you pick; none: no link, nothing proposed). A new vault gets the root README, which holds all the vault rules.
3. **Brings the existing docs in** (project under way): scans the repo (README, `docs/`, ADRs, diagrams), reads each file, and proposes a migration table. Docs are reclassified by content and rewritten in the vault's formats (MADR for decisions, arc42 for architecture, Diátaxis for guides, the metadata schema everywhere): a mixed notes file can be split, scattered pieces merged. You see the full text of each new document before it is written. The originals stay in the code repo; you delete them when you are happy.
4. **Points the code repo to the vault**: a short Documentation section in `CLAUDE.md` (or `AGENTS.md`), through a pull request for a project under way, or a direct commit for a repo just created by `project-setup`.
5. **Reports** the links, warnings and anything skipped.

## The vault's rules

The vault README that this skill writes ([`assets/vault-README.md`](assets/vault-README.md)) is the reference for every document in the vault: layout, file names, the five required properties (`type`, `project`, `status`, `created`, `updated`), the closed list of types per folder, the status vocabulary (`draft`, `active`, `superseded`, `archived`), full-path wikilinks (`[[acme/decisions/0001-use-postgres]]`) and the relations `related`, `based_on`, `supersedes`. When a new document supersedes another, the older one is marked `superseded` automatically.

## Requirements

| Requirement | Why |
| --- | --- |
| `git` | The vault and code repo are edited in git clones. |
| `gh`, signed in with the `repo` scope (`read:project` to find the board) | Clones, vault creation, pushes, the pointer pull request. `gh auth refresh -s repo,read:project`. |
| [uv](https://docs.astral.sh/uv/) | Runs `scripts/vault_setup.py` (PyYAML is installed on the fly). |
| `DOCS_REPO` (environment variable) | `owner/name` of your vault. Optional: without it, the skill offers to create one. |

## Files

- `SKILL.md`: instructions for the agent.
- `scripts/vault_setup.py`: five commands, each printing its plan unless `--yes` is given (`uv run scripts/vault_setup.py --help`):
  - `init` creates the project's folder, its Projects row, and the vault with `--create-vault`;
  - `scan` lists the docs already in a code repo (read-only);
  - `list` lists a project's docs in the vault and the next ADR number (read-only);
  - `write` adds reformatted docs after checking their names and frontmatter, and refuses to overwrite;
  - `pointer` adds the Documentation section to the code repo's `CLAUDE.md`, or updates an older version of it. The section also asks agents to propose filing real decisions with `vault-capture` at the end of a task.
  `--vault-dir` works on your local clone of the vault (only the files the script adds are committed); `--no-push` commits without pushing.
- `assets/vault-README.md`: the vault's root README and rules.
- `references/doc-formats.md`: how existing docs are reclassified and rewritten (MADR, arc42, Diátaxis, product, brand, metrics).
- The script, `assets/vault-README.md` and `references/doc-formats.md` are copies shared with `vault-capture`. Their single source is `plugins/skill-em-all-project/shared/vault/`: edit it there, then run `uv run scripts/sync_shared.py`.
- `evals/`: test prompts (asks which repo to link, migrates existing docs, keeps an existing folder).

## Clean up

Nothing after a normal run. After a test: delete the project's folder from the vault and its row in the README's Projects table, close the `vault-pointer` pull request and delete its branch in the code repo.

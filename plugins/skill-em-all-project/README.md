# skill-em-all-project

Skills for starting and running a project, whatever its stack. Enable this domain everywhere you start new work: it sets up the workspace of a new project (code repo, task board, docs folder) so the next steps have a place to land, and gives any project, new or under way, its folder in the central docs vault, and files decisions and assets into it as you work.

## Install

```bash
claude plugin marketplace add JSharles/skill-em-all   # once per machine
claude plugin install skill-em-all-project@skill-em-all
```

Other agents: `npx skills add JSharles/skill-em-all`.

## Skills

| Skill | What it does |
| --- | --- |
| [`project-setup`](skills/project-setup/README.md) | Sets up a brand-new project from a repo name and a one-line idea: private GitHub repo with a README, private GitHub Project board (Backlog, In Progress, Review, Done) linked to it, the project's folder in your docs vault (set up exactly like `vault-setup` does, pointer in `CLAUDE.md` included), and a local clone. Preview first, one validation. |
| [`vault-setup`](skills/vault-setup/README.md) | Gives a project its folder in the docs vault (six standard folders, a row with its code repos and board in the vault README) and points each repo's `CLAUDE.md` to it. A project can span several repos. For a project under way, migrates its existing docs into the vault, reformatted and reclassified, file by file with your OK. Creates the vault if needed. Never overwrites. |
| [`vault-capture`](skills/vault-capture/README.md) | Files decisions, guides, product docs and graphic assets into the project's vault folder, in the vault's formats (MADR, arc42, Diátaxis) with frontmatter and links to related docs. On demand, or at the end of a task where a real decision was made. Short list first, full text next, nothing written without your OK. |

## Shared choices

- **Docs live in one private central docs repo**, one folder per project, named in the `DOCS_REPO` environment variable (`techne-vault` by default, any name works). Code repos link to it and never duplicate it. Without one, `project-setup` and `vault-setup` explain it and offer to create it (if you decline, no docs are created). `vault-setup` sets up each project's folder in it: `product/`, `architecture/` (arc42), `decisions/` (MADR), `guides/` (Diátaxis), `brand/`, `metrics/`, with one README at the vault root holding the rules (types, frontmatter, statuses, full-path wikilinks).
- **The vault's rules, formats and script are shared** by `project-setup`, `vault-setup` and `vault-capture`. Their single source is `shared/vault/`, copied into each skill by `uv run scripts/sync_shared.py` (CI checks the copies).
- Everything written to GitHub is in English.

## Requirements

- The GitHub CLI (`gh`), signed in with the `repo` and `project` scopes: `gh auth refresh -s repo,project`.
- `git`.
- [uv](https://docs.astral.sh/uv/) to run the Python script (no other install).
- `DOCS_REPO=<owner>/<name>` in your environment (for example in your shell profile).

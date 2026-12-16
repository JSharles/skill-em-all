---
name: project-setup
description: Set up the workspace of a brand-new project on GitHub in a few minutes, from just a repo name and a one-line idea, which may be fuzzy - a private code repo with a README, a private GitHub Project board (Backlog, In Progress, Review, Done) linked to it, and the project's folder in the owner's docs vault (via vault-setup), then a local clone. Use whenever the user wants to start, bootstrap, kick off, initialize or create a new project, repo or product idea from scratch ("bootstrap a project", "new project for a client", "crée-moi un nouveau projet", "on démarre un projet"), even mid-meeting with only a name. Not for adding things to an existing repo, writing a product brief, or scaffolding code.
---

# project-setup

Create everything a brand-new project needs before any work starts, and nothing more: a private code repo, a task board, and the project's folder in the docs vault. The owner often runs this in the middle of a client meeting, with only a name and a vague idea, so speed and zero surprises matter more than completeness. Clarifying the product comes later, in other skills.

## What it does not do

No starter code, stack choice, license or `.gitignore`. No brief and no product questions. No issues or cards on the board. No existing project or repo: if the name is taken, stop. If the user asks for one of these, say it is out of this skill's scope.

## 1. Ask for the two inputs

Ask explicitly for both, even if the user's message seems to suggest them, because a name guessed from a sentence ends up as a permanent repo URL:

- **Repo name**, in kebab-case (`room-booking`). If the user gives a name that is not kebab-case, propose the kebab-case version in the preview.
- **Description**, one or two sentences. The idea may be fuzzy; take it as it is and do not ask follow-up questions about it.

Ask nothing else. If the user already gave both clearly ("repo `x`, description: ..."), go straight to the preview.

Everything written to GitHub is in English, even when the user speaks French. If the description is in another language, translate it faithfully: keep its meaning and its vagueness, add nothing.

## 2. Preview, then one validation

Run the script without `--yes`; it creates nothing, checks everything (gh sign-in and scopes, name free, vault reachable, local folder) and prints the plan:

```bash
uv run <skill-dir>/scripts/setup_project.py --name <repo-name> --description "<English description>"
```

`<skill-dir>` is this skill's base directory. The vault comes from the `DOCS_REPO` environment variable (`owner/name`).

The vault part is not done by this skill's own logic: the script runs its bundled copy of vault-setup's script (`scripts/vault_setup.py`, with the vault rules in `assets/vault-README.md`), so a new project gets exactly what `vault-setup` gives any project: six empty folders, a row in the vault README's Projects table, and a pointer in the code repo's `CLAUDE.md`. Never write a `README.md` or any other document into the project's vault folder: the vault has one README, at its root.

Show the user the plan: repo name, English description (with the original if you translated it), what will be created, and every `WARNING`. Then wait for their go-ahead. Nothing may be created before it: an aborted setup must leave no trace. If they correct the name or the description, run the preview again with the new values.

If the plan says `BLOCKED`, tell the user what blocks and the exact fix the script gives, and stop there. The common blockers are access problems: `gh` not installed, no GitHub account signed in, or a token without the `repo` and `project` scopes. The user cannot see the script's output, so spell it out: nothing was created, here is the command to run, then ask me again.

A `WARNING` that the token's permissions cannot be checked (fine-grained or app tokens) means creation may still be refused by GitHub. Say so in the preview, so the user can switch to `gh auth login -s repo,project` before validating.

If your own environment refuses to run the script (a permission prompt the user declined, a sandbox, no network access to GitHub), do not work around it with other commands: tell the user that this agent is not allowed to create repos here, that nothing was created, and what it would need (running `gh` with network access to github.com).

If `DOCS_REPO` is unset, the user may not know what the vault is. Explain it in two lines in the preview: one private repo that holds the technical and product docs of all their projects, one folder per project, so code repos link to it instead of duplicating docs. Then let them choose:

- **Create it now:** ask for its name, suggesting the default `techne-vault` (the name Techné, a studio for Product Engineers built around Claude Code, looks for; any other name works), and run the preview again with `--create-vault <name>`. vault-setup creates it, private, with the README holding the vault's rules, in the same validated run; the script prints the `export DOCS_REPO=...` line; tell the user to add it to their shell profile so the next projects use it.
- **Decline:** no docs are created anywhere, and setup continues with the repo and the board. Tell them they can create the vault and the project's folder later with the `vault-setup` skill.

Only create the vault when the user picks it explicitly: it becomes the home of all their future docs, so it is their decision, not a side effect. If `DOCS_REPO` is set but not reachable, do not offer to create it (it is probably a typo or an access problem): say so; setup continues without docs, and the user runs `vault-setup` once it is fixed.

## 3. Create

After the go-ahead, run the same command with `--yes`, from the folder where the user wants the clone (the current folder by default, or pass `--dest`):

```bash
uv run <skill-dir>/scripts/setup_project.py --name <repo-name> --description "<English description>" --yes
```

The script creates, in order: the private code repo with a README linking to the project's vault folder; a private GitHub Project named after the repo, linked to it, with the Status columns Backlog, In Progress, Review, Done and a Board view, left empty; the project's folder in the vault (`vault_setup.py init`: six folders with a `.gitkeep`, the project's row with repo and board in the vault README, committed straight to the vault's default branch); the vault pointer in the new repo's `CLAUDE.md` (`vault_setup.py pointer --direct`, committed straight to `main`, since the repo is minutes old); then the local clone (skipped if the folder exists).

## 4. Report

Give the links the script printed under `CREATED` (repo, board, vault folder, CLAUDE.md pointer, clone path) and pass on every `WARNING`. If it printed `FAILED`, pass on the error and any `HINT` (usually a permission GitHub refused, such as an organization policy or a token that may create repos but not Projects), list what was created before the failure and what was not, so the user can finish or clean up by hand. Do not retry blindly: a second run would stop on the now-existing repo.

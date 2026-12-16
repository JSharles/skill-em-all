# project-setup

Set up the workspace of a brand-new project in a few minutes, even mid-meeting with a fuzzy idea: a private code repo, a task board and the project's folder in your docs vault. Nothing else: no starter code, no brief, no issues.

## When it triggers

- "bootstrap a new project"
- "crée-moi un nouveau projet, c'est pour un client"
- "on démarre un projet : repo `climb-slots`, appli de réservation de créneaux"
- "kick off a new repo and board for this idea"

## What it does

1. **Asks for two things only:** the repo name (kebab-case) and a one- or two-sentence description. A description in French is translated to English, keeping its vagueness.
2. **Previews** without creating anything: runs the script in plan mode, which checks `gh` sign-in and scopes, that the name is free on GitHub and in the vault, and that `DOCS_REPO` is reachable. The preview also lists what will be added to the vault. You validate once, or correct and get a new preview.
3. **Creates**, after your go-ahead:
   - the private code repo, with the description and a `README.md` linking to the project's vault folder;
   - a private GitHub Project named after the repo, linked to it, with Status columns Backlog, In Progress, Review, Done and a Board view, empty;
   - the project's folder in your vault, exactly as [`vault-setup`](../vault-setup/README.md) does it (the skill runs its own copy of vault-setup's script): six empty folders (`product`, `architecture`, `decisions`, `guides`, `brand`, `metrics`) with a `.gitkeep`, and the project's row (repo, board) in the vault README's Projects table, committed to the vault's default branch. No README in the project folder: the vault has a single README, at its root;
   - a Documentation section in the new repo's `CLAUDE.md` pointing agents to the vault, committed straight to `main`;
   - with no vault yet: the skill explains what it is for and lets you choose. Either vault-setup creates it now (private, `techne-vault` by default, a name you can change at that point, with the README holding the vault rules, and you get the `export DOCS_REPO=...` line), or you decline and no docs are created; run `vault-setup` later;
   - a local clone in the current folder (skipped if the folder exists).
4. **Reports** the links, and any warning or partial failure.

### When GitHub access is missing

The preview checks access before anything is created and stops with the fix to run:

| Situation | What you see |
| --- | --- |
| `gh` not installed | Blocked: install it, then `gh auth login`. |
| No GitHub account signed in, or invalid token | Blocked: `gh auth login -s repo,project`. |
| Token without the `repo` or `project` scope | Blocked: `gh auth refresh -s repo,project`. |
| Fine-grained or app token (permissions can't be checked) | Warning in the preview: creation may be refused. |
| GitHub refuses a step during creation (organization policy, token limits) | Failed: the error, a hint, and the list of what was created before the failure. |
| The agent itself is not allowed to run commands or reach GitHub | The agent says so and that nothing was created; it does not work around it. |

Out of scope: starter code, stack, license, `.gitignore`, product brief, issues, existing repos.

## Requirements

| Requirement | Why |
| --- | --- |
| `gh` with `repo` and `project` scopes | Creates the repo, the Project (Projects v2 API), the vault commit, the clone. `gh auth refresh -s repo,project`. |
| `git` | The vault folder and the `CLAUDE.md` pointer are committed from temporary clones. |
| [uv](https://docs.astral.sh/uv/) | Runs `scripts/setup_project.py` and `scripts/vault_setup.py` (dependencies declared inline). |
| `DOCS_REPO` (environment variable) | `owner/name` of your private docs vault. Optional: without it, the skill offers to create one, or creates no docs. |

## Files

- `SKILL.md`: instructions for the agent.
- `scripts/setup_project.py`: plan mode by default, creation with `--yes`, vault creation with `--create-vault` (`uv run scripts/setup_project.py --help`).
- `scripts/vault_setup.py` and `assets/vault-README.md`: copies of vault-setup's script and vault rules, so this skill works when installed on its own (`npx skills`). Do not edit them here: their single source is `plugins/skill-em-all-project/shared/vault/`; edit it there, then run `uv run scripts/sync_shared.py`.
- `evals/`: test prompts (asks for the inputs, translates and previews, declines starter code and issues).

## Clean up

Nothing to clean up after a normal run. To delete a test project: `gh repo delete <owner>/<name>`, delete the Project from your GitHub profile's Projects tab, remove the `<name>/` folder and its row in the Projects table from the vault.

# vault-capture

File what you decide or produce while working into the project's folder in your docs vault (`techne-vault` by default): decisions as ADRs, guides, product and metrics docs, and graphic assets with their companion notes. It picks the folder and type, writes in the vault's formats with the frontmatter and full-path wikilinks to related docs, and shows you everything before writing. Nothing reaches the vault without your OK.

## When it triggers

- "ajoute cette décision au vault"
- "documente ce qu'on vient de décider sur l'auth"
- "range-moi ces assets graphiques dans la doc"
- "write an ADR for the switch to SQLite"
- At the end of a task where a real decision was made, when the project's `CLAUDE.md` asks for it (the Documentation section that `vault-setup` writes does).

## What it does

1. **Finds the project and the vault** from the Documentation section of the repo's `CLAUDE.md` (or `AGENTS.md`). Elsewhere, it asks which project. If the project has no folder in the vault yet, it proposes `vault-setup` first.
2. **Reads what is already there** (`list`): every document with its type and status, and the next ADR number, to link to related docs and spot a decision that the new one replaces.
3. **Gathers what to file.**
   - **On demand:** what you name, or a text you hand over.
   - **At the end of a task:** only real decisions, meaning a choice between options, for a reason, that commits the product, architecture or brand beyond the task. It never interrupts the work, and stays silent when there is nothing worth filing.
   - **Files** (logo, palette, mockups) go to `brand/` with a kebab-case name and a `brand-asset` note that embeds them.
4. **Proposes a short list first**: document, type, status, links (`based_on`, `related`, `supersedes`) and action (new, supersedes an older ADR, or edit). You drop or correct items.
5. **Shows each document in full** (or the diff for an edit), then writes the approved batch in one commit on the vault's main branch. A superseded ADR is marked `superseded` automatically. Old ADRs are never rewritten.
6. **Reports** the link to each document.

## Requirements

| Requirement | Why |
| --- | --- |
| `git` | The vault is edited in a git clone. |
| `gh`, signed in with the `repo` scope | Clones and pushes the vault. |
| [uv](https://docs.astral.sh/uv/) | Runs `scripts/vault_setup.py` (PyYAML is installed on the fly). |
| `DOCS_REPO` (environment variable) | `owner/name` of your vault, when the repo's `CLAUDE.md` does not name it. |

## Files

- `SKILL.md`: instructions for the agent.
- `scripts/vault_setup.py`: the vault script shared with `vault-setup`. This skill uses `list` (read-only) and `write`. `write` uses `--file` for a new document or brand file, `--replace` for an edit you approved, and `--message`. It prints its plan unless `--yes` is given, and checks names, types and frontmatter.
- `assets/vault-README.md`: the vault's rules (root README of the vault).
- `references/doc-formats.md`: what each kind of document contains (MADR, arc42, Diátaxis, product, brand, metrics).
- `evals/`: test prompts (a decision on demand, brand assets, the end-of-task proposal).

The script, rules and formats are copies. Their single source is `plugins/skill-em-all-project/shared/vault/`: edit the source there, then run `uv run scripts/sync_shared.py`.

## Clean up

Nothing after a normal run. After a test: revert the test commit in the vault.

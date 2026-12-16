---
name: vault-capture
description: "File decisions, choices and documents into a project's folder in the owner's docs vault (techne-vault, from DOCS_REPO), always shown first and written only with the user's OK. Picks the folder and type, writes the doc in the vault's format (MADR decision record, arc42 section, Diátaxis guide, product, brand or metrics doc) with its frontmatter and full-path wikilinks to related docs, supersedes older decisions, and files brand images with a companion note. Use whenever the user asks to record, file, document, log or save a decision, a choice, a guide or graphic assets in the docs or the vault (\"ajoute cette décision au vault\", \"range ces assets graphiques dans la doc\", \"documente ce qu'on vient de décider\", \"write an ADR for this\", \"save this in techne-vault\"), and at the end of a task where a real decision was made when the project's CLAUDE.md asks to propose filing it. Not for setting up a project's vault folder or migrating a repo's existing docs (that is vault-setup)."
---

# vault-capture

File what was decided or produced while working into the project's folder in the docs vault, in the vault's formats, with the owner's OK before anything is written. The vault is one private repo holding the docs of all the owner's projects, one folder per project, with six folders (`product/`, `architecture/`, `decisions/`, `guides/`, `brand/`, `metrics/`). It feeds Techné, whose interface will show the docs as a linked graph, so the frontmatter and links matter as much as the text.

Before writing anything, read `assets/vault-README.md` (the vault's rules: names, types per folder, properties, statuses, links) and `references/doc-formats.md` (what each kind of document contains: MADR, arc42, Diátaxis, product, brand, metrics). Both are the same files the vault and `vault-setup` use.

Everything written to the vault is in English, even when the conversation is in French; talk to the user in their language.

The owner wants to stay in control: you propose, they decide. Nothing goes to the vault without their explicit OK, and they can drop, rename or reword anything you propose.

## 1. Find the project and the vault

- Look for the Documentation section in the current repo's `CLAUDE.md` (or `AGENTS.md`), between `<!-- vault:start -->` and `<!-- vault:end -->`. Its link `[owner/vault/project](...)` gives the vault (`owner/vault`) and the project folder.
- Without that section (another repo, or no repo), ask which project the docs are for. The vault comes from `DOCS_REPO`; if it is unset, ask for it.
- If the user has a local clone of the vault, pass `--vault-dir` to every command so their clone is used; otherwise a temporary clone is used.
- Run `list` (below). If the project has no folder in the vault, stop and propose the `vault-setup` skill first: it creates the folder and links the repo.

```bash
uv run <skill-dir>/scripts/vault_setup.py list --project <name> [--vault owner/name | --vault-dir PATH]
```

`list` prints every document (name, type, status, title) and the next free ADR number. Read the ones that touch the subject: they are the candidates for links, and an older decision on the same question is one the new one supersedes.

## 2. Gather what to file

- **On demand.** The user names what to file ("add this decision", a pasted text, "the choices we made about auth", files). File exactly that. If it is vague ("document what we decided"), collect the candidates from the conversation as below and let them pick.
- **At the end of a task.** When the project's `CLAUDE.md` asks you to, look back over the task for real decisions. A real decision is a choice between options, made for a reason, that commits the product, the architecture or the brand beyond the task at hand (a database, an auth method, a pricing rule, a logo version). Implementation details, naming tweaks and anything easy to undo are not. Never interrupt the work to propose filing: wait until the task is done, then offer one short list. If nothing qualifies, say nothing.
- **Files** (logos, palettes, mockups, PDFs): they go to `brand/`, or next to the document that uses them (an architecture diagram goes to `architecture/`). If a file is not on this machine (the user's device, a project folder, a URL), copy it to a temporary folder first and say where it came from.

## 3. Propose a short list

Before writing any document, show one table, so the user can drop or correct items cheaply:

| # | Document | Type | Status | Links | Action |
| --- | --- | --- | --- | --- | --- |
| 1 | `decisions/0004-use-magic-links.md` | `adr` | `active` | based_on `[[acme/product/vision]]`; supersedes `[[acme/decisions/0002-use-passwords]]` | new, supersedes 0002 |
| 2 | `product/pricing.md` | `prd` | `active` | | edit (add the annual plan) |
| 3 | `brand/logo-mark-v4.svg` + `brand/logo-mark-v4.md` | `brand-asset` | `active` | related `[[acme/brand/logo-guidelines]]` | new |

How to fill it:
- **Folder and type** from the vault README's closed list. A new type is never invented: if nothing fits, say so and ask.
- **Name**: English kebab-case, no date; ADRs take the next number from `list` (`NNNN-title.md`), arc42 sections their `NN-section-name.md`.
- **Links**: propose `based_on` (it derives from that doc), `related`, `supersedes` (it replaces that doc) to existing documents you actually read. Each relation is written once, in the new document.
- **Action**: `new`; `new, supersedes NNNN` when a decision replaces an older one (never edit an old ADR's content: a new ADR supersedes it, and the script marks the old one `superseded`); `edit` for another kind of document whose content changes (a PRD, a guide).

Wait for the user's picks and corrections.

## 4. Show each document in full, then write

For each item they kept, show the complete text, frontmatter included, or for an edit the diff of the existing document (with `updated` set to today). Follow `references/doc-formats.md` for the body. For an ADR from a conversation:
- `date` is the day the decision was made; `decision_makers` lists the user (by the name they sign with; ask once if you do not know it) and anyone the conversation shows deciding with them. Never add people who were only mentioned.
- Considered Options are the options actually discussed, with the reasons actually given. If only one option came up, ask whether others were considered rather than inventing them.
- Keep it short: an ADR is read in a minute. Link to the PR, issue or code where the decision was applied when there is one.

When they approve (one by one, or all at once if they say so), save the approved files to a temporary folder with their final names, then run the plan:

```bash
uv run <skill-dir>/scripts/vault_setup.py write --project <name> \
  --file /tmp/vc/0004-use-magic-links.md=decisions/0004-use-magic-links.md \
  --file /tmp/vc/logo-mark-v4.svg=brand/logo-mark-v4.svg --file /tmp/vc/logo-mark-v4.md=brand/logo-mark-v4.md \
  --replace /tmp/vc/pricing.md=product/pricing.md \
  --message "Record the switch to magic links" [--vault-dir PATH]
```

`--file` adds a new document or file and refuses to overwrite; `--replace` is only for an edit the user approved. The plan checks names, types and frontmatter and lists the documents it will mark `superseded`. Fix any `BLOCKED` line yourself and run the plan again; mention any `WARNING`. Then run the same command with `--yes`: it writes the whole batch in one commit on the vault's main branch and pushes it. The user's OK is the review, so there is no pull request.

## 5. Report

Give the links the script printed, one per document, and what was marked `superseded`. On `BLOCKED`, say what blocks and the fix; nothing was written. On `FAILED`, pass on the error and the `HINT`. If your environment refuses to run the script or reach GitHub, say so and that nothing was written; do not work around it with other commands.

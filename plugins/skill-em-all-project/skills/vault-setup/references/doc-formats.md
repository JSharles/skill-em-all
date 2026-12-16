# Writing vault documents

How to write a document for the vault, whether it is new (filed from a conversation or a text) or migrated from a code repo's existing docs. The vault's own rules (folders, types, properties, statuses, links) are in `assets/vault-README.md`; this file says what goes in each kind of document and how to shape it.

This file is shared by the vault skills. Its source is `plugins/skill-em-all-project/shared/vault/doc-formats.md`; edit it there, never in a skill's copy.

## Every document

- **One subject per document.** A decision, a guide, a vision: each in its folder with its type. Material that mixes subjects is split.
- **Keep the substance, change the form.** Write in English, in the standard below, but do not invent facts, decisions, options or sections the source does not support. If a standard section has nothing to say, leave it out rather than fill it.
- **Dates.** `created` is the day the content was first written (today for a new document; for a migrated one, `git log --diff-filter=A --format=%as -- <file> | tail -1` when you can tell). `updated` is today. An ADR's `date` is the day the decision was made.
- **Status.** Content that describes the project now: `active`. Not agreed yet: `draft`. Old plans, abandoned options: `archived`, or `superseded` with a `supersedes` link from the newer document.
- **Links.** Between vault documents, full-path wikilinks (`[[acme/guides/deploy]]`); in properties, quoted. A relation is written once, in the newer document. Links to code stay normal Markdown links to the code repo.

## Migrating existing docs

- **Reclassify by content, not by the old location.** A `docs/notes.md` may hold a decision, a setup guide and a piece of vision: split it.
- **Merge when the old docs scattered one subject.** Three files that each explain part of the deployment become one `guides/` how-to.
- **What stays in the code repo.** `LICENSE`, `CHANGELOG`, `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY`, `CLAUDE.md` / `AGENTS.md`, issue and PR templates: repo conventions, not project docs. The code repo's `README.md` stays too (it is the repo's front page); only the product and guide content inside it is migrated.

## Standards by folder

### decisions/ (MADR)

One decision per file, `NNNN-title.md`, numbered in the order the decisions were made (keep the old numbers when the source has them). Frontmatter adds `date` and `decision_makers`. Body, from MADR 4:

```markdown
# <short title of the solved problem and the solution>

## Context and Problem Statement
## Decision Drivers            (optional)
## Considered Options
## Decision Outcome
### Consequences
## Pros and Cons of the Options (optional)
## More Information             (optional)
```

Old MADR statuses map to the vault's: `proposed` → `draft`, `accepted` → `active`, `deprecated` → `archived`, `superseded by …` → `superseded` (and the newer ADR lists it in `supersedes`). A decision buried in another document becomes its own ADR when it states a choice and its reason.

### architecture/ (arc42)

One file per arc42 section that has content, named `NN-section-name.md`, type `arc42-section`:

| NN | Section |
| --- | --- |
| 01 | introduction-and-goals |
| 02 | architecture-constraints |
| 03 | context-and-scope |
| 04 | solution-strategy |
| 05 | building-block-view |
| 06 | runtime-view |
| 07 | deployment-view |
| 08 | crosscutting-concepts |
| 09 | architecture-decisions (links to `decisions/`, never copies them) |
| 10 | quality-requirements |
| 11 | risks-and-technical-debt |
| 12 | glossary |

Diagrams (images) referenced by a section are copied next to it and embedded with `![[acme/architecture/context-diagram.png]]`.

### guides/ (Diátaxis)

Pick the type by what the reader is doing:

| Type | Reader's need | Shape |
| --- | --- | --- |
| `tutorial` | Learning, first time | A lesson with one path to a working result |
| `how-to` | Doing a task they already understand | Numbered steps toward one goal (deploy, run tests, rotate a key) |
| `reference` | Looking something up | Dry, complete, structured like the thing it describes (API, config, CLI) |
| `explanation` | Understanding why | Discussion, background, trade-offs |

A README "Getting started" usually becomes a `tutorial` or a `how-to`; a list of environment variables becomes a `reference`.

### product/

`vision` (why the product exists, for whom, what success looks like), `prd` (requirements of a feature or release), `persona`, `user-research` (interview notes, findings). There is no single standard for these: keep the source's own sections, cleaned up, and add only the frontmatter.

### brand/

Each image, palette or font file is copied with a kebab-case name (`logo-mark-v4.svg`) and gets a companion note of type `brand-asset`, with the same base name (`logo-mark-v4.md`), that embeds it and says what it is and when to use it:

```markdown
---
type: brand-asset
project: acme
status: active
created: 2026-12-16
updated: 2026-12-16
related:
  - "[[acme/brand/logo-guidelines]]"
---

# Logo mark, v4

![[acme/brand/logo-mark-v4.svg]]

Square mark for avatars and favicons. Use on light backgrounds; minimum size 24 px.
```

A new version of an asset is a new file and note (`-v5`) whose note `supersedes` the old note. Written rules about the brand (voice, logo usage, palette roles) are a `brand-guideline`.

### metrics/

`metric` for a metric's definition (what it measures, formula, source, target), `report` for a dated reading of metrics.

## Migration proposal format

Show the plan as one table before writing anything, then the full text of each new document:

| Source | Vault document | Type | Action |
| --- | --- | --- | --- |
| `docs/adr/0001-use-redis.md` | `decisions/0001-use-redis.md` | `adr` | reformat to MADR |
| `README.md` (Setup section) | `guides/local-setup.md` | `how-to` | extract |
| `docs/notes.md` | `product/vision.md` + `decisions/0002-…` | `vision`, `adr` | split |
| `docs/old-plan.md` | — | — | skip (say why) |

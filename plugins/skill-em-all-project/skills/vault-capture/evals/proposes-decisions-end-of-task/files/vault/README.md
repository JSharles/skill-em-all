# techne-vault

The technical and product documentation of all my projects, in one private repo. One folder per project. Code repos link here and never duplicate their docs.

The vault is plain Markdown with YAML frontmatter and full-path wikilinks, so any tool can read it. It feeds Techné, a studio for Product Engineers whose interface will show these docs as a linked graph. It is not Techné's own documentation.

## Layout

```
techne-vault/
├── README.md          # this file: the rules every document follows
└── <project>/         # one folder per project, named after its code repo
    ├── product/       # vision, requirements, personas, user research
    ├── architecture/  # arc42, one file per section
    ├── decisions/     # architecture decision records (MADR)
    ├── guides/        # Diátaxis: tutorials, how-tos, reference, explanation
    ├── brand/         # graphic designer deliverables
    └── metrics/       # metric definitions and reports
```

Every project folder holds the same six folders, created at setup, and no README. The folder is the document's category. An empty folder holds a `.gitkeep` until its first document arrives.

## File names

English, lowercase, kebab-case, no date (dates live in properties).

| Folder | Pattern | Example |
| --- | --- | --- |
| `decisions/` | `NNNN-title.md` (MADR) | `0001-use-postgres.md` |
| `architecture/` | `NN-section-name.md` (arc42) | `01-introduction-and-goals.md` |
| All others | `title.md` | `onboarding-flow.md` |

## Properties

Every Markdown file starts with flat YAML frontmatter (no nesting). Property names are English, lowercase, `snake_case`.

| Property | Type | Required | Value |
| --- | --- | --- | --- |
| `type` | text | yes | One value from the list for the file's folder (below) |
| `project` | text | yes | The project folder name |
| `status` | text | yes | `draft`, `active`, `superseded` or `archived` |
| `created` | date | yes | `YYYY-MM-DD`, set when the file is created |
| `updated` | date | yes | `YYYY-MM-DD`, set on every content change |
| `tags` | list | no | Cross-cutting themes only: `security`, `onboarding`, `pricing`. Kebab-case, no hierarchy, never a type, project or status |
| `aliases` | list | no | Other names the document goes by |
| `related` | list | no | Wikilinks: generic link |
| `based_on` | list | no | Wikilinks: this document derives from the target |
| `supersedes` | list | no | Wikilinks: this document replaces the target |

Dates come from properties, never from file times, which are wrong after a `git clone`.

ADRs add two properties: `date` (the day the decision was made, `YYYY-MM-DD`) and `decision_makers` (list of people). No other type has extra properties until a real need appears.

## Types

A new type is added here before any file uses it.

| Folder | Allowed `type` values |
| --- | --- |
| `product/` | `vision`, `prd`, `persona`, `user-research` |
| `architecture/` | `arc42-section` |
| `decisions/` | `adr` |
| `guides/` | `tutorial`, `how-to`, `reference`, `explanation` |
| `brand/` | `brand-guideline`, `brand-asset` |
| `metrics/` | `metric`, `report` |

## Status

One vocabulary for every type, so one filter works across the vault.

| Status | Meaning | MADR equivalent |
| --- | --- | --- |
| `draft` | Being written or not yet agreed | `proposed` |
| `active` | Current and valid | `accepted` |
| `superseded` | Replaced by a document that lists it in `supersedes` | `superseded` |
| `archived` | No longer valid, not replaced | `deprecated` |

## Links

- Every link is a wikilink with the full path from the vault root and no `.md`: `[[acme/decisions/0001-use-postgres]]`. File names repeat across projects, so a short link could point to the wrong one.
- In properties, wikilinks are quoted: `"[[acme/product/vision]]"`.
- A relation is written once, in the newer document. The reverse direction comes from backlinks.
- When a document lists another in `supersedes`, the target's `status` becomes `superseded` and its `updated` date changes.
- Brand images and palette files cannot carry properties: each gets a companion `.md` note of type `brand-asset` that embeds it with `![[acme/brand/logo-v1.png]]`.

Example, an ADR:

```yaml
---
type: adr
project: acme
status: active
created: 2026-12-16
updated: 2026-12-16
date: 2026-12-16
decision_makers:
  - Jane Doe
based_on:
  - "[[acme/product/prd]]"
supersedes:
  - "[[acme/decisions/0003-use-sqlite]]"
tags:
  - data
---
```

## Projects

One row per project, added by the `vault-setup` skill.

<!-- projects:start -->
| Project | Code repo | Board |
| --- | --- | --- |
| `acme` | [me/acme](https://github.com/me/acme) | — |
<!-- projects:end -->

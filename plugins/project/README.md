# project

Skills for starting and running a project, whatever its stack. Enable this domain everywhere you start new work: it sets up the workspace of a new project (code repo, task board, docs folder) so the next steps have a place to land.

## Install

```bash
claude plugin marketplace add JSharles/skill-em-all   # once per machine
claude plugin install project@skill-em-all
```

Other agents: `npx skills add JSharles/skill-em-all`.

## Skills

| Skill | What it does |
| --- | --- |
| [`project-setup`](skills/project-setup/README.md) | Sets up a brand-new project from a repo name and a one-line idea: private GitHub repo with a README, private GitHub Project board (Backlog, In Progress, Review, Done) linked to it, the project's folder in your central docs repo, and a local clone. Preview first, one validation. |

## Shared choices

- **Docs live in one private central docs repo**, one folder per project, named in the `DOCS_REPO` environment variable (`techne-vault` by default when `project-setup` creates it, any name works). Code repos link to it and never duplicate it. Without one, `project-setup` explains it and offers to create it (or falls back to `docs/` in the code repo if you decline). Its categories are still being defined ([#21](https://github.com/JSharles/skill-em-all/issues/21)).
- Everything written to GitHub is in English.

## Requirements

- The GitHub CLI (`gh`), signed in with the `repo` and `project` scopes: `gh auth refresh -s repo,project`.
- [uv](https://docs.astral.sh/uv/) to run the Python script (no other install).
- `DOCS_REPO=<owner>/<name>` in your environment (for example in your shell profile).

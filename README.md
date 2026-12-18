<p align="center">
  <img src="assets/logo.svg" alt="Skill 'Em All" width="520">
</p>

<h3 align="center">Agent skills for the whole product lifecycle</h3>

<p align="center">
  Skill 'Em All teaches your coding agent to do a product engineer's job the same way every time:<br>
  set up the project, build the design system and, soon, everything from the brief to shipping.
</p>

<p align="center">
  <img alt="Status: early access" src="https://img.shields.io/badge/status-early%20access-E4261F">
  <img alt="Format: Agent Skills" src="https://img.shields.io/badge/format-Agent%20Skills-111111">
  <img alt="Works with Claude Code, Cursor and Codex" src="https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Cursor%20%C2%B7%20Codex-111111">
  <a href="https://github.com/JSharles/skill-em-all/actions/workflows/validate.yml"><img alt="Validate" src="https://github.com/JSharles/skill-em-all/actions/workflows/validate.yml/badge.svg"></a>
</p>

---

## Why Skill 'Em All

A coding agent is fast, but it starts every project from zero. Ask it twice to set up a design system and you get two stacks, two sets of conventions, and accessibility left for later. The knowledge of *how the work should be done* stays in your head, and you type it again in every prompt.

A skill writes that knowledge down once. Skill 'Em All packages it by domain: each skill is a repeatable procedure, with its scripts, its rules and its documentation, so the agent does the task the same way on every machine and in every project.

**Built for** product engineers, forward deployed engineers and freelance developers who run projects end to end with an AI agent, and want the result to look like the work of one consistent team.

## How it works

```
  This repo                      Your agent                        Your project
 ─────────────           ──────────────────────────          ────────────────────────
  Marketplace     ──▶     Install the domains you need  ──▶   "Set up a design system"
  Domains (plugins)       Skills load when a task calls       Same steps, same rules,
  Skills (SKILL.md)       for them, scripts do the rest       scripted and documented
```

1. **Add the marketplace.** One command per machine. The repo is a Claude Code plugin marketplace, and the skills also install in other agents through `npx skills`.
2. **Install a domain.** A domain is a plugin: a group of skills you would enable together on the same kind of project (`skill-em-all-frontend`, `skill-em-all-project`…).
3. **Ask in your own words.** Each skill describes when it applies, so the agent picks it up from a normal request. No command to remember.
4. **Get the same result every time.** The skill carries the procedure and the rules. Anything deterministic runs as a script, so it is not re-invented on each run.

## What makes a skill here

- **Built with a method.** Every skill goes through `skill-creator`, from the interview that pins down the use case to the sample prompts kept in its `evals/` folder to test it.
- **Scripts for the exact work.** Scaffolding, parsing, API calls and conversions run as scripts with a clear `--help`, inline dependencies and readable errors. Beyond `uv` or Node, there is nothing to install first.
- **Documented for humans.** Each domain and each skill has its own `README.md`, next to the `SKILL.md` written for the agent. CI fails when one is missing.
- **Versioned.** Each domain follows semver, so an installed plugin picks up changes cleanly.
- **No secrets in the repo.** Scripts read credentials from environment variables, and each skill lists the ones it needs.
- **Portable.** Skills use the open [Agent Skills](https://agentskills.io) format (`SKILL.md`): Claude Code today, Cursor, Codex and other compatible agents through [`npx skills`](https://github.com/vercel-labs/skills).

## Domains and skills

<!-- skills:start -->
### [`skill-em-all-frontend`](plugins/skill-em-all-frontend/README.md) (v0.2.0)

Skills for React web projects: set up a design system (tokens, Storybook, accessibility rules) and build its components.

Install: `/plugin install skill-em-all-frontend@skill-em-all`

| Skill | What it does |
| --- | --- |
| [`design-system-component`](plugins/skill-em-all-frontend/skills/design-system-component/README.md) | Add a new component to a project's design system, or modify an existing one (new variant, size, state, prop, style or behavior fix), following its rules - React Aria Components for behavior, CSS Modules reading semantic tokens only, a Storybook story per state with play-function tests and accessibility checks. |
| [`design-system-setup`](plugins/skill-em-all-frontend/skills/design-system-setup/README.md) | Set up a design system in a React + TypeScript + Vite project, or change its theme later. |

### [`skill-em-all-project`](plugins/skill-em-all-project/README.md) (v0.6.0)

Skills for starting and running a project: set up a new project's GitHub repo, task board and docs folder, and give any project its folder in the docs vault, with its existing docs migrated.

Install: `/plugin install skill-em-all-project@skill-em-all`

| Skill | What it does |
| --- | --- |
| [`project-setup`](plugins/skill-em-all-project/skills/project-setup/README.md) | Set up the workspace of a brand-new project on GitHub in a few minutes, from just a repo name and a one-line idea, which may be fuzzy - a private code repo with a README, a private GitHub Project board (Backlog, In Progress, Review, Done) linked to it, and the project's folder in the owner's docs vault (via vault-setup), then a local clone. |
| [`vault-capture`](plugins/skill-em-all-project/skills/vault-capture/README.md) | File decisions, choices and documents into a project's folder in the owner's docs vault (techne-vault, from DOCS_REPO), always shown first and written only with the user's OK. |
| [`vault-setup`](plugins/skill-em-all-project/skills/vault-setup/README.md) | Set up a project's folder in the owner's central docs vault (techne-vault, from DOCS_REPO) and link it - six standard folders, a row in the vault README with the project's code repos (one or several) and its GitHub Project board, and a pointer in each repo's CLAUDE.md. |
<!-- skills:end -->

## Roadmap

The collection grows one skill at a time, along the life of a product. Each skill stays usable on its own.

| Stage | Skills | Status |
| --- | --- | --- |
| Start | `project-setup`: code repo, task board, docs folder | Available |
| Specify | Brief to spec: PRD, user stories, tickets ([#16](https://github.com/JSharles/skill-em-all/issues/16)) | Planned |
| Brand | Branding ([#8](https://github.com/JSharles/skill-em-all/issues/8)), graphic styles catalogue ([#9](https://github.com/JSharles/skill-em-all/issues/9)) | Planned |
| Design | `design-system-setup`, `design-system-component` | Available |
| Design | Layout composition ([#7](https://github.com/JSharles/skill-em-all/issues/7)), UX behaviors ([#5](https://github.com/JSharles/skill-em-all/issues/5)) | Planned |
| Build | Development: conventions, tests, code review ([#17](https://github.com/JSharles/skill-em-all/issues/17)) | Planned |
| Audit | Accessibility ([#4](https://github.com/JSharles/skill-em-all/issues/4)), UX ([#6](https://github.com/JSharles/skill-em-all/issues/6)), technical SEO ([#3](https://github.com/JSharles/skill-em-all/issues/3)), front-end and back-end security ([#10](https://github.com/JSharles/skill-em-all/issues/10), [#11](https://github.com/JSharles/skill-em-all/issues/11)) | Planned |
| Ship | Shipping: CI/CD, deployment, monitoring ([#18](https://github.com/JSharles/skill-em-all/issues/18)) | Planned |
| Run the business | Email writing ([#12](https://github.com/JSharles/skill-em-all/issues/12)) | Planned |

Ideas and progress are tracked in the [issues](https://github.com/JSharles/skill-em-all/issues).

## Install

### Claude Code

Add the marketplace once per machine:

```bash
claude plugin marketplace add JSharles/skill-em-all
```

Then install the domains you want (from the shell, or with `/plugin` in a session):

```bash
claude plugin install skill-em-all-frontend@skill-em-all
```

Pull new versions later with:

```bash
claude plugin marketplace update skill-em-all
```

### Other agents (`npx skills`)

```bash
# list the skills in this repo
npx skills add JSharles/skill-em-all --list

# install one skill globally for one agent
npx skills add JSharles/skill-em-all --skill design-system-setup -g -a cursor
```

## Repository structure

```
.claude-plugin/marketplace.json   Lists every domain (plugin)
plugins/skill-em-all-<domain>/    One plugin per domain, with its README
  skills/<skill>/                 SKILL.md for the agent, README.md for humans,
                                  plus scripts/, references/, assets/ and evals/
scripts/                          Repo tooling: validate.py, readme.py
assets/                           Logo files
```

## Contributing

Rules for adding or changing a skill live in [CLAUDE.md](CLAUDE.md). In short: always go through `skill-creator`, document the skill (its own `README.md` plus a row in the domain's `README.md`), bump the plugin version, then run:

```bash
uv run scripts/readme.py     # regenerate the "Domains and skills" table
uv run scripts/validate.py   # same checks as CI
claude --plugin-dir ./plugins/skill-em-all-<domain>   # try a domain locally
```

## License

No license has been chosen yet ([#13](https://github.com/JSharles/skill-em-all/issues/13)). Until then, all rights are reserved.

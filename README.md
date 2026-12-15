# skill-em-all

A personal collection of agent skills in the open [Agent Skills](https://agentskills.io) format (`SKILL.md`). The repo is a Claude Code plugin marketplace: each domain is a plugin, and each plugin holds its skills. The skills also work with other compatible agents (Cursor, Codex…) through [`npx skills`](https://github.com/vercel-labs/skills).

## Install

### Claude Code

Add the marketplace once per machine:

```bash
claude plugin marketplace add JSharles/skill-em-all
```

Then install the domains you want (from the shell, or with `/plugin` in a session):

```bash
claude plugin install meta@skill-em-all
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
npx skills add JSharles/skill-em-all --skill capture-skill -g -a cursor
```

## Domains and skills

<!-- skills:start -->
### [`frontend`](plugins/frontend/README.md) (v0.1.0)

Skills for React web projects: set up a design system (tokens, Storybook, accessibility rules) and build its components.

Install: `/plugin install frontend@skill-em-all`

| Skill | What it does |
| --- | --- |
| [`design-system-component`](plugins/frontend/skills/design-system-component/README.md) | Add a new component to a project's design system, or modify an existing one (new variant, size, state, prop, style or behavior fix), following its rules - React Aria Components for behavior, CSS Modules reading semantic tokens only, a Storybook story per state with play-function tests and accessibility checks. |
| [`design-system-setup`](plugins/frontend/skills/design-system-setup/README.md) | Set up a design system in a React + TypeScript + Vite project, or change its theme later. |

### [`meta`](plugins/meta/README.md) (v0.1.0)

Skills for growing this collection: turn a procedure from any conversation into a new skill and open a PR.

Install: `/plugin install meta@skill-em-all`

| Skill | What it does |
| --- | --- |
| [`capture-skill`](plugins/meta/skills/capture-skill/README.md) | Turn a procedure done in the current conversation into a reusable skill in the skill-em-all collection, then open a pull request for it. |

### [`project`](plugins/project/README.md) (v0.1.0)

Skills for starting and running a project: set up a new project's GitHub repo, task board and docs folder.

Install: `/plugin install project@skill-em-all`

| Skill | What it does |
| --- | --- |
| [`project-setup`](plugins/project/skills/project-setup/README.md) | Set up the workspace of a brand-new project on GitHub in a few minutes, from just a repo name and a one-line idea, which may be fuzzy - a private code repo with a README, a private GitHub Project board (Backlog, In Progress, Review, Done) linked to it, and the project's folder in the owner's central docs repo, then a local clone. |
<!-- skills:end -->

## Contributing

Rules for adding or changing a skill live in [CLAUDE.md](CLAUDE.md). In short: always go through `skill-creator`, document the skill (its own `README.md` plus a row in the domain's `README.md`), bump the plugin version, then run:

```bash
uv run scripts/readme.py     # regenerate the table above
uv run scripts/validate.py   # same checks as CI
claude --plugin-dir ./plugins/<domain>   # try a domain locally
```

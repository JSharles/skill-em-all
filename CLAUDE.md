# skill-em-all: rules for Claude Code

This repo is JSharles' personal collection of agent skills (open Agent Skills format, `SKILL.md`). It is a Claude Code plugin marketplace: each domain is a plugin, and each plugin holds its skills. It must be installable on any machine, usable from any project, shareable, and usable by other agents (Cursor, Codex…) through `npx skills`.

## Language

Everything committed to this repo is in English: skills, every `.md` file, code comments, commit messages, branch names and PR text. No exception, including skills about French-language content. (Conversation with the owner can stay in French.)

Only exception: test prompts under a skill's `evals/` that simulate the owner talking (who may write in French or English) can be in French, so tests cover both languages. Everything the skill produces must still be in English.

## Layout

```
skill-em-all/
├── .claude-plugin/marketplace.json   # lists every plugin (domain)
├── CLAUDE.md                         # this file
├── README.md                         # overview, install, skills table (generated)
├── scripts/                          # repo tooling (validate.py, readme.py, sync_shared.py)
├── assets/                           # brand files used by the README (logo.svg, mark.svg)
├── .github/workflows/validate.yml    # CI validation on every push / PR
└── plugins/
    └── skill-em-all-<domain>/
        ├── .claude-plugin/plugin.json
        ├── README.md                 # domain documentation
        ├── shared/       (optional)  # single source of files copied into several skills (sync.json)
        └── skills/
            └── <skill-name>/
                ├── SKILL.md          # instructions for the agent
                ├── README.md         # documentation for humans
                ├── scripts/      (optional)
                ├── references/   (optional)
                └── assets/       (optional)
```

## Absolute rule: always use skill-creator

Use the `skill-creator` skill for every creation or change of a skill, however small. That covers the interview to pin down the use case, writing `SKILL.md` and its files, testing on sample prompts, and optimizing the `description`.

If `skill-creator` is not available in the session, say so before starting. Do not replace it with an improvised method.

The `description` decides whether a skill triggers. It states what the skill does and when to use it ("Use when…"), with the phrasings the owner would naturally use.

## Domains

There is no closed list of domains. They appear as real skills need them.

- Put a new skill in the most relevant existing domain.
- If none really fits, propose a new domain. Do not force a skill into a category that does not suit it.
- A domain groups skills that would be enabled together on the same kind of project, because a plugin installs and enables as a whole.
- If a domain grows too big or too mixed, propose splitting it.
- Domain and skill names: English, kebab-case, short and explicit.
- Every plugin name starts with `skill-em-all-`, and its folder has the same name: `plugins/skill-em-all-<domain>/`. In Claude Code a skill's namespace is its plugin name (`/skill-em-all-project:vault-setup`), so the prefix shows where a skill comes from and avoids clashes with other marketplaces. `scripts/validate.py` enforces it.
- Do not create domains or example skills in advance.

## Conventions

**SKILL.md**
- Required frontmatter: `name` (same as the folder name) and `description` (at most 1024 characters, checked by CI: the Claude marketplace warns and claude.ai cuts it beyond that).
- Keep the body concise. Long details go in `references/`, and the skill says when to read them.

**Scripts**
- When a task is deterministic or repetitive (scraping, conversion, parsing, API calls…), write a script in `scripts/` instead of instructions the agent would re-code every time.
- Python: run with `uv run`, dependencies declared inline at the top of the file (PEP 723), so the script runs on any machine with no prior install.
- Node/TypeScript is fine when better suited. Dependencies must then install with one command documented in the SKILL.md.
- Every script has a clear `--help` and readable errors.

**Shared files**
- A skill is self-contained: `npx skills` installs each skill on its own, so a skill never reads a file from another skill's folder.
- When several skills of a plugin need the same file, its single source lives in `plugins/<plugin>/shared/`, and `shared/sync.json` lists its copies. Edit the source, never a copy, then run `uv run scripts/sync_shared.py`. CI fails when a copy differs from its source.

**Secrets**
- No secrets in the repo: no API key, token, cookie or credential.
- Scripts read secrets from environment variables. The SKILL.md lists the variables it needs.

**Versions**
- On every skill addition or change, bump `version` in the domain's `plugin.json` (semver: patch for a fix, minor for a new skill or capability, major for a behavior change). Without it, machines where the plugin is installed may keep the old cached version.

**Documentation**
Documentation is written as the collection grows, never left for later. CI fails when it is missing.
- Every domain has `plugins/skill-em-all-<domain>/README.md`: what the domain is for (the kind of project it fits), install command, a table of its skills with one line each, shared requirements.
- Every skill has `plugins/skill-em-all-<domain>/skills/<name>/README.md`, written for a human (`SKILL.md` is for the agent): what it does, example phrasings that trigger it, the steps it takes, requirements (tools, environment variables), files, and anything to clean up afterwards.
- Any change to a skill updates its README and the domain README in the same PR.

**Root README**
- The domains/skills table between `<!-- skills:start -->` and `<!-- skills:end -->` is generated: run `uv run scripts/readme.py`. Do not edit it by hand.
- Keep the install commands (Claude Code and `npx skills`) up to date.

## Adding a skill

1. Start `skill-creator`.
2. Pick the domain (existing or new, see "Domains").
3. Check that no existing skill already covers the same need. If one does, propose extending it instead.
4. For a new domain: create `plugins/skill-em-all-<domain>/.claude-plugin/plugin.json` (version `0.1.0`) and add its entry to `.claude-plugin/marketplace.json`.
5. Create the skill in `plugins/skill-em-all-<domain>/skills/<name>/`, with its `README.md`, and add it to the domain's `README.md`.
6. Bump the plugin version, then run `uv run scripts/readme.py` and `uv run scripts/validate.py`.
7. Give the owner the local test command (`claude --plugin-dir ./plugins/skill-em-all-<domain>`), then prepare the commit on a branch. Do not push without the owner's approval.

## Working with the owner

- The owner is a developer (React/TypeScript, Node, Go, some Python). No need to explain git or GitHub basics.
- Give concrete steps and ready-to-use files, not generalities.
- If a request goes against these rules or looks like a bad idea, say so clearly before acting.

<!-- vault:start -->
## Documentation

This project's documentation lives in the vault, not in this repo: [JSharles/techne-vault/skill-em-all](https://github.com/JSharles/techne-vault/tree/main/skill-em-all).
Write product, architecture, decision, guide, brand and metrics docs there, following the rules in the [vault README](https://github.com/JSharles/techne-vault/blob/main/README.md) (folders, types, frontmatter, full-path wikilinks).
At the end of a task where a real decision was made (a choice between options, for a reason, that commits the product, architecture or brand beyond the task), propose filing it in the vault with the `vault-capture` skill. Nothing is written there without the owner's OK.
<!-- vault:end -->

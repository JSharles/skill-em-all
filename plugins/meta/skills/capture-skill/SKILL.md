---
name: capture-skill
description: Turn a procedure done in the current conversation into a reusable skill in the skill-em-all collection, then open a pull request for it. Use when the user says things like "make this a skill", "capture this as a skill", "save this workflow", "add this to my skills", "I'll need to do this again, skill it", "turn what we just did into a skill", or asks to add a skill to skill-em-all from any project, even if they don't name the repo.
---

# capture-skill

Take a procedure the user just went through in this conversation (in whatever project they are in), turn it into a skill with `skill-creator`, write it into the user's local clone of `JSharles/skill-em-all` on a new branch, and open a PR with `gh`.

The repo's own rules live in its `CLAUDE.md`. They win over anything here, so read that file once the clone is located (step 2).

## Before anything: skill-creator

Every skill in this collection is created through the `skill-creator` skill: interview, drafting, tests on sample prompts, description tuning. That is a hard rule of the repo. If `skill-creator` is not available in this session, tell the user and stop; do not write the skill by hand instead.

## Workflow

The helper script does every deterministic git/GitHub step. It is `scripts/skill_repo.py` in this skill's base directory; run it with `uv run` (no install needed) and `--help` lists everything. Below, `skill_repo` stands for `uv run <base-dir>/scripts/skill_repo.py`.

### 1. Extract the procedure from the conversation

Before asking anything, reread the conversation and write down:
- the goal the user was trying to reach, and what triggered it;
- the steps actually taken, in order, with the tools, commands and files involved;
- the corrections the user made along the way (these are the most valuable part: they are what a fresh agent would get wrong);
- inputs and outputs, and their formats;
- anything specific to this project (paths, names, IDs, internal URLs, data) that must become a parameter or be dropped;
- any secret that was used: it becomes an environment variable, never a value in the skill.

Show this summary to the user and let them fix it. That is the start of skill-creator's interview, so go straight into it from there.

### 2. Locate the clone and pick the domain

```bash
skill_repo locate
skill_repo inventory
```

If `SKILL_EM_ALL_DIR` is not set, ask the user for the path of their clone, pass it as `--repo <path>`, and suggest adding `export SKILL_EM_ALL_DIR=<path>` to their shell profile.

Read `<repo>/CLAUDE.md`. Then, using the inventory:
- if an existing skill already covers the need, propose extending it instead of creating a new one;
- otherwise pick the existing domain whose skills the user would enable on the same kind of project;
- if no domain fits, propose a new one (kebab-case, short) and get the user's OK. Don't force a skill into a domain where it doesn't belong.

### 3. Create a worktree on a new branch

```bash
skill_repo start add-skill/<skill-name>      # or update-skill/<skill-name>
```

It prints the worktree path. All writes go there, so the user's clone, its current branch and any uncommitted work stay untouched. Pass `--worktree <path>` to every later command. For a new domain:

```bash
skill_repo --worktree <path> new-domain <domain> "<one-line description>"
```

### 4. Build the skill with skill-creator

Run skill-creator's loop with the skill directory set to `<worktree>/plugins/<domain>/skills/<skill-name>/`. Conventions from the repo to respect while writing:
- everything in English (SKILL.md, references, comments), even when the skill is about French content;
- `name` equals the folder name; the `description` says what the skill does and when to use it, with the phrasings the user would naturally type;
- deterministic or repetitive steps become scripts in `scripts/` (Python via `uv run` with PEP 723 inline dependencies, or Node with a one-command install), each with `--help` and readable errors;
- secrets come from environment variables listed in the SKILL.md;
- long details go to `references/`, keeping SKILL.md lean;
- documentation is part of the skill: write `README.md` in the skill folder for humans (what it does, example phrasings that trigger it, steps, requirements and environment variables, files), and add a row for the skill in `plugins/<domain>/README.md` (for a new domain, `new-domain` creates that file: fill in its purpose);
- generalize: the skill must work in other projects, not just replay this conversation.

skill-creator's test workspace (`<skill-name>-workspace/`) is gitignored, so it won't end up in the PR.

### 5. Version, README, validation

```bash
skill_repo --worktree <path> bump <domain> minor   # new skill or capability
                                                  # patch: fix, major: behavior change
skill_repo --worktree <path> check                 # regenerates README table + runs CI checks
```

A brand-new domain starts at `0.1.0` and needs no bump. Fix anything `check` reports before going on; it fails when a README is missing or the domain README doesn't mention the skill.

### 6. Confirm, then publish

Show the user what will be pushed: the domain, the skill's file tree, its description, the version change, and the local test command:

```bash
claude --plugin-dir <worktree>/plugins/<domain>
```

Pushing and opening a PR is visible outside this machine, so wait for an explicit yes. Then write the PR body to a temp file (what the skill does, where it came from in one sentence, files added, version bump, how to test) and run:

```bash
skill_repo --worktree <path> publish --title "Add <skill-name> skill to <domain>" --body-file <file>
```

Commit message and PR text are in English. The command prints the PR URL: give it to the user, with the worktree path and `git worktree remove <path>` for cleanup after merge.

## When things go wrong

- `gh` not authenticated: ask the user to run `gh auth login`, then rerun `publish` (it is safe to rerun until the push succeeds).
- Branch already exists: choose another name, or ask whether to continue the existing branch.
- `check` fails: fix the reported files; never skip validation, CI runs the same checks.

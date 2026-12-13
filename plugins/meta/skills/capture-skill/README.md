# capture-skill

Turn a procedure you just went through in a conversation, in any project, into a reusable skill in this collection, then open a pull request for it.

## When it triggers

Say something like:

- "turn what we just did into a skill"
- "make this a skill" / "capture this as a skill"
- "save this workflow, I'll need it again"
- "add this to my skills"

## What it does

1. **Summarizes the procedure** from the conversation: goal, steps, tools, the corrections you made, project-specific values to turn into parameters, secrets to turn into environment variables. You review and fix the summary.
2. **Locates your clone** and lists the existing domains and skills. If an existing skill already covers the need, it proposes extending it. Otherwise it proposes a domain (existing or new) for you to approve.
3. **Creates a git worktree** on a new branch (`add-skill/<name>`) under `<clone>/.worktrees/`. Your clone's current branch and uncommitted work are never touched.
4. **Builds the skill with skill-creator**, following the repo's `CLAUDE.md` (English only, scripts with `uv run`, no secrets), including the skill's `README.md` and the domain README entry.
5. **Bumps the plugin version**, regenerates the root README table and runs the same validation as CI.
6. **Shows you the result** and waits for your explicit yes before pushing the branch and opening the PR with `gh`. If you approved upfront ("go ahead and open the PR"), it publishes directly.

## Requirements

| Requirement | Why |
| --- | --- |
| `SKILL_EM_ALL_DIR` | Absolute path to your local clone of `JSharles/skill-em-all`. If unset, the skill asks for the path. Add `export SKILL_EM_ALL_DIR=...` to your shell profile. |
| `git`, [`uv`](https://docs.astral.sh/uv/) | Branch and worktree handling; runs the helper script with no install. |
| [`gh`](https://cli.github.com/), authenticated | Opens the pull request. |
| `skill-creator` skill | Mandatory for every skill created in this repo. If it is missing, capture-skill stops and tells you. |

## Files

- `SKILL.md`: instructions for the agent.
- `scripts/skill_repo.py`: deterministic git/GitHub steps (`locate`, `inventory`, `start`, `new-domain`, `bump`, `check`, `publish`). Run `uv run scripts/skill_repo.py --help`.
- `evals/`: test cases used with skill-creator.

## Cleanup

After the PR is merged:

```bash
git -C "$SKILL_EM_ALL_DIR" worktree remove .worktrees/add-skill-<name>
claude plugin marketplace update skill-em-all
```

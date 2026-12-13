# meta

Skills for growing the skill-em-all collection itself. Enable this domain on every machine where you want to turn work done in any project into new skills.

## Install

```bash
claude plugin marketplace add JSharles/skill-em-all   # once per machine
claude plugin install meta@skill-em-all
```

## Skills

| Skill | What it does |
| --- | --- |
| [`capture-skill`](skills/capture-skill/README.md) | Turns a procedure you just did in a conversation into a skill (through skill-creator), writes it to your local clone on a new branch and opens a PR once you approve. |

## Requirements

- A local clone of `JSharles/skill-em-all`, with `SKILL_EM_ALL_DIR` pointing to it.
- `git`, [`uv`](https://docs.astral.sh/uv/), and [`gh`](https://cli.github.com/) authenticated with `gh auth login`.
- The `skill-creator` skill available in the session.

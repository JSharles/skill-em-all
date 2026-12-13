#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Deterministic git/GitHub steps for capture-skill.

Works on the owner's local clone of the skill-em-all repo, found through the
SKILL_EM_ALL_DIR environment variable (or --repo). Each new skill is prepared
in its own git worktree, so the clone's current branch and uncommitted work
are never touched.

Subcommands:
  locate                       check the clone and print its path
  inventory [--json]           list domains and skills with their descriptions
  start <branch>               fetch origin and create a worktree on a new
                               branch from origin/<default>; prints its path
  new-domain <domain> <desc>   (in a worktree) add plugins/<domain>/plugin.json
                               at 0.1.0 and its marketplace.json entry
  bump <domain> <level>        (in a worktree) bump plugin.json version
                               (level: patch | minor | major)
  check                        (in a worktree) regenerate README table, validate
  publish --title T --body-file F [--message M]
                               (in a worktree) commit everything, push the
                               branch and open a PR with gh; prints the PR URL

Run every subcommand after `start` with --worktree <path> (the path `start`
printed). Requirements: git, and gh authenticated (`gh auth login`) for publish.

Environment:
  SKILL_EM_ALL_DIR   absolute path to the local clone of JSharles/skill-em-all
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MARKETPLACE_NAME = "skill-em-all"
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Fail(Exception):
    pass


def run(cmd: list[str], cwd: Path, check: bool = True) -> str:
    try:
        res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError:
        raise Fail(f"`{cmd[0]}` is not installed or not on PATH")
    if check and res.returncode != 0:
        raise Fail(f"`{' '.join(cmd)}` failed:\n{(res.stderr or res.stdout).strip()}")
    return res.stdout.strip()


def find_repo(arg: str | None) -> Path:
    raw = arg or os.environ.get("SKILL_EM_ALL_DIR")
    if not raw:
        raise Fail(
            "SKILL_EM_ALL_DIR is not set. Ask the user where their clone of "
            "JSharles/skill-em-all is, then pass --repo <path> (and suggest adding "
            "`export SKILL_EM_ALL_DIR=<path>` to their shell profile)."
        )
    repo = Path(raw).expanduser().resolve()
    mp = repo / ".claude-plugin" / "marketplace.json"
    if not mp.is_file():
        raise Fail(f"{repo} does not look like the skill-em-all clone (no .claude-plugin/marketplace.json)")
    name = json.loads(mp.read_text(encoding="utf-8")).get("name")
    if name != MARKETPLACE_NAME:
        raise Fail(f"{mp} declares marketplace {name!r}, expected {MARKETPLACE_NAME!r}")
    return repo


def worktree(args) -> Path:
    if not args.worktree:
        raise Fail("this subcommand needs --worktree <path> (the path printed by `start`)")
    wt = Path(args.worktree).expanduser().resolve()
    if not (wt / ".claude-plugin" / "marketplace.json").is_file():
        raise Fail(f"{wt} is not a skill-em-all worktree")
    return wt


def default_branch(repo: Path) -> str:
    out = run(["git", "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], repo, check=False)
    return out.removeprefix("refs/remotes/origin/") if out else "main"


def read_frontmatter(skill_md: Path) -> dict:
    import yaml

    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    return yaml.safe_load(text.split("\n---", 1)[0][3:]) or {}


# ---------------------------------------------------------------- subcommands

def cmd_locate(args) -> None:
    repo = find_repo(args.repo)
    branch = run(["git", "branch", "--show-current"], repo)
    dirty = run(["git", "status", "--porcelain"], repo)
    print(f"repo: {repo}")
    print(f"current branch: {branch or '(detached)'}")
    print(f"uncommitted changes: {'yes (left untouched, work happens in a worktree)' if dirty else 'no'}")


def cmd_inventory(args) -> None:
    root = worktree(args) if args.worktree else find_repo(args.repo)
    mp = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    domains = []
    for entry in mp.get("plugins", []):
        pdir = root / "plugins" / entry["name"]
        pj_path = pdir / ".claude-plugin" / "plugin.json"
        pj = json.loads(pj_path.read_text(encoding="utf-8")) if pj_path.is_file() else {}
        skills = []
        sdir = pdir / "skills"
        for s in sorted(p for p in sdir.iterdir() if p.is_dir()) if sdir.is_dir() else []:
            fm = read_frontmatter(s / "SKILL.md") if (s / "SKILL.md").is_file() else {}
            skills.append({"name": s.name, "description": " ".join(str(fm.get("description", "")).split())})
        domains.append({
            "domain": entry["name"],
            "version": pj.get("version"),
            "description": entry.get("description") or pj.get("description", ""),
            "skills": skills,
        })
    if args.json:
        print(json.dumps(domains, indent=2))
        return
    for d in domains:
        print(f"## {d['domain']} (v{d['version']}): {d['description']}")
        for s in d["skills"]:
            print(f"  - {s['name']}: {s['description']}")
        if not d["skills"]:
            print("  (no skills)")


def cmd_start(args) -> None:
    repo = find_repo(args.repo)
    branch = args.branch
    if not re.match(r"^[a-z0-9][a-z0-9/._-]*$", branch):
        raise Fail(f"invalid branch name {branch!r} (use lowercase, e.g. add-skill/<skill-name>)")
    run(["git", "fetch", "--quiet", "origin"], repo)
    base = f"origin/{default_branch(repo)}"
    if run(["git", "branch", "--list", branch], repo) or run(
        ["git", "ls-remote", "--heads", "origin", branch], repo
    ):
        raise Fail(f"branch {branch!r} already exists locally or on origin; pick another name")
    path = repo / ".worktrees" / branch.replace("/", "-")
    if path.exists():
        raise Fail(f"{path} already exists; remove it with `git worktree remove {path}`")
    run(["git", "worktree", "add", "--quiet", "-b", branch, str(path), base], repo)
    print(path)


def cmd_new_domain(args) -> None:
    wt = worktree(args)
    domain = args.domain
    if not KEBAB.match(domain):
        raise Fail(f"domain {domain!r} must be kebab-case")
    pdir = wt / "plugins" / domain
    if pdir.exists():
        raise Fail(f"plugins/{domain} already exists")
    (pdir / ".claude-plugin").mkdir(parents=True)
    (pdir / "skills").mkdir()
    manifest = {
        "name": domain,
        "version": "0.1.0",
        "description": args.description,
        "author": {"name": "JSharles", "url": "https://github.com/JSharles"},
        "repository": "https://github.com/JSharles/skill-em-all",
    }
    (pdir / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (pdir / "README.md").write_text(
        f"# {domain}\n\n{args.description}\n\n"
        "TODO: say which kind of project this domain fits.\n\n"
        f"## Install\n\n```bash\nclaude plugin marketplace add JSharles/skill-em-all   # once per machine\n"
        f"claude plugin install {domain}@skill-em-all\n```\n\n"
        "## Skills\n\n| Skill | What it does |\n| --- | --- |\n",
        encoding="utf-8",
    )
    mp_path = wt / ".claude-plugin" / "marketplace.json"
    mp = json.loads(mp_path.read_text(encoding="utf-8"))
    mp["plugins"].append({"name": domain, "source": f"./plugins/{domain}", "description": args.description})
    mp["plugins"].sort(key=lambda e: e["name"])
    mp_path.write_text(json.dumps(mp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"created plugins/{domain} (v0.1.0), its README.md and its marketplace entry")


def cmd_bump(args) -> None:
    wt = worktree(args)
    path = wt / "plugins" / args.domain / ".claude-plugin" / "plugin.json"
    if not path.is_file():
        raise Fail(f"plugins/{args.domain}/.claude-plugin/plugin.json not found")
    pj = json.loads(path.read_text(encoding="utf-8"))
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)", str(pj.get("version", "0.0.0")))
    if not m:
        raise Fail(f"version {pj.get('version')!r} is not semver")
    major, minor, patch = map(int, m.groups())
    if args.level == "major":
        new = f"{major + 1}.0.0"
    elif args.level == "minor":
        new = f"{major}.{minor + 1}.0"
    else:
        new = f"{major}.{minor}.{patch + 1}"
    old = pj.get("version")
    pj["version"] = new
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.domain}: {old} -> {new}")


def cmd_check(args) -> None:
    wt = worktree(args)
    for script in ("readme.py", "validate.py"):
        res = subprocess.run(["uv", "run", "--quiet", str(wt / "scripts" / script), "--root", str(wt)],
                             capture_output=True, text=True)
        sys.stdout.write(res.stdout)
        if res.returncode != 0:
            raise Fail(res.stderr.strip() or f"{script} failed")


def cmd_publish(args) -> None:
    wt = worktree(args)
    cmd_check(args)
    branch = run(["git", "branch", "--show-current"], wt)
    base = default_branch(wt)
    run(["git", "add", "-A"], wt)
    if run(["git", "status", "--porcelain"], wt):
        run(["git", "commit", "--quiet", "-m", args.message or args.title], wt)
    if not run(["git", "rev-list", f"origin/{base}..HEAD"], wt):
        raise Fail("the branch has no changes compared to origin/" + base)
    run(["git", "push", "--quiet", "-u", "origin", branch], wt)
    existing = run(["gh", "pr", "view", branch, "--json", "url", "--jq", ".url"], wt, check=False)
    if existing.startswith("http"):
        print(existing)
        return
    url = run(["gh", "pr", "create", "--base", base, "--head", branch,
               "--title", args.title, "--body-file", args.body_file], wt)
    print(url)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", help="path to the local clone (default: $SKILL_EM_ALL_DIR)")
    parser.add_argument("--worktree", help="worktree path printed by `start`")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("locate", help="check the clone and print its path").set_defaults(fn=cmd_locate)
    p = sub.add_parser("inventory", help="list domains and skills")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_inventory)
    p = sub.add_parser("start", help="create a worktree on a new branch")
    p.add_argument("branch", help="e.g. add-skill/pdf-invoices")
    p.set_defaults(fn=cmd_start)
    p = sub.add_parser("new-domain", help="create a new domain plugin")
    p.add_argument("domain")
    p.add_argument("description")
    p.set_defaults(fn=cmd_new_domain)
    p = sub.add_parser("bump", help="bump a domain's plugin version")
    p.add_argument("domain")
    p.add_argument("level", choices=["patch", "minor", "major"])
    p.set_defaults(fn=cmd_bump)
    sub.add_parser("check", help="regenerate README table and validate").set_defaults(fn=cmd_check)
    p = sub.add_parser("publish", help="commit, push and open the PR")
    p.add_argument("--title", required=True, help="PR title (also the commit message by default)")
    p.add_argument("--body-file", required=True, help="markdown file with the PR body")
    p.add_argument("--message", help="commit message, if different from the title")
    p.set_defaults(fn=cmd_publish)
    args = parser.parse_args()
    try:
        args.fn(args)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

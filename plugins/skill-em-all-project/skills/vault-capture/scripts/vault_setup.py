#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Set up a project's folder in the docs vault (techne-vault by default), link it, and file docs into it.

Shared by the vault skills of the skill-em-all-project plugin: the source is
plugins/skill-em-all-project/shared/vault/vault_setup.py, copied into each skill
by scripts/sync_shared.py. Edit the source, never a copy.

Five commands. Each one that writes only prints its plan unless --yes is given,
and none of them overwrites a document unless it is named with --replace.

  init     Create the project's folder in the vault (product/ architecture/
           decisions/ guides/ brand/ metrics/, each with a .gitkeep), add the
           project's row (code repos, board) to the vault README's Projects
           table, and create the vault itself (private repo + README) when
           --create-vault is given. A project can have several code repos
           (--repo once per repo); running init again with a new --repo adds
           it to the project's row. Existing folders and rows are kept: only
           what is missing is added.
  scan     List the documentation already in a code repo (README, docs/,
           ADRs...) with a hint of where each file could go in the vault.
           Read-only.
  list     List the project's documents (path, type, status, title) and the
           next free ADR number, to find related docs and name new ones.
           Read-only.
  write    Add documents (already written to the vault schema) to the
           project's folder, after checking their name and frontmatter, and
           replace existing ones only when given with --replace (an edit the
           user approved). Marks the targets of `supersedes` as superseded.
           Brand files (images, palettes) go to brand/ next to their
           companion note. One commit for the whole batch.
  pointer  Add a short "Documentation" section to the code repo's CLAUDE.md
           (or AGENTS.md) pointing agents to the project's vault folder, or
           bring an older version of that section up to date: through a pull
           request by default, or a direct commit with --direct.

The vault is worked on in a git clone: --vault-dir uses your local clone (only
the files this script adds are committed), otherwise the vault (--vault, default
$DOCS_REPO) is cloned to a temporary folder. --no-push commits without pushing.

Requirements: git; the GitHub CLI `gh` signed in with the `repo` scope (and
`read:project` to find the board linked to a code repo).

Exit codes: 0 success, 1 failure while applying, 2 blocked before applying.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

SKILL_DIR = Path(__file__).resolve().parent.parent
README_TEMPLATE = SKILL_DIR / "assets" / "vault-README.md"
DEFAULT_VAULT_NAME = "techne-vault"
VAULT_DESCRIPTION = "Technical and product documentation of all my projects, one folder per project."

FOLDERS = ["product", "architecture", "decisions", "guides", "brand", "metrics"]
TYPES = {
    "product": {"vision", "prd", "persona", "user-research"},
    "architecture": {"arc42-section"},
    "decisions": {"adr"},
    "guides": {"tutorial", "how-to", "reference", "explanation"},
    "brand": {"brand-guideline", "brand-asset"},
    "metrics": {"metric", "report"},
}
STATUSES = {"draft", "active", "superseded", "archived"}
REQUIRED = ["type", "project", "status", "created", "updated"]
RELATIONS = ["related", "based_on", "supersedes"]
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REPO_SLUG = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
NAME_PATTERNS = {
    "decisions": re.compile(r"^\d{4}-[a-z0-9]+(-[a-z0-9]+)*\.md$"),
    "architecture": re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.md$"),
}
DEFAULT_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
ASSET_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.[a-z0-9]+$")
WIKILINK = re.compile(r"^\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]$")
BODY_WIKILINK = re.compile(r"!?\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
START, END = "<!-- projects:start -->", "<!-- projects:end -->"
POINTER_START, POINTER_END = "<!-- vault:start -->", "<!-- vault:end -->"
POINTER_BRANCH = "vault-pointer"


class Blocked(Exception):
    pass


class Failed(Exception):
    pass


# --------------------------------------------------------------------------- shell


def run(*cmd: str, cwd: Path | None = None, check: bool = True) -> str:
    try:
        r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError:
        raise Blocked(f"`{cmd[0]}` is not installed")
    if check and r.returncode != 0:
        raise Failed((r.stderr or r.stdout).strip() or f"{' '.join(cmd)} failed")
    return r.stdout


def gh(*args: str) -> str:
    try:
        return run("gh", *args)
    except Blocked:
        raise Blocked("the GitHub CLI `gh` is not installed (https://cli.github.com), then run `gh auth login`")
    except Failed as e:
        msg = str(e)
        if "auth login" in msg or "401" in msg or "Bad credentials" in msg:
            raise Blocked("no GitHub account is signed in to gh: run `gh auth login -s repo,read:project`")
        raise


def gh_exists(path: str) -> bool:
    try:
        gh("api", path, "--silent")
        return True
    except Failed as e:
        if "404" in str(e) or "Not Found" in str(e):
            return False
        raise


def gh_user() -> str:
    return gh("api", "user", "--jq", ".login").strip()


# --------------------------------------------------------------------------- vault access


class Vault:
    """A git working copy of the vault: the user's own (--vault-dir) or a temporary clone."""

    has_origin = True

    def check_push(self, no_push: bool) -> None:
        if self.local and not self.has_origin and not no_push:
            raise Blocked(f"{self.dir} has no remote to push to: add one (git remote add origin ...) "
                          "or pass --no-push to commit locally only")

    def __init__(self, args: argparse.Namespace, tmp: Path, allow_create: bool = False):
        self.slug: str | None = args.vault
        self.new = False
        self.local = bool(args.vault_dir)
        if args.vault_dir:
            self.dir = Path(args.vault_dir).expanduser().resolve()
            if not (self.dir / ".git").exists():
                raise Blocked(f"{self.dir} is not a git clone of the vault")
            if not self.slug:
                url = run("git", "remote", "get-url", "origin", cwd=self.dir, check=False).strip()
                m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
                self.slug = m.group(1) if m else None
            self.name = self.slug.split("/")[1] if self.slug else self.dir.name
            self.has_origin = bool(run("git", "remote", cwd=self.dir, check=False).split())
            return
        self.dir = tmp / "vault"
        create = getattr(args, "create_vault", None) if allow_create else None
        if self.slug:
            if not gh_exists(f"repos/{self.slug}"):
                raise Blocked(f"vault repo {self.slug} not found or not accessible: check DOCS_REPO / --vault "
                              "(nothing is created for a vault that is set but unreachable)")
            gh("repo", "clone", self.slug, str(self.dir), "--", "--depth", "1", "--quiet")
        elif create:
            if not KEBAB.match(create):
                raise Blocked(f"vault name '{create}' is not kebab-case")
            owner = gh_user()
            self.slug = f"{owner}/{create}"
            if gh_exists(f"repos/{self.slug}"):
                raise Blocked(f"repo {self.slug} already exists: set DOCS_REPO={self.slug} to use it as the vault")
            self.new = True
            self.dir.mkdir(parents=True)
            run("git", "init", "-q", "-b", "main", cwd=self.dir)
        else:
            raise Blocked("no vault: set DOCS_REPO=<owner>/<name> (or --vault), or pass "
                          f"--create-vault [{DEFAULT_VAULT_NAME}] to create it")
        self.name = self.slug.split("/")[1]

    def branch(self) -> str:
        if self.new:
            return "main"
        return run("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=self.dir).strip()

    def url(self, path: str = "") -> str:
        if not self.slug:
            return str(self.dir / path)
        return f"https://github.com/{self.slug}/tree/{self.branch()}/{path}".rstrip("/")

    def commit(self, paths: list[str], message: str, push: bool) -> str:
        if self.new:
            gh("repo", "create", self.slug, "--private", "--description", VAULT_DESCRIPTION)
            run("git", "remote", "add", "origin", f"https://github.com/{self.slug}.git", cwd=self.dir)
        run("git", "add", "-A", "--", *paths, cwd=self.dir)
        run("git", "commit", "-q", "-m", message, "--", *paths, cwd=self.dir)
        sha = run("git", "rev-parse", "--short", "HEAD", cwd=self.dir).strip()
        if push:
            if self.new:
                gh("auth", "setup-git")
                run("git", "push", "-q", "-u", "origin", "main", cwd=self.dir)
            else:
                run("git", "push", "-q", "origin", "HEAD", cwd=self.dir)
        return sha


# --------------------------------------------------------------------------- README table


REPO_LINK = re.compile(r"\[([^\]]+)\]\(https://github\.com/[^)]+\)")
OLD_HEADER, NEW_HEADER = "| Project | Code repo | Board |", "| Project | Code repos | Board |"


def repo_cell(repos: list[str]) -> str:
    return "<br>".join(f"[{r}](https://github.com/{r})" for r in repos) if repos else "—"


def project_row(project: str, repos: list[str], board: str | None) -> str:
    board_cell = f"[Board]({board})" if board else "—"
    return f"| `{project}` | {repo_cell(repos)} | {board_cell} |"


def cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def update_readme(text: str | None, vault_name: str, project: str, repos: list[str],
                  board: str | None) -> tuple[str, list[str], list[str]]:
    """Return (new text, changes, warnings). Adds only: new repos join the row, a filled board is kept."""
    changes, warnings = [], []
    if text is None:
        text = README_TEMPLATE.read_text(encoding="utf-8").replace("__VAULT_NAME__", vault_name)
        changes.append("README.md: create (vault rules, types, statuses, links, Projects table)")
    if START not in text or END not in text:
        section = README_TEMPLATE.read_text(encoding="utf-8").split("## Projects", 1)[1]
        text = text.rstrip("\n") + "\n\n## Projects" + section
        changes.append("README.md: append the Projects table (the rest of the README is kept)")
    head, rest = text.split(START, 1)
    table, tail = rest.split(END, 1)
    lines = [l for l in table.strip("\n").split("\n") if l.strip()]
    if lines and lines[0].strip() == OLD_HEADER:
        lines[0] = NEW_HEADER
        changes.append("README.md: rename the Projects table's column to 'Code repos' (a project can have several)")
    new_row = project_row(project, repos, board)
    for i, line in enumerate(lines):
        c = cells(line)
        if c and c[0].strip("`") == project:
            old_repos = REPO_LINK.findall(c[1])
            added = [r for r in repos if r not in old_repos]
            repos_cell = repo_cell(old_repos + added) if added else c[1]
            board_cell = c[2]
            new_board = cells(new_row)[2]
            if board_cell == "—":
                board_cell = new_board
            elif new_board != "—" and new_board != board_cell:
                warnings.append(f"README.md already links {project}'s board to {board_cell}: kept as is (not {new_board})")
            merged = [c[0], repos_cell, board_cell]
            if merged != c[:3]:
                lines[i] = "| " + " | ".join(merged) + " |"
                if added:
                    changes.append(f"README.md: link {', '.join(added)} to {project}'s row"
                                   + (f" (already linked: {', '.join(old_repos)})" if old_repos else ""))
                if board_cell != c[2]:
                    changes.append(f"README.md: link the board to {project}'s row")
            break
    else:
        lines.append(new_row)
        changes.append(f"README.md: add {project}'s row to the Projects table ({new_row})")
    text = head + START + "\n" + "\n".join(lines) + "\n" + END + tail
    return text, changes, warnings


# --------------------------------------------------------------------------- init


def find_boards(repo: str) -> list[dict]:
    owner, name = repo.split("/")
    q = ("query($o:String!,$n:String!){repository(owner:$o,name:$n){projectsV2(first:20)"
         "{nodes{title url closed}}}}")
    try:
        data = json.loads(gh("api", "graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"n={name}"))
    except Failed as e:
        raise Failed(f"cannot list the boards linked to {repo} ({e}); the token may lack the read:project "
                     "scope (`gh auth refresh -s read:project`), or pass --board URL / --no-board")
    nodes = (((data.get("data") or {}).get("repository") or {}).get("projectsV2") or {}).get("nodes") or []
    return [n for n in nodes if not n.get("closed")]


def cmd_init(args: argparse.Namespace, tmp: Path) -> int:
    if not KEBAB.match(args.project):
        raise Blocked(f"project name '{args.project}' is not kebab-case (use the code repo's name, e.g. room-booking)")
    warnings: list[str] = []
    board = args.board
    repos = list(dict.fromkeys(args.repo or []))
    for repo in repos:
        if not REPO_SLUG.match(repo):
            raise Blocked(f"code repo '{repo}' is not owner/name")
        if not gh_exists(f"repos/{repo}"):
            raise Blocked(f"code repo {repo} not found or not accessible")
    if repos and not board and not args.no_board:
        boards: dict[str, dict] = {}
        for repo in repos:
            try:
                for b in find_boards(repo):
                    boards.setdefault(b["url"], b)
            except Failed as e:
                warnings.append(str(e))
        if len(boards) == 1:
            board = next(iter(boards))
        elif len(boards) > 1:
            warnings.append("several boards are linked to the code repos, none is used: pass --board with one of "
                            + ", ".join(f"{b['title']} <{b['url']}>" for b in boards.values()))
    vault = Vault(args, tmp, allow_create=True)
    vault.check_push(args.no_push)
    root = vault.dir / args.project
    readme_path = vault.dir / "README.md"
    old = readme_path.read_text(encoding="utf-8") if readme_path.exists() else None
    readme, changes, w = update_readme(old, vault.name, args.project, repos, board)
    warnings += w
    touched = ["README.md"] if readme != old else []
    missing = [f for f in FOLDERS if not (root / f).is_dir()]
    if root.is_dir():
        kept = [f for f in FOLDERS if f not in missing]
        others = sorted(p.name for p in root.iterdir() if p.name not in FOLDERS)
        warnings.append(f"folder {args.project}/ already exists: kept {', '.join(kept) or 'nothing'}"
                        + (f"; other entries left untouched: {', '.join(others)}" if others else ""))
    for f in missing:
        changes.append(f"{args.project}/{f}/.gitkeep: create")
        touched.append(f"{args.project}/{f}/.gitkeep")

    print("PLAN")
    print(f"  Vault          {vault.slug or vault.dir}" + (" (private, NEW)" if vault.new else "")
          + (f" (local clone {vault.dir})" if vault.local and vault.slug else ""))
    print(f"  Project        {args.project}/")
    print(f"  Code repos     {', '.join(repos) or '— (none given)'}")
    print(f"  Board          {board or '— (none linked)'}")
    for c in changes:
        print(f"  Change         {c}")
    if not changes:
        print("  Change         nothing: the project is already set up in the vault")
    if vault.new:
        print(f"  Remember       export DOCS_REPO={vault.slug}  (add it to your shell profile)")
    for w in warnings:
        print(f"WARNING  {w}")
    if not changes:
        return 0
    if not args.yes:
        print("\nNothing written. Re-run with --yes once the plan is validated.")
        return 0

    readme_path.write_text(readme, encoding="utf-8")
    for f in missing:
        (root / f).mkdir(parents=True, exist_ok=True)
        (root / f / ".gitkeep").write_text("", encoding="utf-8")
    msg = f"Set up {args.project} in the vault" if not vault.new else f"Create the vault and set up {args.project}"
    sha = vault.commit(touched, msg, push=not args.no_push)
    print("\nDONE")
    print(f"  commit   {sha}" + ("" if not args.no_push else " (not pushed)"))
    print(f"  folder   {vault.url(args.project)}")
    if vault.new:
        print(f"\nAdd this to your shell profile: export DOCS_REPO={vault.slug}")
    return 0


# --------------------------------------------------------------------------- scan

SKIP = {".git", "node_modules", "vendor", "dist", "build", "out", ".next", "target", ".venv", "venv",
        "__pycache__", "coverage", ".github", ".claude", ".cursor", ".turbo", ".cache"}
DOC_EXT = {".md", ".mdx", ".markdown", ".rst", ".adoc", ".txt"}
ASSET_EXT = {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".pdf", ".ase", ".fig"}
DOC_DIRS = {"docs", "doc", "documentation", "adr", "adrs", "decisions", "architecture", "design", "wiki",
            "brand", "branding", "guides", "rfcs", "rfc", "specs", "spec"}
STAY = {"license", "license.md", "changelog.md", "code_of_conduct.md", "security.md", "contributing.md",
        "claude.md", "agents.md", "pull_request_template.md"}


def hint(rel: str) -> str:
    low = rel.lower()
    name = Path(low).name
    if re.match(r"^\d{4}-", name) or "/adr" in "/" + low or "decision" in low:
        return "decisions/ (adr)"
    if "arc42" in low or "architecture" in low:
        return "architecture/ (arc42-section)"
    if "brand" in low or "logo" in name or "palette" in name:
        return "brand/"
    if "metric" in low or "kpi" in low or "analytics" in low:
        return "metrics/"
    if any(k in low for k in ("vision", "prd", "persona", "requirement", "spec", "roadmap", "research")):
        return "product/"
    if any(k in low for k in ("guide", "tutorial", "how-to", "howto", "setup", "install", "getting-started",
                              "deploy", "api", "reference")):
        return "guides/"
    if name.startswith("readme"):
        return "split: product/ (vision) + guides/ (setup, usage)"
    return "to read"


def cmd_scan(args: argparse.Namespace, tmp: Path) -> int:
    if args.repo_dir:
        base = Path(args.repo_dir).expanduser().resolve()
        if not base.is_dir():
            raise Blocked(f"{base} is not a folder")
    elif args.repo:
        base = tmp / "repo"
        gh("repo", "clone", args.repo, str(base), "--", "--depth", "1", "--quiet")
    else:
        raise Blocked("pass --repo owner/name or --repo-dir PATH")
    found, stay = [], []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP)
        rel_dir = Path(dirpath).relative_to(base)
        in_doc_dir = any(part.lower() in DOC_DIRS for part in rel_dir.parts)
        for f in sorted(filenames):
            p = Path(dirpath) / f
            rel = str(rel_dir / f) if str(rel_dir) != "." else f
            ext = p.suffix.lower()
            if f.lower() in STAY:
                stay.append(rel)
            elif ext in DOC_EXT and (in_doc_dir or str(rel_dir) == "." and ext != ".txt"
                                     or re.match(r"^\d{4}-", f)):
                text = p.read_text(encoding="utf-8", errors="replace")
                title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("#")), "")
                found.append((rel, len(text.splitlines()), title, hint(rel)))
            elif ext in ASSET_EXT and in_doc_dir:
                found.append((rel, 0, "(file)", hint(rel)))
    print(f"SCAN  {args.repo or base}")
    if not found:
        print("  no documentation found")
    for rel, n, title, h in found:
        print(f"  {rel:<48} {n:>5} lines  {h:<50} {title[:60]}")
    if stay:
        print("STAYS IN THE CODE REPO (repo conventions, not product docs)")
        for rel in stay:
            print(f"  {rel}")
    return 0


# --------------------------------------------------------------------------- write


def split_frontmatter(text: str) -> tuple[dict | None, str, str]:
    if not text.startswith("---\n"):
        return None, "", text
    end = text.find("\n---", 4)
    if end == -1:
        return None, "", text
    raw = text[4:end]
    data = yaml.safe_load(raw) or {}
    return (data if isinstance(data, dict) else None), raw, text[end + 4:]


def as_date(v) -> bool:
    return isinstance(v, dt.date) or (isinstance(v, str) and bool(DATE.match(v)))


def check_doc(project: str, dest: str, src: Path, vault_dir: Path,
              replace: bool = False) -> tuple[list[str], list[str], list[str]]:
    """Return (errors, warnings, superseded targets as vault paths)."""
    errors, warnings, superseded = [], [], []
    parts = Path(dest).parts
    if len(parts) != 2 or parts[0] not in FOLDERS:
        return [f"{dest}: must be <folder>/<file> with folder in {', '.join(FOLDERS)}"], [], []
    folder, name = parts
    exists = (vault_dir / project / dest).exists()
    if exists and not replace:
        return [f"{dest}: already exists in the vault, never overwritten (pick another name, or pass it with "
                "--replace if the user approved this edit)"], [], []
    if replace and not exists:
        return [f"{dest}: --replace needs an existing document, this one does not exist (use --file)"], [], []
    if not src.is_file():
        return [f"{src}: file not found"], [], []
    if not name.endswith(".md"):
        if folder != "brand" or not ASSET_NAME.match(name):
            errors.append(f"{dest}: non-Markdown files only go to brand/, with a kebab-case name")
        return errors, warnings, superseded
    pattern = NAME_PATTERNS.get(folder, DEFAULT_NAME)
    if not pattern.match(name):
        errors.append(f"{dest}: name must match {pattern.pattern} (English, kebab-case, no date)")
    try:
        fm, _, body = split_frontmatter(src.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        return errors + [f"{dest}: invalid YAML frontmatter ({e})"], warnings, superseded
    if fm is None:
        return errors + [f"{dest}: missing YAML frontmatter"], warnings, superseded
    for k in REQUIRED:
        if k not in fm:
            errors.append(f"{dest}: missing required property `{k}`")
    if fm.get("type") is not None and fm.get("type") not in TYPES[folder]:
        errors.append(f"{dest}: type `{fm.get('type')}` not allowed in {folder}/ ({', '.join(sorted(TYPES[folder]))})")
    if "project" in fm and fm["project"] != project:
        errors.append(f"{dest}: project is `{fm['project']}`, expected `{project}`")
    if "status" in fm and fm["status"] not in STATUSES:
        errors.append(f"{dest}: status `{fm['status']}` not in {', '.join(sorted(STATUSES))}")
    for k in ("created", "updated", "date"):
        if k in fm and not as_date(fm[k]):
            errors.append(f"{dest}: `{k}` must be a date YYYY-MM-DD")
    if replace and "updated" in fm and str(fm["updated"]) != dt.date.today().isoformat():
        warnings.append(f"{dest}: edited document whose `updated` is not today ({fm['updated']})")
    if fm.get("type") == "adr":
        for k in ("date", "decision_makers"):
            if k not in fm:
                warnings.append(f"{dest}: ADR without `{k}`")
    for k, v in fm.items():
        if not re.match(r"^[a-z][a-z0-9_]*$", str(k)):
            errors.append(f"{dest}: property `{k}` is not lowercase snake_case")
        if isinstance(v, dict):
            errors.append(f"{dest}: property `{k}` is nested; properties must be flat")
    for k in ("tags",):
        for t in fm.get(k) or []:
            if not KEBAB.match(str(t)) or t in (fm.get("type"), fm.get("status"), project):
                errors.append(f"{dest}: tag `{t}` must be a kebab-case theme, not a type, status or project")
    for rel in RELATIONS:
        for link in fm.get(rel) or []:
            m = WIKILINK.match(str(link))
            if not m:
                errors.append(f"{dest}: `{rel}` entry {link!r} must be a quoted wikilink \"[[project/folder/file]]\"")
                continue
            target = m.group(1)
            if "/" not in target:
                errors.append(f"{dest}: link [[{target}]] must use the full path from the vault root")
            elif not (vault_dir / f"{target}.md").exists():
                warnings.append(f"{dest}: `{rel}` target [[{target}]] does not exist in the vault (yet)")
            elif rel == "supersedes":
                superseded.append(f"{target}.md")
    for target in BODY_WIKILINK.findall(body):
        if "/" not in target:
            warnings.append(f"{dest}: body link [[{target}]] should use the full path from the vault root")
    return errors, warnings, superseded


def mark_superseded(path: Path, today: str) -> None:
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---", 4)
    fm, body = text[:end], text[end:]
    fm = re.sub(r"(?m)^status:.*$", "status: superseded", fm)
    if re.search(r"(?m)^updated:", fm):
        fm = re.sub(r"(?m)^updated:.*$", f"updated: {today}", fm)
    path.write_text(fm + body, encoding="utf-8")


def cmd_write(args: argparse.Namespace, tmp: Path) -> int:
    if not KEBAB.match(args.project):
        raise Blocked(f"project name '{args.project}' is not kebab-case")
    pairs = []  # (source, destination, replace)
    for flag, specs, replace in (("--file", args.file or [], False), ("--replace", args.replace or [], True)):
        for spec in specs:
            if "=" not in spec:
                raise Blocked(f"{flag} {spec!r}: expected SOURCE=FOLDER/NAME, "
                              "e.g. ./adr.md=decisions/0001-use-postgres.md")
            src, dest = spec.split("=", 1)
            pairs.append((Path(src).expanduser().resolve(), dest.strip("/"), replace))
    if not pairs:
        raise Blocked("nothing to write: pass --file SOURCE=FOLDER/NAME (new document) or --replace (approved edit)")
    dests = [d for _, d, _ in pairs]
    if len(set(dests)) != len(dests):
        raise Blocked("two --file entries have the same destination")
    vault = Vault(args, tmp)
    vault.check_push(args.no_push)
    if not (vault.dir / args.project).is_dir():
        raise Blocked(f"{args.project}/ does not exist in the vault: run `init` first")
    errors, warnings, superseded = [], [], []
    for src, dest, replace in pairs:
        e, w, s = check_doc(args.project, dest, src, vault.dir, replace)
        errors += e
        warnings += w
        superseded += s
    for _, dest, _ in pairs:
        if dest.startswith("brand/") and not dest.endswith(".md"):
            note = str(Path(dest).with_suffix(".md"))
            if note not in dests and not (vault.dir / args.project / note).exists():
                warnings.append(f"{dest}: no companion note {note} (type brand-asset) in this batch or the vault")
    print("PLAN")
    print(f"  Vault          {vault.slug or vault.dir}")
    for src, dest, replace in pairs:
        print(f"  {'Replace' if replace else 'Add':<15}{args.project}/{dest}  (from {src})")
    for s in sorted(set(superseded)):
        print(f"  Mark           {s}: status superseded")
    for w in warnings:
        print(f"WARNING  {w}")
    for e in errors:
        print(f"BLOCKED  {e}")
    if errors:
        return 2
    if not args.yes:
        print("\nNothing written. Re-run with --yes once the plan is validated.")
        return 0
    today = dt.date.today().isoformat()
    touched = []
    for src, dest, _ in pairs:
        target = vault.dir / args.project / dest
        shutil.copyfile(src, target)
        touched.append(f"{args.project}/{dest}")
        keep = target.parent / ".gitkeep"
        if keep.exists():
            keep.unlink()
            touched.append(f"{args.project}/{Path(dest).parent}/.gitkeep")
    for s in sorted(set(superseded)):
        mark_superseded(vault.dir / s, today)
        touched.append(s)
    n = len(pairs)
    message = args.message or f"Add {n} doc{'s' if n > 1 else ''} to {args.project}"
    sha = vault.commit(touched, message, push=not args.no_push)
    print("\nDONE")
    print(f"  commit   {sha}" + ("" if not args.no_push else " (not pushed)"))
    for _, dest, _ in pairs:
        print(f"  doc      {vault.url(f'{args.project}/{dest}')}")
    return 0


# --------------------------------------------------------------------------- list


def cmd_list(args: argparse.Namespace, tmp: Path) -> int:
    if not KEBAB.match(args.project):
        raise Blocked(f"project name '{args.project}' is not kebab-case")
    vault = Vault(args, tmp)
    root = vault.dir / args.project
    if not root.is_dir():
        projects = sorted(p.name for p in vault.dir.iterdir() if p.is_dir() and not p.name.startswith("."))
        raise Blocked(f"{args.project}/ does not exist in the vault (projects: {', '.join(projects) or 'none'}): "
                      "set it up with the vault-setup skill first")
    print(f"PROJECT  {args.project}/  in {vault.slug or vault.dir}")
    numbers = []
    for folder in FOLDERS:
        files = sorted(p for p in (root / folder).glob("*") if p.is_file() and p.name != ".gitkeep") \
            if (root / folder).is_dir() else []
        print(f"  {folder}/" + ("  (empty)" if not files else ""))
        for f in files:
            m = re.match(r"^(\d{4})-", f.name)
            if folder == "decisions" and m:
                numbers.append(int(m.group(1)))
            if f.suffix != ".md":
                print(f"    {f.name}")
                continue
            try:
                fm, _, body = split_frontmatter(f.read_text(encoding="utf-8"))
            except yaml.YAMLError:
                fm, body = None, ""
            fm = fm or {}
            title = next((l.lstrip("# ").strip() for l in body.splitlines() if l.startswith("# ")), "")
            print(f"    {f.name:<44} {str(fm.get('type', '?')):<16} {str(fm.get('status', '?')):<11} {title[:60]}")
    print(f"NEXT ADR  {max(numbers, default=0) + 1:04d}")
    return 0


# --------------------------------------------------------------------------- pointer


def pointer_block(vault_slug: str, branch: str, project: str) -> str:
    url = f"https://github.com/{vault_slug}/tree/{branch}/{project}"
    readme = f"https://github.com/{vault_slug}/blob/{branch}/README.md"
    return (f"{POINTER_START}\n## Documentation\n\n"
            f"This project's documentation lives in the vault, not in this repo: [{vault_slug}/{project}]({url}).\n"
            f"Write product, architecture, decision, guide, brand and metrics docs there, following the rules in "
            f"the [vault README]({readme}) (folders, types, frontmatter, full-path wikilinks).\n"
            f"At the end of a task where a real decision was made (a choice between options, for a reason, that "
            f"commits the product, architecture or brand beyond the task), propose filing it in the vault with the "
            f"`vault-capture` skill. Nothing is written there without the owner's OK.\n{POINTER_END}\n")


def cmd_pointer(args: argparse.Namespace, tmp: Path) -> int:
    if not args.vault:
        raise Blocked("pass --vault owner/name (or set DOCS_REPO) so the link points to the right vault")
    if args.repo_dir:
        base = Path(args.repo_dir).expanduser().resolve()
        if not (base / ".git").exists():
            raise Blocked(f"{base} is not a git clone")
        if not args.direct and run("git", "status", "--porcelain", cwd=base).strip():
            raise Blocked(f"{base} has uncommitted changes: commit or stash them first (the PR needs a new branch)")
    elif args.repo:
        base = tmp / "repo"
        gh("repo", "clone", args.repo, str(base), "--", "--depth", "1", "--quiet")
    else:
        raise Blocked("pass --repo owner/name or --repo-dir PATH")
    vault_branch = args.vault_branch
    if not vault_branch:
        try:
            vault_branch = gh("api", f"repos/{args.vault}", "--jq", ".default_branch").strip() or "main"
        except (Failed, Blocked):
            vault_branch = "main"
    target = next((f for f in ("CLAUDE.md", "AGENTS.md") if (base / f).exists()), "CLAUDE.md")
    path = base / target
    old = path.read_text(encoding="utf-8") if path.exists() else None
    print("PLAN")
    print(f"  Code repo      {args.repo or base}")
    block = pointer_block(args.vault, vault_branch, args.project)
    current = None
    if old is not None and POINTER_START in old and POINTER_END in old:
        start, end = old.index(POINTER_START), old.index(POINTER_END) + len(POINTER_END)
        current = old[start:end]
        if current.strip() == block.strip():
            print(f"  Change         nothing: {target} already points to the vault")
            return 0
    mode = "direct commit on the current branch" if args.direct else f"pull request from branch {POINTER_BRANCH}"
    action = ("update its Documentation section to the current version" if current is not None
              else "append a Documentation section" if old is not None else "create with a Documentation section")
    print(f"  Change         {target}: {action}")
    print(f"  How            {mode}" + (" (not pushed)" if args.no_push else ""))
    print("  Section")
    for line in block.splitlines():
        print(f"    {line}")
    if not args.yes:
        print("\nNothing written. Re-run with --yes once the plan is validated.")
        return 0
    start_branch = run("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=base).strip()
    if not args.direct:
        if run("git", "rev-parse", "--verify", "--quiet", POINTER_BRANCH, cwd=base, check=False).strip():
            raise Failed(f"branch {POINTER_BRANCH} already exists in {base}")
        run("git", "checkout", "-q", "-b", POINTER_BRANCH, cwd=base)
    if current is not None:
        text = old.replace(current, block.rstrip("\n"), 1)
    else:
        text = (old.rstrip("\n") + "\n\n" if old else "") + block
    path.write_text(text, encoding="utf-8")
    run("git", "add", "--", target, cwd=base)
    run("git", "commit", "-q", "-m", "Point agents to the project's docs in the vault", "--", target, cwd=base)
    print("\nDONE")
    if args.no_push:
        print(f"  commit   {run('git', 'rev-parse', '--short', 'HEAD', cwd=base).strip()} (not pushed)")
        if not args.direct:
            run("git", "checkout", "-q", start_branch, cwd=base)
            print(f"  branch   {POINTER_BRANCH} (you are back on {start_branch})")
        return 0
    if args.direct:
        run("git", "push", "-q", "origin", "HEAD", cwd=base)
        print(f"  pushed   {target} on the current branch")
        return 0
    run("git", "push", "-q", "-u", "origin", POINTER_BRANCH, cwd=base)
    pr = run("gh", "pr", "create", "--head", POINTER_BRANCH, "--title", "Point agents to the project's docs in the vault",
             "--body", f"Adds a Documentation section to `{target}` so agents write the project's docs in "
                       f"`{args.vault}/{args.project}` instead of this repo.", cwd=base).strip()
    print(f"  pr       {pr}")
    run("git", "checkout", "-q", start_branch, cwd=base, check=False)
    return 0


# --------------------------------------------------------------------------- main


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Run `<command> --help` for each command's options.")
    sub = p.add_subparsers(dest="command", required=True)

    def vault_opts(sp):
        sp.add_argument("--vault", default=os.environ.get("DOCS_REPO"),
                        help="owner/name of the vault repo (default: $DOCS_REPO)")
        sp.add_argument("--vault-dir", help="use this local clone of the vault instead of a temporary clone")
        sp.add_argument("--no-push", action="store_true", help="commit without pushing")
        sp.add_argument("--yes", action="store_true", help="apply the plan (otherwise only print it)")

    sp = sub.add_parser("init", help="create the project's folder in the vault and its Projects row",
                        epilog="Example: vault_setup.py init --project room-booking --repo me/room-api --repo me/room-web --yes")
    sp.add_argument("--project", required=True, help="project folder name, kebab-case (usually the code repo name)")
    sp.add_argument("--repo", action="append", metavar="OWNER/NAME",
                    help="code repo to link; repeat for a project with several repos (one already linked is kept)")
    sp.add_argument("--board", help="URL of the GitHub Project to link (default: the one linked to the repos, "
                                    "if there is only one)")
    sp.add_argument("--no-board", action="store_true", help="do not look for a board")
    sp.add_argument("--create-vault", nargs="?", const=DEFAULT_VAULT_NAME, metavar="NAME",
                    help=f"no vault yet: create it, private, with this name (default: {DEFAULT_VAULT_NAME})")
    vault_opts(sp)

    sp = sub.add_parser("scan", help="list the docs already in a code repo, read-only")
    sp.add_argument("--repo", help="owner/name of the code repo (cloned to a temporary folder)")
    sp.add_argument("--repo-dir", help="local folder of the code repo")

    sp = sub.add_parser("list", help="list the project's docs and the next ADR number, read-only")
    sp.add_argument("--project", required=True)
    sp.add_argument("--vault", default=os.environ.get("DOCS_REPO"),
                    help="owner/name of the vault repo (default: $DOCS_REPO)")
    sp.add_argument("--vault-dir", help="use this local clone of the vault instead of a temporary clone")

    sp = sub.add_parser("write", help="add docs to the project's vault folder, or replace approved edits",
                        epilog="Example: vault_setup.py write --project acme "
                               "--file /tmp/adr.md=decisions/0001-use-postgres.md --yes")
    sp.add_argument("--project", required=True)
    sp.add_argument("--file", action="append", metavar="SOURCE=FOLDER/NAME",
                    help="new document (or brand file) and its destination inside the project folder; repeatable")
    sp.add_argument("--replace", action="append", metavar="SOURCE=FOLDER/NAME",
                    help="new content for an EXISTING document, for an edit the user approved; repeatable")
    sp.add_argument("--message", help="commit message (default: Add N docs to <project>)")
    vault_opts(sp)

    sp = sub.add_parser("pointer", help="add a Documentation section pointing to the vault in the code repo's CLAUDE.md")
    sp.add_argument("--project", required=True)
    sp.add_argument("--repo", help="owner/name of the code repo (cloned to a temporary folder)")
    sp.add_argument("--repo-dir", help="local clone of the code repo (the branch is created there)")
    sp.add_argument("--vault", default=os.environ.get("DOCS_REPO"), help="owner/name of the vault (default: $DOCS_REPO)")
    sp.add_argument("--vault-branch", help="vault default branch (default: asked to GitHub, else main)")
    sp.add_argument("--direct", action="store_true", help="commit on the current branch instead of opening a PR")
    sp.add_argument("--no-push", action="store_true", help="commit without pushing or opening a PR")
    sp.add_argument("--yes", action="store_true", help="apply the plan (otherwise only print it)")

    args = p.parse_args()
    handler = {"init": cmd_init, "scan": cmd_scan, "list": cmd_list, "write": cmd_write,
               "pointer": cmd_pointer}[args.command]
    with tempfile.TemporaryDirectory(prefix="vault-setup-") as t:
        try:
            return handler(args, Path(t))
        except Blocked as e:
            print(f"BLOCKED  {e}")
            return 2
        except Failed as e:
            print(f"FAILED  {e}")
            if "403" in str(e) or "permission" in str(e).lower():
                print("HINT    the gh token is not allowed to do this (scope or organization policy): "
                      "`gh auth refresh -s repo,read:project`")
            return 1


if __name__ == "__main__":
    sys.exit(main())

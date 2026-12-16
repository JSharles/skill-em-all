#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Validate the skill-em-all repository.

Checks:
  - every *.json file in the repo parses (except test fixtures under
    evals/<case>/files/);
  - .claude-plugin/marketplace.json has name, owner and plugins, and every
    plugin entry points to an existing ./plugins/<name> directory whose
    plugin.json has the same name and a semver version;
  - every plugins/<domain>/skills/<skill>/SKILL.md has YAML frontmatter with a
    non-empty `description` of at most 1024 characters and a `name` equal to
    the folder name;
  - domain and skill names are kebab-case, and every plugin name starts with
    `skill-em-all-` (the skill namespace in Claude Code is the plugin name);
  - every plugin directory is listed in marketplace.json;
  - every domain has a README.md that mentions each of its skills, and every
    skill has its own README.md (user-facing documentation);
  - the skills table in README.md is up to date (see scripts/readme.py);
  - every copy of a plugin's shared files matches its source under
    plugins/<plugin>/shared/ (see scripts/sync_shared.py).

Usage:
  uv run scripts/validate.py [--root PATH]

Exit code is 0 when everything is valid, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PLUGIN_PREFIX = "skill-em-all-"
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
MAX_DESCRIPTION = 1024  # Agent Skills limit, enforced by the Claude marketplace
SKIP_DIRS = {".git", ".worktrees", "node_modules", ".venv", "__pycache__"}


def read_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError("missing YAML frontmatter (file must start with ---)")
    parts = text.split("\n---", 1)
    if len(parts) < 2:
        raise ValueError("unterminated YAML frontmatter")
    data = yaml.safe_load(parts[0][3:]) or {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data


def validate(root: Path) -> list[str]:
    errors: list[str] = []

    def rel(p: Path) -> str:
        return str(p.relative_to(root))

    # 1. Every JSON file parses.
    for p in sorted(root.rglob("*.json")):
        parts = p.relative_to(root).parts
        if SKIP_DIRS & set(parts) or any(part.endswith("-workspace") for part in parts):
            continue
        # Test fixtures (evals/<case>/files/) mirror real projects, whose JSON
        # files (tsconfig with comments, for example) are not ours to validate.
        if "evals" in parts and "files" in parts[parts.index("evals"):]:
            continue
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{rel(p)}: invalid JSON ({e})")

    # 2. Marketplace.
    mp_path = root / ".claude-plugin" / "marketplace.json"
    if not mp_path.is_file():
        return errors + [".claude-plugin/marketplace.json is missing"]
    try:
        mp = json.loads(mp_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return errors  # already reported
    for field in ("name", "owner", "plugins"):
        if field not in mp:
            errors.append(f"marketplace.json: missing `{field}`")
    listed: set[str] = set()
    for i, entry in enumerate(mp.get("plugins", [])):
        name = entry.get("name", "")
        where = f"marketplace.json plugins[{i}] ({name or '?'})"
        if not KEBAB.match(name):
            errors.append(f"{where}: name must be kebab-case")
        if not name.startswith(PLUGIN_PREFIX):
            errors.append(f"{where}: name must start with {PLUGIN_PREFIX!r} (e.g. {PLUGIN_PREFIX}{name})")
        listed.add(name)
        source = entry.get("source")
        expected = f"./plugins/{name}"
        if source != expected:
            errors.append(f"{where}: source should be {expected!r}, got {source!r}")
            continue
        manifest = root / "plugins" / name / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            errors.append(f"{where}: {rel(manifest)} is missing")
            continue
        try:
            pj = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if pj.get("name") != name:
            errors.append(f"{rel(manifest)}: name {pj.get('name')!r} != marketplace entry {name!r}")
        if not SEMVER.match(str(pj.get("version", ""))):
            errors.append(f"{rel(manifest)}: `version` must be semver (x.y.z)")

    # 3. Plugins on disk vs marketplace, and skills.
    plugins_dir = root / "plugins"
    for domain in sorted(p for p in plugins_dir.iterdir() if p.is_dir()) if plugins_dir.is_dir() else []:
        if domain.name not in listed:
            errors.append(f"plugins/{domain.name}: not listed in marketplace.json")
        skills_dir = domain / "skills"
        domain_readme = domain / "README.md"
        domain_doc = domain_readme.read_text(encoding="utf-8") if domain_readme.is_file() else None
        if domain_doc is None:
            errors.append(f"plugins/{domain.name}/README.md is missing (domain documentation)")
        elif "TODO:" in domain_doc:
            errors.append(f"plugins/{domain.name}/README.md still contains a TODO placeholder")
        if not skills_dir.is_dir():
            continue
        for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            where = rel(skill)
            if not KEBAB.match(skill.name):
                errors.append(f"{where}: folder name must be kebab-case")
            if not (skill / "README.md").is_file():
                errors.append(f"{where}/README.md is missing (skill documentation)")
            if domain_doc is not None and skill.name not in domain_doc:
                errors.append(f"plugins/{domain.name}/README.md does not mention skill {skill.name!r}")
            skill_md = skill / "SKILL.md"
            if not skill_md.is_file():
                errors.append(f"{where}: SKILL.md is missing")
                continue
            try:
                fm = read_frontmatter(skill_md)
            except (ValueError, yaml.YAMLError) as e:
                errors.append(f"{rel(skill_md)}: {e}")
                continue
            if fm.get("name") != skill.name:
                errors.append(f"{rel(skill_md)}: name {fm.get('name')!r} must equal folder name {skill.name!r}")
            desc = fm.get("description")
            if not isinstance(desc, str) or not desc.strip():
                errors.append(f"{rel(skill_md)}: `description` is missing or empty")
            elif len(desc) > MAX_DESCRIPTION:
                errors.append(f"{rel(skill_md)}: `description` is {len(desc)} characters, the limit is "
                              f"{MAX_DESCRIPTION} (claude.ai cuts it and the marketplace warns)")

    # 4. README skills table is current.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import readme  # noqa: E402

    try:
        if not readme.is_up_to_date(root):
            errors.append("README.md: skills table is out of date, run `uv run scripts/readme.py`")
    except ValueError as e:
        errors.append(f"README.md: {e}")

    # 5. Copies of shared files match their source.
    import sync_shared  # noqa: E402

    errors += sync_shared.check(root)

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="repository root (default: the repo containing this script)")
    args = parser.parse_args()
    root = args.root.resolve()
    errors = validate(root)
    if errors:
        print(f"✗ {len(errors)} problem(s) found:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("✓ Repository is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())

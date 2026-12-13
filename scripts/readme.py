#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Regenerate the domains/skills table in README.md.

The table lives between the markers
  <!-- skills:start -->  and  <!-- skills:end -->
and is built from marketplace.json, each plugin.json and each SKILL.md
frontmatter (first sentence of the description).

Usage:
  uv run scripts/readme.py           # rewrite README.md in place
  uv run scripts/readme.py --check   # exit 1 if README.md is out of date
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

START = "<!-- skills:start -->"
END = "<!-- skills:end -->"


def _first_sentence(text: str) -> str:
    text = " ".join(text.split())
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    return (m.group(1) if m else text).replace("|", "\\|")


def render(root: Path) -> str:
    mp = json.loads((root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    lines: list[str] = []
    for entry in sorted(mp.get("plugins", []), key=lambda e: e["name"]):
        name = entry["name"]
        pdir = root / "plugins" / name
        pj = json.loads((pdir / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        lines.append(f"### [`{name}`](plugins/{name}/README.md) (v{pj.get('version', '?')})")
        lines.append("")
        lines.append(entry.get("description") or pj.get("description", ""))
        lines.append("")
        lines.append(f"Install: `/plugin install {name}@{mp['name']}`")
        lines.append("")
        lines.append("| Skill | What it does |")
        lines.append("| --- | --- |")
        skills_dir = pdir / "skills"
        for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()) if skills_dir.is_dir() else []:
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            fm = yaml.safe_load(text.split("\n---", 1)[0][3:]) or {}
            path = f"plugins/{name}/skills/{skill.name}/README.md"
            lines.append(f"| [`{skill.name}`]({path}) | {_first_sentence(str(fm.get('description', '')))} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _split(readme: str) -> tuple[str, str, str]:
    if START not in readme or END not in readme:
        raise ValueError(f"markers {START} / {END} not found")
    head, rest = readme.split(START, 1)
    body, tail = rest.split(END, 1)
    return head, body, tail


def is_up_to_date(root: Path) -> bool:
    readme = (root / "README.md").read_text(encoding="utf-8")
    _, body, _ = _split(readme)
    return body.strip() == render(root).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="repository root (default: the repo containing this script)")
    parser.add_argument("--check", action="store_true", help="only check, do not write")
    args = parser.parse_args()
    root = args.root.resolve()
    path = root / "README.md"
    try:
        head, _, tail = _split(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError) as e:
        print(f"✗ README.md: {e}", file=sys.stderr)
        return 1
    new = f"{head}{START}\n{render(root)}{END}{tail}"
    if args.check:
        if is_up_to_date(root):
            print("✓ README.md is up to date")
            return 0
        print("✗ README.md is out of date, run `uv run scripts/readme.py`", file=sys.stderr)
        return 1
    path.write_text(new, encoding="utf-8")
    print("✓ README.md updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())

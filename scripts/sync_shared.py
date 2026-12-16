#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Copy each plugin's shared files into the skills that use them.

A skill must be self-contained: `npx skills` installs each skill on its own, so
a skill can never read a file from another skill's folder. When several skills
of a plugin need the same file (rules, templates, a script), the single source
lives in `plugins/<plugin>/shared/`, and `plugins/<plugin>/shared/sync.json`
maps each source (relative to shared/) to its copies (relative to the plugin):

    {"vault/vault_setup.py": ["skills/vault-setup/scripts/vault_setup.py", ...]}

Edit the source, never a copy, then run this script. `--check` changes nothing
and fails when a copy is missing or differs from its source (run by
scripts/validate.py, so CI catches a forgotten sync or an edited copy).

Usage:
  uv run scripts/sync_shared.py           # write the copies
  uv run scripts/sync_shared.py --check   # verify only

Exit code is 0 when the copies are (or now are) in sync, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


def plan(root: Path) -> tuple[list[tuple[Path, Path]], list[str]]:
    """Return ([(source, copy)], errors in the sync.json files)."""
    pairs, errors = [], []
    for manifest in sorted((root / "plugins").glob("*/shared/sync.json")):
        shared = manifest.parent
        plugin = shared.parent
        where = manifest.relative_to(root)
        try:
            mapping = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{where}: invalid JSON ({e})")
            continue
        for src_rel, copies in mapping.items():
            src = shared / src_rel
            if not src.is_file():
                errors.append(f"{where}: source {src_rel} does not exist in {shared.relative_to(root)}")
                continue
            for copy_rel in copies:
                pairs.append((src, plugin / copy_rel))
    return pairs, errors


def check(root: Path) -> list[str]:
    """Problems found, without changing anything (used by validate.py)."""
    pairs, errors = plan(root)
    for src, copy in pairs:
        if not copy.is_file():
            errors.append(f"{copy.relative_to(root)} is missing: run `uv run scripts/sync_shared.py`")
        elif copy.read_bytes() != src.read_bytes():
            errors.append(f"{copy.relative_to(root)} differs from {src.relative_to(root)}: edit the source "
                          "under shared/, then run `uv run scripts/sync_shared.py`")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="verify the copies, change nothing")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="repository root (default: the repo containing this script)")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.check:
        errors = check(root)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        print("✗ shared files out of sync" if errors else "✓ shared files in sync",
              file=sys.stderr if errors else sys.stdout)
        return 1 if errors else 0
    pairs, errors = plan(root)
    if errors:
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    changed = 0
    for src, copy in pairs:
        if copy.is_file() and copy.read_bytes() == src.read_bytes():
            continue
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, copy)
        changed += 1
        print(f"  copied {src.relative_to(root)} -> {copy.relative_to(root)}")
    print(f"✓ {changed} file(s) updated, {len(pairs) - changed} already in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())

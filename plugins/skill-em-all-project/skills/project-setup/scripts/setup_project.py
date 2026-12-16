#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Set up a brand-new project on GitHub: code repo, GitHub Project board, vault folder.

Without --yes, nothing is created: the script checks everything and prints the
plan (use it for the preview). With --yes, it creates, in this order:

  1. the private code repo <owner>/<name>, with the description and a README
     that links to the project's folder in the vault;
  2. a private GitHub Project titled <name>, linked to the code repo, with
     Status options Backlog, In Progress, Review, Done and a Board view;
  3. the project's folder in the docs vault (DOCS_REPO), through the bundled
     copy of vault-setup's script: `vault_setup.py init` (six folders with a
     .gitkeep, a row with the repo and the board in the vault README's
     Projects table), then `vault_setup.py pointer --direct` (a Documentation
     section in the new repo's CLAUDE.md, committed straight to main);
  4. a local clone of the code repo in --dest (skipped if the folder exists).

Without a vault, --create-vault NAME has vault-setup create it (private, with
the vault README holding its rules) in the same run. Without a vault and without
--create-vault, no docs are created anywhere: run vault-setup later.

Requirements: the GitHub CLI (`gh`), signed in with the `repo` and `project`
scopes (`gh auth refresh -s project`); git; uv (runs vault_setup.py).

Environment:
  DOCS_REPO   owner/name of the private docs vault (or --docs-repo).

Exit codes: 0 success, 1 failure while creating, 2 blocked before creating.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# Default name of the docs vault. Named after Techne, the owner's studio for
# Product Engineers, which reads this vault. The vault holds the docs of the
# user's own projects, not Techne's docs. Any other name works.
DEFAULT_VAULT_NAME = "techne-vault"
# Copy of vault-setup's script, kept in sync from plugins/skill-em-all-project/shared/vault/.
# Each skill carries its own copy because `npx skills` installs skills one by one.
VAULT_SETUP = Path(__file__).resolve().parent / "vault_setup.py"
VAULT_FOLDERS = "product, architecture, decisions, guides, brand, metrics"

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
STATUS_OPTIONS = [
    ("Backlog", "GRAY", "Not started yet"),
    ("In Progress", "BLUE", "Being worked on"),
    ("Review", "PURPLE", "Waiting for review"),
    ("Done", "GREEN", "Finished"),
]


class GhError(Exception):
    pass


def gh(*args: str, input_text: str | None = None) -> str:
    try:
        r = subprocess.run(["gh", *args], capture_output=True, text=True, input=input_text)
    except FileNotFoundError:
        raise GhError("the GitHub CLI `gh` is not installed (https://cli.github.com)")
    if r.returncode != 0:
        raise GhError((r.stderr or r.stdout).strip() or f"gh {' '.join(args)} failed")
    return r.stdout


def gh_json(*args: str) -> dict:
    return json.loads(gh(*args) or "{}")


def exists(path: str) -> bool:
    try:
        gh("api", path, "--silent")
        return True
    except GhError as e:
        if "404" in str(e) or "Not Found" in str(e):
            return False
        raise


def graphql(query: str, **variables: str) -> dict:
    args = ["api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        args += ["-f", f"{k}={v}"]
    data = gh_json(*args)
    if data.get("errors"):
        raise GhError("; ".join(e.get("message", "") for e in data["errors"]))
    return data["data"]


def put_file(repo: str, path: str, content: str, message: str, branch: str | None = None) -> None:
    args = ["api", "-X", "PUT", f"repos/{repo}/contents/{path}",
            "-f", f"message={message}",
            "-f", f"content={base64.b64encode(content.encode()).decode()}"]
    if branch:
        args += ["-f", f"branch={branch}"]
    gh(*args)


def preflight(name: str, docs_repo: str | None, dest: Path, new_docs: str | None = None) -> dict:
    """Check everything; return a state dict with blockers and warnings."""
    s: dict = {"blockers": [], "warnings": [], "docs_ok": False, "clone": True, "new_docs": None}
    if not VAULT_SETUP.exists():
        s["blockers"].append(f"{VAULT_SETUP} is missing: reinstall the skill")
    if not KEBAB.match(name):
        s["blockers"].append(f"repo name '{name}' is not kebab-case (e.g. my-project)")
    try:
        s["owner"] = gh("api", "user", "--jq", ".login").strip()
    except GhError as e:
        if "not installed" in str(e):
            s["blockers"].append(f"{e}: install it, then run `gh auth login`")
        elif "auth login" in str(e) or "401" in str(e) or "Bad credentials" in str(e):
            s["blockers"].append("no GitHub account is signed in to gh (or its token is invalid): "
                                 "run `gh auth login -s repo,project`")
        else:
            s["blockers"].append(f"cannot reach GitHub with gh: {e}")
        return s
    headers = gh("api", "-i", "user").split("\r\n\r\n")[0].lower()
    m = re.search(r"x-oauth-scopes:([^\n]*)", headers)
    if not m:  # fine-grained tokens and GitHub App tokens do not report scopes
        s["warnings"].append(
            "cannot check this token's permissions (fine-grained or app token): creating the repo or "
            "the Project may be refused; a classic token from `gh auth login -s repo,project` is checked")
    else:
        scopes = {x.strip() for x in m.group(1).split(",")}
        missing = [x for x in ("repo", "project") if x not in scopes]
        if missing:
            s["blockers"].append(
                f"gh token lacks the {', '.join(missing)} scope(s): run `gh auth refresh -s {','.join(missing)}`")
    if not s["blockers"] and exists(f"repos/{s['owner']}/{name}"):
        s["blockers"].append(f"repo {s['owner']}/{name} already exists: pick another name")
    if new_docs and not docs_repo:
        if not KEBAB.match(new_docs):
            s["blockers"].append(f"vault name '{new_docs}' is not kebab-case")
        elif exists(f"repos/{s['owner']}/{new_docs}"):
            s["blockers"].append(f"repo {s['owner']}/{new_docs} already exists: set DOCS_REPO={s['owner']}/{new_docs} "
                                 "to use it, or pick another name")
        else:
            s["new_docs"] = f"{s['owner']}/{new_docs}"
            s["docs_ok"] = True
            s["docs_branch"] = "main"
    elif not docs_repo:
        s["warnings"].append("DOCS_REPO is not set: no docs folder will be created (re-run with "
                             "--create-vault NAME to create the vault, or run vault-setup later)")
    else:
        try:
            info = gh_json("api", f"repos/{docs_repo}")
            s["docs_branch"] = info["default_branch"]
            if not info.get("permissions", {}).get("push"):
                s["warnings"].append(f"no write access to {docs_repo}: no docs folder will be created "
                                     "(fix the access, then run vault-setup)")
            elif exists(f"repos/{docs_repo}/contents/{name}?ref={s['docs_branch']}"):
                s["blockers"].append(f"{docs_repo} already has a folder '{name}': pick another name")
            else:
                s["docs_ok"] = True
        except GhError:
            s["warnings"].append(f"vault {docs_repo} not found or not accessible: no docs folder will be created "
                                 "(check DOCS_REPO, then run vault-setup)")
    if (dest / name).exists():
        s["clone"] = False
        s["warnings"].append(f"folder {dest / name} already exists: the clone will be skipped")
    return s


def print_plan(name: str, desc: str, docs_repo: str | None, dest: Path, s: dict) -> None:
    if "owner" not in s:  # gh unusable: a plan would be meaningless
        for b in s["blockers"]:
            print(f"BLOCKED  {b}")
        return
    owner = s.get("owner", "<owner>")
    print("PLAN")
    print(f"  Code repo      {owner}/{name} (private)")
    print(f"  Description    {desc}")
    print(f"  Board          GitHub Project '{name}' (private), linked to the repo,")
    print("                 columns Backlog / In Progress / Review / Done, empty")
    vault = s["new_docs"] or docs_repo
    if s["new_docs"]:
        print(f"  Vault          {vault} (private, NEW, with the vault README holding its rules)")
    if s["docs_ok"]:
        print(f"  Vault folder   {vault}: {name}/ with six empty folders (each with a .gitkeep):")
        print(f"                 {VAULT_FOLDERS};")
        print(f"                 {name}'s row (code repo, board) in the README's Projects table,")
        print(f"                 committed to {s['docs_branch']} (vault-setup init)")
        print(f"  Pointer        {owner}/{name}: CLAUDE.md with a Documentation section pointing to the vault,")
        print("                 committed straight to main (vault-setup pointer --direct)")
    else:
        print("  Vault folder   none (no usable vault)")
    if s["new_docs"]:
        print(f"  Remember       export DOCS_REPO={vault}  (add it to your shell profile)")
    print(f"  Clone          {dest / name}" if s["clone"] else "  Clone          skipped")
    for w in s["warnings"]:
        print(f"WARNING  {w}")
    for b in s["blockers"]:
        print(f"BLOCKED  {b}")


def create(name: str, desc: str, docs_repo: str | None, dest: Path, s: dict, done: dict) -> dict:
    """Create everything; `done` records each step as it succeeds, for partial-failure reports."""
    owner = s["owner"]
    repo = f"{owner}/{name}"
    vault = s["new_docs"] or docs_repo

    gh("repo", "create", name, "--private", "--description", desc)
    done["repo"] = f"https://github.com/{repo}"
    readme = f"# {name}\n\n{desc}\n"
    if s["docs_ok"]:
        docs_url = f"https://github.com/{vault}/tree/{s['docs_branch']}/{name}"
        readme += f"\n## Documentation\n\nThe project's documentation lives in [{vault}/{name}]({docs_url}).\n"
    put_file(repo, "README.md", readme, "Add README")

    ids = graphql(
        "query($o:String!,$r:String!){user(login:$o){id} repository(owner:$o,name:$r){id}}",
        o=owner, r=name)
    project = graphql(
        "mutation($owner:ID!,$repo:ID!,$title:String!){createProjectV2(input:{ownerId:$owner,"
        "repositoryId:$repo,title:$title}){projectV2{id url}}}",
        owner=ids["user"]["id"], repo=ids["repository"]["id"], title=name,
    )["createProjectV2"]["projectV2"]
    done["board"] = project["url"]
    try:
        graphql("mutation($p:ID!,$d:String!){updateProjectV2(input:{projectId:$p,"
                "shortDescription:$d,public:false}){projectV2{id}}}", p=project["id"], d=desc)
        set_status_options(project["id"])
        graphql("mutation($p:ID!){createProjectV2View(input:{projectId:$p,name:\"Board\","
                "layout:BOARD_LAYOUT}){projectV2View{id}}}", p=project["id"])
    except GhError as e:
        done.setdefault("warnings", []).append(f"board created but not fully configured: {e}")

    if s["docs_ok"]:
        init = ["init", "--project", name, "--repo", repo, "--board", project["url"], "--yes"]
        init += ["--create-vault", s["new_docs"].split("/")[1]] if s["new_docs"] else ["--vault", vault]
        vault_setup(*init)
        if s["new_docs"]:
            done["vault"] = f"https://github.com/{vault}"
        done["docs"] = docs_url
        vault_setup("pointer", "--project", name, "--repo", repo, "--vault", vault,
                    "--vault-branch", s["docs_branch"], "--direct", "--yes")
        done["pointer"] = f"https://github.com/{repo}/blob/main/CLAUDE.md"

    if s["clone"]:
        dest.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["gh", "repo", "clone", repo, str(dest / name)], capture_output=True, text=True)
        if r.returncode == 0:
            done["clone"] = str(dest / name)
        else:
            done.setdefault("warnings", []).append(f"clone failed: {r.stderr.strip()}")
    return done


def vault_setup(*args: str) -> str:
    """Run the bundled copy of vault-setup's script; raise GhError with its output on failure."""
    r = subprocess.run(["uv", "run", "--quiet", "--script", str(VAULT_SETUP), *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        out = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if l.strip())
        raise GhError(f"vault_setup.py {args[0]} failed:\n{out}")
    return r.stdout


def set_status_options(project_id: str) -> None:
    data = graphql(
        "query($p:ID!){node(id:$p){... on ProjectV2{field(name:\"Status\"){"
        "... on ProjectV2SingleSelectField{id options{id name}}}}}}", p=project_id)
    field = data["node"]["field"]
    existing = {o["name"]: o["id"] for o in field["options"]}
    opts = []
    for opt_name, color, d in STATUS_OPTIONS:
        o = {"name": opt_name, "color": color, "description": d}
        if opt_name in existing:
            o["id"] = existing[opt_name]
        opts.append(o)
    body = json.dumps({
        "query": "mutation($f:ID!,$o:[ProjectV2SingleSelectFieldOptionInput!]){"
                 "updateProjectV2Field(input:{fieldId:$f,singleSelectOptions:$o}){clientMutationId}}",
        "variables": {"f": field["id"], "o": opts},
    })
    out = json.loads(gh("api", "graphql", "--input", "-", input_text=body))
    if out.get("errors"):
        raise GhError("; ".join(e.get("message", "") for e in out["errors"]))


def main() -> int:
    p = argparse.ArgumentParser(
        description="Set up a new project: private code repo, GitHub Project board, vault folder. "
                    "Prints the plan only, unless --yes is given.",
        epilog="Example: uv run setup_project.py --name room-booking "
               "--description 'Book gym rooms from a phone.' --yes",
    )
    p.add_argument("--name", required=True, help="repo name, kebab-case")
    p.add_argument("--description", required=True, help="one or two sentences, in English")
    p.add_argument("--docs-repo", default=os.environ.get("DOCS_REPO"),
                   help="owner/name of the docs vault (default: $DOCS_REPO)")
    p.add_argument("--create-vault", nargs="?", const=DEFAULT_VAULT_NAME, metavar="NAME",
                   help=f"no vault yet: have vault-setup create it with this name (default: {DEFAULT_VAULT_NAME}); "
                        "ignored when DOCS_REPO/--docs-repo is set")
    p.add_argument("--dest", default=".", help="folder to clone into (default: current folder)")
    p.add_argument("--yes", action="store_true", help="create everything (otherwise plan only)")
    a = p.parse_args()

    dest = Path(a.dest).expanduser().resolve()
    desc = " ".join(a.description.split())
    try:
        s = preflight(a.name, a.docs_repo, dest, a.create_vault)
    except GhError as e:
        print(f"BLOCKED  {e}")
        return 2
    print_plan(a.name, desc, a.docs_repo, dest, s)
    if s["blockers"]:
        return 2
    if not a.yes:
        print("\nNothing created. Re-run with --yes once the plan is validated.")
        return 0
    done: dict = {}
    try:
        create(a.name, desc, a.docs_repo, dest, s, done)
    except GhError as e:
        print(f"\nFAILED  {e}")
        if "403" in str(e) or "Resource not accessible" in str(e) or "permission" in str(e).lower():
            print("HINT    the gh token is not allowed to do this step (scope, fine-grained token or "
                  "organization policy): `gh auth login -s repo,project` with a classic token fixes it")
        created = {k: v for k, v in done.items() if k != "warnings"}
        print("CREATED BEFORE THE FAILURE")
        for k, v in created.items():
            print(f"  {k:<9} {v}")
        if not created:
            print("  nothing")
        return 1
    print("\nCREATED")
    for k in ("repo", "board", "vault", "docs", "pointer", "clone"):
        if k in done:
            print(f"  {k:<9} {done[k]}")
    if s["new_docs"]:
        print(f"\nAdd this to your shell profile: export DOCS_REPO={s['new_docs']}")
    for w in done.get("warnings", []):
        print(f"WARNING  {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

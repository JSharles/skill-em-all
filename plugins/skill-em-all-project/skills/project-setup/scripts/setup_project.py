#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Set up a brand-new project on GitHub: code repo, GitHub Project board, docs folder.

Without --yes, nothing is created: the script checks everything and prints the
plan (use it for the preview). With --yes, it creates, in this order:

  1. the private code repo <owner>/<name>, with the description and a README
     that links to the project's docs;
  2. a private GitHub Project titled <name>, linked to the code repo, with
     Status options Backlog, In Progress, Review, Done and a Board view;
  3. <name>/README.md in the docs repo (DOCS_REPO), committed to its default
     branch; if there is no usable docs repo, docs/README.md in the code repo;
  4. a local clone of the code repo in --dest (skipped if the folder exists).

Requirements: the GitHub CLI (`gh`), signed in with the `repo` and `project`
scopes (`gh auth refresh -s project`).

Environment:
  DOCS_REPO   owner/name of the private central docs repo (or --docs-repo).

Without a docs repo, --create-docs-repo NAME creates it (private, with a README
explaining its purpose) in the same run; otherwise docs fall back to the code repo.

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

# Default name of the central docs repo (the "vault"). Named after Techne, the
# owner's studio for Product Engineers, which reads this vault. The vault holds
# the docs of the user's own projects, not Techne's docs. Any other name works.
DEFAULT_DOCS_REPO_NAME = "techne-vault"
DOCS_REPO_DESCRIPTION = "Central technical and product documentation of all my projects, one folder per project."
DOCS_REPO_README = """# Documentation

Central technical and product documentation of all my projects. Private.

- One folder per project, named after the project's code repo, created by the `project-setup` skill.
- Code repos link here and never duplicate their docs.
- Each project folder starts with a `README.md`; later steps add the other documents.
"""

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
            s["blockers"].append(f"docs repo name '{new_docs}' is not kebab-case")
        elif exists(f"repos/{s['owner']}/{new_docs}"):
            s["blockers"].append(f"repo {s['owner']}/{new_docs} already exists: set DOCS_REPO={s['owner']}/{new_docs} "
                                 "to use it, or pick another name")
        else:
            s["new_docs"] = f"{s['owner']}/{new_docs}"
            s["docs_ok"] = True
            s["docs_branch"] = "main"
    elif not docs_repo:
        s["warnings"].append("DOCS_REPO is not set: docs will go to docs/README.md in the code repo "
                             "(or re-run with --create-docs-repo NAME to create the docs repo)")
    else:
        try:
            info = gh_json("api", f"repos/{docs_repo}")
            s["docs_branch"] = info["default_branch"]
            if not info.get("permissions", {}).get("push"):
                s["warnings"].append(f"no write access to {docs_repo}: docs will go to the code repo")
            elif exists(f"repos/{docs_repo}/contents/{name}?ref={s['docs_branch']}"):
                s["blockers"].append(f"{docs_repo} already has a folder '{name}': pick another name")
            else:
                s["docs_ok"] = True
        except GhError:
            s["warnings"].append(f"docs repo {docs_repo} not found: docs will go to docs/README.md in the code repo")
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
    if s["new_docs"]:
        print(f"  Docs repo      {s['new_docs']} (private, NEW, README explaining its purpose)")
        print(f"  Docs           {s['new_docs']}: {name}/README.md")
        print(f"  Remember       export DOCS_REPO={s['new_docs']}  (add it to your shell profile)")
    elif s["docs_ok"]:
        print(f"  Docs           {docs_repo}: {name}/README.md, committed to {s['docs_branch']}")
    else:
        print(f"  Docs           {owner}/{name}: docs/README.md (fallback)")
    print(f"  Clone          {dest / name}" if s["clone"] else "  Clone          skipped")
    for w in s["warnings"]:
        print(f"WARNING  {w}")
    for b in s["blockers"]:
        print(f"BLOCKED  {b}")


def create(name: str, desc: str, docs_repo: str | None, dest: Path, s: dict, done: dict) -> dict:
    """Create everything; `done` records each step as it succeeds, for partial-failure reports."""
    owner = s["owner"]
    repo = f"{owner}/{name}"
    if s["new_docs"]:
        docs_repo = s["new_docs"]
        gh("repo", "create", docs_repo.split("/")[1], "--private", "--description", DOCS_REPO_DESCRIPTION)
        put_file(docs_repo, "README.md", DOCS_REPO_README, "Add README")
        s["docs_branch"] = gh_json("api", f"repos/{docs_repo}")["default_branch"]
        done["docs_repo"] = f"https://github.com/{docs_repo}"

    gh("repo", "create", name, "--private", "--description", desc)
    done["repo"] = f"https://github.com/{repo}"
    if s["docs_ok"]:
        docs_url = f"https://github.com/{docs_repo}/tree/{s['docs_branch']}/{name}"
        docs_link = f"[{docs_repo}/{name}]({docs_url})"
    else:
        docs_url = f"https://github.com/{repo}/tree/main/docs"
        docs_link = "[docs/](docs/README.md)"
    readme = f"# {name}\n\n{desc}\n\n## Documentation\n\nThe project's documentation lives in {docs_link}.\n"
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

    docs_readme = f"# {name}\n\n{desc}\n\n- Code: https://github.com/{repo}\n- Board: {project['url']}\n"
    if s["docs_ok"]:
        put_file(docs_repo, f"{name}/README.md", docs_readme, f"Add {name} docs", s["docs_branch"])
    else:
        put_file(repo, "docs/README.md", docs_readme, "Add docs README")
    done["docs"] = docs_url

    if s["clone"]:
        dest.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["gh", "repo", "clone", repo, str(dest / name)], capture_output=True, text=True)
        if r.returncode == 0:
            done["clone"] = str(dest / name)
        else:
            done.setdefault("warnings", []).append(f"clone failed: {r.stderr.strip()}")
    return done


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
        description="Set up a new project: private code repo, GitHub Project board, docs folder. "
                    "Prints the plan only, unless --yes is given.",
        epilog="Example: uv run setup_project.py --name room-booking "
               "--description 'Book gym rooms from a phone.' --yes",
    )
    p.add_argument("--name", required=True, help="repo name, kebab-case")
    p.add_argument("--description", required=True, help="one or two sentences, in English")
    p.add_argument("--docs-repo", default=os.environ.get("DOCS_REPO"),
                   help="owner/name of the docs repo (default: $DOCS_REPO)")
    p.add_argument("--create-docs-repo", nargs="?", const=DEFAULT_DOCS_REPO_NAME, metavar="NAME",
                   help=f"no docs repo yet: create it with this name (default: {DEFAULT_DOCS_REPO_NAME}); "
                        "ignored when DOCS_REPO/--docs-repo is set")
    p.add_argument("--dest", default=".", help="folder to clone into (default: current folder)")
    p.add_argument("--yes", action="store_true", help="create everything (otherwise plan only)")
    a = p.parse_args()

    dest = Path(a.dest).expanduser().resolve()
    desc = " ".join(a.description.split())
    try:
        s = preflight(a.name, a.docs_repo, dest, a.create_docs_repo)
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
            print(f"  {k:<6} {v}")
        if not created:
            print("  nothing")
        return 1
    print("\nCREATED")
    for k in ("docs_repo", "repo", "board", "docs", "clone"):
        if k in done:
            print(f"  {k:<9} {done[k]}")
    if s["new_docs"]:
        print(f"\nAdd this to your shell profile: export DOCS_REPO={s['new_docs']}")
    for w in done.get("warnings", []):
        print(f"WARNING  {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

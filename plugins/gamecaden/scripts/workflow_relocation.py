"""Rebind settled operation history after a move. Project files and links stay in place."""
from __future__ import annotations

if __name__ == "__main__":
    import sys
    sys.dont_write_bytecode = True
    from gamecaden_runtime import bootstrap_cli
    bootstrap_cli("relocate", no_install=True)

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import zlib

from workflow_formats import WorkflowError, canonical, json_load, request_digest, require, revision, yaml_load
from workflow_project import Project
from workflow_storage import Store, atomic_write, decode_receipt, filesystem_path, root_scope, sync_directory

BINDING = "relocation.json"
SCHEMA = "gamecaden.store-relocation.v1"


def encoded(value):
    return (canonical(value) + "\n").encode("utf-8")


def same_request(existing, request, root):
    """Allow only equivalent location fields when comparing a settled retry."""
    prior = existing["request"]["context"]
    old = Path(os.path.normpath(prior["project_root"]))
    context = dict(request["context"])
    for field in ("project_root", "base_dir", "workspace"):
        if field not in prior or field not in context:
            continue
        source = Path(os.path.normpath(prior[field]))
        if source.is_relative_to(old) and Path(os.path.normpath(context[field])) == root / source.relative_to(old):
            context[field] = prior[field]
    return request_digest({**request, "context": context}) == existing["receipt"]["request_digest"]


def binding_path(store):
    return filesystem_path(store.safe_state(store.state / BINDING))


def read_binding(store, expected_root):
    """Verify the binding on each access. Never broaden access to a whole old scope."""
    raw = binding_path(store).read_bytes()
    doc = json_load(raw.decode("utf-8"))
    require(isinstance(doc, dict) and doc.get("schema") == SCHEMA and
            doc.get("current_scope") == root_scope(expected_root), "invalid_scope",
            "This operation store is bound to another root. Audit the move before use.")
    proof = doc.pop("plan", None)
    require(proof == revision(encoded(doc)), "indeterminate", "Damaged relocation binding")
    doc["plan"] = proof
    workspace = Path(doc["workspace"])
    require(not workspace.is_absolute() and not workspace.drive and ".." not in workspace.parts,
            "invalid_scope", "Expected a project-relative workspace")
    mapping = store.guard(store.root / workspace)
    data = yaml_load(filesystem_path(mapping).read_text(encoding="utf-8-sig"))
    require(data["project"]["id"] == doc["project_id"] and
            (mapping.parent / data["project"]["root"]).resolve(strict=True) == store.root,
            "invalid_scope", "Workspace identity differs from the relocated store")
    require(isinstance(doc.get("history"), dict) and doc["history"] and
            all(re.fullmatch(r"[0-9a-f]{64}\.json", name) and isinstance(pair, list) and len(pair) == 2 and
                isinstance(pair[0], str) and re.fullmatch(r"local:[0-9a-f]{64}", pair[0]) and
                isinstance(pair[1], str) and re.fullmatch(r"[0-9a-f]{64}", pair[1])
                for name, pair in doc["history"].items()), "indeterminate", "Invalid relocation inventory")
    return doc


def origin(root, previous):
    require(previous.is_absolute() and ".." not in previous.parts and root_scope(root) != root_scope(previous),
            "invalid_scope", "Supply the original absolute physical root before the move")
    # A retained directory junction is an alias. A still-live source is a copy, not a move.
    if os.path.lexists(previous):
        require(previous.resolve(strict=True) == root, "invalid_scope",
                "The previous root still exists separately. Do not import a live copy.")


def check_settlement(data, partials, repairs):
    """Only the original root can finish a partial extraction."""
    rec = data["receipt"]
    require(rec["phase"] == "settled", "operation_pending", "Finish pending operations at the original root first")
    outcome = rec["outcome"]
    if outcome == "ok":
        require(not rec.get("recovery_actions"), "indeterminate", "Unexpected recovery on a successful receipt")
        original = data["request"]["payload"].get("recovery_of")
        if rec["operation"] != "record.extract" or not original:
            return
    else:
        require(outcome in {"conflict", "partial"} and
                [e["code"] for e in data["errors"]] == ["revision_conflict"] and
                [a["action"] for a in rec["recovery_actions"]] == ["resolve_conflict"],
                "operation_pending", "Cannot establish a settled revision conflict")
        require(len(data["plans"]) == len(data["writes"]), "indeterminate", "Incomplete write history")
        changed = any(w["status"] in {"written", "unchanged"} and p["before"] != p["after"]
                      for p, w in zip(data["plans"], data["writes"], strict=True))
        require(changed == (outcome == "partial"), "indeterminate", "Conflict and write results differ")
        if not changed:
            return
        require(rec["operation"] == "record.extract", "operation_pending", "Unresolved partial operation")
        original = rec["request_id"]
    result = data["data"]
    identity = (rec["scope_id"], original, result["ref"]["id"], Path(result["previous_path"]), Path(result["path"]))
    (repairs if outcome == "ok" else partials).add(identity)


def inspect_files(store, source_scope, inherited):
    folder = filesystem_path(store.safe_state(store.state / "operations"))
    require(folder.is_dir(), "not_found", "No existing operation store at the destination")
    history, totals = {}, Counter()
    partials, repairs = set(), set()
    for physical in folder.glob("*.json"):
        path = store.safe_state(store.state / "operations" / physical.name)
        raw = physical.read_bytes()
        data = decode_receipt(json_load(raw.decode("utf-8")))
        rec = data["receipt"]
        request = data["request"]
        check_settlement(data, partials, repairs)
        require(store.path(rec["request_id"]).name == path.name and request["request_id"] == rec["request_id"]
                and request["operation"] == rec["operation"] and request_digest(request) == rec["request_digest"],
                "indeterminate", "Receipt name, request or digest mismatch")
        digest = hashlib.sha256(raw).hexdigest()
        pair = [rec["scope_id"], digest]
        if path.name in inherited:
            require(inherited[path.name] == pair, "invalid_scope", "Previously bound receipt changed")
        else:
            require(rec["scope_id"] == source_scope, "invalid_scope", "Unexpected or mixed operation origins")
        history[path.name] = pair
        totals["allocations"] += len(rec["allocations"])
    require(history and inherited.keys() <= history.keys(), "indeterminate",
            "Operation history is empty or missing previously bound receipts")
    require(partials <= repairs, "operation_pending",
            "A partial extraction needs a matching successful recovery_of receipt at the original root")
    return history, totals["allocations"]


def audit(store, previous, workspace, project_id):
    origin(store.root, previous)
    project = Project(store.root, {"project_root": str(store.root), "workspace": str(workspace)})
    require(project.mapping and project.mapping["project"]["id"] == project_id,
            "invalid_scope", "Confirm the project ID from the original workspace")
    rel = project.workspace.relative_to(store.root).as_posix()
    path = binding_path(store)
    prior_raw = path.read_bytes() if path.exists() else None
    prior = read_binding(store, previous) if prior_raw is not None else {}
    require(prior.get("workspace", rel) == rel, "invalid_scope", "Use the original workspace")
    history, count = inspect_files(store, root_scope(previous), prior.get("history", {}))
    inventory = json.dumps({name: item[1] for name, item in history.items()}, sort_keys=True, indent=2) + "\n"
    doc = {"schema": SCHEMA, "project_id": project_id, "workspace": rel,
           "inventory_sha256": hashlib.sha256(inventory.encode()).hexdigest(),
           "workspace_revision": project.workspace_revision, "allocations": count,
           "previous_scope": root_scope(previous), "current_scope": store.scope,
           "previous_binding": revision(prior_raw) if prior_raw is not None else None,
           "history": history}
    doc["store_id"] = prior.get("store_id") or revision(encoded([project_id, root_scope(previous), history]))
    doc["plan"] = revision(encoded(doc))
    return doc


def verify_backup(store, doc):
    def saved(name):
        return filesystem_path(backup_path(store, doc, name)).read_bytes()

    require(saved("plan.json") == encoded(doc) and revision(saved("workspace.yaml")) == doc["workspace_revision"],
            "indeterminate", "Relocation backup plan or workspace differs")
    if doc["previous_binding"]:
        require(revision(saved("previous.json")) == doc["previous_binding"],
                "indeterminate", "Previous binding backup differs")
    for name, (_, digest) in doc["history"].items():
        require(hashlib.sha256(saved("operations/" + name)).hexdigest() == digest,
                "indeterminate", "Relocation backup receipt differs")


def backup_path(store, doc, name):
    return store.safe_state(store.state / "relocations" / doc["plan"].split(":")[1] / name)


def preserve(store, doc, name, data):
    path = backup_path(store, doc, name)
    if not filesystem_path(path).exists():
        atomic_write(path, data, None, store.safe_state)
    require(filesystem_path(path).read_bytes() == data, "revision_conflict", "Existing backup differs")


def snapshot(store, doc):
    # Crash-safe to repeat. Immutable originals stay in operations/ throughout.
    for name, (_, digest) in doc["history"].items():
        path = store.safe_state(store.state / "operations" / name)
        raw = filesystem_path(path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, "revision_conflict", "Receipt changed during backup")
        preserve(store, doc, "operations/" + name, raw)
    workspace = filesystem_path(store.guard(store.root / doc["workspace"])).read_bytes()
    require(revision(workspace) == doc["workspace_revision"], "revision_conflict", "Workspace changed")
    preserve(store, doc, "workspace.yaml", workspace)
    if doc["previous_binding"]:
        prior = binding_path(store).read_bytes()
        require(revision(prior) == doc["previous_binding"], "revision_conflict", "Binding changed")
        preserve(store, doc, "previous.json", prior)
    preserve(store, doc, "plan.json", encoded(doc))


def rollback(store, doc):
    path = binding_path(store)
    saved = filesystem_path(backup_path(store, doc, "plan.json")).read_bytes()
    require(saved == encoded(doc) == path.read_bytes(), "revision_conflict", "Binding or backup changed")
    current, _ = inspect_files(store, store.scope, doc["history"])
    require(current == doc["history"], "revision_conflict", "New operations exist. Do not roll back over them.")
    workspace = filesystem_path(store.guard(store.root / doc["workspace"])).read_bytes()
    require(revision(workspace) == doc["workspace_revision"], "revision_conflict", "Workspace changed after rebinding")
    if doc["previous_binding"]:
        prior = filesystem_path(backup_path(store, doc, "previous.json")).read_bytes()
        require(revision(prior) == doc["previous_binding"], "indeterminate", "Damaged previous binding")
        atomic_write(store.state / BINDING, prior, revision(saved), store.safe_state)
    else:
        require(binding_path(store).read_bytes() == saved, "revision_conflict", "Binding changed")
        path.unlink()
        sync_directory(store.state)


def check_old_paths(project, previous, files):
    """Report literal candidates in selected text files, never infer project readiness."""
    try:
        previous.lstat()
    except FileNotFoundError:
        location = "absent"
    except OSError:
        location = "unresolved"
    else:
        try:
            location = "alias" if previous.resolve(strict=True) == project.root else "separate"
        except (OSError, RuntimeError):
            location = "unresolved"

    # Include home-relative literals such as Path.home() / "Projects/old-name".
    literals = [re.sub(r"/+", "/", previous.as_posix())]
    home = Path.home()
    if previous.is_relative_to(home) and previous != home:
        suffix = previous.relative_to(home).as_posix()
        literals.extend(prefix + suffix for prefix in ("", "~/", "$HOME/", "%USERPROFILE%/"))
    pattern = re.compile(r"(?<![\w./-])(?:" + "|".join(map(re.escape, literals)) + r")(?![\w.-])",
                         re.IGNORECASE if os.name == "nt" else 0)
    checked = {}
    for name in files:
        relative = Path(name)
        require(not relative.anchor and ".." not in relative.parts, "invalid_scope",
                "Check only project-relative files")
        path = project.path(relative, project.root)
        data = project.read_bytes(path)
        require(b"\0" not in data, "invalid_request", "Check only UTF-8 text files")
        lines = data.decode("utf-8-sig").splitlines()
        checked[relative.as_posix()] = [i for i, line in enumerate(lines, 1)
                                        if pattern.search(re.sub(r"[\\/]+", "/", line))]
    project.check_snapshot()
    return {"old_root": location, "candidate_lines": checked}


def relocate(action, root, project_id, *, previous=None, workspace="game-workflow/workspace.yaml", plan=None,
             expected_inventory=None, check_files=()):
    root = Path(root).resolve(strict=True)
    ctx = {"project_root": str(root), "workspace": str(workspace)}
    project = Project(root, ctx)
    store = Store(root, project.path)
    require(action in {"audit", "apply", "verify", "rollback"}, "invalid_request", "Unknown relocation action")
    require(action not in {"apply", "rollback"} or plan, "invalid_request", "Supply the audited plan digest")
    if check_files:
        require(action in {"audit", "verify"} and previous, "invalid_request",
                "--check-file requires audit or verify and --from-root")
    with store.lock(write=action in {"apply", "rollback"}):
        retry = False
        if action == "apply" and binding_path(store).is_file():
            prior = json_load(binding_path(store).read_text(encoding="utf-8"))
            retry = prior.get("plan") == plan
        if action in {"audit", "apply"} and not retry:
            require(previous, "invalid_request", "Supply --from-root without resolving old junctions")
            doc = audit(store, Path(previous), workspace, project_id)
            require(expected_inventory is None or expected_inventory == doc["inventory_sha256"],
                    "revision_conflict", "Receipt inventory differs from the independent snapshot")
            if action == "apply":
                require(plan == doc["plan"], "revision_conflict", "Audit changed. Review a fresh plan.")
                snapshot(store, doc)
                require(doc == audit(store, Path(previous), workspace, project_id),
                        "revision_conflict", "Project changed during relocation")
                verify_backup(store, doc)
                atomic_write(store.state / BINDING, encoded(doc), doc["previous_binding"], store.safe_state)
                require(read_binding(store, root) == doc, "indeterminate", "Check relocation after interrupted apply")
        else:
            require(binding_path(store).is_file(), "not_found", "No relocation binding")
            doc = read_binding(store, root)
            require(doc["project_id"] == project_id and doc["workspace"] == project.workspace.relative_to(root).as_posix(),
                    "invalid_scope", "Unexpected project or workspace")
            require(not plan or plan == doc["plan"], "revision_conflict", "Unexpected relocation plan")
            if retry:
                require(previous and root_scope(Path(previous)) == doc["previous_scope"] and
                        expected_inventory in (None, doc["inventory_sha256"]),
                        "invalid_scope", "Retry must identify the original migration")
            verify_backup(store, doc)
            if action == "rollback":
                rollback(store, doc)
            else:
                store.all()
        result = {"status": "ok", "action": action, "project_id": doc["project_id"], "store_id": doc["store_id"],
                  "inventory_sha256": doc["inventory_sha256"], "already_applied": retry,
                  "plan": doc["plan"], "receipts": len(doc["history"]), "allocations": doc["allocations"],
                  "previous_scope": doc["previous_scope"], "current_scope": doc["current_scope"]}
        if check_files:
            old = Path(previous)
            require(old.is_absolute() and ".." not in old.parts and root_scope(old) == doc["previous_scope"],
                    "invalid_scope", "Use the original root for this move")
            result["path_check"] = check_old_paths(project, old, check_files)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["audit", "apply", "verify", "rollback"])
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--from-root", dest="previous")
    parser.add_argument("--workspace", default="game-workflow/workspace.yaml")
    parser.add_argument("--plan")
    parser.add_argument("--expected-inventory", help="Independent receipt inventory SHA-256 to check before applying")
    parser.add_argument("--check-file", dest="check_files", action="append", metavar="FILE",
                        help="Audit/verify only. Check a project-relative UTF-8 file for old-root literals. Repeat as needed.")
    args = parser.parse_args()
    try:
        result = relocate(args.action, args.project_root, args.project_id,
                          previous=args.previous, workspace=args.workspace, plan=args.plan,
                          expected_inventory=args.expected_inventory, check_files=args.check_files)
    except (WorkflowError, OSError, ValueError, TypeError, KeyError, UnicodeError, EOFError, zlib.error) as exc:
        print(json.dumps({"status": "rejected", "code": getattr(exc, "code", "indeterminate"),
                          "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

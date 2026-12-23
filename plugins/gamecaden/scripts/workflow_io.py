"""Local v1 workflow API and JSON-file/stdin CLI. Run --help for invocation."""
from __future__ import annotations

if __name__ == "__main__":
    import sys
    sys.dont_write_bytecode = True
    from gamecaden_runtime import bootstrap_cli
    bootstrap_cli("io")

import argparse
import base64
from collections import ChainMap
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import threading
import time

import yaml

from workflow_formats import (Document, PREFIXES, WorkflowError, canonical, forward_block, json_load,
                              normalized_id, plain, primary_record_path, rebase, rebase_markdown, record_block, request_digest,
                              require, revision, validate, walk_refs, yaml_dump)
from workflow_project import DEFAULTS, Project
from workflow_storage import Store, file_revision, filesystem_path, plan_write


READS = {"workspace.inspect", "record.list", "record.read", "record.resolve", "operation.status"}


def readonly_request(request):
    operation = request.get("operation") if isinstance(request, dict) else None
    return isinstance(operation, str) and (operation in READS or operation == "view.build" and
        isinstance(request.get("payload"), dict) and not request["payload"].get("output_path"))


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def extraction_origin_note(original_base, *, legacy=False):
    """Preserve unrebased path provenance without imposing a narrative language.

    The old Chinese form is recognized only for explicit recovery of previously
    written partial extractions; new documents receive language-neutral data.
    """
    if legacy:
        return f"\n\n<!-- workflow:extraction-origin -->\n未另行声明基准、且未被重定位的代码/自由文本相对路径，仍以本文件旁的 `{original_base}/` 为原始基准。\n"
    provenance = json.dumps({"unrebased_relative_reference_base": original_base + "/"}, ensure_ascii=False)
    return "\n\n<!-- workflow:extraction-origin -->\n```json\n" + provenance + "\n```\n"


class Workflow:
    """Bound root/identity are host inputs, never trusted from the JSON request.

    decision_authorizer(event, request) is an optional trusted host callback.
    The CLI does not impersonate a user or expose this callback in request JSON.
    fault is a library-only test hook; it is not a request or CLI capability.
    """
    def __init__(self, project_root, *, actor=None, decision_authorizer=None, fault=None, progress=None, all_pages=False):
        self.root = Path(project_root).resolve(strict=True)
        self.actor = actor or {"kind": "agent", "id": "local-cli"}
        self.authorize_decision = decision_authorizer
        self.fault = fault
        self.progress = progress
        self.all_pages = all_pages
        self.call_lock = threading.RLock()

    def report_progress(self, stage):
        if self.progress:
            try:
                self.progress(stage)
            except Exception:
                pass  # Reporting must never change request outcomes.

    def response(self, request, status="ok", data=None, writes=None, errors=None, receipt=None, replayed=False):
        operations = READS | {"workspace.configure", "record.create", "record.update", "record.transition", "record.extract",
                              "decision.record", "asset.upsert", "asset.select", "view.build"}
        if not isinstance(request.get("operation"), str) or request["operation"] not in operations or not isinstance(request.get("request_id"), str) or not request.get("request_id"):
            return {"status": "rejected", "errors": errors or [{"code": "invalid_request", "message": "Invalid request envelope"}]}
        result = {"protocol_version": 1, "request_id": request.get("request_id", "invalid-request"),
                  "operation": request.get("operation", "workspace.inspect"), "status": status,
                  "writes": writes or [], "errors": errors or []}
        if data is not None:
            result["data"] = plain(data)
        if receipt is not None:
            result["receipt"] = plain(receipt)
        if replayed:
            result["replayed"] = True
        return result

    def execute(self, request):
        if not isinstance(request, dict):
            return {"status": "rejected", "errors": [{"code": "invalid_request", "message": "Request must be a JSON object"}]}
        with self.call_lock:
            return self._execute(request)

    def _execute(self, request):
        self.request = copy.deepcopy(request)
        self.plans, self.allocations = [], []
        self.preconditions, self.covered = {}, set()
        self.touched = []
        try:
            self.report_progress("Checking request")
            validate("Request", request)
            if self.all_pages:
                require(request["operation"] == "record.list" and "cursor" not in request["payload"],
                        "invalid_request", "--all-pages requires a record.list request without a cursor")
            self.project = Project(self.root, request["context"], progress=self.report_progress)
            self.store = Store(self.root, self.project.path, self.fault)
            op = request["operation"]
            readonly = readonly_request(request)
            with self.store.lock(write=not readonly):
                self._reserved_paths = None
                # Re-read mappings after obtaining the lock; previous context grants no stale capability.
                self.project = Project(self.root, request["context"], progress=self.report_progress)
                self.store.guard = self.project.path
                if op == "operation.status":
                    value = self.store.load(request["payload"]["request_id"])
                    require(value is not None, "not_found", "No receipt exists; absence alone does not prove no manual write occurred")
                    observed = value if value["receipt"]["phase"] == "settled" else self.store.reconcile(value)
                    return self.response(request, data={"queried_at": now(), "files_rechecked": value["receipt"]["phase"] != "settled"}, writes=observed["writes"],
                                         errors=observed["errors"], receipt=observed["receipt"])
                digest = request_digest(request)
                if not readonly:
                    existing = self.store.load(request["request_id"])
                    if existing:
                        matches = existing["receipt"]["request_digest"] == digest
                        if not matches and existing["receipt"]["scope_id"] != self.store.scope:
                            from workflow_relocation import same_request
                            matches = same_request(existing, request, self.root)
                        require(matches, "request_id_conflict", "This request ID already names different content. Query operation.status.")
                        if existing["receipt"]["phase"] != "settled":
                            self.check_replay_authority(existing)
                            existing = self.store.apply(existing)
                        return self.response(request, existing["receipt"]["outcome"], existing["data"],
                                             existing["writes"], existing["errors"], existing["receipt"], True)
                if readonly:
                    self.report_progress("Reading sources")
                    data = self.read_operation(op, request["payload"])
                    self.check_read_snapshot()
                    return self.response(request, data=data)
                if op not in ("record.update", "record.transition"):
                    self.project.ensure_scan()
                for condition in request["preconditions"]:
                    path = self.ref_path(condition["target"])
                    require(path not in self.preconditions, "invalid_record", "Duplicate precondition target")
                    self.preconditions[path] = condition["expected_revision"]
                for subject in request.get("expected_subjects", []):
                    self.project.check_subject(subject, self.project.base)
                self.report_progress("Preparing writes")
                data = self.write_operation(op, request["payload"])
                for pending in self.store.pending():
                    owned = {Path(plan["path"]) for plan in pending["plans"]}
                    require(not owned.intersection({Path(p["path"]) for p in self.plans}), "operation_pending", "An earlier operation owns this file; resume it first")
                # All supplied conditions, including non-write dependencies, must hold.
                for path, expected in self.preconditions.items():
                    current = file_revision(path)
                    require(current == expected, "revision_conflict", "Precondition no longer holds", {"path": str(path)},
                            {"expected_revision": expected, "actual_revision": current, "conflict_kind": "precondition"})
                    self.project.observed[str(path)] = expected
                self.check_read_snapshot()
                value = self.store.prepare(request, digest, self.plans, self.allocations, self.project.observed, data)
                self.report_progress("Applying writes")
                value = self.store.apply(value)
                return self.response(request, value["receipt"]["outcome"], value["data"], value["writes"], value["errors"], value["receipt"])
        except (WorkflowError, ValueError, TypeError, KeyError, OSError, yaml.YAMLError) as exc:
            error = exc if isinstance(exc, WorkflowError) else WorkflowError("invalid_record", str(exc))
            status = "indeterminate" if error.code == "indeterminate" else "conflict" if error.code in ("revision_conflict", "request_id_conflict", "version_mismatch", "stale_cursor", "duplicate_id", "operation_pending") else "rejected"
            writes = [{"target": {"path": str(path)}, "status": "not_attempted"} for path in dict.fromkeys(self.touched)]
            return self.response(request, status, writes=writes, errors=[error.item()])

    def ref_path(self, ref):
        if "path" in ref:
            return self.project.path(ref["path"])
        return self.project.resolve(ref).path

    def check_read_snapshot(self):
        self.project.check_snapshot()

    def reserved_paths(self):
        # Only reuse during request planning. The final pre-write scan always reads the store again.
        if self._reserved_paths is None:
            self._reserved_paths = {Path(plan["path"]) for value in self.store.pending() for plan in value["plans"]}
        return self._reserved_paths

    def pending_for(self, record):
        if record.path in self.reserved_paths():
            raise WorkflowError("operation_pending", "Record has an unfinished write; query its operation", {"path": str(record.path)})

    def checked_record(self, ref):
        record = self.project.resolve(ref)
        self.touched.append(record.path)
        self.pending_for(record)
        self.project.ensure_writable(record)
        return record

    def write(self, path, data, *, allocated=False):
        path = self.project.path(path)
        self.touched.append(path)
        require(not self.project.excluded_output(path), "unsupported_write",
                "Excluded output directories are read-only through workflow I/O; keep records outside them.", {"path": str(path)})
        require(not path.is_dir(), "invalid_scope", "Write target is a directory")
        current = file_revision(path)
        require(path in self.preconditions or allocated and current is None,
                "precondition_required", "Provide a precondition for this actual file", {"path": str(path)})
        expected = self.preconditions.get(path)
        require(expected == current, "revision_conflict", "File does not match expected revision", {"path": str(path)},
                {"expected_revision": expected, "actual_revision": current, "conflict_kind": "write_target"})
        require(not any(Path(p["path"]) == path for p in self.plans), "invalid_record", "Multiple writes to one file in a request")
        self.plans.append(plan_write(path, current, data))

    def allocate(self, kind, wanted=None, path=None):
        self.project.ensure_scan()
        blockers = [d for d in self.project.diagnostics if d["code"] not in ("unsupported_format",)]
        require(not blockers, "invalid_record", "Cannot allocate with unresolved native source/identity errors")
        used = {normalized_id(r.id) for r in self.project.records + self.project.forwards if r.id}
        for record in self.project.records:
            if record.kind == "attachment":
                continue  # Producer metadata is not a set of workflow Ref declarations.
            for ref in walk_refs(record.metadata):
                if ref.get("id") and not ref.get("project_id") and not ref.get("source"):
                    used.add(normalized_id(ref["id"]))
            if record.kind == "task" and record.metadata and record.metadata.get("epic"):
                used.add(normalized_id(record.metadata["epic"]))
        used.update(normalized_id(rid) for rid in self.store.allocation_ids())
        prefix = PREFIXES[kind]
        if wanted:
            require(re.fullmatch(prefix + r"-\d+", wanted), "invalid_record", "Wrong identity prefix")
            require(normalized_id(wanted) not in used, "duplicate_id", "Identity is already used/reserved")
            return wanted
        maximum = max((value[1] for value in used if isinstance(value, tuple) and value[0] == prefix), default=0)
        return f"{prefix}-{maximum + 1:03d}"

    def allocation(self, kind, rid, path):
        self.allocations.append({"ref": {"id": rid}, "path": str(path), "record_type": kind})

    @staticmethod
    def safe_title(title):
        slug = re.sub(r"[^\w-]+", "-", title.casefold() if isinstance(title, str) else "").strip("-_")[:64].rstrip("-_")
        if re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])", slug):
            slug = "work-" + slug
        return slug

    def default_path(self, kind, rid=None, owner=None, title=None):
        if kind == "handoff":
            stamp = self.snapshot_time
            stem = stamp[:10] + "-" + (self.safe_title(title) or "handoff") + "-" + stamp[11:19].replace(":", "")
            path = self.project.home / "handoffs" / (stem + ".md")
            number = 2
            reserved = self.reserved_paths()
            while filesystem_path(self.project.path(path)).exists() or path in reserved:
                path = path.with_name(stem + f"-{number}.md")
                number += 1
            return path
        if kind in ("design", "plan", "history"):
            require(owner is not None, "invalid_record", "Attachment needs its owning work")
            work = self.project.resolve(owner)
            require(work.kind in ("task", "epic") and work.id, "invalid_scope", "Attachment owner must be a real Task or Epic")
            folder = self.project.work_directory(work)
            return folder / (kind + ".md")
        if kind == "index":
            return self.project.home / "index.md"
        require(kind not in ("rule", "attachment"), "invalid_record", "Supply an explicit path for a rule/attachment")
        role = kind
        sources = [s for s in self.project.sources if s["role"] == role]
        if self.project.mapping and kind in ("task", "epic"):
            source_id = self.project.mapping[f"default_{kind}_source"]
            sources = [s for s in sources if s["id"] == source_id]
        if not sources and kind in DEFAULTS and not any(s["role"] == kind for s in self.project.sources):
            form, name = DEFAULTS[kind]
            sources = [{"id":kind,"role":kind,"kind":form,"path":name,"owner":"project","format":"native-markdown-v1"}]
        require(len(sources) == 1, "ambiguous_ref", f"Select a unique {kind} source/path")
        source = sources[0]
        require(source.get("format", "").startswith("native-"), "unsupported_write", "Default source has no native writer")
        folder = self.project.source_path(source)
        if kind == "development-plan":
            require(isinstance(title, str) and title.strip(), "invalid_record", "Development plan default path requires metadata.title")
            slug = self.safe_title(title)
            require(slug, "invalid_record", "Development plan title needs a safe descriptive basename")
            return folder if source["kind"] == "file" else folder / (slug + ".md")
        if source["kind"] == "file":
            return folder
        if kind == "task":
            slug = re.sub(r"[^\w-]+", "-", title.casefold() if isinstance(title, str) else "").strip("-_")[:64].rstrip("-_") or "work"
            return folder / f"{rid}-{slug}" / "task.md"
        if kind == "epic":
            return folder / f"{rid}-work" / "epic.md"
        if rid:
            return folder / f"{rid}.md"
        require(kind == "spec", "invalid_record", "Supply a descriptive filename for this document")
        return folder / "index.md"

    def new_destination(self, path, kind, *, allow_unmapped=False):
        path = self.project.path(path)
        source = self.project.source_for(path)
        require(not self.project.excluded_output(path, source), "unsupported_write",
                "Excluded output directories are read-only through workflow I/O; keep records outside them.", {"path": str(path)})
        require(source is None and allow_unmapped or source is not None and source.get("format", "").startswith("native-"),
                "unsupported_write", "Destination has no suitable native source")
        require(not path.exists(), "revision_conflict", "Creation target already exists", {"path": str(path)})
        return path

    def registration(self, kind, path):
        if self.project.source_for(path) is not None and not (kind == "development-plan" and self.project.mapping is None):
            return {}
        role = kind if kind in DEFAULTS else None
        if role is None:
            return {"source_registration_required": True}
        used = {s["id"] for s in self.project.sources}
        source_id = role
        suffix = 2
        while source_id in used:
            source_id = f"{role}-{suffix}"
            suffix += 1
        fmt = "native-json-v1" if path.suffix == ".json" else "native-yaml-v1" if path.suffix in (".yaml", ".yml") else "native-markdown-v1"
        form, location = "file", path
        default_form, default_name = DEFAULTS[role]
        if default_form == "collection" and path.is_relative_to(self.project.home / default_name):
            form, location = "collection", self.project.home / default_name
        return {"source_registration_required": True, "source_proposal": {"id":source_id,"role":role,"kind":form,
                    "path":Path(os.path.relpath(location,self.project.home)).as_posix(),"owner":"project","format":fmt}}

    def read_operation(self, operation, payload):
        if operation == "workspace.inspect":
            self.project.ensure_scan()
            return {"project_root": str(self.root), "workspace": str(self.project.workspace),
                    "configured": self.project.mapping is not None, "mapping": plain(self.project.mapping),
                    "sources": [{**s, "resolved_path": str(self.project.source_path(s))} for s in self.project.sources],
                    "diagnostics": self.project.diagnostics, "runtime_verified": False}
        if operation in ("record.read", "record.resolve"):
            # A located carrier resolves directly; ID-only refs still need the
            # complete identity set, including embedded records and forwards.
            if "path" not in payload["target"]:
                self.project.ensure_scan()
            record = self.project.resolve(payload["target"])
            self.pending_for(record)
            return self.project.read_record(record, payload.get("include_body", True))
        if operation == "record.list":
            return self.list_records(payload)
        if operation == "view.build":
            return self.build_view(payload)
        raise WorkflowError("unsupported_format", "Unknown read operation")

    def list_records(self, payload):
        import base64
        records = self.project.ensure_scan()
        source_revisions = [{"ref": {"path": p}, "revision": rev} for p, rev in sorted(self.project.observed.items())]
        diagnostics = copy.deepcopy(self.project.diagnostics)
        if self.store.pending():
            diagnostics.append({"code": "operation_pending", "message": "Some records have unfinished operations"})
        fingerprint = revision(canonical({"sources": source_revisions, "diagnostics": diagnostics,
                                          "filter": {k: v for k, v in payload.items() if k != "cursor"}}).encode("utf-8"))
        offset = 0
        if payload.get("cursor"):
            try:
                cursor = json_load(base64.urlsafe_b64decode(payload["cursor"]).decode("utf-8"))
                require(cursor["snapshot"] == fingerprint and isinstance(cursor["offset"], int) and cursor["offset"] >= 0,
                        "stale_cursor", "Sources or list query changed; start a new listing")
                offset = cursor["offset"]
            except (ValueError, KeyError, TypeError) as exc:
                raise WorkflowError("stale_cursor", "Invalid cursor") from exc
        selected = []
        for record in records:
            if payload.get("types") and record.kind not in payload["types"]:
                continue
            if payload.get("status") and (not record.metadata or record.metadata.get("status") not in payload["status"]):
                continue
            if payload.get("text") and payload["text"].casefold() not in canonical(record.metadata).casefold() + (record.body or "").casefold():
                continue
            selected.append(record)
        selected.sort(key=lambda r: (str(r.path), r.id or ""))
        limit = max(len(selected), len(source_revisions), len(diagnostics), 1) if self.all_pages else payload.get("limit", 100)
        page = selected[offset:offset + limit]
        items = []
        for record in page:
            data = self.project.read_record(record, False)
            items.append({k: data[k] for k in ("ref", "path", "reference_base", "revision", "metadata", "diagnostics")} | {"record_type": record.kind})
        next_offset = offset + limit
        cursor = base64.urlsafe_b64encode(canonical({"snapshot": fingerprint, "offset": next_offset}).encode()).decode() if next_offset < max(len(selected), len(source_revisions), len(diagnostics)) else None
        counts = {}
        for item in diagnostics:
            counts[item["code"]] = counts.get(item["code"], 0) + 1
        return {"items": items, "next_cursor": cursor, "complete": self.project.scan_complete,
                "source_revisions": source_revisions[offset:offset + limit], "diagnostics": diagnostics[offset:offset + limit],
                "summary": {"scope": "full_scan", "details_scope": "page", "snapshot": fingerprint,
                            "item_count": len(selected), "source_revision_count": len(source_revisions),
                            "diagnostic_count": len(diagnostics), "diagnostic_counts": counts}}

    def build_view(self, payload):
        records = self.project.ensure_scan()
        if payload.get("scope_refs"):
            records = [self.project.resolve(ref) for ref in payload["scope_refs"]]
        kinds = {"progress": {"task", "epic"}, "timeline": {"task", "epic", "decision", "evidence"}, "assets": {"asset"}}[payload["view"]]
        entries = []
        for record in records:
            if record.kind in kinds:
                entry = self.project.read_record(record)
                if payload["view"] == "assets":
                    entry["runtime_adoption"] = "unknown"
                    entry["acceptance"] = "needs_review"
                entries.append(entry)
        return {"view": payload["view"], "generated_at": now(), "entries": entries,
                "source_revisions": [{"ref": {"path": p}, "revision": r} for p, r in sorted(self.project.observed.items())],
                "diagnostics": self.project.diagnostics,
                "interpretation": "Source excerpts; lifecycle does not prove delivery, acceptance or runtime adoption."}

    def write_operation(self, operation, payload):
        if operation == "workspace.configure":
            document = payload["document"]
            self.project.validate_workspace(document)
            old = self.project.mapping
            if old and old["project"]["id"] != document["project"]["id"]:
                require(not self.store.history(), "invalid_scope",
                        "Changing project identity requires separate handling of the relocated store.")
            if old:
                merged = copy.deepcopy(old)
                merged.update(document)
                document = merged
            path = self.project.workspace
            data = Document(path, path.read_bytes(), True, "workspace").render(metadata=document) if path.exists() else yaml_dump(document).encode("utf-8")
            self.write(path, data)
            return {"workspace": str(path)}
        if operation == "record.create":
            return self.create_record(payload)
        if operation in ("record.update", "record.transition"):
            return self.update_record(payload, transition=operation == "record.transition")
        if operation == "record.extract":
            return self.extract_record(payload)
        if operation == "decision.record":
            return self.record_decision(payload)
        if operation in ("asset.upsert", "asset.select"):
            return self.asset_operation(payload, select=operation == "asset.select")
        if operation == "view.build":
            data = self.build_view(payload)
            path = self.project.path(payload["output_path"])
            self.check_view_destination(path)
            self.write(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            return data
        raise WorkflowError("unsupported_format", "Unknown write operation")

    def check_view_destination(self, path, *, snapshot_recovery=False):
        require(path.suffix == ".json", "unsupported_format", "The local view builder saves JSON projections")
        source = self.project.source_for(path)
        require(not self.project.excluded_output(path, source), "unsupported_write",
                "Excluded output directories are read-only through workflow I/O; keep records outside them.", {"path": str(path)})
        require(source is None or path.is_relative_to(self.project.home / "views") and source["id"] == "support",
                "invalid_scope", "A derived view cannot overwrite an authoritative source")
        require(snapshot_recovery or not path.is_relative_to(self.project.home / "views" / "snapshots") or file_revision(path) is None,
                "revision_conflict", "Saved view snapshots are retained; choose a new output_path for another snapshot")

    def create_record(self, payload):
        kind = payload["record_type"]
        if kind in ("design", "plan", "history", "attachment"):
            owner = self.project.resolve(payload["owner"])
            require(owner.kind in ("task", "epic") and owner.id, "invalid_scope", "Attachment owner must be a real Task/Epic")
        metadata = copy.deepcopy(payload.get("metadata"))
        body = payload["body"].replace("\r\n", "\n")
        if kind == "development-plan":
            require("owner" not in payload and (not metadata or "owner" not in metadata),
                    "invalid_record", "Development plans are project/version documents without a Task/Epic owner")
            require(not metadata or not set(metadata).intersection({"id", "status", "events"}),
                    "invalid_record", "Development plans have no management ID or lifecycle")
        if kind == "handoff":
            require(isinstance(metadata, dict) and isinstance(metadata.get("source_refs"), list) and metadata["source_refs"],
                    "invalid_record", "Handoff requires nonempty metadata.source_refs")
            require(isinstance(metadata.get("snapshot_scope"), str) and metadata["snapshot_scope"].strip(),
                    "invalid_record", "Handoff requires metadata.snapshot_scope")
            for ref in metadata["source_refs"]:
                self.pending_for(self.project.resolve(ref))
            self.snapshot_time = now()
            metadata["snapshot_time"] = self.snapshot_time
        if kind in PREFIXES:
            require(isinstance(metadata, dict), "invalid_record", "Typed record requires metadata")
            metadata["id"] = self.allocate(kind, metadata.get("id"))
        else:
            require(not metadata or not metadata.get("id"), "invalid_record", "Plain/attachment documents do not allocate a management ID")
        if payload.get("storage") == "embedded":
            require(kind == "evidence" and payload.get("container") and not payload.get("path"), "invalid_record", "Only Evidence uses embedded record.create; provide its container")
            container = self.checked_record(payload["container"])
            require(container.kind in ("task", "epic") and container.span is None, "invalid_scope", "Embed in a Task/Epic main document")
            path = container.path
            metadata = rebase(metadata, self.project.base, path.parent, self.project.path)
            self.project.semantic(kind, metadata, path.parent)
            doc = self.project.document(path)
            text = container.body.rstrip() + "\n\n" + record_block(kind, metadata, body) + "\n"
            self.write(path, doc.render(body=text))
        else:
            require(not payload.get("container"), "invalid_record", "Standalone creation cannot name a container")
            title = metadata.get("title") if metadata else None
            if kind == "handoff" and not self.safe_title(title):
                title = metadata["snapshot_scope"]
            path = self.project.path(payload["path"]) if payload.get("path") else self.default_path(
                kind, metadata.get("id") if metadata else None, payload.get("owner"), title)
            if kind == "development-plan":
                source = self.project.source_for(path)
                require(source is None or source["role"] == "development-plan", "invalid_scope",
                        "Development plan target belongs to another source role; select an unmapped location or explicitly adjust its source mapping",
                        {"path": str(path)})
            if kind in ("design", "plan", "history", "attachment"):
                require(not primary_record_path(path) and not re.match(r"(?:T|E|EV|D|A)-\d+", path.stem, re.I), "invalid_record",
                        "Filename is reserved for a formal record; use a safe content filename such as notes.md", {"path": str(path)})
            path = self.new_destination(path, kind, allow_unmapped=True)
            if kind == "attachment":
                require(path.is_relative_to(self.project.work_directory(owner)), "invalid_scope", "Attachment must stay in its owner's directory")
            if kind == "handoff":
                metadata["source_refs"] = [rebase(ref, self.project.base, path.parent, self.project.path) for ref in metadata["source_refs"]]
            if metadata:
                if kind in PREFIXES:
                    metadata = rebase(metadata, self.project.base, path.parent, self.project.path)
                    self.project.semantic(kind, metadata, path.parent)
            require(path.suffix == ".md", "unsupported_format", "record.create writes native Markdown")
            text = ("---\n" + yaml_dump(metadata) + "---\n" if metadata is not None else "") + body
            data = text.encode("utf-8")
            created = Document(path, data, True, kind)
            require(kind in PREFIXES or created.main.id is None,
                    "invalid_record", "Plain/attachment content cannot create a workflow identity")
            require(not any(r.span is not None for r in created.records) and not created.forwards,
                    "invalid_record", "Create addressed embedded records with their dedicated operation")
            source = self.project.source_for(path)
            if source is not None:
                # Validate the same source interpretation used by later reads and enumeration.
                Document(path, data, True, source["role"], source["id"], self.project.collection_root(source))
            self.write(path, data, allocated=not payload.get("path"))
        if kind in PREFIXES:
            self.allocation(kind, metadata["id"], path)
        return {"ref": {"id": metadata["id"]} if kind in PREFIXES else {"path": str(path)}, "path": str(path),
                **({"snapshot_time": self.snapshot_time} if kind == "handoff" else {}), **self.registration(kind,path)}

    def protect(self, before, after, allow_events=False):
        require(before.id == after.id and before.kind == after.kind, "invalid_record", "Record identity/type cannot change")
        if before.kind == "decision":
            old, new = before.metadata["events"], after.metadata["events"]
            require(new[:len(old)] == old and (allow_events or new == old), "invalid_record", "Formal events are append-only through decision.record")
        if before.kind == "evidence":
            def facts(meta):
                return {k: v for k, v in meta.items() if k not in ("title", "extensions")}
            require(facts(before.metadata) == facts(after.metadata), "invalid_record", "Substantive Evidence correction needs a new record")
        if before.kind in ("decision", "evidence") and before.body:
            require((after.body or "").startswith(before.body), "invalid_record", "Append explanatory corrections; preserve original observations/reasons")

    def protect_blocks(self, doc, data):
        updated = Document(doc.path, data, True, doc.main.kind, doc.main.source, doc.collection_root)
        old = {r.id: r for r in doc.records if r.span is not None}
        new = {r.id: r for r in updated.records if r.span is not None}
        require(set(old) == set(new), "invalid_record", "Use creation/extraction operations to change embedded identities")
        for rid, record in old.items():
            self.protect(record, new[rid])
        require([(r.id, r.forward) for r in doc.forwards] == [(r.id, r.forward) for r in updated.forwards],
                "invalid_record", "Existing forwards must be preserved")

    def update_record(self, payload, transition=False):
        record = self.checked_record(payload["target"])
        require(record.kind not in ("asset", "asset-ledger"), "unsupported_write", "Use asset operations for the ledger")
        doc = self.project.document(record.path)
        metadata = copy.deepcopy(record.metadata)
        body = payload.get("body", record.body)
        fields = payload.get("set_fields", {})
        require(record.kind == "attachment" or not set(fields).intersection({"id", "status", "events"}),
                "invalid_record", "Use the owning operation for identity/lifecycle/events")
        if fields:
            require(metadata is not None, "invalid_record", "This document has no metadata block")
            metadata.update(rebase(fields, self.project.base, record.path.parent, self.project.path) if record.kind in PREFIXES else fields)
        if transition:
            require(record.kind in ("task", "epic"), "invalid_transition", "Only Task/Epic has a lifecycle")
            metadata["status"] = payload["to"]
            note = f"\n\n<!-- workflow:transition -->\n{now()} · {record.metadata['status']} → {payload['to']}\n\n{payload['reason']}\n"
            for key in ("evidence_refs", "decision_refs"):
                for ref in payload.get(key, []):
                    self.project.resolve(ref)
                    note += f"\n{key}: `{canonical(rebase(ref, self.project.base, record.path.parent, self.project.path))}`\n"
            body = (body or "").rstrip() + note
        if metadata and record.kind in PREFIXES:
            self.project.semantic(record.kind, metadata, record.path.parent, fields)
        data = doc.data if metadata == record.metadata and body == record.body else doc.replace_record(record, metadata, body)
        source = self.project.source_for(record.path, record.source)
        updated = Document(record.path, data, True, source["role"] if source else doc.main.kind,
                           doc.main.source, doc.collection_root)
        after = next((r for r in updated.records if r.id == record.id), updated.main)
        self.protect(record, after)
        self.protect_blocks(doc, data)
        self.write(record.path, data)
        return {"ref": {"id": record.id} if record.id else {"path": str(record.path)}, "path": str(record.path)}

    def extract_record(self, payload):
        record = self.checked_record(payload["target"])
        require(record.span is not None and record.kind in ("evidence", "decision"), "invalid_scope", "Extraction needs an embedded native record")
        destination = self.project.path(payload["destination"])
        if payload.get("recovery_of"):
            require(self.store.path(payload["recovery_of"]).name not in self.store.history(),
                    "invalid_scope", "A relocated receipt cannot authorize a new recovery")
        if destination.exists():
            require(payload.get("recovery_of"), "revision_conflict", "Existing extraction target needs an explicit interrupted-operation reference")
            prior = self.store.load(payload["recovery_of"])
            require(prior and prior["receipt"]["operation"] == "record.extract"
                    and prior["receipt"]["phase"] == "settled" and prior["receipt"]["outcome"] == "partial",
                    "invalid_scope", "recovery_of must name a settled partial extraction")
            require(prior["data"]["ref"]["id"] == record.id and Path(prior["data"]["path"]) == destination
                    and Path(prior["data"]["previous_path"]) == record.path, "invalid_scope", "Recovery does not match the original extraction")
            target_doc = self.project.document(destination)
            self.project.ensure_writable(target_doc.main)
        else:
            self.new_destination(destination, record.kind)
        require(destination.suffix == ".md", "unsupported_format", "Extraction destination must be Markdown")
        metadata = rebase(record.metadata, record.path.parent, destination.parent, self.project.path)
        original_body = rebase_markdown(record.body, record.path.parent, destination.parent, self.project.path)
        original_base = Path(os.path.relpath(record.path.parent, destination.parent)).as_posix()
        body = original_body + extraction_origin_note(original_base)
        target = ("---\n" + yaml_dump(metadata) + "---\n" + body + "\n").encode("utf-8")
        Document(destination, target, True, record.kind)
        if destination.exists():
            expected_bodies = {body.rstrip(), (original_body + extraction_origin_note(original_base, legacy=True)).rstrip()}
            require(plain(target_doc.main.metadata) == plain(metadata) and target_doc.main.body.rstrip() in expected_bodies,
                    "revision_conflict", "Interrupted target differs; inspect it instead of overwriting")
            target = target_doc.data
        self.write(destination, target)
        doc = self.project.document(record.path)
        start, end = record.span
        relative = Path(os.path.relpath(destination, record.path.parent)).as_posix()
        body = doc.main.body[:start] + forward_block(record.id, relative) + doc.main.body[end:]
        self.write(record.path, doc.render(body=body))
        return {"ref": {"id": record.id}, "path": str(destination), "previous_path": str(record.path)}

    def authorize_event(self, event):
        actor = {k: event["actor"][k] for k in ("kind", "id")}
        trusted = actor == self.actor and actor["kind"] != "user"
        if not trusted and self.authorize_decision:
            trusted = bool(self.authorize_decision(plain(event), copy.deepcopy(self.request)))
        require(trusted, "permission_denied", "Decision actor needs matching host identity or a trusted host decision callback")

    def check_event(self, event, base):
        validate("DecisionEvent", event)
        self.project.check_refs(event, base)
        def identity(subject, origin):
            record = self.project.resolve(subject["ref"], origin)
            return record.id, record.path
        def version_key(subject):
            version = subject.get("version", {})
            return version.get("kind"), version.get("value")
        prior_subjects = []
        for replacement in event.get("replaces", []):
            require(replacement.get("fragment"), "invalid_scope", "Replacement must identify an event")
            old = self.project.resolve(replacement, base)
            require(old.kind == "decision", "invalid_scope", "Replacement target is not a Decision")
            old_event = next(e for e in old.metadata["events"] if e["event_id"] == replacement["fragment"])
            prior_subjects.extend((s, old.path.parent) for s in old_event["subjects"])
        for subject in event["subjects"]:
            if prior_subjects:
                candidates = [s for s, origin in prior_subjects if identity(s, origin) == identity(subject, base)]
                candidates = [s for s in candidates if s.get("use") == subject.get("use") and
                              (s.get("use") or s["scope"] == subject["scope"])]
                require(candidates, "invalid_scope", "Replacement must identify a previously named object and exact use/scope")
                if event["action"] == "withdraw":
                    require(any(s.get("candidate_id") == subject.get("candidate_id") and version_key(s) == version_key(subject) for s in candidates),
                            "invalid_scope", "Withdrawal must name the previously accepted candidate/version")
            expected = self.request.get("expected_subjects", [])
            if expected:
                require(any(identity(s, self.project.base) == identity(subject, base) and version_key(s) == version_key(subject)
                            and s.get("candidate_id") == subject.get("candidate_id") and s.get("use") == subject.get("use")
                            and s["scope"] == subject["scope"] for s in expected),
                        "invalid_scope", "Current-review preconditions do not cover this decision subject")
        # Historical recording is allowed; current applicability requires expected_subjects.
        for subject in event["subjects"]:
            self.project.check_subject(subject, base, verify_version=False)

    def record_decision(self, payload):
        event = copy.deepcopy(payload["event"])
        self.authorize_event(event)
        event["recorded_at"] = now()
        if payload.get("target"):
            require(not any(key in payload for key in ("storage", "container", "path")), "invalid_scope", "Appending does not relocate a Decision")
            record = self.checked_record(payload["target"])
            require(record.kind == "decision", "invalid_scope", "Target is not a Decision")
            event = rebase(event, self.project.base, record.path.parent, self.project.path)
            self.check_event(event, record.path.parent)
            metadata = copy.deepcopy(record.metadata)
            require(event["event_id"] not in {e["event_id"] for e in metadata["events"]}, "invalid_record", "Decision event ID is already used")
            metadata["events"].append(event)
            data = self.project.document(record.path).replace_record(record, metadata, record.body)
            self.write(record.path, data)
            return {"ref": {"id": record.id, "fragment": event["event_id"]}, "path": str(record.path)}
        require(payload.get("title"), "invalid_record", "New Decision needs a title")
        rid = self.allocate("decision")
        metadata = {"id": rid, "title": payload["title"], "events": [event]}
        if payload.get("storage") == "embedded":
            require(payload.get("container") and not payload.get("path"), "invalid_record", "Embedded Decision needs a container")
            container = self.checked_record(payload["container"])
            require(container.kind in ("task", "epic") and container.span is None, "invalid_scope", "Decision container must be a Task/Epic main record")
            path = container.path
            metadata = rebase(metadata, self.project.base, path.parent, self.project.path)
            self.check_event(metadata["events"][0], path.parent)
            data = self.project.document(path).render(body=container.body.rstrip() + "\n\n" + record_block("decision", metadata, "") + "\n")
            self.write(path, data)
        else:
            require(not payload.get("container"), "invalid_record", "Standalone Decision cannot name a container")
            path = self.project.path(payload["path"]) if payload.get("path") else self.default_path("decision", rid)
            self.new_destination(path, "decision", allow_unmapped=True)
            metadata = rebase(metadata, self.project.base, path.parent, self.project.path)
            self.check_event(metadata["events"][0], path.parent)
            require(path.suffix in (".md", ".json"), "unsupported_format", "Decision uses Markdown or JSON")
            text = "---\n" + yaml_dump(metadata) + "---\n" if path.suffix == ".md" else json.dumps(metadata, ensure_ascii=False, indent=2) + "\n"
            self.write(path, text.encode("utf-8"), allocated=not payload.get("path"))
        self.allocation("decision", rid, path)
        return {"ref": {"id": rid, "fragment": event["event_id"]}, "path": str(path), **self.registration("decision",path)}

    def asset_operation(self, payload, select=False):
        historical_diagnostics = []
        validated_candidates = []
        ledger_path = self.ref_path(payload["ledger"])
        self.touched.append(ledger_path)
        if ledger_path.exists():
            record = self.checked_record({"path": str(ledger_path)})
            require(record.kind == "asset-ledger", "invalid_scope", "Target is not a native asset ledger")
            doc = self.project.document(ledger_path)
            ledger = copy.deepcopy(record.metadata)
        else:
            require(not select and payload["mode"] == "create", "not_found", "Ledger is missing")
            self.new_destination(ledger_path, "asset-ledger", allow_unmapped=True)
            require(ledger_path.suffix in (".yaml", ".yml", ".json"), "unsupported_format", "Native ledger uses YAML/JSON")
            ledger, doc = {"schema_version": 1, "assets": []}, None
        if not select:
            asset = rebase(payload["asset"], self.project.base, ledger_path.parent, self.project.path)
            retained = {}
            changed = None
            if payload["mode"] == "create":
                asset["id"] = self.allocate("asset", asset.get("id"))
                require(not asset["selected_uses"], "invalid_record", "Create assets without selections")
                ledger["assets"].append(asset)
                self.allocation("asset", asset["id"], ledger_path)
            else:
                old = next((a for a in ledger["assets"] if a["id"] == asset["id"]), None)
                require(old is not None, "not_found", "Asset is missing")
                require(old["selected_uses"] == asset["selected_uses"], "invalid_record", "Use asset.select to change selections")
                new_candidates = {c["id"]: c for c in asset["candidates"]}
                for candidate in old["candidates"]:
                    require(candidate["id"] in new_candidates and candidate["version"] == new_candidates[candidate["id"]]["version"]
                            and candidate["manifest"] == new_candidates[candidate["id"]]["manifest"], "invalid_record", "Existing candidate identity/content must be preserved")
                retained = {c["id"]: c for c in old["candidates"]}
                # Existing references may name unavailable historical payloads.
                # Compare within the same object/field: another candidate's old
                # reference cannot excuse a newly introduced reference here.
                def added_refs(current, previous):
                    prior = {canonical(ref) for ref in walk_refs(previous)}
                    return [ref for ref in walk_refs(current) if canonical(ref) not in prior]
                changed = []
                for key, value in asset.items():
                    if key not in ("candidates", "selected_uses", "extensions"):
                        changed.extend(added_refs(value, old.get(key)))
                for candidate in asset["candidates"]:
                    prior = retained.get(candidate["id"])
                    if prior is None:
                        changed.extend(walk_refs(candidate))
                    else:
                        for key in ("source_refs", "evidence_refs"):
                            changed.extend(added_refs(candidate.get(key), prior.get(key)))
                old.update(asset)
                asset = old
            self.project.semantic("asset", asset, ledger_path.parent, changed=changed)
            selected_ids = {use["candidate_id"] for use in asset["selected_uses"]}
            for candidate in asset["candidates"]:
                if candidate["id"] not in retained:
                    self.project.check_candidate(candidate, ledger_path.parent, asset["id"])
                    validated_candidates.append(candidate["id"])
                    continue
                try:
                    diagnostic_project = self.project
                    if candidate["id"] not in selected_ids:
                        # Historical health is informational. Isolate its reads, while
                        # retaining prior observations and cached identity resolution.
                        # Later real dependencies are read through the original project.
                        diagnostic_project = copy.copy(self.project)
                        diagnostic_project.observed = ChainMap({}, self.project.observed)
                        diagnostic_project.documents = ChainMap({}, self.project.documents)
                        diagnostic_project._source_locations = ChainMap({}, self.project._source_locations)
                    diagnostic_project.check_candidate(candidate, ledger_path.parent, asset["id"])
                except WorkflowError as exc:
                    historical_diagnostics.append({"candidate_id": candidate["id"], "scope": "retained_history",
                                                   "error": exc.item()})
        else:
            asset = next((a for a in ledger["assets"] if a["id"] == payload["asset_id"]), None)
            require(asset is not None, "not_found", "Asset is missing")
            self.project.check_refs(payload.get("basis", []), self.project.base)
            if payload["action"] == "set":
                use = rebase(payload["use"], self.project.base, ledger_path.parent, self.project.path)
                candidates = [c for c in asset["candidates"] if c["id"] == use["candidate_id"]]
                require(len(candidates) == 1, "invalid_scope", "Selected candidate is missing")
                self.project.check_candidate(candidates[0], ledger_path.parent, asset["id"])
                validated_candidates.append(candidates[0]["id"])
                position = next((i for i, u in enumerate(asset["selected_uses"]) if u["use_id"] == use["use_id"]), None)
                if position is None:
                    asset["selected_uses"].append(use)
                else:
                    asset["selected_uses"][position] = use
            else:
                require(any(u["use_id"] == payload["use_id"] for u in asset["selected_uses"]), "not_found", "Selected use is missing")
                asset["selected_uses"] = [u for u in asset["selected_uses"] if u["use_id"] != payload["use_id"]]
            # Old candidates are not the object being selected or cleared.
            self.project.semantic("asset", asset, ledger_path.parent,
                                  changed={"selected_uses": [use]} if payload["action"] == "set" else {})
        validate("AssetLedger", ledger)
        data = doc.render(metadata=ledger) if doc else (json.dumps(plain(ledger), ensure_ascii=False, indent=2) + "\n").encode() if ledger_path.suffix == ".json" else yaml_dump(ledger).encode("utf-8")
        self.write(ledger_path, data)
        return {"ref": {"id": asset["id"]}, "path": str(ledger_path), "runtime_adoption": "unknown",
                "validated_candidate_ids": validated_candidates, "historical_candidate_diagnostics": historical_diagnostics,
                **self.registration("asset-ledger",ledger_path)}

    def check_replay_authority(self, value):
        # Re-check capability binding before applying a previously prepared plan.
        require(value["request"]["context"] == self.request["context"], "invalid_scope", "Replay context changed")
        for plan in value["plans"]:
            path = self.project.path(plan["path"])
            require(not self.project.excluded_output(path), "unsupported_write",
                    "Excluded output directories are read-only through workflow I/O; keep records outside them.", {"path": str(path)})
            if self.request["operation"] == "workspace.configure":
                require(path == self.project.workspace, "invalid_scope", "Workspace target changed")
            elif self.request["operation"] == "view.build":
                # A stored creation may have already replaced this file. Store.apply
                # accepts only its original before/after bytes and preserves external edits.
                self.check_view_destination(path, snapshot_recovery=plan["before"] is None)
            else:
                source = self.project.source_for(path)
                new_unmapped = source is None and plan["before"] is None and value["data"].get("source_registration_required")
                require(new_unmapped or source and source.get("format", "").startswith("native-"), "unsupported_write", "Replay source is no longer writable")
        if self.request["operation"] == "decision.record":
            self.authorize_event(self.request["payload"]["event"])


class ProgressReporter:
    """Delayed, bounded stderr feedback; clock and output are injectable for tests."""
    def __init__(self, output=None, clock=time.monotonic, delay=5.0, interval=10.0):
        self.output = output or sys.stderr
        self.clock, self.delay, self.interval = clock, delay, interval
        self.started = clock()
        self.stage = "Starting"
        self.shown = False
        self.next_report = self.started + delay
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.thread = None

    def update(self, stage):
        with self.lock:
            self.stage = stage

    def tick(self):
        with self.lock:
            now = self.clock()
            if now < self.next_report:
                return
            try:
                print(f"Gamecaden: {self.stage} ({now - self.started:.0f}s elapsed)", file=self.output, flush=True)
                self.shown = True
            except Exception:
                pass
            self.next_report = now + self.interval

    def start(self):
        def run():
            while not self.stop_event.wait(0.25):
                self.tick()
        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def close(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join()
        with self.lock:
            if self.shown:
                try:
                    print(f"Gamecaden: finished in {self.clock() - self.started:.1f}s", file=self.output, flush=True)
                except Exception:
                    pass


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bound-project v1 JSON I/O; does not run game engines or Git delivery.")
    parser.add_argument("--project-root", required=True, help="Host-authorized absolute project root")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--request", help="UTF-8 JSON request file, or - for stdin (default)")
    group.add_argument("--requests", help="UTF-8 JSON array of read requests, or - for stdin")
    parser.add_argument("--quiet-progress", action="store_true", help="Disable delayed progress on stderr")
    parser.add_argument("--all-pages", action="store_true", help="Return the complete result of one record.list request without a cursor")
    parser.add_argument("--actor-id", default="local-cli", help="Local agent identity; cannot claim user identity")
    args = parser.parse_args(argv)
    reporter = None if args.quiet_progress else ProgressReporter()
    if reporter:
        reporter.start()
    try:
        path = args.requests if args.requests is not None else (args.request or "-")
        text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
        request = json_load(text)
        require(not (args.all_pages and args.requests is not None), "invalid_request", "--all-pages does not accept --requests")
        workflow = Workflow(args.project_root, actor={"kind": "agent", "id": args.actor_id},
                            progress=reporter.update if reporter else None, all_pages=args.all_pages)
        if args.requests is not None:
            require(isinstance(request, list), "invalid_request", "Batch must be a JSON array")
            if any(isinstance(item, dict) and isinstance(item.get("operation"), str) and not readonly_request(item) for item in request):
                result = [workflow.response(item, "rejected", errors=[{"code": "invalid_request", "message": "Batch accepts read operations only; no requests were executed"}]) if isinstance(item, dict) else
                          {"status": "rejected", "errors": [{"code": "invalid_request", "message": "Batch accepts read operations only; no requests were executed"}]} for item in request]
            else:
                result = [workflow.execute(item) for item in request]
        else:
            result = workflow.execute(request)
    except (WorkflowError, ValueError, OSError) as exc:
        result = {"status": "rejected", "errors": [{"code": "invalid_request", "message": str(exc)}]}
    finally:
        if reporter:
            reporter.close()
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    success = all(item.get("status") == "ok" for item in result) if isinstance(result, list) else result["status"] == "ok"
    return 0 if success else 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    raise SystemExit(main())

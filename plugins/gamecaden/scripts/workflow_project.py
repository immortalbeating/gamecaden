"""Source discovery, record resolution and semantic checks for a bound project."""
from __future__ import annotations

from collections import OrderedDict
import copy
import fnmatch
import json
import os
from pathlib import Path
import pickle
import re
from threading import RLock

from workflow_formats import (Document, PREFIXES, Record, WorkflowError, canonical, normalized_id,
                              json_load, plain, require, revision, validate, walk_refs, yaml_load)
from workflow_storage import STATE_NAME, file_observation, file_revision, filesystem_path


DEFAULTS = {"vision": ("file", "vision.md"), "spec": ("collection", "spec"),
            "roadmap": ("file", "roadmap.md"), "task": ("collection", "tasks"),
            "epic": ("collection", "epics"), "evidence": ("collection", "evidence"),
            "decision": ("collection", "decisions"), "asset-ledger": ("file", "assets/ledger.yaml"),
            "development-plan": ("collection", "plans"), "notes": ("collection", "notes"), "parking-lot": ("file", "parking-lot.md")}


class ParsedDocumentCache:
    """Bounded, process-local parsed documents; callers always receive private copies."""
    def __init__(self, max_entries=2048, max_bytes=32 * 1024 * 1024):
        self.max_entries, self.max_bytes = max_entries, max_bytes
        self._items, self._bytes, self._lock = OrderedDict(), 0, RLock()

    def get(self, key):
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            self._items.move_to_end(key)
            payload = item[0]
        # Never load a file, request payload or cross-session cache. The only
        # producer is put(), below, on documents parsed in this process.
        document, has_header = pickle.loads(payload)
        if has_header:
            from workflow_formats import FRONT
            document.header = FRONT.match(document.text)
        return document

    def put(self, key, document):
        # Regex match objects are not serializable; reconstruct the match from the
        # saved text. Bytes give a concrete total bound and isolate each consumer.
        if self.max_entries <= 0 or len(document.data) > min(self.max_bytes, 1024 * 1024):
            return
        saved = copy.copy(document)
        has_header = getattr(saved, "header", None) is not None
        if has_header:
            saved.header = None
        try:
            payload = pickle.dumps((saved, has_header), protocol=pickle.HIGHEST_PROTOCOL)
        except (pickle.PickleError, AttributeError, TypeError, RecursionError):
            return  # Unusual parser metadata must never make an original unreadable.
        size = len(payload) + len(repr(key).encode("utf-8"))
        if size > self.max_bytes:
            return
        with self._lock:
            old = self._items.pop(key, None)
            if old:
                self._bytes -= old[1]
            while self._items and (len(self._items) >= self.max_entries or self._bytes + size > self.max_bytes):
                _, (_, removed) = self._items.popitem(last=False)
                self._bytes -= removed
            self._items[key] = (payload, size)
            self._bytes += size


class Project:
    def __init__(self, root, context, progress=None, parse_cache=None):
        self.progress = progress
        self._parse_cache = parse_cache
        self.root = Path(root).resolve(strict=True)
        require(filesystem_path(self.root).is_dir(), "invalid_scope", "Project root must be a directory")
        require(Path(context["project_root"]).is_absolute(), "invalid_scope", "project_root must be absolute")
        require(Path(context["project_root"]).resolve() == self.root, "permission_denied", "Request root differs from host-bound root")
        self.base = self.path(context.get("base_dir", str(self.root)), self.root)
        self.workspace = self.path(context.get("workspace", "game-workflow/workspace.yaml"), self.root)
        self.home = self.workspace.parent
        self.observed = {}
        self.external_status = {}
        self.documents, self.records, self.forwards, self.diagnostics = {}, [], [], []
        self.sources, self.mapping = [], None
        self.workspace_revision = None
        self.inventory = None
        self._source_locations = {}
        self._scan_ready = False
        self._scan_retains_payloads = True
        if filesystem_path(self.workspace).exists():
            self.mapping = yaml_load(self.read_bytes(self.workspace).decode("utf-8-sig"))
            self.workspace_revision = self.observed[str(self.workspace)]
            self.validate_workspace(self.mapping, check_files=False)
            self.sources = plain(self.mapping["sources"])
        else:
            for role, (kind, name) in DEFAULTS.items():
                self.sources.append({"id": role, "role": role, "kind": kind, "path": name,
                                     "owner": "project" if role == "development-plan" else "flow", "format": "native-yaml-v1" if role == "asset-ledger" else "native-markdown-v1"})

    def path(self, value, base=None):
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = (base or self.base) / candidate
        candidate = Path(os.path.abspath(candidate))
        require(candidate.is_relative_to(self.root), "permission_denied", "Path leaves the bound project", {"path": str(candidate)})
        current = self.root
        for part in candidate.relative_to(self.root).parts:
            require(part.lower() not in (".git", STATE_NAME), "permission_denied", "Reserved operational/VCS location")
            current /= part
            physical = filesystem_path(current)
            require(not physical.is_symlink() and not physical.is_junction(), "invalid_scope", "Linked paths require an explicit adapter", {"path": str(current)})
        require(candidate.resolve() == candidate, "invalid_scope", "Path resolution changed")
        return candidate

    def read_bytes(self, path):
        path = self.path(path)
        physical = filesystem_path(path)
        require(physical.is_file(), "not_found", "Source file not found", {"path": str(path)})
        data = physical.read_bytes()
        observed = revision(data)
        require(str(path) not in self.observed or self.observed[str(path)] == observed,
                "revision_conflict", "Source changed while reading", {"path": str(path)},
                details={"conflict_kind": "source_content", "expected_revision": self.observed.get(str(path)),
                         "actual_revision": observed})
        self.observed[str(path)] = observed
        return data

    def validate_workspace(self, value, check_files=True):
        validate("Workspace", value)
        for field in ("sources", "runtime_roots", "rule_sources"):
            ids = [row["id"] for row in value[field]]
            require(len(ids) == len(set(ids)), "invalid_record", f"Duplicate {field} ID")
        require(self.path(value["project"]["root"], self.home) == self.root, "invalid_scope", "Workspace declares another project")
        sources = {row["id"]: row for row in value["sources"]}
        for field, role in (("default_task_source", "task"), ("default_epic_source", "epic")):
            choice = value[field]
            require(choice is None or choice in sources and sources[choice]["role"] == role,
                    "invalid_record", f"{field} does not name a {role} source")
        for row in value["sources"]:
            path = self.path(row["path"], self.home)
            patterns = row.get("exclude", [])
            require(not patterns or row["kind"] == "collection", "invalid_scope", "Only collections can exclude output directories")
            for pattern in patterns:
                parts = pattern.split("/")
                require(not any(part in ("", ".", "..") for part in parts) and "\\" not in pattern and ":" not in pattern
                        and any(not any(char in part for char in "*?[") for part in parts),
                        "invalid_scope", "Exclusions must name relative output directories, with optional component globs",
                        {"path": pattern})
            if check_files and patterns:
                for record in self.records + self.forwards:
                    require(not record.id or not record.path.is_relative_to(path) or
                            not self.excluded_output(record.path, row), "invalid_scope",
                            "Exclusions cannot hide discovered workflow identities; keep formal records indexed",
                            {"path": str(record.path)})
            if check_files and row["kind"] == "file":
                require(filesystem_path(path).is_file(), "not_found", "Mapped file does not exist", {"path": str(path)})
        for row in value["runtime_roots"]:
            location = self.path(row["path"], self.home)
            marker = self.path(row["marker"], self.home) if row.get("marker") else None
            if check_files:
                require(filesystem_path(location).is_dir(), "not_found", "Runtime root missing")
                require(marker is None or filesystem_path(marker).is_file(), "not_found", "Runtime marker missing")
        for row in value["rule_sources"]:
            location = self.path(row["path"], self.home)
            if check_files:
                require(filesystem_path(location).is_file(), "not_found", "Rule source missing")

    def source_path(self, source):
        return self.path(source["path"], self.home)

    def mapped_location(self, source):
        # Registration interpretation is immutable within this observed mapping.
        # Actual file access and source traversal still run the physical guard.
        key = (source["id"], source["kind"], source["path"])
        if key not in self._source_locations:
            self._source_locations[key] = self.source_path(source)
        return self._source_locations[key]

    def collection_root(self, source):
        return self.mapped_location(source) if source and source["kind"] == "collection" else None

    @staticmethod
    def directory_matches(parts, pattern):
        if not pattern:
            return not parts
        if pattern[0] == "**":
            return Project.directory_matches(parts, pattern[1:]) or bool(
                parts and Project.directory_matches(parts[1:], pattern))
        return bool(parts and fnmatch.fnmatchcase(parts[0], pattern[0]) and
                    Project.directory_matches(parts[1:], pattern[1:]))

    def excluded_directory(self, source, parts):
        return any(self.directory_matches(parts, tuple(pattern.split("/"))) for pattern in source.get("exclude", []))

    def excluded_output(self, path, source=None):
        source = source or self.source_for(path)
        if not source or source["kind"] != "collection" or not source.get("exclude"):
            return False
        root = self.mapped_location(source)
        if not path.is_relative_to(root):
            return False
        parts = path.relative_to(root).parts[:-1]
        return any(self.excluded_directory(source, parts[:end]) for end in range(1, len(parts) + 1))

    def report_progress(self, stage):
        if self.progress is not None:
            try:
                self.progress(stage)
            except Exception:
                pass  # Presentation callbacks cannot change I/O outcomes.

    def work_directory(self, record):
        require(record.kind in ("task", "epic") and record.id, "invalid_scope", "Attachment owner must be a real Task or Epic")
        source = self.source_for(record.path, record.source)
        root = self.collection_root(source)
        if record.kind == "epic":
            return record.path.parent
        if root and record.path.parent == root:
            return record.path.parent / record.id
        if root or record.path.stem.lower() == "task":
            return record.path.parent
        return record.path.parent / record.id  # Existing flat Task layouts retain their attachment directory.

    def source_for(self, path, source_id=None):
        matches = []
        if source_id and source_id != "support":
            require(any(s["id"] == source_id for s in self.sources), "invalid_scope", "Unknown source qualifier")
        for source in self.sources:
            if source_id and source["id"] != source_id:
                continue
            location = self.mapped_location(source)
            if path == location or source["kind"] == "collection" and path.is_relative_to(location):
                matches.append(source)
        if not matches and (source_id is None or source_id == "support") and (path == self.home / "index.md" or path.is_relative_to(self.home / "rules")
                            or path.is_relative_to(self.home / "handoffs") or path.is_relative_to(self.home / "views")):
            return {"id": "support", "role": "document", "kind": "file", "path": str(path), "format": "native-markdown-v1"}
        require(len(matches) <= 1, "ambiguous_ref", "Overlapping source mappings require scoped adapters", {"path": str(path)})
        require(matches or source_id is None, "invalid_scope", "Path does not belong to the qualified source")
        return matches[0] if matches else None

    def document(self, path, source_id=None, *, reuse_parse=False):
        path = self.path(path)
        source = self.source_for(path, source_id)
        if path in self.documents:
            require(self.documents[path].main.source == (source["id"] if source else None),
                    "ambiguous_ref", "One file has conflicting source interpretations", {"path":str(path)})
        if path not in self.documents:
            data = self.read_bytes(path)
            native = bool(source and source.get("format", "").startswith("native-"))
            # Non-record payloads remain path-addressable, read-only objects even
            # inside native collections. Text record extensions keep strict parsing.
            payload = path.suffix.lower() not in (".md", ".json", ".yaml", ".yml")
            if payload:
                doc = Document(path, data, False, "attachment" if source and source["kind"] == "collection" else "document",
                               source["id"] if source else None, self.collection_root(source))
                binary_suffixes = {".bin", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tiff",
                                   ".wav", ".mp3", ".ogg", ".flac", ".mp4", ".webm", ".mov", ".avi",
                                   ".ttf", ".otf", ".woff", ".woff2", ".glb", ".fbx", ".blend", ".pdf",
                                   ".zip", ".gz", ".7z", ".rar", ".tar", ".exe", ".dll"}
                if path.suffix.lower() in binary_suffixes or b"\x00" in data:
                    doc.main.body = None
                self.documents[path] = doc
                return doc
            if self.excluded_output(path, source):
                self.documents[path] = Document(path, data, False, "attachment", source["id"], self.collection_root(source))
                return self.documents[path]
            detect_native = bool(source and not source.get("format") and source.get("owner") in ("flow", "project"))
            cache_key = None
            if reuse_parse and self._parse_cache is not None and (native or detect_native):
                cache_key = (str(self.root), str(self.workspace), self.workspace_revision, str(path),
                             self.observed[str(path)], canonical(source), str(self.collection_root(source)))
                cached = self._parse_cache.get(cache_key)
                if cached is not None:
                    self.documents[path] = cached
                    return cached
            if detect_native:
                # Detect only a valid typed header/ledger, never infer ownership from a filename.
                try:
                    detected = Document(path, data, True, source["role"], source["id"], self.collection_root(source))
                    native = bool(detected.main.id or detected.main.kind == "asset-ledger")
                except (WorkflowError, ValueError):
                    native = False
            try:
                self.documents[path] = Document(path, data, native, source["role"] if source else "document",
                                                source["id"] if source else None, self.collection_root(source))
                if cache_key is not None and self.documents[path].native and self.documents[path].main.kind != "attachment":
                    self._parse_cache.put(cache_key, self.documents[path])
            except WorkflowError as exc:
                if exc.code == "invalid_record" and exc.target is None:
                    exc.target = {"path": str(path)}
                raise
        return self.documents[path]

    def source_inventory(self):
        """Observe registered membership without parsing record bodies."""
        result = []
        for source in self.sources:
            entry = {"source_id": source["id"], "files": []}
            try:
                path = self.source_path(source)
                physical = filesystem_path(path)
                entry.update(path=str(path), kind=source["kind"], exists=physical.exists(),
                             directory=physical.is_dir())
                if source["kind"] == "collection":
                    require(not physical.exists() or physical.is_dir(), "invalid_scope",
                            "Registered collection is not a directory", {"path": str(path)})
                    if physical.exists():
                        def walk_error(error):
                            raise WorkflowError("read_failed", "Registered collection could not be scanned",
                                                {"path": str(path)}) from error
                        suffixes = (".md", ".json", ".yaml", ".yml")
                        if source.get("format") == "external":
                            suffixes += (".txt",)
                        for directory, folders, names in os.walk(physical, followlinks=False, onerror=walk_error):
                            relative = Path(directory).relative_to(physical)
                            folders[:] = [name for name in folders if name not in (".git", STATE_NAME)
                                          and not self.excluded_directory(source, relative.parts + (name,))
                                          and not (Path(directory) / name).is_symlink()
                                          and not (Path(directory) / name).is_junction()]
                            entry["files"].extend(str(path / relative / name) for name in names
                                                  if Path(name).suffix.lower() in suffixes)
                elif self.mapping is not None or physical.exists():
                    entry["files"] = [str(path)]
                entry["files"].sort()
            except (WorkflowError, OSError) as error:
                entry["error"] = error.item() if isinstance(error, WorkflowError) else {
                    "code": "read_failed", "message": "Registered source could not be scanned"}
            result.append(entry)
        return result

    def check_snapshot(self):
        self.report_progress("Checking source versions")
        actual = file_revision(self.path(self.workspace))
        require(actual == self.workspace_revision, "revision_conflict",
                "Source mapping changed during reading", {"path": str(self.workspace)},
                details={"conflict_kind": "source_mapping", "expected_revision": self.workspace_revision, "actual_revision": actual})
        for name, expected in self.observed.items():
            if name == str(self.workspace):
                continue
            actual = file_revision(self.path(name))
            require(actual == expected, "revision_conflict",
                    "Source changed during planning/read", {"path": name},
                    details={"conflict_kind": "source_content", "expected_revision": expected, "actual_revision": actual})
        if self.inventory is not None:
            current = self.source_inventory()
            if current != self.inventory:
                before = {(row["source_id"], name) for row in self.inventory for name in row["files"]}
                after = {(row["source_id"], name) for row in current for name in row["files"]}
                added, removed = sorted(after - before), sorted(before - after)
                old_rows = {row["source_id"]: row for row in self.inventory}
                changed = [row["source_id"] for row in current if row != old_rows.get(row["source_id"])]
                raise WorkflowError("revision_conflict", "Registered source membership changed during reading",
                    details={"conflict_kind": "source_membership", "changed_sources": changed,
                             "added_count": len(added), "removed_count": len(removed),
                             "added": [{"source": source, "path": path} for source, path in added[:20]],
                             "removed": [{"source": source, "path": path} for source, path in removed[:20]]})

    def ensure_scan(self, *, retain_payloads=True):
        if not self._scan_ready or retain_payloads and not self._scan_retains_payloads:
            if self._scan_ready:
                self.documents = {path: doc for path, doc in self.documents.items() if doc.data}
            return self.scan(retain_payloads=retain_payloads)
        return self.records

    def scan(self, *, retain_payloads=True):
        self.report_progress("Discovering records")
        self._scan_ready = False
        self.records, self.forwards, self.diagnostics = [], [], []
        self.scan_complete = True
        seen = set()
        self.inventory = self.source_inventory()
        for source, entry in zip(self.sources, self.inventory):
            try:
                if entry.get("error"):
                    self.scan_complete = False
                    self.diagnostics.append(entry["error"])
                    continue
                for name in entry["files"]:
                    file = Path(name)
                    if file in seen:
                        self.diagnostics.append({"code": "ambiguous_ref", "message": "File belongs to overlapping sources", "target": {"path": str(file)}})
                        continue
                    seen.add(file)
                    try:
                        if not retain_payloads and source.get("format") == "external":
                            file = self.path(file)
                            source_revision, size, text_status = file_observation(file, text_limit=8 * 1024 * 1024)
                            require(source_revision is not None, "not_found", "Source file not found", {"path": str(file)})
                            self.path(file)
                            self.observed[str(file)] = source_revision
                            self.external_status[str(file)] = {"size": size, "reason": text_status}
                            role = ("attachment" if source["kind"] == "collection" else "document") if file.suffix.lower() not in (".md", ".json", ".yaml", ".yml") else source["role"]
                            doc = Document(file, b"", False, role, source["id"], self.collection_root(source))
                            doc.main.body = None
                        else:
                            doc = self.document(file, source["id"], reuse_parse=not retain_payloads)
                        if not retain_payloads and doc.main.kind == "attachment" and file.suffix.lower() != ".md":
                            # Read models keep identity/metadata, not producer payload copies.
                            # Direct reads use a fresh Project and retain the complete source.
                            doc.data, doc.text, doc.main.body = b"", "", None
                        self.records.extend(doc.records if doc.native else [doc.main])
                        self.forwards.extend(doc.forwards)
                        if not doc.native:
                            self.scan_complete = False
                            self.diagnostics.append({"code": "unsupported_format", "message": "Raw source has no structural adapter", "target": {"path": str(file)}})
                    except (WorkflowError, ValueError, TypeError, OSError) as exc:
                        self.scan_complete = False
                        error = exc if isinstance(exc, WorkflowError) else WorkflowError(
                            "read_failed" if isinstance(exc, OSError) else "invalid_record", str(exc), {"path": str(file)})
                        item = error.item()
                        item["target"] = {**(item.get("target") or {}), "path": str(file)}
                        self.diagnostics.append(item)
            except WorkflowError as exc:
                self.scan_complete = False
                self.diagnostics.append(exc.item())
        groups = {}
        for record in self.records:
            if record.id:
                groups.setdefault(normalized_id(record.id), []).append(record)
        for records in groups.values():
            if len(records) > 1:
                self.diagnostics.append({"code": "duplicate_id", "message": "Multiple active bodies share an identity", "target": {"id": records[0].id}})
        self._scan_ready = True
        self._scan_retains_payloads = retain_payloads
        return self.records

    def resolve(self, ref, base=None, chain=()):
        validate("Ref", ref)
        if ref.get("source"):
            require(any(s["id"] == ref["source"] for s in self.sources), "invalid_scope", "Unknown source qualifier")
        if ref.get("project_id"):
            require(self.mapping and ref["project_id"] == self.mapping["project"]["id"], "invalid_scope", "Cross-project references need another bound service")
        if "path" in ref:
            path = self.path(ref["path"], base or self.base)
            doc = self.document(path, ref.get("source"))
            fragment = ref.get("fragment")
            options = [r for r in doc.records + doc.forwards if fragment and r.id == fragment]
            record = options[0] if len(options) == 1 else doc.main
        else:
            if not self.records:
                self.ensure_scan()
            options = [r for r in self.records if r.id and normalized_id(r.id) == normalized_id(ref["id"])
                       and (not ref.get("source") or r.source == ref["source"])]
            if not options:
                options = [r for r in self.forwards if r.id and normalized_id(r.id) == normalized_id(ref["id"])
                           and (not ref.get("source") or r.source == ref["source"])]
            require(options, "not_found", "Record ID not found", ref)
            bodies = [r for r in options if r.kind != "forward"]
            require(len(bodies or options) == 1, "ambiguous_ref", "Identity has multiple bodies/forwards", ref)
            record = (bodies or options)[0]
        if record.kind == "forward":
            key = (str(record.path), record.id)
            require(key not in chain, "ambiguous_ref", "Forward cycle", ref)
            target = self.resolve(record.forward, record.path.parent, chain + (key,))
            require(target.id == record.id, "invalid_record", "Forward target has a different identity")
            record = target
        fragment = ref.get("fragment")
        if fragment and fragment != record.id:
            if record.kind == "decision":
                require(any(e["event_id"] == fragment for e in record.metadata["events"]), "not_found", "Decision event not found", ref)
            else:
                body = record.body or ""
                anchors = re.findall(r'<a\s+(?:id|name)=[\"\']([^\"\']+)[\"\']', body)
                headings = [re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+\s+(.+)$", body, re.M)]
                require(fragment in anchors + headings, "not_found", "Markdown anchor not found", ref)
        return record

    def ensure_writable(self, record):
        require(not self.excluded_output(record.path), "unsupported_write", "Excluded output directories are read-only through workflow I/O",
                {"path": str(record.path)})
        require(record.format.startswith("native-"), "unsupported_write", "Source has no native write adapter", {"path": str(record.path)})
        source = self.source_for(record.path, record.source)
        require(source is not None and source.get("format", "").startswith("native-") or
                source is not None and source.get("owner") in ("flow", "project"),
                "unsupported_write", "Source is not owned by the native writer")

    def read_record(self, record, include_body=True):
        native = record.format.startswith("native-")
        caps = ["record.read"]
        if native:
            caps += ["asset.upsert", "asset.select"] if record.kind in ("asset", "asset-ledger") else ["record.update"]
            if record.kind in ("task", "epic"):
                caps += ["record.transition"]
            if record.span is not None:
                caps += ["record.extract"]
            if record.kind == "decision":
                caps += ["decision.record"]
        return {"ref": {"id": record.id} if record.id else {"path": str(record.path)},
                "path": str(record.path), "reference_base": str(record.path.parent) if native else None,
                "format": record.format, "interpretation": "native" if native else "raw",
                "revision": self.observed[str(record.path)], "metadata": plain(record.metadata),
                "body": record.body if include_body else None, "capabilities": caps,
                "diagnostics": [] if native else [{"code": "unsupported_write", "message": "No write adapter", "target": {"path": str(record.path)}}]}

    def check_refs(self, value, base):
        for ref in walk_refs(value):
            self.resolve(ref, base)

    def check_subject(self, subject, base, verify_version=True):
        record = self.resolve(subject["ref"], base)
        version = subject.get("version")
        candidate = None
        if subject.get("use"):
            ids = [r["id"] for r in self.mapping["runtime_roots"]] if self.mapping else []
            require(subject["use"]["runtime_id"] in ids, "invalid_scope", "Unknown runtime in subject")
        if subject.get("candidate_id"):
            require(record.kind == "asset", "invalid_scope", "Candidate subject must reference an asset")
            matches = [c for c in record.metadata["candidates"] if c["id"] == subject["candidate_id"]]
            require(len(matches) == 1, "invalid_scope", "Candidate not found")
            candidate = matches[0]
            if verify_version:
                self.check_candidate(candidate, record.path.parent, record.id)
                if version:
                    require(version["kind"] == candidate["version"]["kind"] and version["value"] == candidate["version"]["value"],
                            "version_mismatch", "Subject does not name the candidate version")
        if not version or not verify_version:
            return
        require(version["kind"] == "sha256", "unsupported_format", "Current-version verification requires sha256; other version kinds need a producer adapter")
        if version.get("proof"):
            path = self.resolve(version["proof"], base).path
        elif candidate is not None:
            path = self.resolve(candidate["manifest"], record.path.parent).path
        else:
            require("path" in subject["ref"], "invalid_scope", "sha256 needs an explicit file proof")
            path = record.path
        require(revision(self.read_bytes(path))[7:] == version["value"], "version_mismatch", "Subject file bytes changed", {"path": str(path)})

    def check_candidate(self, candidate, base, asset_id):
        manifest_path = self.resolve(candidate["manifest"], base).path
        data = self.read_bytes(manifest_path)
        if candidate["version"].get("proof"):
            require(self.resolve(candidate["version"]["proof"], base).path == manifest_path, "invalid_scope", "Candidate proof must point to its manifest")
        require(candidate["version"]["kind"] == "sha256", "unsupported_format", "Candidate version requires a manifest SHA-256 adapter")
        require(revision(data)[7:] == candidate["version"]["value"], "version_mismatch", "Manifest changed")
        try:
            manifest = json_load(data.decode("utf-8-sig"))
            validate("Manifest", manifest)
        except (ValueError, WorkflowError) as exc:
            raise WorkflowError("unsupported_format", "Manifest has no supported content-check adapter") from exc
        require(manifest["asset_id"] == asset_id and manifest["candidate_id"] == candidate["id"], "invalid_record", "Manifest identity mismatch")
        paths = []
        for row in manifest["files"]:
            path = self.path(row["path"], manifest_path.parent)
            require(path not in paths, "invalid_record", "Duplicate manifest file")
            paths.append(path)
            require(revision(self.read_bytes(path))[7:] == row["sha256"], "version_mismatch", "Manifest member changed", {"path": str(path)})

    def semantic(self, kind, metadata, base, changed=None):
        validate(kind.title() if kind != "asset-ledger" else "AssetLedger", metadata)
        if kind == "task" and metadata.get("epic"):
            epic = self.resolve({"id": metadata["epic"]}, base)
            require(epic.kind == "epic", "invalid_scope", "Task parent is not an Epic")
        if kind == "decision":
            events = metadata["events"]
            require(len({e["event_id"] for e in events}) == len(events), "invalid_record", "Duplicate Decision event")
        if kind in ("asset", "asset-ledger"):
            assets = [metadata] if kind == "asset" else metadata["assets"]
            require(len({a["id"] for a in assets}) == len(assets), "duplicate_id", "Duplicate asset")
            for asset in assets:
                candidates = asset["candidates"]
                require(len({c["id"] for c in candidates}) == len(candidates), "invalid_record", "Duplicate candidate")
                uses = asset["selected_uses"]
                require(len({u["use_id"] for u in uses}) == len(uses), "invalid_record", "Duplicate use")
                for use in uses:
                    require(use["candidate_id"] in {c["id"] for c in candidates}, "invalid_scope", "Unknown selected candidate")
                    runtime_ids = {r["id"] for r in self.mapping["runtime_roots"]} if self.mapping else set()
                    require(use["runtime_id"] in runtime_ids, "invalid_scope", "Unknown selected runtime")
        self.check_refs(metadata if changed is None else changed, base)

"""Read-only overview of registered workflow sources and retained reviews."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

from workflow_formats import WorkflowError, canonical, revision as content_revision, yaml_load
from workflow_navigation import headings
from workflow_read_model import WorkflowReadError, WorkflowReadModel

MAX_REVIEW_ENTRIES = 10000
MAX_REVIEW_BYTES = 2 * 1024 * 1024
PLAYTEST_HEADING = re.compile(
    r"^ {0,3}#{2,6}[ \t]+.+?[ \t]+<!-- gamecaden:playtest:(controls|checked|experience|limits) -->[ \t]*$"
)


def document_preview(data):
    body = data.decode("utf-8-sig", errors="replace")
    title = next((item["text"] for item in headings(body) if item["level"] == 1), None)
    for block in re.split(r"\r?\n\s*\r?\n", body):
        paragraph = " ".join(block.strip().splitlines())
        if paragraph and not paragraph.startswith(("#", "<", "---", "```", "~~~", "|", "- ",
                                                   "Scope:", "Baseline:", "Prepared:")):
            return title, paragraph[:240] + ("…" if len(paragraph) > 240 else "")
    return title, ""


def playtest_summary(data):
    if b"<!-- gamecaden:playtest:" not in data:
        return {}
    groups = {}
    active = None
    fence = None
    for line in data.decode("utf-8-sig", errors="replace").splitlines():
        if fence:
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", line):
                fence = None
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
            continue
        if re.match(r"^ {0,3}#{1,6}[ \t]+", line):
            heading = PLAYTEST_HEADING.fullmatch(line)
            active = heading[1] if heading else None
        item = re.fullmatch(r"-[ \t]+(\S.*)", line)
        if active and item:
            rows = groups.setdefault(active, [])
            if len(rows) < 3:
                value = item[1].rstrip()
                rows.append(value if len(value) <= 240 else value[:239].rstrip() + "…")
    return groups


class SourceError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


class OverviewSources:
    def __init__(self, mapping: Path, delivery_root: Path, registered_reports=()):
        try:
            mapping = Path(mapping).resolve(strict=True)
            doc = yaml_load(mapping.read_text(encoding="utf-8-sig"))
            self.root = (mapping.parent / doc["project"]["root"]).resolve(strict=True)
            self.model = WorkflowReadModel(self.root, workspace=mapping)
            self.delivery_root = self.model._project().path(delivery_root, self.root)
        except (WorkflowError, WorkflowReadError, OSError, KeyError, TypeError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "invalid_scope"), str(exc)) from exc
        self._rows = {}
        self._revision = None
        self._review_inventory = None
        self.registered_reports = registered_reports

    def _review_locations(self, guard):
        paths = {}
        rounds = {}

        def register(scope, round_name, path, digest=None):
            identity = (scope.casefold(), round_name)
            previous = paths.get(path)
            another_report = identity in rounds and rounds[identity] != path
            another_round = previous and (previous[0].casefold(), previous[1]) != identity
            another_digest = previous and previous[2] and digest and previous[2] != digest
            if another_report or another_round or another_digest:
                raise SourceError("round_conflict", f"Conflicting report registrations for {scope}/{round_name}: {path}", 409)
            rounds[identity] = path
            if previous is None or digest:
                paths[path] = (scope, round_name, digest)

        root = guard.path(self.delivery_root / "reviews")
        if root.exists() and not root.is_dir():
            raise SourceError("invalid_scope", "Review root is not a directory")
        count = 0
        for scope in sorted(root.iterdir()) if root.is_dir() else ():
            count += 1
            if count > MAX_REVIEW_ENTRIES:
                raise SourceError("too_many_records", "Review discovery exceeds its limit", 413)
            scope = guard.path(scope)
            if not scope.is_dir():
                continue
            for round_dir in sorted(scope.iterdir()):
                count += 1
                if count > MAX_REVIEW_ENTRIES:
                    raise SourceError("too_many_records", "Review discovery exceeds its limit", 413)
                if not re.fullmatch(r"r[1-9][0-9]*", round_dir.name):
                    continue
                round_dir = guard.path(round_dir)
                if not round_dir.is_dir():
                    continue
                path = guard.path(round_dir / "review.md")
                if path.is_file():
                    register(scope.name, round_dir.name, path)
        for row in self.registered_reports:
            register(row["scope"], row["round"], guard.path(row["path"], self.root), row.get("sha256"))
        return paths

    def _reviews(self, guard, selected=None):
        result, diagnostics = [], []
        for path, (scope, round_name, expected) in self._review_locations(guard).items():
            rel = path.relative_to(self.root).as_posix()
            if selected is not None and rel != selected:
                continue
            if not path.is_file():
                diagnostics.append({"code": "report_missing", "path": rel, "message": f"Registered report is missing: {rel}"})
                continue
            if path.stat().st_size > MAX_REVIEW_BYTES:
                raise SourceError("output_too_large", "Review exceeds the size limit", 413)
            data = guard.read_bytes(path)
            if len(data) > MAX_REVIEW_BYTES:
                raise SourceError("output_too_large", "Review exceeds the size limit", 413)
            try:
                data.decode("utf-8-sig")
            except UnicodeError:
                diagnostics.append({"code": "report_invalid", "path": rel, "message": f"Report must be UTF-8: {rel}"})
                continue
            rev = content_revision(data)
            if expected and rev != "sha256:" + expected:
                diagnostics.append({"code": "report_changed", "path": rel,
                                    "message": f"The report differs from its registered version: {rel}"})
                continue
            key = hashlib.sha256(("review\0" + rel).encode()).hexdigest()
            row = {"id": key, "title": scope + " / " + round_name,
                   "status": "", "path": rel, "kind": "review",
                   "group": scope, "meta": {"round": round_name}}
            _, row["summary"] = document_preview(data)
            playtest = playtest_summary(data)
            if playtest:
                row["playtest"] = playtest
            result.append((row, rev))
        return result, diagnostics

    def delivery_inventory(self, selected=None):
        guard = self.model._project()
        inventory = self._reviews(guard, selected)
        guard.check_snapshot()
        if self._reviews(self.model._project(), selected) != inventory:
            raise SourceError("revision_conflict", "Reviews changed during discovery", 409)
        return inventory

    def summary(self):
        try:
            model = WorkflowReadModel(self.root, workspace=self.model.workspace)
            with model._collect_snapshot() as snapshot:
                guard = model._project()
                inventory = self._reviews(guard)
                reviews, review_diagnostics = inventory
                sections = {key: [] for key in ("design", "work", "assets", "issues", "deliveries")}
                rows = {}
                previews = 0
                for record in snapshot["records"]:
                    kind = record["record_type"]
                    section = ({"vision": "design", "spec": "design", "roadmap": "design",
                                "development-plan": "design", "task": "work", "epic": "work",
                                "asset": "assets"}).get(kind)
                    if not section:
                        continue
                    meta = record.get("metadata") or {}
                    if kind == "asset":
                        meta = {key: meta[key] for key in ("id", "title", "purpose", "candidates", "selected_uses") if key in meta}
                    row = {"id": record["key"], "title": record["title"],
                           "status": meta.get("status") or "", "path": Path(record["path"]).relative_to(self.root).as_posix(),
                           "kind": kind, "meta": meta}
                    if section == "design" and previews < 128:
                        path = guard.path(row["path"], self.root)
                        if path.suffix.lower() == ".md" and path.stat().st_size <= 256 * 1024:
                            data = guard.read_bytes(path)
                            if content_revision(data) != record["revision"]:
                                raise SourceError("revision_conflict", "Design source changed during refresh", 409)
                            title, row["summary"] = document_preview(data)
                            row["title"] = title or row["title"]
                            previews += 1
                    sections[section].append(row)
                    if kind in ("roadmap", "development-plan"):
                        sections["work"].append(row.copy())
                    if kind == "task" and (meta.get("kind") == "bug" or "bug" in (meta.get("labels") or [])):
                        sections["issues"].append(row.copy())
                    rows[row["id"]] = (row, record["revision"])
                for row, rev in reviews:
                    sections["deliveries"].append(row)
                    rows[row["id"]] = (row, rev)
                order = {"vision": 0, "spec": 1, "roadmap": 2, "development-plan": 3}
                sections["design"].sort(key=lambda row: order[row["kind"]])
                guard.check_snapshot()
                material = {"sources": snapshot["source_revisions"], "sections": sections,
                            "reviews": [(row["id"], rev) for row, rev in reviews],
                            "diagnostics": snapshot["diagnostics"] + review_diagnostics, "complete": snapshot["complete"]}
                if self._reviews(model._project()) != inventory:
                    raise SourceError("revision_conflict", "Reviews changed during discovery", 409)
                digest = content_revision(canonical(material).encode("utf-8"))
            self.model = model
            self._rows, self._revision, self._review_inventory = rows, digest, inventory
            diagnostics = snapshot["diagnostics"] + review_diagnostics
            if not snapshot["complete"]:
                diagnostics.append({"code": "incomplete", "message": "Source discovery was incomplete"})
            return {"project": {k: snapshot["project"][k] for k in ("id", "name")},
                    "revision": digest, "sections": sections, "diagnostics": diagnostics}
        except SourceError:
            raise
        except (WorkflowError, WorkflowReadError, OSError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc

    def check_revision(self, revision: str):
        if self._revision is None or revision != self._revision:
            raise SourceError("revision_conflict", "Overview revision is stale", 409)
        try:
            self.model.check_snapshot()
            guard = self.model._project()
            if self._reviews(guard) != self._review_inventory:
                raise SourceError("revision_conflict", "Reviews changed since overview", 409)
            return guard
        except (WorkflowError, WorkflowReadError, OSError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc

    def read(self, id: str, revision: str):
        guard = self.check_revision(revision)
        if id not in self._rows:
            raise SourceError("not_found", "Unknown overview source", 404)
        row, expected = self._rows[id]
        try:
            path = guard.path(row["path"], self.root)
            if path.stat().st_size > MAX_REVIEW_BYTES:
                raise SourceError("output_too_large", "Source exceeds the size limit", 413)
            data = guard.read_bytes(path)
            if len(data) > MAX_REVIEW_BYTES or content_revision(data) != expected:
                raise SourceError("revision_conflict", "Source changed while reading", 409)
            text = data.decode("utf-8-sig")
            self.model.check_snapshot()
            guard.check_snapshot()
            return {**row, "text": text, "source_revision": expected}
        except SourceError:
            raise
        except FileNotFoundError as exc:
            raise SourceError("not_found", "Overview source no longer exists", 404) from exc
        except (WorkflowError, WorkflowReadError, OSError, UnicodeError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc

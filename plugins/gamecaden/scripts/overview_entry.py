"""Prepare and serve a local Gamecaden project overview."""
from __future__ import annotations

if __name__ == "__main__":
    import sys
    sys.dont_write_bytecode = True
    from gamecaden_runtime import bootstrap_cli
    bootstrap_cli("overview", no_install=True)

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
from threading import RLock, Thread
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

import gamecaden_project as project_tools
import review_entry
import overview_catalog
from overview_panels import Endpoint, ReviewHeartbeat, current_review, inspect_panels
from overview_actions import (ActionError, CURRENT_PLATFORM, NO_WINDOW, OverviewActions, bounded_bytes,
                              checked, loopback_port_available, project_path, read_targets, report_path)
from overview_sources import OverviewSources, SourceError
from workflow_formats import WorkflowError, json_load, revision, validate, yaml_dump
from workflow_storage import atomic_write, file_revision
from workflow_project import ParsedDocumentCache

PANEL = Path(__file__).resolve().parents[1] / "panels" / "overview"
ENTRY_SCHEMA = "gamecaden.overview-entry.v1"
CONFIG = "overview-entry.json"
STATIC = {"/reader.mjs": ("reader.mjs", "text/javascript"), "/reader.css": ("reader.css", "text/css"),
          "/catalog.mjs": ("catalog.mjs", "text/javascript"), "/appearance.mjs": ("appearance.mjs", "text/javascript"),
          "/": ("index.html", "text/html"), "/app.css": ("app.css", "text/css"),
          "/app.mjs": ("app.mjs", "text/javascript"), "/playtest": ("playtest.html", "text/html"),
          "/playtest.mjs": ("playtest.mjs", "text/javascript")}
ENTRY_ERRORS = (ActionError, SourceError, WorkflowError, OSError, ValueError, KeyError, TypeError)


def relative_path(root, value):
    path = Path(value)
    if path.is_absolute():
        checked(path.is_relative_to(root), "The path must belong to the project.")
        path = path.relative_to(root)
    return project_path(root, path.as_posix()).relative_to(root).as_posix()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def entry_key(root, entry_rel):
    return hashlib.sha256(encode([os.path.normcase(str(root)), entry_rel])).hexdigest()


class PreparedEntry:
    def __init__(self, entry):
        self.path = Path(entry).absolute()
        self.config_file = self.path / CONFIG
        raw = bounded_bytes(self.config_file, 65536)
        config = json_load(raw.decode("utf-8"))
        checked(isinstance(config, dict) and config.get("schema") == ENTRY_SCHEMA, "Prepare a compatible overview entry first.")
        self.root = Path(config["root"]).resolve(strict=True)
        checked(project_path(self.root, config["entry"]) == self.path, "The overview entry was moved. Prepare it at its current location.")
        checked(project_path(self.root, config["entry"] + "/" + CONFIG) == self.config_file, "Invalid overview configuration path.")
        self.mapping = project_path(self.root, config["workspace"])
        self.delivery_root = project_path(self.root, config["delivery_root"])
        self.language = config["language"]
        self.default_view = config.get("defaultView", "full")
        checked(self.default_view in ("simple", "full"), "Invalid default overview view.")
        self.port = config["port"]
        self.keep_running = config.get("keepRunning", False)
        checked(type(self.keep_running) is bool, "Invalid overview lifetime setting.")
        self.platform = config["platform"]
        checked(type(self.port) is int and 1024 <= self.port <= 65535 and self.language in {"en", "zh-CN"}
                and self.platform == CURRENT_PLATFORM, "Prepare this entry for the current platform and language.")
        self.declaration = project_path(self.root, config["targets"]) if config["targets"] else None
        self.declaration_revision = config["targets_revision"]
        self.toolkit = config.get("toolkit")
        binding = project_tools.bound_package(self.root, PANEL.parents[1])
        self.pinned = bool(binding)
        if binding:
            project_tools.check_stamp(config, project_tools.identity(binding[1]))
        self.config_revision = revision(raw)
        self.key = entry_key(self.root, config["entry"])
        self.identity = hashlib.sha256(str(self.path).encode() + b"\0" + raw).hexdigest()

    def targets(self):
        raw = None if self.declaration is None else bounded_bytes(project_path(
            self.root, self.declaration.relative_to(self.root).as_posix()
        ))
        checked((revision(raw) if raw is not None else None) == self.declaration_revision,
                "The target declaration changed. Prepare and reopen the overview.", "entry_changed")
        return read_targets(raw, self.root)

    def check_config(self):
        config_file = project_path(self.root, self.config_file.relative_to(self.root).as_posix())
        checked(revision(bounded_bytes(config_file, 65536)) == self.config_revision,
                "The entry changed. Reopen it with the prepared launcher.", "entry_changed")

    def check_revision(self):
        self.check_config()
        if self.declaration is not None:
            declaration = project_path(self.root, self.declaration.relative_to(self.root).as_posix())
            checked(revision(bounded_bytes(declaration)) == self.declaration_revision,
                    "The target declaration changed. Prepare and reopen the overview.", "entry_changed")


def launcher_text(platform, script, command="open"):
    python = os.path.abspath(sys.executable)  # Preserve the selected virtual environment on POSIX.
    if platform == "windows":
        def cmd_path(path):
            return '"' + str(path).replace("%", "%%") + '"'
        return ("@echo off\r\nsetlocal DisableDelayedExpansion\r\nchcp 65001 >nul\r\n"
                f'{cmd_path(python)} -B -X utf8 {cmd_path(script)} {command} --entry "%~dp0."\r\n'
                'set "result=%errorlevel%"\r\nif not "%result%"=="0" pause\r\nexit /b %result%\r\n')
    return ("#!/bin/sh\nexec " + shlex.quote(python) + " -B -X utf8 " +
            shlex.quote(str(script)) + ' ' + command + ' --entry "$(dirname "$0")"\n')


def selected_mapping(args, root, entry):
    """Build an entry-local, portable mapping only for an explicit selection."""
    groups = (("plan", "roadmap"), ("document", "spec"), ("ledger", "asset-ledger"))
    if not any(getattr(args, key, None) for key, _ in groups):
        return None
    checked(not args.workspace, "Choose an adopted workspace or selected files, not both.")
    sources, seen = [], set()
    for key, role in groups:
        for index, value in enumerate(getattr(args, key, ()) or (), 1):
            path = project_path(root, relative_path(root, value))
            suffix = path.suffix.lower()
            allowed = {".md"} if key == "plan" else {".md", ".txt", ".json", ".yaml", ".yml"}
            checked(path.is_file() and suffix in allowed and not path.is_relative_to(entry),
                    f"Select an existing project {key} outside the entry ({', '.join(sorted(allowed))}).")
            checked(path not in seen, "Register each selected file only once.")
            seen.add(path)
            native = key != "ledger" and suffix == ".md"
            sources.append({"id": f"{key}-{index}", "role": role, "owner": "project", "kind": "file",
                            "path": Path(os.path.relpath(path, entry)).as_posix(),
                            "format": "native-markdown-v1" if native else "external"})
    mapping = {"schema_version": 1, "project": {"id": "overview-selection", "name": root.name or "Project",
               "root": Path(os.path.relpath(root, entry)).as_posix()}, "runtime_roots": [], "sources": sources,
               "default_task_source": None, "default_epic_source": None, "rule_sources": []}
    validate("Workspace", mapping)
    return yaml_dump(mapping).encode("utf-8")


def prepare(args):
    checked(args.platform == CURRENT_PLATFORM, "Prepare the entry on its target platform.")
    root = Path(args.root).resolve(strict=True)
    entry_rel = relative_path(root, args.entry)
    entry = project_path(root, entry_rel)
    checked(entry != root, "Choose a dedicated project entry directory.")
    package = PANEL.parents[1]
    stamp = project_tools.prepare_identity(root, package, "overview")
    checked(not entry.is_relative_to(package), "Prepare the launcher in the adopted project, outside the toolkit package.")
    checked(all((PANEL / file).is_file() for file, _ in STATIC.values()), "The installed package is missing the overview UI.")
    config_file = project_path(root, entry_rel + "/" + CONFIG)
    config_rev = file_revision(config_file)
    previous = {}
    if config_rev is not None:
        previous = json_load(bounded_bytes(config_file, 65536).decode("utf-8"))
        checked(isinstance(previous, dict) and previous.get("schema") == ENTRY_SCHEMA and previous.get("entry") == entry_rel
                and previous.get("root") == str(root), "The destination contains an unrelated configuration.")
    selection = selected_mapping(args, root, entry)
    view_only = bool(getattr(args, "view", None) and not selection and not args.workspace)
    delivery_rel = relative_path(root, args.delivery_root or previous.get("delivery_root", "deliveries"))
    workspace_rel = (entry_rel + "/overview-sources.yaml" if selection else
                     relative_path(root, args.workspace or previous.get("workspace", "game-workflow/workspace.yaml")))
    mapping = project_path(root, workspace_rel)
    if not selection:
        OverviewSources(mapping, project_path(root, delivery_rel), project_root=root)
    target = args.targets or (previous.get("targets") if view_only else None)
    target_rel = relative_path(root, target) if target else None
    raw = bounded_bytes(project_path(root, target_rel)) if target_rel else None
    if view_only and previous and not args.targets:
        checked((revision(raw) if raw is not None else None) == previous.get("targets_revision"),
                "The target declaration changed. Check it and pass --targets to bind it again.", "entry_changed")
    targets = read_targets(raw, root)
    if project_tools.pin(root):
        package_data = project_tools.inventory(package)
        for path in dict.fromkeys(row["entry"] for row in targets.get("review", [])):
            project_tools.check_entry(root, package, package_data, path, "review")
    config = {"schema": ENTRY_SCHEMA, "root": str(root), "entry": entry_rel, "workspace": workspace_rel,
              "delivery_root": delivery_rel, "targets": target_rel,
              "targets_revision": revision(raw) if raw is not None else None,
              "language": args.language or previous.get("language", "en"), "platform": args.platform}
    checked(config["language"] in ("en", "zh-CN"), "Invalid overview language.")
    if stamp:
        config["toolkit"] = stamp
        config["launcherScript"] = str(Path(__file__).resolve())
    key = int(entry_key(root, entry_rel)[:8], 16)
    name = {"windows": "open-project.cmd", "macos": "open-project.command", "linux": "open-project.sh"}[args.platform]
    path = project_path(root, entry_rel + "/" + name)
    launcher = launcher_text(args.platform, Path(__file__).resolve()).encode()
    launcher_rev = file_revision(path)
    desired_launcher_rev = revision(launcher)
    if selection:
        checked(not previous or (previous.get("workspace") == workspace_rel and previous.get("targets") == target_rel),
                "Preserve the existing overview. Choose a separate entry for the selection.")
        checked(file_revision(mapping) in (None, revision(selection)),
                "The selection differs. Reuse the entry mapping with --workspace or choose a different entry.")
    previous_view = previous.get("defaultView", "full" if previous else "simple")
    config["defaultView"] = getattr(args, "view", None) or previous_view
    checked(config["defaultView"] in ("simple", "full"), "Invalid default overview view.")
    config["port"] = args.port if args.port is not None else previous.get("port", 35000 + key % 20000)
    checked(type(config["port"]) is int and 1024 <= config["port"] <= 65535,
            "Choose a local port in the range 1024–65535.")
    keep = getattr(args, "keep_running", None)
    if keep is None:
        keep = previous.get("keepRunning", False)
    checked(type(keep) is bool, "Invalid overview lifetime setting.")
    if keep:
        current_review(targets["review"])
        config["keepRunning"] = True
    if previous and (previous.get("port") != config["port"] or previous.get("toolkit") != stamp):
        prior = Endpoint(previous["port"], review_entry.panel_key("overview", root, entry, previous.get("toolkit")))
        checked(prior.request()["state"] not in {"running", "stopping"},
                "Stop the previous overview before changing its address or toolkit.", "entry_running")
    checked(launcher_rev is None or launcher_rev in {desired_launcher_rev, previous.get("launcher_revision")},
            "An existing launcher differs. Preserve it and use a new entry location.")
    config["launcher_revision"] = desired_launcher_rev
    guard = lambda value: project_path(root, value.relative_to(root).as_posix())
    launchers = [(path, launcher, launcher_rev)]
    extras = {}
    previous_launchers = previous.get("panelLaunchers", {})
    checked(isinstance(previous_launchers, dict), "Invalid panel launcher bindings.")
    if keep or previous_launchers:
        for stem, command in (("open-current-review", "open --current-review"), ("stop-panels", "stop")):
            extra = project_path(root, entry_rel + "/" + stem + path.suffix)
            if stem == "open-current-review" and extra.name not in previous_launchers and not (
                    keep and current_review(targets["review"])):
                continue
            data = launcher_text(args.platform, Path(__file__).resolve(), command).encode()
            old_rev = file_revision(extra)
            checked(old_rev is None or old_rev in {revision(data), previous_launchers.get(extra.name)},
                    f"Preserve the customized {extra.name} launcher before preparing panels.")
            launchers.append((extra, data, old_rev))
            extras[extra.name] = revision(data)
        config["panelLaunchers"] = extras
    if selection and file_revision(mapping) != revision(selection):
        atomic_write(mapping, selection, None, guard)
    for destination, data, old_rev in launchers:
        if revision(data) != old_rev:
            atomic_write(destination, data, old_rev, guard)
            if args.platform != "windows":
                destination.chmod(0o755)
    atomic_write(config_file, encode(config), config_rev, guard)
    return {"entry": str(entry), "launcher": str(path), "port": config["port"], "toolkit": stamp}


class OverviewSession:
    def __init__(self, entry):
        self.entry = entry
        targets = entry.targets()
        self.media_secret = secrets.token_bytes(32)
        self._parse_cache = ParsedDocumentCache()
        self.sources = OverviewSources(entry.mapping, entry.delivery_root, targets.get("reports", ()),
                                       self.media_secret, self._parse_cache, project_root=entry.root)
        self.actions = OverviewActions(entry.root, targets)
        if entry.pinned:
            self.actions.expected_toolkit = entry.toolkit
        self.token = secrets.token_urlsafe(32)
        self.lock = RLock()
        self.snapshot = None

    def overview(self):
        if self.snapshot is None:
            return self.refresh()
        self.entry.check_revision()
        return self.snapshot

    def preflight(self, report, *, require_graph=False):
        report_path(self.entry.root, report)
        self.entry.check_revision()
        with self.sources.checked_delivery_inventory(report) as (reviews, diagnostics):
            reports = {row["path"]: row for row, _ in reviews}
            if not reports and not diagnostics:
                diagnostics = [{"code": "report_unregistered", "path": report,
                                "message": "No report is discoverable or explicitly registered at this path."}]
            tools = self.actions.describe(reports, verify=True, report=report)
            self.entry.check_revision()
        def outcome(rows):
            states = {row["status"] for row in rows}
            if not states:
                return "not_registered"
            if "unavailable" in states:
                return "blocked"
            return "ready" if states == {"ready"} else "unverified"

        checks = {key: outcome(rows) for key, rows in tools.items()}
        required = ["play", "review"]
        if require_graph:
            required.append("graph")
            if not tools["graph"]:
                diagnostics = [*diagnostics, {"code": "graph_not_registered", "path": report,
                                             "message": "This report has no registered graph."}]
        states = {checks[key] for key in required}
        status = "blocked" if diagnostics or "blocked" in states else (
            "unverified" if "unverified" in states else "ready"
        )
        round_info = None
        if reviews:
            row, source_revision = reviews[0]
            round_info = {"scope": row["group"], "round": row["meta"]["round"], "revision": source_revision}
        return {"status": status, "toolkit": self.entry.toolkit, "report": report, "round": round_info, "diagnostics": diagnostics,
                "checks": checks, "graphRequired": require_graph, "tools": tools}

    def refresh(self):
        self.entry.check_revision()
        sources = OverviewSources(self.entry.mapping, self.entry.delivery_root, self.sources.registered_reports,
                                  self.media_secret, self._parse_cache, project_root=self.entry.root)
        model = sources.summary()
        reports = {row["path"]: row for row in model["sections"]["deliveries"]}
        manifests = {}
        tools = self.actions.describe(reports, manifests=manifests)
        catalog = overview_catalog.Catalog(self.entry.root, self.media_secret)
        for target, declaration in zip(tools["review"], self.actions.targets["review"]):
            if target["status"] != "ready":
                continue
            review = manifests[declaration["entry"], declaration["manifest_sha256"]]
            target["catalog"] = overview_catalog.summary(declaration, review)
            if not declaration.get("report") and not review.report:
                preview = catalog.current_preview(declaration, review)
                if preview:
                    target["preview"] = preview
            target["clientMismatch"] = bool(self.entry.toolkit and review.config.get("toolkit") != self.entry.toolkit)
        binding = [os.path.normcase(str(self.entry.root)), model["project"]["id"]]
        project = {**model["project"], "key": hashlib.sha256(encode(binding)).hexdigest()}
        for target in tools["play"]:
            if target["status"] != "unavailable":
                target["playtestKey"] = hashlib.sha256(encode([project["key"], target["fingerprint"]])).hexdigest()
        snapshot = {**model, "project": project, "language": self.entry.language,
                    "token": self.token, "entryKey": self.entry.key, "entryIdentity": self.entry.identity,
                    "toolkit": self.entry.toolkit, "tools": tools, "defaultView": self.entry.default_view,
                    "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.entry.check_revision()
        self.sources = sources
        self.snapshot = snapshot
        self.library = catalog
        self.reports = reports
        return self.snapshot

    def check_snapshot(self, revision_id):
        self.entry.check_revision()
        checked(self.snapshot is not None and revision_id == self.snapshot["revision"],
                "Refresh the overview before using this selection.", "revision_conflict")

    def source(self, identity, revision_id):
        self.check_snapshot(revision_id)
        return self.sources.read(identity, revision_id)

    def media(self, identity, revision_id):
        self.check_snapshot(revision_id)
        if identity.startswith("review-"):
            selection = self.library.selection(identity[7:])
            report = self.reports.get(selection.target.get("report"))
            if report:
                self.sources.read(report["id"], revision_id)
            else:
                self.sources.check_revision(revision_id)
            result = self.library.preview(identity[7:])
            self.entry.check_revision()
            return result
        return self.sources.media(identity, revision_id)

    def catalog(self, identity, revision_id):
        self.check_snapshot(revision_id)
        public = next((row for row in self.snapshot["tools"]["review"] if row["id"] == identity), None)
        checked(public and public.get("catalog"), "Review catalog unavailable.", "target_missing", 404)
        target = next(row for row in self.actions.targets["review"] if row["id"] == identity)
        self.actions.check_report("review", target, self.reports)
        review = self.actions.load_review(target)
        checked(overview_catalog.summary(target, review) == public["catalog"],
                "Refresh the overview to use this catalog.", "review_changed")
        self.sources.check_revision(revision_id)
        self.entry.check_revision()
        return self.library.read(target, review)

    def playtest(self, key):
        """Give a participant just enough to request the normal, revision-checked launch."""
        snapshot = self.overview()
        target = next((row for row in snapshot["tools"]["play"] if row.get("playtestKey") == key), None)
        checked(target is not None, "This playtest link is unavailable.", "target_missing", 404)
        return {"language": snapshot["language"], "id": target["id"],
                "revision": snapshot["revision"], "token": self.token}

    def launch(self, tool, identity, revision_id, *, selection=None):
        self.check_snapshot(revision_id)
        group = "graph" if tool == "graph-refresh" else tool
        row = next((row for row in self.actions.targets.get(group, []) if row["id"] == identity), None)
        if row and row.get("report") in self.reports:
            self.sources.read(self.reports[row["report"]]["id"], revision_id)
        elif row:
            self.sources.check_revision(revision_id)
        if selection is not None:
            checked(tool == "review" and row, "Select a registered review.", "invalid_request", 400)
            candidate = self.library.selection(selection, identity)
            self.actions.check_report("review", row, self.reports)
            self.library.check_selection(candidate)
            self.entry.check_revision()
            return self.actions.review(row, selection=candidate)
        return self.actions.launch(tool, identity, self.reports)


class OverviewHandler(review_entry.PanelHandler):
    def log_message(self, *_):
        pass

    def headers_valid(self):
        authority = f"127.0.0.1:{self.server.server_port}"
        # A shared link can navigate to the static start screen. All data and actions stay same-origin.
        participant_page = (self.command == "GET" and self.path == "/playtest" and
                            self.headers.get("Sec-Fetch-Mode") == "navigate" and
                            self.headers.get("Sec-Fetch-Dest") == "document")
        return (self.headers.get_all("Host") == [authority] and
                self.headers.get("Origin", "http://" + authority) == "http://" + authority and
                (participant_page or self.headers.get("Sec-Fetch-Site") != "cross-site"))

    def reply(self, status, data, content_type="application/json"):
        # Only slice bytes after the full, revision-checked video has been read.
        video = content_type.startswith("video/")
        size = len(data)
        headers = self.headers.get_all("Range") if video else None
        if headers:
            match = re.fullmatch(r"bytes=([0-9]{0,18})-([0-9]{0,18})", headers[0]) if len(headers) == 1 else None
            start, end = size, size - 1
            if match and match[1]:
                start = int(match[1])
                if match[2]:
                    end = min(end, int(match[2]))
            elif match and match[2]:
                start = max(0, size - int(match[2]))
            status = 206 if start <= end else 416
            data = data[start:end+1]
        self.send_response(status)
        if video:
            self.send_header("Accept-Ranges", "bytes")
            if headers:
                span = f"{start}-{end}" if status == 206 else "*"
                self.send_header("Content-Range", f"bytes {span}/{size}")
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") or content_type == "application/json" else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        try:
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Navigation may cancel an in-flight image. Its response has no reader.
            self.close_connection = True

    def json(self, data, status=200):
        self.reply(status, encode(data))

    def error(self, exc):
        status = getattr(exc, "status", 409)
        if type(status) is not int:
            status = 409
        self.json({"error": getattr(exc, "code", "entry_error"), "message": str(exc)}, status)

    def do_GET(self):
        if not self.headers_valid():
            return self.error(ActionError("forbidden", "The request did not originate from this local entry.", 403))
        self.server.last = time.monotonic()
        session = self.server.session
        try:
            parsed = urlsplit(self.path)
            if parsed.path == "/favicon.ico" and not parsed.query:
                return self.reply(204, b"", "image/x-icon")
            if parsed.path in STATIC and (not parsed.query or parsed.path == "/"):
                name, content_type = STATIC[parsed.path]
                return self.reply(200, (PANEL / name).read_bytes(), content_type)
            if parsed.path == "/__overview_health__" and not parsed.query:
                retiring = self.server.retiring
                try:
                    session.entry.check_config()
                except (ActionError, OSError):
                    retiring = True
                    if not self.server.managed:
                        self.server.retiring = True
                return self.json({"identity": session.entry.identity, "entry_key": session.entry.key,
                                  "retiring": retiring, "idleSeconds": self.server.idle_seconds,
                                  "toolkit": session.entry.toolkit}, 409 if retiring else 200)
            if parsed.path == "/api/media":
                values = parse_qs(parsed.query, max_num_fields=2, strict_parsing=True)
                checked(set(values) == {"id", "revision"} and all(len(item) == 1 for item in values.values()),
                        "Provide a media ID and snapshot revision.", "invalid_request", 400)
                with session.lock:
                    data, mime = session.media(values["id"][0], values["revision"][0])
                return self.reply(200, data, mime)
            with session.lock:
                if parsed.path == "/api/overview" and not parsed.query:
                    return self.json(session.overview())
                if parsed.path == "/api/playtest":
                    values = parse_qs(parsed.query, max_num_fields=1, strict_parsing=True)
                    checked(set(values) == {"key"}, "Provide a playtest key.", "invalid_request", 400)
                    return self.json(session.playtest(values["key"][0]))
                if parsed.path in ("/api/catalog", "/api/source"):
                    values = parse_qs(parsed.query, max_num_fields=2, strict_parsing=True)
                    checked(set(values) == {"id", "revision"} and all(len(item) == 1 for item in values.values()),
                            "Provide a source ID and snapshot revision.", "invalid_request", 400)
                    read = session.catalog if parsed.path == "/api/catalog" else session.source
                    return self.json(read(values["id"][0], values["revision"][0]))
            return self.error(ActionError("not_found", "The route is unavailable.", 404))
        except ENTRY_ERRORS as exc:
            return self.error(exc)

    def handle_action(self):
        session = self.server.session
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if not (self.headers_valid() and self.headers.get_all("Origin") == [origin] and
                secrets.compare_digest(self.headers.get("X-Gamecaden-Token", "").encode(), session.token.encode())):
            return self.error(ActionError("forbidden", "The request did not carry a valid local session.", 403))
        self.server.last = time.monotonic()
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            checked(0 < size <= 4096 and self.headers.get_content_type() == "application/json",
                    "Expected a bounded JSON action.", "invalid_request", 400)
            value = json_load(self.rfile.read(size).decode("utf-8"))
            checked(isinstance(value, dict), "Expected a JSON object.", "invalid_request", 400)
            with session.lock:
                if self.path == "/api/refresh" and not value:
                    return self.json(session.refresh())
                if self.path == "/api/launch" and all(isinstance(item, str) for item in value.values()):
                    fields = {"tool", "id", "revision"}
                    if set(value) == fields:
                        return self.json(session.launch(value["tool"], value["id"], value["revision"]))
                    if set(value) == fields | {"selection"} and value["tool"] == "review":
                        return self.json(session.launch("review", value["id"], value["revision"],
                                                        selection=value["selection"]))
            return self.error(ActionError("invalid_request", "The action or its fields are invalid.", 400))
        except subprocess.TimeoutExpired:
            return self.error(ActionError("launch_timeout", "The target did not answer in time. Check its native diagnostics."))
        except ENTRY_ERRORS as exc:
            return self.error(exc)


class OverviewServer(review_entry.PanelServer):
    def __init__(self, session, idle_seconds=900):
        self.idle_seconds = idle_seconds
        self.session = session
        self.retiring = False
        self.managed = False
        self.heartbeat = ReviewHeartbeat()
        self.control_lock = RLock()
        self.worker = None
        endpoint = Endpoint.overview(session.entry)
        super().__init__(("127.0.0.1", endpoint.port), OverviewHandler, endpoint.key)

    def panel_status(self):
        return {"keepRunning": self.managed, "currentReview": self.heartbeat.current,
                "reviewError": self.heartbeat.error}

    def start_panels(self):
        with self.control_lock:
            if self.stopping.is_set() or self.retiring:
                return
            self.managed = True
            self.maintain(force=True)
            if self.worker is None:
                self.worker = Thread(target=self.watch_entry, name="overview-current-review")
                self.worker.start()

    def maintain(self, *, force=False):
        try:
            # Only a successfully prepared configuration can replace the live session.
            # Never infer the current round from a directory or an unbound targets edit.
            old = self.session.entry
            try:
                old.check_config()
            except (ActionError, OSError):
                try:
                    entry = PreparedEntry(old.path)
                    checked(Endpoint.overview(entry) == Endpoint.overview(old),
                            "The overview address or toolkit changed. Reopen the matching entry.")
                    replacement = OverviewSession(entry)
                    entry.check_revision()
                    self.session = replacement
                    self.heartbeat = ReviewHeartbeat()
                except ENTRY_ERRORS:
                    self.retiring = True
                    raise
            if force or time.monotonic() >= self.heartbeat.due:
                self.heartbeat.update(self.session)
        except ENTRY_ERRORS as exc:
            self.heartbeat = ReviewHeartbeat()
            self.heartbeat.error = str(exc)
            self.heartbeat.due = time.monotonic() + 5

    def watch_entry(self):
        while not self.stopping.wait(max(.1, min(1, self.heartbeat.due - time.monotonic()))):
            with self.control_lock:
                if not self.stopping.is_set():
                    self.maintain()

    def server_close(self):
        self.stopping.set()
        with self.control_lock:
            worker = self.worker
        if worker:
            worker.join()
        super().server_close()


def health_record(entry):
    conn = http.client.HTTPConnection("127.0.0.1", entry.port, timeout=.4)
    try:
        conn.request("GET", "/__overview_health__")
        response = conn.getresponse()
        data = json.loads(response.read(4096)) if response.status in {200, 409} else None
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, http.client.HTTPException):
        return {}
    finally:
        conn.close()


def health(entry):
    data = health_record(entry)
    return data.get("identity") == entry.identity and data.get("retiring") is False


def open_entry(entry, no_browser, *, keep_running=False, open_review=False):
    entry.check_revision()
    managed = keep_running or entry.keep_running
    if managed or open_review:
        targets = entry.targets()
        row = current_review(targets["review"])
        checked(not open_review or row, "Register a current review target first.", "review_missing")
    data = health_record(entry)
    if data.get("entry_key") == entry.key and data.get("retiring") is True:
        for _ in range(40):
            time.sleep(.1)
            data = health_record(entry)
            if not data.get("retiring"):
                break
    reused = data.get("identity") == entry.identity and data.get("retiring") is False
    if not reused:
        checked(loopback_port_available(entry.port, panel=True),
                "The port belongs to another entry or service. Prepare again with an unused port.", "port_conflict")
        entry.targets()
        process = subprocess.Popen(
            [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "serve", "--entry", str(entry.path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, creationflags=NO_WINDOW,
        )
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if health(entry):
                break
            if process.poll() is not None:
                if health(entry):
                    break
                raise ActionError("overview_start_failed", "The overview exited. Run serve on this entry for diagnostics.")
            time.sleep(.1)
        else:
            raise ActionError("overview_timeout", "The overview did not become ready. Check the entry or run serve for diagnostics.")
    result = {"url": f"http://127.0.0.1:{entry.port}/", "reused": reused}
    if managed:
        result.update(Endpoint.overview(entry).activate(entry.identity))
    if open_review:
        checked(not result.get("reviewError"), f"The overview is running. {result.get('reviewError')}",
                "review_unavailable")
        entry.check_revision()
        actions = OverviewActions(entry.root, targets)
        if entry.pinned:
            actions.expected_toolkit = entry.toolkit
        result["url"] = actions.review(row)["url"]
    if not no_browser:
        url = result["url"]
        checked(webbrowser.open(url), "The browser did not open. Open " + url, "browser_unavailable")
    return result


def manage_entry(entry, command):
    if command == "status":
        return inspect_panels(entry), 0
    if command == "restart":
        # Reject a stale or ambiguous declaration before stopping a working session.
        entry.check_revision()
        current_review(entry.targets()["review"])
    if command in {"stop", "restart"}:
        status = inspect_panels(entry, stop=True)
        remaining = [row for row in status["reviews"] if row["state"] != "stopped"]
        if command == "stop":
            return status, int(bool(remaining))
    result = open_entry(entry, True, keep_running=True)
    if command == "restart" and remaining:
        result["skippedReviews"] = remaining
    return result, int(bool(result["reviewError"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preparation = commands.add_parser("prepare")
    preparation.add_argument("--root", required=True)
    preparation.add_argument("--workspace", help="Mapping (defaults to the saved selection or game-workflow/workspace.yaml)")
    preparation.add_argument("--document", action="append", help="Project document for a standalone selection (repeatable)")
    preparation.add_argument("--plan", action="append", help="Existing Markdown plan for the selection (repeatable)")
    preparation.add_argument("--ledger", action="append", help="Original ledger for the selection (repeatable)")
    preparation.add_argument("--delivery-root", help="Delivery directory (new entries default to deliveries)")
    preparation.add_argument("--entry", default="deliveries/entries/overview")
    preparation.add_argument("--targets", help="Project-relative JSON declaration of prepared targets and retained reports")
    preparation.add_argument("--language", choices=("en", "zh-CN"), help="Panel language (new entries default to en)")
    preparation.add_argument("--platform", choices=("windows", "macos", "linux"), default=CURRENT_PLATFORM)
    preparation.add_argument("--port", type=int)
    preparation.add_argument("--view", choices=("simple", "full"),
                             help="Default home view for a browser without a saved preference")
    preparation.add_argument("--keep-running", action=argparse.BooleanOptionalAction, default=None,
                             help="Keep the overview and current review running when opened")
    opener = commands.add_parser("open")
    opener.add_argument("--entry", required=True)
    opener.add_argument("--no-browser", action="store_true")
    opener.add_argument("--keep-running", action="store_true", help="Keep both panels running for this session")
    opener.add_argument("--current-review", action="store_true", help="Open the registered current review")
    for name, help_text in (("start", "Keep the overview and current review running without opening a browser"),
                            ("status", "Inspect registered panels without extending idle time"),
                            ("stop", "Stop this overview and its registered review services"),
                            ("restart", "Stop registered panels and start the overview and current review")):
        commands.add_parser(name, help=help_text).add_argument("--entry", required=True)
    server = commands.add_parser("serve")
    server.add_argument("--entry", required=True)
    server.add_argument("--idle-seconds", type=int, default=900)
    check = commands.add_parser("preflight")
    check.add_argument("--entry", required=True)
    check.add_argument("--require-graph", action="store_true",
                       help="Require a ready graph registered for this report, without starting it")
    check.add_argument("--report", required=True, help="Normalized project-relative report path")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            print(json.dumps(prepare(args)))
        elif args.command == "open":
            print(json.dumps(open_entry(PreparedEntry(args.entry), args.no_browser,
                                        keep_running=args.keep_running, open_review=args.current_review)))
        elif args.command in {"start", "status", "stop", "restart"}:
            result, code = manage_entry(PreparedEntry(args.entry), args.command)
            print(json.dumps(result))
            return code
        elif args.command == "preflight":
            result = OverviewSession(PreparedEntry(args.entry)).preflight(args.report, require_graph=args.require_graph)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["status"] == "ready" else 2
        else:
            session = OverviewSession(PreparedEntry(args.entry))
            checked(args.idle_seconds > 0, "Invalid idle timeout.")
            with OverviewServer(session, args.idle_seconds) as server:
                print(f"http://127.0.0.1:{server.server_port}/", flush=True)
                while server.running(not server.retiring and (
                        server.managed or time.monotonic() - server.last < server.idle_seconds)):
                    server.handle_request()
    except ENTRY_ERRORS as exc:
        print(json.dumps({"error": getattr(exc, "code", "entry_error"), "message": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

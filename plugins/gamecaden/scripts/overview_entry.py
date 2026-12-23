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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
from threading import RLock
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

import gamecaden_project as project_tools
from overview_actions import (ActionError, CURRENT_PLATFORM, NO_WINDOW, OverviewActions, bounded_bytes,
                              checked, loopback_port_available, project_path, read_targets, report_path)
from overview_sources import OverviewSources, SourceError
from workflow_formats import WorkflowError, json_load, revision
from workflow_storage import atomic_write, file_revision

PANEL = Path(__file__).resolve().parents[1] / "panels" / "overview"
ENTRY_SCHEMA = "gamecaden.overview-entry.v1"
CONFIG = "overview-entry.json"
STATIC = {"/": ("index.html", "text/html"), "/app.css": ("app.css", "text/css"),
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
        self.port = config["port"]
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


def launcher_text(platform, script):
    python = os.path.abspath(sys.executable)  # Preserve the selected virtual environment on POSIX.
    if platform == "windows":
        def cmd_path(path):
            return '"' + str(path).replace("%", "%%") + '"'
        return ("@echo off\r\nsetlocal DisableDelayedExpansion\r\nchcp 65001 >nul\r\n"
                f'{cmd_path(python)} -B -X utf8 {cmd_path(script)} open --entry "%~dp0."\r\n'
                'set "result=%errorlevel%"\r\nif not "%result%"=="0" pause\r\nexit /b %result%\r\n')
    return ("#!/bin/sh\nexec " + shlex.quote(python) + " -B -X utf8 " +
            shlex.quote(str(script)) + ' open --entry "$(dirname "$0")"\n')


def prepare(args):
    checked(args.platform == CURRENT_PLATFORM, "Prepare the entry on its target platform.")
    root = Path(args.root).resolve(strict=True)
    entry_rel = relative_path(root, args.entry)
    delivery_rel = relative_path(root, args.delivery_root)
    workspace_rel = relative_path(root, args.workspace)
    entry = project_path(root, entry_rel)
    checked(entry != root, "Choose a dedicated project entry directory.")
    package = PANEL.parents[1]
    stamp = project_tools.prepare_identity(root, package, "overview")
    checked(not entry.is_relative_to(package), "Prepare the launcher in the adopted project, outside the toolkit package.")
    checked(all((PANEL / file).is_file() for file, _ in STATIC.values()), "The installed package is missing the overview UI.")
    sources = OverviewSources(project_path(root, workspace_rel), project_path(root, delivery_rel))
    checked(sources.root == root, "The workspace belongs to another project.")
    target_rel = relative_path(root, args.targets) if args.targets else None
    raw = bounded_bytes(project_path(root, target_rel)) if target_rel else None
    targets = read_targets(raw, root)
    if project_tools.pin(root):
        package_data = project_tools.inventory(package)
        for path in dict.fromkeys(row["entry"] for row in targets.get("review", [])):
            project_tools.check_entry(root, package, package_data, path, "review")
    config = {"schema": ENTRY_SCHEMA, "root": str(root), "entry": entry_rel, "workspace": workspace_rel,
              "delivery_root": delivery_rel, "targets": target_rel,
              "targets_revision": revision(raw) if raw is not None else None,
              "language": args.language, "platform": args.platform}
    if stamp:
        config["toolkit"] = stamp
        config["launcherScript"] = str(Path(__file__).resolve())
    key = int(entry_key(root, entry_rel)[:8], 16)
    config["port"] = args.port or (35000 + key % 20000)
    checked(1024 <= config["port"] <= 65535, "Choose a local port in the range 1024–65535.")
    name = {"windows": "open-project.cmd", "macos": "open-project.command", "linux": "open-project.sh"}[args.platform]
    path = project_path(root, entry_rel + "/" + name)
    config_file = project_path(root, entry_rel + "/" + CONFIG)
    launcher = launcher_text(args.platform, Path(__file__).resolve()).encode()
    config_rev, launcher_rev = file_revision(config_file), file_revision(path)
    desired_launcher_rev = revision(launcher)
    previous = {}
    if config_rev is not None:
        previous = json_load(bounded_bytes(config_file, 65536).decode("utf-8"))
        checked(isinstance(previous, dict) and previous.get("schema") == ENTRY_SCHEMA and previous.get("entry") == entry_rel
                and previous.get("root") == str(root), "The destination contains an unrelated configuration.")
    checked(launcher_rev is None or launcher_rev in {desired_launcher_rev, previous.get("launcher_revision")},
            "An existing launcher differs. Preserve it and use a new entry location.")
    config["launcher_revision"] = desired_launcher_rev
    guard = lambda value: project_path(root, value.relative_to(root).as_posix())
    if launcher_rev != desired_launcher_rev:
        atomic_write(path, launcher, launcher_rev, guard)
        if args.platform != "windows":
            path.chmod(0o755)
    atomic_write(config_file, encode(config), config_rev, guard)
    return {"entry": str(entry), "launcher": str(path), "port": config["port"], "toolkit": stamp}


class OverviewSession:
    def __init__(self, entry):
        self.entry = entry
        targets = entry.targets()
        self.media_secret = secrets.token_bytes(32)
        self.sources = OverviewSources(entry.mapping, entry.delivery_root, targets.get("reports", ()), self.media_secret)
        checked(self.sources.root == entry.root, "The workspace belongs to another project.")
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
        sources = OverviewSources(self.entry.mapping, self.entry.delivery_root, self.sources.registered_reports, self.media_secret)
        checked(sources.root == self.entry.root, "The workspace belongs to another project.")
        model = sources.summary()
        reports = {row["path"]: row for row in model["sections"]["deliveries"]}
        tools = self.actions.describe(reports)
        binding = [os.path.normcase(str(self.entry.root)), model["project"]["id"]]
        project = {**model["project"], "key": hashlib.sha256(encode(binding)).hexdigest()}
        for target in tools["play"]:
            if target["status"] != "unavailable":
                target["playtestKey"] = hashlib.sha256(encode([project["key"], target["fingerprint"]])).hexdigest()
        snapshot = {**model, "project": project, "language": self.entry.language,
                    "token": self.token, "entryKey": self.entry.key, "toolkit": self.entry.toolkit, "tools": tools,
                    "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.entry.check_revision()
        self.sources = sources
        self.snapshot = snapshot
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
        return self.sources.media(identity, revision_id)

    def playtest(self, key):
        """Give a participant just enough to request the normal, revision-checked launch."""
        snapshot = self.overview()
        target = next((row for row in snapshot["tools"]["play"] if row.get("playtestKey") == key), None)
        checked(target is not None, "This playtest link is unavailable.", "target_missing", 404)
        return {"language": snapshot["language"], "id": target["id"],
                "revision": snapshot["revision"], "token": self.token}

    def launch(self, tool, identity, revision_id):
        self.check_snapshot(revision_id)
        group = "graph" if tool == "graph-refresh" else tool
        row = next((row for row in self.actions.targets.get(group, []) if row["id"] == identity), None)
        if row and row.get("report") in self.reports:
            self.sources.read(self.reports[row["report"]]["id"], revision_id)
        elif row:
            self.sources.check_revision(revision_id)
        return self.actions.launch(tool, identity, self.reports)


class OverviewHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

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
        self.send_response(status)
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
                try:
                    session.entry.check_config()
                except (ActionError, OSError):
                    self.server.retiring = True
                return self.json({"identity": session.entry.identity, "entry_key": session.entry.key,
                                  "retiring": self.server.retiring, "idleSeconds": self.server.idle_seconds, "toolkit": session.entry.toolkit}, 409 if self.server.retiring else 200)
            with session.lock:
                if parsed.path == "/api/overview" and not parsed.query:
                    return self.json(session.overview())
                if parsed.path == "/api/playtest":
                    values = parse_qs(parsed.query, max_num_fields=1, strict_parsing=True)
                    checked(set(values) == {"key"}, "Provide a playtest key.", "invalid_request", 400)
                    return self.json(session.playtest(values["key"][0]))
                if parsed.path == "/api/media":
                    values = parse_qs(parsed.query, max_num_fields=2, strict_parsing=True)
                    checked(set(values) == {"id", "revision"} and all(len(item) == 1 for item in values.values()),
                            "Provide an image ID and snapshot revision.", "invalid_request", 400)
                    data, mime = session.media(values["id"][0], values["revision"][0])
                    return self.reply(200, data, mime)
                if parsed.path == "/api/source":
                    values = parse_qs(parsed.query, max_num_fields=2, strict_parsing=True)
                    checked(set(values) == {"id", "revision"} and all(len(item) == 1 for item in values.values()),
                            "Provide a source ID and snapshot revision.", "invalid_request", 400)
                    return self.json(session.source(values["id"][0], values["revision"][0]))
            return self.error(ActionError("not_found", "The route is unavailable.", 404))
        except ENTRY_ERRORS as exc:
            return self.error(exc)

    def do_POST(self):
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
                if self.path == "/api/launch" and set(value) == {"tool", "id", "revision"} and all(
                    isinstance(item, str) for item in value.values()
                ):
                    return self.json(session.launch(value["tool"], value["id"], value["revision"]))
            return self.error(ActionError("invalid_request", "The action or its fields are invalid.", 400))
        except subprocess.TimeoutExpired:
            return self.error(ActionError("launch_timeout", "The target did not answer in time. Check its native diagnostics."))
        except ENTRY_ERRORS as exc:
            return self.error(exc)


class OverviewServer(ThreadingHTTPServer):
    daemon_threads = True
    timeout = 1

    def __init__(self, session, idle_seconds=900):
        self.idle_seconds = idle_seconds
        self.session = session
        self.last = time.monotonic()
        self.retiring = False
        super().__init__(("127.0.0.1", session.entry.port), OverviewHandler)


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


def open_entry(entry, no_browser):
    entry.check_revision()
    data = health_record(entry)
    reused = data.get("identity") == entry.identity and data.get("retiring") is False
    if not reused:
        if data.get("entry_key") == entry.key and data.get("retiring") is True:
            for _ in range(30):
                if not health_record(entry).get("retiring"):
                    break
                time.sleep(.1)
        checked(loopback_port_available(entry.port),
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
    url = f"http://127.0.0.1:{entry.port}/"
    if not no_browser:
        checked(webbrowser.open(url), "The browser did not open. Open " + url, "browser_unavailable")
    return {"url": url, "reused": reused}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preparation = commands.add_parser("prepare")
    preparation.add_argument("--root", required=True)
    preparation.add_argument("--workspace", default="game-workflow/workspace.yaml")
    preparation.add_argument("--delivery-root", default="deliveries")
    preparation.add_argument("--entry", default="deliveries/entries/overview")
    preparation.add_argument("--targets", help="Project-relative JSON declaration of prepared targets and retained reports")
    preparation.add_argument("--language", choices=("en", "zh-CN"), default="en")
    preparation.add_argument("--platform", choices=("windows", "macos", "linux"), default=CURRENT_PLATFORM)
    preparation.add_argument("--port", type=int)
    opener = commands.add_parser("open")
    opener.add_argument("--entry", required=True)
    opener.add_argument("--no-browser", action="store_true")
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
            print(json.dumps(open_entry(PreparedEntry(args.entry), args.no_browser)))
        elif args.command == "preflight":
            result = OverviewSession(PreparedEntry(args.entry)).preflight(args.report, require_graph=args.require_graph)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["status"] == "ready" else 2
        else:
            session = OverviewSession(PreparedEntry(args.entry))
            checked(args.idle_seconds > 0, "Invalid idle timeout.")
            with OverviewServer(session, args.idle_seconds) as server:
                print(f"http://127.0.0.1:{server.server_port}/", flush=True)
                while not server.retiring and time.monotonic() - server.last < server.idle_seconds:
                    server.handle_request()
    except ENTRY_ERRORS as exc:
        print(json.dumps({"error": getattr(exc, "code", "entry_error"), "message": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

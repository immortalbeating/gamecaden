"""Resolve explicitly registered overview targets and open their native entries."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode, urlsplit

import review_entry
from workflow_formats import WorkflowError, canonical, json_load
from workflow_storage import STATE_NAME


@dataclass(frozen=True)
class VerifiedReview:
    entry: Path
    config_sha: str
    config: dict
    manifest: dict
    items: dict
    report: str | None


class ActionError(Exception):
    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code, self.status = code, status


def checked(condition, message, code="invalid_target", status=409):
    if not condition:
        raise ActionError(code, message, status)


def bounded_bytes(path, limit=8 * 1024 * 1024):
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    checked(len(data) <= limit, "The declaration or manifest exceeds the supported size.")
    return data


def file_sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def fingerprint(tool, row):
    binding = {key: value for key, value in row.items() if key not in {"title", "current", "comparison"}}
    return "sha256:" + hashlib.sha256(canonical({"tool": tool, "target": binding}).encode()).hexdigest()


def project_path(root, value):
    """Resolve a project-owned path and reject linked components."""
    checked(isinstance(value, str) and value and not Path(value).is_absolute(),
            "Expected a project-relative path.")
    relative = Path(value)
    checked(not relative.drive and not relative.root and ":" not in value and
            all(part.lower() not in {"..", ".git", STATE_NAME} and not part.endswith((".", " "))
                for part in relative.parts),
            "The path leaves the project or enters an operational directory.")
    candidate = root
    for part in relative.parts:
        candidate /= part
        checked(not candidate.is_symlink() and not candidate.is_junction(),
                "Linked project paths require a separate adopted entry.")
    checked(candidate.resolve() == candidate, "The path does not resolve to the registered project location.")
    return candidate


def http_url(value):
    try:
        parsed = urlsplit(value)
        return (parsed.scheme in {"http", "https"} and bool(parsed.hostname) and
                parsed.username is None and parsed.password is None and
                not re.search(r"[\x00-\x20\\]", value) and
                (parsed.port is None or 0 < parsed.port <= 65535))
    except (ValueError, TypeError):
        return False


def loopback_port_available(port, *, panel=False):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if os.name == "nt":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            elif panel:
                # The panel host can rebind its own TIME_WAIT sockets on POSIX.
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", port))
            if panel:
                probe.listen(1)
        return True
    except OSError:
        return False


TOOL_KEYS = {
    "play": {"kind", "url", "build_id_path", "program", "args", "cwd", "platform", "sha256", "files", "comparison"},
    "review": {"entry", "manifest_sha256", "item", "candidate", "asset"},
    "graph": {"program", "version", "port", "index", "root", "freshness_paths"},
}
COMMON = {"id", "title", "baseline", "report", "current"}
PLATFORMS = {"windows", "macos", "linux"}
CURRENT_PLATFORM = {"win32": "windows", "darwin": "macos", "linux": "linux"}.get(sys.platform)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def read_targets(raw, root):
    if raw is None:
        return {tool: [] for tool in TOOL_KEYS}
    data = json_load(raw.decode("utf-8-sig"))
    checked(isinstance(data, dict) and data.get("schema") == "gamecaden.overview-targets.v1" and
            set(data) <= {"schema", "reports", *TOOL_KEYS}, "Invalid overview target declaration.")
    targets = {tool: validate_targets(tool, data.get(tool, []), root) for tool in TOOL_KEYS}
    if "reports" in data:
        targets["reports"] = validate_reports(data["reports"], root)
    return targets


def report_path(root, value):
    path = project_path(root, value)
    checked(path.relative_to(root).as_posix() == value and path.suffix.lower() == ".md",
            "Use a normalized project-relative Markdown report path.")
    return path


def validate_reports(rows, root):
    checked(isinstance(rows, list) and len(rows) <= 1000, "Invalid registered report list.")
    for row in rows:
        checked(isinstance(row, dict) and {"scope", "round", "path"} <= set(row)
                and set(row) <= {"scope", "round", "path", "sha256", "play_build_id"}, "Invalid registered report fields.")
        scope = row["scope"]
        checked(isinstance(scope, str) and 0 < len(scope) <= 160 and scope == scope.strip() and
                scope not in {".", ".."} and not re.search(r'[\x00-\x1f/\\:*?"<>|]', scope),
                "A registered report needs a stable, single-component scope.")
        checked(isinstance(row["round"], str) and re.fullmatch(r"r[1-9][0-9]{0,15}", row["round"]),
                "Use r1, r2, and so on for a registered report round.")
        report_path(root, row["path"])
        if "sha256" in row:
            checked(isinstance(row["sha256"], str) and re.fullmatch(r"[a-f0-9]{64}", row["sha256"]),
                    "A registered report SHA-256 must be lowercase hexadecimal.")
        if "play_build_id" in row:
            value = row["play_build_id"]
            checked("sha256" in row and isinstance(value, str) and 0 < len(value) <= 2048
                    and value == value.strip() and not any(ord(char) < 32 for char in value),
                    "A report play build ID requires its SHA-256 and a valid build ID.")
    return rows


def validate_targets(tool, rows, root):
    checked(isinstance(rows, list) and len(rows) <= (4 if tool == "graph" else 100), "Invalid target list.")
    seen = set()
    for row in rows:
        checked(isinstance(row, dict) and set(row) <= COMMON | TOOL_KEYS[tool], "Unexpected target fields.")
        for field in {"id", "title", "baseline", "report", "kind", "url", "build_id_path", "program", "cwd", "platform",
                      "sha256", "entry", "manifest_sha256", "item", "candidate", "asset", "version", "index", "root"} & row.keys():
            checked(isinstance(row[field], str) and 0 < len(row[field]) <= 2048 and
                    not any(ord(char) < 32 for char in row[field]), f"Invalid {field} in target.")
        identity = row.get("id", "")
        checked(re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", identity) and identity not in seen and row.get("title"),
                "Target IDs must be unique and carry a title.")
        seen.add(identity)
        checked(type(row.get("current", False)) is bool, "current must be a boolean.")
        if "report" in row:
            report_path(root, row["report"])
        if tool == "play":
            validate_play(row, root)
        elif tool == "review":
            checked("entry" in row and re.fullmatch(r"[a-f0-9]{64}", row.get("manifest_sha256", "")),
                    "A review target needs a prepared entry and manifest SHA-256.")
            project_path(root, row["entry"])
            checked("candidate" not in row or "item" in row, "A candidate requires an item ID.")
            checked("asset" not in row or "candidate" in row, "An asset link requires a registered review candidate.")
        else:
            validate_graph(row, root)
    checked(tool != "play" or sum(row.get("current", False) for row in rows) <= 1,
            "Choose at most one default play target.")
    return rows


def validate_play(row, root):
    checked(row.get("baseline") and row.get("kind") in {"web", "native"},
            "A play target needs a baseline and a supported kind.")
    if "comparison" in row:
        checked(type(row["comparison"]) is bool, "comparison must be a boolean.")
        checked(not row["comparison"] or ("report" in row and not row.get("current")),
                "A comparison needs a report and cannot be the current play target.")
    if row["kind"] == "web":
        checked(http_url(row.get("url", "")), "The web target requires an HTTP(S) URL.")
        checked(not (row.keys() & {"program", "args", "cwd", "sha256", "platform", "files"}),
                "Web targets contain a URL and delivery identity.")
        if "build_id_path" in row:
            path = row["build_id_path"]
            checked(re.fullmatch(r"/[A-Za-z0-9_.~-]+(?:/[A-Za-z0-9_.~-]+)*", path)
                    and not {".", ".."}.intersection(path.split("/")),
                    "A Web build ID must use an absolute path on the registered Web origin.")
        return
    checked(not (row.keys() & {"url", "build_id_path"}) and row.get("platform") in PLATFORMS and
            re.fullmatch(r"[a-f0-9]{64}", row.get("sha256", "")),
            "A native target needs a platform and executable SHA-256.")
    program = project_path(root, row.get("program"))
    checked(program.suffix.lower() == ".exe" if row["platform"] == "windows"
            else program.suffix.lower() not in {".cmd", ".bat", ".ps1", ".sh"},
            "Register a native executable for the target platform.")
    project_path(root, row.get("cwd", "."))
    args = row.get("args", [])
    checked(isinstance(args, list) and len(args) <= 64 and all(
        isinstance(arg, str) and len(arg) <= 2048 and "\0" not in arg for arg in args
    ), "Native arguments must be a bounded list of strings.")
    files = row.get("files", {})
    checked(isinstance(files, dict) and len(files) <= 128 and all(
        isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest) for digest in files.values()
    ), "Native dependencies require declared SHA-256 values.")
    for path in files:
        project_path(root, path)


def validate_graph(row, root):
    program = Path(row.get("program", ""))
    checked(program.is_absolute() and program.name.lower() in {"codebase-memory-mcp", "codebase-memory-mcp.exe"}
            and re.fullmatch(r"\d+\.\d+\.\d+", row.get("version", ""))
            and type(row.get("port")) is int and 1024 <= row["port"] <= 65535 and row.get("index"),
            "Register an absolute CBM executable, exact version, port, and index name.")
    graph_root = project_path(root, row.get("root", "."))
    paths = row.get("freshness_paths", [])
    checked(isinstance(paths, list) and len(paths) <= 32, "At most 32 freshness paths can be checked.")
    for path in paths:
        project_path(graph_root, path)


class OverviewActions:
    def __init__(self, root, targets):
        self.root = root
        self.targets = {tool: targets.get(tool, []) for tool in TOOL_KEYS}
        self.processes = {}
        self.expected_toolkit = None

    def describe(self, reports, *, verify=False, report=None, manifests=None):
        result = {}
        manifests = {} if manifests is None else manifests
        for tool, rows in self.targets.items():
            result[tool] = []
            for row in rows:
                if report is not None and row.get("report") != report:
                    continue
                public = {key: row[key] for key in COMMON | {"item", "candidate", "asset", "comparison"} if key in row}
                public["opens_url"] = tool != "play" or row["kind"] == "web"
                public["fingerprint"] = fingerprint(tool, row)
                if tool == "play" and row.get("report") in reports:
                    public["reportBuild"] = reports[row["report"]].get("playBuild")
                try:
                    self.check_report(tool, row, reports)
                    status = self.inspect(tool, row, manifests, verify)
                    if (verify and status["status"] == "ready" and "reportBuild" in public
                            and public["reportBuild"] is None and not row.get("comparison")):
                        status = {"status": "unverified", "code": "report_build_missing",
                                  "message": "The target passed its checks. The report does not identify its play build."}
                except (ActionError, WorkflowError, OSError, ValueError, KeyError, TypeError) as exc:
                    status = {"status": "unavailable", "code": getattr(exc, "code", "target_unavailable"),
                              "message": str(exc)}
                result[tool].append({**public, **status})
        return result

    @staticmethod
    def check_report(tool, row, reports):
        if "report" not in row:
            return
        checked(row["report"] in reports,
                "The referenced delivery report is unavailable. Restore that round before opening the target.",
                "report_missing")
        if tool == "play":
            source = reports[row["report"]]
            checked(not source.get("playBuildConflict"),
                    "The report and registered play build IDs conflict.", "report_build_conflict")
        if tool == "play" and not row.get("comparison"):
            source = reports[row["report"]]
            checked(not source.get("playBuildError"), "Specify one valid play build in the report header.",
                    "report_build_invalid")
            build = source.get("playBuild")
            checked(build is None or build == row["baseline"],
                    f"Report build {build!r} differs from registered play build {row['baseline']!r}.",
                    "report_build_mismatch")

    def inspect(self, tool, row, manifests, verify=False):
        if tool == "play" and row["kind"] == "native":
            if verify:
                self.verify_native_build(row)
            else:
                self.play_program(row)
                self.play_files(row, verify=False)
        elif tool == "play":
            if verify:
                if "build_id_path" not in row:
                    return {"status": "unverified", "code": "web_identity_missing",
                            "message": "The Web URL is registered. Verify the served build ID before delivery."}
                self.verify_web_build(row)
                return {"status": "ready", "message": "The served Web build ID matches the registered baseline."}
            return {"status": "registered", "message": "Registered Web URL. Availability is checked when opened."}
        elif tool == "review":
            _, _, round_report = self.review_path(row, manifests)
            if round_report:
                return {"status": "ready", "roundReview": True}
        elif tool == "graph":
            checked(Path(row["program"]).is_file(), "The configured CBM executable is missing.", "cbm_missing")
            checked(project_path(self.root, row.get("root", ".")).is_dir(), "The registered CBM root is missing.")
            return self.graph_state(row)
        return {"status": "ready"}

    def launch(self, tool, identity, reports):
        refresh_graph = tool == "graph-refresh"
        if refresh_graph:
            tool = "graph"
        row = next((entry for entry in self.targets.get(tool, []) if entry["id"] == identity), None)
        checked(row is not None, "The requested target is not registered.", "target_missing", 404)
        self.check_report(tool, row, reports)
        if tool == "play":
            result = self.play(row)
        elif tool == "review":
            result = self.review(row)
        else:
            result = self.graph(row, refresh=refresh_graph)
        return {**result, "fingerprint": fingerprint(tool, row)}

    def play_program(self, row):
        checked(row["platform"] == CURRENT_PLATFORM, "This build targets another platform.", "platform_mismatch")
        program = project_path(self.root, row["program"])
        cwd = project_path(self.root, row.get("cwd", "."))
        checked(program.is_file() and cwd.is_dir() and (os.name == "nt" or os.access(program, os.X_OK)),
                "The retained build or working directory is unavailable.", "build_missing")
        return program, cwd

    def verify_native_build(self, row):
        program, cwd = self.play_program(row)
        checked(file_sha(program) == row["sha256"], "The executable differs from this delivery baseline.",
                "build_changed")
        self.play_files(row, verify=True)
        return program, cwd

    def verify_web_build(self, row):
        url = urlsplit(row["url"])
        connection_type = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        conn = connection_type(url.hostname, url.port, timeout=2)
        try:
            conn.request("GET", row["build_id_path"], headers={"Accept": "application/json", "Cache-Control": "no-cache"})
            response = conn.getresponse()
            checked(response.status == 200, "The Web build identity endpoint did not return HTTP 200. Check the service and registered path.", "web_identity_unavailable")
            raw = response.read(65537)
            checked(len(raw) <= 65536, "The Web build identity response is too large.", "web_identity_invalid")
            identity = json_load(raw.decode("utf-8-sig"))
        except (OSError, http.client.HTTPException, ValueError, WorkflowError) as exc:
            raise ActionError("web_identity_unavailable", "Could not read the registered Web build identity. Check or start the project’s play service and retry.") from exc
        finally:
            conn.close()
        checked(isinstance(identity, dict) and isinstance(identity.get("buildId"), str) and identity["buildId"],
                "The Web identity document needs a buildId string.", "web_identity_invalid")
        checked(identity["buildId"] == row["baseline"],
                "The served Web build ID differs from the registered delivery baseline.", "build_changed")

    def play(self, row):
        if row["kind"] == "web":
            if "build_id_path" in row:
                self.verify_web_build(row)
            return {"status": "opened", "url": row["url"], "message": "Open the registered Web target."}
        program, cwd = self.verify_native_build(row)
        key = fingerprint("play", row)
        self.processes = {identity: process for identity, process in self.processes.items() if process.poll() is None}
        if key in self.processes:
            return {"status": "reused", "message": "The process started for this exact target is still running."}
        process = subprocess.Popen([str(program), *row.get("args", [])], cwd=cwd, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.processes[key] = process
        try:
            exit_code = process.wait(timeout=.15)
        except subprocess.TimeoutExpired:
            return {"status": "started", "message": "The registered executable was started."}
        raise ActionError("play_exited", f"The executable exited during launch (code {exit_code}).")

    def play_files(self, row, verify):
        for rel, digest in row.get("files", {}).items():
            path = project_path(self.root, rel)
            checked(path.is_file(), f"A registered build dependency is missing: {rel}", "build_missing")
            if verify:
                checked(file_sha(path) == digest, f"A registered build dependency changed: {rel}", "build_changed")

    def review_path(self, row, manifests=None):
        manifests = {} if manifests is None else manifests
        key = row["entry"], row["manifest_sha256"]
        if key not in manifests:
            manifests[key] = self.load_review(row)
        review = manifests[key]
        round_report = review.report
        if round_report and "report" in row:
            checked(round_report == row["report"], "The review belongs to another delivery report.", "review_changed")
        if "item" in row:
            item = review.items.get(row["item"])
            checked(item is not None and ("candidate" not in row or row["candidate"] in item),
                    "The registered review item or candidate is unavailable.", "candidate_missing")
        return review.entry, review.config_sha, round_report

    def load_review(self, row):
        entry = project_path(self.root, row["entry"])
        manifest = project_path(self.root, (entry / review_entry.MANIFEST).relative_to(self.root).as_posix())
        config_file = project_path(self.root, (entry / review_entry.CONFIG).relative_to(self.root).as_posix())
        protocol = project_path(self.root, (entry / "link-protocol.json").relative_to(self.root).as_posix())
        checked(manifest.is_file() and config_file.is_file() and protocol.is_file(),
                "Prepare the review entry with the current kit to open an exact review target.", "review_missing")
        protocol_data = json.loads(bounded_bytes(protocol, 1024))
        checked(isinstance(protocol_data, dict) and protocol_data.get("schema") == "gamecaden.review-link.v1",
                "The review entry does not support version-bound links.", "review_incompatible")
        config, root, config_sha = review_entry.read_config(entry)
        if self.expected_toolkit:
            checked(config.get("toolkit") == self.expected_toolkit,
                    "The prepared review uses a different toolkit. Refresh its client using the project binding.", "review_incompatible")
        checked(root == self.root and Path(config["entry"]).resolve() == entry, "The review entry belongs to another project.")
        checked(type(config.get("port")) is int and 1024 <= config["port"] <= 65535,
                "The prepared review port is invalid.")
        raw = bounded_bytes(manifest)
        checked(hashlib.sha256(raw).hexdigest() == row["manifest_sha256"],
                "The registered review manifest has changed. Prepare the entry for this round again.", "review_changed")
        data = review_entry.validate_manifest(json_load(raw.decode("utf-8")))
        items = {item["id"]: {candidate["id"] for candidate in item.get("candidates", [])}
                 for item in data["items"]}
        binding = config.get("roundFeedback")
        if binding:
            report = project_path(root, binding["report"])
            checked(hashlib.sha256(bounded_bytes(report)).hexdigest() == binding["reportSha256"],
                    "The review report changed after preparation.", "review_changed")
        return VerifiedReview(entry, config_sha, config, data, items, binding["report"] if binding else None)

    def review(self, row, *, selection=None):
        if selection:
            checked(row == selection.target, "The review registration changed.", "review_changed")
            row = {**row, "item": selection.item, "candidate": selection.candidate}
        entry, config_sha, _ = self.review_path(row)
        if selection:
            checked(config_sha == selection.config_sha, "The review client changed.", "review_changed")
        result = review_entry.ensure_entry(entry, python=sys.executable, expected_config=config_sha)
        query = urlencode({"manifestSha256": row["manifest_sha256"]})
        fragment = urlencode({key: row[key] for key in ("item", "candidate") if key in row})
        return {"status": "reused" if result["reused"] else "opened",
                "url": f'{result["url"]}?{query}' + (f"#{fragment}" if fragment else ""),
                "message": "Open the bound review manifest and selection."}

    def graph_state(self, row):
        config = self.cbm_json(row, "GET", "/api/ui-config")
        if config is None:
            return {"status": "standby"}
        checked(config.get("version") == row["version"], "The running Lens version differs from the registration.",
                "cbm_version")
        status = self.cbm_call(row, "index_status", {"project": row["index"]})
        if status.get("missing"):
            return {"status": "unindexed", "message": "Prepare the registered project index in Lens."}
        root = status.get("root_path")
        checked(isinstance(root, str) and Path(root).is_absolute() and
                Path(root).resolve() == project_path(self.root, row.get("root", ".")),
                "The CBM index resolves to another project root.", "index_mismatch")
        if status.get("status") not in {"ready", "indexed"}:
            return {"status": "unindexed", "message": "Lens has not reported a ready index."}
        details = {}
        if isinstance(status.get("indexed_at"), str):
            details["indexed_at"] = status["indexed_at"]
        watch = status.get("watch")
        if isinstance(watch, dict) and type(watch.get("watched")) is bool:
            details["watched"] = watch["watched"]
            if watch.get("strategy") in ("git", "tree", "none", "pending"):
                details["watch_strategy"] = watch["strategy"]
        requested = list(dict.fromkeys(row.get("freshness_paths", [])))
        details.update(sampled_paths=0, requested_paths=len(requested))
        if requested:
            coverage = self.cbm_call(row, "check_index_coverage",
                                     {"project": row["index"], "paths": requested})
            samples = {}
            for path in (coverage or {}).get("paths") or []:
                if isinstance(path, dict):
                    name = path.get("requested_path", path.get("path"))
                    if name in requested:
                        samples.setdefault(name, []).append(path.get("freshness"))
            changed = ("metadata_changed", "content_changed", "missing")
            details["sampled_paths"] = sum(
                len(results) == 1 and results[0] in ("metadata_match", *changed) for results in samples.values()
            )
            if any(result in changed for results in samples.values() for result in results):
                return {**details, "status": "stale", "message": "Some registered paths changed. Refresh the index from Lens."}
            if details["sampled_paths"] != len(requested):
                return {**details, "status": "unknown", "message": "The bound index is available. Freshness could not be verified."}
        return {**details, "status": "ready", "message": "The bound index is available. Check coverage and freshness in Lens."}

    @classmethod
    def cbm_call(cls, row, tool, args):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": tool, "arguments": {**args, "format": "json"}}}
        data = cls.cbm_json(row, "POST", "/rpc", payload)
        checked(data is not None, "Lens stopped during verification.", "cbm_unavailable")
        try:
            result = data["result"]
            content = result["content"][0]["text"]
            if result.get("isError"):
                if tool == "index_status" and re.search(r"(not found|not indexed|no (?:project|index))", content, re.I):
                    return {"missing": True}
                raise ActionError("cbm_query_failed", "Lens could not inspect the registered index.")
            value = json.loads(content)
            checked(isinstance(value, dict), "Lens returned an incompatible index response.", "cbm_incompatible")
            return value
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ActionError("cbm_unavailable", "Could not verify the configured Lens endpoint.") from exc

    @staticmethod
    def cbm_json(row, method, path, payload=None):
        port = row["port"]
        # An unused local port needs no HTTP handshake. On Windows, connecting
        # to an idle Lens can otherwise cost the entire timeout on every refresh.
        if method == "GET" and path == "/api/ui-config" and loopback_port_available(port):
            return None
        origin = f"http://127.0.0.1:{port}"
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1.5)
        try:
            try:
                connection.connect()
            except (ConnectionRefusedError, TimeoutError):
                if loopback_port_available(port):
                    return None
                raise ActionError("cbm_unavailable", "The registered Lens port is occupied but did not respond.")
            connection.request(method, path, json.dumps(payload) if payload is not None else None,
                               {"Content-Type": "application/json", "Origin": origin})
            response = connection.getresponse()
            checked(response.status in ({202} if path == "/api/index" else {200}),
                    "The configured port did not return the expected Lens response.",
                    "cbm_incompatible")
            data = json.loads(response.read(2 * 1024 * 1024))
            checked(isinstance(data, dict), "Lens returned an incompatible response.", "cbm_incompatible")
            return data
        except (OSError, http.client.HTTPException, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ActionError("cbm_unavailable", "Could not verify the configured Lens endpoint.") from exc
        finally:
            connection.close()

    def graph(self, row, refresh=False):
        checked(Path(row["program"]).is_file(), "The configured CBM executable is missing.", "cbm_missing")
        root = project_path(self.root, row.get("root", "."))
        checked(root.is_dir(), "The registered CBM root is missing.")
        state = self.graph_state(row)
        reused = state["status"] != "standby"
        if not reused:
            self.start_graph(row, root)
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                try:
                    state = self.graph_state(row)
                    if state["status"] != "standby":
                        break
                except ActionError as error:
                    # A freshly started daemon can reserve its port before serving HTTP.
                    if error.code != "cbm_unavailable":
                        raise
                time.sleep(.2)
            checked(state["status"] != "standby", "Lens did not become available on the registered port.", "cbm_start_failed")
        checked(state["status"] != "unindexed", "Prepare this project and index name in Lens before opening it from the overview.",
                "cbm_unindexed")
        message = state.get("message", "Open the verified Lens project.")
        if refresh:
            job = self.cbm_json(row, "POST", "/api/index", {"root_path": str(root), "project_name": row["index"]})
            checked(job is not None and job.get("status") == "indexing",
                    "Lens did not accept the index refresh.", "cbm_refresh_failed")
            message = "Index refresh requested for the bound project. Follow the job in Lens."
        query = urlencode({"project": row["index"], "workspace": "architecture"})
        return {"status": "reused" if reused and not refresh else "opened",
                "url": f'http://127.0.0.1:{row["port"]}/?{query}', "message": message}

    @staticmethod
    def start_graph(row, root):
        args = [row["program"]]
        version = subprocess.run([*args, "--version"], capture_output=True, text=True, timeout=8,
                                 encoding="utf-8", errors="replace", cwd=root, creationflags=NO_WINDOW)
        checked(version.returncode == 0 and re.search(rf"(?<![\d.]){re.escape(row['version'])}(?![\d.])", version.stdout),
                "The installed CBM version differs from the registered version.", "cbm_version")
        started = subprocess.run([*args, "daemon", "start", f'--port={row["port"]}'],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 cwd=root, timeout=15, creationflags=NO_WINDOW)
        checked(started.returncode == 0, "CBM startup failed. Check its native daemon diagnostics.", "cbm_start_failed")

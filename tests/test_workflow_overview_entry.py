import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from argparse import Namespace
from unittest.mock import Mock, patch
from urllib.parse import urlencode
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/gamecaden/scripts"))

from overview_actions import ActionError, CURRENT_PLATFORM, OverviewActions, project_path, read_targets
from overview_entry import OverviewServer, OverviewSession, PreparedEntry, prepare
from overview_sources import OverviewSources, SourceError
import overview_sources
from workflow_project import Project
from workflow_formats import yaml_load, yaml_dump

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
REPORT = "deliveries/reviews/T-002-feedback/r1/review.md"


def free_port():
    # Mirror the overview's default range. Some hosts allocate browser-blocked ports such as 2049.
    for port in random.sample(range(35000, 55000), 32):
        with socket.socket() as listener:
            try:
                listener.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise OSError("No free overview test port found")


def request_json(port, method, path, value=None, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request(method, path, None if value is None else json.dumps(value), headers or {})
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


class OverviewEntryTest(unittest.TestCase):
    def test_idle_graph_does_not_attempt_a_slow_http_connection(self):
        with patch('overview_actions.http.client.HTTPConnection', side_effect=AssertionError('unexpected HTTP')):
            self.assertIsNone(OverviewActions.cbm_json({'port': free_port()}, 'GET', '/api/ui-config'))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gamecaden-overview-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "project"
        shutil.copytree(PACKAGE / "examples/v1/project", self.root)
        self.declaration = self.root / "targets.json"
        self.current = {"id": "current", "title": "Fixture", "kind": "web",
                        "url": "http://127.0.0.1:4173/r1/", "baseline": "fixture-r1",
                        "report": REPORT, "current": True}
        self.retained = {"id": "retained", "title": "Retained", "kind": "web",
                         "url": "http://127.0.0.1:4173/r0/", "baseline": "fixture-r0"}

    def prepared_session(self, targets):
        self.declaration.write_text(json.dumps({
            "schema": "gamecaden.overview-targets.v1", "play": targets
        }), encoding="utf-8")
        result = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
                                   delivery_root="deliveries", workspace="game-workflow/workspace.yaml",
                                   targets="targets.json", language="zh-CN", platform=CURRENT_PLATFORM, port=free_port()))
        launcher = Path(result["launcher"])
        self.assertEqual(launcher.suffix, {"windows": ".cmd", "macos": ".command", "linux": ".sh"}[CURRENT_PLATFORM])
        self.assertIn("open --entry", launcher.read_text(encoding="utf-8"))
        return OverviewSession(PreparedEntry(result["entry"]))

    def session(self):
        session = self.prepared_session([self.current, self.retained])
        server = OverviewServer(session)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        return session.entry.port

    def test_cached_overview_rechecks_the_prepared_target_declaration(self):
        port = self.session()
        self.assertEqual(request_json(port, "GET", "/api/overview")[0], 200)
        original = self.declaration.read_bytes()
        self.declaration.write_bytes(original + b"\n")
        status, problem = request_json(port, "GET", "/api/overview")
        self.assertEqual((status, problem["error"]), (409, "entry_changed"))
        self.declaration.write_bytes(original)
        self.assertEqual(request_json(port, "GET", "/api/overview")[0], 200)

    def test_shared_link_allows_only_the_static_participant_page(self):
        port = self.session()
        navigation = {"Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document", "Sec-Fetch-Site": "cross-site"}
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        self.addCleanup(conn.close)
        conn.request("GET", "/playtest", headers=navigation)
        page = conn.getresponse()
        self.assertEqual(page.status, 200)
        self.assertNotIn(b"report", page.read())
        for path in ("/", "/api/playtest?key=example", "/api/overview", "/playtest?unexpected"):
            self.assertEqual(request_json(port, "GET", path, headers=navigation)[0], 403)
        self.assertEqual(request_json(port, "GET", "/playtest", headers={**navigation, "Host": "foreign.invalid"})[0], 403)

    def test_bound_sources_and_launch_requests(self):
        with patch.object(OverviewSources, "summary", side_effect=AssertionError("Host startup read the source snapshot")):
            port = self.session()
            self.assertEqual(request_json(port, "GET", "/__overview_health__")[0], 200)
            path = "/?" + urlencode({"delivery": REPORT})
            with urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
                self.assertIn(b"Loading project sources", response.read())
        _, state = request_json(port, "GET", "/api/overview")
        self.assertEqual(state["language"], "zh-CN")
        self.assertEqual(state["project"]["id"], "example-game")
        record = state["sections"]["deliveries"][0]
        self.assertEqual(record["path"], REPORT)
        target = state["tools"]["play"][0]
        key = target["playtestKey"]
        self.assertRegex(key, r"^[0-9a-f]{64}$")
        self.assertIsNone(target["reportBuild"])
        self.assertEqual(request_json(port, "GET", "/api/playtest?key=unknown")[0], 404)
        status, participant = request_json(port, "GET", "/api/playtest?key=" + key)
        self.assertEqual(status, 200)
        self.assertEqual(participant, {"id": "current", "token": state["token"],
                                       "revision": state["revision"], "language": "zh-CN"})
        url = "/api/source?" + urlencode({"id": record["id"], "revision": state["revision"]})
        status, detail = request_json(port, "GET", url)
        self.assertEqual(status, 200)
        self.assertIn("T-002 feedback", detail["text"])
        headers = {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}",
                   "X-Gamecaden-Token": state["token"]}
        action = {"tool": "play", "id": "current", "revision": state["revision"]}
        self.assertEqual(request_json(port, "POST", "/api/launch", action)[0], 403)
        self.assertEqual(request_json(port, "POST", "/api/launch", action, {**headers, "Origin": "https://foreign.invalid"})[0], 403)
        self.assertEqual(request_json(port, "GET", "/api/overview", headers={"Host": "foreign.invalid"})[0], 403)
        self.assertEqual(request_json(port, "POST", "/api/launch", {**action, "args": ["arbitrary"]}, headers)[0], 400)
        status, opened = request_json(port, "POST", "/api/launch", action, headers)
        self.assertEqual(status, 200)
        self.assertEqual(opened["url"], self.current["url"])
        self.assertEqual(opened["fingerprint"], state["tools"]["play"][0]["fingerprint"])
        (self.root / REPORT).write_text("# Changed retained report", encoding="utf-8")
        self.assertEqual(request_json(port, "GET", url)[0], 409)
        self.assertEqual(request_json(port, "POST", "/api/launch", action, headers)[0], 409)
        self.assertEqual(request_json(port, "POST", "/api/launch", {**action, "id": "retained"}, headers)[0], 409)
        self.assertEqual(request_json(port, "POST", "/api/refresh", {}, headers)[0], 200)
        self.declaration.write_text("{}", encoding="utf-8")
        self.assertEqual(request_json(port, "POST", "/api/refresh", {}, headers)[1]["error"], "entry_changed")

    def test_native_build_dependencies_and_same_process(self):
        program = self.root / ("fixture.exe" if CURRENT_PLATFORM == "windows" else "fixture")
        payload = self.root / "fixture.pck"
        program.write_bytes(b"executable fixture")
        payload.write_bytes(b"build data")
        program.chmod(0o755)
        row = {"id": "native", "title": "Native", "kind": "native", "platform": CURRENT_PLATFORM,
               "program": program.name, "sha256": hashlib.sha256(program.read_bytes()).hexdigest(),
               "baseline": "fixture-native", "args": ["--safe-fixture"],
               "files": {payload.name: hashlib.sha256(payload.read_bytes()).hexdigest()}}
        targets = read_targets(json.dumps({"schema": "gamecaden.overview-targets.v1", "play": [row]}).encode(), self.root)
        actions = OverviewActions(self.root, targets)
        self.assertEqual(actions.describe({}, verify=True)["play"][0]["status"], "ready")
        bound = OverviewActions(self.root, {"play": [{**row, "report": REPORT}]})
        with patch.object(bound, "play", side_effect=AssertionError("Wrong native version launched")):
            reports = {REPORT: {"playBuild": "old-native"}}
            self.assertEqual(bound.describe(reports, verify=True)["play"][0]["code"], "report_build_mismatch")
            with self.assertRaises(ActionError) as mismatch:
                bound.launch("play", "native", reports)
            self.assertEqual(mismatch.exception.code, "report_build_mismatch")
        self.assertEqual(bound.describe({REPORT: {"playBuild": row["baseline"]}}, verify=True)["play"][0]["status"],
                         "ready")
        process = Mock()
        process.poll.return_value = None
        with patch("overview_actions.subprocess.Popen", return_value=process) as spawn, \
                patch.object(process, "wait", side_effect=subprocess.TimeoutExpired("fixture", .15)):
            self.assertEqual(actions.launch("play", "native", {})["status"], "started")
            self.assertEqual(actions.launch("play", "native", {})["status"], "reused")
            self.assertEqual(spawn.call_args.args[0], [str(program), "--safe-fixture"])
            payload.write_bytes(b"changed")
            self.assertEqual(actions.describe({}, verify=True)["play"][0]["code"], "build_changed")
            with self.assertRaisesRegex(ActionError, "dependency changed"):
                actions.launch("play", "native", {})
            self.assertEqual(spawn.call_count, 1)
        with self.assertRaises(ActionError):
            project_path(self.root, ".git./config")
        with self.assertRaises(ActionError):
            project_path(self.root, ".game-workflow-io /data")

    def test_recheck_mapping_before_opening_an_entry_or_refreshing_it(self):
        session = self.prepared_session([])
        original = session.overview()
        mapping = session.entry.mapping
        previous = session.sources
        real_resolve, real_open = Path.resolve, Path.open
        other = self.root.parent / "other.yaml"

        def changed_location(path, *args, **kwargs):
            return other if path == mapping else real_resolve(path, *args, **kwargs)

        def watch_open(path, *args, **kwargs):
            if path in (mapping, other):
                self.fail("A redirected mapping must be rejected before any content read")
            return real_open(path, *args, **kwargs)

        with patch.object(Path, "resolve", changed_location), patch.object(Path, "open", watch_open):
            for action in (lambda: OverviewSession(session.entry), session.refresh):
                with self.assertRaisesRegex(ActionError, "registered project location"):
                    action()
        for method, target in (("is_symlink", mapping), ("is_junction", mapping.parent)):
            check = getattr(Path, method)
            with patch.object(Path, method, lambda path: path == target or check(path)), patch.object(Path, "open", watch_open):
                with self.assertRaisesRegex(ActionError, "Linked project paths"):
                    session.refresh()
        self.assertIs(session.snapshot, original)
        self.assertIs(session.sources, previous)
        self.assertEqual(session.refresh()["revision"], original["revision"])

    def test_failed_refresh_keeps_the_previous_snapshot_and_source_guard(self):
        result = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
                                   delivery_root="deliveries", workspace="game-workflow/workspace.yaml",
                                   targets=None, language="en", platform=CURRENT_PLATFORM, port=free_port()))
        session = OverviewSession(PreparedEntry(result["entry"]))
        original = session.overview()
        sources = session.sources
        task = next(row for row in original["sections"]["work"] if row["kind"] == "task")
        path = self.root / task["path"]
        path.write_bytes(path.read_bytes() + b"\nUpdated")
        with patch.object(session.actions, "describe", side_effect=ActionError("unavailable", "Fixture failure")):
            with self.assertRaises(ActionError):
                session.refresh()
        self.assertIs(session.overview(), original)
        self.assertIs(session.sources, sources)
        with self.assertRaises(SourceError) as error:
            session.source(task["id"], original["revision"])
        self.assertEqual(error.exception.code, "revision_conflict")
        refreshed = session.refresh()
        self.assertNotEqual(refreshed["revision"], original["revision"])
        self.assertIn("Updated", session.source(task["id"], refreshed["revision"])["text"])
        mapping = self.root / "game-workflow/workspace.yaml"
        changed = yaml_load(mapping.read_text(encoding="utf-8"))
        changed["project"]["root"] = "../.."
        mapping.write_text(yaml_dump(changed), encoding="utf-8")
        with patch.object(OverviewSources, "summary", side_effect=AssertionError("Foreign sources were collected")):
            with self.assertRaisesRegex(ActionError, "another project"):
                session.refresh()
        self.assertIs(session.overview(), refreshed)

    def test_optional_graph_is_distinct_from_required_delivery_checks(self):
        server = self.build_service()
        (self.root / REPORT).write_text("# Review\nBaseline: fixture-r1\n", encoding="utf-8")
        session = self.prepared_session([self.current])
        absent = session.preflight(REPORT, require_graph=True)
        self.assertEqual(absent["status"], "blocked")
        self.assertEqual(absent["diagnostics"][0]["code"], "graph_not_registered")
        program = self.root / "codebase-memory-mcp.exe"
        program.touch()
        session.actions.targets["graph"] = [{"id": "map", "title": "Code", "program": str(program),
                                              "report": REPORT, "index": "demo", "version": "0.12.1", "port": free_port()}]
        with patch.object(session.actions, "start_graph", side_effect=AssertionError("unexpected side effect")), \
                patch.object(session.actions, "graph_state") as inspect:
            for state in ("standby", "unknown", "stale", "unindexed", "ready"):
                inspect.return_value = {"status": state}
                result = session.preflight(REPORT)
                self.assertEqual(result["status"], "ready")
                self.assertEqual(result["checks"]["play"], "ready")
                self.assertEqual(result["tools"]["graph"][0]["status"], state)
                self.assertEqual(session.preflight(REPORT, require_graph=True)["status"],
                                 "ready" if state == "ready" else "unverified")
            inspect.side_effect = ActionError("index_mismatch", "Wrong root")
            self.assertEqual(session.preflight(REPORT)["checks"]["graph"], "blocked")
            self.assertEqual(session.preflight(REPORT, require_graph=True)["status"], "blocked")
            server.build = "changed"
            self.assertEqual(session.preflight(REPORT)["status"], "blocked")

    def build_service(self):
        class BuildIdentity(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                self.server.requests.append(self.path)
                self.send_response(200 if self.path == "/build-id.json" else 404)
                self.end_headers()
                self.wfile.write(json.dumps({"buildId": self.server.build}).encode())

        server = ThreadingHTTPServer(("127.0.0.1", 0), BuildIdentity)
        server.build = self.current["baseline"]
        server.requests = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        self.current.update(url=f"http://127.0.0.1:{server.server_port}/play", build_id_path="/build-id.json")
        return server

    def test_preflight_binds_an_original_report_and_checks_the_served_web_build(self):
        server = self.build_service()
        original = "game-workflow/tasks/retained-review.md"
        retained_bytes = b"# Retained report\n\nBaseline: fixture-r1\n\nOriginal evidence stays here.\n"
        (self.root / original).write_bytes(retained_bytes)
        self.current.update(report=original)
        self.declaration.write_text(json.dumps({
            "schema": "gamecaden.overview-targets.v1",
            "reports": [{"scope": "legacy", "round": "r7", "path": original,
                         "sha256": hashlib.sha256(retained_bytes).hexdigest()}],
            "play": [self.current, {**self.retained, "report": REPORT}],
        }), encoding="utf-8")
        prepared = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
                                     delivery_root="deliveries", workspace="game-workflow/workspace.yaml",
                                     targets="targets.json", language="en", platform=CURRENT_PLATFORM, port=free_port()))
        session = OverviewSession(PreparedEntry(prepared["entry"]))
        with patch.object(Project, "source_inventory", side_effect=AssertionError("preflight scanned project records")):
            with patch.object(session.sources, "_review_locations", wraps=session.sources._review_locations) as locations, \
                 patch.object(overview_sources, "document_preview", wraps=overview_sources.document_preview) as preview:
                checked = session.preflight(original)
            self.assertEqual(checked["status"], "ready")
            self.assertEqual(locations.call_count, 2)
            self.assertEqual(preview.call_count, 1)
            self.assertEqual([row["id"] for row in checked["tools"]["play"]], ["current"])
            self.assertEqual(server.requests, ["/build-id.json"])
            self.assertEqual(session.preflight(REPORT)["status"], "unverified")
            server.build = "unexpected-build"
            checked = session.preflight(original)
            self.assertEqual(checked["status"], "blocked")
            self.assertEqual(checked["tools"]["play"][0]["code"], "build_changed")
        self.assertEqual((self.root / original).read_bytes(), retained_bytes)
        self.assertTrue(any(row["path"] == original for row in session.overview()["sections"]["deliveries"]))
        with self.assertRaises(ActionError) as error:
            session.launch("play", "current", session.snapshot["revision"])
        self.assertEqual(error.exception.code, "build_changed")
        (self.root / original).write_bytes(b"# Different report\n")
        checked = session.preflight(original)
        self.assertEqual(checked["diagnostics"][0]["code"], "report_changed")

    def test_retained_report_external_build_binding(self):
        server = self.build_service()
        report = self.root / REPORT
        original = b"# Historical report\n\nNarrative only.\n"
        report.write_bytes(original)
        digest = hashlib.sha256(original).hexdigest()
        binding = {"scope": "T-002-feedback", "round": "r1", "path": REPORT,
                   "sha256": digest, "play_build_id": server.build}
        comparison = {**self.current, "id": "compare", "current": False, "comparison": True}
        declaration = {"schema": "gamecaden.overview-targets.v1", "reports": [binding],
                       "play": [self.current, comparison]}
        self.declaration.write_text(json.dumps(declaration), encoding="utf-8")
        prepared = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
                                     delivery_root="deliveries", workspace="game-workflow/workspace.yaml",
                                     targets="targets.json", language="en", platform=CURRENT_PLATFORM, port=free_port()))
        session = OverviewSession(PreparedEntry(prepared["entry"]))
        self.assertEqual(session.preflight(REPORT)["status"], "ready")
        snapshot = session.overview()
        self.assertEqual(snapshot["sections"]["deliveries"][0]["playBuild"], server.build)
        self.assertEqual(session.launch("play", "current", snapshot["revision"])["status"], "opened")
        key = snapshot["tools"]["play"][0]["playtestKey"]
        self.assertEqual(session.playtest(key)["id"], "current")
        report.write_bytes(original + b"changed")
        self.assertEqual(session.preflight(REPORT)["diagnostics"][0]["code"], "report_changed")
        with self.assertRaises(SourceError):
            session.launch("play", session.playtest(key)["id"], snapshot["revision"])
        report.write_text("# Historical\nBaseline: conflicting\n", encoding="utf-8")
        binding["sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
        self.declaration.write_text(json.dumps(declaration), encoding="utf-8")
        prepared = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
                                     delivery_root="deliveries", workspace="game-workflow/workspace.yaml",
                                     targets="targets.json", language="en", platform=CURRENT_PLATFORM, port=free_port()))
        conflict = OverviewSession(PreparedEntry(prepared["entry"]))
        checked = conflict.preflight(REPORT)
        self.assertEqual([row["code"] for row in checked["tools"]["play"]],
                         ["report_build_conflict", "report_build_conflict"])
        snapshot = conflict.overview()
        self.assertNotIn("playtestKey", snapshot["tools"]["play"][0])
        with self.assertRaises(ActionError) as error:
            conflict.launch("play", "compare", snapshot["revision"])
        self.assertEqual(error.exception.code, "report_build_conflict")
        for invalid in ({k: v for k, v in binding.items() if k != "sha256"},
                        {**binding, "play_build_id": ""}, {**binding, "play_build_id": " bad "}):
            with self.subTest(invalid=invalid), self.assertRaises(ActionError):
                read_targets(json.dumps({**declaration, "reports": [invalid]}).encode(), self.root)

    def test_play_build_agreement_before_preflight_and_launch(self):
        server = self.build_service()
        self.current["baseline"] = server.build = "B"
        session = self.prepared_session([self.current])
        report = self.root / REPORT
        original = report.read_bytes()
        # This historical report carries a prose baseline. Keep it readable and launchable.
        legacy = session.preflight(REPORT)
        self.assertEqual(legacy["status"], "unverified")
        self.assertEqual(legacy["tools"]["play"][0]["code"], "report_build_missing")
        snapshot = session.overview()
        self.assertEqual(session.launch("play", "current", snapshot["revision"])["status"], "opened")
        self.assertEqual(report.read_bytes(), original)
        old_key = snapshot["tools"]["play"][0]["playtestKey"]

        report.write_text("# Demo\n\nBaseline: A\n\n## Results\nVerified on A.\n", encoding="utf-8")
        checked = session.preflight(REPORT)
        self.assertEqual(checked["status"], "blocked")
        conflict = checked["tools"]["play"][0]
        self.assertEqual((conflict["code"], conflict["reportBuild"], conflict["baseline"]),
                         ("report_build_mismatch", "A", "B"))
        refreshed = session.refresh()
        self.assertEqual(refreshed["sections"]["deliveries"][0]["playBuild"], "A")
        self.assertNotIn("playtestKey", refreshed["tools"]["play"][0])
        with self.assertRaises(ActionError):
            session.playtest(old_key)
        with self.assertRaises(ActionError) as error:
            session.launch("play", "current", refreshed["revision"])
        self.assertEqual(error.exception.code, "report_build_mismatch")

        report.write_text("# Demo\n\n版本：B <!-- gamecaden:playtest:build -->\n", encoding="utf-8")
        self.assertEqual(session.preflight(REPORT)["status"], "ready")
        refreshed = session.refresh()
        self.assertEqual(session.launch("play", "current", refreshed["revision"])["status"], "opened")
        server.build = "A"
        self.assertEqual(session.preflight(REPORT)["status"], "blocked")
        with self.assertRaises(ActionError) as error:
            session.launch("play", "current", refreshed["revision"])
        self.assertEqual(error.exception.code, "build_changed")

    def test_explicit_comparison_keeps_its_own_checks(self):
        server = self.build_service()
        (self.root / REPORT).write_text("# R1\nBaseline: A\n", encoding="utf-8")
        comparison = {**self.current, "id": "compare", "current": False, "comparison": True}
        session = self.prepared_session([self.current, comparison])
        primary, other = session.preflight(REPORT)["tools"]["play"]
        self.assertEqual((primary["status"], other["status"]), ("unavailable", "ready"))
        self.assertTrue(other["comparison"])
        prior = OverviewActions(self.root, {"play": [{k: v for k, v in comparison.items() if k != "comparison"}]})
        self.assertEqual(prior.describe({REPORT: {}})["play"][0]["fingerprint"], other["fingerprint"])
        snapshot = session.overview()
        self.assertEqual(session.launch("play", "compare", snapshot["revision"])["status"], "opened")
        server.build = "A"
        self.assertEqual(session.preflight(REPORT)["tools"]["play"][1]["code"], "build_changed")
        for invalid in ({**comparison, "current": True}, {**comparison, "comparison": "false"},
                        {**self.retained, "comparison": True}):
            with self.subTest(invalid=invalid), self.assertRaises(ActionError):
                read_targets(json.dumps({"schema": "gamecaden.overview-targets.v1", "play": [invalid]}).encode(),
                             self.root)

    def test_conflicting_report_builds_do_not_block_reading_or_unrelated_design_work(self):
        report = self.root / REPORT
        report.write_text("# Round\nBaseline: A\n基线：B\n", encoding="utf-8")
        session = self.prepared_session([self.current])
        self.assertEqual(session.preflight(REPORT)["tools"]["play"][0]["code"], "report_build_invalid")
        snapshot = session.overview()
        row = snapshot["sections"]["deliveries"][0]
        self.assertIn("Baseline: A", session.source(row["id"], snapshot["revision"])["text"])
        report.write_text("# Design review\n\nStory direction only.\n", encoding="utf-8")
        self.assertEqual(self.prepared_session([]).preflight(REPORT)["status"], "ready")

    def test_graph_version_root_freshness_and_missing_index(self):
        stub = {"version": "0.12.1", "root": str(self.root), "freshness": "metadata_match", "indexed": True}

        class Lens(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def send_json(self, value):
                payload = json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self):
                self.send_json({"version": stub["version"]})

            def do_POST(self):
                call = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                name = call["params"]["name"]
                if name == "index_status" and not stub["indexed"]:
                    self.send_json({"result": {"isError": True, "content": [{"text": "Project not found"}]}})
                    return
                data = ({"root_path": stub["root"], "status": "ready", **stub.get("details", {})} if name == "index_status"
                        else {"paths": [{"requested_path": stub.get("sample", "game/runtime.example.json"),
                                         "freshness": stub["freshness"]}]})
                self.send_json({"result": {"content": [{"text": json.dumps(data)}]}})

        server = ThreadingHTTPServer(("127.0.0.1", 0), Lens)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        program = self.root / "codebase-memory-mcp.exe"
        program.touch()
        graph = {"id": "graph", "title": "Graph", "program": str(program), "version": "0.12.1",
                 "port": server.server_port, "index": "fixture", "freshness_paths": ["game/runtime.example.json"]}
        actions = OverviewActions(self.root, {"graph": [graph]})
        states = [{"status": "standby"}, ActionError("cbm_unavailable", "initializing"), {"status": "ready"}]
        with patch.object(actions, "graph_state", side_effect=states), patch.object(actions, "start_graph") as start:
            self.assertEqual(actions.graph(graph)["status"], "opened")
            start.assert_called_once_with(graph, self.root)
        initial = actions.describe({})["graph"][0]
        self.assertEqual(initial["status"], "ready")
        self.assertEqual((initial["sampled_paths"], initial["requested_paths"]), (1, 1))
        self.assertNotIn("watched", initial)
        stub["sample"] = "unregistered.ts"
        partial = actions.describe({})["graph"][0]
        self.assertEqual((partial["status"], partial["sampled_paths"], partial["requested_paths"]), ("unknown", 0, 1))
        del stub["sample"]
        stub["details"] = {"indexed_at": "2025-01-01T10:00:00Z", "watch": {"watched": False}}
        stub["freshness"] = "metadata_changed"
        stale = actions.describe({})["graph"][0]
        self.assertEqual((stale["status"], stale["watched"], stale["indexed_at"]),
                         ("stale", False, "2025-01-01T10:00:00Z"))
        stub["details"]["watch"] = {"watched": True, "strategy": "pending"}
        self.assertEqual(actions.describe({})["graph"][0]["watch_strategy"], "pending")
        self.assertIn("project=fixture", actions.launch("graph", "graph", {})["url"])
        stub["root"] = str(self.root.parent)
        with self.assertRaisesRegex(ActionError, "another project"):
            actions.launch("graph", "graph", {})
        stub["root"] = str(self.root)
        stub["version"] = "0.12.0"
        with self.assertRaisesRegex(ActionError, "running Lens version"):
            actions.launch("graph", "graph", {})
        stub["version"] = "0.12.1"
        stub["indexed"] = False
        with self.assertRaisesRegex(ActionError, "Prepare this project"):
            actions.launch("graph", "graph", {})

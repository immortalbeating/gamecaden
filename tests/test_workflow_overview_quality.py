"""Focused anonymous coverage for overview source quality."""
import shutil
import re
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/gamecaden/scripts"))
from overview_sources import OverviewSources, SourceError
from workflow_formats import WorkflowError, validate
from workflow_io import Workflow

FIXTURE = Path(__file__).resolve().parents[1] / "plugins/gamecaden/examples/v1/project"


class OverviewQualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "project"
        shutil.copytree(FIXTURE, self.root)
        self.workspace = self.root / "game-workflow/workspace.yaml"
        self.adapter = OverviewSources(self.workspace, self.root / "deliveries")

    def test_invalid_record_has_multiple_field_errors_and_safe_read(self):
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        content = path.read_text(encoding="utf-8").replace("status: active", "status: done")
        content = re.sub(r"depends_on:\n.*?(?=---)", "depends_on:\n- T-001\n", content, flags=re.S)
        path.write_text(content, encoding="utf-8")
        summary = self.adapter.summary()
        item = next(x for x in summary["diagnostics"] if x.get("path") == "game-workflow/tasks/T-002-feedback.md")
        self.assertEqual(item["code"], "invalid_record")
        reader = Workflow(self.root)
        for action, payload in (("record.read", {"target": {"path": item["path"]}}), ("record.list", {"limit": 100})):
            response = reader.execute({"protocol_version": 1, "request_id": "bad-input-" + action,
                                       "operation": action, "context": {"project_root": str(self.root),
                                       "workspace": "game-workflow/workspace.yaml"}, "payload": payload})
            validate("Response", response)
            errors = response["errors"] if action == "record.read" else response["data"]["diagnostics"]
            issue = next(d for d in errors if d["code"] == "invalid_record")
            self.assertEqual(issue["target"]["path"], str(path))
            self.assertEqual(len(issue["details"]["errors"]), 2)
        self.assertEqual(item["details"]["id"], "T-002")
        self.assertEqual({tuple(e["path"]) for e in item["details"]["errors"]}, {("status",), ("depends_on", 0)})
        self.assertNotIn("T-002", [r["meta"].get("id") for r in summary["sections"]["work"]])
        self.assertEqual(self.adapter.read(item["record_id"], summary["revision"])["text"], path.read_bytes().decode("utf-8"))
        path.write_text(content + "\n", encoding="utf-8")
        with self.assertRaises(SourceError):
            self.adapter.read(item["record_id"], summary["revision"])

    def test_malformed_yaml_stays_an_omitted_native_record(self):
        broken = self.root / "game-workflow/tasks/T-002-feedback.md"
        broken.write_text("---\nid: T-002\nstatus: [unfinished\n---\n", encoding="utf-8")
        snapshot = self.adapter.summary()
        issue = next(row for row in snapshot["diagnostics"] if row.get("path", "").endswith(broken.name))
        self.assertEqual(issue["category"], "invalid_record")
        self.assertIn("unfinished", self.adapter.read(issue["record_id"], snapshot["revision"])["text"])
        self.assertNotIn(broken.name, [Path(row["path"]).name for row in snapshot["sections"]["external_sources"]])

    def test_nonmapping_embedded_record_does_not_hide_other_tasks(self):
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        path.write_text(path.read_text(encoding="utf-8") +
                        "\n<!-- workflow:record evidence EV-990 -->\n```yaml\n[invalid]\n```\n"
                        "Observation\n<!-- workflow:endrecord EV-990 -->", encoding="utf-8")
        snapshot = self.adapter.summary()
        issue = next(row for row in snapshot["diagnostics"] if row.get("path", "").endswith(path.name))
        self.assertEqual(issue["category"], "invalid_record")
        self.assertIn("T-001", [row["meta"].get("id") for row in snapshot["sections"]["work"]])

    def test_errors_are_bounded_and_unreliable_id_excluded(self):
        with self.assertRaises(WorkflowError) as error:
            validate("Task", {"id": "not-a-task", "depends_on": ["bad"] * 50})
        self.assertEqual(len(error.exception.details["errors"]), 20)
        self.assertTrue(error.exception.details["truncated"])
        self.assertNotIn("id", error.exception.details)

    def test_goal_skips_policy_and_external_is_distinct(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        roadmap.write_text("# Roadmap\n## Current goal\nExecution policy: autonomous-review\nDeliver the next playable build.\n", encoding="utf-8")
        self.workspace.write_text(self.workspace.read_text(encoding="utf-8").replace(
            "default_task_source:", "- id: external-test\n  role: notes\n  kind: file\n  path: external.txt\n  owner: project\n  format: external\ndefault_task_source:"), encoding="utf-8")
        (self.root / "game-workflow/external.txt").write_text("Original text", encoding="utf-8")
        result = self.adapter.summary()
        self.assertEqual(result["narrative"]["objective"]["text"], "Deliver the next playable build.")
        item = next(x for x in result["diagnostics"] if x.get("path") == "game-workflow/external.txt")
        self.assertEqual(item["category"], "external_original")
        self.assertTrue(any(x["code"] == "incomplete" for x in result["diagnostics"]))

"""Scoped discovery, explicit output exclusions and snapshot reuse."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from workflow_formats import WorkflowError, revision, validate, yaml_dump, yaml_load
from workflow_io import Workflow
from workflow_project import Project


FIXTURE = Path(__file__).resolve().parents[1] / "plugins/gamecaden/examples/v1/project"


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="gc-discovery-")
        self.root = Path(self.temp.name) / "project"
        shutil.copytree(FIXTURE, self.root)
        self.root = self.root.resolve()
        self.home = self.root / "game-workflow"
        self.workspace = self.home / "workspace.yaml"
        self.context = {"project_root": str(self.root), "base_dir": str(self.home)}
        self.target = self.home / "tasks/T-002-feedback.md"

    def tearDown(self):
        self.temp.cleanup()

    def mapping(self, patterns=None):
        value = yaml_load(self.workspace.read_text(encoding="utf-8"))
        if patterns is not None:
            next(row for row in value["sources"] if row["role"] == "task")["exclude"] = patterns
        return value

    def configure_directly(self, patterns):
        self.workspace.write_text(yaml_dump(self.mapping(patterns)), encoding="utf-8")

    def request(self, operation, payload, **extra):
        return {"protocol_version": 1, "request_id": "discovery-test", "operation": operation,
                "context": self.context, "payload": payload, **extra}

    def call(self, operation, payload, **extra):
        response = Workflow(self.root).execute(self.request(operation, payload, **extra))
        validate("Response", response)
        return response

    def producer(self):
        path = self.home / "tasks/T-002/evidence/raw/nested/report.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"large": "producer data"}\n', encoding="utf-8")
        return path

    def test_excluded_subtree_is_not_read_for_identity_discovery(self):
        output = self.producer()
        output.write_text("not valid JSON", encoding="utf-8")
        self.configure_directly(["*/evidence/raw"])
        original = Project.read_bytes

        def deny_output(project, path):
            self.assertNotEqual(Path(path), output)
            return original(project, path)

        with patch.object(Project, "read_bytes", deny_output):
            response = self.call("record.read", {"target": {"id": "T-002"}})
        self.assertEqual(response["status"], "ok", response)
        self.assertEqual(response["data"]["metadata"]["id"], "T-002")

    def test_excluded_output_is_complete_raw_read_only_by_path(self):
        output = self.producer()
        text = "arbitrary command output, including incomplete JSON {"
        output.write_text(text, encoding="utf-8")
        self.configure_directly(["**/raw"])
        response = self.call("record.read", {"target": {"path": str(output)}})
        self.assertEqual(response["status"], "ok", response)
        self.assertEqual(response["data"]["body"], text)
        self.assertEqual(response["data"]["capabilities"], ["record.read"])
        self.assertIsNone(response["data"]["metadata"])
        response = self.call("record.update", {"target": {"path": str(output)}, "body": "replace", "reason": "test"},
                             preconditions=[{"target": {"path": str(output)}, "expected_revision": revision(output.read_bytes())}])
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["errors"][0]["code"], "unsupported_write")
        self.assertEqual(output.read_text(encoding="utf-8"), text)

    def test_workflow_creation_cannot_put_a_record_in_excluded_outputs(self):
        self.producer()
        self.configure_directly(["**/raw"])
        destination = self.home / "tasks/T-002/evidence/raw/new/task.md"
        response = self.call("record.create", {"record_type": "task", "path": str(destination),
            "metadata": {"title": "Independent", "mode": "quick", "kind": "engineering", "status": "planned", "epic": None},
            "body": "A formal work record."}, preconditions=[{"target": {"path": str(destination)}, "expected_revision": None}])
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["errors"][0]["code"], "unsupported_write")
        self.assertFalse(destination.exists())

    def test_default_discovery_still_reads_all_registered_outputs(self):
        output = self.producer()
        project = Project(self.root, self.context)
        project.scan()
        self.assertIn(str(output), project.observed)

    def test_directory_globs_do_not_match_unrelated_or_partial_names(self):
        self.configure_directly(["**/raw"])
        project = Project(self.root, self.context)
        self.assertTrue(project.excluded_output(self.home / "tasks/raw/data.json"))
        self.assertTrue(project.excluded_output(self.home / "tasks/T-002/raw/deeper/data.json"))
        self.assertFalse(project.excluded_output(self.home / "tasks/T-002/draw/data.json"))
        self.assertFalse(project.excluded_output(self.home / "spec/raw/data.json"))

    def test_invalid_or_root_wide_exclusions_are_rejected(self):
        for pattern in ("/raw", "../raw", "raw/../other", "raw\\data", "C:/raw", "", "**", "*/*", "raw//nested"):
            with self.subTest(pattern=pattern):
                self.workspace.write_text(yaml_dump(self.mapping([pattern])), encoding="utf-8")
                with self.assertRaises((WorkflowError, ValueError)):
                    Project(self.root, self.context)

    def test_file_source_cannot_declare_directory_exclusions(self):
        value = self.mapping()
        next(row for row in value["sources"] if row["kind"] == "file")["exclude"] = ["raw"]
        with self.assertRaises(WorkflowError):
            validate("Workspace", value)

    def test_configure_cannot_exclude_existing_formal_record(self):
        value = self.mapping(["T-002"])
        hidden = self.home / "tasks/T-002/EV-990.md"
        hidden.parent.mkdir(exist_ok=True)
        hidden.write_bytes((self.home / "evidence/EV-002.md").read_bytes())
        response = self.call("workspace.configure", {"document": value},
            preconditions=[{"target": {"path": str(self.workspace)}, "expected_revision": revision(self.workspace.read_bytes())}])
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["errors"][0]["code"], "invalid_scope")
        self.assertNotIn("exclude", self.mapping()["sources"][0])

    def test_scan_reused_only_within_same_project_snapshot(self):
        project = Project(self.root, self.context)
        original = project.source_inventory
        with patch.object(project, "source_inventory", wraps=original) as inventory:
            first = project.ensure_scan()
            self.assertIs(project.ensure_scan(), first)
            self.assertEqual(project.resolve({"id": "T-002"}).id, "T-002")
            self.assertEqual(inventory.call_count, 1)
        fresh = Project(self.root, self.context)
        with patch.object(fresh, "source_inventory", wraps=fresh.source_inventory) as inventory:
            fresh.ensure_scan()
            self.assertEqual(inventory.call_count, 1)

    def test_creation_reuses_initial_discovery_for_allocation(self):
        original = Project.scan
        calls = []

        def count_scan(project, **kwargs):
            calls.append(project)
            return original(project, **kwargs)

        with patch.object(Project, "scan", count_scan):
            response = self.call("record.create", {"record_type": "task", "metadata": {
                "title": "New delivery", "mode": "quick", "kind": "engineering", "status": "planned", "epic": None},
                "body": "New goal."}, preconditions=[])
        self.assertEqual(response["status"], "ok", response)
        self.assertEqual(len(calls), 1)

    def test_empty_scan_is_also_reused(self):
        project = Project(self.root, self.context)
        project.sources = []
        with patch.object(project, "source_inventory", wraps=project.source_inventory) as inventory:
            project.ensure_scan()
            project.ensure_scan()
            with self.assertRaises(WorkflowError):
                project.resolve({"id": "T-999"})
            self.assertEqual(inventory.call_count, 1)

    def test_saved_view_reuses_initial_discovery(self):
        original = Project.scan
        calls = []

        def count_scan(project, **kwargs):
            calls.append(project)
            return original(project, **kwargs)

        output = self.home / "views/progress.json"
        with patch.object(Project, "scan", count_scan):
            response = self.call("view.build", {"view": "progress", "output_path": str(output)},
                preconditions=[{"target": {"path": str(output)}, "expected_revision": None}])
        self.assertEqual(response["status"], "ok", response)
        self.assertEqual(len(calls), 1)
        self.assertTrue(output.is_file())

    def test_reused_scan_still_checks_changed_source_bytes(self):
        project = Project(self.root, self.context)
        project.ensure_scan()
        expected = revision(self.target.read_bytes())
        self.target.write_bytes(self.target.read_bytes() + b"\nChanged.")
        project.ensure_scan()
        with self.assertRaises(WorkflowError) as caught:
            project.check_snapshot()
        self.assertEqual(caught.exception.target, {"path": str(self.target)})
        self.assertEqual(caught.exception.details["expected_revision"], expected)
        self.assertEqual(caught.exception.details["actual_revision"], revision(self.target.read_bytes()))

    def test_membership_conflict_reports_added_and_removed_paths_without_rescan(self):
        project = Project(self.root, self.context)
        project.ensure_scan()
        added = self.home / "notes/new.md"
        added.parent.mkdir(exist_ok=True)
        added.write_text("New note.", encoding="utf-8")
        with patch.object(project, "source_inventory", wraps=project.source_inventory) as inventory:
            with self.assertRaises(WorkflowError) as caught:
                project.check_snapshot()
        self.assertEqual(inventory.call_count, 1)
        details = caught.exception.details
        self.assertEqual(details["conflict_kind"], "source_membership")
        self.assertIn(str(added), [row["path"] for row in details["added"]])
        self.assertEqual(details["added_count"], 1)
        self.assertEqual(details["removed_count"], 0)

    def test_excluded_producer_changes_do_not_expand_snapshot_dependencies(self):
        output = self.producer()
        self.configure_directly(["**/raw"])
        project = Project(self.root, self.context)
        project.ensure_scan()
        output.write_text("changed output", encoding="utf-8")
        (output.parent / "new.json").write_text("more output", encoding="utf-8")
        project.check_snapshot()
        self.assertNotIn(str(output), project.observed)
        project.resolve({"path": str(output)})
        output.write_text("changed after explicitly reading", encoding="utf-8")
        with self.assertRaises(WorkflowError) as caught:
            project.check_snapshot()
        self.assertEqual(caught.exception.target, {"path": str(output)})

    def test_discarded_payload_can_be_loaded_by_later_full_scan(self):
        output = self.producer()
        project = Project(self.root, self.context)
        project.ensure_scan(retain_payloads=False)
        self.assertEqual(project.documents[output].data, b"")
        project.ensure_scan()
        self.assertEqual(project.documents[output].data, output.read_bytes())


if __name__ == "__main__":
    unittest.main()

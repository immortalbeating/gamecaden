"""Executable integration checks; all mutations use disposable project copies.

Run with this task's Python environment. Artifacts stay under work/io-runtime-eval
for inspection; the suite never deletes a user project or invokes engine/Git work.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from workflow_formats import Document, json_load, plain, revision, validate, yaml_dump, yaml_load
from workflow_io import Workflow, extraction_origin_note
from workflow_storage import Store, filesystem_path


BUNDLE = (Path(__file__).resolve().parents[1] / "plugins" / "gamecaden")
FIXTURE = BUNDLE / "examples/v1/project"
RUN_ROOT = BUNDLE.parents[1] / "work/io-runtime-eval"
RUN_ROOT.mkdir(parents=True, exist_ok=True)
CLI = BUNDLE / "scripts/workflow_io.py"


class Integration(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=RUN_ROOT))
        self.root = self.folder / "project"
        self.assertTrue(self.root.resolve().is_relative_to(RUN_ROOT.resolve()))
        shutil.copytree(FIXTURE, self.root)
        self.api = Workflow(self.root)
        self.seq = 0

    def request(self, operation, payload, conditions=None, **extra):
        self.seq += 1
        request = {"protocol_version": 1, "request_id": f"test-{self.seq}", "operation": operation,
                   "context": {"project_root": str(self.root), "base_dir": str(self.root / "game-workflow")}, "payload": payload}
        if conditions is not None:
            request["preconditions"] = conditions
        request.update(extra)
        return request

    def condition(self, path):
        absolute = self.root / "game-workflow" / path
        return {"target": {"path": path}, "expected_revision": revision(absolute.read_bytes()) if absolute.exists() else None}

    def run_request(self, request, status="ok", api=None):
        response = (api or self.api).execute(request)
        (self.folder / f"response-{request['request_id']}.json").write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(status, response["status"], response)
        validate("Response", response)
        return response

    def read(self, target):
        return self.run_request(self.request("record.read", {"target": target}))["data"]

    def task_create(self, **metadata):
        data = {"title": "New task", "mode": "quick", "kind": "bug", "status": "active", "epic": None}
        data.update(metadata)
        return self.request("record.create", {"record_type": "task", "metadata": data, "body": "Keep this goal and next action.\n"}, [])

    def native_only_sources(self):
        path = self.root / "game-workflow/workspace.yaml"
        mapping = yaml_load(path.read_text(encoding="utf-8"))
        mapping["sources"] = [s for s in mapping["sources"] if s.get("format", "").startswith("native-")]
        self.run_request(self.request("workspace.configure", {"document": plain(mapping)}, [self.condition("workspace.yaml")]))

    def test_development_plan_roundtrip_and_registration(self):
        request = self.request("record.create", {"record_type": "development-plan",
            "metadata": {"title": "../Version: One"}, "body": "# Delivery stages\n"}, [])
        result = self.run_request(request)
        path = Path(result["data"]["path"])
        self.assertEqual(path.name, "version-one.md")
        self.assertEqual(path.parent.name, "plans")
        self.assertEqual(result["receipt"]["allocations"], [])
        self.assertTrue(result["data"]["source_registration_required"])
        self.assertEqual(self.run_request(request)["data"]["path"], str(path))
        changed = copy.deepcopy(request)
        changed["payload"]["body"] = "changed"
        self.run_request(changed, "conflict")
        mapping = plain(yaml_load((self.root / "game-workflow/workspace.yaml").read_text(encoding="utf-8")))
        mapping["sources"].append(result["data"]["source_proposal"])
        self.run_request(self.request("workspace.configure", {"document": mapping}, [self.condition("workspace.yaml")]))
        read = self.read({"path": str(path)})
        self.assertIn("Delivery stages", read["body"])
        self.assertNotIn("record.transition", read["capabilities"])
        listing = self.run_request(self.request("record.list", {}))["data"]["items"]
        self.assertTrue(any(item["path"] == str(path) and item["record_type"] == "development-plan" for item in listing))
        self.run_request(self.request("record.update", {"target": {"path": str(path)},
            "set_fields": {"title": "Renamed"}, "body": "Next stage", "reason": "Update stage"}, [self.condition("plans/version-one.md")]))
        self.assertEqual(self.read({"path": str(path)})["metadata"]["title"], "Renamed")
        self.run_request(self.request("record.transition", {"target": {"path": str(path)},
            "to": "closed", "reason": "No lifecycle"}, [self.condition("plans/version-one.md")]), "rejected")

    def test_development_plan_rejects_other_source_roles_and_owner(self):
        for name in ("spec", "notes"):
            relative = name + "/development.md"
            request = self.request("record.create", {"record_type": "development-plan",
                "path": relative, "metadata": {"title": "Version plan"}, "body": "Stages"},
                [self.condition(relative)])
            result = self.run_request(request, "rejected")
            self.assertEqual(result["errors"][0]["code"], "invalid_scope")
            self.assertFalse((self.root / "game-workflow" / relative).exists())
            self.assertFalse(any(write["status"] == "written" for write in result["writes"]))
            self.assertNotIn("receipt", result)
        for extra in ({"owner": {"id": "T-002"}}, {"metadata": {"owner": {"id": "T-002"}}}):
            payload = {"record_type": "development-plan", "path": "planning/owned.md", "body": "Stages"}
            payload.update(extra)
            self.run_request(self.request("record.create", payload, [self.condition("planning/owned.md")]), "rejected")
            self.assertFalse((self.root / "game-workflow/planning/owned.md").exists())

    def test_development_plan_explicit_unmapped_location_registration(self):
        relative = "planning/version.md"
        created = self.run_request(self.request("record.create", {"record_type": "development-plan",
            "path": relative, "body": "# Existing planning location"},
            [self.condition(relative)]))
        self.assertEqual(created["receipt"]["allocations"], [])
        self.assertEqual(created["data"]["source_proposal"]["role"], "development-plan")
        self.assertEqual(created["data"]["source_proposal"]["kind"], "file")
        mapping = plain(yaml_load((self.root / "game-workflow/workspace.yaml").read_text(encoding="utf-8")))
        mapping["sources"].append(created["data"]["source_proposal"])
        self.run_request(self.request("workspace.configure", {"document": mapping}, [self.condition("workspace.yaml")]))
        read = self.read({"path": relative})
        self.assertIn("Existing planning location", read["body"])
        listing = self.run_request(self.request("record.list", {}))["data"]["items"]
        self.assertTrue(any(item["path"] == created["data"]["path"] and
            item["record_type"] == "development-plan" for item in listing))
        self.assertNotIn("record.transition", read["capabilities"])

    def test_development_plan_missing_title_and_scope(self):
        for metadata in ({}, {"title": "..."}, {"title": "Stage", "status": "active"}, {"title": "Stage", "id": "T-999"}):
            self.run_request(self.request("record.create", {"record_type": "development-plan",
                "metadata": metadata, "body": "Stage"}, []), "rejected")
        result = self.run_request(self.request("record.create", {"record_type": "development-plan",
            "metadata": {"title": "CON"}, "body": "Stage"}, []))
        self.assertEqual(Path(result["data"]["path"]).name, "work-con.md")
        self.run_request(self.request("record.create", {"record_type": "development-plan",
            "path": "../outside.md", "body": "Stage"}, []), "rejected")
        for kind in ("design", "plan", "history", "attachment"):
            self.run_request(self.request("record.create", {"record_type": kind,
                "path": "plans/invalid.md", "body": "Stage"}, []), "rejected")

    def test_handoff_collision_replay_and_sources(self):
        payload = {"record_type": "handoff", "metadata": {"title": "Resume",
            "snapshot_scope": "Current delivery", "source_refs": [{"id": "T-002"}]}, "body": "# Snapshot"}
        with patch("workflow_io.now", return_value="2026-10-12T12:34:56Z"):
            request = self.request("record.create", payload, [])
            first = self.run_request(request)
            original = Path(first["data"]["path"]).read_bytes()
            second = self.run_request(self.request("record.create", payload, []))
            self.assertNotEqual(first["data"]["path"], second["data"]["path"])
            self.assertEqual(Path(first["data"]["path"]).read_bytes(), original)
            self.assertEqual(self.run_request(request)["data"]["path"], first["data"]["path"])
        self.assertEqual(self.read({"path": first["data"]["path"]})["metadata"]["snapshot_time"],
                         "2026-10-12T12:34:56Z")
        self.assertIn("2026-10-12T12:34:56Z", original.decode())
        for metadata in ({}, {"snapshot_scope": "Current", "source_refs": [{"path": "missing.md"}]}):
            self.run_request(self.request("record.create", {"record_type": "handoff",
                "metadata": metadata, "body": "Snapshot"}, []), "rejected")
        source = self.root / "game-workflow/notes/input.md"
        source.parent.mkdir(exist_ok=True)
        source.write_text("Original", encoding="utf-8")
        payload["metadata"]["source_refs"] = [{"path": "notes/input.md"}]
        original_check = self.api.check_read_snapshot
        def change_source():
            source.write_text("Changed", encoding="utf-8")
            original_check()
        with patch.object(self.api, "check_read_snapshot", side_effect=change_source):
            self.run_request(self.request("record.create", payload, []), "conflict")

    def test_handoff_template_roundtrip_and_later_work_stay_separate(self):
        # Fill the writing guide as a caller would. The native tool owns time and
        # source validation, while the author owns the checks and decision paths.
        import re
        template = (BUNDLE / "templates/handoff.md.tpl").read_text(encoding="utf-8")
        fields = {
            "handoff_title": "Resume map validation",
            "snapshot_time_or_reference_to_stamped_UTC_metadata": "See snapshot_time (UTC).",
            "recipient_goal_scope_and_actual_baseline": "Map replay, build B.",
            "original_work_and_first_observable_check": "Check T-002 and job 42 for build B.",
            "what_to_reuse_wait_for_or_recheck_based_on_the_result": "Reuse a matching pass. Wait if running.",
            "project_checkout_candidate_and_precise_original_refs": "Map checkout, T-002, notes/job.md.",
            "job_owner_input_and_where_to_check_completion_or_recovery": "QA job 42 uses B. Read notes/job.md.",
            "uncommitted_work_and_unrelated_changes_to_preserve": "Leave the separate level edit intact.",
            "applicable_evidence_its_limits_and_outstanding_acceptance": "Replay cannot establish device timing.",
            "discarded_approach_observation_and_when_to_reconsider": "The preview used a smaller window.",
            "next_action_authorized_scope_and_conditions_to_pause": "Check the device. No release requested.",
            "open_question_or_unverified_assumption_and_how_to_resolve_it": "Verify the capture dimensions.",
            "where_to_write_results_back": "Record the result on T-002.",
        }
        body = re.sub(r"\{\{(\w+)\}\}", lambda m: fields.pop(m[1]), template)
        self.assertFalse(fields)
        self.assertNotIn("{{", body)
        source = self.root / "game-workflow/notes/job.md"
        source.parent.mkdir(exist_ok=True)
        source.write_text("Job 42 running", encoding="utf-8")
        before = self.read({"id": "T-002"})
        payload = {"record_type": "handoff", "metadata": {
            "title": "Map", "snapshot_scope": "Build B",
            "source_refs": [{"id": "T-002"}, {"path": "notes/job.md"}]}, "body": body}
        result = self.run_request(self.request("record.create", payload, []))
        path = Path(result["data"]["path"])
        original = path.read_bytes()
        saved = self.read({"path": str(path)})
        self.assertEqual(saved["body"], body)
        self.assertNotIn("id", saved["metadata"])
        refs = saved["metadata"]["source_refs"]
        self.assertEqual(refs[0], {"id": "T-002"})
        self.assertEqual((path.parent / refs[1]["path"]).resolve(), source.resolve())
        source.write_text("Job 42 finished on build B", encoding="utf-8")
        self.assertIn("finished", self.read({"path": "notes/job.md"})["body"])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.read({"id": "T-002"})["body"], before["body"])

    def test_handoff_prepared_recovery_preserves_changed_source(self):
        source = self.root / "game-workflow/notes/recovery-source.md"
        source.parent.mkdir(exist_ok=True)
        source.write_text("Original source", encoding="utf-8")
        request = self.request("record.create", {"record_type": "handoff", "metadata": {
            "snapshot_scope": "Recovery", "source_refs": [{"path": "notes/recovery-source.md"}]},
            "body": "Saved scope"}, [])
        def interrupt(stage, value):
            if stage == "prepared":
                raise RuntimeError("simulated process exit")
        with self.assertRaisesRegex(RuntimeError, "simulated"):
            Workflow(self.root, fault=interrupt).execute(request)
        store = Store(self.root, lambda p: Path(p))
        prepared = store.load(request["request_id"])
        path = Path(prepared["data"]["path"])
        self.assertFalse(path.exists())
        source.write_text("External change", encoding="utf-8")
        result = self.run_request(request, "conflict")
        self.assertFalse(path.exists())
        self.assertEqual(result["data"]["path"], str(path))

    def test_handoff_preserves_user_language_and_stamps_metadata_only(self):
        for title,body in (("交接", "# 当前交接\n\n快照时间以文首 snapshot_time 为准，时区 UTC。\n"),
                           ("Handoff", "# Current handoff\n\nThe header snapshot_time is authoritative, in UTC.\n"),
                           ("Relevo", "# Relevo actual\n\nLa hora es snapshot_time en la cabecera, zona UTC.\n")):
            with self.subTest(title=title), patch("workflow_io.now",return_value="2026-10-12T12:34:56Z"):
                request=self.request("record.create", {"record_type":"handoff","metadata":{
                    "title":title,"snapshot_scope":"Current delivery","source_refs":[{"id":"T-002"}],
                    "snapshot_time":"1900-01-01T00:00:00Z"},"body":body}, [])
                created=self.run_request(request)
                path=Path(created["data"]["path"])
                original=path.read_bytes()
                read=self.read({"path":str(path)})
                self.assertEqual(read["body"],body)
                self.assertEqual(read["metadata"]["title"],title)
                self.assertEqual(read["metadata"]["snapshot_time"],"2026-10-12T12:34:56Z")
                self.assertEqual(created["data"]["snapshot_time"],"2026-10-12T12:34:56Z")
                self.assertNotIn("Snapshot time (UTC):",read["body"])
                replay=self.run_request(request)
                self.assertTrue(replay["replayed"])
                self.assertEqual(path.read_bytes(),original)

    def test_handoff_rejects_unsettled_referenced_work_only(self):
        pending = self.request("record.update", {"target": {"id": "T-002"},
            "set_fields": {"title": "Changed title"}, "reason": "Pending source write"},
            [self.condition("tasks/T-002-feedback.md")])
        def stop(stage, value):
            if stage == "prepared":
                raise OSError("Pause source write")
        self.run_request(pending, "indeterminate", Workflow(self.root, fault=stop))
        payload = {"record_type": "handoff", "metadata": {"snapshot_scope": "Current",
            "source_refs": [{"id": "T-002"}]}, "body": "Source not settled"}
        response = self.run_request(self.request("record.create", payload, []), "conflict")
        self.assertEqual(response["errors"][0]["code"], "operation_pending")
        self.assertFalse((self.root / "game-workflow/handoffs").exists())
        payload["metadata"]["source_refs"] = [{"id": "T-001"}]
        self.run_request(self.request("record.create", payload, []))

    @unittest.skipUnless(os.name == "nt", "Windows long handoff path")
    def test_windows_long_handoff_collision_and_replay(self):
        root = self.folder / "long-handoff-project"
        while len(str(root / "game-workflow/handoffs/2026-10-12-resume-123456.md")) <= 290:
            root /= "segment-0123456789"
        shutil.copytree(FIXTURE, filesystem_path(root))
        api = Workflow(root)
        context = {"project_root": str(root), "base_dir": str(root / "game-workflow")}
        payload = {"record_type": "handoff", "metadata": {"title": "Resume",
            "snapshot_scope": "Current delivery", "source_refs": [{"id": "T-002"}]}, "body": "# Snapshot"}
        with patch("workflow_io.now", return_value="2026-10-12T12:34:56Z"):
            request = self.request("record.create", payload, [], context=context)
            first = self.run_request(request, api=api)
            first_path = Path(first["data"]["path"])
            original = filesystem_path(first_path).read_bytes()
            second = self.run_request(self.request("record.create", payload, [], context=context), api=api)
            second_path = Path(second["data"]["path"])
            self.assertGreater(len(str(first_path)), 260)
            self.assertNotEqual(first_path, second_path)
            self.assertEqual(second_path.name, "2026-10-12-resume-123456-2.md")
            self.assertEqual(filesystem_path(first_path).read_bytes(), original)
            self.assertTrue(filesystem_path(second_path).is_file())
            replay = self.run_request(request, api=api)
            self.assertTrue(replay["replayed"])
            self.assertEqual(replay["data"]["path"], str(first_path))
            self.assertEqual(filesystem_path(first_path).read_bytes(), original)

    @unittest.skipUnless(os.name == "nt", "Windows long receipt path")
    def test_windows_long_receipt_roundtrip(self):
        root = self.folder / "long-project"
        while len(str(root / ".game-workflow-io/operations" / ("x" * 64 + ".json"))) < 290:
            root /= "segment-0123456789"
        shutil.copytree(FIXTURE, root)
        api = Workflow(root)
        context = {"project_root": str(root), "base_dir": str(root / "game-workflow")}
        request = self.task_create()
        request["context"] = context
        first = self.run_request(request, api=api)
        self.assertEqual(first["receipt"]["phase"], "settled")
        replay = self.run_request(request, api=api)
        self.assertTrue(replay["replayed"])
        identity = first["receipt"]["allocations"][0]["ref"]["id"]
        read = self.request("record.read", {"target": {"id": identity}}, context=context)
        self.assertEqual(self.run_request(read, api=api)["data"]["metadata"]["id"], identity)
        receipts = list((root / ".game-workflow-io/operations").glob("*.json"))
        self.assertEqual(len(receipts), 1)
        self.assertGreater(len(str(receipts[0])), 260)

    def test_read_inspect_raw_and_no_read_side_effects(self):
        self.run_request(self.request("workspace.inspect", {}))
        task = self.read({"id": "T-002"})
        self.assertEqual(task["metadata"]["id"], "T-002")
        self.assertEqual(Path(task["reference_base"]), self.root / "game-workflow/tasks")
        legacy = self.read({"path": "../legacy/.trellis/tasks/04-21-old/task.json"})
        self.assertEqual(legacy["interpretation"], "raw")
        self.assertEqual(legacy["capabilities"], ["record.read"])
        self.assertFalse((self.root / ".game-workflow-io").exists())

    def test_create_replay_and_request_id_conflict(self):
        request = self.task_create()
        first = self.run_request(request)
        second = self.run_request(request)
        self.assertTrue(second["replayed"])
        self.assertEqual(first["receipt"]["allocations"], second["receipt"]["allocations"])
        self.assertEqual(len(list((self.root / "game-workflow/tasks").rglob("*.md"))), 3)
        self.assertEqual(Path(first["data"]["path"]), self.root / "game-workflow/tasks/T-003-new-task/task.md")
        request["payload"]["metadata"]["title"] = "Different work"
        conflict = self.run_request(request, "conflict")
        self.assertEqual(conflict["errors"][0]["code"], "request_id_conflict")
        self.assertNotIn("receipt", conflict)

    def test_stale_source_and_null_does_not_skip(self):
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        condition = self.condition("tasks/T-002-feedback.md")
        path.write_bytes(path.read_bytes() + b"\nExternal edit\n")
        actual = path.read_bytes()
        req = self.request("record.update", {"target": {"id": "T-002"}, "set_fields": {"title": "Changed"}, "reason": "Rename"}, [condition])
        self.run_request(req, "conflict")
        self.assertEqual(path.read_bytes(), actual)
        req["request_id"] = "null-precondition"; req["preconditions"][0]["expected_revision"] = None
        self.run_request(req, "conflict")
        self.assertEqual(path.read_bytes(), actual)

    def test_update_preserves_bom_crlf_comments_and_body(self):
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        text = path.read_text(encoding="utf-8").replace('title:', '# Important original comment\ntitle:', 1)
        path.write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))
        before_body = self.read({"id": "T-002"})["body"]
        req = self.request("record.update", {"target": {"id": "T-002"}, "set_fields": {"title": "中文：带引号 ' 与 #"}, "reason": "Rename"}, [self.condition("tasks/T-002-feedback.md")])
        self.run_request(req)
        data = path.read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"# Important original comment\r\n", data)
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        self.assertEqual(before_body, self.read({"id": "T-002"})["body"])

    def test_lifecycle_owner_and_transition_reason(self):
        bad = self.request("record.update", {"target": {"id": "T-002"}, "set_fields": {"status": "closed"}, "reason": "Bypass"}, [self.condition("tasks/T-002-feedback.md")])
        self.run_request(bad, "rejected")
        req = self.request("record.transition", {"target": {"id": "T-002"}, "to": "closed", "reason": "Fixture-only caller judgment; not real game acceptance."}, [self.condition("tasks/T-002-feedback.md")])
        self.run_request(req)
        task = self.read({"id": "T-002"})
        self.assertEqual(task["metadata"]["status"], "closed")
        self.assertIn("Fixture-only caller judgment", task["body"])
        self.assertEqual(self.read({"id": "E-001"})["metadata"]["status"], "active")

    def test_raw_write_rejected_and_preserved(self):
        path = self.root / "legacy/.trellis/tasks/04-21-old/task.json"
        before = path.read_bytes()
        req = self.request("record.update", {"target": {"path": str(path)}, "set_fields": {"status": "closed"}, "reason": "No adapter"}, [{"target": {"path": str(path)}, "expected_revision": revision(before)}])
        result = self.run_request(req, "rejected")
        self.assertEqual(result["errors"][0]["code"], "unsupported_write")
        self.assertTrue(all(w["status"] == "not_attempted" for w in result["writes"]))
        self.assertEqual(before, path.read_bytes())

    def test_scope_and_reserved_paths(self):
        req = self.task_create()
        req["context"]["project_root"] = str(self.folder)
        self.run_request(req, "rejected")
        req = self.request("record.read", {"target": {"path": "../../outside.txt"}})
        self.run_request(req, "rejected")
        req = self.request("record.read", {"target": {"path": "../.git/config"}})
        self.run_request(req, "rejected")

    def test_list_cursor_staleness_and_no_false_complete(self):
        query = self.request("record.list", {"types": ["task"], "limit": 1})
        first = self.run_request(query)["data"]
        self.assertFalse(first["complete"])
        self.assertIsNotNone(first["next_cursor"])
        self.run_request(self.task_create())
        query["request_id"] = "next-page"; query["payload"]["cursor"] = first["next_cursor"]
        response = self.run_request(query, "conflict")
        self.assertEqual(response["errors"][0]["code"], "stale_cursor")

    def extraction(self):
        return self.request("record.extract", {"target": {"id": "EV-001"}, "destination": "evidence/EV-001.md"},
                            [self.condition("tasks/T-001-copy.md"), self.condition("evidence/EV-001.md")])

    def test_extract_preserves_identity_and_rebases_refs(self):
        req = self.extraction()
        req["payload"]["destination"] = "evidence/extracted/EV-001.md"
        req["preconditions"][1] = self.condition("evidence/extracted/EV-001.md")
        self.run_request(req)
        record = self.read({"id": "EV-001"})
        self.assertEqual(Path(record["path"]), self.root / "game-workflow/evidence/extracted/EV-001.md")
        self.assertIn("workflow:forward EV-001", self.read({"id": "T-001"})["body"])
        resolved = self.run_request(self.request("record.resolve", {"target": {"path": "tasks/T-001-copy.md", "fragment": "EV-001"}}))["data"]
        self.assertEqual(resolved["ref"], {"id": "EV-001"})
        proof = record["metadata"]["subjects"][0]["ref"]["path"]
        self.assertEqual(proof, "../../../fixtures/copy.json")
        self.assertTrue((Path(record["reference_base"]) / proof).is_file())

    def test_extract_missing_actual_source_condition(self):
        req = self.extraction()
        req["preconditions"][0] = self.condition("tasks/T-002-feedback.md")
        self.run_request(req, "rejected")
        self.assertFalse((self.root / "game-workflow/evidence/EV-001.md").exists())

    def test_material_language_is_preserved_by_native_io(self):
        for title, body in (("暂停检查", "## 当前续接\n继续核验暂停后的计时。\n"),
                            ("Pause check", "## Current continuation\nCheck time after resuming.\n"),
                            ("Comprobación de pausa", "## Próximo paso\nComprobar el tiempo después de reanudar.\n")):
            with self.subTest(title=title):
                request = self.task_create(title=title)
                request["payload"]["body"] = body
                created = self.run_request(request)["data"]["ref"]
                read = self.read(created)
                self.assertEqual(read["metadata"]["title"], title)
                self.assertEqual(read["body"], body)
                self.assertEqual(read["metadata"]["status"], "active")
                self.assertEqual(read["metadata"]["mode"], "quick")

    def test_extraction_provenance_does_not_force_document_language(self):
        original_body = self.read({"id": "EV-001"})["body"]
        self.run_request(self.extraction())
        body = self.read({"id": "EV-001"})["body"]
        self.assertTrue(body.startswith(original_body))
        self.assertIn('"unrebased_relative_reference_base": "../tasks/"', body)
        self.assertNotIn("未另行声明基准", body)

    def test_legacy_partial_extraction_recovers_without_rewriting_target(self):
        request = self.extraction()
        def stop(stage, value):
            if stage == "after_write:0":
                raise OSError("Pause after the legacy extraction target was saved")
        def legacy_note(base, *, legacy=False):
            return extraction_origin_note(base, legacy=True)
        with patch("workflow_io.extraction_origin_note", legacy_note):
            self.run_request(request, "partial", Workflow(self.root, fault=stop))
        destination = self.root / "game-workflow/evidence/EV-001.md"
        legacy_bytes = destination.read_bytes()
        source = self.root / "game-workflow/tasks/T-001-copy.md"
        source.write_bytes(source.read_bytes() + b"\nUser-added context after interruption.\n")
        settled = self.run_request(request, "partial")
        self.assertEqual(settled["receipt"]["phase"], "settled")
        repair = self.request("record.extract", {"target": {"path": "tasks/T-001-copy.md", "fragment": "EV-001"},
                              "destination": "evidence/EV-001.md", "recovery_of": request["request_id"]},
                              [self.condition("tasks/T-001-copy.md"), self.condition("evidence/EV-001.md")])
        self.run_request(repair)
        self.assertEqual(destination.read_bytes(), legacy_bytes)
        self.assertIn(b"User-added context after interruption.", source.read_bytes())
        self.assertEqual(Path(self.read({"id": "EV-001"})["path"]), destination)

    def test_crash_after_replace_then_query_and_resume(self):
        req = self.extraction()
        code = """import json,os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from workflow_io import Workflow
def crash(stage,value):
 if stage=='after_replace:0': os._exit(73)
Workflow(sys.argv[2],fault=crash).execute(json.loads(Path(sys.argv[3]).read_text(encoding='utf-8')))
"""
        request_path = self.folder / "crash.request.json"
        request_path.write_text(json.dumps(req), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-c", code, str(CLI.parent), str(self.root), str(request_path)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 73, proc.stderr)
        status = self.run_request(self.request("operation.status", {"request_id": req["request_id"]}))
        self.assertEqual(status["receipt"]["outcome"], "partial")
        self.assertEqual(status["writes"][0]["status"], "unchanged")
        self.assertIn("does not prove", status["writes"][0]["note"])
        self.assertEqual(status["writes"][1]["status"], "not_attempted")
        self.run_request(req)
        self.assertIn("workflow:forward EV-001", self.read({"id": "T-001"})["body"])

    def test_create_crash_reserves_id_across_restart(self):
        req = self.task_create()
        def fault(stage, value):
            if stage == "prepared":
                raise OSError("Simulated unavailable writer")
        interrupted = self.run_request(req, "indeterminate", Workflow(self.root, fault=fault))
        allocated = interrupted["receipt"]["allocations"][0]["ref"]["id"]
        recovered = self.run_request(req, api=Workflow(self.root))
        self.assertEqual(recovered["receipt"]["allocations"][0]["ref"]["id"], allocated)
        self.assertEqual(self.read({"id": allocated})["metadata"]["title"], "New task")

    def test_concurrent_process_creation_and_same_request(self):
        request_paths = []
        for index in range(6):
            req = self.task_create(title=f"Concurrent {index}")
            path = self.folder / f"request-{index}.json"
            path.write_text(json.dumps(req), encoding="utf-8")
            request_paths.append(path)
        def launch(path):
            return subprocess.Popen([sys.executable, str(CLI), "--project-root", str(self.root), "--request", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        processes = [launch(path) for path in request_paths]
        results = []
        for process in processes:
            output, error = process.communicate(timeout=30)
            self.assertEqual(process.returncode, 0, output + error)
            results.append(json_load(output))
        ids = [r["receipt"]["allocations"][0]["ref"]["id"] for r in results]
        self.assertEqual(len(set(ids)), 6)
        duplicate = [launch(request_paths[0]) for _ in range(3)]
        for process in duplicate:
            output, error = process.communicate(timeout=30)
            self.assertEqual(process.returncode, 0, output + error)
            self.assertTrue(json_load(output)["replayed"])

    def decision_request(self, actor=None, target=True):
        event = {"event_id": "e2", "decided_at": None, "recorded_at": "2026-09-22T00:00:00Z",
                 "actor": actor or {"kind": "agent", "id": "local-cli"}, "action": "withdraw",
                 "subjects": copy.deepcopy(self.read({"id": "D-001"})["metadata"]["events"][0]["subjects"][-1:]),
                 "scope": "Only battle-b", "conclusion": "Fixture-only B withdrawal", "replaces": [{"id": "D-001", "fragment": "e1"}]}
        payload = {"event": event, "target": {"id": "D-001"}} if target else {"event": event, "title": "New decision"}
        req = self.request("decision.record", payload, [self.condition("decisions/D-001-flash.json.md")])
        path = Path(self.read({"id": "D-001"})["path"])
        req["context"]["base_dir"] = str(path.parent)
        req["preconditions"] = [{"target": {"path": str(path)}, "expected_revision": revision(path.read_bytes())}] if target else []
        return req

    def test_decision_actor_binding_append_only_and_partial_scope(self):
        request = self.decision_request({"kind": "user", "id": "fixture-user"})
        self.run_request(request, "rejected")
        trusted = Workflow(self.root, decision_authorizer=lambda event, req: event["actor"] == {"kind": "user", "id": "fixture-user"})
        result = self.run_request(request, api=trusted)
        data = self.read({"id": "D-001"})
        self.assertEqual(len(data["metadata"]["events"]), 2)
        self.assertNotEqual(data["metadata"]["events"][1]["recorded_at"], "2026-09-22T00:00:00Z")
        path = Path(data["path"])
        overwrite = self.request("record.update", {"target": {"id": "D-001"}, "set_fields": {"events": []}, "reason": "Erase"}, [{"target": {"path": str(path)}, "expected_revision": revision(path.read_bytes())}])
        self.run_request(overwrite, "rejected")
        self.assertEqual(len(self.read({"id": "D-001"})["metadata"]["events"]), 2)

    def test_decision_bad_event_and_unknown_scope(self):
        request = self.decision_request()
        request["payload"]["event"]["replaces"][0]["fragment"] = "missing"
        self.run_request(request, "rejected")
        request = self.decision_request()
        request["payload"]["event"]["subjects"][0].pop("use")
        self.run_request(request, "rejected")

    def test_asset_clear_keeps_candidate_decision_and_engine(self):
        engine = (self.root / "game/consumers.json").read_bytes()
        decision = Path(self.read({"id": "D-001"})["path"]).read_bytes()
        req = self.request("asset.select", {"ledger": {"path": "assets/ledger.yaml"}, "asset_id": "A-001", "action": "clear", "use_id": "use-b", "reason": "Clear only B"}, [self.condition("assets/ledger.yaml")])
        self.run_request(req)
        asset = self.read({"id": "A-001"})["metadata"]
        self.assertEqual([u["use_id"] for u in asset["selected_uses"]], ["use-a"])
        self.assertEqual(len(asset["candidates"]), 1)
        self.assertEqual((self.root / "game/consumers.json").read_bytes(), engine)
        self.assertEqual(Path(self.read({"id": "D-001"})["path"]).read_bytes(), decision)

    def test_asset_set_checks_member_bytes_not_only_manifest(self):
        asset = self.read({"id": "A-001"})["metadata"]
        req = self.request("asset.select", {"ledger": {"path": "assets/ledger.yaml"}, "asset_id": "A-001", "action": "set", "use": asset["selected_uses"][0], "reason": "Select A"}, [self.condition("assets/ledger.yaml")])
        self.run_request(req)
        media = self.root / "assets/flash/flash.json"
        media.write_bytes(media.read_bytes() + b" ")
        req["request_id"] = "new-media-check"; req["preconditions"] = [self.condition("assets/ledger.yaml")]
        response = self.run_request(req, "conflict")
        self.assertEqual(response["errors"][0]["code"], "version_mismatch")

    def test_asset_create_update_ownership(self):
        req = self.request("asset.upsert", {"ledger": {"path": "assets/ledger.yaml"}, "mode": "create", "asset": {"title": "Unproduced asset", "purpose": "Future actual tracked output", "candidates": [], "selected_uses": []}, "reason": "Register"}, [self.condition("assets/ledger.yaml")])
        made = self.run_request(req)
        rid = made["data"]["ref"]["id"]
        metadata = self.read({"id": rid})["metadata"]
        metadata["title"] = "Renamed"
        req = self.request("asset.upsert", {"ledger": {"path": "assets/ledger.yaml"}, "mode": "update", "asset": metadata, "reason": "Rename"}, [self.condition("assets/ledger.yaml")])
        self.run_request(req)
        self.assertEqual(self.read({"id": rid})["metadata"]["title"], "Renamed")

    def test_evidence_and_container_cannot_rewrite_facts(self):
        record = self.read({"id": "EV-001"})
        task = self.read({"id": "T-001"})
        body = task["body"].replace("result: passed", "result: failed")
        self.assertNotEqual(body, task["body"])
        req = self.request("record.update", {"target": {"id": "T-001"}, "body": body, "reason": "Rewrite evidence"}, [self.condition("tasks/T-001-copy.md")])
        self.run_request(req, "rejected")
        self.assertEqual(self.read({"id": "EV-001"})["metadata"]["result"], "passed")

    def test_derived_views_do_not_close_epic_or_claim_adoption(self):
        result = self.run_request(self.request("view.build", {"view": "assets"}, []))
        self.assertNotIn("receipt", result)
        self.assertEqual(result["data"]["entries"][0]["runtime_adoption"], "unknown")
        req = self.request("view.build", {"view": "progress", "output_path": "views/progress.json"}, [self.condition("views/progress.json")])
        self.run_request(req)
        data = json_load((self.root / "game-workflow/views/progress.json").read_text(encoding="utf-8"))
        self.assertNotIn("completion_percent", data)
        self.assertEqual(self.read({"id": "E-001"})["metadata"]["status"], "active")

    def test_view_snapshot_retained_and_current_view_refreshed(self):
        frozen = "views/snapshots/2026-10-12-slice-progress.json"
        request = self.request("view.build", {"view": "progress", "output_path": frozen}, [self.condition(frozen)])
        self.run_request(request)
        original = (self.root / "game-workflow" / frozen).read_bytes()
        self.run_request(self.request("record.transition", {"target": {"id": "T-002"},
            "to": "closed", "reason": "Fixture result changed"}, [self.condition("tasks/T-002-feedback.md")]))
        self.run_request(self.request("view.build", {"view": "progress", "output_path": frozen},
            [self.condition(frozen)]), "conflict")
        self.assertEqual((self.root / "game-workflow" / frozen).read_bytes(), original)
        self.run_request(request)
        self.assertEqual((self.root / "game-workflow" / frozen).read_bytes(), original)
        next_snapshot = "views/snapshots/2026-10-12-slice-progress-2.json"
        self.run_request(self.request("view.build", {"view": "progress", "output_path": next_snapshot},
            [self.condition(next_snapshot)]))
        self.assertNotEqual((self.root / "game-workflow" / next_snapshot).read_bytes(), original)
        current = "views/progress.json"
        self.run_request(self.request("view.build", {"view": "progress", "output_path": current}, [self.condition(current)]))
        self.run_request(self.request("view.build", {"view": "progress", "output_path": current}, [self.condition(current)]))

    def test_frozen_view_recovers_after_write_and_preserves_external_change(self):
        for number, (stage, external) in enumerate((("after_replace:0", False), ("after_write:0", False), ("after_write:0", True))):
            with self.subTest(stage=stage, external=external):
                name = f"views/snapshots/fault-{number}.json"
                request = self.request("view.build", {"view": "progress", "output_path": name}, [self.condition(name)])
                def crash(current_stage, value):
                    if current_stage == stage:
                        raise RuntimeError("Simulated process exit after snapshot write")
                with self.assertRaisesRegex(RuntimeError, "Simulated"):
                    Workflow(self.root, fault=crash).execute(request)
                path = self.root / "game-workflow" / name
                expected = path.read_bytes()
                if external:
                    expected = b'{"external":true}\n'
                    path.write_bytes(expected)
                result = self.run_request(request, "conflict" if external else "ok")
                self.assertEqual(path.read_bytes(), expected)
                self.assertEqual(result["receipt"]["phase"], "settled")
                if not external:
                    self.assertEqual(result["writes"][0]["status"], "written" if stage == "after_write:0" else "unchanged")

    def test_workspace_configure_and_attachment(self):
        path = self.root / "game-workflow/workspace.yaml"
        mapping = yaml_load(path.read_text(encoding="utf-8"))
        mapping["project"]["name"] = "New display name"
        req = self.request("workspace.configure", {"document": plain(mapping)}, [self.condition("workspace.yaml")])
        self.run_request(req)
        req = self.request("record.create", {"record_type": "design", "owner": {"id": "T-002"}, "body": "# Design\nOriginal work: T-002\n"}, [])
        self.run_request(req)
        self.assertTrue((self.root / "game-workflow/tasks/T-002/design.md").is_file())
        self.assertEqual(self.read({"id": "T-002"})["metadata"]["status"], "active")

    def test_attachment_creation_does_not_hide_missing_primary_metadata(self):
        for kind in ("design", "plan", "history"):
            with self.subTest(kind=kind):
                path = f"tasks/T-002/T-900-{kind}.md"
                req = self.request("record.create", {"record_type": kind, "owner": {"id": "T-002"},
                                   "path": path, "body": "# Stage attachment\n"}, [self.condition(path)])
                result = self.run_request(req, "rejected")
                self.assertEqual(result["errors"][0]["code"], "invalid_record")
                self.assertFalse((self.root / "game-workflow" / path).exists())
                self.assertNotIn("receipt", result)
        listing = self.run_request(self.request("record.list", {"limit": 100}))
        self.assertFalse(any(x["code"] == "invalid_record" for x in listing["data"]["diagnostics"]))
        created = self.run_request(self.task_create())
        self.assertEqual(created["data"]["ref"]["id"], "T-003")

    def test_stage_attachment_roundtrip_and_later_allocation(self):
        for kind in ("design", "plan", "history"):
            path = f"tasks/T-002/m0/{kind}.md"
            body = f"# M0 {kind}\nOriginal work remains T-002.\n"
            req = self.request("record.create", {"record_type": kind, "owner": {"id": "T-002"},
                               "path": path, "body": body}, [self.condition(path)])
            self.run_request(req)
            first = self.read({"path": path})
            self.assertEqual(first["body"], body)
            self.assertIsNone(first["metadata"])
            req = self.request("record.update", {"target": {"path": path}, "body": body + "Updated.\n",
                               "reason": "Update only the stage attachment."}, [self.condition(path)])
            self.run_request(req)
            self.assertEqual(self.read({"path": path})["body"], body + "Updated.\n")
        listing = self.run_request(self.request("record.list", {"limit": 100}))
        self.assertFalse(any(x["code"] == "invalid_record" for x in listing["data"]["diagnostics"]))
        self.assertEqual(self.read({"id": "T-002"})["metadata"]["status"], "active")
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")

    def test_new_task_and_default_attachments_share_directory(self):
        created = self.run_request(self.task_create(title="本轮 / 新角色: 主视图?"))
        path = Path(created["data"]["path"])
        folder = self.root / "game-workflow/tasks/T-003-本轮-新角色-主视图"
        self.assertEqual(path, folder / "task.md")
        self.assertEqual(list(folder.iterdir()), [path])  # Simple work does not create empty materials.
        task = self.read({"id": "T-003"})
        self.assertEqual(Path(task["reference_base"]), folder)
        for kind in ("design", "plan", "history"):
            result = self.run_request(self.request("record.create", {
                "record_type": kind, "owner": {"id": "T-003"}, "body": f"# {kind}\n"}, []))
            self.assertEqual(Path(result["data"]["path"]), folder / f"{kind}.md")
            self.assertEqual(self.read(result["data"]["ref"])["body"], f"# {kind}\n")
        update = self.request("record.update", {"target": {"id": "T-003"},
            "set_fields": {"title": "Renamed work"}, "reason": "Clarify the title."},
            [{"target": {"id": "T-003"}, "expected_revision": task["revision"]}])
        self.run_request(update)
        self.assertEqual(Path(self.read({"id": "T-003"})["path"]), path)
        self.assertFalse((folder / "T-003").exists())

    def test_explicit_task_path_retains_its_directory(self):
        request = self.task_create()
        request["payload"]["path"] = "tasks/custom/custom-task.md"
        request["preconditions"] = [self.condition("tasks/custom/custom-task.md")]
        created = self.run_request(request)
        self.assertEqual(Path(created["data"]["path"]), self.root / "game-workflow/tasks/custom/custom-task.md")
        attachment = self.run_request(self.request("record.create", {
            "record_type": "plan", "owner": {"id": "T-003"}, "body": "# Existing custom layout\n"}, []))
        self.assertEqual(Path(attachment["data"]["path"]), self.root / "game-workflow/tasks/custom/plan.md")
        self.assertEqual(self.read({"id": "T-002"})["metadata"]["status"], "active")

    def test_explicit_root_task_filename_retains_flat_attachment_layout(self):
        request = self.task_create()
        request["payload"]["path"] = "tasks/task.md"
        request["preconditions"] = [self.condition("tasks/task.md")]
        self.run_request(request)
        result = self.run_request(self.request("record.create", {"record_type": "design",
            "owner": {"id": "T-003"}, "body": "# Flat custom task\n"}, []))
        self.assertEqual(Path(result["data"]["path"]), self.root / "game-workflow/tasks/T-003/design.md")
        path = "tasks/T-003/SOURCE.md"
        result = self.run_request(self.request("record.create", {"record_type": "attachment",
            "owner": {"id": "T-003"}, "path": path, "body": "# Flat source\n"}, [self.condition(path)]))
        self.assertEqual(self.read(result["data"]["ref"])["body"], "# Flat source\n")

    def test_source_explanations_do_not_block_unrelated_id_allocations(self):
        self.native_only_sources()
        folder = self.root / "game-workflow/tasks/T-002/raw"
        folder.mkdir(parents=True)
        for name in ("SOURCE.md", "SOURCE_r2.md", "FILES.md", "m0-design.md"):
            text = f"# {name}\nProducer source and file references.\n"
            (folder / name).write_text(text, encoding="utf-8")
            record = self.read({"path": f"tasks/T-002/raw/{name}"})
            self.assertEqual(record["body"], text)
            self.assertNotIn("id", record["ref"])
            self.assertNotIn("record.transition", record["capabilities"])
        listing = self.run_request(self.request("record.list", {"types": ["task"], "limit": 100}))
        self.assertTrue(listing["data"]["complete"])
        self.assertEqual(listing["data"]["diagnostics"], [])
        self.assertEqual({r["metadata"]["id"] for r in listing["data"]["items"]}, {"T-001", "T-002"})
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")
        epic = self.run_request(self.request("record.create", {"record_type": "epic",
            "metadata": {"title": "Another delivery group", "status": "active"}, "body": "# Shared result\n"}, []))
        self.assertEqual(epic["data"]["ref"]["id"], "E-002")
        prior = self.read({"id": "EV-001"})
        evidence = copy.deepcopy(prior["metadata"])
        evidence.pop("id")
        created = self.run_request(self.request("record.create", {"record_type": "evidence",
            "metadata": evidence, "body": "Same fixture observation, independently recorded.\n"}, [],
            context={"project_root": str(self.root), "base_dir": prior["reference_base"]}))
        self.assertEqual(created["data"]["ref"]["id"], "EV-003")  # Existing embedded EV-002 remains reserved.

    def test_generic_attachment_creation_roundtrip_and_owner_scope(self):
        task = self.run_request(self.task_create())
        relative = Path(task["data"]["path"]).parent.relative_to(self.root / "game-workflow")
        for owner, path in (("T-002", "tasks/T-002/raw/SOURCE.md"),
                            ("T-003", (relative / "raw/FILES.md").as_posix()),
                            ("E-001", "epics/E-001-feedback/research/SOURCE.md")):
            with self.subTest(owner=owner):
                body = "# Source\nUnchanged producer facts.\n"
                result = self.run_request(self.request("record.create", {"record_type": "attachment",
                    "owner": {"id": owner}, "path": path, "body": body}, [self.condition(path)]))
                self.assertEqual(result["receipt"]["allocations"], [])
                self.assertEqual(self.read(result["data"]["ref"])["body"], body)
                update = self.request("record.update", {"target": {"path": path},
                    "body": body + "Corrected provenance.\n", "reason": "Update source details."}, [self.condition(path)])
                self.run_request(update)
                self.assertEqual(self.read({"path": path})["body"], body + "Corrected provenance.\n")
        path = "tasks/T-001/SOURCE.md"
        result = self.run_request(self.request("record.create", {"record_type": "attachment",
            "owner": {"id": "T-002"}, "path": path, "body": "# Wrong owner\n"}, [self.condition(path)]), "rejected")
        self.assertEqual(result["errors"][0]["code"], "invalid_scope")
        self.assertFalse((self.root / "game-workflow" / path).exists())
        result = self.run_request(self.request("record.create", {"record_type": "attachment",
            "owner": {"path": "../legacy/.trellis/tasks/04-21-old/task.json"}, "path": "tasks/T-002/raw/external-owner.md",
            "body": "# Not a native work owner\n"}, [self.condition("tasks/T-002/raw/external-owner.md")]), "rejected")
        self.assertEqual(result["errors"][0]["code"], "invalid_scope")

    def test_attachment_text_preserves_producer_json_yaml_and_frontmatter(self):
        self.native_only_sources()
        folder = self.root / "game-workflow/tasks/T-002/raw"
        folder.mkdir(parents=True)
        bodies = {"manifest.json": '{"id": "producer-17", "status": "done", "files": []}\n',
                  "frames.json": '[{"id": 12, "time": 0.1}]\n',
                  "settings.yaml": 'id: producer-17\nstatus: done\nfiles: []\n',
                  "frames.yml": '- frame: 1\n- frame: 2\n',
                  "SOURCE.md": '---\nid: producer-17\ntitle: Production notes\n---\n# Source\n',
                  "numeric-id.md": '---\nid: 42\ntitle: Producer reference\n---\n# Source\n',
                  "scalar.md": '---\nproducer-note\n---\n# Source\n',
                  "design.md": '---\n- producer-note\n---\n# Producer design\n'}
        for name, body in bodies.items():
            with self.subTest(name=name):
                (folder / name).write_bytes(b"\xef\xbb\xbf" + body.replace("\n", "\r\n").encode())
                target = {"path": f"tasks/T-002/raw/{name}"}
                record = self.read(target)
                self.assertNotIn("id", record["ref"])
                changed = record["body"].replace("producer-17", "producer-18")
                fields = {"id": "producer-18"} if name == "SOURCE.md" else {"id": 43} if name == "numeric-id.md" else {}
                self.run_request(self.request("record.update", {"target": target, "body": changed,
                    "set_fields": fields, "reason": "Preserve producer data and encoding."}, [self.condition(target["path"])]))
                expected = body.replace("producer-17", "producer-18").replace("42", "43")
                self.assertEqual((folder / name).read_bytes(), b"\xef\xbb\xbf" + expected.replace("\n", "\r\n").encode())
        listing = self.run_request(self.request("record.list", {"types": ["attachment"], "limit": 100}))
        self.assertTrue(listing["data"]["complete"])
        self.assertEqual(len(listing["data"]["items"]), len(bodies))
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")

    def test_producer_metadata_updates_do_not_become_workflow_lifecycle(self):
        path = "tasks/T-002/SOURCE.md"
        body = "---\nid: producer-17\nstatus: done\nevents: []\n---\n# Source\n"
        self.run_request(self.request("record.create", {"record_type": "attachment", "owner": {"id": "T-002"},
            "path": path, "body": body}, [self.condition(path)]))
        self.run_request(self.request("record.update", {"target": {"path": path},
            "set_fields": {"id": "producer-18", "status": "revised", "events": [{"frame": 1}]},
            "reason": "Update producer fields."}, [self.condition(path)]))
        record = self.read({"path": path})
        self.assertEqual(record["metadata"]["id"], "producer-18")
        self.assertEqual(record["metadata"]["status"], "revised")
        self.assertEqual(record["metadata"]["events"], [{"frame": 1}])
        self.assertNotIn("id", record["ref"])
        self.assertNotIn("record.transition", record["capabilities"])
        request = self.request("record.update", {"target": {"path": path},
            "set_fields": {"id": "T-901", "title": "Hidden task", "mode": "quick", "kind": "bug", "status": "active", "epic": None},
            "reason": "Cannot introduce a workflow identity."}, [self.condition(path)])
        self.run_request(request, "rejected")
        self.assertEqual(self.read({"path": path})["revision"], record["revision"])
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")

    def test_bad_primary_records_still_block_new_identity(self):
        paths = {"tasks/T-900-broken.md": "# Missing metadata\n",
                 "tasks/T-002/raw/task.md": "# Missing main header\n",
                 "tasks/T-002/raw/SOURCE.md": "---\nmode: standard\nepic: null\n---\n# Missing ID\n",
                 "tasks/T-002/raw/broken.json": '{"id": "T-901", "title": "Incomplete"}\n',
                 "epics/E-001-feedback/research/epic.md": "# Missing Epic header\n",
                 "evidence/EV-001/raw/EV-900.md": "# Missing Evidence header\n",
                 "decisions/D-001/raw/decision.md": "# Missing Decision header\n"}
        for path, body in paths.items():
            location = self.root / "game-workflow" / path
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_text(body, encoding="utf-8")
        listing = self.run_request(self.request("record.list", {"limit": 100}))
        self.assertFalse(listing["data"]["complete"])
        self.assertEqual(len([e for e in listing["data"]["diagnostics"] if e["code"] == "invalid_record"]), len(paths))
        rejected = self.run_request(self.task_create(), "rejected")
        self.assertEqual(rejected["errors"][0]["code"], "invalid_record")

    def test_attachment_cannot_introduce_or_change_a_workflow_identity(self):
        path = "tasks/T-002/SOURCE.md"
        task_body = "---\nid: T-901\ntitle: Hidden task\nmode: quick\nkind: bug\nstatus: active\nepic: null\n---\n# Hidden task\n"
        request = self.request("record.create", {"record_type": "attachment", "owner": {"id": "T-002"},
            "path": path, "body": task_body}, [self.condition(path)])
        self.run_request(request, "rejected")
        self.assertFalse((self.root / "game-workflow" / path).exists())
        body = "# Producer source\n"
        self.run_request(self.request("record.create", {"record_type": "attachment", "owner": {"id": "T-002"},
            "path": path, "body": body}, [self.condition(path)]))
        update = self.request("record.update", {"target": {"path": path}, "body": task_body,
            "reason": "Cannot turn notes into a new Task."}, [self.condition(path)])
        self.run_request(update, "rejected")
        self.assertEqual(self.read({"path": path})["body"], body)
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")

    def test_formal_blocks_in_attachments_keep_identity_protection(self):
        folder = self.root / "game-workflow/tasks/T-002/raw"
        folder.mkdir(parents=True)
        (folder / "SOURCE.md").write_text("# Source\n<!-- workflow:record evidence EV-900 -->\nBad block\n", encoding="utf-8")
        listing = self.run_request(self.request("record.list", {"limit": 100}))
        self.assertFalse(listing["data"]["complete"])
        self.run_request(self.task_create(), "rejected")

    def test_generic_materials_in_other_identity_collections(self):
        self.native_only_sources()
        paths = ("epics/E-001-feedback/research/SOURCE.md", "evidence/EV-001/raw/FILES.md", "decisions/D-001/raw/SOURCE.md")
        for path in paths:
            location = self.root / "game-workflow" / path
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_text("# Attached explanation\n", encoding="utf-8")
            self.assertEqual(self.read({"path": path})["body"], "# Attached explanation\n")
        listing = self.run_request(self.request("record.list", {"limit": 100}))
        self.assertTrue(listing["data"]["complete"])
        self.assertEqual(listing["data"]["diagnostics"], [])
        self.assertEqual(self.run_request(self.task_create())["data"]["ref"]["id"], "T-003")

    def test_binary_version_subject(self):
        path = self.root / "fixtures/picture.png"
        path.write_bytes(b"\x89PNG\r\n\x1a\n\xff\x00")
        req = self.task_create()
        req["expected_subjects"] = [{"ref": {"path": "../fixtures/picture.png"}, "scope": "fixture bytes", "version": {"kind": "sha256", "value": revision(path.read_bytes())[7:]}}]
        self.run_request(req)

    def test_partial_extract_external_edit_and_explicit_repair(self):
        req = self.extraction()
        def stop(stage, value):
            if stage == "after_write:0":
                raise OSError("Simulated pause after first file")
        self.run_request(req, "partial", Workflow(self.root, fault=stop))
        source = self.root / "game-workflow/tasks/T-001-copy.md"
        source.write_bytes(source.read_bytes() + b"\nUser-added context must survive.\n")
        result = self.run_request(req, "partial")
        self.assertEqual(result["receipt"]["phase"], "settled")
        repair = self.request("record.extract", {"target": {"path": "tasks/T-001-copy.md", "fragment": "EV-001"},
                    "destination": "evidence/EV-001.md", "recovery_of": req["request_id"]},
                    [self.condition("tasks/T-001-copy.md"), self.condition("evidence/EV-001.md")])
        self.run_request(repair)
        self.assertIn(b"User-added context must survive.", source.read_bytes())
        self.assertEqual(Path(self.read({"id": "EV-001"})["path"]), self.root / "game-workflow/evidence/EV-001.md")

    def test_document_rebase_leaves_code_examples_and_moves_real_links(self):
        source = self.root / "game-workflow/tasks/T-001-copy.md"
        text = source.read_text(encoding="utf-8")
        added = '\n[real](../../fixtures/copy.json)\n```md\n[example](../../fixtures/copy.json)\n```\n'
        text = text.replace('<!-- workflow:endrecord EV-001 -->', added + '<!-- workflow:endrecord EV-001 -->')
        source.write_text(text, encoding="utf-8")
        req = self.extraction(); req["payload"]["destination"] = "evidence/deep/EV-001.md"
        req["preconditions"][1] = self.condition("evidence/deep/EV-001.md")
        self.run_request(req)
        body = self.read({"id": "EV-001"})["body"]
        self.assertIn('[real](../../../fixtures/copy.json)', body)
        self.assertIn('[example](../../fixtures/copy.json)', body)

    def test_duplicate_identity_in_creation_body_is_rejected(self):
        request = self.task_create()
        task = self.read({"id": "T-001"})
        request["payload"]["body"] = task["body"]
        self.run_request(request, "rejected")
        self.assertEqual(self.read({"id": "EV-001"})["metadata"]["result"], "passed")

    def test_custom_view_location_and_authority_protection(self):
        req = self.request("view.build", {"view": "progress", "output_path": "../views/progress.json"}, [self.condition("../views/progress.json")])
        self.run_request(req)
        self.assertTrue((self.root / "views/progress.json").exists())
        req = self.request("view.build", {"view": "progress", "output_path": "../legacy/.trellis/tasks/04-21-old/task.json"}, [self.condition("../legacy/.trellis/tasks/04-21-old/task.json")])
        self.run_request(req, "rejected")

    def test_new_project_inspect_then_create_and_map(self):
        fresh = self.folder / "new-project"
        fresh.mkdir()
        api = Workflow(fresh)
        req = self.request("workspace.inspect", {})
        req["context"] = {"project_root": str(fresh)}
        result = self.run_request(req, api=api)
        self.assertFalse(result["data"]["configured"])
        self.assertEqual(list(fresh.iterdir()), [])
        req = self.task_create()
        req["context"] = {"project_root": str(fresh)}
        result = self.run_request(req, api=api)
        self.assertEqual(result["data"]["ref"]["id"], "T-001")
        req = self.request("workspace.configure", {"document": {"schema_version":1,"project":{"id":"fresh","name":"Fresh","root":".."},"runtime_roots":[],
             "sources":[{"id":"tasks","role":"task","kind":"collection","path":"tasks","owner":"flow","format":"native-markdown-v1"}],
             "default_task_source":"tasks","default_epic_source":None,"rule_sources":[]}},
             [{"target":{"path":"game-workflow/workspace.yaml"},"expected_revision":None}])
        req["context"] = {"project_root": str(fresh)}
        self.run_request(req, api=api)

    def test_local_junction_is_rejected(self):
        target = self.folder / "outside"
        target.mkdir(); (target / "secret.txt").write_text("outside fixture", encoding="utf-8")
        link = self.root / "linked"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)
        req = self.request("record.read", {"target": {"path": "../linked/secret.txt"}})
        result = self.run_request(req, "rejected")
        self.assertEqual(result["errors"][0]["code"], "invalid_scope")

    def test_embedded_evidence_creation_and_cross_decision_replacement(self):
        evidence = copy.deepcopy(self.read({"id": "EV-001"})["metadata"])
        evidence.pop("id")
        request = self.request("record.create", {"record_type":"evidence","metadata":evidence,"body":"New fixture observation.",
            "storage":"embedded","container":{"id":"T-002"}}, [self.condition("tasks/T-002-feedback.md")])
        request["context"]["base_dir"] = str(self.root / "game-workflow/tasks")
        request["preconditions"] = [{"target":{"path":"T-002-feedback.md"},"expected_revision":revision((self.root/'game-workflow/tasks/T-002-feedback.md').read_bytes())}]
        created = self.run_request(request)
        self.assertEqual(Path(self.read(created["data"]["ref"])["path"]), self.root/'game-workflow/tasks/T-002-feedback.md')
        request = self.decision_request(target=False)
        created = self.run_request(request)
        self.assertNotEqual(created["data"]["ref"]["id"], "D-001")
        self.assertEqual(len(self.read({"id":"D-001"})["metadata"]["events"]),1)

    def test_capabilities_and_required_metadata(self):
        asset = self.read({"id":"A-001"})
        self.assertNotIn("record.update",asset["capabilities"])
        self.assertIn("asset.select",asset["capabilities"])
        path = self.root/'game-workflow/tasks/T-900-broken.md'
        path.write_text('# Missing metadata\n',encoding='utf-8')
        result = self.run_request(self.request('record.read',{'target':{'path':'tasks/T-900-broken.md'}}),'rejected')
        self.assertEqual(result['errors'][0]['code'],'invalid_record')

    def test_optional_marker_and_extension_payload_are_preserved(self):
        path=self.root/'game-workflow/workspace.yaml'
        workspace=yaml_load(path.read_text(encoding='utf-8'));workspace['runtime_roots'][0].pop('marker')
        self.run_request(self.request('workspace.configure',{'document':plain(workspace)},[self.condition('workspace.yaml')]))
        request=self.task_create(extensions={'custom':{'path':'this-is-domain-data-not-a-file'},'another':{'id':'business-identifier'}})
        created=self.run_request(request)
        self.assertEqual(self.read(created['data']['ref'])['metadata']['extensions'],request['payload']['metadata']['extensions'])

    def test_candidate_subject_uses_its_bound_manifest(self):
        candidate=self.read({'id':'A-001'})['metadata']['candidates'][0]
        req=self.task_create()
        req['expected_subjects']=[{'ref':{'id':'A-001'},'candidate_id':'C-001','version':candidate['version'],'scope':'Content checks'}]
        self.run_request(req)

    def test_source_qualifier_cannot_point_into_another_source(self):
        req=self.request('record.read',{'target':{'path':'tasks/T-002-feedback.md','source':'legacy-trellis'}})
        result=self.run_request(req,'rejected')
        self.assertEqual(result['errors'][0]['code'],'invalid_scope')

    def test_complete_is_separate_from_identity_diagnostics(self):
        path=self.root/'game-workflow/workspace.yaml'
        workspace=yaml_load(path.read_text(encoding='utf-8'))
        workspace['sources']=[s for s in workspace['sources'] if s['id']!='legacy-trellis']
        path.write_text(yaml_dump(workspace),encoding='utf-8')
        source=self.root/'game-workflow/tasks/T-002-feedback.md'
        (source.parent/'T-002-duplicate.md').write_bytes(source.read_bytes())
        result=self.run_request(self.request('record.list',{}))['data']
        self.assertTrue(result['complete'])
        self.assertIn('duplicate_id',{d['code'] for d in result['diagnostics']})

    def test_receipt_save_failure_reports_actual_partial_write(self):
        req=self.task_create()
        original=Store.save; counter=0
        def failing(store,value):
            nonlocal counter
            counter+=1
            if counter>=3:
                raise OSError('Simulated receipt storage failure')
            return original(store,value)
        with patch.object(Store,'save',failing):
            result=self.run_request(req,'partial')
        self.assertEqual(result['writes'][0]['status'],'written')
        self.assertTrue(Path(result['writes'][0]['target']['path']).exists())
        self.assertIn('indeterminate',{e['code'] for e in result['errors']})
        self.run_request(req)

    def test_saved_write_reverted_is_not_overwritten_on_recovery(self):
        source=self.root/'game-workflow/tasks/T-002-feedback.md'
        before=source.read_bytes()
        req=self.request('record.update',{'target':{'id':'T-002'},'set_fields':{'title':'Changed'},'reason':'Fixture change'},[self.condition('tasks/T-002-feedback.md')])
        def stop(stage,value):
            if stage=='after_write:0': raise OSError('Stop after durable written marker')
        self.run_request(req,'partial',Workflow(self.root,fault=stop))
        source.write_bytes(before)
        queried=self.run_request(self.request('operation.status',{'request_id':req['request_id']}))
        self.assertEqual(queried['writes'][0]['status'],'failed')
        self.run_request(req,'conflict')
        self.assertEqual(source.read_bytes(),before)

    def test_matching_external_content_does_not_claim_write_authorship(self):
        req=self.task_create()
        def stop(stage,value):
            if stage=='prepared': raise OSError('Stop before replacing files')
        result=self.run_request(req,'indeterminate',Workflow(self.root,fault=stop))
        receipt_path=next((self.root/'.game-workflow-io/operations').glob('*.json'))
        data=json_load(filesystem_path(receipt_path).read_text(encoding='utf-8'))
        import base64
        target=Path(data['plans'][0]['path']);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(base64.b64decode(data['plans'][0]['content']))
        queried=self.run_request(self.request('operation.status',{'request_id':req['request_id']}))
        self.assertEqual(queried['writes'][0]['status'],'unchanged')
        self.assertIn('does not prove',queried['writes'][0]['note'])
        replayed=self.run_request(req)
        self.assertEqual(replayed['writes'][0]['status'],'unchanged')

    def test_withdrawal_cannot_change_the_accepted_version(self):
        req=self.decision_request()
        req['payload']['event']['subjects'][0]['version']['value']='a'*64
        response=self.run_request(req,'rejected')
        self.assertEqual(response['errors'][0]['code'],'invalid_scope')

    def test_current_decision_subjects_match_current_review_preconditions(self):
        req=self.decision_request()
        req['expected_subjects']=copy.deepcopy(req['payload']['event']['subjects'])
        req['expected_subjects'][0]['scope']='Some other review scope'
        response=self.run_request(req,'rejected')
        self.assertEqual(response['errors'][0]['code'],'invalid_scope')

    def test_malformed_cli_input_is_a_controlled_error(self):
        for content in ('[]','{"request_id":"x","operation":"unknown"}','{"request_id":"x","operation":[]}','{"a":1,"a":2}'):
            process=subprocess.run([sys.executable,str(CLI),'--project-root',str(self.root)],input=content,
                                   capture_output=True,text=True,encoding='utf-8',timeout=20)
            self.assertEqual(process.returncode,2,process.stderr)
            self.assertEqual(json_load(process.stdout)['status'],'rejected')
            self.assertNotIn('Traceback',process.stderr)

    def test_pending_operation_is_separate_from_scan_completeness(self):
        path=self.root/'game-workflow/workspace.yaml'
        mapping=yaml_load(path.read_text(encoding='utf-8'))
        mapping['sources']=[s for s in mapping['sources'] if s['id']!='legacy-trellis']
        path.write_text(yaml_dump(mapping),encoding='utf-8')
        request=self.task_create()
        def stop(stage,value):
            if stage=='prepared': raise OSError('Pause before source creation')
        self.run_request(request,'indeterminate',Workflow(self.root,fault=stop))
        data=self.run_request(self.request('record.list',{}))['data']
        self.assertTrue(data['complete'])
        self.assertIn('operation_pending',{d['code'] for d in data['diagnostics']})

    def test_add_first_ledger_to_an_already_mapped_project(self):
        fresh=self.folder/'mapped-project';home=fresh/'game-workflow';home.mkdir(parents=True)
        mapping={'schema_version':1,'project':{'id':'mapped','name':'Mapped','root':'..'},'runtime_roots':[],
                 'sources':[{'id':'tasks','role':'task','kind':'collection','path':'tasks','owner':'flow','format':'native-markdown-v1'}],
                 'default_task_source':'tasks','default_epic_source':None,'rule_sources':[]}
        workspace=home/'workspace.yaml';workspace.write_text(yaml_dump(mapping),encoding='utf-8')
        api=Workflow(fresh)
        req=self.request('asset.upsert',{'ledger':{'path':'assets/ledger.yaml'},'mode':'create',
            'asset':{'title':'First tracked asset','purpose':'Actual output','candidates':[],'selected_uses':[]},'reason':'Register first asset'},
            [{'target':{'path':'assets/ledger.yaml'},'expected_revision':None}])
        req['context']={'project_root':str(fresh),'base_dir':str(home)}
        created=self.run_request(req,api=api)
        self.assertTrue(created['data']['source_registration_required'])
        self.assertEqual(yaml_load(workspace.read_text(encoding='utf-8'))['sources'],mapping['sources'])
        mapping['sources'].append(created['data']['source_proposal'])
        configure=self.request('workspace.configure',{'document':mapping},[{'target':{'path':'workspace.yaml'},'expected_revision':revision(workspace.read_bytes())}])
        configure['context']=req['context']
        self.run_request(configure,api=api)
        read=self.request('record.read',{'target':created['data']['ref']});read['context']=req['context']
        self.assertEqual(self.run_request(read,api=api)['data']['metadata']['title'],'First tracked asset')

    def test_overlapping_external_source_cannot_reuse_cached_native_writer(self):
        path=self.root/'game-workflow/workspace.yaml';mapping=yaml_load(path.read_text(encoding='utf-8'))
        mapping['sources'].append({'id':'overlap-external','role':'task','kind':'file','path':'tasks/T-002-feedback.md','owner':'legacy','format':'external'})
        path.write_text(yaml_dump(mapping),encoding='utf-8')
        target=self.root/'game-workflow/tasks/T-002-feedback.md';before=target.read_bytes()
        req=self.request('record.update',{'target':{'path':'tasks/T-002-feedback.md','source':'overlap-external'},
            'set_fields':{'title':'Wrong owner'},'reason':'Must not borrow native capability'},[self.condition('tasks/T-002-feedback.md')])
        self.run_request(req,'rejected')
        self.assertEqual(target.read_bytes(),before)


if __name__ == "__main__":
    import importlib.metadata
    import platform
    from datetime import datetime, timezone
    class ArtifactResult(unittest.TextTestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.cases = []
        def stopTest(self, test):
            failed = any(item[0] is test for item in self.failures + self.errors)
            self.cases.append({"test":test.id(), "status":"failed" if failed else "passed", "artifacts":str(getattr(test,"folder",""))})
            super().stopTest(test)
    program=unittest.main(verbosity=2,exit=False,testRunner=unittest.TextTestRunner(verbosity=2,resultclass=ArtifactResult))
    result=program.result
    report={"time":datetime.now(timezone.utc).isoformat(),"python":sys.version,"platform":platform.platform(),
            "dependencies":{name:importlib.metadata.version(name) for name in ('PyYAML','jsonschema','ruamel.yaml')},
            "ran":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),"cases":result.cases}
    stamp=datetime.fromisoformat(report['time']).strftime('%Y%m%dT%H%M%S.%fZ')
    target=RUN_ROOT/f'run-{stamp}-{os.getpid()}.json'
    with target.open('x',encoding='utf-8') as handle:
        handle.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (RUN_ROOT/'latest-run.json').write_text(json.dumps({'report':target.name})+'\n',encoding='utf-8')
    print(f'Report: {target}')
    raise SystemExit(0 if result.wasSuccessful() else 1)

"""Move only temporary anonymous projects. Never touch a user's operation store."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
sys.path.insert(0, str(PACKAGE / "scripts"))

from workflow_formats import WorkflowError, plain, revision, yaml_load
from workflow_io import Workflow
from workflow_read_model import WorkflowReadModel
from workflow_relocation import relocate, BINDING
from workflow_storage import Store, STATE_NAME, decode_receipt, receipt_bytes

class RelocationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.old = self.base / "before"
        self.root = self.base / "after"
        shutil.copytree(PACKAGE / "examples/v1/project", self.old)
        self.original = self.create(self.old, "first", "A" * 90000)
        self.old.rename(self.root)
        self.files = self.contents()
        self.receipt = next(self.ops.glob("*.json"))
        self.assertIn("storage_format", json.loads(self.receipt.read_bytes()))

    @property
    def ops(self):
        return self.root / STATE_NAME / "operations"

    @property
    def marker(self):
        return self.root / STATE_NAME / BINDING

    def contents(self):
        return {p.name: p.read_bytes() for p in self.ops.glob("*.json")}

    def call(self, root, operation, payload, request_id="inspect", status="ok"):
        request = {"request_id": request_id, "protocol_version": 1,
                   "context": {"project_root": str(root), "base_dir": str(root / "game-workflow")},
                   "operation": operation, "payload": payload}
        if operation in ("record.create", "workspace.configure"):
            request["preconditions"] = []
        result = Workflow(root).execute(request)
        self.assertEqual(result["status"], status, result.get("errors"))
        return result

    def create(self, root, key, body, status="ok"):
        return self.call(root, "record.create", {"record_type": "task", "body": body,
                         "metadata": {"title": "Relocation", "mode": "quick", "kind": "bug",
                                      "status": "active", "epic": None}}, key, status)

    def run_move(self, action="audit", **kw):
        return relocate(action, self.root, "example-game", previous=self.old, **kw)

    def apply(self):
        audit = self.run_move()
        self.assertFalse(self.marker.exists())
        self.assertEqual(audit["receipts"], 1)
        result = self.run_move("apply", plan=audit["plan"])
        self.assertEqual(result["store_id"], audit["store_id"])
        self.assertEqual(self.contents(), self.files)
        return audit["plan"]

    def test_status_retries_numbering_and_new_writes(self):
        payload = {"target": {"path": "vision.md"}}
        self.assertEqual(self.call(self.root, "record.read", payload, status="rejected")["errors"][0]["code"],
                         "invalid_scope")
        plan = self.apply()
        self.assertEqual(self.call(self.root, "record.read", payload)["writes"], [])
        self.assertEqual(self.call(self.root, "operation.status", {"request_id": "first"})["receipt"],
                         self.original["receipt"])
        self.assertTrue(self.create(self.root, "first", "A" * 90000)["replayed"])
        self.assertEqual(self.create(self.root, "first", "changed", "conflict")["errors"][0]["code"],
                         "request_id_conflict")
        self.assertEqual(self.files, self.contents())
        # Even if the carrier is gone, its allocated number stays reserved.
        former = self.root / Path(self.original["data"]["path"]).relative_to(self.old)
        former.unlink()
        result = self.create(self.root, "fresh", "new root")
        self.assertNotEqual(self.original["receipt"]["allocations"][0]["ref"]["id"],
                            result["receipt"]["allocations"][0]["ref"]["id"])
        self.assertTrue(Path(result["data"]["path"]).is_relative_to(self.root))
        self.assertNotEqual(result["receipt"]["scope_id"], self.original["receipt"]["scope_id"])
        self.assertEqual(self.run_move("verify", plan=plan)["status"], "ok")
        with self.assertRaises(WorkflowError):
            self.run_move("rollback", plan=plan)
        self.assertTrue(self.marker.exists())

    def test_reversible_and_second_move(self):
        plan = self.apply()
        current = WorkflowReadModel(self.root)._call("record.read", {"target": {"path": "game-workflow/vision.md"}})
        self.assertEqual(Path(current["path"]), self.root / "game-workflow/vision.md")
        self.run_move("rollback", plan=plan)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.contents(), self.files)
        self.apply()
        self.create(self.root, "second", "second")
        old_id = self.run_move("verify")["store_id"]
        self.old = self.root
        self.root = self.base / "third"
        self.old.rename(self.root)
        with self.assertRaises(WorkflowError):
            self.run_move("verify")
        new = self.run_move()
        self.assertEqual(new["store_id"], old_id)
        self.run_move("apply", plan=new["plan"])
        self.assertEqual(len(Store(self.root, Path).all()), 2)
        self.run_move("rollback", plan=new["plan"])
        self.root.rename(self.old)
        self.assertEqual(relocate("verify", self.old, "example-game")["store_id"], old_id)

    def test_live_copy_wrong_project_and_invalid_origin_rejected(self):
        shutil.copytree(self.root, self.old)
        with self.assertRaises(WorkflowError):
            self.run_move()
        self.old.rename(self.base / "other")
        with self.assertRaises(WorkflowError):
            relocate("audit", self.root, "wrong", previous=self.old)
        with self.assertRaises(WorkflowError):
            relocate("audit", self.root, "example-game", previous=self.base / "wrong-origin")
        self.apply()
        clone = self.base / "copy"
        shutil.copytree(self.root, clone)
        with self.assertRaises(WorkflowError):
            Store(clone, Path).pending()
        with self.assertRaises(WorkflowError):
            relocate("audit", clone, "example-game", previous=self.root)

    def test_modified_missing_and_new_foreign_receipts_block_even_after_cached_read(self):
        self.apply()
        store = Store(self.root, Path)
        self.assertEqual(store.pending(), [])
        raw = self.receipt.read_bytes()
        self.receipt.write_bytes(raw + b" ")
        for reader in (store.pending, store.all, lambda: store.load("first")):
            with self.assertRaises(WorkflowError):
                reader()
        self.receipt.unlink()
        for reader in (store.pending, store.all, lambda: store.load("first")):
            with self.assertRaises(WorkflowError):
                reader()
        self.receipt.write_bytes(raw)
        value = decode_receipt(json.loads(raw))
        value["receipt"]["request_id"] = "intruder"
        store.path("intruder").write_bytes(receipt_bytes(value))
        with self.assertRaises(WorkflowError):
            store.pending()

    def extract(self, key, *, interrupt=None, recovery=None):
        def conflict(stage, value):
            if stage == interrupt:
                raise WorkflowError("revision_conflict", "External edit")
        source, dest = "tasks/T-001-copy.md", "evidence/EV-001.md"
        base = self.old / "game-workflow"
        payload = {"target": {"path": source, "fragment": "EV-001"}, "destination": dest}
        if recovery:
            payload["recovery_of"] = recovery
        req = {"protocol_version": 1, "operation": "record.extract", "request_id": key,
               "context": {"project_root": str(self.old), "base_dir": str(base / ".." / "game-workflow")},
               "payload": payload,
               "preconditions": [{"target": {"path": p},
                                   "expected_revision": revision((base / p).read_bytes()) if (base / p).exists() else None}
                                  for p in (source, dest)]}
        return Workflow(self.old, fault=conflict).execute(req), req

    def test_settled_conflict_replays_without_writing(self):
        self.root.rename(self.old)
        failed, req = self.extract("stale", interrupt="before_write:0")
        self.assertEqual(failed["status"], "conflict")
        self.old.rename(self.root)
        self.run_move("apply", plan=self.run_move()["plan"])
        before = self.contents()
        req["context"] = {"project_root": str(self.root), "base_dir": str(self.root / "game-workflow")}
        replay = Workflow(self.root).execute(req)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["receipt"], failed["receipt"])
        self.assertEqual(self.contents(), before)
        self.assertFalse((self.root / "game-workflow/evidence/EV-001.md").exists())

    def test_partial_requires_successful_repair_at_same_origin(self):
        self.root.rename(self.old)
        partial, req = self.extract("partial", interrupt="after_write:0")
        self.assertEqual(partial["status"], "partial")
        self.old.rename(self.root)
        with self.assertRaisesRegex(WorkflowError, "matching successful"):
            self.run_move()
        self.root.rename(self.old)
        repaired, _ = self.extract("repair", recovery="partial")
        self.assertEqual(repaired["status"], "ok")
        self.old.rename(self.root)
        proof = Store(self.root, Path).path("repair")
        raw = proof.read_bytes()
        edited = json.loads(raw)
        edited["data"]["previous_path"] += ".different"
        proof.write_bytes(receipt_bytes(edited))
        with self.assertRaisesRegex(WorkflowError, "matching successful"):
            self.run_move()
        proof.write_bytes(raw)
        self.run_move("apply", plan=self.run_move()["plan"])
        before = self.contents()
        req["context"] = {"project_root": str(self.root), "base_dir": str(self.root / "game-workflow")}
        replay = Workflow(self.root).execute(req)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["receipt"], partial["receipt"])
        self.assertEqual(self.contents(), before)

    def test_unsettled_partial_tampering_and_changed_plan(self):
        plan = self.run_move()["plan"]
        original = self.receipt.read_bytes()
        for part, key, value in [("receipt", "phase", "prepared"), ("receipt", "phase", "applying"),
                                 ("receipt", "outcome", "partial"), ("receipt", "scope_id", "foreign"),
                                 ("request", "operation", "workspace.configure"),
                                 ("receipt", "request_digest", "other")]:
            doc = decode_receipt(json.loads(original))
            doc[part][key] = value
            self.receipt.write_bytes(receipt_bytes(doc))
            with self.subTest(key=key, value=value), self.assertRaises(WorkflowError):
                self.run_move()
        self.receipt.write_bytes(original + b" ")
        with self.assertRaises(WorkflowError):
            self.run_move("apply", plan=plan)
        self.assertFalse(self.marker.exists())

    def test_known_inventory_idempotent_publish_and_damaged_backup(self):
        digest = self.run_move()["inventory_sha256"]
        with self.assertRaises(WorkflowError):
            self.run_move(expected_inventory="0" * 64)
        plan = self.run_move(expected_inventory=digest)["plan"]
        self.run_move("apply", plan=plan, expected_inventory=digest)
        retry = self.run_move("apply", plan=plan, expected_inventory=digest)
        self.assertTrue(retry["already_applied"])
        backup = self.root / STATE_NAME / "relocations" / plan.split(":")[1] / "operations" / self.receipt.name
        backup.write_bytes(b"broken")
        for action in ("verify", "rollback", "apply"):
            with self.assertRaises(WorkflowError):
                self.run_move(action, plan=plan)
        self.assertEqual(self.files, self.contents())

    def test_workspace_identity_change_is_rejected_before_writing(self):
        self.apply()
        path = self.root / "game-workflow/workspace.yaml"
        raw = path.read_bytes()
        doc = plain(yaml_load(raw.decode()))
        doc["project"]["id"] = "another-project"
        response = Workflow(self.root).execute({
            "protocol_version": 1, "request_id": "replace-id", "operation": "workspace.configure",
            "context": {"project_root": str(self.root)},
            "payload": {"document": doc}, "preconditions": [
                {"target": {"path": "game-workflow/workspace.yaml"}, "expected_revision": revision(raw)}]})
        self.assertEqual(response["errors"][0]["code"], "invalid_scope")
        self.assertEqual(raw, path.read_bytes())
        self.assertEqual(self.contents(), self.files)

    def test_interrupted_publication_reuses_checked_backup(self):
        plan = self.run_move()["plan"]
        import workflow_relocation as move
        write = move.atomic_write
        def fail(path, *args):
            if path.name == BINDING:
                raise OSError("interrupted")
            return write(path, *args)
        with patch.object(move, "atomic_write", side_effect=fail), self.assertRaises(OSError):
            self.run_move("apply", plan=plan)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.contents(), self.files)
        self.apply()
        snapshot = self.marker.read_bytes()
        self.marker.write_bytes(snapshot.replace(b'"allocations":1', b'"allocations":2'))
        with self.assertRaises(WorkflowError):
            self.run_move("verify")

    def test_selected_files_are_hints_only_and_do_not_change_the_plan(self):
        script = self.root / "produce.py"
        script.write_text(f"input = '{self.old.as_posix()}/ref'\n"
                          f"archive = '{self.old.as_posix()}-copy/ref'\n"
                          "b = Path.home() / 'before/ref'\n"
                          "c = '%USERPROFILE%\\\\before\\\\ref'\n"
                          "d = '$HOME/before/ref'\n", encoding="utf-8-sig")
        before = script.read_bytes()
        plain = self.run_move()
        self.assertNotIn("path_check", plain)
        files = ["produce.py", "game-workflow/workspace.yaml"]
        with patch.object(Path, "home", return_value=self.base):
            report = self.run_move(check_files=files)
        self.assertEqual(report.pop("path_check"), {
            "old_root": "absent", "candidate_lines": {files[0]: [1, 3, 4, 5], files[1]: []}})
        self.assertEqual(report, plain)
        self.assertFalse(self.marker.exists())
        self.assertEqual(script.read_bytes(), before)
        self.assertEqual(self.files, self.contents())

    def test_compatibility_alias_is_observed_without_following_project_links(self):
        def link(target, alias):
            if sys.platform == "win32":
                import _winapi
                _winapi.CreateJunction(str(target), str(alias))
            else:
                alias.symlink_to(target, target_is_directory=True)
        link(self.root, self.old)
        files = ["game-workflow/vision.md"]
        audit = self.run_move(check_files=files)
        self.assertEqual(audit["path_check"]["old_root"], "alias")
        self.run_move("apply", plan=audit["plan"])
        marker = self.marker.read_bytes()
        self.assertTrue(self.old.samefile(self.root))
        link(self.root / "game-workflow", self.root / "alias")
        with self.assertRaises(WorkflowError):
            self.run_move("verify", check_files=["alias/vision.md"])
        self.assertEqual(self.run_move("verify", check_files=files)["path_check"]["old_root"], "alias")
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertEqual(self.contents(), self.files)

    def test_path_checks_are_scoped_and_read_only(self):
        plan = self.run_move()["plan"]
        files = ["game-workflow/vision.md"]
        with self.assertRaises(WorkflowError):
            self.run_move("apply", plan=plan, check_files=files)
        self.assertFalse(self.marker.exists())
        self.run_move("apply", plan=plan)
        marker = self.marker.read_bytes()
        with self.assertRaises(WorkflowError):
            self.run_move("rollback", plan=plan, check_files=files)
        with self.assertRaises(WorkflowError):
            relocate("verify", self.root, "example-game", previous=self.base / "other", check_files=files)
        (self.root / "image.bin").write_bytes(b"\x00\x01")
        for name in ("../outside", str(self.root / files[0]), "image.bin", "missing",
                     ".git/config", ".game-workflow-io/relocation.json"):
            with self.subTest(name=name), self.assertRaises(WorkflowError):
                self.run_move("verify", check_files=[name])
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertEqual(self.contents(), self.files)

    def test_cli_audit_and_transaction(self):
        def command(action, *options):
            result = subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts/workflow_relocation.py"),
                                     action, "--project-root", str(self.root), "--project-id", "example-game",
                                     "--from-root", str(self.old), *options], capture_output=True)
            self.assertEqual(result.returncode, 0, (result.stderr, result.stdout))
            return json.loads(result.stdout)
        audit = command("audit")
        self.assertFalse(self.marker.exists())
        scan = command("audit", "--check-file", "game-workflow/vision.md",
                       "--check-file", "game-workflow/workspace.yaml")
        self.assertEqual(scan["path_check"]["candidate_lines"],
                         {"game-workflow/vision.md": [], "game-workflow/workspace.yaml": []})
        self.assertEqual(scan["plan"], audit["plan"])
        for action in ("apply", "verify", "rollback"):
            self.assertEqual(command(action, "--plan", audit["plan"])["plan"], audit["plan"])
        self.assertEqual(self.contents(), self.files)

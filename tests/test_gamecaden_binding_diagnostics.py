"""Anonymous regression fixtures for diagnostics of retired Claude cache bindings."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = (Path(__file__).resolve().parents[1] / "plugins" / "gamecaden" /
          "scripts" / "gamecaden_binding_diagnostics.py")
OLD = "9.1.3"
NEW = "9.4.7"


def load_helper(path=SCRIPT):
    spec = importlib.util.spec_from_file_location("binding_diagnostics_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BindingDiagnosticsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="anonymous-binding-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.config = self.base / "config"
        self.project = self.base / "project"
        self.project.mkdir()
        self.cache = self.config / "plugins" / "cache" / "market" / "gamecaden"
        self.old = self.cache / OLD
        self.new = self.cache / NEW
        self.registry = self.config / "plugins" / "installed_plugins.json"
        self.env = patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.helper = load_helper()

    def register(self, records, identity="gamecaden@market"):
        self.registry.parent.mkdir(parents=True, exist_ok=True)
        self.registry.write_text(json.dumps({"version": 2, "plugins": {identity: records}}), encoding="utf-8")

    def record(self, path=None, scope="user", project=None, version=NEW):
        record = {"scope": scope, "installPath": str(path or self.new), "version": version,
                  "installedAt": "2026-01-01T00:00:00Z", "lastUpdated": "2026-01-01T00:00:00Z"}
        if project is not None:
            record["projectPath"] = str(project)
        return record

    def replacement(self):
        self.new.mkdir(parents=True, exist_ok=True)
        (self.new / "sentinel.txt").write_text("candidate must not be run or modified", encoding="utf-8")

    def hint(self, unexpected=None, language="en"):
        return self.helper.migration_hint(self.old, OLD, self.project,
                                          unexpected_files=unexpected, language=language)

    def assert_migration(self, hint, new_version=None):
        self.assertIsInstance(hint, str)
        self.assertIn("binding_migration_required", hint)
        self.assertIn(OLD, hint)
        if new_version:
            self.assertIn(new_version, hint)
        # Diagnostic must explicitly tell the user that no operation happened.
        self.assertRegex(hint.lower(), r"\b(no|not|without|nothing|none)\b")

    def test_orphan_marker_only_is_retired_even_without_registry(self):
        self.old.mkdir(parents=True)
        (self.old / ".orphaned_at").write_text("2026-01-01T00:00:00Z", encoding="utf-8")
        self.assert_migration(self.hint([".orphaned_at"]))
        self.replacement()
        self.register([self.record()])
        self.assert_migration(self.hint([".orphaned_at"]), NEW)

    def test_missing_old_root_with_registered_same_source_candidate(self):
        self.replacement()
        self.register([self.record()])
        before = (self.new / "sentinel.txt").read_bytes()
        with patch.object(subprocess, "run", side_effect=AssertionError("candidate must not be executed")), \
             patch.object(subprocess, "Popen", side_effect=AssertionError("candidate must not be executed")):
            self.assert_migration(self.hint(), NEW)
        self.assertFalse(self.old.exists())
        self.assertEqual((self.new / "sentinel.txt").read_bytes(), before)

    def test_unknown_extras_do_not_become_retirement(self):
        self.old.mkdir(parents=True)
        self.replacement()
        self.register([self.record()])
        for extras in (["unknown.txt"], [".orphaned_at", "unknown.txt"]):
            with self.subTest(extras=extras):
                for name in extras:
                    (self.old / name).write_text("fixture", encoding="utf-8")
                self.assertIsNone(self.hint(extras))

    def test_healthy_binding_does_not_read_registry(self):
        self.old.mkdir(parents=True)
        self.replacement()
        self.register([self.record()])
        # Any attempt to read the host registry on a normal integrity result fails.
        with patch.object(Path, "read_text", side_effect=AssertionError("unexpected registry read")), \
             patch.object(Path, "open", side_effect=AssertionError("unexpected registry read")):
            self.assertIsNone(self.hint([]))
            self.assertIsNone(self.hint())

    def test_matching_scopes_and_other_project_are_isolated(self):
        self.replacement()
        for scope in ("local", "project"):
            with self.subTest(scope=scope):
                self.register([self.record(scope=scope, project=self.project)])
                self.assert_migration(self.hint(), NEW)
                self.register([self.record(scope=scope, project=self.base / "another-project")])
                self.assertIsNone(self.hint())
        self.register([self.record(scope="user")])
        self.assert_migration(self.hint(), NEW)

    def test_scope_priority_for_same_project(self):
        self.replacement()
        project_candidate = self.cache / "9.5.8"
        local_candidate = self.cache / "9.6.9"
        project_candidate.mkdir(parents=True)
        local_candidate.mkdir(parents=True)
        records = [self.record(),
                   self.record(path=project_candidate, scope="project", project=self.project, version="9.5.8"),
                   self.record(path=local_candidate, scope="local", project=self.project, version="9.6.9")]
        self.register(records)
        hint = self.hint()
        self.assert_migration(hint, "9.6.9")
        self.assertNotIn("9.5.8", hint)
        self.assertNotIn(NEW, hint)
        self.register(records[:2])
        hint = self.hint()
        self.assert_migration(hint, "9.5.8")
        self.assertNotIn(NEW, hint)

    def test_claimed_orphan_marker_must_really_exist(self):
        self.old.mkdir(parents=True)
        self.assertIsNone(self.hint([".orphaned_at"]))

    def test_unrelated_identity_ambiguous_and_damaged_registry_do_not_guess(self):
        self.replacement()
        for identity in ("other@market", "gamecaden@other-market"):
            self.register([self.record()], identity=identity)
            self.assertIsNone(self.hint())
        self.register([self.record(path=Path("relative") / NEW)])
        self.assertIsNone(self.hint())
        self.register([self.record(version="9.9.9")])
        self.assertIsNone(self.hint())
        other = self.cache / "9.5.8"
        other.mkdir(parents=True)
        self.register([self.record(), self.record(path=other, version="9.5.8")])
        self.assertIsNone(self.hint())
        for broken in ("{", '{"version":2,"plugins":[]}', '{"version":2,"plugins":{"gamecaden@market":[null]}}'):
            with self.subTest(broken=broken):
                self.registry.write_text(broken, encoding="utf-8")
                self.assertIsNone(self.hint())

    def test_candidate_path_must_be_live_and_match_cache_identity(self):
        self.replacement()
        wrong = self.base / "elsewhere" / NEW
        wrong.mkdir(parents=True)
        missing = self.cache / "9.7.1"
        for record in (self.record(path=wrong), self.record(path=missing, version="9.7.1")):
            with self.subTest(record=record):
                self.register([record])
                self.assertIsNone(self.hint())
        (self.new / ".orphaned_at").write_text("retired", encoding="utf-8")
        self.register([self.record()])
        self.assertIsNone(self.hint())

    def test_non_claude_cache_is_not_diagnosed(self):
        other_root = self.base / "other-host" / "market" / "gamecaden" / OLD
        self.replacement()
        self.register([self.record()])
        self.assertIsNone(self.helper.migration_hint(other_root, OLD, self.project))

    def test_invalid_project_scope_does_not_fall_back_to_user(self):
        self.replacement()
        invalid = self.cache / "9.7.1"
        self.register([self.record(), self.record(path=invalid, scope="project",
                                                   project=self.project, version="9.7.1")])
        self.assertIsNone(self.hint())

    def test_chinese_diagnostic_contains_versions_and_no_operation(self):
        self.replacement()
        self.register([self.record()])
        hint = self.hint(language="zh-CN")
        self.assertIsInstance(hint, str)
        self.assertIn("binding_migration_required", hint)
        self.assertIn(OLD, hint)
        self.assertIn(NEW, hint)
        self.assertRegex(hint, r"未|没有|不会|尚未")

    def test_helper_can_be_copied_and_loaded_without_package_imports(self):
        copy = self.base / "standalone" / SCRIPT.name
        copy.parent.mkdir()
        shutil.copy2(SCRIPT, copy)
        code = ("import importlib.util, sys; "
                "s=importlib.util.spec_from_file_location('isolated_helper', sys.argv[1]); "
                "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                "assert callable(m.migration_hint); "
                "assert m.migration_hint(sys.argv[2], sys.argv[3], sys.argv[4], unexpected_files=[]) is None")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(copy),
                                 str(self.old), OLD, str(self.project)],
                                capture_output=True, text=True, cwd=self.base)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()

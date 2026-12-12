"""Check workspace lifetimes with isolated, nested unittest runs."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest

if __package__:
    from .suite_workspace import SuiteWorkspaceCase
else:
    from suite_workspace import SuiteWorkspaceCase


class SuiteWorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()

    def exercise(self, mode, result=None):
        work = self.work

        def fail_cleanup():
            raise RuntimeError("class cleanup failed")

        class Probe(SuiteWorkspaceCase):
            @classmethod
            def setUpClass(cls):
                cls.path = cls.new_suite(work)
                (cls.path / "evidence").write_text("sample", encoding="utf-8")
                if mode == "setup":
                    raise RuntimeError("setup failed")
                if mode == "cleanup":
                    cls.addClassCleanup(fail_cleanup)

            @classmethod
            def tearDownClass(cls):
                if mode == "teardown":
                    raise RuntimeError("class teardown failed")

            def test_first(self):
                if mode == "failure":
                    with self.subTest():
                        self.fail("case failed")
                if mode == "error":
                    raise RuntimeError("case error")
                if mode == "skip":
                    self.skipTest("unsupported on this host")
                if mode == "replaced":
                    self.path.rename(work / "original")
                    self.path.mkdir()
                    (self.path / "unrelated").touch()

            def test_second(self):
                self.assertTrue(self.path.is_dir())

        log = io.StringIO()
        with redirect_stderr(log):
            outcome = unittest.defaultTestLoader.loadTestsFromTestCase(Probe).run(
                result if result is not None else unittest.TestResult())
        return Probe.path, outcome, log.getvalue()

    def test_success_removes_only_its_own_workspace(self):
        old = self.work / "suite-older"
        old.mkdir()
        log = self.work / "test-results.txt"
        log.write_text("earlier", encoding="utf-8")
        for mode in ("pass", "skip"):
            path, result, _ = self.exercise(mode)
            self.assertTrue(result.wasSuccessful())
            self.assertFalse(path.exists())
        self.assertTrue(old.is_dir())
        self.assertEqual(log.read_text(encoding="utf-8"), "earlier")

    def test_failures_keep_evidence_and_report_the_path(self):
        for mode in ("failure", "error", "setup", "teardown", "cleanup"):
            with self.subTest(mode=mode):
                path, result, log = self.exercise(mode)
                self.assertFalse(result.wasSuccessful())
                self.assertIn(str(path), log)
                later, _, _ = self.exercise("pass", result)
                self.assertFalse(later.exists())
                self.assertTrue((path / "evidence").is_file())

    def test_cleanup_rejects_a_replaced_workspace(self):
        path, result, _ = self.exercise("replaced")
        self.assertEqual(len(result.errors), 1)
        self.assertIn("replaced test workspace", result.errors[0][1])
        self.assertTrue((path / "unrelated").is_file())

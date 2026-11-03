"""Overview adapter checks against the anonymous project fixture."""
import shutil
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from overview_sources import OverviewSources, SourceError

FIXTURE = Path(__file__).resolve().parents[1] / "plugins/gamecaden/examples/v1/project"


class OverviewSourcesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        shutil.copytree(FIXTURE, self.root)
        # Windows TEMP may use an 8.3 alias; bind the fixture's canonical root.
        self.root = self.root.resolve(strict=True)
        self.adapter = OverviewSources(self.root / "game-workflow/workspace.yaml", self.root / "deliveries")

    def test_sources_and_original_text(self):
        summary = self.adapter.summary()
        sections = summary["sections"]
        self.assertTrue(sections["design"])
        self.assertTrue(sections["assets"])
        self.assertEqual([x["meta"].get("kind") for x in sections["issues"]], ["bug"])
        self.assertTrue(sections["deliveries"])
        self.assertTrue(any(row["kind"] == "roadmap" for row in sections["work"]))
        row = sections["work"][0]
        with patch.object(self.adapter, "summary", side_effect=AssertionError("detail rebuilt overview")):
            detail = self.adapter.read(row["id"], summary["revision"])
        self.assertEqual(detail["text"], (self.root / row["path"]).read_bytes().decode("utf-8-sig"))
        self.assertTrue(detail["source_revision"].startswith("sha256:"))
        with self.assertRaises(SourceError) as error:
            self.adapter.read("unknown", summary["revision"])
        self.assertEqual(error.exception.code, "not_found")

    def test_source_and_review_membership_invalidate_revision(self):
        summary = self.adapter.summary()
        row = summary["sections"]["work"][0]
        path = self.root / row["path"]
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaises(SourceError) as error:
            self.adapter.read(row["id"], summary["revision"])
        self.assertEqual(error.exception.code, "revision_conflict")
        summary = self.adapter.summary()
        new = self.root / "deliveries/reviews/extra/r2/review.md"
        new.parent.mkdir(parents=True)
        new.write_text("# Review\n", encoding="utf-8")
        with self.assertRaises(SourceError) as error:
            self.adapter.read(row["id"], summary["revision"])
        self.assertEqual(error.exception.code, "revision_conflict")

    def test_refresh_reads_task_for_collection_and_final_validation(self):
        original = Path.read_bytes
        reads = []

        def read(path):
            if path.name == "T-002-feedback.md":
                reads.append(path)
            return original(path)

        with patch.object(Path, "read_bytes", read):
            self.adapter.summary()
        self.assertEqual(len(reads), 2)

    def test_change_during_assembly_preserves_last_successful_model(self):
        previous = self.adapter.summary()
        previous_model = self.adapter.model
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        original = path.read_bytes()
        stamp = path.stat()
        reviews = self.adapter._reviews
        calls = 0

        def changed(guard):
            nonlocal calls
            result = reviews(guard)
            calls += 1
            if calls == 2:
                path.write_bytes(original.replace(b"A/B", b"A/C"))
                os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            return result

        with patch.object(self.adapter, "_reviews", changed):
            with self.assertRaises(SourceError) as error:
                self.adapter.summary()
        self.assertEqual(error.exception.code, "revision_conflict")
        self.assertIs(self.adapter.model, previous_model)
        self.assertEqual(self.adapter._revision, previous["revision"])

    def test_membership_and_pending_changes_during_assembly_are_rejected(self):
        new_source = self.root / "game-workflow/spec/added.md"
        for change in ("membership", "pending"):
            with self.subTest(change=change):
                pending = []
                with patch("workflow_read_model.Store.pending", side_effect=lambda: list(pending)):
                    previous = self.adapter.summary()
                    previous_model = self.adapter.model
                    reviews = self.adapter._reviews
                    calls = 0

                    def changed(guard):
                        nonlocal calls
                        result = reviews(guard)
                        calls += 1
                        if calls == 2:
                            if change == "membership":
                                new_source.write_text("# Added source", encoding="utf-8")
                            else:
                                pending.append({"receipt": {"request_id": "fixture", "phase": "prepared"}})
                        return result

                    try:
                        with patch.object(self.adapter, "_reviews", changed):
                            with self.assertRaises(SourceError) as error:
                                self.adapter.summary()
                        self.assertEqual(error.exception.code, "revision_conflict")
                        self.assertIs(self.adapter.model, previous_model)
                        self.assertEqual(self.adapter._revision, previous["revision"])
                    finally:
                        new_source.unlink(missing_ok=True)

    def test_playtest_guidance_comes_from_each_rounds_report(self):
        folder = self.root / "deliveries/reviews/T-002-feedback"
        original = folder / "r1/review.md"
        original_bytes = original.read_bytes()
        latest = folder / "r2/review.md"
        latest.parent.mkdir()
        latest.write_text(
            "# Review\n"
            "~~~markdown\n"
            "### Hidden <!-- gamecaden:playtest:checked -->\n"
            "- Hidden example.\n"
            "~~~\n"
            "### 操作与进入方式 <!-- gamecaden:playtest:controls -->\n"
            "- 从主菜单进入练习场。\n"
            "### 已检查 <!-- gamecaden:playtest:checked -->\n"
            "- Verified loading the practice scene.\n"
            "### 请重点体验 <!-- gamecaden:playtest:experience -->\n"
            "- Try the dodge timing.\n"
            "### 已知问题与覆盖范围 <!-- gamecaden:playtest:limits -->\n"
            "- Controller input is outside this round.\n"
            "## Other\n"
            "- Excluded text.\n",
            encoding="utf-8",
        )
        rows = {row["meta"]["round"]: row for row in self.adapter.summary()["sections"]["deliveries"]}
        self.assertNotIn("playtest", rows["r1"])
        self.assertEqual(rows["r2"]["playtest"], {
            "controls": ["从主菜单进入练习场。"],
            "checked": ["Verified loading the practice scene."],
            "experience": ["Try the dodge timing."],
            "limits": ["Controller input is outside this round."],
        })
        self.assertEqual(original.read_bytes(), original_bytes)

    def test_delivery_root_cannot_escape(self):
        with self.assertRaises(SourceError):
            OverviewSources(self.root / "game-workflow/workspace.yaml", self.root.parent / "elsewhere")

    def test_registered_report_cannot_shadow_a_standard_round(self):
        legacy = self.root / "game-workflow/legacy.md"
        legacy.write_text("# A different report", encoding="utf-8")
        self.adapter.registered_reports = [
            {"scope": "T-002-feedback", "round": "r1", "path": legacy.relative_to(self.root).as_posix()}
        ]
        with self.assertRaises(SourceError) as error:
            self.adapter.delivery_inventory()
        self.assertEqual(error.exception.code, "round_conflict")


if __name__ == "__main__":
    unittest.main()

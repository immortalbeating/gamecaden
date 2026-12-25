"""Overview adapter checks against the anonymous project fixture."""
import shutil
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from overview_sources import OverviewSources, SourceError, clean_text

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

    def test_original_collection_is_readable_outside_work_totals(self):
        snapshot = self.adapter.summary()
        rows = [r for r in snapshot["sections"]["external_sources"] if r["meta"]["role"] == "task"]
        self.assertTrue(rows)
        self.assertTrue(all(r["meta"]["readable"] for r in rows))
        self.assertFalse({r["id"] for r in rows}.intersection(r["id"] for r in snapshot["sections"]["work"]))
        self.assertEqual(self.adapter.read(rows[0]["id"], snapshot["revision"])["text"],
                         (self.root / rows[0]["path"]).read_bytes().decode("utf-8-sig"))
        self.assertFalse(snapshot["coverage"]["complete"])

    def test_plain_text_in_an_external_collection_is_original_material_only(self):
        first = self.adapter.summary()
        path = self.root / "legacy/.trellis/tasks/status.TXT"
        path.write_text("Pending field work.", encoding="utf-8")
        (self.root / "game-workflow/tasks/status.txt").write_text("Unregistered", encoding="utf-8")
        snapshot = self.adapter.summary()
        self.assertNotEqual(first["revision"], snapshot["revision"])
        rows = [row for row in snapshot["sections"]["external_sources"] if row["path"].lower().endswith(".txt")]
        self.assertEqual([row["title"] for row in rows], ["status.TXT"])
        self.assertEqual(rows[0]["meta"]["role"], "task")
        self.assertEqual(self.adapter.read(rows[0]["id"], snapshot["revision"])["text"], "Pending field work.")
        self.assertEqual(first["sections"]["work"], snapshot["sections"]["work"])
        path.write_text("Updated original.", encoding="utf-8")
        with self.assertRaises(SourceError):
            self.adapter.read(rows[0]["id"], snapshot["revision"])

    def test_sources_and_original_text(self):
        summary = self.adapter.summary()
        sections = summary["sections"]
        self.assertTrue(sections["design"])
        self.assertTrue(sections["assets"])
        self.assertEqual([x["meta"].get("kind") for x in sections["issues"]], ["bug"])
        self.assertTrue(sections["deliveries"])
        self.assertTrue(any(row["kind"] == "roadmap" for row in sections["work"]))
        row = sections["work"][0]
        with patch.object(self.adapter, "summary", side_effect=AssertionError("detail rebuilt overview")), \
             patch.object(self.adapter.model, "check_snapshot", wraps=self.adapter.model.check_snapshot) as check:
            detail = self.adapter.read(row["id"], summary["revision"])
        self.assertEqual(check.call_count, 1)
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

    def test_preflight_rechecks_report_bytes_and_registration_at_exit(self):
        report = "deliveries/reviews/T-002-feedback/r1/review.md"
        path = self.root / report
        original = path.read_bytes()
        with self.assertRaises(SourceError) as error:
            with self.adapter.checked_delivery_inventory(report) as (rows, diagnostics):
                self.assertEqual(len(rows), 1)
                self.assertFalse(diagnostics)
                path.write_bytes(b"!" + original[1:])
        self.assertEqual(error.exception.code, "revision_conflict")

        retained = "deliveries/retained.md"
        self.adapter.registered_reports = [{"scope": "demo", "round": "r2", "path": retained}]
        with self.assertRaises(SourceError) as error:
            with self.adapter.checked_delivery_inventory(retained) as (rows, diagnostics):
                self.assertFalse(rows)
                self.assertEqual(diagnostics[0]["code"], "report_missing")
                (self.root / retained).write_text("# Ready\n", encoding="utf-8")
        self.assertEqual(error.exception.code, "revision_conflict")

        with self.assertRaises(SourceError) as error:
            with self.adapter.checked_delivery_inventory(retained):
                duplicate = self.root / "deliveries/reviews/demo/r2/review.md"
                duplicate.parent.mkdir(parents=True)
                duplicate.write_text("# Another report\n", encoding="utf-8")
        self.assertEqual(error.exception.code, "round_conflict")

    def test_registered_build_merges_discovery_and_rejects_conflicts(self):
        report = "deliveries/reviews/T-002-feedback/r1/review.md"
        path = self.root / report
        path.write_text("# Historical\n\nNarrative baseline.\n", encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        binding = {"scope": "T-002-feedback", "round": "r1", "path": report,
                   "sha256": digest, "play_build_id": "build-A"}
        self.adapter.registered_reports = [binding, {"scope": binding["scope"], "round": "r1", "path": report}]
        rows, diagnostics = self.adapter.delivery_inventory(report)
        self.assertFalse(diagnostics)
        self.assertEqual(rows[0][0]["playBuild"], "build-A")
        self.adapter.registered_reports.append({**binding, "play_build_id": "build-B"})
        with self.assertRaises(SourceError) as error:
            self.adapter.delivery_inventory(report)
        self.assertEqual(error.exception.code, "round_conflict")
        self.adapter.registered_reports = [binding]
        path.write_text("# Historical\nBaseline: build-B\n", encoding="utf-8")
        binding["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rows, _ = self.adapter.delivery_inventory(report)
        self.assertTrue(rows[0][0]["playBuildConflict"])
        path.write_text("# Historical\nBaseline: build-A\n", encoding="utf-8")
        binding["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rows, _ = self.adapter.delivery_inventory(report)
        self.assertFalse(rows[0][0].get("playBuildConflict"))
        with self.assertRaises(SourceError) as error:
            with self.adapter.checked_delivery_inventory(report):
                binding["play_build_id"] = "build-C"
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
        # Validation hashes in bounded streaming chunks, not a second read_bytes.
        self.assertEqual(len(reads), 1)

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

    def test_play_build_is_a_visible_header_field(self):
        original = self.root / "deliveries/reviews/T-002-feedback/r1/review.md"
        marker = "<!-- gamecaden:playtest:build -->"
        for header, expected in [
            ("Baseline: A", {"playBuild": "A"}),
            ("基线：demo-r2", {"playBuild": "demo-r2"}),
            (f"Versión: Demo 2 / x64 {marker}", {"playBuild": "Demo 2 / x64"}),
            ("Baseline: an earlier design review", {}),
            ("~~~md\nBaseline: sample\n~~~\nBaseline: real", {"playBuild": "real"}),
            ("<!-- internal\nBaseline: hidden\n-->", {}),
            ("## Review items\nBaseline: old-build", {}),
            (f"Baseline: {marker}", {"playBuildError": True}),
            ("Baseline: TBD", {}),
            (f"Baseline: v1\nBuild: B {marker}", {"playBuild": "B"}),
            (f"Baseline: A {marker}\nBuild: B {marker}", {"playBuildError": True}),
        ]:
            with self.subTest(header=header):
                original.write_text("---\nBaseline: ignored\n---\n# Demo\n" + header, encoding="utf-8")
                rows, _ = self.adapter.delivery_inventory()
                row = rows[0][0]
                self.assertEqual({k: v for k, v in row.items() if k.startswith("playBuild")}, expected)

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

    def test_narrative_and_round_bound_images(self):
        vision = self.root / "game-workflow/vision.md"
        vision.write_text("---\ntitle: Editorial metadata\n---\n# Vision\n> **Reader:** Developers.\n\n"
                          "<!-- internal\nDraft instructions.\n-->\n"
                          "~~~~md\n```\nThis is example prose.\n~~~~\n"
                          "## Product\nA player explores a dangerous world.\n\n"
                          "## Gameplay\n- Combat: Learn enemy patterns.\n", encoding="utf-8")
        folder = self.root / "deliveries/reviews/T-002-feedback"
        first = folder / "r1/review.md"
        second = folder / "r2/review.md"
        second.parent.mkdir()
        png = b"\x89PNG\r\n\x1a\nexample"
        (first.parent / "one.png").write_bytes(png + b"1")
        (second.parent / "two.png").write_bytes(png + b"2")
        first.write_text("# Review\n## Historical concepts\n[Concept](one.png)\n", encoding="utf-8")
        second.write_text("# Review\n## Materials\n<!-- gamecaden:overview-image -->\n[Current screenshot](two.png)\n", encoding="utf-8")
        summary = self.adapter.summary()
        self.assertEqual(summary["narrative"]["vision"]["text"], "A player explores a dangerous world.")
        self.assertTrue(summary["narrative"]["systems"])
        rows = {row["meta"]["round"]: row for row in summary["sections"]["deliveries"]}
        self.assertIsNone(rows["r1"]["image"])
        image = rows["r2"]["image"]
        self.assertEqual(image["label"], "Current screenshot")
        self.assertEqual(self.adapter.media(image["id"], summary["revision"]), (png + b"2", "image/png"))
        again = self.adapter.summary()
        self.assertEqual(again["revision"], summary["revision"])
        self.assertEqual(again["sections"]["deliveries"][-1]["image"], image)
        (second.parent / "two.png").write_bytes(png + b"changed")
        with self.assertRaises(SourceError):
            self.adapter.media(image["id"], summary["revision"])
        second.write_text("# Review\n<!-- gamecaden:overview-image -->\n[Outside](../../../../../../outside.png)\n[Remote](https://example.com/a.png)\n", encoding="utf-8")
        self.assertIsNone(next(row for row in self.adapter.summary()["sections"]["deliveries"] if row["meta"]["round"] == "r2")["image"])

    def test_round_references_use_only_visible_exact_registered_paths(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        roadmap.write_text(
            "# Plan\n## History\n### Current goal\nAn old goal.\n### Next step\n[Old](tasks/T-001-copy.md)\n"
            "## Current stage · M3\n### Current goal\nTest a crossing.\n"
            "### Next step\nSee <!-- [old](tasks/T-001-copy.md) --> `[code](tasks/T-001-copy.md)`\n"
            "[input](tasks/T-002-feedback.md#acceptance-ab), "
            "[again](./tasks/T-002-feedback.md), [remote](https://example.com/tasks/T-001-copy.md) "
            "and [unknown](archive/T-001-copy.md).\n", encoding="utf-8")
        summary = self.adapter.summary()
        objective = summary["narrative"]["objective"]
        self.assertEqual((objective["stage"], objective["text"]), ("M3", "Test a crossing."))
        work = {row["meta"].get("id"): row for row in summary["sections"]["work"]}
        self.assertEqual(objective["work_ids"], [work["T-002"]["id"]])
        self.assertNotIn("_links", objective)
        self.assertIn("B 尚需检查", work["T-002"]["excerpt"])
        self.assertEqual(work["T-002"]["status"], "active")

    def test_current_stage_scopes_next_links_without_hiding_game_titles(self):
        path = self.root / "game-workflow/roadmap.md"
        original = ("# Historical strategy game\n## S1\n### Next step\n[Old](tasks/T-001-copy.md)\n"
                    "## 当前阶段 · 历史展馆\n### 当前目标\n检查门厅。\n"
                    "### 下一步\n请看 [门厅](tasks/T-002-feedback.md)。\n"
                    "## Later\n### Next step\nDo not combine this work.\n")
        path.write_text(original, encoding="utf-8")
        goal = self.adapter.summary()["narrative"]["objective"]
        self.assertEqual(goal["stage"], "历史展馆")
        self.assertEqual(goal["next"]["text"], "请看 门厅。")
        path.write_text(original + "## Current phase: Forest\n### Current goal\nExplore the path.\n",
                        encoding="utf-8")
        ambiguous = self.adapter.summary()["narrative"]
        self.assertIsNone(ambiguous["objective"])
        self.assertTrue(ambiguous["parallel_tracks"])

    def test_work_excerpt_is_bounded_and_does_not_promote_prose(self):
        path = self.root / "game-workflow/tasks/T-002-feedback.md"
        header = path.read_text(encoding="utf-8").split("\n---\n")[0] + "\n---\n"
        path.write_text(header + "# Test\n## S3 当前安排 · 2025\n已实施，仍需复核。\n"
                        "## 历史\n### 当前结论\n已关闭。\n" + "x" * 40000, encoding="utf-8")
        row = next(x for x in self.adapter.summary()["sections"]["work"] if x["meta"].get("id") == "T-002")
        self.assertEqual(row["excerpt"], "已实施，仍需复核。")
        self.assertEqual(row["status"], "active")
        self.assertNotIn("awaiting_feedback", row["meta"].get("extensions", {}))

    def test_current_objective_conditions_and_roadmap_evidence(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        roadmap.write_text(
            "# Roadmap\n## Current delivery objective\nMake the arena playable.\n"
            "### Completion conditions\n- [x] Start a run.\n- [ ] Check [input](input.md).\n"
            "## Other work\n- [ ] An unrelated checkbox.\n"
            "## Next step\nReview the input with the player.\n"
            "| Product outcome | Evidence and next condition | Record |\n| --- | --- | --- |\n"
            "| Arena combat | Candidate verified; feel remains unreviewed. | [Work](work.md) |\n"
            "| Player movement | Missing controller evidence. | [Work](work.md) |\n", encoding="utf-8")
        narrative = self.adapter.summary()["narrative"]
        objective = narrative["objective"]
        self.assertEqual(objective["text"], "Make the arena playable.")
        self.assertEqual(objective["conditions"], [{"text": "Start a run.", "checked": True},
                                                   {"text": "Check input.", "checked": False}])
        self.assertEqual(objective["next"]["text"], "Review the input with the player.")
        self.assertEqual([row["kind"] for row in narrative["systems"][:2]], ["record", "record"])
        self.assertIn("unreviewed", narrative["systems"][0]["text"])
        self.assertIn("Missing controller evidence", narrative["systems"][1]["text"])
        self.assertEqual(narrative["systems"][0]["source_role"], "roadmap")

    def test_chinese_current_delivery_and_evidence_table(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        roadmap.write_text("# 路线\n本轮交付面向一场可训练的冒险。\n\n"
                           "| 产品成果 | 当前依据与下一条件 | 维护记录 |\n| --- | --- | --- |\n"
                           "| 玩家可以训练 | 已有候选验证，手感仍待确认。 | [记录](work.md) |\n", encoding="utf-8")
        narrative = self.adapter.summary()["narrative"]
        self.assertEqual(narrative["objective"]["text"], "本轮交付面向一场可训练的冒险。")
        self.assertEqual(narrative["systems"][0]["kind"], "record")
        self.assertIn("仍待确认", narrative["systems"][0]["text"])

    def test_explicit_progress_does_not_invent_a_goal_or_pick_one_of_several_tracks(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        original = "# 路线\n## 当前推进与欠项\n- **当前推进**：上一阶段已完成。\n- **进行中**：地形测试。\n"
        roadmap.write_text(original, encoding="utf-8")
        narrative = self.adapter.summary()["narrative"]
        self.assertIsNone(narrative["objective"])
        self.assertEqual(narrative["progress"]["text"], "地形测试。")
        self.assertTrue(narrative["progress"]["source_id"])
        roadmap.write_text(original + "- **进行中**：角色测试。\n", encoding="utf-8")
        self.assertNotIn("progress", self.adapter.summary()["narrative"])
        roadmap.write_text(original + "\n## Current goal\nCheck the route.\n", encoding="utf-8")
        narrative = self.adapter.summary()["narrative"]
        self.assertNotIn("progress", narrative)
        self.assertEqual(narrative["objective"]["text"], "Check the route.")

    def test_unsafe_or_historical_optional_images_are_ignored(self):
        report = self.root / "deliveries/reviews/T-002-feedback/r1/review.md"
        (report.parent / "old.png").write_bytes(b"\x89PNG\r\n\x1a\nold")
        for body in ("## Screenshot\n[Screenshot](https://[broken/a.png)\n",
                     "## Previous deliveries\n### Gameplay screenshot\n[Screenshot](old.png)\n",
                     "## Current\n<!-- gamecaden:overview-image -->\n[Image](missing.png)\n"
                     "## Screenshot\n[Screenshot](old.png)\n"):
            report.write_text("# Review\n" + body, encoding="utf-8")
            self.assertIsNone(self.adapter.summary()["sections"]["deliveries"][0]["image"])

    def test_fenced_samples_and_negative_evidence_do_not_become_results(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        roadmap.write_text("# Roadmap\n## Current objective\nBuild the arena.\n"
                           "```\n- [x] Example only.\n## Next step\nExample only.\n```\n"
                           "```\n| Product outcome | Evidence |\n| --- | --- |\n| Example | verified |\n```\n"
                           "| Product outcome | Evidence |\n| --- | --- |\n"
                           "| Arena | No evidence yet; runtime is unverified. |\n", encoding="utf-8")
        narrative = self.adapter.summary()["narrative"]
        self.assertEqual(narrative["objective"]["conditions"], [])
        self.assertIsNone(narrative["objective"]["next"])
        self.assertEqual(narrative["systems"][0]["kind"], "record")
        self.assertIn("unverified", narrative["systems"][0]["text"])
        self.assertEqual(narrative["systems"][0]["title"], "Arena")

    def test_wide_capture_precedes_comparison_and_stale_report_rejected(self):
        report = self.root / "deliveries/reviews/T-002-feedback/r1/review.md"
        png = b"\x89PNG\r\n\x1a\n"
        (report.parent / "compare.png").write_bytes(png + b"comparison")
        (report.parent / "wide.png").write_bytes(png + b"wide")
        report.write_text("# Review\nScope: A playable encounter, original task is linked.\n"
                          "## Materials\n[Gameplay comparison](compare.png)\n[Wide screenshot](wide.png)\n", encoding="utf-8")
        summary = self.adapter.summary()
        row = summary["sections"]["deliveries"][0]
        self.assertEqual(row["summary"], "A playable encounter")
        self.assertEqual(row["image"]["label"], "Wide screenshot")
        with patch.object(self.adapter.model, "check_snapshot", wraps=self.adapter.model.check_snapshot) as check:
            self.assertEqual(self.adapter.media(row["image"]["id"], summary["revision"])[0], png + b"wide")
            self.assertEqual(check.call_count, 1)
        report.write_text("# Changed\n", encoding="utf-8")
        with self.assertRaises(SourceError):
            self.adapter.media(row["image"]["id"], summary["revision"])

    def test_spec_system_table_and_plain_identifiers(self):
        self.assertEqual(clean_text("**Combat** `Player_Sim` 2*3 ~offset~ foo_bar"),
                         "Combat Player_Sim 2*3 ~offset~ foo_bar")
        spec = self.root / "game-workflow/spec/index.md"
        spec.write_text("# Spec\n| System | Recorded status | Gap |\n| --- | --- | --- |\n"
                        "| `Player_Sim` | Candidate verified. | Controller unreviewed. |\n"
                        "| Crafting | No evidence yet. | Input pending. |\n", encoding="utf-8")
        systems = self.adapter.summary()["narrative"]["systems"]
        self.assertEqual(systems[0]["title"], "Player_Sim")
        self.assertEqual(systems[0]["source_role"], "spec")
        self.assertEqual(systems[0]["kind"], "record")
        self.assertIn("Controller unreviewed", systems[0]["gap"])
        self.assertEqual(systems[1]["kind"], "record")
        self.assertNotIn("outcome", self.adapter.summary()["narrative"])

    def test_goal_progress_includes_conditions_beyond_the_preview(self):
        roadmap = self.root / "game-workflow/roadmap.md"
        checks = [f"- [x] Tested route {index}" for index in range(9)] + ["- [ ] Play final route"]
        roadmap.write_text("# Roadmap\n## Current goal\nComplete the route.\n" + "\n".join(checks),
                           encoding="utf-8")
        goal = self.adapter.summary()["narrative"]["objective"]
        self.assertEqual((goal["conditions_met"], goal["condition_count"]), (9, 10))
        self.assertEqual(len(goal["conditions"]), 8)

    def test_milestone_judgment_is_not_plan_and_assessment_is_sourced(self):
        path = self.root / "game-workflow/roadmap.md"
        path.write_text("# Roadmap\n## Milestones\n"
                        "| 里程碑 | 成果定义 | 必要出口与原依据 | 当前判断及欠项 |\n| --- | --- | --- | --- |\n"
                        "| <a id=\"m1\"></a>M1 Explore | Finish combat | Old checks | Candidate; review pending. |\n"
                        "## Current overall assessment and gaps\nThe build needs human review.\n"
                        "## Sources\nNot assessment.\n", encoding="utf-8")
        summary = self.adapter.summary()
        item = summary["narrative"]["systems"][0]
        self.assertEqual((item["title"], item["text"], item["kind"]), ("M1 Explore", "Candidate; review pending.", "record"))
        self.assertEqual(item["plan"], "Finish combat")
        self.assertEqual(summary["narrative"]["assessment"][0]["text"], "The build needs human review.")
        self.assertEqual(item["source_id"], summary["narrative"]["assessment"][0]["source_id"])

    def test_external_source_is_readable_but_not_a_counted_asset(self):
        workspace = self.root / "game-workflow/workspace.yaml"
        content = workspace.read_text(encoding="utf-8")
        content = content.replace("default_task_source:", "- id: external-ledger\n  role: asset-ledger\n  kind: file\n  path: external-ledger.json\n  owner: project\n  format: external\ndefault_task_source:")
        workspace.write_text(content, encoding="utf-8")
        original = self.root / "game-workflow/external-ledger.json"
        original.write_text('{"description":"original ledger"}', encoding="utf-8")
        self.adapter = OverviewSources(workspace, self.root / "deliveries")
        snapshot = self.adapter.summary()
        row = next(row for row in snapshot["sections"]["external_sources"] if row["meta"]["role"] == "asset-ledger")
        self.assertFalse(any(row["id"] == item["id"] for item in snapshot["sections"]["assets"]))
        diagnostic = next(item for item in snapshot["diagnostics"] if item.get("source_id") == row["id"])
        self.assertEqual(diagnostic["code"], "unsupported_format")
        self.assertEqual(self.adapter.read(row["id"], snapshot["revision"])["text"], original.read_text(encoding="utf-8"))
        self.assertTrue(row["meta"]["readable"])
        duplicate = workspace.read_text(encoding="utf-8").replace(
            "default_task_source:", "- id: later-alias\n  role: notes\n  kind: file\n  path: external-ledger.json\n  owner: project\n  format: external\ndefault_task_source:")
        workspace.write_text(duplicate, encoding="utf-8")
        duplicate_snapshot = OverviewSources(workspace, self.root / "deliveries").summary()
        self.assertEqual([item["meta"]["role"] for item in duplicate_snapshot["sections"]["external_sources"] if item["path"].endswith("external-ledger.json")], ["asset-ledger"])
        self.assertTrue(any(item["code"] == "ambiguous_ref" for item in duplicate_snapshot["diagnostics"]))
        workspace.write_text(content, encoding="utf-8")
        self.adapter = OverviewSources(workspace, self.root / "deliveries")
        snapshot = self.adapter.summary()
        row = next(row for row in snapshot["sections"]["external_sources"] if row["meta"]["role"] == "asset-ledger")
        original.write_text("{}", encoding="utf-8")
        with self.assertRaises(SourceError):
            self.adapter.read(row["id"], snapshot["revision"])
        for content, reason in ((b"{\x00}", "invalid_text"), (b"\xff", "invalid_encoding")):
            original.write_bytes(content)
            read_bytes = Path.read_bytes
            def bounded_only(path):
                if path == original:
                    raise AssertionError("external materialized by Path.read_bytes")
                return read_bytes(path)
            with patch.object(Path, "read_bytes", bounded_only):
                bad = next(item for item in self.adapter.summary()["sections"]["external_sources"] if item["meta"]["role"] == "asset-ledger")
            self.assertFalse(bad["meta"]["readable"])
            self.assertEqual(bad["meta"]["unavailable_reason"], reason)
        original.write_bytes(b"x" * 64)
        with patch("overview_sources.MAX_EXTERNAL_BYTES", 32):
            too_large = next(item for item in self.adapter.summary()["sections"]["external_sources"] if item["meta"]["role"] == "asset-ledger")
        self.assertEqual(too_large["meta"]["unavailable_reason"], "too_large")
        original.unlink()
        missing = next(item for item in self.adapter.summary()["sections"]["external_sources"] if item["meta"]["role"] == "asset-ledger")
        self.assertFalse(missing["meta"]["readable"])
        self.assertEqual(missing["meta"]["unavailable_reason"], "missing")

    def test_historical_milestones_do_not_override_current(self):
        path = self.root / "game-workflow/roadmap.md"
        path.write_text("# Roadmap\n## Historical milestones\n### Systems\n"
                        "| Milestone | Recorded status |\n| --- | --- |\n| Old | verified |\n"
                        "## Current milestones\n| Milestone | Recorded status |\n| --- | --- |\n"
                        "| Current | Candidate pending review. |\n", encoding="utf-8")
        systems = self.adapter.summary()["narrative"]["systems"]
        self.assertEqual(systems[0]["title"], "Current")
        self.assertFalse(any(row["title"] == "Old" for row in systems))

    def test_planned_status_escaped_pipe_and_empty_judgment(self):
        path = self.root / "game-workflow/roadmap.md"
        path.write_text("# Roadmap\n| Milestone | Expected outcome | Current judgment |\n| --- | --- | --- |\n"
                        "| M1 | Enter \\| leave | Verified with limits. |\n| M2 | Train | — |\n"
                        "\n| Milestone | Expected outcome | Expected status after launch |\n| --- | --- | --- |\n"
                        "| M3 | Explore | Will be verified. |\n", encoding="utf-8")
        rows = self.adapter.summary()["narrative"]["systems"]
        self.assertEqual((rows[0]["plan"], rows[0]["text"], rows[0]["kind"]), ("Enter | leave", "Verified with limits.", "record"))
        self.assertEqual((rows[1]["text"], rows[1]["kind"]), ("Train", "scope"))
        self.assertEqual((rows[2]["text"], rows[2]["kind"]), ("Explore", "scope"))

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

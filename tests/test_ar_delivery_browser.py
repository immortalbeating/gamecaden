"""A prepared overview opens one mixed AR queue, then a fresh process reads the replies."""
from argparse import Namespace
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave


PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
sys.path.insert(0, str(PACKAGE / "scripts"))


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Optional Playwright environment required")
class RoundDeliveryBrowser(unittest.TestCase):
    def test_overview_submit_and_resume(self):
        from playwright.sync_api import expect, sync_playwright
        from overview_entry import CURRENT_PLATFORM, OverviewServer, OverviewSession, PreparedEntry, prepare
        from test_workflow_overview_entry import REPORT, free_port
        import review_entry

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve() / "project"
        shutil.copytree(PACKAGE / "examples/v1/project", root)
        report = root / REPORT
        original_report = report.read_bytes()
        audio = root / "cue.wav"
        with wave.open(str(audio), "wb") as out:
            out.setparams((1, 2, 8000, 0, "NONE", ""))
            out.writeframes(b"\x01\x00" * 1200)
        cue_hash = hashlib.sha256(audio.read_bytes()).hexdigest()
        manifest = {"schema": "gamecaden.review-manifest.v1",
                    "review": {"id": "T-002-feedback", "round": 1, "baseline": {"label": "fixture-r1"},
                               "language": "en"},
                    "items": [{"id": "cue", "title": "Warning cue", "candidates": [
                        {"id": "mix-1", "media": {"kind": "audio", "url": "cue.wav", "sha256": cue_hash},
                         "source": {"path": "cue.wav", "sha256": cue_hash}}]}]}
        (root / "media.json").write_text(json.dumps(manifest), encoding="utf-8")

        def command(*args):
            completed = subprocess.run([sys.executable, "-B", "-X", "utf8",
                                        str(PACKAGE / "scripts/review_entry.py"), *map(str, args)],
                                       capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            return json.loads(completed.stdout)

        entry = root / "deliveries/entries/round-one"
        command("prepare", "--root", root, "--report", REPORT, "--manifest", "media.json",
                "--entry", entry, "--port", free_port())
        prepared_sha = hashlib.sha256((entry / "review-manifest.json").read_bytes()).hexdigest()
        service = subprocess.Popen([sys.executable, "-B", str(entry / "review_entry.py"),
                                    "serve", "--entry", str(entry)],
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(service.wait, 5)
        self.addCleanup(service.terminate)
        config, _, config_sha = review_entry.read_config(entry)
        deadline = time.monotonic() + 8
        while not review_entry.health(config, config_sha):
            if time.monotonic() > deadline:
                self.fail("The prepared review entry did not become available")
            time.sleep(.05)

        targets = {"schema": "gamecaden.overview-targets.v1", "review": [{
            "id": "round-one", "title": "Round one", "current": True, "report": REPORT, "baseline": "fixture-r1",
            "entry": entry.relative_to(root).as_posix(), "manifest_sha256": prepared_sha}]}
        (root / "targets.json").write_text(json.dumps(targets), encoding="utf-8")
        result = prepare(Namespace(root=root, entry="deliveries/entries/overview", delivery_root="deliveries",
                                   workspace="game-workflow/workspace.yaml", targets="targets.json",
                                   port=free_port(), language="zh-CN", platform=CURRENT_PLATFORM))
        overview = OverviewServer(OverviewSession(PreparedEntry(result["entry"])))
        thread = threading.Thread(target=overview.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(overview.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(overview.shutdown)
        scope_args = ("--root", root, "--report", REPORT)
        self.assertEqual(command("feedback", *scope_args, "--pending")["submissions"], [])

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                overview_page = browser.new_page()
                overview_page.goto(f"http://127.0.0.1:{overview.server_port}/")
                expect(overview_page.get_by_role("group", name="总览视图")).to_be_visible()
                expect(overview_page.locator(".review-baseline")).to_contain_text("fixture-r1")
                expect(overview_page.locator(".daily-row")).to_contain_text("1 个素材条目")
                overview_page.locator("[data-level=full]").click()
                expect(overview_page.locator(".check-heading small")).to_have_text("fixture-r1")
                overview_page.locator("[data-level=simple]").click()
                with overview_page.expect_popup() as opened:
                    overview_page.get_by_role("button", name="审阅本轮", exact=True).click()
                review = opened.value
                review.set_default_timeout(8000)
                expect(review.locator('[data-level=simple]')).to_have_attribute('aria-pressed', 'true')
                review.locator('[data-level=full]').click()
                review.locator("[data-index]").filter(has_text="How should the two consumers be reported?").click()
                choice = review.locator("[data-act=question-option]")
                choice.first.check()
                expected_option = review.locator('[data-act=question-option]:checked + span').inner_text()
                review.locator("[data-index]").filter(has_text="Warning cue").click()
                review.locator("[data-act=note]:enabled").fill("Hard to hear during combat.")
                review.locator("[data-act=submit-round]").click()
                expect(review.locator(".round-status")).to_contain_text("Submitted")
                # A new invocation restores from the owning report, without the browser or its drafts.
                view = command("feedback", *scope_args, "--pending")
                self.assertEqual(len(view["submissions"]), 1)
                receipt = view["submissions"][0]
                rows = {row["itemId"]: row for row in receipt["feedback"]["entries"]}
                self.assertEqual(set(rows), {"01", "cue"})
                self.assertEqual(rows["01"]["answer"], {"kind": "choose", "option": expected_option})
                self.assertEqual(rows["cue"]["note"], "Hard to hear during combat.")
                self.assertIsNone(rows["cue"]["decision"])
                self.assertEqual(rows["cue"]["candidateId"], "mix-1")

                resolved = command("resolve", *scope_args, "--submission", receipt["submissionId"],
                                   "--item", "01", "--result", "Continue the existing consumer check",
                                   "--work", "T-002", "--revision", view["revision"])
                self.assertEqual(resolved["submissions"][0]["handling"]["01"]["work"], "T-002")
                pending = command("feedback", *scope_args, "--pending")["submissions"]
                self.assertEqual(pending[0]["pending"], ["cue"])
                review.reload()
                history = review.locator("[data-round-history]")
                history.locator("summary").click()
                expect(history).to_contain_text("T-002")
                expect(history).to_contain_text("Hard to hear during combat.")
                self.assertEqual(report.read_bytes(), original_report)
            finally:
                browser.close()

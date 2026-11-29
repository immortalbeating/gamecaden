"""Optional Chromium regression for the actual prepared, source-backed home page."""
import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from argparse import Namespace

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
sys.path.insert(0, str(PACKAGE / "scripts"))


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Optional Playwright environment required")
class OverviewHomeBrowser(unittest.TestCase):
    def test_bound_round_first_screen_and_text_fallback(self):
        from playwright.sync_api import Error, expect, sync_playwright
        from overview_entry import CURRENT_PLATFORM, OverviewServer, OverviewSession, PreparedEntry, prepare
        from test_workflow_overview_entry import REPORT, free_port
        import review_entry
        import yaml

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve() / "project"
        shutil.copytree(PACKAGE / "examples/v1/project", root)
        workspace = root / "game-workflow/workspace.yaml"
        mapping = yaml.safe_load(workspace.read_text(encoding="utf-8"))
        mapping["sources"] = [source for source in mapping["sources"] if source["role"] != "asset-ledger"]
        mapping["sources"].append({"id":"dock-ledger", "role":"asset-ledger", "kind":"file",
                                   "path":"dock.json", "owner":"project", "format":"external"})
        workspace.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
        (workspace.parent / "dock.json").write_text('{"boat": "accepted for comparison"}', encoding="utf-8")
        (workspace.parent / "roadmap.md").write_text(
            "# Route\n\n| 里程碑 | 成果定义 | 承接工作 | 当前判断及欠项 |\n|---|---|---|---|\n"
            "| M1 · Ferry | Offer two crossings | Dock team | The second crossing awaits a playtest. |\n",
            encoding="utf-8")
        (root / "game-workflow/vision.md").write_text(
            "# Vision\n\n> **Reader:** internal documentation.\n\n## Player experience\n\n"
            "Read the current and find a route home.\n", encoding="utf-8")
        report = root / REPORT
        shutil.copyfile(PACKAGE / "examples/v1/review-entry/media/sample.png", report.parent / "round.png")
        report.write_text(
            "# Ferry crossing\n\nScope: Night crossing\n\n"
            "![Current crossing](round.png) <!-- gamecaden:overview-image -->\n\n"
            "## Try this <!-- gamecaden:playtest:experience -->\n- Follow the lantern.\n", encoding="utf-8")
        declaration = {"schema": "gamecaden.overview-targets.v1",
                       "play": [{"id": "crossing", "kind": "web", "title": "This build", "baseline": "crossing-r1",
                                 "url": "http://127.0.0.1:4173/", "report": REPORT, "current": True}]}
        review_dir = root / "deliveries/entries/review"
        manifest = {"schema": "gamecaden.review-manifest.v1", "review": {"id": "crossing", "language": "en"},
                    "items": [{"id": item, "title": item, "candidates": [
                        {"id": "v1", "media": {"kind": "data", "fields": {"Route": item}}}
                    ]} for item in ["Archive", "Lantern"]]}
        (root / "review.json").write_text(json.dumps(manifest), encoding="utf-8")
        review_entry.prepare(Namespace(root=root, manifest=root / "review.json", entry=review_dir,
                                       port=free_port(), idle_seconds=45, platform=CURRENT_PLATFORM))
        manifest_sha = hashlib.sha256((review_dir / "review-manifest.json").read_bytes()).hexdigest()
        declaration["review"] = [
            {"id": item, "title": item, "entry": "deliveries/entries/review", "item": item, "candidate": "v1",
             "current": item == "Lantern", "report": REPORT, "manifest_sha256": manifest_sha}
            for item in ["Archive", "Lantern"]]
        service = subprocess.Popen([sys.executable, "-B", str(review_dir / "review_entry.py"),
                                    "serve", "--entry", str(review_dir)],
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(service.wait, 5)
        self.addCleanup(service.terminate)
        config, _, sha = review_entry.read_config(review_dir)
        deadline = time.monotonic() + 5
        while not review_entry.health(config, sha):
            if time.monotonic() >= deadline:
                self.fail("The temporary review service did not become ready")
            time.sleep(.05)
        (root / "targets.json").write_text(json.dumps(declaration), encoding="utf-8")
        result = prepare(Namespace(root=root, entry="deliveries/entries/overview", delivery_root="deliveries",
                                   workspace="game-workflow/workspace.yaml", targets="targets.json",
                                   port=free_port(), language="en", platform=CURRENT_PLATFORM))
        server = OverviewServer(OverviewSession(PreparedEntry(result["entry"])))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest("Optional Chromium unavailable: " + str(exc))
            try:
                page = browser.new_page(viewport={"width": 1487, "height": 1058})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                card = page.locator(".delivery-card")
                expect(card.get_by_role("heading", name="Ferry crossing")).to_be_visible()
                expect(page.locator("main")).not_to_contain_text("internal documentation")
                expect(card).to_contain_text("Follow the lantern.")
                image = card.get_by_role("img", name="Current crossing")
                image.evaluate("(img) => img.decode()")
                picture, focus = image.bounding_box(), card.locator(".delivery-focus").bounding_box()
                self.assertLessEqual(picture["x"] + picture["width"], focus["x"] + 1)
                picker = page.locator("aside .review-picker")
                picker.locator("summary").click()
                for item, action in [("Archive", picker.get_by_role("button", name="Archive")),
                                     ("Lantern", card.get_by_role("button", name="Review this round"))]:
                    with page.expect_popup() as opened:
                        action.click()
                    review_page = opened.value
                    expect(review_page.locator(".item-title")).to_have_text(item)
                    self.assertIn("candidate=v1", review_page.url)
                    review_page.close()
                picker.locator("summary").click()
                item = page.locator(".home-item").filter(has_text="M1 · Ferry")
                expect(item).to_contain_text("The second crossing awaits a playtest.")
                item.get_by_text("Expected outcome", exact=True).click()
                expect(item.get_by_text("Offer two crossings", exact=True)).to_be_visible()
                page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True).click()
                expect(page.get_by_role("heading", name="Original asset ledgers")).to_be_visible()
                page.locator("main > .original-sources").get_by_role("button", name="dock-ledger").click()
                expect(page.locator("pre.source")).to_contain_text("accepted for comparison")
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                for width, height in [(754, 480), (360, 480)]:
                    page.set_viewport_size({"width": width, "height": height})
                    self.assertLess(image.bounding_box()["y"], height - 30)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                card.get_by_role("link", name="Delivery details").click()
                expect(page.locator("main")).to_contain_text(REPORT)
                page.locator("nav").get_by_role("button", name="Overview").click()
                (report.parent / "round.png").unlink()
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")) as refreshed:
                    page.get_by_role("button", name="Refresh snapshot").click()
                self.assertEqual(refreshed.value.status, 200)
                expect(page.locator("#notice")).to_have_text("Snapshot refreshed.")
                expect(card.locator("img")).to_have_count(0)
                expect(card.get_by_role("button", name="Play this build")).to_be_visible()
                self.assertEqual(errors, [])
            finally:
                browser.close()

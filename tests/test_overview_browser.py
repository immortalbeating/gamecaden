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
                # A late source response must not replace a newer navigation.
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/source')) {
                            await new Promise(resolve => { window.releaseSource = () => { window.fetch = original; resolve(); }; });
                        }
                        return response;
                    };
                }""")
                page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True).click()
                page.locator("main > .original-sources").get_by_role("button", name="dock-ledger").click()
                page.wait_for_function("() => window.releaseSource !== undefined")
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                page.evaluate("() => window.releaseSource()")
                page.wait_for_timeout(200)
                expect(card.get_by_role("heading", name="Ferry crossing")).to_be_visible()
                # A refresh may finish while another button is pressed.
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/refresh')) {
                            await new Promise(resolve => { window.releaseRefresh = () => { window.fetch = original; resolve(); }; });
                        }
                        return response;
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseRefresh !== undefined")
                assets_button = page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True)
                box = assets_button.bounding_box()
                page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                page.mouse.down()
                page.evaluate("() => window.releaseRefresh()")
                page.wait_for_timeout(100)
                page.mouse.up()
                expect(page.get_by_role("heading", name="Original asset ledgers")).to_be_visible()
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                # A late refresh must not close a detail opened while it was in flight.
                page.evaluate("""() => {
                    const original = window.fetch; delete window.releaseRefresh;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/refresh'))
                            await new Promise(resolve => { window.releaseRefresh = () => { window.fetch = original; resolve(); }; });
                        return response;
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseRefresh !== undefined")
                page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True).click()
                page.locator("main > .original-sources").get_by_role("button", name="dock-ledger").click()
                expect(page.locator("pre.source")).to_contain_text("accepted for comparison")
                page.evaluate("() => window.releaseRefresh()")
                page.wait_for_timeout(100)
                expect(page.locator("pre.source")).to_contain_text("accepted for comparison")
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                # Refresh between source pointerdown/up must not cancel the new source request.
                page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True).click()
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/refresh')) {
                            const body = await response.json(); body.generated_at = '2031-01-01T00:00:00Z';
                            await new Promise(resolve => { window.releaseRaceRefresh = resolve; });
                            return new Response(JSON.stringify(body), {status: response.status, headers: response.headers});
                        }
                        if (String(args[0]).startsWith('/api/source')) {
                            await new Promise(resolve => { window.releaseRaceSource = resolve; });
                            window.fetch = original;
                        }
                        return response;
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseRaceRefresh !== undefined")
                source_button = page.locator("main > .original-sources").get_by_role("button", name="dock-ledger")
                box = source_button.bounding_box()
                page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                page.mouse.down()
                page.evaluate("() => window.releaseRaceRefresh()")
                page.wait_for_timeout(100)
                page.mouse.up()
                page.wait_for_function("() => window.releaseRaceSource !== undefined")
                expect(page.locator("#snapshot")).to_contain_text("2031")
                page.evaluate("() => window.releaseRaceSource()")
                expect(page.locator("pre.source")).to_contain_text("accepted for comparison")
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                # Keyboard activation remains valid while a delayed refresh completes.
                page.evaluate("""() => {
                    const original = window.fetch; delete window.releaseRefresh;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/refresh'))
                            await new Promise(resolve => { window.releaseRefresh = () => { window.fetch = original; resolve(); }; });
                        return response;
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseRefresh !== undefined")
                assets_button = page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True)
                assets_button.focus()
                page.keyboard.down("Space")
                page.evaluate("() => window.releaseRefresh()")
                page.wait_for_timeout(100)
                page.keyboard.up("Space")
                expect(page.get_by_role("heading", name="Original asset ledgers")).to_be_visible()
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                # A held old target must not launch a replacement in a newer snapshot.
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.launchCount = 0;
                    window.fetch = async (...args) => {
                        if (String(args[0]).startsWith('/api/launch')) window.launchCount++;
                        const response = await original(...args);
                        if (!String(args[0]).startsWith('/api/refresh')) return response;
                        const body = await response.json();
                        body.tools.play[0].fingerprint = 'different-version';
                        await new Promise(resolve => { window.releaseReplacement = resolve; });
                        window.fetch = original;
                        return new Response(JSON.stringify(body), {status: response.status, headers: response.headers});
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseReplacement !== undefined")
                play_button = card.get_by_role("button", name="Play this build")
                box = play_button.bounding_box()
                page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                page.mouse.down()
                page.evaluate("() => window.releaseReplacement()")
                page.wait_for_timeout(100)
                page.mouse.up()
                expect(page.locator("#notice")).to_contain_text("snapshot changed")
                self.assertEqual(page.evaluate("() => window.launchCount"), 0)
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
                with page.expect_popup() as opened:
                    card.get_by_role("button", name="Play this build").click()
                opened.value.close()
                expect(card.get_by_role("button", name="Record feedback for this target")).to_be_visible()
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                expect(card.get_by_role("button", name="Record feedback for this target")).to_be_visible()
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (!String(args[0]).startsWith('/api/refresh')) return response;
                        window.fetch = original;
                        const body = await response.json(); body.tools.play[0].fingerprint = 'different-version';
                        return new Response(JSON.stringify(body), {status:response.status, headers:response.headers});
                    };
                }""")
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
                expect(card.get_by_role("button", name="Record feedback for this target")).to_have_count(0)
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
                expect(card.get_by_role("button", name="Record feedback for this target")).to_have_count(0)
                with page.expect_popup() as opened:
                    card.get_by_role("button", name="Play this build").click()
                opened.value.close()
                card.get_by_role("button", name="Record feedback for this target").click()
                page.locator("#draft-scene").fill("Harbour")
                page.locator("#draft-text").fill("Unsaved observation")
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                expect(page.locator("#draft-text")).to_have_value("Unsaved observation")
                expect(page.locator("#draft-scene")).to_have_value("Harbour")
                page.get_by_role("button", name="Save draft").click()
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                with page.expect_popup() as opened:
                    card.get_by_role("button", name="Play this build").click()
                opened.value.close()
                card.get_by_role("button", name="Record feedback for this target").click()
                expect(page.locator("#draft-text")).to_have_value("Unsaved observation")
                page.locator("#draft-text").fill("Edited observation")
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                expect(page.locator("#draft-text")).to_have_value("Edited observation")
                # A changed target binding cannot overwrite the earlier keyed draft.
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (!String(args[0]).startsWith('/api/refresh')) return response;
                        window.fetch = original;
                        const body = await response.json();
                        body.tools.play[0].fingerprint = 'different-version';
                        return new Response(JSON.stringify(body), {status: response.status, headers: response.headers});
                    };
                }""")
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
                page.get_by_role("button", name="Save draft").click()
                expect(page.locator("#notice")).to_contain_text("snapshot changed")
                self.assertIn("Unsaved observation", page.evaluate("() => localStorage.getItem('gamecaden-overview-drafts-v2')"))
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
                page.evaluate("""() => {
                    window.originalSetItem = Storage.prototype.setItem;
                    Storage.prototype.setItem = () => { throw Error('storage unavailable'); };
                }""")
                page.get_by_role("button", name="Save draft").click()
                expect(page.locator("#notice")).to_contain_text("storage unavailable")
                expect(page.locator("#draft-text")).to_have_value("Edited observation")
                page.evaluate("() => { Storage.prototype.setItem = window.originalSetItem; }")
                page.get_by_role("button", name="Save draft").click()
                page.locator("#draft-text").fill("Saved twice")
                page.get_by_role("button", name="Save draft").click()
                expect(page.locator("#notice")).to_have_text("Draft saved locally.")
                page.get_by_role("navigation").get_by_role("button", name="Issues & feedback").click()
                expect(page.locator(".draft")).to_contain_text("Saved twice")
                page.get_by_role("button", name="Edit draft").click()
                expect(page.locator("#draft-text")).to_have_value("Saved twice")
                page.get_by_role("button", name="← Back").click()
                with page.expect_download() as download:
                    page.get_by_role("button", name="Export JSON").click()
                exported = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
                self.assertEqual(exported["text"], "Saved twice")
                page.get_by_role("button", name="Recorded", exact=True).click()
                expect(page.locator(".draft")).to_have_count(0)
                page.get_by_role("button", name="Local play feedback drafts", exact=True).click()
                expect(page.locator(".draft")).to_contain_text("Saved twice")
                page.evaluate("""() => {
                    const key = 'gamecaden-overview-drafts-v2';
                    const items = JSON.parse(localStorage.getItem(key));
                    window.originalDrafts = JSON.stringify(items);
                    items[0].text = 'changed elsewhere';
                    items.push({key:'unrelated', projectKey:'other', text:'keep'});
                    localStorage.setItem(key, JSON.stringify(items));
                }""")
                page.get_by_role("button", name="Delete draft").click()
                expect(page.locator("#notice")).to_contain_text("snapshot changed")
                self.assertIn("keep", page.evaluate("() => localStorage.getItem('gamecaden-overview-drafts-v2')"))
                page.evaluate("() => localStorage.setItem('gamecaden-overview-drafts-v2', '{broken')")
                page.get_by_role("button", name="Delete draft").click()
                self.assertEqual(page.evaluate("() => localStorage.getItem('gamecaden-overview-drafts-v2')"), "{broken")
                page.evaluate("() => localStorage.setItem('gamecaden-overview-drafts-v2', window.originalDrafts)")
                page.get_by_role("button", name="Delete draft").click()
                expect(page.locator(".draft")).to_have_count(0)
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                # An obsolete source request must not hold back a newer page refresh.
                page.get_by_role("navigation").get_by_role("button", name="Assets", exact=True).click()
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/source'))
                            await new Promise(resolve => { window.releaseObsoleteSource = resolve; });
                        if (String(args[0]).startsWith('/api/refresh')) {
                            const body = await response.json();
                            body.narrative.vision.text = 'Fresh current page';
                            return new Response(JSON.stringify(body), {status:response.status, headers:response.headers});
                        }
                        return response;
                    };
                    window.restoreObsoleteFetch = () => { window.fetch = original; };
                }""")
                page.locator("main > .original-sources").get_by_role("button", name="dock-ledger").click()
                page.wait_for_function("() => window.releaseObsoleteSource !== undefined")
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                expect(page.get_by_text("Fresh current page")).to_be_visible()
                page.evaluate("() => { window.releaseObsoleteSource(); window.restoreObsoleteFetch(); }")
                expect(page.get_by_text("Fresh current page")).to_be_visible()
                # Stable source identity survives updated narrative text and condition counts.
                page.evaluate("""() => {
                    const original = window.fetch; window.fixtureVersion = 1;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (!String(args[0]).startsWith('/api/refresh')) return response;
                        const body = await response.json();
                        body.narrative.vision = {source_id:'vision-stable', text:'Vision version ' + window.fixtureVersion};
                        body.narrative.objective = {source_id:'goal-stable', text:'Goal', conditions_met:window.fixtureVersion,
                            condition_count:2, conditions:[{checked:true,text:'First'},{checked:window.fixtureVersion > 1,text:'Second'}]};
                        await new Promise(resolve => { window.releaseNarrative = resolve; });
                        return new Response(JSON.stringify(body), {status:response.status, headers:response.headers});
                    };
                    window.restoreNarrativeFetch = () => { window.fetch = original; };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseNarrative !== undefined")
                page.evaluate("() => { window.releaseNarrative(); delete window.releaseNarrative; }")
                vision = page.locator("details.opening-fact").filter(has_text="Vision version 1")
                expect(vision).to_be_visible()
                vision.locator("summary").click()
                page.evaluate("() => { window.fixtureVersion = 2; }")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseNarrative !== undefined")
                vision.locator("summary").focus()
                page.evaluate("() => { window.fixtureVersion = 2; window.releaseNarrative(); delete window.releaseNarrative; }")
                updated_vision = page.locator("details.opening-fact").filter(has_text="Vision version 2")
                expect(updated_vision).to_have_attribute("open", "")
                expect(updated_vision.locator("summary")).to_be_focused()
                conditions = page.locator("details.goal-conditions")
                conditions.locator("summary").click()
                page.evaluate("() => { window.fixtureVersion = 1; }")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releaseNarrative !== undefined")
                conditions.locator("summary").focus()
                page.evaluate("() => { window.fixtureVersion = 1; window.releaseNarrative(); delete window.releaseNarrative; }")
                expect(conditions.locator("summary")).to_contain_text("1/2")
                expect(conditions).to_have_attribute("open", "")
                expect(conditions.locator("summary")).to_be_focused()
                page.evaluate("() => window.restoreNarrativeFetch()")
                picker = page.locator("aside .review-picker")
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/refresh')) {
                            await new Promise(resolve => { window.releasePickerRefresh = resolve; });
                            window.fetch = original;
                        }
                        return response;
                    };
                }""")
                page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_function("() => window.releasePickerRefresh !== undefined")
                picker.locator("summary").focus()
                page.keyboard.down("Space")
                page.evaluate("() => window.releasePickerRefresh()")
                page.wait_for_timeout(100)
                page.keyboard.up("Space")
                expect(picker).to_have_attribute("open", "")
                expect(picker.locator("summary")).to_be_focused()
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
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                page.wait_for_timeout(100)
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
                expect(page.locator("main").get_by_role("button", name="View report")).to_have_count(1)
                delivery_url = page.url
                report.write_text(report.read_text(encoding="utf-8").replace("Follow the lantern.", "Follow the updated lantern."), encoding="utf-8")
                with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
                    page.get_by_role("button", name="Refresh snapshot").click()
                expect(page.locator("main")).to_contain_text("Follow the updated lantern.")
                self.assertEqual(page.url, delivery_url)
                page.locator("nav").get_by_role("button", name="Overview").click()
                # Returning to Overview can start a new read. Finish it before removing the fixture.
                image.evaluate("(img) => img.decode()")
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

    def test_localized_launch_notices_and_review_selection(self):
        """Success, reused services, and blocked popups describe the selected target."""
        from playwright.sync_api import Error, expect, sync_playwright

        panel = PACKAGE / "panels/overview"
        snapshot = {
            "language": "zh-CN", "revision": "rev", "token": "token",
            "project": {"id": "sample", "key": "key", "name": "Sample"},
            "sections": {}, "narrative": {},
            "tools": {
                "review": [
                    {"id": "r1", "title": "第一轮", "fingerprint": "f1", "opens_url": True},
                    {"id": "r2", "title": "第二轮", "fingerprint": "f2", "opens_url": True, "current": True},
                ],
                "play": [{"id": "p", "title": "试玩版", "fingerprint": "fp", "current": True}],
                "graph": [{"id": "g", "title": "图谱", "fingerprint": "fg", "opens_url": True, "status": "ready"}],
            },
        }
        calls = []
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest("Optional Chromium unavailable: " + str(exc))
            try:
                page = browser.new_page()
                def respond(route):
                    path = route.request.url.split("?", 1)[0].removeprefix("http://gamecaden.test")
                    if path in ("/", "/index.html", "/app.mjs", "/app.css"):
                        name = "index.html" if path in ("/", "/index.html") else path[1:]
                        types = {"index.html": "text/html", "app.mjs": "text/javascript", "app.css": "text/css"}
                        route.fulfill(status=200, content_type=types[name], body=(panel / name).read_text(encoding="utf-8"))
                    elif path == "/api/overview":
                        route.fulfill(status=200, content_type="application/json", body=json.dumps(snapshot))
                    elif path == "/api/launch":
                        payload = route.request.post_data_json
                        calls.append(payload)
                        if payload["tool"] == "review":
                            result = {"status": "reused", "url": "http://gamecaden.test/review#" + payload["id"],
                                      "message": "Open the bound review manifest and selection."}
                        elif payload["tool"] == "play":
                            result = {"status": "reused", "message": "The process started for this exact target is still running."}
                        else:
                            result = {"status": "opened", "url": "http://gamecaden.test/graph",
                                      "message": "Some registered paths changed. Refresh the index from Lens."}
                        route.fulfill(status=200, content_type="application/json", body=json.dumps(result))
                    else:
                        route.fulfill(status=404, content_type="application/json", body="{}")
                page.route("**/*", respond)
                page.goto("http://gamecaden.test/")
                page.evaluate("""() => { window.open = () => ({closed: false, document: {body: {}}, location: {}, close() {}}); }""")
                picker = page.locator("aside .review-picker")
                picker.locator("summary").click()
                picker.get_by_role("button", name="第一轮").click()
                expect(page.locator("#notice")).to_contain_text("已打开：第一轮。已复用审阅服务。")
                picker.get_by_role("button", name="第二轮").click()
                expect(page.locator("#notice")).to_contain_text("已打开：第二轮。已复用审阅服务。")
                page.evaluate("() => { window.open = () => null; }")
                picker.get_by_role("button", name="第一轮").click()
                notice = page.locator("#notice")
                expect(notice).to_contain_text("未能打开新标签：第一轮")
                expect(notice.get_by_role("link", name="打开请求的页面")).to_have_attribute("href", "http://gamecaden.test/review#r1")
                page.get_by_role("button", name="试玩 · 试玩版").click()
                expect(notice).to_contain_text("仍在运行：试玩版。")
                page.get_by_role("button", name="代码图谱 · 图谱").click()
                expect(notice).to_contain_text("部分登记路径已变化")
                self.assertEqual([call["id"] for call in calls], ["r1", "r2", "r1", "p", "g"])
                snapshot["language"] = "en"
                page.reload()
                page.evaluate("() => { window.open = () => null; }")
                picker = page.locator("aside .review-picker")
                picker.locator("summary").click()
                picker.get_by_role("button", name="第二轮").click()
                expect(notice).to_contain_text("Could not open a new tab for 第二轮")
                expect(notice).to_contain_text("Review service reused.")
            finally:
                browser.close()

    def test_notice_feedback_rebind_and_graph_action_payloads(self):
        """Browser-only anonymous fixture; every request is intercepted locally."""
        from playwright.sync_api import Error, expect, sync_playwright

        panel = PACKAGE / "panels/overview"
        snapshot = {
            "language": "en", "revision": "revision-fixture", "token": "fixture-token",
            "project": {"id": "sample", "key": "sample-key", "name": "Sample"},
            "sections": {"design": [{"id": "design-1", "title": "Design source"}]},
            "narrative": {},
            "tools": {
                "play": [
                    {"id": "a", "title": "Build A", "fingerprint": "fingerprint-a", "current": True,
                     "playtestKey": "a" * 64},
                    {"id": "b", "title": "Build B", "fingerprint": "fingerprint-b", "current": False},
                ],
                "graph": [{"id": "graph-one", "title": "Sample graph", "fingerprint": "graph-fingerprint", "status": "ready"}],
            },
        }
        calls = []
        fingerprints = {"a": "fingerprint-a", "b": "fingerprint-b", "graph-one": "graph-fingerprint"}

        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest("Optional Chromium unavailable: " + str(exc))
            try:
                page = browser.new_page()

                def respond(route):
                    request = route.request
                    path = request.url.split("?", 1)[0].removeprefix("http://gamecaden.test")
                    if path in ("/", "/index.html", "/app.mjs", "/app.css"):
                        name = "index.html" if path in ("/", "/index.html") else path[1:]
                        types = {"index.html": "text/html", "app.mjs": "text/javascript", "app.css": "text/css"}
                        route.fulfill(status=200, content_type=types[name], body=(panel / name).read_text(encoding="utf-8"))
                    elif path == "/api/overview":
                        route.fulfill(status=200, content_type="application/json", body=json.dumps(snapshot))
                    elif path == "/api/launch":
                        payload = request.post_data_json
                        calls.append(payload)
                        route.fulfill(status=200, content_type="application/json", body=json.dumps({
                            "status": "opened", "fingerprint": fingerprints[payload["id"]]}))
                    else:
                        route.fulfill(status=404, content_type="application/json", body="{}")

                page.route("**/*", respond)
                page.goto("http://gamecaden.test/")
                expect(page.get_by_role("link", name="Hint-free playtest link")).to_have_attribute(
                    "href", "/playtest#" + "a" * 64)
                page.get_by_role("navigation").get_by_role("button", name="Design", exact=True).click()
                page.get_by_role("button", name="Play · Build A").click()
                notice = page.locator("#notice")
                expect(notice.get_by_role("button", name="Record feedback for this target · Build A")).to_be_visible()
                page.get_by_role("navigation").get_by_role("button", name="Overview", exact=True).click()
                page.evaluate("""() => {
                    const original = window.fetch;
                    window.fetch = async (...args) => {
                        const response = await original(...args);
                        if (String(args[0]).startsWith('/api/launch') && JSON.parse(args[1].body).id === 'b') {
                            await new Promise(resolve => { window.releaseBuildB = resolve; });
                            window.fetch = original;
                        }
                        return response;
                    };
                }""")
                page.locator("details.versions summary").click()
                page.get_by_role("button", name="Launch Build B").click()
                page.wait_for_function("() => window.releaseBuildB !== undefined")
                page.get_by_role("navigation").get_by_role("button", name="Design", exact=True).click()
                page.evaluate("() => window.releaseBuildB()")
                expect(notice.get_by_role("button", name="Record feedback for this target · Build B")).to_be_visible()
                expect(notice.get_by_role("button", name="Record feedback for this target · Build A")).to_have_count(0)
                notice.get_by_role("button", name="Record feedback for this target · Build B").click()
                expect(page.locator("main")).to_contain_text("Target: Build B")
                page.get_by_role("button", name="Code graph · Sample graph").click()
                page.get_by_role("button", name="Refresh index").click()
                expect(page.locator("#notice")).to_contain_text("opened")
                self.assertEqual(calls, [
                    {"tool": "play", "id": "a", "revision": "revision-fixture"},
                    {"tool": "play", "id": "b", "revision": "revision-fixture"},
                    {"tool": "graph", "id": "graph-one", "revision": "revision-fixture"},
                    {"tool": "graph-refresh", "id": "graph-one", "revision": "revision-fixture"},
                ])
            finally:
                browser.close()

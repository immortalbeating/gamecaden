"""Source-backed workflows in the project overview, without launching a game."""
from argparse import Namespace
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
sys.path.insert(0, str(PACKAGE / "scripts"))
from overview_entry import CURRENT_PLATFORM, OverviewServer, OverviewSession, PreparedEntry, prepare
from test_workflow_overview_entry import free_port


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Playwright is required")
class WorkspaceBrowser(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="panel-workspace-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "project"
        shutil.copytree(PACKAGE / "examples/v1/project", self.root)
        self.wf = self.root / "game-workflow"
        self.targets = {"schema": "gamecaden.overview-targets.v1"}
        self.port = free_port()

    def open_panel(self, language="en", page_name="overview", width=1280, view="full", selected=None):
        from playwright.sync_api import sync_playwright
        (self.root / "targets.json").write_text(json.dumps(self.targets), encoding="utf-8")
        result = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
            delivery_root="deliveries", workspace=None if selected else "game-workflow/workspace.yaml",
            targets="targets.json", port=self.port, language=language, platform=CURRENT_PLATFORM, view=view,
            **(selected or {})))
        self.session = OverviewSession(PreparedEntry(result["entry"]))
        server = OverviewServer(self.session)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch(headless=True)
        self.addCleanup(browser.close)
        context = browser.new_context(viewport={"width": width, "height": 800})
        self.addCleanup(context.close)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        self.addCleanup(self.assertEqual, errors, [])
        page.goto(f"http://127.0.0.1:{self.port}/?page={page_name}")
        page.locator("main h1").wait_for(timeout=7000)
        return page

    def test_single_document_home_has_a_reading_path_without_a_duplicate_section(self):
        from playwright.sync_api import expect
        (self.root / "idea.md").write_text("# Ferry\n\nLight the east pier.", encoding="utf-8")
        page=self.open_panel(width=390,view=None,selected={"document":["idea.md"]})
        expect(page.locator(".daily-copy h1")).to_have_text("Ferry")
        expect(page.locator(".daily-copy")).to_contain_text("Light the east pier.")
        expect(page.locator(".daily-more button").filter(has_text="Design")).to_have_count(0)
        expect(page.locator(".daily-lead [data-tool-action]")).to_have_count(0)
        expect(page.locator("#refresh")).to_be_in_viewport()
        page.locator(".daily-lead .primary").click()
        expect(page.locator("main")).to_contain_text("Light the east pier.")

    def test_simple_home_reuses_sources_and_remembers_its_own_view(self):
        from playwright.sync_api import expect
        from test_workflow_overview_catalog import register_catalog
        register_catalog(self.root, self.targets, older=True)
        (self.wf / 'roadmap.md').write_text(
            '# Demo\n## Current stage · Port\n### Current goal\nFind the pier.\n'
            '- [x] Two boats.\n- [ ] Check navigation.\n### Next step\nTry the ferry.\n', encoding='utf-8')
        page = self.open_panel(view=None)
        expect(page.locator('.daily-copy h1')).to_have_text('Find the pier.')
        expect(page.locator('.daily-next')).to_have_text('Try the ferry.')
        expect(page.locator('.daily-next-label')).to_have_text('Next')
        expect(page.locator('.goal-disclosure')).to_have_count(0)
        expect(page.locator('.daily-row').first).to_contain_text('Check navigation.')
        expect(page.locator('.daily-row .client-note')).to_contain_text('0.1.0')
        expect(page.locator('aside')).to_be_hidden()
        expect(page.locator('#nav')).to_be_hidden()
        self.assertFalse(page.evaluate("performance.getEntriesByType('resource').some(r=>r.name.includes('/api/catalog'))"))
        page.locator('#overview-pages').click()
        expect(page.locator('#nav')).to_be_visible()
        page.locator('[data-level="full"]').click()
        expect(page.locator('.columns')).to_be_visible()
        page.reload()
        expect(page.locator('[data-level="full"]')).to_have_attribute('aria-pressed','true')
        page.locator('[data-level="simple"]').click()
        page.set_viewport_size({'width':390,'height':844})
        expect(page.locator('.daily-lead')).to_be_visible()
        self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        page.reload()
        expect(page.locator('.daily-lead')).to_be_visible()
        page.locator('#overview-pages').click()
        page.get_by_role('navigation').get_by_text('Assets').click()
        expect(page.locator('.catalog-item')).to_have_count(2)
        page.go_back()
        expect(page.locator('.daily-lead')).to_be_visible()

    def test_simple_long_goal_uses_whole_next_sentence_and_deduplicates_actions(self):
        from playwright.sync_api import expect
        (self.wf / "roadmap.md").write_text("# Plan\n## Current stage · Trial\n### Current objective\n"
            + "There are several kinds of material to inspect. "*4 +
            "\n### Next step\nTest the entrance. Record the route.\n", encoding="utf-8")
        self.targets["play"] = [{"id":"play","kind":"web","title":"Live prototype","current":True,
                                 "url":"http://127.0.0.1:4173/test/","baseline":"sample"}]
        page=self.open_panel(view=None)
        expect(page.locator("main h1")).to_have_text("Test the entrance.")
        expect(page.locator(".daily-next")).to_have_text("Record the route.")
        expect(page.locator(".daily-purpose")).to_have_text("Next")
        goal=page.get_by_role("button",name="Current goal")
        expect(goal).to_have_attribute("aria-expanded","false")
        goal.press("Enter")
        expect(page.locator(".daily-goal")).to_be_visible()
        expect(page.locator(".daily-goal")).to_have_text("There are several kinds of material to inspect. "*4)
        expect(page.locator("main h1")).to_have_text("Test the entrance.")
        goal.press("Space")
        expect(page.locator(".daily-goal")).to_be_hidden()
        for level in ("simple","full","simple"):
            page.locator(f'[data-level="{level}"]').click()
            expect(page.locator('[data-tool-action="play"]')).to_have_count(1)
            expect(page.locator("aside")).to_be_hidden()
        page.locator(".daily-copy .link").last.click()
        expect(page.locator("main")).to_contain_text("several kinds of material")

    def test_originals_and_parallel_stages_remain_accessible(self):
        from playwright.sync_api import expect
        (self.wf / "roadmap.md").write_text(
            "# Plan\n## Current stage · Islands\n### Current goal\nTry sailing.\n"
            "## Current stage · Landing\n### Current goal\nTry fishing.\n", encoding="utf-8")
        page = self.open_panel()
        expect(page.locator("main")).to_contain_text("Several active directions")
        expect(page.locator("main")).to_contain_text("Islands")
        expect(page.locator("main")).to_contain_text("Landing")
        page.goto(f"http://127.0.0.1:{self.port}/?page=work")
        page.locator(".original-group summary").click()
        page.locator(".original-group button").first.click()
        expect(page.locator("main")).to_contain_text("Legacy example, unchanged format")

    def test_current_round_is_not_the_backlog(self):
        from playwright.sync_api import expect
        (self.wf / "roadmap.md").write_text(
            "# 路线\n## 当前阶段 · S4 试航\n### 当前目标\n完成渡口交互。\n"
            "- [x] 已接入两艘船。\n- [ ] 测试手柄输入。\n"
            "### 下一步\n请按 [试航计划](tasks/T-002-feedback.md#acceptance-ab) 复核靠岸。\n"
            "## 历史\n### 下一步\n[旧任务](tasks/T-003-old.md)\n", encoding="utf-8")
        for number, title, status, flags in (
                ("003", "Previous repair", "active",
                 "extensions:\n  gamecaden:\n    progress: {implemented: true, checked: true, accepted: false}\n"),
                ("004", "Later release", "planned", ""),
                ("005", "Pending opinion", "active", "extensions:\n  awaiting_feedback: true\n"),
                ("006", "Retired idea", "cancelled", "")):
            (self.wf / f"tasks/T-{number}-old.md").write_text(
                f"---\nid: T-{number}\nmode: quick\nkind: maintenance\ntitle: {title}\n"
                f"status: {status}\nepic: null\n{flags}---\n# Work\n\nCompleted part of a repair.\n",
                encoding="utf-8")
        page = self.open_panel("zh-CN")
        expect(page.locator("h1")).to_have_text("S4 试航")
        expect(page.locator(".next-step")).to_contain_text("复核靠岸")
        expect(page.locator("main")).not_to_contain_text("Previous repair")
        expect(page.locator(".columns")).to_contain_text("T-002")
        expect(page.locator("main")).not_to_contain_text("Later release")
        page.get_by_role("navigation").get_by_text("计划与工作").click()
        expect(page.locator(".work-row")).to_have_count(1)
        expect(page.locator(".work-row")).to_contain_text("T-002")
        expect(page.locator(".work-row")).to_contain_text("E-001")
        expect(page.locator(".work-row")).to_contain_text("B 尚需检查")
        expect(page.locator(".criteria-list")).to_contain_text("测试手柄输入")
        for name, text in [("已有成果", "已接入两艘船"), ("后续安排", "Later release"),
                           ("待反馈", "Pending opinion"), ("已关闭", "T-001"),
                           ("未结记录", "Previous repair"), ("全部", "Retired idea")]:
            control = page.get_by_role("button", name=name, exact=True)
            control.focus()
            page.keyboard.press("Enter")
            expect(control).to_be_focused()
            expect(page.locator(".plan-links")).to_contain_text("路线")
            expect(page.locator(".work-list, .criteria-list").first).to_contain_text(text)
            if name == "未结记录":
                repair = page.locator(".work-row").filter(has_text="Previous repair")
                expect(repair.locator(".work-progress")).to_have_text("已实现 · 技术检查通过")
                expect(repair.locator(".work-state")).to_have_attribute("data-state", "unclosed")
                expect(page.locator(".work-list")).not_to_contain_text("Retired idea")
        page.set_viewport_size({"width": 360, "height": 640})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_purpose_and_request_counts_include_questions_but_filter_media(self):
        from test_workflow_overview_catalog import register_catalog
        from playwright.sync_api import expect
        register_catalog(self.root, self.targets, scoped=True)
        page = self.open_panel(page_name="assets")
        expect(page.locator(".request-summary")).to_contain_text("Explicit requests 2")
        expect(page.locator(".request-summary")).to_contain_text("Read-only items 1")
        page.get_by_label("All purposes").select_option("experience")
        expect(page.locator(".catalog-item")).to_have_count(1)
        page.locator(".catalog-item").click()
        expect(page.locator(".catalog-caption")).to_contain_text("After")
        page.locator(".catalog-choice").first.click()
        expect(page.locator(".catalog-options .primary")).to_contain_text("Open reference")
        page.get_by_text("Back to catalog", exact=False).click()
        expect(page.get_by_label("All purposes")).to_have_value("experience")

    def test_catalog_search_versions_and_exact_review_handoff(self):
        import subprocess
        import time
        import review_entry
        from test_workflow_overview_catalog import register_catalog
        from playwright.sync_api import expect
        entry = register_catalog(self.root, self.targets, older=True)
        service = subprocess.Popen([sys.executable, "-B", str(entry / "review_entry.py"), "serve", "--entry", str(entry)],
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(service.wait, 5)
        self.addCleanup(service.terminate)
        config, _, sha = review_entry.read_config(entry)
        deadline = time.monotonic() + 8
        while not review_entry.health(config, sha):
            if time.monotonic() >= deadline:
                self.fail("Review fixture failed to start")
            time.sleep(.05)
        page = self.open_panel(page_name="assets")
        expect(page.locator(".catalog-head select")).to_have_count(0)
        expect(page.locator(".catalog-item")).to_have_count(2)
        expect(page.locator(".catalog-item").first).to_contain_text("Landing sign")
        page.locator(".catalog-preview img").first.evaluate("(img) => img.decode()")
        page.get_by_role("button", name="List", exact=True).click()
        search = page.get_by_role("searchbox")
        search.fill("unknown")
        expect(page.locator(".catalog-count")).to_have_text("No matching items.")
        page.get_by_text("Clear filters").click()
        page.get_by_label("All groups").select_option("g:cards")
        expect(page.locator(".catalog-item")).to_have_count(1)
        search.fill("landing")
        page.locator(".catalog-item").click()
        expect(page.locator(".catalog-detail")).to_contain_text("For comparison")
        expect(page.get_by_text("Ledger record · 受击闪光")).to_be_visible()
        page.get_by_role("button", name="After", exact=True).click()
        expect(page.get_by_text("Ledger record · 受击闪光")).to_have_count(0)
        with page.expect_popup() as opened:
            page.get_by_role("button", name="Review this version").click()
        review = opened.value
        expect(review.locator('[data-level=simple]')).to_have_attribute('aria-pressed','true')
        expect(review.locator('[data-quick=items] option:checked')).to_have_text('Landing sign')
        expect(review.locator('[data-quick=versions] option:checked')).to_have_text('After')
        review.locator('[data-level=full]').click()
        expect(review.locator(".item-title")).to_have_text("Landing sign")
        expect(review.locator(".version.on")).to_contain_text("After")
        expect(review.locator(".round-switch-status")).to_contain_text("0.1.0")
        expect(review.locator(".round-switch select")).to_have_count(0)
        review.close()
        page.get_by_role("button", name="‹ Back to catalog").click()
        expect(search).to_have_value("landing")
        expect(page.locator(".catalog-item")).to_be_focused()
        expect(page.locator(".as-list")).to_be_visible()
        page.locator(".catalog-item").click()
        expect(page.get_by_role("button", name="After", exact=True)).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 360, "height": 670})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        with page.expect_response(lambda response: "/api/catalog?" in response.url):
            page.get_by_role("button", name="Refresh snapshot").click()
        expect(page.get_by_role("button", name="After", exact=True)).to_have_attribute("aria-pressed", "true")
        (entry / review_entry.MANIFEST).write_bytes((entry / review_entry.MANIFEST).read_bytes() + b" ")
        page.get_by_role("button", name="Review this version").click()
        expect(page.locator(".catalog-detail .tool-feedback")).to_contain_text("changed")

    def test_review_only_sources_have_a_catalog_and_label_old_clients(self):
        from test_workflow_overview_catalog import register_catalog
        from playwright.sync_api import expect
        import yaml
        source = self.wf / "workspace.yaml"
        doc = yaml.safe_load(source.read_text(encoding="utf-8"))
        doc["sources"] = [s for s in doc["sources"] if s["role"] != "asset-ledger"]
        source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        register_catalog(self.root, self.targets, older=True)
        requests = []
        page = self.open_panel("zh-CN")
        page.on("request", lambda req: requests.append(req.url))
        page.get_by_role("navigation").get_by_text("素材库").click()
        expect(page.locator(".catalog-item")).to_have_count(2)
        expect(page.locator(".client-note").first).to_contain_text("0.1.0")
        page.get_by_role("combobox", name="全部类型").select_option("data")
        page.locator(".catalog-item").click()
        expect(page.get_by_role("button", name="打开参考资料")).to_be_visible()
        self.assertEqual(sum("/api/catalog?" in u for u in requests), 1)
        self.assertFalse(any("/api/launch" in u for u in requests))


    def test_design_reader_linked_evidence_and_unbound_play(self):
        from playwright.sync_api import expect
        from test_workflow_overview_catalog import register_catalog

        register_catalog(self.root, self.targets)
        self.targets["review"][0].update(item="sign & A", candidate="green #2")
        self.targets["play"] = [{"id": "daily", "title": "Workspace build", "kind": "web",
                                 "url": "http://127.0.0.1:4173/game/", "baseline": "daily", "current": True}]
        docs = self.root / "docs"
        docs.mkdir(exist_ok=True)
        shutil.copy(self.root / "preview.png", docs / "photo.png")
        (docs / "table.md").write_text("# Workbook\n## Detail\n| Phase | Gap |\n| --- | --- |\n"
                                        '| <a id="s-4"></a>**Underpass** | Slopes |\n', encoding="utf-8")
        (docs / "view.html").write_text('<h1>Dock trial</h1><script>window.injected=true</script>'
                                        '<a href="photo.png">Dock view</a>', encoding="utf-8")
        (self.wf / "roadmap.md").write_text(
            "# Harbour plan\n## Current phase · Tide\n### Current objective\nTest the crossing.\n"
            "- [x] Enter\n- [ ] Watch the tide.\n\n## Trials\n"
            "| Product outcome | Evidence | Gap |\n| --- | --- | --- |\n"
            "| Crossing | [Workbook](../docs/table.md#s-4) [Photos](../docs/view.html) | Observe. |\n", encoding="utf-8")
        page = self.open_panel()
        nav = page.locator("#nav")
        expect(page.locator(".delivery-card")).to_contain_text("Independent playtest")
        expect(page.locator(".delivery-card")).not_to_contain_text("Current delivery")
        expect(page.locator(".material-figure")).to_contain_text("Landing sign / After")
        page.locator(".material-figure img").evaluate("image => image.decode()")
        expect(page.locator(".delivery-card .criteria-list")).to_contain_text("Watch the tide")
        page.locator(".outcome-links").get_by_text("Photos ›").click()
        expect(page.locator(".html-excerpt")).to_contain_text("Dock trial")
        self.assertIsNone(page.evaluate("window.injected"))
        page.get_by_role("button", name="Dock view ›").click()
        page.locator("img.evidence-media").evaluate("image => image.decode()")
        page.get_by_role("button", name="← Back").click()
        expect(page.locator(".html-excerpt")).to_be_visible()
        page.get_by_role("button", name="← Back").click()
        nav.get_by_text("Design", exact=True).click()
        page.get_by_text("Harbour plan", exact=True).click()
        expect(page.locator(".reader-body")).to_contain_text("Watch the tide")
        page.get_by_role("button", name="Original text").click()
        expect(page.locator("pre.source")).to_contain_text("# Harbour plan")
        page.get_by_role("button", name="Reading view").click()
        page.get_by_role("button", name="Workbook", exact=True).click()
        expect(page.locator(".reader-target")).to_have_text("Underpass")
        expect(page.locator(".reader-target")).to_be_focused()
        page.set_viewport_size({"width": 360, "height": 700})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        page.get_by_role("button", name="← Back").click()
        expect(page.locator(".reader-body")).to_contain_text("Watch the tide")
        nav.get_by_text("Issues & feedback").click()
        expect(page.locator(".issue-checks")).to_contain_text("Watch the tide")
        page.get_by_role("button", name="Recorded", exact=True).click()
        expect(page.locator(".issue-checks")).to_have_count(0)
        page.get_by_role("button", name="Outstanding checks").click()
        expect(page.locator(".work-row")).to_have_count(0)
        nav.get_by_text("Deliveries", exact=True).click()
        expect(page.locator(".standalone-target").first).to_contain_text("Workspace build")
        expect(page.locator(".delivery-list .report-status").first).to_have_text("Report only")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))

    def test_video_ranges_recheck_revision(self):
        from urllib.parse import urlencode
        docs = self.root / "docs"
        docs.mkdir(exist_ok=True)
        raw = b"\x00\x00\x00\x14ftypisom" + bytes(range(8))
        video = docs / "run (take 2).mp4"
        video.write_bytes(raw)
        (self.wf / "roadmap.md").write_text(
            "# Harbour plan\n## Current objective\nTest the crossing.\n"
            "[Watch](<../docs/run (take 2).mp4>)\n", encoding="utf-8")
        page = self.open_panel(page_name="design")
        page.get_by_text("Harbour plan", exact=True).click()
        page.get_by_role("button", name="Watch", exact=True).wait_for()
        snapshot = self.session.snapshot
        plan = next(row for row in snapshot["sections"]["design"] if row["kind"] == "roadmap")
        endpoint = f"http://127.0.0.1:{self.port}/api/media?" + urlencode(
            {"id": plan["links"][0]["id"], "revision": snapshot["revision"]})
        for request, status, expected, info in (
                ("bytes=4-7", 206, b"ftyp", "4-7/20"), ("bytes=-2", 206, raw[-2:], "18-19/20"),
                ("bytes=10-", 206, raw[10:], "10-19/20"), ("bytes=30-", 416, b"", "*/20"),
                ("bytes=1-4,10-15", 416, b"", "*/20"), ("bytes=6-4", 416, b"", "*/20")):
            with self.subTest(request=request):
                res = page.request.get(endpoint, headers={"Range": request})
                self.assertEqual(res.status, status)
                self.assertEqual(res.headers["content-range"], "bytes " + info)
                self.assertEqual(res.headers["accept-ranges"], "bytes")
                self.assertEqual(res.body(), expected)
        video.write_bytes(raw + b"changed")
        self.assertEqual(page.request.get(endpoint, headers={"Range": "bytes=0-1"}).status, 409)

    def test_header_selection_is_local_and_expires_with_the_exact_registration(self):
        from playwright.sync_api import expect
        from test_workflow_overview_catalog import register_catalog
        import review_entry
        entry = register_catalog(self.root, self.targets)
        page = self.open_panel(page_name="assets")
        other = page.context.new_page()
        other.goto(f"http://127.0.0.1:{self.port}/")
        other.get_by_label("Overview layout").wait_for()
        requests = []
        page.on("request", lambda req: requests.append((req.method, req.url)))
        page.locator(".catalog-item").first.click()
        page.get_by_role("button", name="After", exact=True).click()
        choose = page.locator(".cover-choice")
        choose.click()
        expect(choose).to_have_attribute("aria-pressed", "true")
        banner = page.locator("#project-art canvas")
        selected = page.locator(".catalog-detail .catalog-view img").evaluate("img=>new URL(img.src).searchParams.get('id')")
        expect(banner).to_have_attribute("data-media", selected)
        page.locator("#nav").get_by_text("Overview", exact=True).click()
        expect(banner).to_be_in_viewport()
        other.get_by_label("Overview layout").select_option("compact")
        other.close()
        page.reload()
        expect(page.get_by_label("Overview layout")).to_have_value("compact")
        expect(banner).to_have_attribute("data-media", selected)
        local = page.evaluate("""() => Object.entries(localStorage).find(
            ([key])=>key.startsWith('gamecaden-overview-display-v1.') && !key.endsWith('.compact'))""")
        self.assertNotIn("preview.png", local[1])
        self.assertEqual(json.loads(local[1])["cover"]["version"], "green #2")
        self.assertFalse(any(method!="GET" for method,url in requests))
        config = entry / review_entry.CONFIG
        original = config.read_bytes()
        config.write_bytes(original + b" ")
        with page.expect_response(lambda res: res.url.endswith("/api/refresh")):
            page.get_by_role("button", name="Refresh snapshot").click()
        expect(banner).to_have_count(0)
        expect(page.locator("#clear-cover")).to_have_class("unavailable")
        config.write_bytes(original)
        page.locator("#clear-cover").click()
        page.reload()
        expect(page.locator("#clear-cover")).to_be_hidden()
        expect(banner).to_have_count(0)

    def test_missing_header_candidate_does_not_replace_a_valid_selection(self):
        from playwright.sync_api import expect
        from test_workflow_overview_catalog import register_catalog
        register_catalog(self.root, self.targets)
        page = self.open_panel(page_name="assets")
        page.locator(".catalog-item").first.click()
        page.locator(".catalog-detail .catalog-view img").evaluate("image=>image.decode()")
        (self.root / "preview.png").unlink()
        choose = page.locator(".cover-choice")
        choose.click()
        expect(page.locator("#notice")).to_contain_text("Header unavailable")
        expect(choose).to_have_attribute("aria-pressed","false")
        expect(page.locator("#project-art canvas")).to_have_count(0)
        self.assertFalse(page.evaluate("Object.keys(localStorage).some(key=>key.startsWith('gamecaden-overview-display-'))"))

    def test_layout_choices_preserve_evidence_links_with_or_without_storage(self):
        from playwright.sync_api import expect
        from test_workflow_overview_catalog import register_catalog

        register_catalog(self.root, self.targets)
        docs = self.root / "docs"
        docs.mkdir(exist_ok=True)
        shutil.copy(self.root / "preview.png", docs / "gate.png")
        (docs / "previous.mp4").write_bytes(b"\x00\x00\x00\x14ftypisom" + bytes(range(8)))
        (self.wf / "roadmap.md").write_text(
            "# Map\n## Current phase · Port\n### Current goal\nCheck the dock.\n"
            "- [x] Prepare launch\n- [ ] Try the controller\n### Next step\n"
            "Walk from the western ramp to the eastern landing by following the lanterns. "
            "Check both sides of the dock.\n## Tests\n"
            "| Product outcome | Evidence | Gap |\n| --- | --- | --- |\n"
            "| Dock | [Dock image](../docs/gate.png) | Replace [older video](../docs/previous.mp4) |\n",
            encoding="utf-8")
        page = self.open_panel()
        preview = page.locator(".evidence-open img")
        preview.evaluate("image=>image.decode()")
        expect(page.locator(".evidence-figure")).to_contain_text("Dock / Dock image")
        expect(page.locator(".evidence-figure video")).to_have_count(0)
        expect(page.locator(".outcome-links")).to_contain_text("older video")
        expect(page.locator(".material-figure")).to_have_count(0)
        page.locator(".evidence-open").click()
        expect(page.locator(".evidence-media")).to_be_visible()
        page.get_by_role("button", name="← Back").click()
        select = page.get_by_label("Overview layout")
        select.select_option("compact")
        expect(preview).to_have_count(0)
        page.reload()
        expect(select).to_have_value("compact")
        expect(page.locator(".outcome-links")).to_contain_text("Dock image")
        page.evaluate("() => {Storage.prototype.setItem=()=>{throw Error('storage unavailable')};}")
        select.select_option("illustrated")
        expect(page.locator("#notice")).to_contain_text("current tab")
        expect(preview).to_be_visible()
        for width in (1280, 720, 390, 320):
            page.set_viewport_size({"width": width, "height": 800})
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            if width<=390:
                self.assertGreater(page.locator(".next-step span").bounding_box()["width"], width*.73)
        page.locator('[data-level=simple]').click()
        small=page.locator('.daily-lead .small-evidence img')
        expect(small).to_be_visible()
        self.assertEqual(small.evaluate('img=>[img.width,img.height]'), [1,1])
        page.locator('[data-level=full]').click()
        page.locator(".goal-outcomes").click()
        expect(page.locator('.filters button[aria-pressed=true]')).to_contain_text("Outcomes")
        expect(page.locator(".outcome-links")).to_contain_text("Dock image")
        expect(page.locator("#nav")).to_be_in_viewport()

    def test_multiple_open_items_do_not_imply_priority(self):
        from playwright.sync_api import expect
        page = self.open_panel()
        expect(page.locator(".columns")).not_to_contain_text("T-002")
        expect(page.locator(".columns")).to_contain_text("No active work is explicitly linked")
        page.get_by_role("button", name="Plans & work", exact=True).click()
        expect(page.locator(".work-row")).to_have_count(0)
        page.get_by_role("button", name="Open records", exact=True).click()
        expect(page.locator(".work-row")).to_have_count(2)
        types = page.get_by_label("Work type")
        types.select_option("epic")
        expect(page.locator(".work-row")).to_have_count(1)
        expect(page.locator(".work-identity")).to_contain_text("E-001")
        types.select_option("task")
        expect(page.locator(".work-identity")).to_contain_text("T-002")
        page.get_by_role("button", name="All", exact=True).click()
        expect(types).to_have_value("")

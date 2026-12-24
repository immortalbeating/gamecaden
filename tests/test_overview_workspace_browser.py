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

    def open_panel(self, language="en", page_name="overview", width=1280):
        from playwright.sync_api import sync_playwright
        (self.root / "targets.json").write_text(json.dumps(self.targets), encoding="utf-8")
        result = prepare(Namespace(root=self.root, entry="deliveries/entries/overview",
            delivery_root="deliveries", workspace="game-workflow/workspace.yaml", targets="targets.json",
            port=self.port, language=language, platform=CURRENT_PLATFORM))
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
        page = browser.new_page(viewport={"width": width, "height": 800})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        self.addCleanup(self.assertEqual, errors, [])
        page.goto(f"http://127.0.0.1:{self.port}/?page={page_name}")
        page.locator("main h1").wait_for(timeout=7000)
        return page

    def test_current_round_is_not_the_backlog(self):
        from playwright.sync_api import expect
        (self.wf / "roadmap.md").write_text(
            "# 路线\n## 当前阶段 · S4 试航\n### 当前目标\n完成渡口交互。\n"
            "- [x] 已接入两艘船。\n- [ ] 测试手柄输入。\n"
            "### 下一步\n请按 [试航计划](tasks/T-002-feedback.md#acceptance-ab) 复核靠岸。\n"
            "## 历史\n### 下一步\n[旧任务](tasks/T-003-old.md)\n", encoding="utf-8")
        for number, title, status, flags in (
                ("003", "Previous repair", "active", ""),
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
                expect(page.locator(".work-list")).not_to_contain_text("Retired idea")
        page.set_viewport_size({"width": 360, "height": 640})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_multiple_open_items_do_not_imply_priority(self):
        from playwright.sync_api import expect
        page = self.open_panel()
        expect(page.locator(".columns")).not_to_contain_text("T-002")
        expect(page.locator(".columns")).to_contain_text("No active work is explicitly linked")
        page.get_by_role("button", name="Plans & work", exact=True).click()
        expect(page.locator(".work-row")).to_have_count(0)
        page.get_by_role("button", name="Open records", exact=True).click()
        expect(page.locator(".work-row")).to_have_count(2)

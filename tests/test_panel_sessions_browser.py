"""Short-timeout review and overview host regressions using the real browser and server."""
import importlib.util
import json
import types
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from argparse import Namespace

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'plugins/gamecaden'
sys.path.insert(0, str(PACKAGE / 'scripts'))
from overview_entry import CURRENT_PLATFORM, prepare
from test_workflow_overview_entry import free_port
from test_workflow_session_recovery import SessionFixture, SCRIPT, m


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Playwright unavailable')
class OverviewSessions(unittest.TestCase):
    def test_visible_heartbeat_and_reconnect(self):
        from playwright.sync_api import sync_playwright, expect
        with tempfile.TemporaryDirectory(prefix='overview-session-') as temp:
            project = Path(temp) / 'project'
            shutil.copytree(PACKAGE / 'examples/v1/project', project)
            port = free_port()
            prepared = prepare(Namespace(root=project, entry='deliveries/entries/overview', delivery_root='deliveries', workspace='game-workflow/workspace.yaml', targets=None, port=port, language='en', platform=CURRENT_PLATFORM))
            proc = None
            def start():
                nonlocal proc
                proc = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(PACKAGE / 'scripts/overview_entry.py'), 'serve', '--entry', prepared['entry'], '--idle-seconds', '3'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(100):
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/__overview_health__', timeout=1): return
                    except OSError: time.sleep(.03)
                self.fail('overview did not start')
            def stop():
                nonlocal proc
                if proc and proc.poll() is None: proc.terminate(); proc.wait(timeout=5)
                proc = None
            try:
                start()
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True)
                    try:
                        page = browser.new_page()
                        requests = []
                        page.on('request', lambda req: requests.append((req.method, req.url)))
                        page.goto(f'http://127.0.0.1:{port}/')
                        expect(page.locator('#refresh')).to_be_enabled()
                        page.wait_for_timeout(4500)
                        self.assertIsNone(proc.poll())
                        self.assertGreaterEqual(sum(url.endswith('/__overview_health__') for _, url in requests), 3)
                        self.assertEqual(sum(url.endswith('/api/overview') for _, url in requests), 1)
                        self.assertFalse(any(method == 'POST' for method, _ in requests))
                        stop()
                        expect(page.locator('#refresh')).to_have_text('Reconnect overview', timeout=5000)
                        start()
                        page.locator('#refresh').click()
                        expect(page.locator('#refresh')).to_have_text('Refresh snapshot', timeout=5000)
                        self.assertFalse(any(method == 'POST' for method, _ in requests))
                        stop()
                        other = Path(temp) / 'other-project'
                        shutil.copytree(PACKAGE / 'examples/v1/project', other)
                        prepared = prepare(Namespace(root=other, entry='deliveries/entries/overview', delivery_root='deliveries', workspace='game-workflow/workspace.yaml', targets=None, port=port, language='en', platform=CURRENT_PLATFORM))
                        start()
                        expect(page.locator('#refresh')).to_have_text('Reconnect overview', timeout=5000)
                        page.locator('#refresh').click()
                        expect(page.locator('#notice')).to_contain_text('no longer identifies the same project')
                        self.assertFalse(any(method == 'POST' for method, _ in requests))
                    finally: browser.close()
            finally: stop()


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Playwright unavailable')
class ReviewSessions(SessionFixture, unittest.TestCase):
    def test_receiver_refresh_during_preflight_keeps_original_revision(self):
        from playwright.sync_api import sync_playwright, expect
        view = self.start()
        manifest = m.read_manifest(self.entry / m.MANIFEST)
        other = {'schema':'gamecaden.review-feedback.v1', 'writtenBack':False, 'submissionId':'parallel-001', 'review':{k:manifest['review'][k] for k in ('id','round','baseline')}, 'manifestSha256':view['manifestSha256'], 'general':'Other opinion', 'entries':[], 'expectedRevision':None}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(self.base + '/entry/index.html')
                button = page.locator('[data-act="submit-round"]')
                expect(button).to_be_visible()
                page.locator('textarea[data-act="general"]').first.fill('My opinion')
                def race(route):
                    self.post(other, view['token'])
                    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                    expect(page.locator('[data-round-history]')).to_contain_text('Other opinion')
                    route.continue_()
                page.route('**/api/round-feedback-preflight', race)
                button.click()
                expect(page.locator('.round-status')).to_contain_text('feedback receipt changed')
                self.assertEqual(len(self.get('/api/round-feedback')['submissions']), 1)
            finally: browser.close()

    def test_lost_response_does_not_duplicate_browser_submission(self):
        from playwright.sync_api import sync_playwright, expect
        self.start()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(self.base + '/entry/index.html')
                button = page.locator('[data-act="submit-round"]')
                expect(button).to_be_visible()
                page.locator('textarea[data-act="general"]').first.fill('Observed behavior')
                def lose_response(route):
                    if route.request.method == 'POST':
                        route.fetch()
                        route.abort()
                    else:
                        route.continue_()
                page.route('**/api/round-feedback', lose_response)
                button.click()
                expect(page.locator('.round-status')).to_contain_text('Submission failed')
                page.unroute('**/api/round-feedback', lose_response)
                button.click()
                expect(page.locator('.round-status')).to_contain_text('already submitted')
                self.assertEqual(len(self.get('/api/round-feedback')['submissions']), 1)
            finally: browser.close()

    def test_visible_page_keeps_real_short_lived_service(self):
        from playwright.sync_api import sync_playwright, expect
        self.start()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                context = browser.new_context()
                page = context.new_page()
                requests = []
                page.on('request', lambda req: requests.append((req.method, req.url)))
                page.goto(self.base + '/entry/index.html')
                expect(page.locator('[data-act="submit-round"]')).to_be_visible(timeout=10000)
                page.wait_for_timeout(4500)
                self.assertIsNone(self.proc.poll())
                self.assertGreaterEqual(sum(url.endswith('/__review_health__') for _, url in requests), 3)
                self.assertEqual(sum(url.endswith('/api/round-feedback') and method == 'GET' for method, url in requests), 1)
                self.assertFalse(any(method == 'POST' for method, _ in requests))
                self.stop()
                expect(page.locator('.round-status')).to_contain_text('Reopen the original review launcher', timeout=5000)
                self.start()
                expect(page.locator('.round-status')).not_to_contain_text('Reopen the original review launcher', timeout=5000)
                note = page.locator('textarea[data-act="general"]').first
                note.fill('Unfinished draft')
                # Headless Chromium keeps all tabs visible; drive its visibility signal explicitly.
                page.evaluate("""() => { window.testHidden = true;
                  Object.defineProperty(document, 'hidden', {configurable: true, get: () => window.testHidden});
                  document.dispatchEvent(new Event('visibilitychange')); }""")
                page.wait_for_timeout(5000)
                self.assertIsNotNone(self.proc.poll(), 'hidden pages must not keep the service alive')
                page.evaluate("""() => { window.testHidden = false;
                  document.dispatchEvent(new Event('visibilitychange')); }""")
                expect(page.locator('.round-status')).to_contain_text('Reopen the original review launcher', timeout=5000)
                self.start()
                expect(page.locator('.round-status')).not_to_contain_text('Reopen the original review launcher', timeout=5000)
                expect(note).to_have_value('Unfinished draft')
                self.assertFalse(any(method == 'POST' for method, _ in requests))
                self.stop()
                foreign = self.root / 'foreign'
                report = foreign / 'deliveries/reviews/scope/r1/review.md'
                report.parent.mkdir(parents=True)
                report.write_text('## Items <!-- gamecaden:review:items -->\n| ID | Title | Position | Options | Evidence | Impact |\n| --- | --- | --- | --- | --- | --- |\n| q1 | Question | current | A | - | impact |\n', encoding='utf-8')
                args = types.SimpleNamespace(root=str(foreign), entry='entry', report=str(report), manifest=None, scope=None, round=None, baseline=None, language='en', port=self.port, idle_seconds=3, platform='posix')
                sys.path.insert(0, str(SCRIPT.parent))
                try: m.prepare(args)
                finally: sys.path.remove(str(SCRIPT.parent))
                self.entry = foreign / 'entry'
                self.start()
                expect(page.locator('.round-status')).to_contain_text('Reopen the original review launcher', timeout=5000)
                expect(note).to_have_value('Unfinished draft')
                self.assertFalse(any(method == 'POST' for method, _ in requests))
            finally: browser.close()

if __name__ == '__main__': unittest.main()

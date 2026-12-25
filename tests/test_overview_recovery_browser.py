"""Browser regressions for recovery against an actual prepared overview server."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from argparse import Namespace
from unittest.mock import Mock

PACKAGE = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
sys.path.insert(0, str(PACKAGE / 'scripts'))
from overview_entry import CURRENT_PLATFORM, OverviewServer, OverviewSession, PreparedEntry, prepare
from test_workflow_overview_entry import REPORT, free_port


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Optional Playwright environment required')
class OverviewRecoveryBrowser(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='overview-recovery-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'project'
        shutil.copytree(PACKAGE / 'examples/v1/project', self.root)
        self.port = free_port()
        self.targets = self.root / 'targets.json'
        program = self.root / 'codebase-memory-mcp.exe'
        program.touch()
        self.targets.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1',
            'graph': [{'id': 'graph', 'title': 'Fixture graph', 'program': str(program),
                       'version': '0.12.1', 'port': free_port(), 'index': 'fixture'}], 'play': [
            {'id': 'a', 'kind': 'web', 'title': 'Build A', 'baseline': 'a1',
             'url': 'http://127.0.0.1:4173/a', 'report': REPORT, 'current': True},
            {'id': 'b', 'kind': 'web', 'title': 'Build B', 'baseline': 'b1',
             'url': 'http://127.0.0.1:4173/b'}]}), encoding='utf-8')
        result = prepare(Namespace(root=self.root, entry='deliveries/entries/overview',
            delivery_root='deliveries', workspace='game-workflow/workspace.yaml', targets='targets.json',
            port=self.port, language='en', platform=CURRENT_PLATFORM, view='full'))
        self.entry = result['entry']
        self.server = None
        self.start_server()
        self.addCleanup(self.stop_server)

    def start_server(self):
        session = OverviewSession(PreparedEntry(self.entry))
        session.actions.graph_state = Mock(return_value={"status": "ready"})
        self.server = OverviewServer(session)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop_server(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(3)
            self.server = None

    def test_invalid_work_keeps_revision_bound_source_without_inventing_a_goal(self):
        import re
        from playwright.sync_api import expect, sync_playwright
        wf = self.root / 'game-workflow'
        epic = wf / 'epics/E-001-feedback/epic.md'
        epic.write_text(epic.read_text(encoding='utf-8').replace('status: active',
                        'status: active\nextensions:\n  awaiting_feedback: true'), encoding='utf-8')
        bad = wf / 'tasks/T-002-feedback.md'
        content = bad.read_text(encoding='utf-8').replace('status: active', 'status: done')
        bad.write_text(re.sub(r'depends_on:\n.*?(?=---)', 'depends_on:\n- T-001\n', content, flags=re.S), encoding='utf-8')
        (wf / 'roadmap.md').write_text('# Roadmap\n## Current goal\nExecution policy: autonomous-review\n', encoding='utf-8')
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(f'http://127.0.0.1:{self.port}/')
                box = page.locator('details.diagnostic')
                expect(box).to_contain_text('Records omitted')
                expect(page.locator('.waiting-work summary')).to_have_text('Awaiting feedback \u00b7 1')
                expect(page.locator('.objective-line')).to_have_count(0)
                expect(page.locator('#main')).to_contain_text('No confirmed current goal')
                box.locator(':scope > summary').click()
                item = box.locator('p').filter(has_text='T-002-feedback.md')
                expect(item).to_contain_text('depends_on.0')
                item.get_by_role('button').click()
                expect(page.locator('pre.source')).to_contain_text('status: done')
            finally:
                browser.close()

    def test_participant_link_omits_hints_and_rechecks_the_original_report(self):
        from playwright.sync_api import Error, expect, sync_playwright
        report = self.root / REPORT
        shutil.copyfile(PACKAGE / 'examples/v1/review-entry/media/sample.png', report.parent / 'hint.png')
        report.write_text(
            '# Hidden chamber\nBaseline: a1\n'
            '![Secret door](hint.png) <!-- gamecaden:overview-image -->\n'
            '## Try this <!-- gamecaden:playtest:experience -->\n- Follow the lantern.\n'
            '## Results\nLook for the secret passage.\n', encoding='utf-8')
        origin = f'http://127.0.0.1:{self.port}'
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            try:
                facilitator = browser.new_page()
                facilitator.goto(origin + '/')
                expect(facilitator.locator('.delivery-card')).to_contain_text('Follow the lantern.')
                facilitator.get_by_role('link', name='Delivery details').click()
                link = facilitator.get_by_role('link', name='Hint-free playtest link').get_attribute('href')
                self.assertRegex(link, r'^/playtest#[a-f0-9]{64}$')

                # A retired link fails before the host can supply the project language.
                player = browser.new_page(locale='en-US', viewport={'width': 320, 'height': 700})
                player.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='test destination'))
                requests = []
                player.on('request', lambda req: requests.append(req.url))
                player.goto(origin + link)
                start = player.get_by_role('button', name='Start playtest')
                expect(start).to_be_visible()
                expect(player.locator('body')).to_have_text('Gamecaden Start playtest')
                self.assertFalse(any(part in url for url in requests for part in
                                     ('/api/overview', '/api/launch', '/api/media', '/api/source', '4173/')))
                self.assertFalse(player.evaluate('document.body.scrollWidth > innerWidth'))
                start.click()
                expect(player).to_have_url('http://127.0.0.1:4173/a')

                player.goto(origin + link)
                expect(start).to_be_visible()
                report.write_text('# Changed\nBaseline: a2\n', encoding='utf-8')
                with player.expect_response('**/api/launch') as response:
                    start.click()
                self.assertEqual(response.value.status, 409)
                expect(player.get_by_role('status')).to_contain_text('Unable to start')
                facilitator.get_by_role('button', name='Refresh snapshot').click()
                expect(facilitator.locator('main')).to_contain_text('Report build a2 ≠ Registered build a1')
                expect(facilitator.get_by_role('link', name='Hint-free playtest link')).to_have_count(0)
                expect(facilitator.get_by_role('button', name='Launch Build A')).to_be_disabled()
                player.reload()
                expect(player.get_by_role('status')).to_contain_text('Unable to start')
                expect(start).to_be_hidden()
            finally:
                browser.close()

    def test_navigation_unsaved_focus_and_source_coalescing(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context(viewport={'width': 320, 'height': 700})
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            page = context.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/')
            with page.expect_popup() as popup:
                page.get_by_role('button', name='Play · Build A').click()
            popup.value.close()
            feedback = page.locator('.delivery-card').get_by_role('button', name='Record feedback for this target')
            feedback.click()
            page.locator('#draft-text').fill('Unsaved observation')
            page.get_by_role('button', name='← Back').click()
            expect(feedback).to_be_visible()
            feedback.click()
            expect(page.locator('#draft-text')).to_have_value('Unsaved observation')
            self.assertEqual(page.evaluate("localStorage.getItem('gamecaden-overview-drafts-v2')"), None)
            page.get_by_role('button', name='Plans & work').click()
            expect(page.get_by_role('button', name='Deliveries', exact=True)).to_be_in_viewport()
            page.reload()
            expect(page.get_by_role('heading', name='Plans & work')).to_be_visible()
            filt = page.get_by_role('button', name='All', exact=True)
            filt.focus(); page.keyboard.press('Enter')
            expect(filt).to_be_focused()
            source = page.get_by_role('button', name='View source ›').first
            requests = []
            page.on('request', lambda req: requests.append(req.url) if '/api/source?' in req.url else None)
            page.route('**/api/source?*', lambda route: (page.wait_for_timeout(500), route.continue_()))
            source.evaluate('(node) => { node.click(); node.click(); }')
            expect(page.locator('pre.source')).to_be_visible()
            self.assertEqual(len(requests), 1)
            page.get_by_role('button', name='← Back').click()
            page.get_by_role('button', name='Deliveries', exact=True).click()
            page.get_by_role('button', name='View details ›').first.click()
            expect(page).to_have_url(__import__('re').compile('delivery='))
            page.go_back()
            expect(page.get_by_role('heading', name='Deliveries')).to_be_visible()
            page.go_forward()
            expect(page).to_have_url(__import__('re').compile('delivery='))
            page.get_by_role('button', name='← Back').click()
            expect(page.get_by_role('heading', name='Deliveries')).to_be_visible()
            context.close()
            browser.close()

    def test_play_feedback_stays_with_its_round_and_variant(self):
        from playwright.sync_api import expect, sync_playwright

        self.stop_server()
        comparison = 'deliveries/reviews/Comparison/r2/review.md'
        report = self.root / comparison
        report.parent.mkdir(parents=True)
        report.write_text('# Comparison\n', encoding='utf-8')
        targets = json.loads(self.targets.read_text(encoding='utf-8'))
        variant = targets['play'][1]
        variant['report'] = comparison
        targets['play'].append({**variant, 'id': 'c', 'title': 'Build C', 'url': 'http://127.0.0.1:4173/c'})
        self.targets.write_text(json.dumps(targets), encoding='utf-8')
        prepare(Namespace(root=self.root, entry='deliveries/entries/overview',
                          delivery_root='deliveries', workspace='game-workflow/workspace.yaml',
                          targets='targets.json', port=self.port, language='en', platform=CURRENT_PLATFORM))
        self.start_server()

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='Test build'))
            origin = f'http://127.0.0.1:{self.port}/'
            page.goto(origin + '?delivery=' + comparison)
            main = page.locator('main')
            with page.expect_popup() as opened:
                page.get_by_role('button', name='Play · Build A', exact=True).click()
            opened.value.close()
            expect(page.locator('#notice').get_by_role('button', name='Record feedback for this target · Build A')).to_be_visible()
            expect(main.locator('[data-launch-feedback]')).to_have_count(0)
            for title, note in [('Build B', 'First comparison'), ('Build C', 'Second comparison')]:
                with page.expect_popup() as opened:
                    main.get_by_role('button', name='Launch ' + title, exact=True).click()
                opened.value.close()
                main.get_by_role('button', name='Record feedback for this target · ' + title).click()
                page.locator('#draft-text').fill(note)
                main.get_by_role('button', name='← Back').click()
            for title in ('Build B', 'Build C'):
                expect(main.get_by_role('button', name='Record feedback for this target · ' + title)).to_be_visible()

            page.get_by_role('navigation').get_by_role('button', name='Overview', exact=True).click()
            page.locator('.delivery-card').get_by_role('link', name='Delivery details').click()
            main.get_by_role('button', name='View report', exact=True).first.click()
            expect(main.locator('pre.source')).to_be_visible()
            main.get_by_role('button', name='← Back').click()
            expect(main.locator('[data-launch-feedback]')).to_have_count(1)
            expect(main.get_by_role('button', name='Record feedback for this target · Build A')).to_be_visible()
            expect(page.locator('#notice [data-launch-feedback]')).to_have_count(0)
            page.goto(origin + '?delivery=' + comparison)
            main.get_by_role('button', name='Record feedback for this target · Build B').click()
            expect(page.locator('#draft-text')).to_have_value('First comparison')
            browser.close()

    def test_delivery_return_uses_actual_origin_and_history(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/')
            page.get_by_role('link', name='Delivery details').click()
            delivery_url = page.url
            page.get_by_role('button', name='← Back').click()
            expect(page.get_by_role('heading', name='Project overview')).to_be_visible()
            page.go_forward()
            self.assertEqual(page.url, delivery_url)
            page.go_back()
            expect(page.get_by_role('heading', name='Project overview')).to_be_visible()
            page.get_by_role('button', name='Deliveries', exact=True).click()
            page.get_by_role('button', name='Deliveries', exact=True).click()
            page.get_by_role('button', name='View details ›').first.click()
            page.get_by_role('button', name='← Back').click()
            expect(page.get_by_role('heading', name='Deliveries')).to_be_visible()
            page.go_back()
            expect(page.get_by_role('heading', name='Project overview')).to_be_visible()
            page.go_forward()
            expect(page.get_by_role('heading', name='Deliveries')).to_be_visible()
            page.go_forward()
            self.assertIn('delivery=', page.url)
            direct = browser.new_page()
            direct.goto(delivery_url)
            direct.get_by_role('button', name='← Back').click()
            expect(direct.get_by_role('heading', name='Deliveries')).to_be_visible()
            self.assertNotIn('delivery=', direct.url)
            direct.go_back()
            self.assertNotIn('delivery=', direct.url)
            browser.close()

    def test_unsaved_draft_conflict_can_view_saved_and_resume_local(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context()
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            first = context.new_page()
            second = context.new_page()
            for page in (first, second):
                page.goto(f'http://127.0.0.1:{self.port}/')
                with page.expect_popup() as popup:
                    page.get_by_role('button', name='Play · Build A').click()
                popup.value.close()
                page.get_by_role('button', name='Record feedback for this target').click()
            first.locator('#draft-text').fill('Local unsaved')
            second.locator('#draft-text').fill('Saved elsewhere')
            second.get_by_role('button', name='Save draft').click()
            first.get_by_role('button', name='← Back').click()
            first.get_by_role('button', name='Record feedback for this target').click()
            first.get_by_role('button', name='Save draft').click()
            expect(first.get_by_text('The saved draft changed in another tab.', exact=False)).to_be_visible()
            expect(first.locator('#draft-text')).to_have_value('Local unsaved')
            first.get_by_role('button', name='View saved version').click()
            expect(first.locator('#draft-text')).to_have_value('Saved elsewhere')
            expect(first.locator('#draft-text')).to_have_attribute('readonly', '')
            expect(first.locator('#draft-scene')).to_have_attribute('readonly', '')
            expect(first.get_by_role('button', name='Save draft')).to_be_disabled()
            first.get_by_role('button', name='Save draft').evaluate('(button) => button.click()')
            first.get_by_role('button', name='Use saved version', exact=True).click()
            expect(first.get_by_role('button', name='Save draft')).to_be_enabled()
            first.get_by_role('button', name='Continue with my edits').click()
            expect(first.get_by_role('button', name='Save draft')).to_be_enabled()
            expect(first.locator('#draft-text')).to_have_value('Local unsaved')
            first.get_by_role('button', name='Save draft').click()
            expect(first.get_by_text('Draft saved locally.')).to_be_visible()
            first.locator('#draft-text').fill('Keep after deletion')
            second.evaluate("localStorage.removeItem('gamecaden-overview-drafts-v2')")
            first.get_by_role('button', name='Save draft').click()
            first.get_by_role('button', name='View saved version').click()
            expect(first.get_by_role('button', name='Save draft')).to_be_disabled()
            expect(first.get_by_role('button', name='Use saved version', exact=True)).to_have_count(0)
            first.get_by_role('button', name='Save draft').evaluate('(button) => button.click()')
            self.assertIsNone(first.evaluate("localStorage.getItem('gamecaden-overview-drafts-v2')"))
            first.get_by_role('button', name='Continue with my edits').click()
            expect(first.locator('#draft-text')).to_have_value('Keep after deletion')
            context.close()
            browser.close()

    def test_refresh_does_not_reclaim_focus_after_user_moves(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/')
            page.route('**/api/refresh', lambda route: (page.wait_for_timeout(500), route.continue_()))
            refresh = page.locator('#refresh')
            expect(refresh).to_be_enabled()
            refresh.focus()
            with page.expect_response('**/api/refresh'):
                page.evaluate("""() => {
                    document.querySelector('#refresh').click();
                    setTimeout(() => document.querySelector('#nav button').focus(), 50);
                }""")
            expect(page.locator('#nav button').first).to_be_focused()
            browser.close()

    def test_stop_restart_recovers_without_replaying_and_keeps_page_state(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context()
            # The registered destinations are anonymous and no external service is contacted.
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            page = context.new_page()
            requests = []
            page.on('request', lambda req: requests.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            play = page.get_by_role('button', name='Play · Build A')
            expect(play).to_be_visible()
            with page.expect_popup() as initial_popup:
                play.click()
            expect(initial_popup.value).to_have_url('http://127.0.0.1:4173/a')
            initial_popup.value.close()
            page.locator('.delivery-card').get_by_role('button', name='Record feedback for this target').click()
            page.locator('#draft-text').fill('Unfinished observation')
            requests.clear()
            self.stop_server()
            with page.expect_popup() as popup_info:
                play.click()
            popup = popup_info.value
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            expect(feedback.locator('button')).to_be_visible()
            page.get_by_role('button', name='Refresh index').click()
            graph_feedback = page.locator('[data-tool-feedback="graph"][data-target-id="graph"]')
            expect(graph_feedback).to_have_attribute('data-state', 'error')
            self.assertEqual(len(context.pages), 1, 'known disconnection must not open another popup')
            feedback.locator('button').click()
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertEqual(len(requests), 1)
            page.wait_for_timeout(7200)
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertTrue(popup.is_closed())
            self.assertEqual([item['tool'] for item in requests], ['play'])
            self.start_server()
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            self.assertEqual([item['tool'] for item in requests], ['play'],
                             'recovery must not replay launch or graph refresh')
            expect(page.locator('#draft-text')).to_have_value('Unfinished observation')
            with page.expect_popup() as retry_popup:
                play.click()
            expect(retry_popup.value).to_have_url('http://127.0.0.1:4173/a')
            self.assertEqual(len(requests), 2)
            context.close()
            browser.close()

    def test_old_session_and_changed_source_require_refresh_before_explicit_retry(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context()
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            page = context.new_page()
            calls = []
            responses = []
            page.on('request', lambda req: calls.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.on('response', lambda res: responses.append(res.status)
                    if res.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            play = page.get_by_role('button', name='Play · Build A')
            expect(play).to_be_visible()
            self.stop_server()
            self.start_server()
            (self.root / REPORT).write_text('# Changed source\n', encoding='utf-8')
            with page.expect_popup():
                play.click()
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertEqual(responses[-1], 403)
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            self.assertEqual(len(calls), 1)
            # Recovery must rebind to current sources, never apply the old action.
            with page.expect_popup() as popup:
                play.click()
            expect(popup.value).to_have_url('http://127.0.0.1:4173/a')
            self.assertEqual(responses[-1], 200)
            self.assertEqual(len(calls), 2)
            context.close()
            browser.close()

    def test_blocked_popup_falls_back_and_identity_errors_are_distinct(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from playwright.sync_api import Error, expect, sync_playwright
        state = {'status': 503, 'build': 'a1'}
        class Identity(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_GET(self):
                body = json.dumps({'buildId': state['build']}).encode()
                self.send_response(state['status'])
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        identity = ThreadingHTTPServer(('127.0.0.1', 0), Identity)
        thread = threading.Thread(target=identity.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(identity.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(identity.shutdown)
        self.stop_server()
        declaration = json.loads(self.targets.read_text(encoding='utf-8'))
        declaration['play'][0]['url'] = f'http://127.0.0.1:{identity.server_port}/a'
        declaration['play'][0]['build_id_path'] = '/identity'
        self.targets.write_text(json.dumps(declaration), encoding='utf-8')
        prepare(Namespace(root=self.root, entry='deliveries/entries/overview', delivery_root='deliveries',
            workspace='game-workflow/workspace.yaml', targets='targets.json', port=self.port,
            language='en', platform=CURRENT_PLATFORM))
        self.start_server()
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/')
            page.evaluate('window.open = () => null')
            play = page.get_by_role('button', name='Play · Build A')
            with page.expect_response('**/api/launch') as response:
                play.click()
            self.assertEqual(response.value.json()['error'], 'web_identity_unavailable')
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            first_message = feedback.inner_text()
            state.update(status=200, build='different')
            with page.expect_response('**/api/launch') as response:
                feedback.locator('button').click()
            self.assertEqual(response.value.json()['error'], 'build_changed')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertNotEqual(feedback.inner_text(), first_message)
            # A failed preflight never navigates the opener, even with popups blocked.
            self.assertEqual(page.url, f'http://127.0.0.1:{self.port}/')
            context_url = f'http://127.0.0.1:{identity.server_port}/a'
            state['build'] = 'a1'
            play.click()
            fallback = page.get_by_role('link', name='Open the requested page')
            expect(fallback).to_be_visible()
            expect(fallback).to_have_attribute('href', context_url)
            browser.close()

    def test_graph_refresh_is_not_replayed_on_reconnect(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            calls = []
            page.on('request', lambda req: calls.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            refresh = page.get_by_role('button', name='Refresh index')
            expect(refresh).to_be_visible()
            self.stop_server()
            refresh.click()
            feedback = page.locator('[data-tool-feedback="graph"][data-target-id="graph"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertEqual([item['tool'] for item in calls], ['graph-refresh'])
            self.start_server()
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            self.assertEqual([item['tool'] for item in calls], ['graph-refresh'])
            browser.close()


    def test_disconnection_is_owned_by_each_target(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            calls = []
            page.on('request', lambda req: calls.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            page.locator('details.versions summary').click()
            self.stop_server()
            with page.expect_popup():
                page.get_by_role('button', name='Launch Build B').click()
            b = page.locator('[data-tool-feedback="play"][data-target-id="b"]')
            expect(b).to_have_attribute('data-state', 'error')
            page.get_by_role('button', name='Play · Build A').click()
            a = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(a).to_have_attribute('data-state', 'error')
            expect(b).to_have_attribute('data-state', 'error')
            self.assertEqual([item['id'] for item in calls], ['b'])
            self.assertEqual(len(page.context.pages), 1)
            self.start_server()
            b.locator('button').click()
            self.assertEqual([item['id'] for item in calls], ['b'])
            browser.close()

    def test_changed_source_requires_snapshot_refresh_without_replaying_action(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context()
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            page = context.new_page()
            calls = []
            page.on('request', lambda req: calls.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            play = page.get_by_role('button', name='Play · Build A')
            expect(play).to_be_visible()
            (self.root / REPORT).write_text('# New report source\n', encoding='utf-8')
            with page.expect_response('**/api/launch') as response:
                with page.expect_popup():
                    play.click()
            self.assertEqual(response.value.status, 409)
            self.assertEqual(response.value.json()['error'], 'revision_conflict')
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            self.assertEqual(len(calls), 1)
            with page.expect_popup() as popup:
                play.click()
            expect(popup.value).to_have_url('http://127.0.0.1:4173/a')
            self.assertEqual(len(calls), 2)
            self.assertNotEqual(calls[0]['revision'], calls[1]['revision'])
            context.close()
            browser.close()

    def test_reconnect_rejects_another_project_and_preserves_draft(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            context = browser.new_context()
            context.route('http://127.0.0.1:4173/**', lambda route: route.fulfill(body='fixture'))
            page = context.new_page()
            calls = []
            page.on('request', lambda req: calls.append(req.post_data_json)
                    if req.url.endswith('/api/launch') else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            play = page.get_by_role('button', name='Play · Build A')
            with page.expect_popup() as popup:
                play.click()
            expect(popup.value).to_have_url('http://127.0.0.1:4173/a')
            popup.value.close()
            page.locator('.delivery-card').get_by_role('button', name='Record feedback for this target').click()
            page.locator('#draft-text').fill('Keep this unfinished draft')
            calls.clear()
            self.stop_server()
            with page.expect_popup():
                play.click()
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.start_server()
            def other_project(route):
                response = route.fetch()
                body = response.json()
                body['project']['key'] = 'different-anonymous-project'
                route.fulfill(response=response, json=body)
            page.route('**/api/overview', other_project)
            with page.expect_response('**/api/overview'):
                feedback.locator('button').click()
            expect(feedback).to_have_attribute('data-state', 'error')
            expect(feedback).to_contain_text('same project')
            expect(page.locator('#draft-text')).to_have_value('Keep this unfinished draft')
            self.assertEqual(len(calls), 1)
            page.unroute('**/api/overview', other_project)
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            expect(page.locator('#draft-text')).to_have_value('Keep this unfinished draft')
            self.assertEqual(len(calls), 1)
            context.close()
            browser.close()

    def test_visible_heartbeat_checks_health_without_launching_a_tool(self):
        from playwright.sync_api import expect, sync_playwright
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.clock.install()
            requests = []
            page.on('request', lambda req: requests.append((req.method, req.url))
                    if '/api/' in req.url or '/__overview_health__' in req.url else None)
            page.goto(f'http://127.0.0.1:{self.port}/')
            play = page.get_by_role('button', name='Play · Build A')
            expect(play).to_be_visible()
            requests.clear()
            page.clock.fast_forward('01:00')
            page.wait_for_timeout(100)
            self.assertEqual([(method, url.rsplit('/', 1)[-1]) for method, url in requests],
                             [('GET', '__overview_health__')])
            requests.clear()
            self.stop_server()
            page.clock.fast_forward('01:00')
            expect(page.locator('#refresh')).to_have_text('Reconnect overview')
            play.click()
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertFalse(any('/api/' in url for _, url in requests))
            self.assertEqual(len(context.pages), 1, 'a disconnected tab must not open a popup')
            self.start_server()
            feedback.locator('button').click()
            expect(feedback).to_have_count(0)
            self.assertFalse(any(method == 'POST' for method, _ in requests))
            context.close()
            browser.close()

    def test_legacy_cached_snapshot_does_not_reconnect_rejected_entry(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            calls = []
            page.on('request', lambda req: calls.append((req.method, req.url))
                    if '/api/' in req.url else None)
            with page.expect_response('**/api/overview') as initial:
                page.goto(f'http://127.0.0.1:{self.port}/')
            snapshot = initial.value.json()
            play = page.get_by_role('button', name='Play · Build A')
            expect(play).to_be_visible()
            declaration = json.loads(self.targets.read_text(encoding='utf-8'))
            declaration['play'][0]['title'] = 'Changed declaration'
            self.targets.write_text(json.dumps(declaration), encoding='utf-8')
            calls.clear()
            with page.expect_response('**/api/launch') as rejected:
                with page.expect_popup():
                    play.click()
            self.assertEqual(rejected.value.status, 409)
            self.assertEqual(rejected.value.json()['error'], 'entry_changed')
            feedback = page.locator('[data-tool-feedback="play"][data-target-id="a"]')
            expect(feedback).to_have_attribute('data-state', 'error')
            # Simulate an older server returning its cached, already rejected token.
            page.route('**/api/overview', lambda route: route.fulfill(json=snapshot))
            with page.expect_response('**/api/refresh') as confirmation:
                feedback.locator('button').click()
            self.assertEqual(confirmation.value.status, 409)
            self.assertEqual(confirmation.value.json()['error'], 'entry_changed')
            expect(feedback).to_have_attribute('data-state', 'error')
            self.assertNotIn('reconnected', page.locator('#notice').inner_text().lower())
            self.assertEqual(sum(url.endswith('/api/launch') for _, url in calls), 1)
            browser.close()

    def test_refresh_focus_only_rebinds_same_target(self):
        from playwright.sync_api import Error, expect, sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error as exc:
                self.skipTest('Optional Chromium unavailable: ' + str(exc))
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/')
            main_play = page.locator('.delivery-card').get_by_role('button', name='Play this build')
            expect(main_play).to_be_visible()
            main_play.focus()
            old = main_play.element_handle()
            with page.expect_response('**/api/refresh'):
                page.locator('#refresh').evaluate('(button) => button.click()')
            page.wait_for_function('(node) => !node.isConnected', arg=old)
            expect(main_play).to_be_focused()
            def replace_target(route):
                response = route.fetch()
                body = response.json()
                body['tools']['play'][0]['id'] = 'replacement'
                body['tools']['play'][0]['fingerprint'] = 'replacement-fingerprint'
                route.fulfill(response=response, json=body)
            page.route('**/api/refresh', replace_target)
            old = main_play.element_handle()
            with page.expect_response('**/api/refresh'):
                page.locator('#refresh').evaluate('(button) => button.click()')
            page.wait_for_function('(node) => !node.isConnected', arg=old)
            expect(main_play).to_be_visible()
            expect(main_play).not_to_be_focused()
            browser.close()

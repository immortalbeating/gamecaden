"""Browser tests for the response component using the real module and stylesheet."""
from functools import partial
import http.server
import importlib.util
from pathlib import Path
import shutil
import tempfile
import threading
import unittest


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Optional Playwright environment required')
class ReviewBrowserFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch(headless=True)
        except Exception as exc:
            cls.playwright.stop()
            raise unittest.SkipTest('Optional Chromium unavailable: ' + str(exc))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='response-browser-')
        self.root = Path(self.temp.name)
        source = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/panels/review-kit'
        for name in ('question-response.mjs', 'question-response.css'):
            shutil.copy(source / name, self.root / name)
        class Handler(http.server.SimpleHTTPRequestHandler):
            extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript'}
            def log_message(self, *args):
                pass
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(self.root)))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = 'http://127.0.0.1:%s' % self.server.server_port
        self.context = self.browser.new_context(viewport={'width': 1280, 'height': 720})
        self.page = self.context.new_page()

    def tearDown(self):
        self.context.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()


class ReviewResponseBrowser(ReviewBrowserFixture):
    def setUp(self):
        super().setUp()
        (self.root / 'response-fixture.html').write_text("""<!doctype html><meta charset="utf-8">
<style>:root {--text:#eee;--text-2:#aaa;--line:#444;--line-strong:#666;--panel:#252525;--bg:#181818} body{background:#181818;color:#eee;margin:20px;font:14px sans-serif} #host{max-width:360px}</style>
<link rel="stylesheet" href="question-response.css"><div id="host"></div>
<script type="module">
import {renderResponse,responseProblem,responseSummary} from './question-response.mjs';
window.answer = null; window.preview = null;
window.show = (response, initial=null, disabled=false, language='en') => {
  window.item = {question:{response}}; window.answer = initial;
  renderResponse(document.querySelector('#host'), {item:window.item,entry:{answer:initial},disabled,language,
    onAnswer:a=>window.answer=a,onPreview:id=>window.preview=id});
};
window.problem = note => responseProblem(window.item,window.answer,note,'en');
window.summary = () => responseSummary(window.item,window.answer,'en');
window.ready = true;
</script>""", encoding='utf-8')
        self.page.goto(self.origin + '/response-fixture.html')
        self.page.wait_for_function('window.ready')

    def show(self, response, initial=None, disabled=False, language='en'):
        self.page.evaluate('args => window.show(...args)', [response, initial, disabled, language])

    def test_choice_preview_exclusivity_and_validation(self):
        response = {'mode': 'single', 'recommended': ['b'], 'choices': [
            {'id': 'a', 'label': 'Alpha', 'candidate': 'v1'},
            {'id': 'b', 'label': 'Beta', 'detail': 'Recommended option'}]}
        self.show(response, language='zh-CN')
        self.assertEqual(self.page.locator('input:checked').count(), 0)
        self.assertIn('推荐', self.page.locator('.qr-choice').nth(1).inner_text())
        self.page.locator('[data-qr-preview=v1]').click()
        self.assertEqual(self.page.evaluate('window.preview'), 'v1')
        self.assertIsNone(self.page.evaluate('window.answer'))
        self.page.locator('[data-qr-choice=a]').check()
        self.assertEqual(self.page.evaluate('window.answer'), {'kind': 'choice', 'ids': ['a']})
        self.assertEqual(self.page.evaluate('window.summary()'), 'Alpha')
        response['choices'].append({'id':'c','label':'Gamma'})
        response.update(mode='multiple', min=2, max=2, recommended=[])
        self.show(response)
        self.page.locator('[data-qr-choice=a]').check()
        self.assertIn('at least', self.page.evaluate("window.problem('')"))
        response.update(min=1, exclusive=['b'])
        self.show(response)
        self.page.locator('[data-qr-choice=a]').check()
        self.page.locator('[data-qr-choice=b]').check()
        self.assertEqual(self.page.evaluate('window.answer.ids'), ['b'])
        self.page.locator('[data-qr-choice=a]').check()
        self.assertEqual(self.page.evaluate('window.answer.ids'), ['a'])
        self.show(response, disabled=True)
        self.assertTrue(self.page.locator('[data-qr-choice=a]').is_disabled())

    def test_checklist_preview_exception_notes_and_restore(self):
        response = {'mode': 'checklist', 'rows': [
            {'id': str(i), 'label': 'Weapon ' + str(i), 'before': 'Old', 'after': 'New'} for i in range(1, 5)]}
        self.show(response)
        row = self.page.locator('[data-qr-row="1"]')
        row.locator('[data-kind=adjust]').click()
        row.locator('textarea').fill('Change this')
        self.assertEqual(self.page.evaluate('document.activeElement.dataset.qrNote'), '1')
        self.assertIn('Complete every', self.page.evaluate("window.problem('')"))
        self.page.locator('[data-qr-action=batch]').click()
        self.page.locator('[data-qr-include="3"]').uncheck()
        self.page.locator('[data-qr-action=apply]').click()
        answer = self.page.evaluate('window.answer')
        self.assertEqual({r['id'] for r in answer['rows']}, {'1', '2', '4'})
        self.assertEqual(next(r for r in answer['rows'] if r['id'] == '1')['note'], 'Change this')
        self.show(response, answer)
        self.page.locator('[data-qr-filter]').select_option('pending')
        self.assertEqual(self.page.locator('[data-qr-row]').count(), 1)
        self.page.locator('[data-qr-row="3"] [data-kind=revise]').click()
        self.assertEqual(self.page.evaluate("window.problem('')"), '')
        self.assertIn('Weapon 1: Agree with adjustments — Change this', self.page.evaluate('window.summary()'))
        self.page.set_viewport_size({'width': 320, 'height': 800})
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 320)

    def test_batch_is_limited_to_filtered_preview(self):
        response = {'mode': 'checklist', 'rows': [
            {'id': str(i), 'label': 'Weapon ' + str(i), 'before': 'Old', 'after': 'New'} for i in range(1, 4)]}
        self.show(response)
        self.page.locator('[data-qr-search]').fill('Weapon 2')
        self.page.locator('[data-qr-action=batch]').click()
        self.assertEqual(self.page.locator('[data-qr-include]').count(), 1)
        self.page.locator('[data-qr-action=apply]').click()
        self.assertEqual(self.page.evaluate('window.answer.rows'), [{'id': '2', 'kind': 'keep', 'note': ''}])

    def test_confirm_and_open(self):
        self.show({'mode': 'confirm'})
        self.page.locator('[data-kind=adjust]').click()
        self.assertIn('adjustments', self.page.evaluate("window.problem('')"))
        self.assertEqual(self.page.evaluate("window.problem('smaller')"), '')
        self.show({'mode': 'open'})
        self.assertIsNone(self.page.evaluate('window.answer'))
        self.assertEqual(self.page.evaluate("window.problem('observation')"), '')
        self.assertIn('item note', self.page.locator('#host').inner_text())

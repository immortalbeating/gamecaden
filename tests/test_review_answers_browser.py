"""End-to-end answer checks against a prepared review and its real local receiver."""
import importlib.util
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Optional Playwright environment required')
class ReviewAnswersBrowser(unittest.TestCase):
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
        self.temp = tempfile.TemporaryDirectory(prefix='review-answer-e2e-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.entry = self.root / 'entry'
        self.report = self.root / 'deliveries/reviews/example/r1/review.md'
        self.report.parent.mkdir(parents=True)
        responses = [
            {'item':'single','mode':'single','choices':[{'id':'a','label':'Alpha'},{'id':'b','label':'Beta'}],'recommended':['b']},
            {'item':'confirm','mode':'confirm'},
            {'item':'multiple','mode':'multiple','choices':[{'id':'a','label':'Lighting'},{'id':'b','label':'Ground'},{'id':'none','label':'Neither'}],'min':1,'max':2,'exclusive':['none']},
            {'item':'list','mode':'checklist','rows':[{'id':str(i),'label':'Weapon '+str(i),'before':'Old '+str(i),'after':'New '+str(i)} for i in range(1,4)]},
            {'item':'open','mode':'open'}
        ]
        markers = ''.join('<!-- gamecaden:review:response ' + json.dumps(r, ensure_ascii=False) + ' -->\n' for r in responses)
        table = ('## Items <!-- gamecaden:review:items -->\n| ID | Title | Position | Options | Evidence | Impact |\n'
                 '| --- | --- | --- | --- | --- | --- |\n')
        for item in ('single','confirm','multiple','list','open','legacy'):
            table += '| ' + item + ' | Question ' + item + ' | Proposed direction | ' + ('First<br>Second' if item == 'legacy' else '-') + ' | - | Impact |\n'
        self.report.write_text(markers + table, encoding='utf-8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        cli = [sys.executable, '-B', str(SCRIPT)]
        subprocess.run(cli + ['prepare','--root',str(self.root),'--entry','entry','--report',str(self.report),
                              '--port',str(port),'--language','en','--idle-seconds','90'], check=True, capture_output=True)
        self.process = subprocess.Popen(cli + ['serve','--entry',str(self.entry)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.addCleanup(self.stop_server)
        self.origin = 'http://127.0.0.1:' + str(port)
        for _ in range(150):
            try:
                self.receiver()
                break
            except OSError:
                if self.process.poll() is not None:
                    self.fail('Review server exited: ' + self.process.stderr.read().decode(errors='replace'))
                time.sleep(.05)
        else:
            self.fail('Review server did not start')
        self.context = self.browser.new_context(viewport={'width':1280,'height':900})
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.page.goto(self.origin + '/entry/index.html#item=single')
        self.page.locator('[data-qr-choice=a]').wait_for()

    def stop_server(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        self.process.stderr.close()

    def receiver(self):
        with urllib.request.urlopen(self.origin + '/api/round-feedback', timeout=2) as response:
            return json.load(response)

    def select(self, item, selector):
        self.page.evaluate("id => { location.hash = 'item=' + id; }", item)
        self.page.locator(selector).wait_for()

    def export(self):
        self.page.locator('[data-act=export]').click()
        value = json.loads(self.page.locator('dialog[open] pre').inner_text())
        self.page.locator('dialog[open] [data-close]').click()
        return {row['itemId']:row for row in value['entries']}

    def test_answers_receipt_retry_export_and_legacy(self):
        page = self.page
        self.assertEqual(page.locator('[data-qr-choice]:checked').count(), 0)
        self.assertIn('Recommended', page.locator('.qr-choice').nth(1).inner_text())
        page.locator('[data-qr-choice=a]').check()
        page.locator('[data-act=note]').fill('Prefer the first')
        self.select('confirm', '[data-kind=adjust]')
        page.locator('[data-kind=adjust]').click()
        self.assertTrue(page.locator('[data-response-problem]').is_visible())
        page.locator('[data-act=note]').fill('Tune the size')
        self.assertTrue(page.locator('[data-response-problem]').is_hidden())

        self.select('multiple', '[data-qr-choice=none]')
        page.locator('[data-qr-choice=a]').check()
        page.locator('[data-qr-choice=none]').check()
        self.assertFalse(page.locator('[data-qr-choice=a]').is_checked())
        page.locator('[data-qr-choice=a]').check()
        self.assertFalse(page.locator('[data-qr-choice=none]').is_checked())
        page.locator('[data-qr-choice=b]').check()

        self.select('list', '[data-qr-row="1"]')
        page.locator('[data-qr-row="1"] [data-kind=adjust]').click()
        page.locator('[data-qr-note="1"]').fill('Use a shorter name')
        page.locator('[data-qr-action=batch]').click()
        page.locator('[data-qr-include="3"]').uncheck()
        page.locator('[data-qr-action=apply]').click()
        self.assertTrue(page.locator('[data-response-problem]').is_visible())
        page.reload()
        page.locator('[data-qr-row="1"]').wait_for()
        self.assertEqual(page.locator('[data-qr-note="1"]').input_value(), 'Use a shorter name')
        page.locator('[data-qr-row="3"] [data-kind=revise]').click()
        page.locator('[data-qr-note="3"]').fill('Try another name')
        self.assertTrue(page.locator('[data-response-problem]').is_hidden())

        self.select('open', '.qr-response')
        page.locator('[data-act=note]').fill('Open observation')
        self.select('legacy', '[data-act=question-option][value="1"]')
        page.locator('[data-act=question-option][value="1"]').check()
        page.locator('[data-act=note]').fill('Legacy note')
        rows = self.export()
        self.assertEqual(rows['single']['answer'], {'kind':'choice','ids':['a']})
        self.assertEqual(rows['confirm']['answer'], {'kind':'adjust'})
        self.assertEqual(rows['confirm']['note'], 'Tune the size')
        self.assertEqual(rows['multiple']['answer'], {'kind':'choice','ids':['a','b']})
        self.assertEqual({r['id']:r['kind'] for r in rows['list']['answer']['rows']}, {'1':'adjust','2':'keep','3':'revise'})
        self.assertEqual(rows['open']['answer'], None)
        self.assertEqual(rows['legacy']['answer'], {'kind':'choose','option':'Second'})

        attempts = []
        def drop_response(route):
            if route.request.method == 'POST' and route.request.url.endswith('/api/round-feedback'):
                attempts.append(route.request.post_data_json)
                result = route.fetch()
                self.assertEqual(result.status, 200)
                route.abort('failed')
            else:
                route.continue_()
        page.route('**/api/round-feedback', drop_response)
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submission failed')")
        self.assertEqual(len(self.receiver()['submissions']), 1)

        page.unroute('**/api/round-feedback', drop_response)
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("!document.querySelector('[data-act=submit-round]').disabled")
        self.assertEqual(len(self.receiver()['submissions']), 1)
        receipt = self.receiver()['submissions'][0]['feedback']
        self.assertEqual({r['itemId'] for r in receipt['entries']}, set(rows))
        self.assertEqual(receipt['entries'], attempts[0]['entries'])
        page.locator('[data-round-history] summary').click()
        history = page.locator('[data-round-history]').inner_text()
        self.assertIn('Alpha', history)
        self.assertIn('Agree with adjustments', history)
        self.assertIn('Use a shorter name', history)
        self.assertIn('Second', history)

        page.reload()
        page.locator('[data-act=question-option]:checked').wait_for()
        self.assertEqual(page.locator('[data-act=question-option]:checked').input_value(), '1')
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Legacy note')
        self.select('single', '[data-qr-choice=a]')
        self.assertTrue(page.locator('[data-qr-choice=a]').is_checked())
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Prefer the first')
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("!document.querySelector('[data-act=submit-round]').disabled")
        self.assertEqual(len(self.receiver()['submissions']), 1)

    def test_submitted_replies_in_fresh_browser_do_not_become_drafts(self):
        page = self.page
        page.locator('[data-qr-choice=a]').check()
        self.select('open', '[data-response-host]')
        page.locator('[data-act=note]').fill('Open response')
        self.select('confirm', '[data-kind=adjust]')
        page.locator('[data-act=note]').fill('Note only')
        self.select('multiple', '[data-qr-choice=b]')
        page.locator('[data-act=defer]').click()
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted')")
        other = self.browser.new_context()
        self.addCleanup(other.close)
        fresh = other.new_page()
        fresh.goto(self.origin + '/entry/index.html#item=single')
        fresh.locator('[data-qr-choice=a]').wait_for()
        fresh.wait_for_function("document.querySelectorAll('.review-counts b')[2]?.textContent === '4'")
        self.assertEqual(fresh.locator('.review-counts b').all_inner_texts(), ['4', '2', '4', '0'])
        self.assertEqual(fresh.locator('.progress .count').inner_text(), '0/6')
        self.assertEqual(fresh.locator('[data-qr-choice]:checked').count(), 0)
        fresh.locator('[data-level=full]').click()
        fresh.locator('[data-value=answered]').click()
        self.assertEqual(fresh.locator('.queue-count').inner_text(), '2 / 6')
        fresh.locator('[data-value=open]').click()
        self.assertEqual(fresh.locator('.queue-count').inner_text(), '4 / 6')

    def test_existing_legacy_draft_is_restored_and_submitted(self):
        manifest_bytes = (self.entry / 'review-manifest.json').read_bytes()
        manifest = json.loads(manifest_bytes)
        storage_key = 'gamecaden.review-kit:' + manifest['review']['id'] + ':' + str(manifest['review']['round'])
        old_draft = {'entries': {'legacy': {'answer': {'kind': 'choose', 'option': 'Second'},
                     'note': 'Earlier draft', 'manifestSha256': hashlib.sha256(manifest_bytes).hexdigest()}},
                     'general': 'Earlier general note'}
        context = self.browser.new_context()
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(self.origin + '/entry/index.html#item=legacy')
        page.locator('[data-act=question-option]').first.wait_for()
        page.evaluate('([key, data]) => localStorage.setItem(key, JSON.stringify(data))', [storage_key, old_draft])
        page.reload()
        page.locator('[data-act=question-option]:checked').wait_for()
        self.assertEqual(page.locator('[data-act=question-option]:checked').input_value(), '1')
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Earlier draft')
        self.assertEqual(page.locator('[data-act=general]').input_value(), 'Earlier general note')
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted')")
        feedback = self.receiver()['submissions'][0]['feedback']
        self.assertEqual(feedback['entries'][0]['answer'], {'kind':'choose','option':'Second'})
        self.assertEqual(feedback['entries'][0]['note'], 'Earlier draft')
        self.assertEqual(feedback['general'], 'Earlier general note')
        page.reload()
        page.locator('[data-act=question-option]').first.wait_for()
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Earlier draft')
        page.locator('[data-act=submit-round]').click()
        page.wait_for_function("!document.querySelector('[data-act=submit-round]').disabled")
        self.assertEqual(len(self.receiver()['submissions']), 1)

    def test_incomplete_answers_are_withheld_and_preserved(self):
        self.page.locator('[data-qr-choice=a]').check()
        self.select('confirm', '[data-kind=adjust]')
        self.page.locator('[data-kind=adjust]').click()
        self.select('list', '[data-qr-row="1"]')
        self.page.locator('[data-qr-row="1"] [data-kind=revise]').click()
        self.page.locator('[data-qr-note="1"]').fill('Revise this row')
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('withheld')")
        submissions = self.receiver()['submissions']
        self.assertEqual(len(submissions), 1)
        self.assertEqual([row['itemId'] for row in submissions[0]['feedback']['entries']], ['single'])
        self.page.reload()
        self.page.locator('[data-qr-row="1"]').wait_for()
        self.assertEqual(self.page.locator('[data-qr-note="1"]').input_value(), 'Revise this row')
        self.assertTrue(self.page.locator('[data-response-problem]').is_visible())
        self.select('confirm', '[data-kind=adjust]')
        self.assertEqual(self.page.locator('[data-kind=adjust]').get_attribute('aria-pressed'), 'true')
        self.assertTrue(self.page.locator('[data-response-problem]').is_visible())


if __name__ == '__main__':
    unittest.main()

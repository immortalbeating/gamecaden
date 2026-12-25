import hashlib
import json
from pathlib import Path
from test_workflow_overview_entry import free_port
import subprocess
import sys
import urllib.error
import urllib.request
from test_review_browser import ReviewBrowserFixture


class ReviewQuestionsBrowser(ReviewBrowserFixture):
    def test_real_service_opens_registered_sibling_and_keeps_the_original_draft(self):
        script = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'
        root = self.root.resolve()
        overview = root / 'workspace/deliveries/entries/overview'
        overview.mkdir(parents=True)
        ports, rows = [], []
        for number in ('r1', 'r2'):
            report = root / f'workspace/deliveries/reviews/demo/{number}/review.md'
            report.parent.mkdir(parents=True)
            report.write_text('## Items <!-- gamecaden:review:items -->\n'
                              '| ID | Title | Position | Options | Evidence | Impact |\n'
                              '| --- | --- | --- | --- | --- | --- |\n'
                              f'| q | Question {number} | Proposal | A<br>B | - | Test |\n', encoding='utf-8')
            entry = root / f'workspace/deliveries/entries/demo/{number}'
            port = free_port()
            self.assertNotIn(port, ports)
            ports.append(port)
            subprocess.run([sys.executable, '-B', str(script), 'prepare', '--root', str(root),
                            '--entry', str(entry), '--report', str(report), '--language', 'zh-CN',
                            '--port', str(port), '--idle-seconds', '6'], check=True, capture_output=True)
            sha = hashlib.sha256((entry / 'review-manifest.json').read_bytes()).hexdigest()
            rows.append({'id': number, 'title': number, 'current': number == 'r2',
                         'report': report.relative_to(root).as_posix(), 'item': 'q',
                         'entry': entry.relative_to(root).as_posix(), 'manifest_sha256': sha})
        targets = root / 'targets.json'
        targets.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': rows}), encoding='utf-8')
        cfg = {'schema': 'gamecaden.overview-entry.v1', 'root': str(root),
               'entry': overview.relative_to(root).as_posix(), 'delivery_root': 'workspace/deliveries',
               'targets': targets.name, 'targets_revision': 'sha256:' + hashlib.sha256(targets.read_bytes()).hexdigest()}
        (overview / 'overview-entry.json').write_text(json.dumps(cfg), encoding='utf-8')
        result = subprocess.run([sys.executable, '-B', str(script), 'open', '--no-browser',
                                 '--entry', str(root / rows[1]['entry'])], check=True, capture_output=True)
        url = json.loads(result.stdout)['url']
        self.page.goto(url)
        menu = self.page.locator('.round-switch')
        menu.wait_for()
        self.assertTrue(menu.locator('button').is_disabled())
        self.page.locator('[data-act=note]').fill('本轮草稿')
        menu.locator('select').select_option('r1')
        with self.page.expect_popup(timeout=12000) as popup:
            menu.locator('button').click()
        other = popup.value
        other.locator('.round-switch').wait_for()
        self.assertIn(rows[0]['manifest_sha256'] + '#item=q', other.url)
        self.assertEqual(other.locator('[data-act=note]').input_value(), '')
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), '本轮草稿')
        self.assertFalse(list((root / 'workspace').rglob('feedback.json')))
        # A GET cannot launch anything. A POST needs the local page's token.
        origin = f'http://127.0.0.1:{ports[1]}'
        req = urllib.request.Request(origin + '/api/open-review-round', data=b'{}',
                                     headers={'Content-Type': 'application/json', 'Origin': origin})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(error.exception.code, 403)
        error.exception.close()
        targets.write_bytes(targets.read_bytes() + b' ')
        menu.locator('button').click()
        self.page.get_by_text('无法打开审阅轮次，请重试。').wait_for(timeout=5000)
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), '本轮草稿')

    def test_registered_round_switch_preserves_draft_and_history(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'switch', 'round': 1, 'language': 'zh-CN'}, 'items': [
            {'id': 'q', 'title': 'Question', 'question': {'position': 'Position', 'options': [], 'impact': 'Impact'}}]}
        raw = json.dumps(manifest).encode()
        (self.root / 'review-manifest.json').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        calls, submissions = [], [{'feedback': {'entries': [{'itemId': 'q', 'note': 'Earlier submission'}]}, 'handling': {}}]
        state = {'mode': 'ok'}
        rounds = [{'id': 'r1', 'title': '第一轮', 'current': False}, {'id': 'r2', 'title': '第二轮', 'current': True}]
        def registry(route):
            self.assertIn('manifestSha256=' + digest, route.request.url)
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'token': 'round-token', 'revision': 'rev', 'selected': 'r1', 'rounds': rounds}))
        def opening(route):
            calls.append(route.request.post_data_json)
            self.assertEqual(route.request.headers['x-gamecaden-token'], 'round-token')
            if state['mode'] == 'fail':
                route.fulfill(status=409, body='conflict')
            else:
                url = 'https://example.com/' if state['mode'] == 'invalid' else self.origin + '/?round=r2'
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'url': url}))
        def feedback(route):
            self.assertEqual(route.request.method, 'GET')
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'enabled': True, 'token': 'feedback-token', 'manifestSha256': digest, 'submissions': submissions}))
        self.page.route('**/api/review-rounds?*', registry)
        self.page.route('**/api/open-review-round', opening)
        self.page.route('**/api/round-feedback*', feedback)
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('[data-act=note]').fill('Draft remains')
        switch = self.page.locator('.round-switch')
        switch.wait_for(state='visible')
        self.assertIn('当前页', switch.locator('option').nth(0).inner_text())
        self.assertIn('本轮', switch.locator('option').nth(1).inner_text())
        self.page.locator('[data-round-history]').wait_for(state='visible')
        self.page.locator('[data-round-history] summary').click()
        self.assertIn('Earlier submission', self.page.locator('[data-round-history]').inner_text())
        self.page.evaluate('() => { window.open = (url) => { window.openedRound = url; return {opener: window}; }; }')
        switch.locator('select').select_option('r2')
        switch.locator('button').click()
        self.page.wait_for_function('() => window.openedRound !== undefined')
        self.assertEqual(self.page.evaluate('window.openedRound'), self.origin + '/?round=r2')
        self.assertEqual(calls[-1], {'id': 'r2', 'revision': 'rev', 'manifestSha256': digest})
        state['mode'] = 'fail'
        switch.locator('button').click()
        self.page.get_by_text('无法打开审阅轮次，请重试。').wait_for()
        state['mode'] = 'invalid'
        switch.locator('button').click()
        self.page.wait_for_function("() => document.querySelector('.round-switch button').disabled === false")
        self.assertEqual(len(calls), 3)
        self.page.get_by_text('无法打开审阅轮次，请重试。').wait_for()
        self.assertEqual(self.page.evaluate('window.openedRound'), self.origin + '/?round=r2')
        state['mode'] = 'ok'
        self.page.evaluate('() => { window.open = () => null; }')
        switch.locator('button').click()
        switch.get_by_role('link', name='打开所选轮次').wait_for()
        self.assertEqual(switch.get_by_role('link').get_attribute('href'), self.origin + '/?round=r2')
        self.page.set_viewport_size({'width': 375, 'height': 800})
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 375)
        self.page.reload()
        self.page.locator('[data-act=note]').wait_for()
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Draft remains')
        self.page.locator('[data-round-history] summary').click()
        self.assertIn('Earlier submission', self.page.locator('[data-round-history]').inner_text())

    def test_round_switch_single_static_and_english(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'single', 'round': 1, 'language': 'en'}, 'items': []}
        path = self.root / 'review-manifest.json'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        registry = {'token': 'token', 'revision': 'rev', 'selected': 'one', 'rounds': [{'id': 'one', 'title': 'Round one', 'current': True}]}
        self.page.route('**/api/review-rounds?*', lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps(registry)))
        self.page.goto(self.origin)
        self.page.get_by_text('Only one review round is registered').wait_for()
        self.assertEqual(self.page.locator('.round-switch select:visible').count(), 0)
        manifest['review'].pop('round')
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.page.reload()
        self.page.locator('.stage').wait_for()
        self.assertTrue(self.page.locator('.round-switch').is_hidden())
        registry['selected'] = 'not-registered'
        manifest['review']['round'] = 1
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.page.reload()
        self.page.locator('.stage').wait_for()
        self.assertTrue(self.page.locator('.round-switch').is_hidden())
        self.page.unroute('**/api/review-rounds?*')
        self.page.reload()
        self.page.locator('.stage').wait_for()
        self.assertTrue(self.page.locator('.round-switch').is_hidden())

    def test_question_mixed_navigation_draft_export_and_receiver(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'round', 'round': 1, 'language': 'en'}, 'items': [
            {'id': 'q', 'title': 'Question', 'refs': [{'label': 'Evidence', 'url': 'preview.html'}], 'question': {'position': 'Current position', 'options': ['First', 'Second'], 'impact': 'Impact'}},
            {'id': 'media', 'title': 'Media', 'candidates': [{'id': 'v1', 'media': {'kind': 'image', 'url': 'image.png'}}]}]}
        raw = json.dumps(manifest).encode()
        (self.root / 'review-manifest.json').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        submissions = []
        attempts = []
        token = ['token']
        def route_handler(route):
            req = route.request
            if req.url.endswith('/api/round-feedback-preflight'):
                entries = req.post_data_json['entries']
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'eligible': [{'itemId': row['itemId']} for row in entries], 'observations': [], 'problems': []}))
                return
            if req.method == 'POST':
                data = req.post_data_json
                self.assertEqual(req.headers['x-gamecaden-token'], token[0])
                attempts.append(data)
                if len(attempts) == 1:
                    token[0] = 'new-token'
                    route.abort('failed')
                    return
                submissions.append({'submissionId': data['submissionId'], 'feedback': data, 'handling': {}})
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'enabled': True, 'token': token[0], 'manifestSha256': digest, 'submissions': submissions}))
        self.page.route('**/api/round-feedback*', route_handler)
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('[data-answer=keep]').wait_for()
        self.assertIn('Current position', self.page.locator('.question-view').inner_text())
        self.assertEqual(self.page.locator('.question-view a').inner_text(), 'Evidence')
        self.assertEqual(self.page.locator('.inspector h2').count(), 0)
        self.assertIn('primary', self.page.locator('[data-act=submit-round]').get_attribute('class'))
        self.page.locator('[data-act=question-option][value="1"]').check()
        self.page.locator('[data-act=note]').fill('Comment')
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submission failed')")
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted')")
        self.assertEqual(attempts[0], attempts[1])
        self.assertEqual(submissions[0]['feedback']['entries'][0], {'itemId': 'q', 'answer': {'kind': 'choose', 'option': 'Second'}, 'note': 'Comment'})
        self.page.locator('[data-act=general]').fill('Supplement')
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted')")
        self.page.wait_for_timeout(200)
        self.assertEqual(submissions[1]['feedback']['entries'], [])
        self.assertEqual(submissions[1]['feedback']['general'], 'Supplement')
        self.page.reload()
        self.page.locator('[data-answer=keep]').wait_for()
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Comment')
        self.page.locator('[data-act=export]').click()
        exported = json.loads(self.page.locator('dialog[open] pre').inner_text())
        self.assertEqual(exported['entries'][0]['answer']['option'], 'Second')
        self.page.locator('dialog[open] [data-close]').click()
        self.page.goto(self.origin + '/#item=media&candidate=v1')
        self.page.locator('[data-decision=accept]:enabled').wait_for()

    def test_bound_media_question_and_withheld_draft(self):
        image_sha = hashlib.sha256(self.image).hexdigest()
        media = {'kind': 'image', 'url': 'image.png', 'sha256': image_sha}
        source = {'path': 'image.png', 'sha256': image_sha}
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'mixed', 'round': 1, 'language': 'en'}, 'items': [
            {'id': 'q', 'title': 'Question', 'question': {'position': 'Position', 'options': [], 'impact': 'Impact'}},
            {'id': 'bound', 'title': 'Bound', 'candidates': [{'id': 'v1', 'media': media, 'source': source}]},
            {'id': 'withheld', 'title': 'Withheld', 'candidates': [{'id': 'v1', 'media': media, 'source': source}]},
        ]}
        raw = json.dumps(manifest).encode()
        (self.root / 'review-manifest.json').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        submissions, examined = [], []
        def handler(route):
            request = route.request
            if request.url.endswith('preflight'):
                rows = request.post_data_json['entries']
                examined.append(rows)
                problems = [{'itemId': 'withheld', 'problems': ['source unavailable']}] if any(r['itemId'] == 'withheld' for r in rows) else []
                result = {'eligible': [{'itemId': r['itemId']} for r in rows if r['itemId'] != 'withheld'], 'observations': [], 'problems': problems}
                route.fulfill(status=200, content_type='application/json', body=json.dumps(result))
                return
            if request.method == 'POST':
                data = request.post_data_json
                submissions.append({'submissionId': data['submissionId'], 'feedback': data, 'handling': {}})
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'enabled': True, 'token': 'token', 'manifestSha256': digest, 'submissions': submissions}))
        self.page.route('**/api/round-feedback*', handler)
        self.page.goto(self.origin + '/#item=bound&candidate=v1')
        self.page.locator('[data-decision=accept]:enabled').click()
        self.page.wait_for_timeout(400)
        self.page.reload()
        self.page.locator('[data-decision=accept]:enabled').wait_for()
        self.page.goto(self.origin + '/#item=withheld&candidate=v1')
        self.page.locator('[data-decision=accept]:enabled').wait_for()
        self.page.locator('[data-act=note]').fill('Note only')
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('[data-answer=keep]').click()
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Drafts withheld')")
        rows = {row['itemId']: row for row in examined[-1]}
        self.assertFalse(rows['bound']['stale'])
        self.assertEqual(rows['bound']['verification']['state'], 'bound')
        self.assertTrue(rows['bound']['reviewDigest'].startswith('review:'))
        self.assertFalse(rows['withheld']['stale'])
        self.assertEqual(rows['withheld']['note'], 'Note only')
        self.assertEqual({r['itemId'] for r in submissions[0]['feedback']['entries']}, {'q', 'bound'})
        self.assertIn('source unavailable', self.page.locator('.round-status').inner_text())
        self.page.goto(self.origin + '/#item=withheld')
        self.page.locator('[data-act=note]').wait_for()
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Note only')

    def test_empty_round_allows_general_feedback(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'empty', 'round': 1}, 'items': []}
        raw = json.dumps(manifest).encode()
        (self.root / 'review-manifest.json').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        submissions = []
        def handler(route):
            request = route.request
            if request.url.endswith('preflight'):
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'eligible': [], 'observations': [], 'problems': []}))
                return
            if request.method == 'POST':
                data = request.post_data_json
                submissions.append({'submissionId': data['submissionId'], 'feedback': data, 'handling': {}})
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'enabled': True, 'token': 'token', 'manifestSha256': digest, 'submissions': submissions}))
        self.page.route('**/api/round-feedback*', handler)
        self.page.goto(self.origin)
        self.page.locator('[data-level=simple]').click()
        self.assertTrue(self.page.locator('.stage-col').is_hidden())
        self.page.locator('[data-act=general]').fill('General opinion')
        self.page.locator('[data-level=full]').click()
        self.assertEqual(self.page.locator('[data-act=general]').input_value(), 'General opinion')
        self.page.locator('[data-level=simple]').click()
        self.page.locator('[data-act=submit-round]').click()
        self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted')")
        self.assertEqual(submissions[0]['feedback']['general'], 'General opinion')
        self.assertEqual(submissions[0]['feedback']['entries'], [])

    def test_reconfirm_question_preserves_stale_note(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'stale', 'round': 1}, 'items': [
            {'id': 'q', 'question': {'position': 'Before', 'options': ['One'], 'impact': 'Impact'}}]}
        path = self.root / 'review-manifest.json'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('[data-answer=keep]').click()
        self.page.locator('[data-act=note]').fill('Preserve this')
        self.page.wait_for_timeout(400)
        manifest['items'][0]['question']['position'] = 'Changed'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.page.reload()
        self.page.locator('[data-answer=keep]').wait_for()
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Preserve this')
        self.page.locator('[data-answer=keep]').click()
        self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Preserve this')
        self.page.locator('[data-act=export]').click()
        rows = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries']
        self.assertEqual(rows[0]['answer'], {'kind': 'keep'})
        self.assertEqual(rows[0]['note'], 'Preserve this')

    def test_open_question_has_no_agreement_or_invented_options(self):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'open', 'round': 1}, 'items': [
            {'id': 'q', 'title': 'Open question', 'question': {'position': '', 'options': [], 'impact': ''}}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('[data-answer=revise]').wait_for()
        self.assertEqual(self.page.locator('[data-answer=keep]').count(), 0)
        self.assertEqual(self.page.locator('[data-act=question-option]').count(), 0)
        self.page.locator('[data-act=note]').fill('My view')
        self.page.locator('[data-act=export]').click()
        entries = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries']
        self.assertEqual(entries[0], {'itemId': 'q', 'answer': None, 'note': 'My view'})

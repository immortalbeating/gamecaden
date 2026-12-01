import hashlib
import json
from test_review_browser import ReviewBrowserFixture


class ReviewQuestionsBrowser(ReviewBrowserFixture):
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
        self.page.locator('[data-act=question-option]').select_option('1')
        self.page.locator('[data-act=note]').fill('Comment')
        self.page.screenshot(path=str(__import__('pathlib').Path(__import__('tempfile').gettempdir()) / 'gamecaden-question-review.png'))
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
        self.page.locator('[data-act=general]').fill('General opinion')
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

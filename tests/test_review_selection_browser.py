"""Browser checks for question selection and round feedback using isolated fixtures."""
import hashlib
import json

from test_review_browser import ReviewBrowserFixture


class ReviewSelectionBrowser(ReviewBrowserFixture):
    def test_selection_and_submission_in_both_languages(self):
        for language in ('en', 'zh-CN'):
            with self.subTest(language=language):
                self.context.clear_cookies()
                self.page.goto(self.origin)
                self.page.evaluate('localStorage.clear()')
                manifest = {'schema': 'gamecaden.review-manifest.v1',
                            'review': {'id': 'selection-' + language, 'round': 1, 'language': language},
                            'items': [
                                {'id': 'q', 'title': 'Question', 'question': {'position': 'Proposal', 'options': ['First', 'Second'], 'impact': 'Impact'}},
                                {'id': 'other', 'title': 'Other', 'question': {'position': 'Other proposal', 'options': [], 'impact': ''}}]}
                raw = json.dumps(manifest).encode()
                (self.root / 'review-manifest.json').write_bytes(raw)
                digest = hashlib.sha256(raw).hexdigest()
                submissions = []
                cancel_during_preflight = False

                def handler(route):
                    request = route.request
                    if request.url.endswith('preflight'):
                        rows = request.post_data_json['entries']
                        if cancel_during_preflight:
                            self.page.locator('[data-answer=clear]').click()
                        route.fulfill(status=200, content_type='application/json', body=json.dumps({
                            'eligible': [{'itemId': row['itemId']} for row in rows], 'observations': [], 'problems': []}))
                        return
                    if request.method == 'POST':
                        data = request.post_data_json
                        submissions.append({'submissionId': data['submissionId'], 'feedback': data, 'handling': {}})
                    route.fulfill(status=200, content_type='application/json', body=json.dumps({
                        'enabled': True, 'token': 'token', 'manifestSha256': digest, 'submissions': submissions}))

                self.page.route('**/api/round-feedback*', handler)
                self.page.goto(self.origin + '/?language=' + language + '#item=q')
                select = self.page.locator('[data-act=question-option]')
                select.first.wait_for()
                cancel = self.page.locator('[data-answer=clear]')
                self.assertEqual(cancel.count(), 0)
                self.page.locator('[data-act=submit-round]').click()
                empty = '草稿中没有可提交的反馈' if language == 'zh-CN' else 'There is no feedback in the draft to submit'
                self.page.get_by_text(empty).wait_for()
                self.assertEqual(submissions, [])
                self.page.locator('[data-act=note]').fill('Preserved note')
                select.nth(1).check()
                self.assertTrue(select.nth(1).is_checked())
                self.assertEqual(cancel.count(), 1)
                cancel.click()
                self.assertEqual(self.page.locator('[data-act=question-option]:checked').count(), 0)
                self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Preserved note')
                self.assertEqual(self.feedback()['answer'], None)
                self.page.keyboard.press('Control+z')
                self.assertTrue(select.nth(1).is_checked())
                self.page.locator('[data-answer=keep]').click()
                self.assertEqual(self.page.locator('[data-act=question-option]:checked').count(), 0)
                self.assertEqual(self.page.locator('[data-answer=keep]').get_attribute('aria-pressed'), 'true')
                select.nth(0).check()
                self.assertEqual(self.page.locator('[data-answer=keep]').get_attribute('aria-pressed'), 'false')
                self.page.locator('[data-act=defer]').click()
                self.assertEqual(self.page.locator('[data-act=question-option]:checked').count(), 0)
                self.page.locator('[data-act=defer]').click()
                self.assertEqual(self.page.locator('[data-act=defer]').get_attribute('aria-pressed'), 'false')
                self.assertEqual(cancel.count(), 0)
                select.nth(1).check()
                self.page.locator('[data-index="1"]').first.click()
                self.page.locator('[data-index="0"]').first.click()
                self.assertTrue(select.nth(1).is_checked())
                self.page.locator('[data-act=submit-round]').click()
                self.page.wait_for_function("document.querySelector('.round-status').textContent.includes('Submitted') || document.querySelector('.round-status').textContent.includes('已提交')")
                self.assertEqual(submissions[0]['feedback']['entries'][0]['answer'], {'kind': 'choose', 'option': 'Second'})
                self.page.locator('[data-act=submit-round]').click()
                no_new = '没有新的反馈可提交；已提交的历史不变' if language == 'zh-CN' else 'There is no new feedback to submit; submitted history remains unchanged'
                self.page.get_by_text(no_new).wait_for()
                cancel.click()
                self.assertEqual(self.page.locator('[data-act=question-option]:checked').count(), 0)
                self.assertEqual(self.page.locator('[data-act=note]').input_value(), 'Preserved note')
                self.assertEqual(submissions[0]['feedback']['entries'][0]['answer']['option'], 'Second')
                self.page.locator('[data-round-history] summary').click()
                self.assertIn('Second', self.page.locator('[data-round-history]').inner_text())
                self.page.locator('[data-act=submit-round]').click()
                self.page.wait_for_function('() => !document.querySelector("[data-act=submit-round]").disabled')
                self.assertEqual(len(submissions), 1)
                select.nth(0).check()
                cancel_during_preflight = True
                self.page.locator('[data-act=submit-round]').click()
                self.page.wait_for_function('() => !document.querySelector("[data-act=submit-round]").disabled')
                self.assertEqual(self.page.locator('[data-act=question-option]:checked').count(), 0)
                self.assertEqual(len(submissions), 1)
                self.assertIn('草稿发生变化' if language == 'zh-CN' else 'draft changed',
                              self.page.locator('.round-status').inner_text())
                self.page.unroute('**/api/round-feedback*', handler)

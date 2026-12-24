"""Question previews, visual annotations and version-bound answers in one page."""
import hashlib
import json

from test_review_browser import ReviewBrowserFixture, png


class CandidateBrowser(ReviewBrowserFixture):
    def setUp(self):
        super().setUp()
        self.page.set_default_timeout(6000)
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        candidates, choices = [], []
        for key, content in [('A', self.image), ('B', png((220, 85, 50, 255))), ('C', png((80, 200, 100, 255)))]:
            path = self.root / (key + '.png')
            path.write_bytes(content)
            sha = hashlib.sha256(content).hexdigest()
            candidates.append({'id': key, 'source': {'path': path.name, 'sha256': sha},
                               'media': {'kind': 'image', 'url': path.name, 'sha256': sha}})
            choices.append({'id': key.lower(), 'candidate': key, 'label': 'Option ' + key})
        (self.root / 'brief.md').write_bytes(b'# Brief\nConsider contrast.\n')
        item = {'id': 'q', 'title': 'Which version?', 'refs': [{'label': 'Brief', 'url': 'brief.md'}],
                'question': {'position': 'Try B', 'impact': 'Changes the palette', 'options': [],
                             'response': {'mode': 'single', 'choices': choices, 'recommended': ['b']}},
                'candidates': candidates}
        payload = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'sample', 'language': 'en'}, 'items': [item]}
        (self.root / 'review-manifest.json').write_text(json.dumps(payload), encoding='utf8')
        self.page.goto(self.origin)
        self.page.locator('[data-qr-preview=C]').wait_for()

    def test_compare_and_annotate_without_answering_then_restore(self):
        page = self.page
        page.locator('[data-qr-preview=C]').click()
        page.locator('[data-candidate="2"].on').wait_for()
        page.locator('[data-compare=side]').click()
        page.locator('[data-compare=off]').click()
        self.assertEqual(page.locator('[data-qr-choice]:checked').count(), 0)
        page.locator('[data-zoom="8"]').click()
        page.locator('[data-view=annotate]').click()
        canvas = page.locator('.stage canvas').bounding_box()
        x, y = canvas['x'] + canvas['width']/2, canvas['y'] + canvas['height']/2
        page.mouse.move(x - 8, y - 8)
        page.mouse.down()
        page.mouse.move(x + 8, y + 8)
        page.mouse.up()
        page.locator('[data-region-text="0"]').fill('Keep the edge')
        page.locator('[data-qr-choice=c]').check()
        page.locator('[data-candidate="0"]').click()
        self.assertTrue(page.locator('[data-qr-choice=c]').is_checked())
        self.assertEqual(page.locator('[data-region-text]').count(), 0)
        page.locator('[data-act=question-view]').click()
        page.locator('.qm-document [data-block="1"]').click()
        page.get_by_role('button', name='Comment on paragraph').click()
        page.locator('.qm-pane textarea').last.fill('Increase contrast')
        page.get_by_role('button', name='Save comment').last.click()
        page.locator('.comment-list').wait_for()
        page.reload()
        page.locator('[data-qr-choice=c]:checked').wait_for()
        row = self.feedback()
        self.assertEqual(row['answer'], {'kind': 'choice', 'ids': ['c']})
        self.assertEqual(row['regions'][0]['candidateId'], 'C')
        self.assertEqual(row['regions'][0]['text'], 'Keep the edge')
        self.assertEqual(row['comments'][0]['note'], 'Increase contrast')
        self.assertEqual(self.errors, [])

    def test_changed_selected_image_is_withheld(self):
        page = self.page
        page.locator('[data-qr-choice=c]').check()
        self.assertEqual(self.feedback()['answer']['ids'], ['c'])
        (self.root / 'C.png').write_bytes(self.image)
        page.locator('[data-act=export]').click()
        data = json.loads(page.locator('dialog[open] pre').inner_text())
        self.assertEqual(data['entries'], [])
        self.assertIn('C', data['withheld'][0])
        self.assertEqual(self.errors, [])

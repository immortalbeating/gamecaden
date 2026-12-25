"""Exercise the real review service, the static kit and unmodified legacy records."""
import hashlib
import json
from test_workflow_overview_entry import free_port
import subprocess
import sys
from pathlib import Path
from test_review_browser import ReviewBrowserFixture

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'


class ReviewQueue(ReviewBrowserFixture):
    def prepare(self, media=None):
        self.page.set_default_timeout(6500)
        self.errors = []
        self.page.on('pageerror', lambda exc: self.errors.append(str(exc)))
        root = self.root.resolve()
        self.source = root / 'basis.md'
        self.source.write_text('# Current reading\n\nInspect the contrast.', encoding='utf8')
        self.report = root / 'review.md'
        labels = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
        items = json.dumps(labels)
        self.report.write_text(
            '<!-- gamecaden:review:request {"items":' + items + ',"kind":"decision","topic":"Treatment","blocks":"Next scene","batch":"Use the shown treatments"} -->\n'
            '<!-- gamecaden:review:request {"items":["P"],"kind":"experience","topic":"Play"} -->\n'
            '<!-- gamecaden:review:request {"items":["V"],"kind":"recheck"} -->\n'
            '<!-- gamecaden:review:request {"items":["H"],"kind":"delegated"} -->\n'
            '<!-- gamecaden:review:request {"items":["R"],"kind":"reference"} -->\n'
            '## Review <!-- gamecaden:review:items -->\n'
            '| ID | Question | Position | Options | Evidence | Impact |\n'
            '| --- | --- | --- | --- | --- | --- |\n' +
            ''.join(f'| {key} | {"Extra" if key == "G" else "Change"} {key} | {"-" if key == "F" else "Recommendation " + key} | - | [Basis](basis.md) | Layout |\n'
                    for key in [*labels, 'P', 'V', 'H', 'R']), encoding='utf8')
        self.entry = root / 'entries/sample'
        self.port = free_port()
        extra = []
        if media:
            (root / 'source.json').write_text(json.dumps(media), encoding='utf8')
            extra = ['--manifest', 'source.json']
        subprocess.run([sys.executable, '-B', str(SCRIPT), 'prepare', '--root', str(root),
                        '--entry', str(self.entry), '--report', str(self.report), '--language', 'en',
                        '--port', str(self.port), '--idle-seconds', '8', *extra], check=True, capture_output=True)
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), 'open', '--entry', str(self.entry),
                                 '--no-browser'], check=True, capture_output=True)
        self.url = json.loads(result.stdout)['url']
        self.page.goto(self.url)
        self.page.locator('[data-act=submit-round]').wait_for()
        self.dialog = self.page.locator('dialog[data-dialog=batch]')
        self.history = root / 'feedback.json'

    def choose(self, label):
        self.page.evaluate('id => location.hash = new URLSearchParams({item:id})', label)
        self.page.wait_for_function("id => document.querySelector('.question-view .mono')?.textContent === id", arg=label)

    def open_batch(self, page=None):
        page = page or self.page
        page.locator('[data-act=batch]').click()
        page.locator('[data-choice]').first.wait_for()

    def test_topic_exceptions_defer_undo_receipt_and_stale_material(self):
        self.prepare()
        page = self.page
        self.assertEqual(page.locator('.progress .count').inner_text(), '0/9')
        page.locator('.qm-output h1').wait_for()
        page.locator('[data-answer=revise]').click()
        self.choose('B')
        page.locator('[data-act=defer]').click()
        self.choose('C')
        page.locator('[data-act=note]').fill('Keep this observation')
        page.locator('[data-level=full]').click()
        page.locator('[data-act=search]').fill('Change')
        self.open_batch()
        self.assertEqual(self.dialog.locator('[data-choice]').count(), 2)
        self.assertIn('Recommendation D', self.dialog.inner_text())
        self.dialog.locator('[data-choice]').last.uncheck()
        self.dialog.locator('[data-apply]').click()
        self.dialog.wait_for(state='hidden')
        self.assertEqual(page.locator('.progress .count').inner_text(), '2/9')
        self.assertFalse(self.history.exists())
        page.locator('[data-act=undo-batch]').click()
        self.assertEqual(page.locator('.progress .count').inner_text(), '1/9')
        self.open_batch()
        self.dialog.locator('[data-apply]').click()
        self.dialog.wait_for(state='hidden')
        page.locator('[data-act=submit-round]').click()
        page.locator('[data-round-history]').wait_for()
        receipt = json.loads(self.history.read_bytes())
        entries = {e['itemId']: e for e in receipt['submissions'][0]['feedback']['entries']}
        self.assertEqual(set(entries), set('ABCDE'))
        self.assertTrue(entries['B']['deferred'])
        self.assertIsNone(entries['B']['answer'])
        self.assertEqual(entries['A']['answer'], {'kind': 'revise'})
        self.assertEqual(entries['C']['note'], 'Keep this observation')
        self.assertEqual(entries['D']['batch'], 'Use the shown treatments')
        self.assertEqual(entries['E']['answer'], {'kind': 'keep'})
        self.assertFalse(self.errors)
        page.locator('[data-act=search]').fill('')
        self.choose('G')
        self.open_batch()
        self.assertEqual(self.dialog.locator('[data-choice]').count(), 1)
        self.source.write_text('Different evidence', encoding='utf8')
        self.dialog.locator('[data-apply]').click()
        self.dialog.get_by_text('Items, evidence or feedback changed. Review the scope again.').wait_for()
        self.assertEqual(json.loads(self.history.read_bytes()), receipt)

    def test_another_tab_edits_while_preview_is_open(self):
        self.prepare()
        other = self.context.new_page()
        other.goto(self.url)
        self.open_batch()
        other.locator('[data-answer=revise]').click()
        other.wait_for_function("() => Object.values(localStorage).some(v => v.includes('revise'))")
        self.dialog.locator('[data-apply]').click()
        self.dialog.get_by_text('Items, evidence or feedback changed. Review the scope again.').wait_for()
        self.assertFalse(self.history.exists())
        self.assertFalse(self.errors)

    def test_large_legacy_catalog_filters_and_deep_links(self):
        self.page.set_default_timeout(6000)
        items = [{'id': f'row-{i}', 'group': 'actors', 'set': f'Set {i//5}', 'title': f'Motion {i}',
                  'candidates': [{'id': 'v1', 'media': {'kind': 'image', 'url': 'image.png'}}]}
                 for i in range(1200)]
        items[-1]['reviewPolicy'] = 'reference'
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'catalog', 'language': 'en'},
                    'groups': [{'id': 'actors', 'label': 'Actors'}], 'items': items}
        (self.root / 'review-manifest.json').write_text(json.dumps(manifest), encoding='utf8')
        page = self.page
        page.goto(self.origin + '/#item=row-1123')
        page.locator('[data-decision=accept]:enabled').wait_for()
        self.assertLess(page.locator('.row').count(), 30)
        self.assertEqual(page.locator('.row.active .name').inner_text(), 'Motion 1123')
        self.assertIn('Catalog feedback', page.locator('.progress').inner_text())
        self.assertEqual(page.locator('.progress .count').inner_text(), '0')
        self.assertIn('0/1199', page.locator('.progress').get_attribute('title'))
        page.locator('[data-act=note]').fill('Selection must stay')
        page.locator('[data-act=fold]').click()
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Selection must stay')
        page.locator('[data-act=search]').fill('Motion 807')
        page.locator('.row .name', has_text='Motion 807').click()
        self.assertIn('item=row-807', page.url)
        self.assertIn('Selection must stay', json.dumps(self.feedback()))
        page.locator('[data-act=search]').fill('')
        page.locator('[data-act=kind]').select_option('reference')
        page.locator('.row .name', has_text='Motion 1199').click()
        self.assertEqual(page.locator('[data-act=batch], [data-act=defer], [data-decision]').count(), 0)

    def test_group_media_requires_verified_members_and_unchanged_source(self):
        digest = hashlib.sha256(self.image).hexdigest()
        media = {'schema': 'gamecaden.review-manifest.v1',
                 'review': {'id': 'demo', 'language': 'en', 'round': 1, 'baseline': {'label': 'demo-1'}},
                 'items': [{'id': 'sprite-' + n, 'title': n,
                            'reviewRequest': {'kind': 'decision', 'topic': 'Motion', 'batch': 'Outline at 1x', 'batchId': 'motion-1'},
                            'candidates': [{'id': 'v1', 'source': {'path': 'image.png', 'sha256': digest},
                                            'media': {'kind': 'image', 'url': 'image.png', 'sha256': digest}}]}
                           for n in ['idle', 'dodge', 'impact']]}
        self.prepare(media)
        for label in ['idle', 'impact']:
            self.page.evaluate("label => location.hash = '#item=sprite-' + label", label)
            self.page.wait_for_function("label => document.querySelector('.item-title')?.textContent === label", arg=label)
            self.page.locator('[data-decision=accept]:enabled').wait_for()
        self.open_batch()
        self.assertEqual(self.dialog.locator('[data-choice]').count(), 2)
        self.dialog.locator('[data-apply]').click()
        self.dialog.wait_for(state='hidden')
        self.page.locator('[data-act=submit-round]').click()
        self.page.locator('[data-round-history]').wait_for()
        rows = json.loads(self.history.read_bytes())['submissions'][0]['feedback']['entries']
        self.assertEqual([e['itemId'] for e in rows], ['sprite-idle', 'sprite-impact'])
        self.assertTrue(all(e['decision'] == 'accept' and e['batch'] == 'Outline at 1x' for e in rows))
        self.assertFalse(self.errors)

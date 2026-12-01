"""Anonymous, isolated browser regressions for review draft integrity."""
import hashlib
import json
import shutil
import subprocess
import sys

import test_review_browser as base


class ReviewDraftBrowser(base.ReviewBrowserFixture):
    def image_manifest(self):
        self.manifest({'kind': 'image', 'url': 'image.png',
                       'sha256': hashlib.sha256(self.image).hexdigest()})

    def two_item_pages(self):
        self.image_manifest()
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'].append({**manifest['items'][0], 'id': 'other', 'title': 'Other'})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        other = self.context.new_page()
        other.goto(self.origin + '/#item=other&candidate=v1')
        other.locator('[data-decision="accept"]:enabled').wait_for()
        return other

    @staticmethod
    def wait_saved(page, item, decision):
        page.wait_for_function('''([item, decision]) => {
          const saved = JSON.parse(localStorage.getItem('gamecaden.review-kit:anonymous:1') || '{}');
          return saved.entries?.[item]?.decision === decision;
        }''', arg=[item, decision])

    def test_clean_tab_close_does_not_overwrite_another_tab(self):
        clean = self.two_item_pages()
        self.page.locator('[data-decision="accept"]').click()
        self.wait_saved(self.page, 'item', 'accept')
        clean.goto('about:blank')  # A real document unload dispatches pagehide.
        clean.close()
        self.wait_saved(self.page, 'item', 'accept')
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertEqual(self.page.locator('[data-decision="accept"]').get_attribute('aria-pressed'), 'true')

    def test_two_tabs_save_different_items(self):
        other = self.two_item_pages()
        self.page.locator('[data-decision="accept"]').click()
        self.wait_saved(self.page, 'item', 'accept')
        other.locator('[data-decision="reject"]').click()
        self.wait_saved(other, 'other', 'reject')
        self.wait_saved(other, 'item', 'accept')
        self.assertEqual(other.locator('[data-decision="reject"]').get_attribute('aria-pressed'), 'true')
        other.keyboard.press('Control+z')
        other.wait_for_function("""!JSON.parse(localStorage.getItem('gamecaden.review-kit:anonymous:1')).entries.other""")
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertEqual(self.page.locator('[data-decision="accept"]').get_attribute('aria-pressed'), 'true')
        other.reload()
        other.locator('[data-decision="reject"]:enabled').wait_for()
        self.assertEqual(other.locator('[data-decision="reject"]').get_attribute('aria-pressed'), 'false')

    def test_two_tabs_conflicting_edits_do_not_silently_overwrite(self):
        other = self.two_item_pages()
        other.goto(self.origin + '/#item=item&candidate=v1')
        other.locator('[data-decision="accept"]:enabled').wait_for()
        # Keep the second tab's debounced save pending until the first has saved.
        other.evaluate('''() => {
          const original = window.setTimeout;
          window.heldSaves = [];
          window.setTimeout = (callback, delay, ...args) => {
            if (delay === 250) { window.heldSaves.push(() => callback(...args)); return 0; }
            return original(callback, delay, ...args);
          };
        }''')
        other.locator('[data-decision="reject"]').click()
        self.page.locator('[data-decision="accept"]').click()
        self.wait_saved(self.page, 'item', 'accept')
        other.evaluate('window.heldSaves.at(-1)()')
        self.wait_saved(self.page, 'item', 'accept')
        other.locator('.draft-state.conflict').wait_for()
        self.assertIn('Draft conflict', other.locator('.draft-state.conflict').inner_text())
        other.locator('[data-act="export"]').click()
        feedback = json.loads(other.locator('dialog[open] pre').inner_text())
        self.assertEqual(feedback['entries'][0]['decision'], 'reject')

    def test_form_preserves_leading_newlines_selection_and_candidate_ownership(self):
        self.image_manifest()
        path = self.root / 'review-manifest.json'
        data = json.loads(path.read_bytes())
        candidates = data['items'][0]['candidates']
        candidates.append({**candidates[0], 'id': 'alternative'})
        path.write_text(json.dumps(data), encoding='utf-8')
        self.opened()
        note = self.page.locator('[data-act=note]')
        general = self.page.locator('[data-act=general]')
        note.fill('\nCandidate one')
        general.fill('\nGeneral note')
        self.page.locator('[data-decision=accept]').click()
        self.assertEqual(note.input_value(), '\nCandidate one')
        self.assertEqual(general.input_value(), '\nGeneral note')
        self.hold_image_fetch()
        self.page.locator('[data-act=rerun]').click()
        self.page.wait_for_function('window.releaseImage !== null')
        general.focus()
        general.evaluate('el => el.setSelectionRange(2, 6, "backward")')
        self.page.evaluate('window.releaseImage()')
        self.page.locator('[data-decision=accept]:enabled').wait_for()
        self.assertEqual(general.evaluate('el => [el === document.activeElement, el.selectionStart, el.selectionEnd, el.selectionDirection]'),
                         [True, 2, 6, 'backward'])
        self.page.locator('[data-candidate="1"]').click()
        self.page.locator('[data-decision=reject]').click()
        self.assertEqual(note.input_value(), '')
        self.assertEqual(self.feedback()['note'], '')

    def hold_image_fetch(self):
        self.page.evaluate('''() => {
          const original = window.fetch;
          window.releaseImage = null;
          window.fetch = async (...args) => {
            if (String(args[0]).includes('image.png')) { window.fetch = original; await new Promise(resolve => window.releaseImage = resolve); }
            return original(...args);
          };
        }''')

    def assert_review_locked(self):
        self.assertFalse(self.page.locator('[data-act="note"]').is_editable())
        self.assertEqual(self.page.locator('[data-aspect]:enabled').count(), 0)
        self.assertTrue(self.page.locator('[data-decision="accept"]').is_disabled())

    def test_pending_refresh_preserves_existing_decision_and_note(self):
        self.image_manifest()
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        self.page.locator('[data-act="note"]').fill('Original note')
        self.hold_image_fetch()
        self.page.locator('[data-act="rerun"]').click()
        self.page.wait_for_function('window.releaseImage !== null')
        self.assertEqual(self.page.locator('[data-act="note"]').input_value(), 'Original note')
        self.assert_review_locked()
        self.page.evaluate('window.releaseImage()')
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        entry = self.feedback()
        self.assertEqual((entry['decision'], entry['note'], entry['stale']), ('accept', 'Original note', False))

    def test_failed_refresh_preserves_draft_until_successful_retry(self):
        self.image_manifest()
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        self.page.locator('[data-act="note"]').fill('Original note')
        self.page.route('**/image.png', lambda route: route.abort())
        self.page.locator('[data-act="rerun"]').click()
        self.page.get_by_text('Content could not be verified or differs from the manifest', exact=False).wait_for()
        self.assertEqual(self.page.locator('[data-act="note"]').input_value(), 'Original note')
        self.assert_review_locked()
        self.page.unroute_all()
        self.page.locator('[data-act="rerun"]').click()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        entry = self.feedback()
        self.assertEqual((entry['decision'], entry['note'], entry['stale']), ('accept', 'Original note', False))

    def test_first_check_does_not_create_a_preverification_draft(self):
        self.image_manifest()
        self.page.add_init_script('''(() => {
          const original = window.fetch;
          window.releaseImage = null;
          window.fetch = async (...args) => {
            if (String(args[0]).includes('image.png')) { window.fetch = original; await new Promise(resolve => window.releaseImage = resolve); }
            return original(...args);
          };
        })()''')
        self.page.goto(self.origin)
        self.page.wait_for_function('window.releaseImage !== null')
        self.assert_review_locked()
        self.page.evaluate('window.releaseImage()')
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.page.locator('[data-act="note"]').fill('After verification')
        entry = self.feedback()
        self.assertEqual((entry['note'], entry['stale']), ('After verification', False))
        self.assertTrue(entry['reviewDigest'])

    def test_valid_hash_after_invalid_hash_restores_review(self):
        self.image_manifest()
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        self.page.evaluate("location.hash = '#item=missing'")
        self.page.get_by_text('linked review item or candidate is unavailable', exact=False).wait_for()
        self.page.go_back()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertEqual(self.feedback()['decision'], 'accept')

    def test_undo_restores_candidate_with_its_decision(self):
        self.image_manifest()
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'][0]['candidates'].append({'id': 'v2', 'media': {
            'kind': 'image', 'url': 'image.png', 'sha256': hashlib.sha256(self.image).hexdigest()}})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        self.page.locator('[data-candidate="1"]').click()
        self.page.locator('[data-decision="reject"]:enabled').wait_for()
        self.page.locator('[data-decision="reject"]').click()
        self.page.keyboard.press('Control+z')
        self.page.locator('[data-candidate="0"].on').wait_for(timeout=5000)
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertEqual(self.page.locator('[data-decision="accept"]').get_attribute('aria-pressed'), 'true')
        self.assertIn('candidate=v1', self.page.url)
        entry = self.feedback()
        self.assertEqual((entry['candidateId'], entry['decision']), ('v1', 'accept'))

    def test_export_rechecks_evicted_shared_dependency(self):
        other = self.two_item_pages()
        self.page.locator('[data-decision="accept"]').click()
        self.wait_saved(self.page, 'item', 'accept')
        other.locator('[data-decision="reject"]').click()
        self.wait_saved(other, 'other', 'reject')
        other.locator('[data-act="rerun"]').click()
        other.locator('[data-decision="reject"]:enabled').wait_for()
        other.locator('[data-act="export"]').click()
        other.wait_for_function('''() => { const p = document.querySelector('dialog[open] pre'); if (!p) return false; const e = JSON.parse(p.textContent).entries; return e.length === 2 && e.every(x => x.decision); }''', timeout=4000)
        entries = json.loads(other.locator('dialog[open] pre').inner_text())['entries']
        self.assertEqual({e['itemId']: e['decision'] for e in entries}, {'item': 'accept', 'other': 'reject'})

    def test_filtered_selection_is_not_editable_and_list_is_reachable(self):
        self.two_item_pages()
        self.page.locator('[data-act="search"]').fill('Other')
        self.page.locator('.row[data-index="1"]').wait_for()
        self.page.wait_for_function("document.querySelector('.row[data-index=\"1\"]')?.getAttribute('tabindex') === '0'")
        self.assertTrue(self.page.locator('[data-decision=accept]').is_disabled())
        self.page.locator('[data-act=search]').fill('no matching item')
        self.page.get_by_text('No items', exact=False).wait_for()
        self.assertTrue(self.page.locator('[data-decision=accept]').is_disabled())
        self.page.locator('[data-act=search]').fill('Other')
        self.page.wait_for_function("document.querySelector('.row[data-index=\"1\"]')?.getAttribute('tabindex') === '0'")
        self.page.locator('.row[data-index="1"]').press('Enter')
        self.page.locator('[data-decision="reject"]:enabled').wait_for()
        self.page.locator('[data-decision="reject"]').click()
        self.assertEqual(self.feedback()['itemId'], 'other')

    def test_rendered_exports_against_receiving_preflight(self):
        package = base.ROOT / 'plugins/gamecaden'
        shutil.copytree(package / 'examples/v1/review-entry', self.root, dirs_exist_ok=True)
        subprocess.run([sys.executable, '-B', 'adapter.py'], cwd=self.root, check=True)
        cli = [sys.executable, '-B', str(package / 'scripts/review_entry.py')]
        entry = self.root / 'deliveries/entries/review'
        subprocess.run([*cli, 'prepare', '--root', str(self.root), '--manifest', str(self.root / 'manifest.json'),
                        '--port', str(self.server.server_port)], check=True, capture_output=True)
        page = self.page
        page.goto(self.origin + '/deliveries/entries/review/index.html')
        dialog = page.locator('dialog[open]')
        hero = {'itemId': 'sample-hero', 'candidateId': 'sample-v1'}
        waypoint = {'itemId': 'sample-waypoint', 'candidateId': 'waypoint-v1'}
        note = 'Check the marker on a light background.'

        def download(filename):
            path = self.root / filename
            with page.expect_download() as downloaded:
                dialog.locator('[data-export=download]:enabled').click()
            downloaded.value.save_as(path)
            return path

        def preflight(path):
            return subprocess.run([*cli, 'preflight', '--entry', str(entry), '--feedback', str(path)],
                                  capture_output=True, text=True, encoding='utf-8')

        def receipt_for(path, expected_code=0):
            result = preflight(path)
            self.assertEqual(result.returncode, expected_code, result.stdout + result.stderr)
            return json.loads(result.stdout)

        page.locator('.row[aria-current=true]').filter(has_text='Sample hero').wait_for()
        page.locator('[data-decision=accept]:enabled').click()
        page.locator('.row').filter(has_text='Waypoint marker').click()
        page.locator('textarea[data-act=note]:not([readonly])').fill(note)
        page.wait_for_function("""note => {
          const saved = JSON.parse(localStorage.getItem('gamecaden.review-kit:anonymous-sample:2') || '{}');
          return saved.entries?.['sample-hero']?.decision === 'accept' && saved.entries?.['sample-waypoint']?.note === note;
        }""", arg=note)
        page.reload()
        page.locator('.row[aria-current=true]').filter(has_text='Waypoint marker').wait_for()
        page.locator('[data-act=export]').click()
        feedback = download('feedback.json')
        receipt = receipt_for(feedback)
        self.assertEqual(receipt['eligible'], [hero])
        self.assertEqual(receipt['observations'], [waypoint])
        self.assertEqual(receipt['problems'], [])
        self.assertIs(receipt['writtenBack'], False)
        rows = {row['itemId']: row for row in json.loads(feedback.read_bytes())['entries']}
        self.assertIsNone(rows['sample-waypoint']['decision'])
        self.assertEqual(rows['sample-waypoint']['note'], note)

        requests = []
        page.on('request', lambda request: requests.append(request.url))
        dialog.locator('[data-export-mode=md]').click()
        markdown = download('feedback.md')
        self.assertFalse(any('/media/' in url for url in requests))
        text = markdown.read_text(encoding='utf-8')
        self.assertIn('Sample hero', text)
        self.assertIn('Waypoint marker', text)
        self.assertIn(note, text)
        self.assertNotEqual(preflight(markdown).returncode, 0)

        # Promote the observation to a decision and recheck the current item without revisiting the hero.
        dialog.locator('[data-close]').click()
        page.locator('[data-decision=reject]:enabled').click()
        page.locator('[data-act=rerun]').click()
        page.locator('[data-decision=reject]:enabled').wait_for()
        page.locator('[data-act=export]').click()
        dialog.locator('[data-export-mode=json]').click()
        receipt = receipt_for(download('decisions.json'))
        self.assertEqual(receipt['eligible'], [hero, waypoint])
        self.assertEqual(receipt['observations'], [])

        # The original download and a fresh export must both reject the replaced hero.
        (self.root / 'media/sample.png').write_bytes(base.png((200, 10, 80, 255)))
        receipt = receipt_for(feedback, expected_code=1)
        self.assertEqual(receipt['eligible'], [])
        self.assertEqual(receipt['observations'], [waypoint])
        self.assertEqual([row['itemId'] for row in receipt['problems']], ['sample-hero'])
        dialog.locator('[data-close]').click()
        page.locator('[data-act=export]').click()
        receipt = receipt_for(download('changed.json'), expected_code=1)
        self.assertEqual(receipt['eligible'], [waypoint])
        self.assertEqual([row['itemId'] for row in receipt['problems']], ['sample-hero'])

    def test_export_rechecks_cross_tab_save_during_verification(self):
        other = self.two_item_pages()
        self.page.locator('[data-decision=accept]').click()
        self.wait_saved(self.page, 'item', 'accept')
        self.page.evaluate('''() => { const original = window.fetch; window.releaseImage = null; window.fetch = async (...args) => { if (String(args[0]).includes('image.png')) { window.fetch = original; await new Promise(resolve => window.releaseImage = resolve); } return original(...args); }; }''')
        self.page.locator('[data-act=export]').click()
        self.page.wait_for_function('window.releaseImage !== null')
        self.assertEqual(self.page.locator('dialog[open] [data-export]').count(), 0)
        other.locator('[data-decision=reject]').click()
        self.wait_saved(other, 'other', 'reject')
        self.page.evaluate('window.releaseImage()')
        self.page.wait_for_function("document.querySelector('dialog[open] [data-export=download]:enabled')")
        entries = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries']
        self.assertEqual({e['itemId']: e['decision'] for e in entries}, {'item': 'accept', 'other': 'reject'})

    def test_filtered_item_ignores_decision_shortcuts_and_undo(self):
        self.two_item_pages()
        self.page.locator('[data-decision=accept]').click()
        self.wait_saved(self.page, 'item', 'accept')
        search = self.page.locator('[data-act=search]')
        search.fill('Other')
        self.page.wait_for_function("document.querySelector('.row[data-index=\"1\"]')?.getAttribute('tabindex') === '0'")
        search.press('Escape')
        self.page.keyboard.press('x')
        self.page.keyboard.press('Control+z')
        self.wait_saved(self.page, 'item', 'accept')
        self.assertTrue(self.page.locator('[data-decision=reject]').is_disabled())
        search.fill('no matching item')
        self.page.get_by_text('No items', exact=False).wait_for()
        self.page.keyboard.press('Escape')
        self.page.keyboard.press('x')
        self.wait_saved(self.page, 'item', 'accept')

    def test_export_discards_undo_for_another_tabs_saved_change(self):
        other = self.two_item_pages()
        self.page.locator('[data-decision=accept]').click()
        self.wait_saved(self.page, 'item', 'accept')
        other.goto(self.origin + '/#item=item&candidate=v1')
        other.reload()
        other.locator('[data-decision=reject]:enabled').wait_for()
        other.locator('[data-decision=reject]').click()
        self.wait_saved(other, 'item', 'reject')
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        self.page.locator('dialog[open] [data-close]').click()
        self.page.keyboard.press('Control+z')
        self.wait_saved(self.page, 'item', 'reject')
        self.page.reload()
        self.page.locator('[data-decision=reject]:enabled').wait_for()
        self.assertEqual(self.page.locator('[data-decision=reject]').get_attribute('aria-pressed'), 'true')

    def test_evicted_result_checks_unique_cached_dependency_before_export(self):
        (self.root / 'normal.png').write_bytes(base.png((128, 128, 255, 255)))
        self.manifest({'kind': 'image', 'url': 'image.png', 'normalUrl': 'normal.png'})
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'].append({'id': 'other', 'title': 'Other', 'candidates': [{'id': 'v1', 'media': {'kind': 'image', 'url': 'image.png'}}]})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        self.page.locator('[data-decision=accept]').click()
        self.page.locator('[data-index="1"]').click()
        self.page.locator('[data-decision=reject]:enabled').wait_for()
        self.page.locator('[data-decision=reject]').click()
        self.page.locator('[data-act=rerun]').click()
        self.page.locator('[data-decision=reject]:enabled').wait_for()
        (self.root / 'normal.png').write_bytes(base.png((100, 120, 255, 255)))
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        entries = {e['itemId']: e for e in json.loads(self.page.locator('dialog[open] pre').inner_text())['entries']}
        self.assertTrue(entries['item']['stale'])
        self.assertIsNone(entries['item']['decision'])
        self.assertEqual(entries['other']['decision'], 'reject')

    def test_failed_empty_binding_recovers_on_reopened_export(self):
        self.image_manifest()
        self.opened()
        self.page.locator('[data-decision=accept]').click()
        self.page.route('**/image.png', lambda route: route.abort())
        self.page.locator('[data-act=rerun]').click()
        self.page.get_by_text('Content could not be verified', exact=False).wait_for()
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        entry = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries'][0]
        self.assertEqual(entry['verification']['state'], 'failed')
        self.assertIsNone(entry['decision'])
        self.page.locator('dialog[open] [data-close]').click()
        self.page.unroute_all()
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        entry = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries'][0]
        self.assertEqual(entry['decision'], 'accept')
        self.assertFalse(entry['stale'])

    def test_partial_dependency_failure_recovers_on_reopened_export(self):
        (self.root / 'normal.png').write_bytes(base.png((128, 128, 255, 255)))
        self.manifest({'kind': 'image', 'url': 'image.png', 'normalUrl': 'normal.png'})
        self.opened()
        self.page.locator('[data-decision=accept]').click()
        self.page.route('**/normal.png', lambda route: route.abort())
        self.page.locator('[data-act=rerun]').click()
        self.page.get_by_text('Content could not be verified', exact=False).wait_for()
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        entry = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries'][0]
        self.assertEqual(entry['verification']['state'], 'failed')
        self.assertTrue(entry['verification']['files'])
        self.page.locator('dialog[open] [data-close]').click()
        self.page.unroute_all()
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [data-export=download]:enabled').wait_for()
        entry = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries'][0]
        self.assertEqual(entry['decision'], 'accept')
        self.assertFalse(entry['stale'])

    def test_virtual_queue_keeps_one_rendered_tab_target_after_scroll(self):
        self.image_manifest()
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        for i in range(80):
            manifest['items'].append({**manifest['items'][0], 'id': f'row-{i}', 'title': f'Row {i}'})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        self.page.locator('.queue-list').evaluate('el => el.scrollTop = el.scrollHeight')
        self.page.wait_for_function("document.querySelector('.row[data-index=\"80\"]') !== null")
        self.assertEqual(self.page.locator('.queue-list .row[tabindex="0"]').count(), 1)
        self.page.locator('.queue-list .row[tabindex="0"]').focus()
        self.assertTrue(self.page.locator('.queue-list .row[tabindex="0"]').evaluate('el => el === document.activeElement'))

    def test_shared_partial_read_failure_preserves_both_export_rows(self):
        (self.root / 'normal.png').write_bytes(base.png((128, 128, 255, 255)))
        self.manifest({'kind': 'image', 'url': 'image.png', 'normalUrl': 'normal.png'})
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'].append({**manifest['items'][0], 'id': 'other', 'title': 'Other'})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        self.page.locator('[data-decision=accept]').click()
        self.page.locator('[data-index="1"]').click()
        self.page.locator('[data-decision=reject]:enabled').click()
        self.page.route('**/normal.png', lambda route: route.abort())
        self.page.locator('[data-act=rerun]').click()
        self.page.get_by_text('Content could not be verified', exact=False).wait_for()
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] pre').wait_for(timeout=5000)
        rows = json.loads(self.page.locator('dialog[open] pre').inner_text())['entries']
        self.assertEqual({(row['itemId'], row['decision'], row['verification']['state']) for row in rows},
                         {('item', None, 'failed'), ('other', None, 'failed')})

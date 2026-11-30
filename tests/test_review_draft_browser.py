"""Anonymous, isolated browser regressions for review draft integrity."""
import hashlib
import json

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
            if (String(args[0]).includes('image.png')) await new Promise(resolve => window.releaseImage = resolve);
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
            if (String(args[0]).includes('image.png')) await new Promise(resolve => window.releaseImage = resolve);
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

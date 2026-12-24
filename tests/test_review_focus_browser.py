"""Optional browser checks of canvas focus without committing feedback."""
import json
import os
from pathlib import Path
from test_review_browser import ReviewBrowserFixture, png


class FocusBrowser(ReviewBrowserFixture):
    def setup_images(self):
        (self.root / 'second.png').write_bytes(png((220, 70, 40, 255)))
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        value = json.loads(path.read_text(encoding='utf8'))
        value['review']['baseline'] = {'label': 'dock-build-3'}
        value['items'][0]['meta'] = {'note': 'Compare the entrance. No acceptance recorded.'}
        value['items'][0]['candidates'][0]['label'] = 'First'
        value['items'][0]['candidates'].append({'id': 'v2', 'label': 'Second', 'media': {'kind': 'image', 'url': 'second.png'}})
        for i in range(35):
            value['items'].append({'id': f'extra{i}', 'title': f'Extra {i}', 'candidates': [{'id':'v1', 'media': {'kind':'image','url':'image.png'}}]})
        path.write_text(json.dumps(value), encoding='utf8')
        self.opened()

    def test_focus_preserves_draft_scroll_selection_and_dialog_priority(self):
        self.setup_images()
        page = self.page
        note = page.locator('[data-act=note]')
        self.assertIn('No acceptance recorded.', page.locator('.item-context').inner_text())
        note.fill('Pending review notes')
        page.keyboard.press('c')  # Editing must not toggle the comparison shortcut.
        self.assertIn('c', note.input_value())
        self.assertFalse(page.locator('[data-compare=side]').get_attribute('aria-pressed') == 'true')
        page.locator('[data-compare=side]').click()
        page.locator('.comparison-labels:not([hidden])').wait_for()
        page.wait_for_function("document.querySelector('.comparison-labels').textContent.includes('Second')")
        page.locator('.queue-list').evaluate('(e) => e.scrollTop = 300')
        page.locator('.inspector').evaluate('(e) => e.scrollTop = 240')
        old_scroll = page.evaluate("[document.querySelector('.queue-list').scrollTop, document.querySelector('.inspector').scrollTop]")
        before = page.locator('.stage').bounding_box()
        toggle = page.locator('[data-act=focus]')
        toggle.focus(); page.keyboard.press('Space')
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'true')
        self.assertTrue(page.locator('.queue').is_hidden())
        self.assertTrue(page.locator('.inspector').is_hidden())
        for key in ('a', 'e', 'x', 'u', 'Control+z'):
            page.keyboard.press(key)
            self.assertEqual(page.locator('[data-decision][aria-pressed=true]').count(), 0)
        self.assertTrue(page.locator('[data-act=export]').is_hidden())
        self.assertTrue(page.locator('.topbar .chip').filter(has_text='dock-build-3').is_visible())
        self.assertTrue(page.locator('.topbar .chip').filter(has_text='r1').is_visible())
        page.wait_for_function("document.querySelector('.stage').getBoundingClientRect().width > 1000")
        after = page.locator('.stage').bounding_box()
        if os.environ.get('GAMECADEN_FOCUS_MEASURE'):
            print(f"canvas before={before['width']}x{before['height']} focus={after['width']}x{after['height']}")
        self.assertGreater(after['width'] * after['height'], before['width'] * before['height'])
        self.assertIn('First', page.locator('.comparison-labels').inner_text())
        self.assertIn('Second', page.locator('.comparison-labels').inner_text())
        self.assertEqual(page.locator('[data-candidate="0"].on').count(), 1)
        shot = os.environ.get('GAMECADEN_FOCUS_SCREENSHOTS')
        if shot: page.screenshot(path=str(Path(shot) / 'focus-wide.png'))
        page.locator('[data-act=help]').click()
        self.assertTrue(page.locator('dialog[open]').is_visible())
        page.keyboard.press('Escape')
        self.assertEqual(page.locator('dialog[open]').count(), 0)
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'true')
        page.keyboard.press('Escape')
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'false')
        self.assertTrue(toggle.evaluate('e => document.activeElement === e'))
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Pending review notesc')
        self.assertEqual(page.evaluate("[document.querySelector('.queue-list').scrollTop, document.querySelector('.inspector').scrollTop]"), old_scroll)
        self.assertEqual(page.locator('[data-candidate="0"].on').count(), 1)
        self.assertFalse(page.locator('dialog[open]').count())

    def test_stacked_comparison_on_tall_canvas_keeps_primary_and_reference_distinct(self):
        self.page.set_viewport_size({'width': 360, 'height': 800})
        self.setup_images()
        page = self.page
        page.locator('[data-act=focus]').click()
        page.keyboard.press('c')
        page.locator('.comparison-labels.stacked:not([hidden])').wait_for()
        canvas = page.locator('.stage-canvas')
        page.wait_for_function("document.querySelector('.comparison-labels').textContent.includes('Second')")
        def sample():
            return canvas.evaluate("""c => [0.25,0.75].map(frac =>
                Array.from(c.getContext('2d').getImageData(c.width/2,c.height*frac,1,1).data))""")
        top, bottom = sample()
        self.assertNotEqual(top, bottom)
        self.assertEqual(bottom, [220, 70, 40, 255])
        self.assertEqual(page.locator('[data-candidate="0"]').get_attribute('aria-pressed'), 'true')
        page.set_viewport_size({'width': 1280, 'height': 720})
        page.locator('.comparison-labels:not(.stacked):not([hidden])').wait_for()
        self.assertEqual(page.locator('[data-candidate="0"]').get_attribute('aria-pressed'), 'true')

    def test_narrow_focus_has_controls_and_exits(self):
        self.page.set_viewport_size({'width': 360, 'height': 780})
        self.setup_images()
        page = self.page
        toggle = page.locator('[data-act=focus]')
        toggle.click()
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'true')
        self.assertTrue(page.locator('.stage').is_visible())
        self.assertTrue(page.locator('[data-view=fit]').is_visible())
        self.assertTrue(page.locator('[data-candidate="1"]').is_visible())
        page.locator('[data-candidate="1"]').click()
        self.assertEqual(page.locator('[data-candidate="1"].on').count(), 1)
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 360)
        shot = os.environ.get('GAMECADEN_FOCUS_SCREENSHOTS')
        if shot: page.screenshot(path=str(Path(shot) / 'focus-narrow.png'))
        toggle.click()
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'false')
        self.assertTrue(page.locator('.queue-toggle').is_visible())
        page.keyboard.press('Shift+f')
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'true')
        self.assertIn('Second', page.locator('.topbar .title').inner_text())
        page.keyboard.press('Shift+f')
        self.assertEqual(toggle.get_attribute('aria-pressed'), 'false')

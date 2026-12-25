"""Optional isolated Chromium integration checks; no desktop input or game execution.

Run explicitly with an environment that has Playwright and its Chromium installed.
These check browser behavior, not visual acceptance or physical input.
"""
from functools import partial
import hashlib
import http.server
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import threading
import unittest
import zlib
from test_workflow_overview_entry import free_port

ROOT = Path(__file__).resolve().parents[1]


def png(color):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 8, 8, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress((b'\0' + bytes(color) * 8) * 8)) + chunk(b'IEND', b'')


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.mjs': 'text/javascript', '.js': 'text/javascript'}

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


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
        self.temp = tempfile.TemporaryDirectory(prefix='review-browser-')
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'plugins/gamecaden/panels/review-kit', self.root, dirs_exist_ok=True)
        self.image = png((30, 120, 200, 255))
        (self.root / 'image.png').write_bytes(self.image)
        (self.root / 'preview.html').write_text('<!doctype html><title>Live sample</title><p>Live sample</p>', encoding='utf-8')
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', free_port()), partial(Handler, directory=str(self.root)))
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

    def manifest(self, media, *, meta=None):
        value = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'anonymous', 'round': 1, 'language': 'en'},
                 'items': [{'id': 'item', 'title': 'Sample', 'meta': meta or {}, 'candidates': [{'id': 'v1', 'media': media}]}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(value), encoding='utf-8')

    def opened(self):
        self.page.goto(self.origin)
        self.page.locator('[data-decision="accept"]:enabled').wait_for()

    def feedback(self):
        self.page.locator('[data-act="export"]').click()
        value = json.loads(self.page.locator('dialog[open] pre').inner_text())
        self.page.locator('dialog[open] [data-close]').click()
        return value['entries'][0]

    def press_across(self, locator, while_pressed):
        locator.scroll_into_view_if_needed()
        point = locator.evaluate('el => {const b = el.getBoundingClientRect(); return [b.x + b.width/2, b.y + b.height/2]}')
        self.page.mouse.move(*point)
        self.page.mouse.down()
        try:
            while_pressed()
        finally:
            self.page.mouse.up()


class ReviewBrowser(ReviewBrowserFixture):
    def test_comparison_candidate_blocks_edits_and_preserves_target(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        doc = json.loads(path.read_text(encoding='utf-8'))
        doc['items'][0]['candidates'].insert(0, {'id':'old', 'reviewPolicy':'reference',
            'media':{'kind':'image', 'url':'image.png'}})
        path.write_text(json.dumps(doc), encoding='utf-8')
        self.opened()
        page = self.page
        self.assertEqual(page.locator('.version.on').get_attribute('data-candidate'), '1')
        page.locator('[data-act="note"]').fill('Review the proposal')
        page.locator('.version[data-candidate="0"]').click()
        page.locator('[data-section="item"] .notice').first.wait_for()
        self.assertIn('read-only', page.locator('[data-section="item"]').inner_text())
        self.assertEqual(page.locator('[data-section="decision"]').count(), 0)
        page.keyboard.press('a')
        page.locator('.version[data-candidate="1"]').click()
        self.assertEqual(page.locator('[data-act="note"]').input_value(), 'Review the proposal')
        feedback = self.feedback()
        self.assertEqual(feedback['candidateId'], 'v1')
        self.assertIsNone(feedback['decision'])

    def test_reference_filter_progress_and_missing_source_warning(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        value = json.loads(path.read_text(encoding='utf-8'))
        value['items'].append({'id': 'reference', 'title': 'Reference', 'reviewPolicy': 'reference', 'candidates': [{'id': 'v1', 'media': {'kind': 'image', 'url': 'image.png'}}]})
        path.write_text(json.dumps(value), encoding='utf-8')
        self.opened()
        self.assertIn('source path or SHA-256', self.page.locator('[data-section="item"]').inner_text())
        self.assertEqual(self.page.locator('.progress .count').inner_text(), '0/1')
        self.page.locator('[data-value="reference"]').click()
        self.page.locator('[data-index="1"]').click()
        self.assertIn('read-only', self.page.locator('[data-section="item"]').inner_text())
        self.assertEqual(self.page.locator('[data-section="decision"]').count(), 0)
        self.assertEqual(self.page.locator('[data-view="annotate"]:enabled').count(), 0)
        self.assertEqual(self.page.locator('.progress .count').inner_text(), '0/1')

    def test_sprite_transport_survives_a_frame_tick_and_keeps_keyboard_focus(self):
        self.manifest({'kind': 'sprite', 'url': 'image.png', 'frameWidth': 2, 'frameHeight': 8,
                       'frameCount': 4, 'fps': 8, 'loop': True})
        self.opened()
        play = self.page.locator('[data-time=play]')
        def next_tick():
            frame = self.page.locator('[data-frame].on').get_attribute('data-frame')
            self.page.wait_for_function("f => document.querySelector('[data-frame].on').dataset.frame !== f", arg=frame)
        self.press_across(play, next_tick)
        self.assertEqual(play.get_attribute('title'), 'Play (Space)')
        self.assertTrue(play.evaluate('b => document.activeElement === b'))
        paused = self.page.locator('.frame-label').inner_text()
        self.page.wait_for_timeout(300)
        self.assertEqual(self.page.locator('.frame-label').inner_text(), paused)
        self.page.keyboard.press('Space')
        next_tick()
        self.press_across(self.page.locator('[data-frame="2"]'), next_tick)
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '2')
        self.assertEqual(play.get_attribute('title'), 'Play (Space)')
        self.page.locator('[data-time=prev]').click()
        self.page.locator('[data-time=next]').click()
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '2')
        speed = self.page.locator('[data-speed="0.5"]')
        speed.focus()
        self.page.keyboard.press('Space')
        self.assertEqual(speed.get_attribute('aria-pressed'), 'true')

    def test_thumbnail_completion_during_a_queue_or_candidate_press(self):
        for target in ('queue', 'version'):
            with self.subTest(target=target):
                self.manifest({'kind': 'image', 'url': 'image.png'})
                path = self.root / 'review-manifest.json'
                value = json.loads(path.read_text(encoding='utf-8'))
                extra = {'id': 'later', 'media': {'kind': 'image', 'url': 'later.png'}}
                value['items'][0]['candidates'].append(extra)
                value['items'].append({'id': 'other', 'candidates': [extra]})
                path.write_text(json.dumps(value), encoding='utf-8')
                requests = []
                self.page.route('**/later.png', lambda route: requests.append(route))
                self.opened()
                self.page.wait_for_function("document.querySelector('[data-index=\"1\"]') !== null")
                who = self.page.locator('[data-index="1"]' if target == 'queue' else '[data-candidate="1"]')
                def thumbnail_arrives():
                    self.assertTrue(requests)
                    requests[0].fulfill(body=self.image, content_type='image/png')
                    self.page.locator('[data-index="1"] .thumb img').wait_for()
                self.press_across(who, thumbnail_arrives)
                self.assertIn('item=other' if target == 'queue' else 'candidate=later', self.page.url)
                self.page.unroute('**/later.png')

    def test_toolbar_pressed_during_delayed_media_and_keyboard_export(self):
        self.manifest({'kind': 'image', 'url': 'later.png'})
        requests = []
        self.page.route('**/later.png', lambda route: requests.append(route))
        self.page.goto(self.origin)
        grid = self.page.locator('[data-toggle=grid]')
        grid.wait_for()
        before = grid.get_attribute('aria-pressed')
        def image_arrives():
            self.assertTrue(requests)
            requests[0].fulfill(body=self.image, content_type='image/png')
            self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.press_across(grid, image_arrives)
        self.assertNotEqual(grid.get_attribute('aria-pressed'), before)
        self.assertTrue(grid.evaluate('el => document.activeElement === el'))
        self.page.locator('[data-act=export]').click()
        tab = self.page.locator('[data-export-mode=md]')
        tab.focus()
        self.page.keyboard.press('Space')
        self.assertEqual(tab.get_attribute('aria-pressed'), 'true')
        self.assertTrue(tab.evaluate('el => document.activeElement === el'))
        self.page.keyboard.press('Escape')
        self.assertTrue(self.page.locator('[data-act=export]').evaluate('el => document.activeElement === el'))

    def test_one_shot_stops_at_the_last_frame_and_replays(self):
        self.manifest({'kind': 'sprite', 'url': 'image.png', 'frameWidth': 2, 'frameHeight': 8,
                       'frameCount': 4, 'fps': 5, 'loop': False})
        self.opened()
        play = self.page.locator('[data-time=play]')
        finished = self.page.locator('[data-time=play][title="Play (Space)"]')
        self.page.wait_for_function("document.querySelector('[data-frame].on').dataset.frame > 0")
        finished.wait_for()
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '3')
        play.click()
        self.page.locator('[data-time=play][title="Pause (Space)"]').wait_for()
        self.assertNotEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '3')
        finished.wait_for()
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '3')

    def test_restored_regions_and_decisions_are_visible_in_the_timeline_and_versions(self):
        self.manifest({'kind': 'sprite', 'url': 'image.png', 'sha256': hashlib.sha256(self.image).hexdigest(),
                       'frameWidth': 4, 'frameHeight': 4, 'frameCount': 4, 'fps': 4, 'loop': False})
        path = self.root / 'review-manifest.json'
        value = json.loads(path.read_bytes())
        candidates = value['items'][0]['candidates']
        candidates.append({**candidates[0], 'id': 'other'})
        path.write_text(json.dumps(value), encoding='utf-8')
        self.opened()
        self.page.locator('[data-frame="1"]').click()
        self.page.locator('[data-zoom="8"]').click()
        self.page.locator('[data-view="annotate"]').click()
        canvas = self.page.locator('.stage canvas').bounding_box()
        x, y = canvas['x'] + canvas['width']/2, canvas['y'] + canvas['height']/2
        self.page.mouse.move(x - 8, y - 8)
        self.page.mouse.down()
        self.page.mouse.move(x + 8, y + 8)
        self.page.mouse.up()
        self.page.locator('[data-frame="1"].noted').wait_for()
        self.page.locator('[data-decision=accept]').click()
        self.assertEqual(self.page.locator('[data-candidate="0"] .dot.accept').count(), 1)
        self.page.reload()
        self.page.locator('[data-act=note]:not([readonly])').wait_for()
        self.page.locator('[data-note-text="0"]').wait_for()
        self.assertEqual(self.page.locator('[data-frame="1"].noted').count(), 1)
        self.assertEqual(self.page.locator('[data-candidate="0"] .dot.accept').count(), 1)

    def test_transient_thumbnail_recovers_and_delayed_backdrop_respects_latest_pick(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        value = json.loads(path.read_text(encoding='utf-8'))
        value['review']['backdrops'] = [{'id': 'night', 'url': 'bg.png'}]
        value['items'].append({'id': 'other', 'candidates': [{'id': 'v1', 'media': {'kind':'image', 'url':'thumb.png'}}]})
        path.write_text(json.dumps(value), encoding='utf-8')
        thumb_attempts, backdrops = [], []
        def thumbnail(route):
            thumb_attempts.append(route.request.url)
            if len(thumb_attempts) == 1:
                route.abort()
            else:
                route.fulfill(content_type='image/png', body=self.image)
        def background(route):
            if route.request.resource_type == 'fetch':
                backdrops.append(route)
            else:
                route.fulfill(content_type='image/png', body=self.image)
        self.page.route('**/thumb.png', thumbnail)
        self.page.route('**/bg.png', background)
        self.opened()
        self.page.locator('[data-index="1"] .thumb img').wait_for()
        self.assertEqual(len(thumb_attempts), 2)
        self.page.locator('[data-bg="backdrop:night"]').click()
        self.page.locator('[data-bg=dark]').click()
        with self.page.expect_response(lambda r: r.url.endswith('/bg.png') and r.request.resource_type == 'fetch'):
            backdrops[0].fulfill(content_type='image/png', body=self.image)
        # Finish the same image decode used by the delayed selection.
        self.page.evaluate("async () => (await import('./media.mjs')).loadImage(location.origin + '/bg.png').then(() => null)")
        self.assertEqual(self.page.locator('[data-bg=dark]').get_attribute('aria-pressed'), 'true')

    def test_version_bound_link_selects_exact_candidate_and_rejects_a_changed_manifest(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        manifest = self.root / 'review-manifest.json'
        value = json.loads(manifest.read_text(encoding='utf-8'))
        value['items'][0]['candidates'].append({'id': 'v2', 'media': {'kind': 'image', 'url': 'image.png'}})
        data = json.dumps(value).encode('utf-8')
        manifest.write_bytes(data)
        url = self.origin + '/?manifestSha256=' + hashlib.sha256(data).hexdigest() + '#item=item&candidate=v2'
        self.page.goto(url)
        self.page.locator('[data-candidate="1"].on').wait_for()
        self.page.locator('[data-candidate="0"]').click()
        self.assertIn('candidate=v1', self.page.url)
        self.page.reload()
        self.page.locator('[data-candidate="0"].on').wait_for()
        value['review']['round'] = 2
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.page.goto(url)
        self.page.reload()
        self.page.get_by_text('This link refers to a different review manifest.', exact=False).wait_for()
        self.assertEqual(self.page.locator('[data-candidate]').count(), 0)

    def test_declared_entry_and_narrow_queue(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        manifest = self.root / 'review-manifest.json'
        value = json.loads(manifest.read_text(encoding='utf-8'))
        value['items'].append({'id': 'current', 'title': 'Current', 'candidates': [
            {'id': 'old', 'media': {'kind': 'image', 'url': 'image.png'}},
            {'id': 'new', 'media': {'kind': 'image', 'url': 'image.png'}}]})
        value['review']['entry'] = {'item': 'current', 'candidate': 'new'}
        manifest.write_text(json.dumps(value), encoding='utf-8')
        for width in (754, 360):
            self.context.clear_cookies()
            self.page.set_viewport_size({'width': width, 'height': 480})
            self.page.goto(self.origin)
            self.page.locator('[data-candidate="1"].on').wait_for()
            self.assertEqual(self.page.locator('.toolbar-disclosure[data-view="aids"]').get_attribute('aria-expanded'), 'false')
            self.assertEqual(self.page.locator('.queue-toggle').get_attribute('aria-expanded'), 'false')
            self.assertLess(self.page.locator('.stage').bounding_box()['y'], 480)
            self.page.locator('.queue-toggle').focus()
            self.page.keyboard.press('Enter')
            self.assertTrue(self.page.locator('.queue-list').is_visible())
        self.page.goto(self.origin)
        self.page.reload()
        self.page.locator('[data-candidate="1"].on').wait_for()
        self.page.locator('[data-candidate="0"]').click()
        self.assertIn('candidate=old', self.page.url)
        self.page.reload()
        self.page.locator('[data-candidate="0"].on').wait_for()
        self.page.goto(self.origin + '/#item=item&candidate=v1')
        self.page.locator('.item-title').filter(has_text='Sample').wait_for()
        self.page.goto(self.origin + '/#item=missing')
        self.page.get_by_text('linked review item or candidate is unavailable', exact=False).wait_for()
        value['review']['entry']['candidate'] = 'missing'
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.page.goto(self.origin)
        self.page.get_by_text('declared review entry item or candidate is unavailable', exact=False).wait_for()

    def test_primary_display_flag_keeps_draft_identity_but_changes_manifest_hash(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        manifest = self.root / 'review-manifest.json'
        value = json.loads(manifest.read_text(encoding='utf-8'))
        value['items'][0]['refs'] = [{'label': 'Open', 'url': '/preview.html'}]
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        initial = self.feedback()
        value['items'][0]['refs'][0]['primary'] = True
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.page.reload()
        self.page.locator('.item-primary').wait_for()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        changed = self.feedback()
        self.assertEqual(changed['reviewDigest'], initial['reviewDigest'])
        self.assertFalse(changed['stale'])
        self.assertEqual(changed['decision'], 'accept')
        self.assertNotEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), initial['decisionManifestSha256'])

    def test_narrow_queue_reveals_current_and_storage_failure(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        manifest = self.root / 'review-manifest.json'
        value = json.loads(manifest.read_text(encoding='utf-8'))
        value['items'] = [{'id': f'item-{i}', 'title': f'Item {i}', 'candidates': [{'id': 'one', 'media': {'kind': 'image', 'url': 'image.png'}}]} for i in range(30)]
        value['review']['entry'] = {'item': 'item-29'}
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.page.set_viewport_size({'width': 360, 'height': 480})
        self.page.add_init_script("Object.defineProperty(window, 'localStorage', {get() { throw new Error('blocked'); }});")
        self.page.goto(self.origin)
        self.page.locator('.draft-state.unavailable:visible').wait_for()
        toggle = self.page.locator('.queue-toggle')
        self.assertIn('Item 29', toggle.inner_text())
        toggle.focus(); self.page.keyboard.press('Enter')
        self.page.locator('.row.active').wait_for()
        self.assertEqual(self.page.evaluate("document.activeElement.className"), 'queue-toggle')
        self.assertGreater(self.page.locator('.queue-list').evaluate('(e) => e.scrollTop'), 0)
        self.assertIn('item-29', self.page.locator('.row.active').inner_text())

    def test_primary_reference_tracks_item_and_is_optional(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        manifest = self.root / 'review-manifest.json'
        value = json.loads(manifest.read_text(encoding='utf-8'))
        value['items'][0]['refs'] = [{'label': 'Open experience', 'url': '/preview.html', 'primary': True}]
        value['items'].append({'id': 'second', 'title': 'Second', 'candidates': [{'id': 'one', 'media': {'kind': 'image', 'url': 'image.png'}}]})
        manifest.write_text(json.dumps(value), encoding='utf-8')
        for width in (1280, 360):
            self.page.set_viewport_size({'width': width, 'height': 480})
            self.page.goto(self.origin)
            link = self.page.locator('.item-primary')
            link.wait_for()
            self.assertEqual(link.inner_text(), 'Open experience')
            self.assertEqual(link.get_attribute('href'), self.origin + '/preview.html')
            self.assertEqual(link.get_attribute('target'), '_blank')
            self.page.goto(self.origin + '/#item=second')
            self.page.locator('.item-title').filter(has_text='Second').wait_for()
            self.assertFalse(link.is_visible())
        value['items'][0]['refs'].append({'label': 'Duplicate', 'url': '/preview.html', 'primary': True})
        manifest.write_text(json.dumps(value), encoding='utf-8')
        self.page.goto(self.origin)
        self.page.get_by_text('Invalid primary reference', exact=False).wait_for()
        for ref in ({'url': 'javascript:alert(1)', 'primary': True}, {'url': 'https://', 'primary': True}, {'url': '/preview.html', 'primary': 'yes'}):
            value['items'][0]['refs'] = [ref]
            manifest.write_text(json.dumps(value), encoding='utf-8')
            self.page.goto(self.origin)
            self.page.get_by_text('Invalid primary reference', exact=False).wait_for()

    def test_metadata_and_actual_bytes_expire_a_decision(self):
        media = {'kind': 'sprite', 'url': 'image.png', 'sha256': hashlib.sha256(self.image).hexdigest(),
                 'frameWidth': 8, 'frameHeight': 8, 'frameCount': 1, 'fps': 6}
        self.manifest(media)
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        initial = self.feedback()
        self.assertEqual(initial['verification']['state'], 'bound')
        media['fps'] = 60
        self.manifest(media, meta={'damage': 20})
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        changed = self.feedback()
        self.assertTrue(changed['stale'])
        self.assertIsNone(changed['decision'])
        self.page.locator('[data-decision="accept"]').click()
        (self.root / 'image.png').write_bytes(png((220, 40, 70, 255)))
        self.page.reload()
        self.page.locator('.notice').filter(has_text='differs from the manifest').wait_for()
        failed = self.feedback()
        self.assertEqual(failed['verification']['state'], 'failed')
        self.assertIsNone(failed['decision'])

    def test_data_uses_hashed_blob_and_live_embed_requires_review_again(self):
        self.manifest({'kind': 'data', 'images': [{'url': 'image.png'}]})
        self.opened()
        self.assertTrue(self.page.locator('.gallery img').get_attribute('src').startswith('blob:'))
        self.assertTrue(self.page.locator('.gallery a').get_attribute('href').startswith('blob:'))
        self.page.locator('[data-decision="accept"]').click()
        self.assertEqual(self.feedback()['verification']['state'], 'bound')
        self.manifest({'kind': 'embed', 'url': 'preview.html'})
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.page.locator('[data-decision="accept"]').click()
        self.assertEqual(self.feedback()['verification']['state'], 'unbound')
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertTrue(self.feedback()['stale'])

    def test_real_font_versions_are_isolated_and_rich_overflow_cannot_pass(self):
        win = Path(os.environ.get('WINDIR', '/nonexistent')) / 'Fonts'
        linux = Path('/usr/share/fonts/truetype/dejavu')
        mac = Path('/System/Library/Fonts/Supplemental')
        pairs = [(win / 'arial.ttf', win / 'cour.ttf'),
                 (linux / 'DejaVuSans.ttf', linux / 'DejaVuSansMono.ttf'),
                 (mac / 'Arial.ttf', mac / 'Courier New.ttf')]
        fonts = next((pair for pair in pairs if all(path.is_file() for path in pair)), None)
        if fonts is None:
            self.skipTest('Two distinct local test fonts unavailable')
        shutil.copyfile(fonts[0], self.root / 'a.ttf')
        shutil.copyfile(fonts[1], self.root / 'b.ttf')
        self.manifest({'kind': 'text', 'languages': {'en': 'sample'}})
        self.opened()
        result = self.page.evaluate('''async () => {
          const t = await import('./text-view.mjs'), a = await import('./analysis.mjs');
          const media = {kind:'text',languages:{en:'iiiiiiiiiiiiiiiiiiiiiiiiiiiiii'},box:{width:120,height:500},font:{family:'Same',url:location.origin+'/a.ttf',size:20,lineHeight:24}};
          const before = await t.measureText(media);
          await t.ensureFont({...media.font,url:location.origin+'/b.ttf'});
          const after = await t.measureText(media);
          const missing = {...media,font:{url:location.origin+'/missing.ttf'}};
          const rich = {kind:'text',markup:'tmp',languages:{en:'<size=200>W</size>'},box:{width:320,height:100},font:{size:20,lineHeight:24},maxLines:5};
          return {before,after,missing:await t.measureText(missing),rich:a.textChecks(rich,await t.measureText(rich)),mode:document.compatMode};
        }''')
        self.assertEqual(result['mode'], 'CSS1Compat')
        self.assertEqual(result['before'], result['after'])
        self.assertTrue(result['missing']['en']['fontFailed'])
        self.assertEqual(next(c['status'] for c in result['rich'] if c['id'] == 'fit'), 'fail')

    def test_shared_dependency_refresh_withholds_unselected_and_pending_decisions(self):
        self.manifest({'kind': 'data', 'images': [{'url': 'image.png'}], 'files': [{'url': 'slow.txt'}]})
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'].append({'id': 'other', 'title': 'Other', 'candidates': [{'id': 'v1', 'media': {'kind': 'data', 'images': [{'url': 'image.png'}]}}]})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        (self.root / 'slow.txt').write_text('dependency', encoding='utf-8')
        self.opened()
        self.page.locator('[data-decision="accept"]').click()
        self.page.locator('[data-index="1"]').click()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        (self.root / 'image.png').write_bytes(png((200, 10, 80, 255)))
        self.page.locator('[data-act="rerun"]').click()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        exported = self.feedback()
        self.assertEqual(exported['verification']['state'], 'bound')
        self.assertTrue(exported['stale'])
        self.assertIsNone(exported['decision'])
        held = []
        self.page.route('**/slow.txt', lambda route: held.append(route))
        self.page.locator('[data-index="0"]').click()
        self.page.locator('[data-act=rerun]').click()
        self.page.locator('.notice').filter(has_text='Checking the current content').wait_for()
        self.assertFalse(self.page.locator('[data-decision="accept"]').is_enabled())
        self.page.locator('[data-act=export]').click()
        self.page.locator('dialog[open] [role=status]').wait_for()
        self.assertEqual(self.page.locator('dialog[open] [data-export]').count(), 0)
        self.page.locator('dialog[open] [data-close]').click()
        for route in held:
            route.abort()

    def test_comparison_and_resampled_views_keep_annotation_guidance_current(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        item = manifest['items'][0]
        item['spec'] = {'tileX': True}
        item['candidates'].append({'id': 'reference', 'media': {'kind': 'image', 'url': 'image.png'}})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        self.page.locator('[data-compare="side"]').click()
        self.page.locator('.comparison-labels:not([hidden])').wait_for()
        self.assertIn('Reviewing', self.page.locator('.comparison-labels').inner_text())
        self.assertIn('Reference', self.page.locator('.comparison-labels').inner_text())
        self.assertIn('Turn comparison off', self.page.locator('.notes').inner_text())
        self.assertEqual(self.page.locator('[data-view="annotate"]').count(), 0)
        self.page.locator('[data-compare="off"]').click()
        self.page.locator('[data-mode="tile"]').click()
        self.assertEqual(self.page.get_by_role('heading', name='Annotations 0', exact=True).count(), 0)

    def test_toolbar_rows_collapse_independently_without_resetting_review(self):
        media = {'kind': 'sprite', 'url': 'image.png', 'frameWidth': 4, 'frameHeight': 8,
                 'frameCount': 2, 'fps': 6, 'pivot': [2, 7]}
        self.manifest(media)
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'][0]['candidates'].append({'id': 'reference', 'label': 'Reference v0', 'media': media})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        errors = []
        self.page.on('pageerror', lambda error: errors.append(str(error)))
        self.opened()
        self.page.locator('[data-time="play"]').click()
        aids = self.page.locator('[data-view="aids"][aria-controls]')
        comparison = self.page.locator('[data-view="comparison"][aria-controls]')
        self.assertTrue(self.page.locator('#viewbar-aids').is_visible())
        self.assertTrue(self.page.locator('#viewbar-comparison').is_visible())
        for tool in ['grid', 'bounds', 'onion']:
            self.page.locator('[data-toggle="%s"]' % tool).click()
        self.page.locator('[data-channel="alpha"]').click()
        self.page.locator('[data-decision="accept"]').click()
        before = self.feedback()
        self.page.locator('[data-compare="wipe"]').click()
        self.page.locator('.comparison-labels:not([hidden])').wait_for()
        frame = self.page.locator('.frame-label').inner_text()
        self.page.get_by_role('button', name='Collapse display aid settings', exact=True).click()
        self.page.get_by_role('button', name='Collapse comparison settings', exact=True).click()
        self.assertFalse(self.page.locator('#viewbar-aids').is_visible())
        self.assertFalse(self.page.locator('#viewbar-comparison').is_visible())
        for label in ['Pixel grid', 'Pivot', 'Bounds', 'Onion skin', 'Alpha']:
            self.assertIn(label, aids.inner_text())
        self.assertIn('Wipe', comparison.inner_text())
        self.assertIn('Reference v0', comparison.inner_text())
        self.assertTrue(self.page.locator('.comparison-labels').is_visible())
        self.assertEqual(self.page.locator('.frame-label').inner_text(), frame)
        # Space activates the disclosure itself; it must not be stolen by playback.
        aids.focus()
        aids.press('Space')
        self.assertTrue(self.page.locator('#viewbar-aids').is_visible())
        self.assertFalse(self.page.locator('#viewbar-comparison').is_visible())
        for tool in ['grid', 'pivot', 'bounds', 'onion']:
            self.assertEqual(self.page.locator('[data-toggle="%s"]' % tool).get_attribute('aria-pressed'), 'true')
        self.assertEqual(self.page.locator('[data-channel="alpha"]').get_attribute('aria-pressed'), 'true')
        after = self.feedback()
        self.assertEqual(after['reviewDigest'], before['reviewDigest'])
        self.assertEqual(after['decision'], 'accept')
        self.assertFalse(after['stale'])
        comparison.click()
        for width in [1280, 736, 360]:
            self.page.set_viewport_size({'width': width, 'height': 800})
            geometry = self.page.locator('.viewbar').evaluate('''bar => ({
                barBottom: bar.getBoundingClientRect().bottom,
                rowsBottom: Math.max(...Array.from(bar.querySelectorAll('.viewbar-row'))
                    .filter(row => row.getClientRects().length).map(row => row.getBoundingClientRect().bottom)),
                stageTop: document.querySelector('.stage').getBoundingClientRect().top,
                stageBottom: document.querySelector('.stage').getBoundingClientRect().bottom,
                timelineTop: document.querySelector('.timeline').getBoundingClientRect().top,
                stageColumnBottom: document.querySelector('.stage-col').getBoundingClientRect().bottom,
                inspectorTop: document.querySelector('.inspector').getBoundingClientRect().top
            })''')
            self.assertLessEqual(geometry['rowsBottom'], geometry['barBottom'] + 1)
            self.assertGreaterEqual(geometry['stageTop'], geometry['barBottom'] - 1)
            self.assertGreaterEqual(geometry['timelineTop'], geometry['stageBottom'] - 1)
            if width <= 900:
                self.assertGreaterEqual(geometry['inspectorTop'], geometry['stageColumnBottom'] - 1)
        comparison.click()
        self.page.reload()
        self.page.locator('[data-decision="accept"]:enabled').wait_for()
        self.assertTrue(self.page.locator('#viewbar-aids').is_visible())
        self.assertFalse(self.page.locator('#viewbar-comparison').is_visible())
        self.assertEqual(self.feedback()['decision'], 'accept')
        self.assertEqual(errors, [])

    def test_function_row_keeps_long_status_groups_in_stable_positions(self):
        media = {'kind': 'sprite', 'url': 'image.png', 'frameWidth': 4, 'frameHeight': 8,
                 'frameCount': 2, 'fps': 6, 'pivot': [2, 7]}
        self.manifest(media)
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        reference_label = 'Reference version with a deliberately long descriptive name ' * 3
        manifest['items'][0]['candidates'].append({'id': 'reference', 'label': reference_label, 'media': media})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        errors = []
        self.page.on('pageerror', lambda error: errors.append(str(error)))
        self.opened()
        for tool in ['grid', 'bounds', 'onion']:
            self.page.locator('[data-toggle="%s"]' % tool).click()
        self.page.locator('[data-channel="alpha"]').click()
        self.page.locator('[data-compare="wipe"]').click()
        self.page.get_by_role('button', name='Collapse display aid settings', exact=True).click()
        self.page.get_by_role('button', name='Collapse comparison settings', exact=True).click()
        for width in [1280, 1100, 1024, 736, 360]:
            self.page.set_viewport_size({'width': width, 'height': 900})
            geometry = self.page.locator('.viewbar-functions').evaluate('''row => {
                const rect = node => {
                    const r = node.getBoundingClientRect();
                    return {top:r.top, bottom:r.bottom, left:r.left, right:r.right};
                };
                const controls = Array.from(row.querySelectorAll('.toolbar-disclosure'));
                return {
                    availableWidth: row.closest('.stage-col').clientWidth,
                    basic: rect(row.previousElementSibling), row: rect(row),
                    groups: controls.map(rect),
                    overflow: row.scrollWidth > row.clientWidth || controls.some(c => c.scrollWidth > c.clientWidth)
                        || row.getBoundingClientRect().right > document.documentElement.clientWidth + 1
                        || row.closest('.body').scrollWidth > row.closest('.body').clientWidth
                };
            }''')
            self.assertFalse(geometry['overflow'])
            self.assertGreaterEqual(geometry['row']['top'], geometry['basic']['bottom'] - 1)
            aids, comparison = geometry['groups']
            if geometry['availableWidth'] > 480:
                self.assertAlmostEqual(aids['top'], comparison['top'], delta=1)
                self.assertGreaterEqual(comparison['left'], aids['right'])
            else:
                self.assertGreaterEqual(comparison['top'], aids['bottom'])
            self.assertGreaterEqual(geometry['row']['bottom'], max(aids['bottom'], comparison['bottom']))
            self.assertIn(reference_label.strip(), self.page.locator('[data-view="comparison"][aria-controls]').inner_text())
            self.assertIn('Onion skin', self.page.locator('[data-view="aids"][aria-controls]').inner_text())
        self.assertEqual(errors, [])

    def test_late_reference_load_keeps_disclosure_keyboard_focus(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['items'][0]['candidates'].append({'id': 'reference', 'media': {'kind': 'image', 'url': 'slow-reference.png'}})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.opened()
        pending = []
        self.page.route('**/slow-reference.png', lambda route: pending.append(route))
        self.page.locator('[data-compare="side"]').click()
        aids = self.page.locator('[data-view="aids"][aria-controls]')
        aids.focus()
        aids.press('Space')
        self.assertFalse(self.page.locator('#viewbar-aids').is_visible())
        self.assertTrue(pending)
        pending[0].fulfill(status=200, content_type='image/png', body=self.image)
        self.page.locator('.comparison-labels:not([hidden])').wait_for()
        self.assertTrue(aids.evaluate('(button) => button === document.activeElement'))
        aids.press('Space')
        self.assertTrue(self.page.locator('#viewbar-aids').is_visible())

    def test_closed_toolbar_summaries_follow_shortcuts_candidates_and_media(self):
        media = {'kind': 'sprite', 'url': 'image.png', 'frameWidth': 4, 'frameHeight': 8,
                 'frameCount': 2, 'fps': 6, 'pivot': [2, 7]}
        self.manifest(media)
        path = self.root / 'review-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['review']['language'] = 'zh-CN'
        manifest['items'][0]['candidates'].append({'id': 'v2', 'media': media})
        manifest['items'].append({'id': 'image', 'title': 'Single image', 'candidates': [
            {'id': 'only', 'media': {'kind': 'image', 'url': 'image.png'}}]})
        path.write_text(json.dumps(manifest), encoding='utf-8')
        errors = []
        self.page.on('pageerror', lambda error: errors.append(str(error)))
        self.opened()
        self.page.get_by_role('button', name='收起辅助显示设置', exact=True).click()
        self.page.get_by_role('button', name='收起版本对比设置', exact=True).click()
        self.page.keyboard.press('g')
        aids = self.page.locator('[data-view="aids"][aria-controls]')
        comparison = self.page.locator('[data-view="comparison"][aria-controls]')
        self.assertIn('像素网格', aids.inner_text())
        self.assertIn('轴心', aids.inner_text())
        self.page.keyboard.press('c')
        self.page.locator('.comparison-labels:not([hidden])').wait_for()
        self.assertIn('并排', comparison.inner_text())
        self.assertFalse(self.page.locator('#viewbar-comparison').is_visible())
        self.page.locator('[data-candidate="1"]').click()
        self.page.wait_for_function("document.querySelector('.comparison-labels').textContent.includes('对照 · v1')")
        self.assertIn('v1', comparison.inner_text())
        self.assertEqual(self.page.locator('[data-view="compare-with"]').input_value(), 'v1')
        self.page.keyboard.press('c')
        self.assertIn('关闭', comparison.inner_text())
        self.page.locator('.row[data-index="1"]').click()
        self.page.wait_for_function("location.hash.includes('item=image')")
        self.assertEqual(self.page.locator('[data-view="comparison"]').count(), 0)
        self.assertIn('像素网格', aids.inner_text())
        self.assertNotIn('轴心', aids.inner_text())
        self.assertNotIn('洋葱皮', aids.inner_text())
        for width in [1024, 736, 360]:
            self.page.set_viewport_size({'width': width, 'height': 800})
            self.assertFalse(self.page.locator('.viewbar').evaluate('(bar) => bar.scrollWidth > bar.clientWidth'))
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()

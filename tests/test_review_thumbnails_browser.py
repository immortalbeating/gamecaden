"""Chromium coverage for decoded sprite-sheet thumbnails in both review surfaces."""
import json
import os
import struct
import zlib

from test_review_browser import ReviewBrowserFixture


def sheet_png():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    colors = [(240, 30, 20, 255), (20, 230, 30, 255), (20, 30, 240, 255),
              (240, 220, 20, 255), (220, 20, 220, 255), (20, 220, 220, 255)]
    rows = []
    for y in range(16):
        rows.append(b'\0' + b''.join(bytes(colors[(y // 8) * 3 + x // 8]) for x in range(24)))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 24, 16, 8, 6, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))


class SpriteThumbnails(ReviewBrowserFixture):
    def test_decoded_frame_size_queue_versions_and_fallbacks(self):
        (self.root / 'sheet.png').write_bytes(sheet_png())
        sprite = {'kind': 'sprite', 'url': 'sheet.png', 'frameWidth': 8, 'frameHeight': 8, 'frameCount': 6, 'fps': 3}
        explicit = {**sprite, 'width': 100, 'height': 200}
        invalid = {**sprite, 'frameWidth': 100}
        rectangular = {**sprite, 'frameHeight': 4, 'frameCount': 12}
        overflow = {**sprite, 'frameCount': 7}
        items = [
            {'id': 'sprite', 'title': 'Sprite', 'candidates': [
                {'id': 'first', 'media': sprite}, {'id': 'explicit', 'media': explicit},
                {'id': 'invalid', 'media': invalid}, {'id': 'rectangle', 'media': rectangular},
                {'id': 'overflow', 'media': overflow}]},
            {'id': 'ordinary', 'title': 'Image', 'candidates': [{'id': 'v', 'media': {'kind': 'image', 'url': 'image.png'}}]},
            {'id': 'layers', 'title': 'Layers', 'candidates': [{'id': 'v', 'media': {'kind': 'layers', 'layers': [{'id': 'a', 'url': 'image.png'}]}}]},
            {'id': 'missing', 'title': 'Missing', 'candidates': [{'id': 'v', 'media': {'kind': 'image', 'url': 'missing.png'}}]},
        ]
        (self.root / 'review-manifest.json').write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'thumbs', 'language': 'en'}, 'items': items}), encoding='utf8')
        self.page.goto(self.origin)
        queue = self.page.locator('[data-index="0"] .sheet')
        queue.wait_for()
        version = self.page.locator('[data-candidate="0"] .sheet')
        version.wait_for()
        for loc, size in [(queue, 40), (version, 32), (self.page.locator('[data-candidate="1"] .sheet'), 32)]:
            data = loc.evaluate('e => { const r=e.getBoundingClientRect(), s=getComputedStyle(e); return {w:r.width,h:r.height,bg:s.backgroundSize,pos:s.backgroundPosition}; }')
            self.assertEqual((data['w'], data['h']), (size, size))
            self.assertEqual(data['bg'], f'{size * 3}px {size * 2}px')
            self.assertEqual(data['pos'], '0% 0%')
        self.assertEqual(self.page.locator('[data-candidate="2"] .thumb img').count(), 1)
        rectangle = self.page.locator('[data-candidate="3"] .sheet')
        rectangle.wait_for()
        rect = rectangle.evaluate('e => {const r=e.getBoundingClientRect(); return [r.width, r.height, getComputedStyle(e).backgroundSize]}')
        self.assertEqual(rect, [32, 16, '96px 64px'])
        self.assertEqual(self.page.locator('[data-candidate="4"] .thumb img').count(), 1)
        self.page.locator('[data-index="1"] .thumb img').wait_for()
        self.page.locator('[data-index="2"] .thumb img.stack').wait_for()
        self.page.locator('[data-index="3"] .thumb[title]').wait_for(timeout=6000)
        self.page.locator('[data-candidate="1"]').click()
        self.assertIn('candidate=explicit', self.page.url)
        self.page.locator('[data-frame="2"]').click()
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '2')
        self.assertEqual(self.page.locator('.stage canvas').count(), 1)
        if os.environ.get('GAMECADEN_THUMB_SCREENSHOT'):
            self.page.screenshot(path=os.environ['GAMECADEN_THUMB_SCREENSHOT'])

    def test_transparent_sheet_centres_a_visible_pose_but_keeps_original_canvas(self):
        def chunk(kind, data):
            return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
        for name, frame in [('middle', 1), ('last', 2), ('empty', -1)]:
            rows = []
            for y in range(64):
                rows.append(b'\0' + b''.join(
                    b'\x20\x60\xc0\xff' if x//64 == frame and 20 <= x % 64 < 36 and 16 <= y < 40 else b'\0'*4
                    for x in range(192)))
            (self.root / (name + '.png')).write_bytes(
                b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 192, 64, 8, 6, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))
        variants = [{'id': name, 'media': {'kind': 'sprite', 'url': name + '.png',
                     'frameWidth': 64, 'frameHeight': 64, 'frameCount': 3, 'fps': 3}} for name in ('middle','last','empty')]
        doc = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'poses', 'language': 'en'},
               'items': [{'id': 'motion', 'title': 'Motion', 'candidates': variants}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(doc), encoding='utf8')
        self.page.goto(self.origin)
        self.page.locator('.timeline[aria-busy=false]').wait_for()
        self.page.locator('[data-frame="1"]').click()
        for selector, tile, expected in [('.row.active .sheet', 40, 1),
                ('[data-candidate="0"] .sheet', 32, 1), ('[data-candidate="1"] .sheet', 32, 2)]:
            info = self.page.locator(selector).evaluate("""e => {
                const style = getComputedStyle(e), rect = e.getBoundingClientRect();
                const [bw, bh] = style.backgroundSize.split(' ').map(parseFloat);
                const [x, y] = style.backgroundPosition.split(' ').map(parseFloat);
                return {w:rect.width, h:rect.height, left:-x/bw*192, top:-y/bh*64,
                        right:(rect.width-x)/bw*192, bottom:(rect.height-y)/bh*64};
            }""")
            self.assertEqual(info['h'], tile)
            self.assertGreater(info['w'], tile * .6)
            self.assertLess(info['w'], tile)
            self.assertLessEqual(info['left'], expected*64 + 20)
            self.assertGreater(info['left'], expected*64)
            self.assertGreaterEqual(info['right'], expected*64 + 36)
            self.assertLess(info['right'], (expected+1)*64)
            self.assertLess(info['top'], 16)
            self.assertGreater(info['bottom'], 40)
        empty = self.page.locator('[data-candidate="2"] .sheet')
        self.assertEqual(empty.evaluate("e=>getComputedStyle(e).backgroundSize"), '96px 32px')
        self.assertIn('64×64', self.page.locator('.stage-badge').text_content())
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '1')

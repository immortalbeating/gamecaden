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

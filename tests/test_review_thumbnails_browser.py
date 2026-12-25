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
        for selector, expected in [('[data-index="0"] .thumb img', [8,8]),
                                   ('[data-candidate="0"] .thumb img', [8,8]),
                                   ('[data-candidate="1"] .thumb img', [8,8]),
                                   ('[data-candidate="2"] .thumb img', [24,16]),
                                   ('[data-candidate="3"] .thumb img', [8,4]),
                                   ('[data-candidate="4"] .thumb img', [24,16])]:
            image = self.page.locator(selector)
            image.wait_for()
            self.assertEqual(image.evaluate('e => [e.naturalWidth,e.naturalHeight]'), expected)
            self.assertTrue(image.get_attribute('src').startswith('data:image/png;base64,'))
        queue = self.page.locator('[data-index="0"] .thumb img')
        self.assertEqual(queue.evaluate("""e => { const c=document.createElement('canvas'); c.width=e.naturalWidth;c.height=e.naturalHeight;const g=c.getContext('2d');g.drawImage(e,0,0);return [...g.getImageData(0,0,1,1).data]; }"""), [240,30,20,255])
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
        for selector in ('.row.active .thumb img', '[data-candidate="0"] .thumb img', '[data-candidate="1"] .thumb img'):
            image = self.page.locator(selector)
            image.wait_for()
            dims = image.evaluate('e=>[e.naturalWidth,e.naturalHeight]')
            self.assertLess(dims[0], 64)
            self.assertGreater(dims[0], 16)
            self.assertLess(dims[1], 64)
            self.assertGreater(dims[1], 24)
            self.assertEqual(image.evaluate("""e => { const c=document.createElement('canvas');c.width=e.naturalWidth;c.height=e.naturalHeight;const g=c.getContext('2d');g.drawImage(e,0,0);return [...g.getImageData(Math.floor(c.width/2),Math.floor(c.height/2),1,1).data]; }"""), [32,96,192,255])
        empty = self.page.locator('[data-candidate="2"] .thumb img')
        empty.wait_for()
        self.assertEqual(empty.evaluate('e=>[e.naturalWidth,e.naturalHeight]'), [64,64])
        self.assertIn('64×64', self.page.locator('.stage-badge').text_content())
        self.assertEqual(self.page.locator('[data-frame].on').get_attribute('data-frame'), '1')

    def test_large_sheet_bounded_thumbnail_work_and_live_image_survives_eviction(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        result = self.page.evaluate("""async () => {
          const m = await import('./media.mjs');
          const canvas=document.createElement('canvas'); canvas.width=4096; canvas.height=4096;
          const g=canvas.getContext('2d'); g.fillStyle='#2174bb'; g.fillRect(0,0,4096,4096);
          const blob=await new Promise(r=>canvas.toBlob(r,'image/png'));
          const fetch0=window.fetch, bitmap0=window.createImageBitmap;
          let active=0, peak=0, calls=0;
          window.fetch=async url => String(url).includes('/synthetic-') ? (calls++,new Response(blob,{headers:{'content-type':'image/png'}})) : fetch0(url);
          window.createImageBitmap=async (...args) => { active++; peak=Math.max(peak,active); try { await new Promise(r=>setTimeout(r,25)); return await bitmap0(...args); } finally { active--; } };
          const thumbs=await Promise.all(Array.from({length:5},(_,i)=>m.loadThumbnail(location.origin+'/synthetic-thumb-'+i,{kind:'sprite',frameWidth:512,frameHeight:512,frameCount:64})));
          const thumbCalls=calls;
          const one=await m.loadImage(location.origin+'/synthetic-full-a');
          const two=await m.loadImage(location.origin+'/synthetic-full-b');
          const afterTwo=calls;
          const again=await m.loadImage(location.origin+'/synthetic-full-a');
          const test=document.createElement('canvas');test.width=test.height=1;
          test.getContext('2d').drawImage(one.bitmap,0,0,1,1);
          const pixel=[...test.getContext('2d').getImageData(0,0,1,1).data];
          const same=one===again;
          const src=await fetch(one.src).then(r=>r.ok);
          window.fetch=fetch0;window.createImageBitmap=bitmap0;
          return {peak,thumbCalls,thumbs:thumbs.map(x=>[x.width,x.height,x.src.length]),afterTwo,calls,pixel,same,src,two:two.width};
        }""")
        self.assertLessEqual(result['peak'], 2)
        self.assertEqual(result['thumbCalls'], 5)
        self.assertTrue(all(w <= 128 and h <= 128 and size < 100000 for w,h,size in result['thumbs']))
        self.assertEqual(result['calls'], result['afterTwo'] + 1)
        self.assertFalse(result['same'])
        self.assertTrue(result['src'])
        self.assertEqual(result['pixel'], [33,116,187,255])
        self.assertEqual(result['two'], 4096)
        self.assertEqual(self.page.locator('.stage canvas').count(), 1)

    def test_long_version_strip_loads_visible_thumbnails_on_scroll(self):
        candidates = [{'id': 'v' + str(i), 'media': {'kind':'image', 'url':'version-' + str(i) + '.png'}} for i in range(500)]
        doc = {'schema':'gamecaden.review-manifest.v1','review':{'id':'long','language':'en'},
               'items':[{'id':'one','candidates':candidates}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(doc),encoding='utf8')
        requests = []
        def respond(route):
            requests.append(route.request.url)
            route.fulfill(body=self.image,content_type='image/png')
        self.page.route('**/version-*.png',respond)
        self.page.goto(self.origin)
        self.page.locator('[data-candidate="0"] .thumb img').wait_for()
        self.page.wait_for_timeout(500)
        self.assertLess(len(requests), 100)
        self.page.locator('.versions').evaluate('e=>e.scrollLeft=e.scrollWidth')
        self.page.locator('[data-candidate="499"] .thumb img').wait_for(timeout=10000)
        self.assertLess(len(requests), 150)

    def test_full_image_decodes_are_limited_and_deduplicated(self):
        self.manifest({'kind':'image','url':'image.png'})
        self.opened()
        info = self.page.evaluate("""async () => {
          const {loadImage}=await import('./media.mjs');
          const fetch0=window.fetch, bitmap0=window.createImageBitmap;
          const blob=await fetch0('/image.png').then(r=>r.blob());
          let active=0,peak=0,fetches=0;
          window.fetch=async u=>String(u).includes('/parallel-') ? (fetches++,new Response(blob,{headers:{'content-type':'image/png'}})) : fetch0(u);
          window.createImageBitmap=async (...args)=>{active++;peak=Math.max(peak,active);try {await new Promise(r=>setTimeout(r,30));return await bitmap0(...args);}finally{active--;}};
          const urls=Array.from({length:6},(_,i)=>location.origin+'/parallel-'+i);
          const values=await Promise.all([...urls.map(loadImage),loadImage(urls[0])]);
          window.fetch=fetch0;window.createImageBitmap=bitmap0;
          return {peak,fetches,same:values[0]===values[6]};
        }""")
        self.assertLessEqual(info['peak'],2)
        self.assertEqual(info['fetches'],6)
        self.assertTrue(info['same'])

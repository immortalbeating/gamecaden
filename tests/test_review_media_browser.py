import json
import math
import struct
import wave
import test_review_browser as base


def triangle_glb():
    vertices = struct.pack('<9f', -1, 0, 0, 1, 0, 0, 0, 2, 0)
    document = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
                'nodes': [{'mesh': 0}], 'meshes': [{'primitives': [{'attributes': {'POSITION': 0}}]}],
                'buffers': [{'byteLength': len(vertices)}],
                'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(vertices)}],
                'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3', 'min': [-1, 0, 0], 'max': [1, 2, 0]}]}
    payload = json.dumps(document, separators=(',', ':')).encode()
    payload += b' ' * (-len(payload) % 4)
    return (struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(payload) + 8 + len(vertices)) +
            struct.pack('<I4s', len(payload), b'JSON') + payload + struct.pack('<I4s', len(vertices), b'BIN\0') + vertices)


class MediaInteractions(base.ReviewBrowserFixture):
    def test_cancelled_annotation_does_not_commit(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        self.page.locator('[data-view="annotate"]').click()
        canvas = self.page.locator('.stage canvas')
        box = canvas.bounding_box()
        x, y = box['x'] + box['width']/2, box['y'] + box['height']/2
        self.page.mouse.move(x-30, y-30)
        self.page.mouse.down()
        self.page.mouse.move(x+30, y+30)
        canvas.dispatch_event('pointercancel', {'pointerId': 1, 'pointerType': 'mouse'})
        self.page.mouse.up()
        self.assertEqual(self.page.locator('[data-note-text]').count(), 0)
        self.page.mouse.move(x-30, y-30)
        self.page.mouse.down()
        self.page.mouse.move(x+30, y+30)
        self.page.mouse.up()
        self.assertEqual(self.page.locator('[data-note-text]').count(), 1)

    def test_pending_audio_is_unloaded_on_switch(self):
        with wave.open(str(self.root / 'tone.wav'), 'wb') as out:
            out.setparams((1, 2, 8000, 8000, 'NONE', 'not compressed'))
            out.writeframes(b''.join(struct.pack('<h', int(10000 * math.sin(i / 10))) for i in range(8000)))
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        self.page.evaluate('''async () => {
          const original = window.fetch;
          window.fetch = async (...args) => { if (String(args[0]).includes('tone.wav')) await new Promise(r => window.releaseAudio = r); return original(...args); };
          const {createAudioView} = await import('./audio-view.mjs');
          const host = document.createElement('div'); document.body.append(host);
          window.audioTest = {host, view:createAudioView(host, {audioBurst:'Burst',audioLoop:'Loop',audioWave:'Wave',audioSpectrum:'Spectrum',audioPlay:'Play',audioStop:'Stop'})};
          window.audioPending = window.audioTest.view.show({url:'tone.wav'});
        }''')
        self.page.wait_for_function("typeof window.releaseAudio === 'function'")
        self.page.evaluate('() => { window.audioTest.view.stop(); window.releaseAudio(); }')
        self.page.evaluate('window.audioPending')
        self.assertTrue(self.page.locator('body > div:last-child [data-act="play"]').is_disabled())
        self.assertEqual(self.page.locator('body > div:last-child [data-act="play"]').inner_text(), 'Play')

    def test_video_load_play_step_and_unload(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        supported = self.page.evaluate("""async () => {
          const canvas = document.createElement('canvas'); canvas.width = canvas.height = 32;
          const stream = canvas.captureStream(10), chunks = [];
          if (!window.MediaRecorder || !MediaRecorder.isTypeSupported('video/webm')) return false;
          const recorder = new MediaRecorder(stream, {mimeType:'video/webm'});
          recorder.ondataavailable = e => chunks.push(e.data);
          const done = new Promise(r => recorder.onstop = r);
          recorder.start();
          const ctx = canvas.getContext('2d'); ctx.fillStyle = 'red'; ctx.fillRect(0, 0, 32, 32);
          await new Promise(r => setTimeout(r, 450)); recorder.stop(); await done;
          stream.getTracks().forEach(t => t.stop());
          const bytes = await new Blob(chunks, {type:'video/webm'}).arrayBuffer();
          const original = window.fetch;
          window.fetch = async (...args) => String(args[0]).includes('generated.webm') ? new Response(bytes, {headers:{'Content-Type':'video/webm'}}) : original(...args);
          const {createVideoView} = await import('./video-view.mjs');
          const host = document.createElement('div'); document.body.append(host);
          window.videoTest = {host, view:createVideoView(host, {prevFrame:'Previous',nextFrame:'Next',fit:'Fit',audioLoop:'Loop',videoStamp:'Stamp',audioPlay:'Play',audioStop:'Stop',assumed:'assumed'})};
          await window.videoTest.view.show({url:'generated.webm',fps:10});
          return true;
        }""")
        if not supported:
            self.skipTest('Chromium MediaRecorder WebM unavailable')
        video = self.page.locator('body > div:last-child video')
        self.page.wait_for_function("document.querySelector('body > div:last-child video').readyState >= 1")
        self.page.locator('body > div:last-child [data-act="next"]').click()
        self.assertGreater(video.evaluate('(v) => v.currentTime'), 0)
        self.page.locator('body > div:last-child [data-act="loop"]').check()
        self.page.locator('body > div:last-child [data-act="play"]').click()
        self.page.wait_for_function("!document.querySelector('body > div:last-child video').paused")
        self.page.evaluate('window.videoTest.view.stop()')
        self.assertFalse(video.evaluate('(v) => v.hasAttribute("src")'))
        self.assertTrue(video.evaluate('(v) => v.paused'))
        self.page.evaluate('''() => {
          const original = window.fetch;
          window.fetch = async (...args) => { if (String(args[0]).includes('slow-generated.webm')) { await new Promise(r => window.releaseVideo = r); args[0] = 'generated.webm'; } return original(...args); };
          window.pendingVideo = window.videoTest.view.show({url:'slow-generated.webm',fps:10});
        }''')
        self.page.wait_for_function("typeof window.releaseVideo === 'function'")
        self.page.evaluate('() => { window.videoTest.view.stop(); window.releaseVideo(); }')
        self.page.evaluate('window.pendingVideo')
        self.assertFalse(video.evaluate('(v) => v.hasAttribute("src")'))

    def test_model_turntable_visibility_and_camera(self):
        (self.root / 'triangle.glb').write_bytes(triangle_glb())
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        info = self.page.evaluate("""async () => {
          const {createModelView, loadModel} = await import('./model-view.mjs');
          const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:10px;top:10px;width:400px;height:350px;z-index:99';
          document.body.append(host);
          const view = createModelView(host), url = location.origin + '/triangle.glb';
          const info = await view.show({url});
          const model = await loadModel(url);
          window.modelTest = {view, host, root:model.model.scene};
          return info;
        }""")
        self.assertEqual(info['stats']['triangles'], 1)
        self.page.evaluate("window.modelTest.view.set({turntable:true})")
        self.page.wait_for_timeout(150)
        before = self.page.evaluate('window.modelTest.root.rotation.y')
        self.page.wait_for_timeout(150)
        self.assertGreater(self.page.evaluate('window.modelTest.root.rotation.y'), before)
        self.page.evaluate('window.modelTest.host.hidden = true')
        self.page.wait_for_timeout(1000)
        hidden = self.page.evaluate('window.modelTest.root.rotation.y')
        self.page.evaluate('window.modelTest.host.hidden = false')
        self.page.wait_for_timeout(70)
        resumed = self.page.evaluate('window.modelTest.root.rotation.y')
        self.assertLess(resumed - hidden, 0.2)
        self.page.evaluate("window.modelTest.view.set({turntable:false}); window.modelTest.view.view('front')")
        self.page.wait_for_timeout(100)
        front = self.page.locator('body > div:last-child canvas').evaluate('(c) => c.toDataURL()')
        canvas = self.page.locator('body > div:last-child canvas')
        canvas.hover(position={'x': 200, 'y': 175})
        self.page.mouse.down(); self.page.mouse.move(270, 175, steps=8); self.page.mouse.up()
        self.page.wait_for_timeout(150)
        self.assertNotEqual(front, canvas.evaluate('(c) => c.toDataURL()'))
        self.page.evaluate('window.modelTest.view.destroy()')

    def test_audio_play_stop_replay_loop(self):
        with wave.open(str(self.root / 'tone.wav'), 'wb') as out:
            out.setparams((1, 2, 8000, 4000, 'NONE', 'not compressed'))
            out.writeframes(b''.join(struct.pack('<h', int(10000 * math.sin(i / 10))) for i in range(4000)))
        self.manifest({'kind': 'audio', 'url': 'tone.wav'})
        self.opened()
        play = self.page.locator('.audio-panel [data-act="play"]')
        self.page.locator('.audio-panel [data-act="loop"]').check()
        play.click()
        self.assertEqual(play.inner_text(), 'Stop')
        self.page.wait_for_timeout(750)
        self.assertEqual(play.inner_text(), 'Stop')
        play.click()
        self.assertEqual(play.inner_text(), 'Play')
        play.click()
        self.assertEqual(play.inner_text(), 'Stop')
        play.click()
        self.assertEqual(play.inner_text(), 'Play')

    def test_layer_visibility_and_text_scaling(self):
        (self.root / 'other.png').write_bytes(base.png((200, 50, 10, 255)))
        self.manifest({'kind':'layers', 'layers':[{'id':'back', 'url':'image.png'}, {'id':'front', 'url':'other.png'}]})
        self.opened()
        front = self.page.locator('[data-layer="front"]')
        self.assertEqual(front.get_attribute('aria-pressed'), 'true')
        front.click()
        self.assertEqual(self.page.locator('[data-layer="front"]').get_attribute('aria-pressed'), 'false')
        self.page.locator('[data-layer="front"]').click()
        self.assertEqual(self.page.locator('[data-layer="front"]').get_attribute('aria-pressed'), 'true')
        self.manifest({'kind':'text', 'languages':{'en':'[b]Hello[/b]', 'zh':'World'}, 'markup':'bbcode', 'box':{'width':200,'height':100}})
        self.page.reload()
        self.page.locator('.text-box b').wait_for()
        self.assertEqual(self.page.locator('.text-box b').inner_text(), 'Hello')
        self.assertEqual(self.page.locator('.text-box').count(), 2)

    def test_late_model_load_respects_departed_stage(self):
        (self.root / 'slow.glb').write_bytes(triangle_glb())
        self.manifest({'kind':'image', 'url':'image.png'})
        self.opened()
        self.page.evaluate("""async () => {
          const original = window.fetch;
          window.fetch = async (...args) => { if (String(args[0]).includes('slow.glb')) await new Promise(r => window.releaseModel = r); return original(...args); };
          const {createModelView} = await import('./model-view.mjs');
          const host = document.createElement('div'); host.style.cssText = 'width:400px;height:300px'; document.body.append(host);
          const view = createModelView(host);
          window.lateModel = {view,host,active:true};
          window.lateModel.pending = view.show({url:location.origin + '/slow.glb'}, '#555555', () => window.lateModel.active);
        }""")
        self.page.wait_for_function("typeof window.releaseModel === 'function'")
        self.page.evaluate('() => { window.lateModel.active = false; window.lateModel.host.remove(); window.releaseModel(); }')
        self.assertIsNone(self.page.evaluate('window.lateModel.pending'))
        self.page.evaluate('window.lateModel.view.destroy()')

    def test_empty_annotation_escape_undo_once(self):
        self.manifest({'kind': 'image', 'url': 'image.png'})
        self.opened()
        self.page.locator('[data-view="annotate"]').click()
        box = self.page.locator('.stage canvas').bounding_box()
        x, y = box['x'] + box['width']/2, box['y'] + box['height']/2
        self.page.mouse.move(x-30, y-30)
        self.page.mouse.down()
        self.page.mouse.move(x+30, y+30)
        self.page.mouse.up()
        note = self.page.locator('[data-note-text="0"]')
        note.wait_for()
        self.assertTrue(note.evaluate('el => el === document.activeElement'))
        self.page.keyboard.press('Escape')
        self.page.keyboard.press('Control+z')
        self.assertEqual(self.page.locator('[data-note-text]').count(), 0)
        self.page.locator('[data-view="annotate"]').click()
        self.page.mouse.move(x-30, y-30)
        self.page.mouse.down()
        self.page.mouse.move(x+30, y+30)
        self.page.mouse.up()
        note = self.page.locator('[data-note-text="0"]')
        note.fill('Comment')
        self.page.keyboard.press('Escape')
        self.page.keyboard.press('Control+z')
        self.assertEqual(self.page.locator('[data-note-text="0"]').input_value(), '')
        self.page.keyboard.press('Control+z')
        self.assertEqual(self.page.locator('[data-note-text]').count(), 0)

    def test_loading_controls_are_disabled_until_media_ready(self):
        self.manifest({'kind': 'sprite', 'url': 'image.png', 'frameWidth': 2, 'frameHeight': 8, 'frameCount': 4, 'fps': 8})
        held = []
        self.page.route('**/image.png', lambda route: held.append(route))
        self.page.goto(self.origin, wait_until='domcontentloaded')
        self.page.locator('[data-frame="3"]').wait_for()
        self.assertTrue(self.page.locator('[data-frame="3"]').is_disabled())
        self.assertEqual(self.page.locator('.timeline').get_attribute('aria-busy'), 'true')
        while held:
            held.pop().continue_()
        self.page.unroute('**/image.png')
        self.page.locator('[data-frame="3"]:enabled').wait_for()
        self.page.locator('[data-frame="3"]').click()
        self.assertEqual(self.page.locator('[data-frame="3"]').get_attribute('aria-current'), 'true')

    def test_pending_audio_play_is_disabled(self):
        with wave.open(str(self.root / 'tone.wav'), 'wb') as out:
            out.setparams((1, 2, 8000, 8000, 'NONE', 'not compressed'))
            out.writeframes(b'\0\0' * 8000)
        self.manifest({'kind': 'audio', 'url': 'tone.wav'})
        held = []
        self.page.route('**/tone.wav', lambda route: held.append(route))
        self.page.goto(self.origin, wait_until='domcontentloaded')
        play = self.page.locator('.audio-panel [data-act="play"]')
        play.wait_for()
        self.assertTrue(play.is_disabled())
        while held:
            held.pop().continue_()
        self.page.unroute('**/tone.wav')
        play.wait_for(state='visible')
        self.page.locator('.audio-panel [data-act="play"]:enabled').wait_for()
        play.click()
        self.assertEqual(play.inner_text(), 'Stop')

    def test_refresh_restores_only_one_current_sprite_frame(self):
        self.manifest({'kind': 'sprite', 'url': 'image.png', 'frameWidth': 2, 'frameHeight': 8, 'frameCount': 4, 'fps': 8})
        self.opened()
        self.page.locator('[data-frame="3"]').click()
        self.page.evaluate('''() => { const original = window.fetch; window.releaseRefresh = null; window.fetch = async (...args) => { if (String(args[0]).includes('image.png')) { window.fetch = original; await new Promise(resolve => window.releaseRefresh = resolve); } return original(...args); }; }''')
        self.page.locator('[data-act=rerun]').click()
        self.page.wait_for_function('window.releaseRefresh !== null')
        self.page.evaluate('window.releaseRefresh()')
        self.page.locator('[data-frame="3"][aria-current=true]').wait_for()
        self.assertEqual(self.page.locator('[data-frame][aria-current=true]').count(), 1)
        self.assertEqual(self.page.locator('[data-frame].on').count(), 1)

import hashlib, importlib.util, http.server, os, shutil, subprocess, tempfile, threading, unittest
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript'}
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path == '/large.webm' and self.headers.get('Range'):
            path = Path(self.directory)/'large.webm'; size = path.stat().st_size
            first, last = self.headers['Range'][6:].split('-', 1)
            start = int(first or 0); end = min(int(last) if last else size-1, size-1)
            self.send_response(206); self.send_header('Content-Type','video/webm'); self.send_header('Accept-Ranges','bytes'); self.send_header('Content-Range', f'bytes {start}-{end}/{size}'); self.send_header('Content-Length', str(end-start+1)); self.end_headers()
            try:
                with path.open('rb') as stream:
                    stream.seek(start); remaining = end-start+1
                    while remaining:
                        chunk=stream.read(min(65536,remaining))
                        if not chunk: break
                        self.wfile.write(chunk); remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
            return
        super().do_GET()
@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Playwright required')
class ReviewBrowserFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        try: cls.browser = cls.playwright.chromium.launch(headless=True)
        except Exception as exc:
            cls.playwright.stop(); raise unittest.SkipTest(str(exc))
    @classmethod
    def tearDownClass(cls): cls.browser.close(); cls.playwright.stop()
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'plugins/gamecaden/panels/review-kit', self.root, dirs_exist_ok=True)
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(self.root)))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.origin = f'http://127.0.0.1:{self.server.server_port}'
        self.context = self.browser.new_context(viewport={'width':1280, 'height':720}); self.page = self.context.new_page()
    def tearDown(self):
        self.context.close(); self.server.shutdown(); self.server.server_close(); self.temp.cleanup()

class DocumentBrowser(ReviewBrowserFixture):
    def silent_video(self):
        executable = shutil.which('ffmpeg')
        if not executable:
            from imageio_ffmpeg import get_ffmpeg_exe
            executable = get_ffmpeg_exe()
        video = self.root / 'large.webm'
        subprocess.run([executable, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'testsrc=size=320x240:rate=10', '-t', '4', '-pix_fmt', 'yuv420p',
                        '-c:v', 'libvpx', '-an', '-y', str(video)], check=True)
        with video.open('ab') as out:
            out.write(b'\0' * (5 * 1024 * 1024))

    def test_chapters_changes_comments_and_switch(self):
        old = '# Overview\nFirst paragraph.\n\n# Details\nOld text.\n'
        new = '# Overview\nFirst paragraph.\n\n# Details\nNew text.\n'
        (self.root/'old.md').write_text(old, encoding='utf-8')
        (self.root/'new.md').write_text(new, encoding='utf-8')
        self.page.goto(self.origin)
        self.page.evaluate('''async () => {
          const {renderQuestion} = await import('/question-materials.mjs');
          document.body.innerHTML = '<main id="host"></main>';
          window.comments = [];
          window.release = renderQuestion(document.querySelector('#host'), {id:'x',title:'X',question:{position:'',impact:''},refs:[{url:'/old.md#details',label:'Old'},{url:'/new.md',label:'New'}]}, {}, 'en', {comments:[],onComments: next => window.comments=next});
        }''')
        self.page.locator('.qm-document').wait_for()
        self.assertEqual(self.page.locator('.qm-chapters option').count(),3)
        self.page.locator('.qm-chapters').select_option(index=2)
        self.page.get_by_role('button',name='Compare side by side').click()
        self.page.wait_for_function("document.querySelectorAll('.qm-document').length === 2 && document.querySelectorAll('.qm-changed').length >= 2")
        self.page.locator('.qm-pane').first.locator('[data-block="3"]').click()
        self.page.locator('.qm-pane').first.get_by_role('button',name='Comment on paragraph').click()
        self.page.locator('.qm-pane').first.locator('textarea').last.fill('Please revise')
        self.page.locator('.qm-pane').first.get_by_role('button',name='Save comment').last.click()
        if os.environ.get('GAMECADEN_SCREENSHOT'): self.page.screenshot(path=os.environ['GAMECADEN_SCREENSHOT'])
        comments=self.page.evaluate('window.comments')
        self.assertEqual(comments[0], {'ref':0,'block':3,'quote':'Old text.','note':'Please revise','sha256':hashlib.sha256((self.root/'old.md').read_bytes()).hexdigest()})
        self.page.get_by_role('button',name='Remove').click()
        self.assertEqual(self.page.evaluate('window.comments'),[])
        self.page.evaluate('window.release()')



    def test_large_video_preview_seeks_and_switch_clears_media(self):
        self.silent_video()
        (self.root/'note.md').write_text('# Next',encoding='utf-8')
        self.page.goto(self.origin)
        self.page.evaluate('''async () => { const {renderQuestion} = await import('/question-materials.mjs'); document.body.innerHTML='<main id="host"></main>'; window.release=renderQuestion(document.querySelector('#host'), {id:'x',question:{position:'',impact:''},refs:[{url:'/large.webm'},{url:'/note.md'}]}, {}, 'en'); }''')
        self.page.locator('video').wait_for()
        self.assertIn('not been verified', self.page.locator('.qm-warning').inner_text())
        self.page.wait_for_function("document.querySelector('video').readyState >= 1")
        self.page.locator('video').evaluate('v => { v.currentTime = 2; }')
        self.page.wait_for_function("document.querySelector('video').currentTime >= 1.9")
        self.page.locator('.qm-pane > select').select_option(index=1)
        self.page.locator('.qm-document').wait_for()
        self.assertEqual(self.page.locator('video').count(),0)
        self.page.evaluate('window.release()')

    def test_simple_single_stream_has_a_visible_verification_action(self):
        from playwright.sync_api import expect
        from test_review_browser import ReviewBrowserFixture as ManifestFixture
        self.silent_video()
        ManifestFixture.manifest(self, {'kind': 'video', 'url': 'large.webm', 'stream': True,
            'sha256': hashlib.sha256((self.root / 'large.webm').read_bytes()).hexdigest()})
        page = self.page
        page.set_default_timeout(8000)
        page.goto(self.origin)
        page.locator('[data-level=simple]').click()
        checks = page.locator('[data-quick=checks]')
        expect(checks).to_have_text('Verify full file')
        expect(page.locator('[data-decision=accept]')).to_be_disabled()
        checks.click()
        expect(page.locator('[data-decision=accept]')).to_be_enabled()
        expect(checks).to_be_hidden()

    def test_professional_stream_seeks_and_releases(self):
        self.silent_video()
        self.page.goto(self.origin)
        self.page.evaluate('''async () => { const {createVideoView}=await import('/video-view.mjs'); document.documentElement.lang='en'; document.body.innerHTML='<main id="host"></main>'; window.view=createVideoView(document.querySelector('#host'), {}); await window.view.show({url:'/large.webm',stream:true}); }''')
        self.page.wait_for_function("document.querySelector('video').readyState >= 1")
        self.assertIn('not been checked',self.page.locator('[data-stream-status]').inner_text())
        self.page.evaluate("window.view.showVerification({state:'bound'})")
        self.assertIn('verified at the last check', self.page.locator('[data-stream-status]').inner_text())
        self.page.evaluate("window.view.showVerification({state:'failed'})")
        self.assertIn('verification failed', self.page.locator('[data-stream-status]').inner_text())
        self.page.locator('video').evaluate('v => { v.currentTime = 2; }')
        self.page.wait_for_function("document.querySelector('video').currentTime >= 1.9")
        self.page.evaluate('window.view.stop()')
        self.assertIsNone(self.page.locator('video').get_attribute('src'))

    def test_html_anchor_safety_and_version_mismatch_comment(self):
        (self.root/'doc.html').write_text('<h1 id="part">Part</h1><p>Safe text</p><script>window.bad=1</script><video><source src="danger.mp4"></video>', encoding='utf-8')
        self.page.goto(self.origin)
        self.page.evaluate('''async () => { const {renderQuestion}=await import('/question-materials.mjs'); document.body.innerHTML='<main></main>'; window.comments=[{ref:0,block:1,quote:'Old text',note:'Earlier note',sha256:'a'.repeat(64)}]; window.release=renderQuestion(document.querySelector('main'),{id:'x',question:{position:'',impact:''},refs:[{url:'/doc.html#part'}]}, {},'en',{comments:window.comments,onComments:c=>window.comments=c}); }''')
        self.page.locator('.qm-document').wait_for()
        self.assertEqual(self.page.evaluate('window.bad'),None)
        self.assertEqual(self.page.locator('.qm-document video,.qm-document script').count(),0)
        self.assertIn('Embedded video',self.page.locator('.qm-document').inner_text())
        self.assertEqual(self.page.get_by_text('Showing the full document; the requested section is not selected.').count(),0)
        self.assertIn('Earlier note',self.page.locator('.qm-output').inner_text())
        self.page.get_by_role('button',name='Remove').click()
        self.assertEqual(self.page.evaluate('window.comments'),[])
        self.page.evaluate('window.release()')

    def test_comment_identity_duplicate_panes_and_table_layout(self):
        (self.root/'doc.html').write_text('<table><tr><th>Head</th><td>Cell</td></tr></table><p>Next</p>',encoding='utf-8')
        self.page.goto(self.origin)
        self.page.evaluate('''async () => {const {renderQuestion}=await import('/question-materials.mjs'); document.body.innerHTML='<main></main>'; window.comments=[]; window.release=renderQuestion(document.querySelector('main'),{id:'x',question:{position:'',impact:''},refs:[{url:'/doc.html'},{url:'/doc.html'}]}, {},'en',{comments:window.comments,onComments:c=>window.comments=c}); }''')
        self.page.locator('.qm-document').wait_for()
        self.page.get_by_role('button',name='Compare side by side').click()
        self.page.wait_for_function("document.querySelectorAll('.qm-document').length===2")
        pane=self.page.locator('.qm-pane').first
        def add(block,note):
            pane.locator(f'[data-block="{block}"]').click(); pane.get_by_role('button',name='Comment on paragraph').click(); pane.locator('textarea').fill(note); pane.get_by_role('button',name='Save comment').click()
        add(0,'First'); add(1,'Second'); add(2,'Third')
        pane.locator('[data-block="0"]').click(); pane.get_by_role('button',name='Remove').click()
        pane.locator('[data-block="2"]').click(); pane.get_by_role('button',name='Remove').click()
        self.assertEqual([x['note'] for x in self.page.evaluate('window.comments')],['Second'])
        pane.locator('[data-block="1"]').click()
        self.assertEqual(self.page.locator('tr > :not(th):not(td)').count(),0)
        self.assertEqual(pane.locator('td .qm-comment').count(),1)
        # Same original reference shown in both panes must reflect deletion immediately.
        self.page.locator('.qm-pane').nth(1).locator('select').first.select_option('0')
        self.page.wait_for_function("document.querySelectorAll('.qm-pane')[1].querySelector('[data-block=\"1\"]')?.classList.contains('qm-has-comment')")
        other=self.page.locator('.qm-pane').nth(1); other.locator('[data-block="1"]').click(); other.get_by_role('button',name='Remove').click()
        self.assertEqual(self.page.evaluate('window.comments'),[])
        self.assertEqual(pane.locator('.qm-saved-comment').count(),0)
        self.page.evaluate('window.release()')

    def test_long_document_lazy_controls_and_reordered_plain_text(self):
        (self.root/'long.md').write_text('\n'.join('Paragraph %d' % i for i in range(5000)),encoding='utf-8')
        (self.root/'a.txt').write_text('A\n\nB\n\nB\n\nC',encoding='utf-8')
        (self.root/'b.txt').write_text('B\n\nA\n\nC',encoding='utf-8')
        self.page.goto(self.origin)
        self.page.evaluate('''async () => {const {renderQuestion}=await import('/question-materials.mjs'); document.body.innerHTML='<main></main>'; window.release=renderQuestion(document.querySelector('main'),{id:'x',question:{position:'',impact:''},refs:[{url:'/long.md'},{url:'/a.txt'},{url:'/b.txt'}]}, {},'en'); }''')
        self.page.wait_for_function("document.querySelectorAll('[data-block]').length === 5000")
        self.assertEqual(self.page.locator('.qm-comment,textarea').count(),0)
        self.page.locator('.qm-pane > select').first.select_option('1')
        self.page.wait_for_function("document.querySelectorAll('[data-block]').length === 4")
        self.page.get_by_role('button',name='Compare side by side').click()
        self.page.locator('.qm-pane').nth(1).locator('select').first.select_option('2')
        self.page.wait_for_function("document.querySelectorAll('.qm-pane')[1].querySelectorAll('[data-block]').length === 3")
        self.assertGreaterEqual(self.page.locator('.qm-changed').count(),2)
        requests=[]
        self.page.route('**/long.md', lambda route: requests.append(route))
        self.page.locator('.qm-pane').nth(1).locator('select').first.select_option('0')
        self.page.wait_for_function("document.querySelectorAll('.qm-changed').length === 0")
        self.page.wait_for_function("document.querySelectorAll('.qm-pane')[1].querySelector('.qm-status') !== null")
        for _ in range(100):
            if requests:
                break
            self.page.wait_for_timeout(20)
        self.assertTrue(requests)
        requests[0].fulfill(body=(self.root/'long.md').read_bytes(), content_type='text/markdown')
        self.page.unroute('**/long.md')
        self.page.wait_for_function("document.querySelectorAll('.qm-pane')[1].querySelectorAll('[data-block]').length === 5000")
        self.page.get_by_role('button',name='Close comparison').click()
        self.assertEqual(self.page.locator('.qm-changed').count(),0)
        self.page.evaluate('window.release()')

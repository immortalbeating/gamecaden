import importlib.util, json, socket, tempfile, threading, time, unittest, urllib.error, urllib.request
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'

class RangeTests(unittest.TestCase):
    def test_authorized_video_ranges_and_ordinary_get(self):
        spec = importlib.util.spec_from_file_location('range_entry', SCRIPT)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(); entry = root / 'entry'; entry.mkdir()
            data = bytes(range(256)) * 32769
            (root / 'video.mp4').write_bytes(data)
            (root / 'private.mp4').write_bytes(b'private')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            (entry / module.CONFIG).write_text(json.dumps({'root': str(root), 'entry': str(entry), 'port': port, 'identity': 'test', 'idleSeconds': 2, 'kitFiles': []}))
            (entry / module.MANIFEST).write_text(json.dumps({'schema':'gamecaden.review-manifest.v1','review':{'id':'sample'},'items':[{'id':'item','candidates':[{'id':'v1','media':{'kind':'video','url':'../video.mp4'}}]}]}))
            threading.Thread(target=module.serve, args=(entry,), daemon=True).start()
            base=f'http://127.0.0.1:{port}'
            def get(path, range_header=None):
                request=urllib.request.Request(base+path, headers={'Range':range_header} if range_header else {})
                for _ in range(50):
                    try:
                        try:
                            with urllib.request.urlopen(request, timeout=2) as response: return response.status, dict(response.headers), response.read()
                        except urllib.error.HTTPError as error:
                            with error: return error.code, dict(error.headers), error.read()
                    except urllib.error.URLError: time.sleep(.02)
                self.fail('server did not start')
            status, headers, body=get('/video.mp4', 'bytes=5-19')
            self.assertEqual((status,body),(206,data[5:20])); self.assertEqual(headers['Content-Range'],f'bytes 5-19/{len(data)}')
            self.assertEqual(get('/video.mp4','bytes=-9')[2],data[-9:])
            self.assertEqual(get('/video.mp4','bytes=20-')[2],data[20:])
            for value in ('bytes=999999999-', 'bytes=3-1', 'bytes=-0', 'bytes=0-1,3-4', 'invalid'):
                status,headers,body=get('/video.mp4',value); self.assertEqual(status,416); self.assertEqual(headers['Content-Range'], f'bytes */{len(data)}')
            self.assertEqual(get('/video.mp4')[2],data)
            self.assertEqual(get('/private.mp4','bytes=0-1')[0],404)

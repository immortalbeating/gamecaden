import hashlib
import json
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import urllib.parse

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'

class ReviewEntryTest(unittest.TestCase):
    def run_cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
        return p

    def test_service_and_feedback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'a.png').write_bytes(b'first')
            (root / 'secret.txt').write_text('private')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            sha = hashlib.sha256(b'first').hexdigest()
            (root / 'ledger.json').write_bytes(b'ledger-v1')
            source = {'path': 'ledger.json', 'version': 'v1', 'sha256': hashlib.sha256(b'ledger-v1').hexdigest()}
            candidate = {'id': 'one', 'sha256': sha, 'source': source, 'media': {'kind': 'image', 'url': 'a.png?v=one#preview'}}
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'example'}, 'items': [{'id': 'hero', 'candidates': [candidate]}]}
            manifest_file = root / 'manifest.json'
            manifest_file.write_text(json.dumps(manifest))
            entry = root / 'deliveries/entries/review'
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--port', port, '--idle-seconds', 3, '--platform', 'posix')
            self.assertTrue((entry / 'open-review.command').exists())
            self.assertFalse((entry / 'open-review.cmd').exists())
            prepared = json.loads((entry / 'review-manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(prepared['items'][0]['candidates'][0]['media']['url'], '../../../a.png?v=one#preview')
            first = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)
            second = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)
            self.assertFalse(first['reused']); self.assertTrue(second['reused'])
            package = root / 'package'
            (package / 'scripts').mkdir(parents=True)
            shutil.copy2(SCRIPT, package / 'scripts/review_entry.py')
            shutil.copytree(SCRIPT.parent.parent / 'panels/review-kit', package / 'panels/review-kit')
            (package / 'panels/review-kit/new-kit-file.txt').write_text('updated kit')
            command = [sys.executable, str(package / 'scripts/review_entry.py'), 'prepare', '--root', str(root), '--manifest', str(manifest_file), '--port', str(port), '--idle-seconds', '3', '--platform', 'posix']
            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertTrue(json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)['reused'])
            base = f'http://127.0.0.1:{port}'
            self.assertEqual(urllib.request.urlopen(base + '/a.png').read(), b'first')
            self.assertEqual(urllib.request.urlopen(base + '/a.png?v=one').read(), b'first')
            for path in ('/secret.txt', '/deliveries/entries/review/review-entry.json', '/deliveries/entries/review/review_entry.py'):
                with self.assertRaises(urllib.error.HTTPError) as error: urllib.request.urlopen(base + path)
                error.exception.close()
            (root / 'b.png').write_bytes(b'second')
            candidate = prepared['items'][0]['candidates'][0]
            candidate['media']['poster'] = '../../../b.png'
            (entry / 'review-manifest.json').write_text(json.dumps(prepared))
            self.assertEqual(urllib.request.urlopen(base + '/b.png').read(), b'second')
            candidate['media'].pop('poster')
            (entry / 'review-manifest.json').write_text(json.dumps(prepared))
            baseline = hashlib.sha256((entry / 'review-manifest.json').read_bytes()).hexdigest()
            identity = 'review:' + 'a' * 64
            feedback = {'schema':'gamecaden.review-feedback.v1', 'writtenBack': False, 'manifestSha256':baseline, 'entries':[{'itemId':'hero', 'candidateId':'one', 'source':source, 'digest':identity, 'reviewDigest':identity, 'decisionManifestSha256':baseline, 'stale':False, 'decision':'accept', 'verification':{'state':'bound', 'files':[{'url':base + '/a.png', 'role':'image', 'actualSha256':sha, 'expectedSha256':sha}]}}]}
            f = root / 'feedback.json'; f.write_text(json.dumps(feedback))
            result = json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f).stdout)
            self.assertEqual(len(result['eligible']), 1)
            (root / 'ledger.json').write_bytes(b'changed ledger')
            changed_source = self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False)
            self.assertIn('original source version hash changed', changed_source.stdout)
            (root / 'ledger.json').write_bytes(b'ledger-v1')
            (root / 'a.png').write_bytes(b'changed')
            failed = self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False)
            self.assertEqual(failed.returncode, 1)
            self.assertTrue(json.loads(failed.stdout)['problems'])
            feedback['entries'][0]['verification']['state'] = 'pending'
            f.write_text(json.dumps(feedback))
            self.assertEqual(self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False).returncode, 1)

    def test_public_sample_adapter_prepare_and_refresh(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'sample'
            shutil.copytree(SCRIPT.parent.parent / 'examples/v1/review-entry', root)
            subprocess.run([sys.executable, str(root / 'adapter.py')], check=True)
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            self.run_cli('prepare', '--root', root, '--manifest', root / 'manifest.json', '--port', port, '--idle-seconds', 2)
            entry = root / 'deliveries/entries/review'
            opened = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)
            with urllib.request.urlopen(opened['url']) as response:
                self.assertEqual(response.status, 200)
            manifest = json.loads((entry / 'review-manifest.json').read_text(encoding='utf-8'))
            media = manifest['items'][0]['candidates'][0]['media']['url']
            with urllib.request.urlopen(urllib.parse.urljoin(opened['url'], media)) as response:
                self.assertEqual(response.read(), (root / 'media/sample.png').read_bytes())
            subprocess.run([sys.executable, str(root / 'adapter.py'), '--out', str(entry / 'review-manifest.json')], check=True)
            refreshed = json.loads((entry / 'review-manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(refreshed['items'][0]['candidates'][0]['media']['url'], '../../../media/sample.png')

    def test_windows_launcher_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); f = root / 'm.json'
            f.write_text(json.dumps({'schema':'gamecaden.review-manifest.v1','review':{'id':'example'},'items':[]}))
            self.run_cli('prepare', '--root', root, '--manifest', f, '--platform', 'windows')
            entry = root / 'deliveries/entries/review'
            self.assertTrue((entry / 'open-review.cmd').exists())
            self.assertFalse((entry / 'open-review.command').exists())

if __name__ == '__main__': unittest.main()

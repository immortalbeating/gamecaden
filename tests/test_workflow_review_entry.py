import hashlib
import importlib.util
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

    def test_prepare_preserves_and_validates_declared_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_file = root / 'manifest.json'
            value = {'schema': 'gamecaden.review-manifest.v1',
                     'review': {'id': 'example', 'entry': {'item': 'current', 'candidate': 'new'}},
                     'items': [{'id': name, 'candidates': [{'id': candidate, 'media': {'kind': 'data', 'fields': {}}}
                                                          for candidate in candidates]}
                               for name, candidates in [('archive', ['old']), ('current', ['old', 'new'])]]}
            manifest_file.write_text(json.dumps(value))
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix')
            prepared = json.loads((root / 'deliveries/entries/review/review-manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(prepared['review']['entry'], {'item': 'current', 'candidate': 'new'})
            value['items'][1]['refs'] = [{'label': 'Open', 'url': 'https://example.org/game', 'primary': True}]
            manifest_file.write_text(json.dumps(value))
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix')
            prepared = json.loads((root / 'deliveries/entries/review/review-manifest.json').read_text(encoding='utf-8'))
            self.assertTrue(prepared['items'][1]['refs'][0]['primary'])
            for refs in ([{'url': 'javascript:alert(1)', 'primary': True}], [{'url': 'https://', 'primary': True}], [{'url': '/a', 'primary': 'yes'}], [{'url': '/a', 'primary': True}, {'url': '/b', 'primary': True}]):
                value['items'][1]['refs'] = refs
                manifest_file.write_text(json.dumps(value))
                self.assertNotEqual(self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix', ok=False).returncode, 0)
            value['items'][1].pop('refs')
            for entry in ({'item': 'missing'}, {'item': 'current', 'candidate': 'missing'}, None):
                value['review']['entry'] = entry
                manifest_file.write_text(json.dumps(value))
                result = self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix', ok=False)
                self.assertNotEqual(result.returncode, 0)

    def test_direct_open_reuses_only_bound_overview_current(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_file = root / 'manifest.json'
            value = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'example'},
                     'items': [{'id': 'archive', 'candidates': [{'id': 'old', 'media': {'kind': 'data'}}]},
                               {'id': 'current', 'candidates': [{'id': 'new', 'media': {'kind': 'data'}}]}]}
            manifest_file.write_text(json.dumps(value))
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix', '--port', port, '--idle-seconds', 2)
            entry = root / 'deliveries/entries/review'
            overview = entry.parent / 'overview'
            overview.mkdir()
            sha = hashlib.sha256((entry / 'review-manifest.json').read_bytes()).hexdigest()
            row = {'id': 'current', 'title': 'Current', 'current': True, 'entry': 'deliveries/entries/review', 'manifest_sha256': sha, 'item': 'current', 'candidate': 'new'}
            targets = root / 'targets.json'
            targets.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': [row]}))
            config = {'schema': 'gamecaden.overview-entry.v1', 'root': str(root), 'entry': 'deliveries/entries/overview', 'targets': 'targets.json', 'targets_revision': 'sha256:' + hashlib.sha256(targets.read_bytes()).hexdigest()}
            (overview / 'overview-entry.json').write_text(json.dumps(config))
            url = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)['url']
            self.assertIn('manifestSha256=' + sha, url)
            self.assertIn('#item=current&candidate=new', url)
            targets.write_text(targets.read_text() + ' ')
            url = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)['url']
            self.assertNotIn('#item=', url)
            # A bound but oversized declaration is ignored before JSON parsing.
            targets.write_bytes(b' ' * (8 * 1024 * 1024 + 1))
            config['targets_revision'] = 'sha256:' + hashlib.sha256(targets.read_bytes()).hexdigest()
            (overview / 'overview-entry.json').write_text(json.dumps(config))
            url = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)['url']
            self.assertNotIn('#item=', url)

    def test_bounded_project_read_rejects_linked_and_oversized_files(self):
        spec = importlib.util.spec_from_file_location('review_entry_bounds', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / 'source.json'
            source.write_bytes(b'12345')
            self.assertEqual(module.bounded_project_file(root, source, 5), b'12345')
            with self.assertRaises(ValueError):
                module.bounded_project_file(root, source, 4)
            link = root / 'link.json'
            try:
                link.symlink_to(source)
            except OSError:
                return  # Windows may disallow creating symlinks for this account.
            with self.assertRaises(ValueError):
                module.bounded_project_file(root, link, 5)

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
            self.assertEqual(urllib.request.urlopen(base + '/favicon.ico').status, 204)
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

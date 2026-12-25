import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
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

    def test_media_bindings_keep_both_conflicting_checks_and_poster_hash(self):
        spec = importlib.util.spec_from_file_location('kit_bindings', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        media = {'url': 'hero.png', 'sha256': 'a' * 64, 'poster': 'cover.png', 'posterSha256': 'b' * 64,
                 'layers': [{'url': 'bg.png', 'sha256': 'c' * 64}], 'source': {'url': 'ignored'}}
        self.assertCountEqual(list(module.media_bindings(media, 'd' * 64)), [
            ('hero.png', 'a' * 64), ('hero.png', 'd' * 64), ('cover.png', 'b' * 64), ('bg.png', 'c' * 64)])

    def test_reference_rejected_and_diagnostics_report_evidence_drift(self):
        spec = importlib.util.spec_from_file_location('review_entry_diagnostic', SCRIPT)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(); entry = root / 'entry'; entry.mkdir()
            source = root / 'source.bin'; source.write_bytes(b'source')
            media = entry / 'media.bin'; media.write_bytes(b'media')
            sha = lambda b: hashlib.sha256(b).hexdigest()
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'test', 'baseline': {'refs': [{'path': 'source.bin', 'sha256': sha(b'old')}]}}, 'items': [
                {'id': 'ref', 'reviewPolicy': 'reference', 'candidates': [{'id': 'one', 'source': {'path': 'source.bin', 'sha256': sha(b'source')}, 'sha256': sha(b'media'), 'media': {'kind': 'image', 'url': 'media.bin'}}]},
                {'id': 'bad', 'candidates': [{'id': 'one', 'source': {'path': '../outside', 'sha256': 'bad'}, 'media': {'kind': 'image', 'url': 'missing.bin'}}]}]}
            raw = json.dumps(manifest).encode(); (entry / module.MANIFEST).write_bytes(raw)
            (entry / module.CONFIG).write_text(json.dumps({'root': str(root), 'port': 1234, 'roundFeedback': {'manifestSha256': sha(b'old')}}))
            result = module.diagnose(entry)
            self.assertEqual(result['baseline']['status'], 'changed')
            self.assertEqual(result['baselineRefs'][0]['status'], 'changed')
            self.assertEqual(result['items'][0]['policy'], 'reference')
            self.assertEqual(result['counts']['referenceItems'], 1)
            self.assertEqual(result['counts']['sourceIssues'], 1)
            self.assertEqual(result['counts']['baselineRefIssues'], 1)
            self.assertEqual(result['items'][0]['candidates'][0]['source']['status'], 'match')
            self.assertEqual(result['items'][0]['candidates'][0]['media'][0]['status'], 'match')
            self.assertEqual(result['items'][1]['candidates'][0]['source']['status'], 'outside-project')
            out = module.validate_feedback(entry, {'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False, 'manifestSha256': sha(raw), 'entries': [{'itemId': 'ref', 'decision': 'accept'}]})
            self.assertEqual(out['eligible'], [])
            self.assertEqual(out['problems'][0]['problems'], ['reference item is read-only'])
            self.assertEqual(json.loads(self.run_cli('diagnose', '--entry', entry).stdout)['items'][0]['policy'], 'reference')

    def test_comparison_version_is_read_only_even_in_mixed_item(self):
        spec = importlib.util.spec_from_file_location('review_reference_version', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            entry = root / 'kit'
            entry.mkdir()
            (entry / module.CONFIG).write_text(json.dumps({'root': str(root), 'port': 1234}))
            old = {'id': 'history', 'reviewPolicy': 'reference', 'media': {'kind': 'data'}}
            new = {'id': 'proposal', 'media': {'kind': 'data'}}
            item = {'id': 'icon', 'candidates': [old, new]}
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'sample'}, 'items': [item]}
            raw = json.dumps(manifest).encode()
            (entry / module.MANIFEST).write_bytes(raw)
            feedback = {'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False,
                        'manifestSha256': hashlib.sha256(raw).hexdigest(), 'entries': [
                            {'itemId': 'icon', 'candidateId': 'history', 'decision': 'accept'}]}
            result = module.validate_feedback(entry, feedback)
            self.assertEqual(result['eligible'], [])
            self.assertEqual(result['problems'][0]['problems'], ['comparison candidate is read-only'])
            self.assertEqual(module.diagnose(entry)['counts']['reviewCandidates'], 1)
            for policy in ['reference', 'typo', None]:
                new['reviewPolicy'] = policy
                with self.subTest(policy=policy), self.assertRaises(ValueError):
                    module.validate_manifest(manifest)

    def test_service_cache_tracks_content_config_and_concurrent_requests(self):
        spec = importlib.util.spec_from_file_location('review_entry_cache', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            entry = root / 'entry'; entry.mkdir()
            (root / 'a.png').write_bytes(b'a'); (root / 'b.png').write_bytes(b'b')
            (entry / 'kit.js').write_bytes(b'kit')
            (entry / 'app.mjs').write_bytes(b'export {};')
            for filename in ('review.md', 'notes.MARKDOWN', 'details.txt'):
                (entry / filename).write_text('审阅说明 · 检查第 2 轮', encoding='utf-8')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            config = {'root': str(root), 'entry': str(entry), 'port': port, 'identity': 'test', 'idleSeconds': 2,
                      'kitFiles': ['kit.js', 'app.mjs', 'review.md', 'notes.MARKDOWN', 'details.txt']}
            config_path = entry / module.CONFIG
            config_path.write_text(json.dumps(config))
            manifest_path = entry / module.MANIFEST
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'test'}, 'items': [
                {'id': str(i), 'candidates': [{'id': 'one', 'media': {'kind': 'image', 'url': '../a.png'}}]} for i in range(100)]}
            manifest_path.write_text(json.dumps(manifest))
            calls = [0]
            original = module.url_path
            def count(*args, **kwargs):
                calls[0] += 1
                return original(*args, **kwargs)
            module.url_path = count
            thread = threading.Thread(target=module.serve, args=(entry,), daemon=True); thread.start()
            base = f'http://127.0.0.1:{port}'
            def get(path):
                try:
                    with urllib.request.urlopen(base + path, timeout=5) as response:
                        return response.status, response.read()
                except urllib.error.HTTPError as error:
                    error.close()
                    return error.code, b''
            for _ in range(100):
                try:
                    self.assertEqual(get('/a.png'), (200, b'a'))
                    break
                except OSError:
                    time.sleep(.02)
            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(list(pool.map(get, ['/a.png'] * 16)), [(200, b'a')] * 16)
            self.assertLess(calls[0], 30)
            self.assertEqual(get('/entry/kit.js'), (200, b'kit'))
            before = manifest_path.stat()
            raw = manifest_path.read_bytes()
            manifest_path.write_bytes(raw.replace(b'../a.png', b'../b.png'))
            os.utime(manifest_path, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertEqual(get('/b.png'), (200, b'b'))
            self.assertEqual(get('/a.png')[0], 404)
            manifest_path.write_bytes(b'invalid')
            self.assertEqual(get('/b.png')[0], 404)
            manifest_path.write_bytes(raw)
            self.assertEqual(get('/a.png'), (200, b'a'))
            with patch.object(module.mimetypes, 'guess_type', return_value=('text/plain', None)):
                for name in ('review.md', 'notes.MARKDOWN', 'details.txt'):
                    with self.subTest(name=name), urllib.request.urlopen(base + '/entry/' + name, timeout=5) as response:
                        self.assertEqual(response.headers.get_content_type(), 'text/plain')
                        self.assertEqual(response.headers.get_content_charset(), 'utf-8')
                        self.assertEqual(response.read().decode('utf-8'), '审阅说明 · 检查第 2 轮')
                for name in ('app.mjs', 'kit.js'):
                    with self.subTest(name=name), urllib.request.urlopen(base + '/entry/' + name, timeout=5) as response:
                        self.assertEqual(response.headers.get_content_type(), 'text/javascript')
                        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
            config['kitFiles'] = []
            config_path.write_text(json.dumps(config))
            self.assertEqual(get('/entry/kit.js')[0], 404)
            thread.join(timeout=4)
            self.assertFalse(thread.is_alive())

    def test_cache_rechecks_symlink_targets(self):
        spec = importlib.util.spec_from_file_location('review_entry_symlink_cache', SCRIPT)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(); entry = root / 'entry'; entry.mkdir()
            a = root / 'a.png'; a.write_bytes(b'a')
            b = root / 'b.png'; b.write_bytes(b'b')
            link = entry / 'image.png'
            try:
                link.symlink_to(a)
            except OSError:
                self.skipTest('symlink creation unavailable')
            (entry / module.MANIFEST).write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'test'}, 'items': [
                {'id': 'one', 'candidates': [{'id': 'one', 'media': {'kind': 'image', 'url': 'image.png'}}]}]}))
            cache = module.AllowedCache(root, entry)
            self.assertTrue(cache.contains(a, {}))
            link.unlink(); link.symlink_to(b)
            self.assertFalse(cache.contains(a, {}))
            self.assertTrue(cache.contains(b, {}))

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
            config = root / 'deliveries/entries/review/review-entry.json'
            original = json.loads(config.read_bytes())
            self.assertEqual(original.pop('defaultView'), 'simple')
            config.write_text(json.dumps(original), encoding='utf-8')
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix')
            self.assertEqual(json.loads(config.read_bytes())['defaultView'], 'full')
            self.run_cli('prepare', '--root', root, '--manifest', manifest_file, '--platform', 'posix', '--view', 'simple')
            self.assertEqual(json.loads(config.read_bytes())['defaultView'], 'simple')
            self.assertEqual(json.loads((config.parent / 'review-manifest.json').read_bytes()), prepared)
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

    def test_registered_rounds_require_the_current_declaration_and_both_manifests(self):
        spec = importlib.util.spec_from_file_location('round_navigation', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            overview = root / 'local/entries/overview'
            overview.mkdir(parents=True)
            source = root / 'source.json'
            rows = []
            for number in ('r1', 'r2'):
                entry = root / 'local/entries/example' / number
                source.write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1',
                    'review': {'id': 'example', 'round': number}, 'items': [
                        {'id': 'focus', 'candidates': [{'id': 'chosen', 'media': {'kind': 'data'}}]}]}),
                    encoding='utf-8')
                self.run_cli('prepare', '--root', root, '--entry', entry, '--manifest', source)
                rows.append({'id': number, 'title': number, 'entry': entry.relative_to(root).as_posix(),
                             'manifest_sha256': module.digest((entry / module.MANIFEST).read_bytes())})
            current = root / rows[0]['entry']
            other = root / rows[1]['entry']
            sha = rows[0]['manifest_sha256']
            targets = root / 'scope.json'

            def register():
                targets.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': rows}))
                cfg = {'schema': 'gamecaden.overview-entry.v1', 'root': str(root),
                       'entry': 'local/entries/overview', 'targets': targets.name,
                       'targets_revision': 'sha256:' + module.digest(targets.read_bytes())}
                (overview / 'overview-entry.json').write_text(json.dumps(cfg))

            register()
            view = module.registered_rounds(root, current, sha)[0]
            self.assertEqual(view['selected'], 'r1')
            self.assertEqual([v['id'] for v in view['rounds']], ['r1', 'r2'])
            request = {'revision': view['revision'], 'manifestSha256': sha, 'id': 'r2'}
            with patch.object(module, 'ensure_entry', return_value={'url': 'http://127.0.0.1:40111/'}) as start:
                response = module.open_registered_round(root, current, request)
                self.assertTrue(response['url'].endswith('?manifestSha256=' + rows[1]['manifest_sha256']))
                self.assertEqual(start.call_args.args, (other,))
                self.assertEqual(start.call_args.kwargs['python'], sys.executable)
                start.reset_mock()
                rows.extend([{**rows[0], 'id': 'detail', 'item': 'focus'},
                             {**rows[1], 'id': 'latest', 'current': True, 'item': 'focus', 'candidate': 'chosen'}])
                register()
                grouped = module.registered_rounds(root, current, sha)[0]
                self.assertEqual([v['id'] for v in grouped['rounds']], ['r1', 'latest'])
                exact = {**request, 'revision': grouped['revision'], 'id': 'latest'}
                self.assertTrue(module.open_registered_round(root, current, exact)['url'].endswith('#item=focus&candidate=chosen'))
                start.reset_mock()
                del rows[2:]
                register()
                for change in ({'revision': 'old'}, {'manifestSha256': 'other'}, {'id': 'absent'},
                               {'id': 'r1'}, {'entry': rows[1]['entry']}):
                    with self.assertRaises((ValueError, KeyError)):
                        module.open_registered_round(root, current, {**request, **change})
                with (other / module.MANIFEST).open('ab') as stream:
                    stream.write(b' ')
                with self.assertRaisesRegex(ValueError, 'target manifest'):
                    module.open_registered_round(root, current, request)
                targets.write_bytes(targets.read_bytes() + b' ')
                with self.assertRaisesRegex(ValueError, 'registration changed'):
                    module.open_registered_round(root, current, request)
                rows[1]['entry'] = '../unregistered'
                register()
                with self.assertRaises(ValueError):
                    module.registered_rounds(root, current, sha)
                start.assert_not_called()

    def test_round_navigation_checks_report_identity_without_requiring_a_live_source_manifest(self):
        spec = importlib.util.spec_from_file_location('round_reports', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            path = 'deliveries/reviews/example/r1/review.md'
            report = root / path
            report.parent.mkdir(parents=True)
            row = {'report': path}
            with self.assertRaises(OSError):
                module.check_registered_report(root, {}, {}, row, None)
            report.write_bytes(b'Original report')
            sha = module.digest(report.read_bytes())
            claim = {'scope': 'example', 'round': 'r1', 'path': path, 'sha256': sha}
            binding = {'report': path, 'reportSha256': sha, 'manifestSource': 'retired.json'}
            module.check_registered_report(root, {}, {'reports': [claim]}, row, binding)
            for other in ({'path': 'changed.md'}, {'sha256': '0' * 64}, {'round': 'r2'}):
                with self.assertRaises(ValueError):
                    module.check_registered_report(root, {}, {'reports': [{**claim, **other}]}, row, None)
            report.write_bytes(b'Changed')
            with self.assertRaises(ValueError):
                module.check_registered_report(root, {}, {}, row, binding)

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
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'example'}, 'items': [{'id': 'hero', 'candidates': [candidate]}, {'id': 'other', 'candidates': [candidate]}]}
            manifest_file = root / 'manifest.json'
            manifest_file.write_text(json.dumps(manifest))
            entry = root / 'deliveries/entries/review'
            # Exercise hot reload inside the same standalone installation.
            # Switching from a versioned package to an unversioned one is a restart.
            package = root / 'package'
            (package / 'scripts').mkdir(parents=True)
            shutil.copy2(SCRIPT, package / 'scripts/review_entry.py')
            shutil.copytree(SCRIPT.parent.parent / 'panels/review-kit', package / 'panels/review-kit')
            command = [sys.executable, str(package / 'scripts/review_entry.py'), 'prepare', '--root', str(root), '--manifest', str(manifest_file), '--port', str(port), '--idle-seconds', '3', '--platform', 'posix']
            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertTrue((entry / 'open-review.command').exists())
            self.assertFalse((entry / 'open-review.cmd').exists())
            prepared = json.loads((entry / 'review-manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(prepared['items'][0]['candidates'][0]['media']['url'], '../../../a.png?v=one#preview')
            first = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)
            second = json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)
            self.assertFalse(first['reused']); self.assertTrue(second['reused'])
            (package / 'panels/review-kit/new-kit-file.txt').write_text('updated kit')
            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertTrue(json.loads(self.run_cli('open', '--entry', entry, '--no-browser').stdout)['reused'])
            base = f'http://127.0.0.1:{port}'
            self.assertEqual(urllib.request.urlopen(base + '/deliveries/entries/review/new-kit-file.txt').read(), b'updated kit')
            config = entry / 'review-entry.json'
            active = config.read_bytes()
            try:
                config.write_text(json.dumps({**json.loads(active), 'toolkit': {'version': '1.0.0', 'digest': '1' * 64}}))
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(base + '/__review_health__')
                self.assertEqual(error.exception.code, 404)
                error.exception.close()
            finally:
                config.write_bytes(active)
            self.assertEqual(urllib.request.urlopen(base + '/favicon.ico').status, 204)
            with urllib.request.urlopen(base + '/deliveries/entries/review/review-manifest.json') as response:
                self.assertEqual(response.headers.get('X-Gamecaden-View'), 'simple')
                self.assertRegex(response.headers.get('X-Gamecaden-Project'), r'^[a-f0-9]{64}$')
                self.assertEqual(response.read(), (entry/'review-manifest.json').read_bytes())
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
            accepted = feedback['entries'][0]
            observation = dict(accepted, itemId='other', decision=None, note='A useful observation')
            feedback['entries'].append(observation)
            f.write_text(json.dumps(feedback))
            result = json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f).stdout)
            target = {'itemId': 'hero', 'candidateId': 'one'}
            observation_target = {'itemId': 'other', 'candidateId': 'one'}
            self.assertEqual(result['eligible'], [target])
            self.assertEqual(result['observations'], [observation_target])
            feedback['entries'] = [observation]
            for content in ({'note': '  ', 'aspects': ['timing']},
                            {'note': '', 'annotations': [{'x': 48, 'y': 12, 'w': 20, 'h': 30}]}):
                observation.pop('note', None); observation.pop('aspects', None); observation.pop('annotations', None)
                observation.update(content); f.write_text(json.dumps(feedback))
                result = json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f).stdout)
                self.assertEqual(result['eligible'], [])
                self.assertEqual(result['observations'], [observation_target])
            for decision, content in ((None, {'note': '  ', 'aspects': [None, ''], 'annotations': [{}]}),
                                      ('unknown', {'note': 'meaningful'}),
                                      ('missing', {'note': 'meaningful'})):
                observation.clear(); observation.update(accepted, itemId='other'); observation.update(content)
                if decision == 'missing': observation.pop('decision')
                else: observation['decision'] = decision
                f.write_text(json.dumps(feedback))
                result = json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False).stdout)
                self.assertEqual(result['observations'], [])
                self.assertTrue(result['problems'])
            observation.clear(); observation.update(accepted, itemId='other', decision=None, note='current observation', stale=True)
            f.write_text(json.dumps(feedback))
            result = json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False).stdout)
            self.assertEqual(result['observations'], [])
            self.assertTrue(result['problems'])
            observation['stale'] = False
            f.write_text(json.dumps(feedback))
            (root / 'ledger.json').write_bytes(b'changed ledger')
            changed_source = self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False)
            self.assertIn('original source version hash changed', changed_source.stdout)
            (root / 'ledger.json').write_bytes(b'ledger-v1')
            (root / 'a.png').write_bytes(b'changed')
            failed = self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False)
            self.assertEqual(failed.returncode, 1)
            self.assertTrue(json.loads(failed.stdout)['problems'])
            # Formal decisions retain the same source and media hash checks.
            feedback['entries'] = [accepted]
            f.write_text(json.dumps(feedback))
            self.assertTrue(json.loads(self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False).stdout)['problems'])
            (root / 'a.png').write_bytes(b'first')
            (root / 'ledger.json').write_bytes(b'changed ledger')
            changed_source = self.run_cli('preflight', '--entry', entry, '--feedback', f, ok=False)
            self.assertIn('original source version hash changed', changed_source.stdout)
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
            manifest_path = entry / 'review-manifest.json'
            prepared = manifest_path.read_bytes()
            manifest = json.loads(prepared)
            self.assertEqual(manifest['review']['round'], 2)
            expected_files = {'sample-hero': 'media/sample.png', 'sample-waypoint': 'media/waypoint.png'}
            self.assertEqual({item['id'] for item in manifest['items']}, set(expected_files))
            for item in manifest['items']:
                candidate = item['candidates'][0]
                relative = expected_files[item['id']]
                self.assertEqual(candidate['media']['url'], '../../../' + relative)
                with urllib.request.urlopen(urllib.parse.urljoin(opened['url'], candidate['media']['url'])) as response:
                    self.assertEqual(response.read(), (root / relative).read_bytes())
            subprocess.run([sys.executable, str(root / 'adapter.py'), '--out', str(manifest_path)], check=True)
            self.assertEqual(manifest_path.read_bytes(), prepared)

    def test_windows_launcher_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); f = root / 'm.json'
            f.write_text(json.dumps({'schema':'gamecaden.review-manifest.v1','review':{'id':'example'},'items':[]}))
            self.run_cli('prepare', '--root', root, '--manifest', f, '--platform', 'windows')
            entry = root / 'deliveries/entries/review'
            self.assertTrue((entry / 'open-review.cmd').exists())
            self.assertFalse((entry / 'open-review.command').exists())
            launcher = (entry / 'open-review.cmd').read_bytes()
            self.assertIn(b'open --entry "%~dp0."', launcher)
            self.assertNotIn(b'\r\r\n', launcher)
            self.assertNotIn(b'\n', launcher.replace(b'\r\n', b''))

    @unittest.skipUnless(os.name == 'nt', 'Windows native launcher')
    def test_windows_launcher_reaches_the_real_service_and_reuses_it(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve()
            root = work / '中文 game & review !'
            root.mkdir()
            manifest = root / 'source.json'
            manifest.write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1',
                                            'review': {'id': 'test'}, 'items': []}), encoding='utf-8')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            self.run_cli('prepare', '--root', root, '--manifest', manifest, '--port', port, '--idle-seconds', 2)
            entry = root / 'deliveries/entries/review'
            # Intercept only the request to open the user's browser.
            (work / 'sitecustomize.py').write_text(
                "import webbrowser, os, pathlib\n"
                "def record(url):\n"
                "    pathlib.Path(os.environ['TEST_OPENED']).write_text(url, encoding='utf-8')\n"
                "    return True\n"
                "webbrowser.open = record\n", encoding='utf-8')
            opened = work / 'opened.txt'
            env = {**os.environ, 'PYTHONPATH': str(work), 'TEST_OPENED': str(opened),
                   'PYTHONDONTWRITEBYTECODE': '1'}
            for reused in (False, True):
                result = subprocess.run([os.environ['COMSPEC'], '/D', '/V:ON', '/C', 'open-review.cmd'],
                                        cwd=entry, env=env, stdin=subprocess.DEVNULL,
                                        capture_output=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data['reused'], reused)
                self.assertEqual(opened.read_text(encoding='utf-8'), data['url'])
                with urllib.request.urlopen(data['url'], timeout=5) as response:
                    self.assertIn(b'./app.mjs', response.read())
                opened.unlink()
            # The detached Windows service inherits the launcher's working
            # directory. Let it go idle before removing the temporary fixture.
            deadline = time.monotonic() + 10
            while True:
                try:
                    entry.rename(entry.with_name('finished'))
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.1)

if __name__ == '__main__': unittest.main()

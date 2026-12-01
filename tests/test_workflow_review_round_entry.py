import importlib.util
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
import subprocess

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts/review_entry.py'
spec = importlib.util.spec_from_file_location('round_entry', SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class RoundEntryTests(unittest.TestCase):
    def test_round_submission_and_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            report = root / 'deliveries/reviews/scope/r2/review.md'
            report.parent.mkdir(parents=True)
            report.write_text('## Items <!-- gamecaden:review:items -->\n| ID | Title | Position | Options | Evidence | Impact |\n| --- | --- | --- | --- | --- | --- |\n| q1 | Question | current | A<br>B | - | impact |\n', encoding='utf-8')
            sys.path.insert(0, str(SCRIPT.parent))
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            args = types.SimpleNamespace(root=str(root), entry='entry', report=str(report), manifest=None, scope=None, round=None, baseline=None, language='zh-CN', port=port, idle_seconds=2, platform='posix')
            try: m.prepare(args)
            finally: sys.path.remove(str(SCRIPT.parent))
            entry = root / 'entry'
            self.assertEqual(m.direct_feedback(root, report)['submissions'], [])
            manifest = m.read_manifest(entry / m.MANIFEST)
            import jsonschema
            schema = json.loads((SCRIPT.parent.parent / 'panels/review-kit/review-manifest.schema.json').read_text(encoding='utf-8'))
            jsonschema.validate(manifest, schema)
            self.assertEqual((manifest['review']['id'], manifest['review']['round']), ('scope', 'r2'))
            thread = threading.Thread(target=m.serve, args=(entry,), daemon=True); thread.start()
            base = f'http://127.0.0.1:{port}'
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base + '/api/round-feedback') as response: view = json.load(response)
                    break
                except OSError: time.sleep(.02)
            feedback = {'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False, 'submissionId': 'test-uuid-001', 'review': {k: manifest['review'][k] for k in ('id', 'round', 'baseline')}, 'manifestSha256': view['manifestSha256'], 'general': 'observation', 'entries': [{'itemId': 'q1', 'answer': {'kind': 'choose', 'option': 'A'}, 'note': ''}]}
            def post(data, token):
                req = urllib.request.Request(base + '/api/round-feedback', data=json.dumps(data).encode(), headers={'Origin': base, 'Content-Type': 'application/json', 'X-Gamecaden-Token': token}, method='POST')
                with urllib.request.urlopen(req) as response: return json.load(response)
            with self.assertRaises(urllib.error.HTTPError): post(feedback, 'wrong')
            preflight = m.validate_feedback(entry, feedback)
            self.assertEqual(preflight['eligible'], [{'itemId': 'q1'}])
            self.assertTrue(m.validate_feedback(entry, dict(feedback, entries=[], general='note', manifestSha256='stale'))['problems'])
            duplicate = dict(feedback, entries=feedback['entries'] * 2)
            self.assertTrue(m.validate_feedback(entry, duplicate)['problems'])
            view = post(feedback, view['token']); view = post(feedback, view['token'])
            self.assertEqual(len(view['submissions']), 1)
            receipt = report.parent / 'feedback.json'; self.assertTrue(receipt.exists())
            revision = view['revision']
            m.resolve_feedback(entry, 'test-uuid-001', 'q1', 'done', 'T-1', revision)
            with self.assertRaises(ValueError): m.resolve_feedback(entry, 'test-uuid-001', '@general', 'done', '', revision)
            feedback['submissionId'] = 'test-uuid-002'; feedback['entries'][0]['answer']['option'] = 'unknown'
            with self.assertRaises(urllib.error.HTTPError): post(feedback, view['token'])
            report.write_text('changed', encoding='utf-8')
            with self.assertRaises(ValueError): m.feedback_view(entry)
            proc = subprocess.run([sys.executable, str(SCRIPT), 'feedback', '--root', str(root), '--report', report.relative_to(root).as_posix(), '--pending'], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(proc.stdout)['sourceStatus'], 'historical')
            historical = m.direct_feedback(root, report, pending=True)
            self.assertEqual(historical['sourceStatus'], 'historical')
            self.assertEqual(historical['submissions'][0]['pending'], ['@general'])
            m.resolve_path(root, report, 'test-uuid-001', '@general', 'recorded', '', historical['revision'])
            self.assertEqual(m.direct_feedback(root, report, pending=True)['submissions'], [])
            report.unlink()
            self.assertEqual(m.direct_feedback(root, report)['sourceStatus'], 'missing')
            with urllib.request.urlopen(base + '/entry/index.html') as response:
                self.assertEqual(response.status, 200)
            other = report.parent / 'other.md'; other.write_text('other', encoding='utf-8')
            self.assertEqual(m.report_receipt_path(root, other).name, 'other.feedback.json')
            thread.join(timeout=4)

    def test_report_items_first_and_explicit_combined_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            report = root / 'review.md'
            header = ('## Items <!-- gamecaden:review:items -->\n'
                      '| ID | Title | Position | Options | Evidence | Impact |\n'
                      '| --- | --- | --- | --- | --- | --- |\n')
            row = '| q1 | Question | current | A | - | impact |\n'
            report.write_text(header + row, encoding='utf-8')
            manifest_path = root / 'media.json'
            media = {'id': 'media', 'candidates': [{'id': 'a', 'media': {'kind': 'data'}}]}
            manifest = {'schema': 'gamecaden.review-manifest.v1',
                        'review': {'id': 'scope', 'round': 'r1', 'baseline': {'label': 'v1'}},
                        'items': [media]}
            args = types.SimpleNamespace(root=str(root), entry='entry', report='review.md',
                                         manifest='media.json', scope=None, round=None, baseline=None,
                                         language=None, port=12345, idle_seconds=2, platform='posix')
            sys.path.insert(0, str(SCRIPT.parent))
            try:
                def prepare():
                    manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
                    m.prepare(args)
                    return m.read_manifest(root / 'entry' / m.MANIFEST)
                compiled = prepare()
                self.assertEqual([item['id'] for item in compiled['items']], ['q1', 'media'])
                for entry in ({'item': 'q1'}, {'item': 'media', 'candidate': 'a'}):
                    manifest['review']['entry'] = entry
                    self.assertEqual(prepare()['review']['entry'], entry)
                for entry in ({'item': 'unknown'}, {'item': 'q1', 'candidate': 'a'}):
                    manifest['review']['entry'] = entry
                    with self.assertRaises(ValueError): prepare()
                manifest['review'].pop('entry')
                manifest['items'][0]['id'] = 'q1'
                with self.assertRaisesRegex(ValueError, 'duplicate'): prepare()
                manifest['items'][0]['id'] = 'media'
                report.write_text(header, encoding='utf-8')
                self.assertEqual([item['id'] for item in prepare()['items']], ['media'])
                report.write_text(header + row + row, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'duplicate'): prepare()
            finally:
                sys.path.remove(str(SCRIPT.parent))

    def test_mixed_preflight_and_binding_race(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(); entry = root / 'entry'; entry.mkdir()
            report = root / 'review.md'; report.write_text('report')
            source = root / 'source'; source.write_bytes(b'source')
            sha = m.digest(source.read_bytes())
            manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'scope', 'round': 'r1', 'baseline': 'b'}, 'items': [
                {'id': 'q', 'question': {'position': '', 'options': ['A'], 'impact': ''}},
                {'id': 'media', 'candidates': [{'id': 'a', 'source': {'path': 'source', 'sha256': sha}, 'media': {'kind': 'data'}}]}]}
            (entry / m.MANIFEST).write_text(json.dumps(manifest))
            manifest_sha = m.digest((entry / m.MANIFEST).read_bytes())
            binding = {'report': 'review.md', 'reportSha256': m.digest(report.read_bytes()), 'manifestSource': None, 'manifestSourceSha256': None, 'manifestSha256': manifest_sha, 'review': manifest['review']}
            (entry / m.CONFIG).write_text(json.dumps({'root': str(root), 'roundFeedback': binding}))
            identity = 'review:' + 'a' * 64
            rows = [{'itemId': 'q', 'answer': None, 'note': 'observe'}, {'itemId': 'media', 'candidateId': 'a', 'source': manifest['items'][1]['candidates'][0]['source'], 'digest': identity, 'reviewDigest': identity, 'decisionManifestSha256': manifest_sha, 'stale': False, 'decision': 'accept', 'verification': {'state': 'bound', 'files': []}}]
            feedback = {'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False, 'submissionId': 'test-uuid-001', 'review': manifest['review'], 'manifestSha256': manifest_sha, 'general': '', 'entries': rows}
            output = m.validate_feedback(entry, feedback)
            self.assertEqual(output['observations'], [{'itemId': 'q'}]); self.assertEqual(output['eligible'], [{'itemId': 'media', 'candidateId': 'a'}])
            other = root / 'other.md'; other.write_text('other')
            replacement = dict(binding, report='other.md', reportSha256=m.digest(other.read_bytes()))
            actual = m.round_state
            calls = [0]
            def changed(e):
                calls[0] += 1
                result = actual(e)
                if calls[0] >= 3:
                    return result[0], result[1], replacement, result[3]
                return result
            with patch.object(m, 'round_state', side_effect=changed):
                with self.assertRaisesRegex(ValueError, 'binding changed'):
                    m.submit_feedback(entry, feedback)
            self.assertFalse((root / 'feedback.json').exists())
            self.assertFalse((root / 'other.feedback.json').exists())

if __name__ == '__main__': unittest.main()

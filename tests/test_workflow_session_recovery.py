"""Real review-service session and revision regressions."""
import importlib.util
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from test_workflow_overview_entry import free_port
import subprocess
import sys
import tempfile
import time
import types
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'plugins/gamecaden/scripts/review_entry.py'
spec = importlib.util.spec_from_file_location('session_review_entry', SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SessionFixture:
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='review-sessions-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        report = self.root / 'deliveries/reviews/scope/r1/review.md'
        report.parent.mkdir(parents=True)
        report.write_text('## Items <!-- gamecaden:review:items -->\n| ID | Title | Position | Options | Evidence | Impact |\n| --- | --- | --- | --- | --- | --- |\n| q1 | Question | current | A | - | impact |\n', encoding='utf-8')
        self.port = free_port()
        self.entry = self.root / 'entry'
        args = types.SimpleNamespace(root=str(self.root), entry='entry', report=str(report), manifest=None, scope=None, round=None, baseline=None, language='en', port=self.port, idle_seconds=3, platform='posix')
        sys.path.insert(0, str(SCRIPT.parent))
        try: m.prepare(args)
        finally: sys.path.remove(str(SCRIPT.parent))
        self.base = f'http://127.0.0.1:{self.port}'
        self.proc = None
        self.addCleanup(self.stop)

    def start(self):
        self.proc = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(SCRIPT), 'serve', '--entry', str(self.entry)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                return self.get('/api/round-feedback')
            except OSError: time.sleep(.03)
        self.fail('service did not start')

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate(); self.proc.wait(timeout=5)
        self.proc = None

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=2) as response: return json.load(response)

    def post(self, data, token):
        req = urllib.request.Request(self.base + '/api/round-feedback', data=json.dumps(data).encode(), headers={'Origin': self.base, 'Content-Type':'application/json', 'X-Gamecaden-Token':token}, method='POST')
        with urllib.request.urlopen(req, timeout=2) as response: return json.load(response)



class SessionRecovery(SessionFixture, unittest.TestCase):
    def test_replay_and_revision_conflict_over_http(self):
        view = self.start()
        manifest = m.read_manifest(self.entry / m.MANIFEST)
        data = {'schema':'gamecaden.review-feedback.v1', 'writtenBack':False, 'submissionId':'first-0001', 'review':{k:manifest['review'][k] for k in ('id','round','baseline')}, 'manifestSha256':view['manifestSha256'], 'general':'first', 'entries':[], 'expectedRevision':None}
        committed = self.post(data, view['token'])
        replayed = self.post(data, view['token'])
        self.assertEqual(committed['revision'], replayed['revision'])
        self.assertEqual(len(replayed['submissions']), 1)
        self.assertNotIn('expectedRevision', replayed['submissions'][0]['feedback'])
        with self.assertRaises(urllib.error.HTTPError): self.post(dict(data, submissionId='second-002', general='other'), view['token'])
        second = self.post(dict(data, submissionId='second-002', general='other', expectedRevision=committed['revision']), view['token'])
        self.assertEqual(len(second['submissions']), 2)
        self.stop()
        restarted = self.start()
        self.assertNotEqual(view['token'], restarted['token'])
        self.assertEqual(len(self.post(data, restarted['token'])['submissions']), 2)

    def test_large_media_stream_has_length_and_survives_cancel(self):
        media = self.entry / 'sample-video.mp4'
        media.write_bytes(b'video fixture' * (512 * 1024))
        config_path = self.entry / m.CONFIG
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['kitFiles'].append(media.name)
        config_path.write_text(json.dumps(config), encoding='utf-8')
        self.start()
        url = self.base + '/entry/' + media.name
        with urllib.request.urlopen(url, timeout=5) as response:
            self.assertEqual(int(response.headers['Content-Length']), media.stat().st_size)
            self.assertEqual(response.headers.get_content_type(), 'video/mp4')
            response.read(1)
        with urllib.request.urlopen(url, timeout=5) as response:
            self.assertEqual(len(response.read()), media.stat().st_size)
        self.assertTrue(self.get('/api/round-feedback')['enabled'])

    def test_retired_manifest_allows_only_bound_history(self):
        source = self.root / 'original-manifest.json'
        source.write_bytes(b'original source')
        config_path = self.entry / m.CONFIG
        config = json.loads(config_path.read_text(encoding='utf-8'))
        binding = config['roundFeedback']
        binding['manifestSource'] = source.name
        binding['manifestSourceSha256'] = m.digest(source.read_bytes())
        config_path.write_text(json.dumps(config), encoding='utf-8')
        view = self.start()
        manifest_path = self.entry / m.MANIFEST
        original_manifest = manifest_path.read_bytes()
        manifest = m.read_manifest(manifest_path)
        feedback = {'schema':'gamecaden.review-feedback.v1','writtenBack':False,'submissionId':'history-001','review':{k:manifest['review'][k] for k in ('id','round','baseline')},'manifestSha256':view['manifestSha256'],'general':'Retained opinion','entries':[]}
        self.post(feedback, view['token'])
        source.write_bytes(b'another version')
        history = self.get('/api/round-feedback')
        self.assertEqual((history['readOnly'], history['manifestSourceStatus']), (True, 'changed'))
        self.assertEqual(history['submissions'][0]['feedback']['general'], 'Retained opinion')
        with self.assertRaises(urllib.error.HTTPError) as denied:
            self.post(dict(feedback, submissionId='history-002'), view['token'])
        denied.exception.close()
        source.unlink()
        history = self.get('/api/round-feedback')
        self.assertEqual((history['readOnly'], history['manifestSourceStatus']), (True, 'missing'))
        self.assertEqual(len(history['submissions']), 1)
        manifest_path.write_bytes(original_manifest + b' ')
        with self.assertRaises(urllib.error.HTTPError) as denied: self.get('/api/round-feedback')
        denied.exception.close()
        manifest_path.write_bytes(original_manifest)
        report = self.root / binding['report']
        report.write_text('changed', encoding='utf-8')
        with self.assertRaises(urllib.error.HTTPError) as denied: self.get('/api/round-feedback')
        denied.exception.close()

    def test_batch_requires_revision_and_rejects_any_prior_item_feedback(self):
        manifest_path = self.entry / m.MANIFEST
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        manifest['items'][0]['reviewRequest'] = {'kind':'decision', 'topic':'group', 'batch':'batch-a', 'batchId':'sample-1'}
        manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
        config_path = self.entry / m.CONFIG
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['roundFeedback']['manifestSha256'] = m.digest(manifest_path.read_bytes())
        config_path.write_text(json.dumps(config), encoding='utf-8')
        view = self.start()
        data = {'schema':'gamecaden.review-feedback.v1', 'writtenBack':False, 'review':{k:manifest['review'][k] for k in ('id','round','baseline')}, 'manifestSha256':view['manifestSha256'], 'general':'', 'entries':[{'itemId':'q1','answer':None,'note':'','deferred':True}]}
        def denied(value):
            with self.assertRaises(urllib.error.HTTPError) as caught: self.post(value, view['token'])
            caught.exception.close()
        denied(dict(data, submissionId='defer-0001'))
        deferred = self.post(dict(data, submissionId='defer-0001', expectedRevision=None), view['token'])
        self.assertEqual(len(self.post(dict(data, submissionId='defer-0001'), view['token'])['submissions']), 1)
        batch = dict(data, submissionId='batch-0001', expectedRevision=deferred['revision'], entries=[{'itemId':'q1','answer':{'kind':'keep'},'note':'','batch':'batch-a','batchId':'sample-1'}])
        denied(batch)
        manual = dict(data, submissionId='manual-001', expectedRevision=deferred['revision'], entries=[{'itemId':'q1','answer':{'kind':'keep'},'note':''}])
        self.assertEqual(len(self.post(manual, view['token'])['submissions']), 2)

    def test_competing_receipt_revisions_are_serialized(self):
        view = self.start()
        manifest = m.read_manifest(self.entry / m.MANIFEST)
        base = {'schema':'gamecaden.review-feedback.v1', 'writtenBack':False, 'review':{k:manifest['review'][k] for k in ('id','round','baseline')}, 'manifestSha256':view['manifestSha256'], 'entries':[], 'expectedRevision':None}
        def attempt(index):
            try:
                self.post(dict(base, submissionId=f'competing-{index:03}', general=f'opinion {index}'), view['token'])
                return 'committed'
            except urllib.error.HTTPError as exc:
                exc.close()
                return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(attempt, (1, 2))), ['committed', 'conflict'])
        self.assertEqual(len(self.get('/api/round-feedback')['submissions']), 1)

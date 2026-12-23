"""A follow-up can refer to an earlier opinion without copying approval."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins/gamecaden/scripts'))
import review_entry as rv


def cycle(**kwargs):
    return dict({'type': 'revision', 'subject': 'readability', 'previousRound': 'r1',
                 'previousItem': 'Q/2', 'feedback': 'The marker is hard to find.',
                 'change': 'Adjusted the outline.', 'focus': 'Can you find it now?'}, **kwargs)


def make_round(root, number, history=None, *, port=None, language='en'):
    label = f'r{number}'
    report = root / 'reviews/demo' / label / 'review.md'
    report.parent.mkdir(parents=True, exist_ok=True)
    entry = root / 'entries/demo' / label
    request = {'kind': 'recheck', 'items': ['Q/2']}
    lines = ['<!-- gamecaden:review:request ' + json.dumps(request) + ' -->']
    if history:
        lines.append('<!-- gamecaden:review:cycle ' + json.dumps(dict(history, item='Q/2')) + ' -->')
    lines.extend(['## Review <!-- gamecaden:review:items -->',
                  '| ID | Question | Proposal | Options | Evidence | Impact |',
                  '| --- | --- | --- | --- | --- | --- |',
                  '| Q1 | Another issue | Keep | - | - | - |',
                  f'| Q/2 | Marker {number} | Use this | Blue<br>Gray | - | Scene |'])
    report.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    args = types.SimpleNamespace(root=str(root), entry=str(entry), report=str(report), port=port,
                                 baseline='sample-' + label, language=language, platform='posix', idle_seconds=15)
    with redirect_stdout(io.StringIO()):
        rv.prepare(args)
    return entry


def register(root, entries):
    overview = root / 'entries/overview'
    overview.mkdir(parents=True, exist_ok=True)
    rows = []
    for entry in entries:
        cfg, _ = rv.load_config(entry)
        rows.append({'id': 'demo-' + entry.name, 'title': entry.name, 'entry': entry.relative_to(root).as_posix(),
                     'manifest_sha256': cfg['roundFeedback']['manifestSha256'],
                     'report': cfg['roundFeedback']['report']})
    data = json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': rows}).encode()
    (root / 'targets.json').write_bytes(data)
    (overview / 'overview-entry.json').write_text(json.dumps({
        'schema': 'gamecaden.overview-entry.v1', 'root': str(root), 'entry': 'entries/overview',
        'targets': 'targets.json', 'targets_revision': 'sha256:' + rv.digest(data),
        'delivery_root': '.'}), encoding='utf-8')


class ReviewCycles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='review-cycles-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.first = make_round(self.root, 1, {'type': 'initial', 'subject': 'readability'})

    def test_revision_and_extension_link_only_registered_item(self):
        second = make_round(self.root, 2, cycle())
        third = make_round(self.root, 3, cycle(type='extension', previousRound='r2'))
        register(self.root, [self.first, second, third])
        for entry, prev in [(second, self.first), (third, second)]:
            stamp = hashlib.sha256((entry / rv.MANIFEST).read_bytes()).hexdigest()
            view, _, _, _ = rv.registered_rounds(self.root, entry, stamp)
            link, = view['history']
            self.assertEqual(link['cycle']['previousManifestSha256'], rv.digest((prev / rv.MANIFEST).read_bytes()))
            self.assertEqual(link['target'], 'demo-' + prev.name)
            req = {'id': link['target'], 'revision': view['revision'], 'manifestSha256': stamp, 'previousOf': 'Q/2'}
            with patch.object(rv, 'ensure_entry', return_value={'url': 'http://127.0.0.1:40888/'}) as opened:
                url = rv.open_registered_round(self.root, entry, req)['url']
                self.assertTrue(url.endswith('#item=Q%2F2'), url)
                for change in [{'id': 'demo-r3'}, {'previousOf': 'Q1'}, {'revision': 'old'}]:
                    with self.assertRaises(ValueError):
                        rv.open_registered_round(self.root, entry, {**req, **change})
                self.assertEqual(opened.call_count, 1)
            self.assertFalse(rv.feedback_view(entry)['submissions'])
        (second / rv.MANIFEST).write_bytes((second / rv.MANIFEST).read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'manifest changed'):
            rv.open_registered_round(self.root, third, req)

    def test_invalid_history_does_not_create_entry(self):
        for change in [dict(previousRound='r2'), dict(previousRound='../r1'), dict(previousItem='missing'),
                       dict(type='consolidated'), dict(focus=''), dict(previousManifestSha256='0' * 64),
                       dict(subject='other')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                make_round(self.root, 2, cycle(**change))
            self.assertFalse((self.root / 'entries/demo/r2').exists())

    def test_frozen_guide_bound_to_manifest_and_ignored_for_another_version(self):
        second = make_round(self.root, 2)
        register(self.root, [self.first, second])
        raw = (second / rv.MANIFEST).read_bytes()
        cfg, _ = rv.load_config(second)
        tag = rv.digest(raw)
        self.assertNotIn('history', rv.registered_rounds(self.root, second, tag)[0])
        for digest in [tag, '0' * 64]:
            cfg['reviewGuide'] = {'manifestSha256': digest, 'items': {
                'Q/2': cycle(previousManifestSha256=rv.digest((self.first / rv.MANIFEST).read_bytes()))}}
            (second / rv.CONFIG).write_text(json.dumps(cfg), encoding='utf-8')
            view = rv.registered_rounds(self.root, second, tag)[0]
            self.assertEqual('history' in view, digest == tag)
        self.assertEqual(raw, (second / rv.MANIFEST).read_bytes())

    def test_busy_feedback_and_version_mismatch_do_not_overwrite_or_launch(self):
        entry = self.first
        raw = (entry / rv.MANIFEST).read_bytes()
        with rv.receipt_lock(self.root / 'reviews/demo/r1/feedback.json', self.root):
            with self.assertRaisesRegex(ValueError, 'busy'):
                make_round(self.root, 1, {'type': 'initial', 'subject': 'readability'})
        self.assertEqual(raw, (entry / rv.MANIFEST).read_bytes())
        cfg = rv.load_config(entry)[0]
        with patch.object(rv.http.client, 'HTTPConnection') as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 200
            payload = {'identity': cfg['identity'], 'configSha256': 'current'}
            response.read.return_value = json.dumps(payload).encode()
            self.assertFalse(rv.health(cfg, 'current'))
            response.read.return_value = json.dumps({**payload, 'toolkit': cfg['toolkit']}).encode()
            self.assertTrue(rv.health(cfg, 'current'))

    def test_changed_delivery_cannot_overwrite_an_answered_round(self):
        entry = self.first
        _, _, binding, manifest = rv.round_state(entry)
        rv.submit_feedback(entry, {'schema': 'gamecaden.review-feedback.v1', 'submissionId': 'test-0001',
            'manifestSha256': binding['manifestSha256'], 'writtenBack': False, 'general': '',
            'review': {k: manifest['review'][k] for k in ('id', 'round', 'baseline')},
            'entries': [{'itemId': 'Q/2', 'answer': {'kind': 'revise'}, 'note': 'Check contrast.'}]})
        receipt = self.root / 'reviews/demo/r1/feedback.json'
        files = [receipt, entry / rv.MANIFEST, entry / rv.CONFIG, entry / 'app.mjs']
        before = [p.read_bytes() for p in files]
        with self.assertRaisesRegex(ValueError, 'new round'):
            make_round(self.root, 1, {'type': 'consolidated', 'subject': 'readability'})
        self.assertEqual(before, [p.read_bytes() for p in files])

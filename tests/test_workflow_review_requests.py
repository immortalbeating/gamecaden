"""Review requests are additive. A topic is never an approval or an extra question."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
sys.path.insert(0, str(PACKAGE / 'scripts'))
import review_entry as entry
from review_report import read_review_items

TABLE = """
## Items <!-- gamecaden:review:items -->

| Item | Question | Proposal | Alternatives | Evidence | Impact |
| --- | --- | --- | --- | --- | --- |
| A/1 | Keep the silhouette? | Keep it | Wider | [First](one.md) | Scene |
| A/2 | Keep the frame? | Yes | No | [Same](one.md) | Layout |
| A/3 | How does it feel? | - | - | [Other](two.md) | Next test |
"""


def marker(items, **fields):
    return '<!-- gamecaden:review:request ' + json.dumps({'items': items, **fields}) + ' -->\n'


class Requests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.report = self.root / 'review.md'
        self.prepared = self.root / 'entry'
        for name in ['one', 'two']:
            (self.root / (name + '.md')).write_text(name, encoding='utf8')

    def prepare(self):
        self.report.write_text(marker(['A/1', 'A/2'], kind='decision', topic='Shapes', batch='Next layout') +
                               marker(['A/3'], kind='experience') + TABLE, encoding='utf8')
        subprocess.run([sys.executable, '-B', str(PACKAGE / 'scripts/review_entry.py'), 'prepare',
                        '--root', str(self.root), '--entry', 'entry', '--report', 'review.md'],
                       check=True, capture_output=True)
        self.manifest = (self.prepared / entry.MANIFEST).read_bytes()
        self.rows = json.loads(self.manifest)['items']

    def check(self, rows):
        return entry.validate_feedback(self.prepared, {
            'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False,
            'manifestSha256': entry.digest(self.manifest), 'entries': rows})

    def test_legacy_labels_fences_and_explicit_members(self):
        self.report.write_text('```md\n' + marker(['X'], kind='reference') + '```\n' + TABLE, encoding='utf8')
        rows = read_review_items(self.root, self.report)
        self.assertEqual([r['id'] for r in rows], ['A/1', 'A/2', 'A/3'])
        self.assertFalse(any('reviewRequest' in r for r in rows))
        for prefix in [marker(['X'], kind='experience'), marker([], kind='decision'),
                       marker(['A/1', 'A/1'], kind='decision'),
                       marker(['A/1'], kind='decision') + marker(['A/1'], kind='reference'),
                       '<!-- gamecaden:review:request wrong -->\n']:
            self.report.write_text(prefix + TABLE, encoding='utf8')
            with self.assertRaises(ValueError):
                read_review_items(self.root, self.report)

    def test_path_only_legacy_reference_stays_readable_without_batch_authority(self):
        self.prepare()
        data = json.loads(self.manifest)
        data['items'][0]['refs'] = [{'path': 'one.md', 'label': 'Text', 'sha256': entry.digest(b'one')}]
        self.manifest = json.dumps(data).encode()
        (self.prepared / entry.MANIFEST).write_bytes(self.manifest)
        row = {'itemId': 'A/1', 'answer': {'kind': 'keep'}, 'note': ''}
        self.assertEqual(len(self.check([row])['eligible']), 1)
        self.assertTrue(self.check([{**row, 'batch': 'Next layout', 'batchId': 'report:A/1'}])['problems'])

    def test_distinct_membership_even_when_labels_match(self):
        self.report.write_text(''.join(marker([key], kind='decision', topic='Shapes', batch='Next layout')
                                      for key in ['A/1', 'A/2']) + TABLE, encoding='utf8')
        first, second, _ = read_review_items(self.root, self.report)
        self.assertNotEqual(first['reviewRequest']['batchId'], second['reviewRequest']['batchId'])

    def test_authority_is_explicit(self):
        for request in [{}, {'kind': 'accept'}, {'kind': 'decision', 'extra': True},
                        {'kind': 'delegated', 'blocks': 'x'}, {'kind': 'reference'},
                        {'kind': 'decision', 'topic': ' '}, {'kind': 'decision', 'batch': 'Group'},
                        {'kind': 'experience', 'topic': 'Test', 'batch': 'Use this result'}]:
            with self.assertRaises(ValueError):
                entry.validate_request({'id': 'subject', 'reviewRequest': request})
        entry.validate_request({'id': 'subject', 'reviewPolicy': 'reference', 'reviewRequest': {'kind': 'reference'}})
        self.prepare()
        for row in [{'itemId': 'A/3', 'answer': {'kind': 'keep'}, 'note': ''},
                    {'itemId': 'A/1', 'answer': {'kind': 'keep'}, 'deferred': True, 'note': ''},
                    {'itemId': 'A/2', 'answer': {'kind': 'revise'}, 'batch': 'Next layout', 'batchId': 'report:A/1', 'note': ''},
                    {'itemId': 'A/2', 'answer': {'kind': 'keep'}, 'batch': 'Another purpose', 'note': ''},
                    {'itemId': 'A/2', 'answer': {'kind': 'keep'}, 'batch': 'Next layout', 'batchId': 'other', 'note': ''},
                    {'itemId': 'A/2', 'answer': None, 'deferred': 'yes', 'note': 'Check again'}]:
            result = self.check([row])
            self.assertTrue(result['problems'])
            self.assertEqual(result['eligible'], [])
        deferred = self.check([{'itemId': 'A/1', 'answer': None, 'note': '', 'deferred': True}])
        self.assertEqual(deferred['observations'], [{'itemId': 'A/1'}])
        self.assertFalse(deferred['eligible'] or deferred['problems'])

    def test_preflight_reads_only_answered_evidence_and_deduplicates_paths(self):
        self.prepare()
        self.assertEqual(self.rows[0]['refs'][0]['sha256'], entry.digest(b'one'))
        answers = [{'itemId': i, 'answer': {'kind': 'keep'}, 'note': '', 'batch': 'Next layout', 'batchId': 'report:A/1'}
                   for i in ['A/1', 'A/2']]
        with patch.object(entry, 'bounded_project_file', wraps=entry.bounded_project_file) as reads:
            result = self.check([*answers, {'itemId': 'A/3', 'answer': None, 'note': 'Still testing'}])
        self.assertEqual([c.args[1].name for c in reads.call_args_list], ['one.md'])
        self.assertEqual(len(result['eligible']), 2)
        self.assertEqual(len(result['observations']), 1)
        (self.root / 'one.md').write_bytes(b'new')
        changed = self.check(answers)
        self.assertFalse(changed['eligible'])
        self.assertEqual(len(changed['problems']), 2)
        self.assertFalse((self.root / 'feedback.json').exists())

    def test_mixed_sample_keeps_original_media_and_one_overall_question(self):
        import shutil
        root = self.root / 'sample'
        shutil.copytree(PACKAGE / 'examples/v1/review-entry', root)
        subprocess.run([sys.executable, '-B', 'adapter.py', '--questions'], cwd=root, check=True)
        subprocess.run([sys.executable, '-B', str(PACKAGE / 'scripts/review_entry.py'), 'prepare',
                        '--root', str(root), '--entry', 'round', '--report', 'review.md',
                        '--manifest', 'manifest.json'], check=True, capture_output=True)
        data = entry.read_manifest(root / 'round' / entry.MANIFEST)
        self.assertEqual([i['id'] for i in data['items']], ['A', 'B', 'C', 'sample-hero', 'sample-waypoint'])
        self.assertEqual(data['review']['entry']['item'], 'A')
        self.assertEqual(len(data['items'][2]['refs']), 2)
        self.assertNotIn('batch', data['items'][2]['reviewRequest'])

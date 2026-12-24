"""Anonymous contract checks for explicit review responses and evidence."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
sys.path.insert(0, str(PACKAGE / 'scripts'))
import review_entry as entry
from review_report import read_review_items


class Responses(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / 'entry'
        self.path.mkdir()
        (self.path / entry.CONFIG).write_text(json.dumps({'root': str(self.root), 'entry': str(self.path), 'port': 1234}), encoding='utf8')
        (self.root / 'document.md').write_bytes(b'Example paragraph.\n')
        (self.root / 'image.png').write_bytes(b'example image')
        self.candidate = {'id': 'A', 'source': {'path': 'image.png', 'sha256': entry.digest(b'example image')},
                          'media': {'kind': 'image', 'url': '../image.png', 'sha256': entry.digest(b'example image')}}
        self.question = {'id': 'Q1', 'refs': [{'url': '../document.md'}], 'question': {'position': 'Proposal', 'options': [], 'impact': '',
                         'response': {'mode': 'multiple', 'choices': [{'id': 'a', 'label': 'A', 'candidate': 'A'}, {'id': 'b', 'label': 'B'}], 'exclusive': ['b']}}, 'candidates': [self.candidate]}

    def check(self, row):
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'demo'}, 'items': [self.question]}
        raw = json.dumps(manifest).encode()
        (self.path / entry.MANIFEST).write_bytes(raw)
        return entry.validate_feedback(self.path, {'schema': 'gamecaden.review-feedback.v1', 'writtenBack': False, 'manifestSha256': entry.digest(raw), 'entries': [{'itemId': 'Q1', 'note': '', **row}]})

    def test_choice_constraints_and_full_evidence(self):
        self.assertEqual(len(self.check({'answer': {'kind': 'choice', 'ids': ['a']}})['eligible']), 1)
        for ids in (['a', 'b'], ['a', 'a'], ['unknown'], []):
            self.assertTrue(self.check({'answer': {'kind': 'choice', 'ids': ids}})['problems'])
        (self.root / 'image.png').write_bytes(b'changed')
        self.assertTrue(self.check({'answer': {'kind': 'choice', 'ids': ['a']}})['problems'])
        self.assertEqual(len(self.check({'answer': {'kind': 'choice', 'ids': ['b']}})['eligible']), 1)

    def test_selection_bounds_and_confirmation_requirements(self):
        response = self.question['question']['response']
        for change in ({'min': 0}, {'min': 2}, {'max': 3}, {'recommended': ['a', 'b']},
                       {'exclusive': [], 'min': 2, 'max': 1}, {'mode': 'single', 'max': 2}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                entry.validate_response({**response, **change}, {'A'})
        self.question['question'].update(response={'mode': 'confirm'}, position='   ')
        with self.assertRaisesRegex(ValueError, 'proposal'):
            self.check({'answer': {'kind': 'keep'}})

    def test_inline_content_still_requires_a_current_source(self):
        self.candidate['media'] = {'kind': 'text', 'text': 'A label'}
        self.assertEqual(len(self.check({'answer': {'kind': 'choice', 'ids': ['a']}})['eligible']), 1)
        (self.root / 'image.png').write_bytes(b'changed')
        self.assertTrue(self.check({'answer': {'kind': 'choice', 'ids': ['a']}})['problems'])

    def test_checklist_and_comments_are_not_implicit_approval(self):
        self.question['question']['response'] = {'mode': 'checklist', 'rows': [{'id': 'r', 'label': 'Row', 'before': 'Old', 'after': 'New'}]}
        comment = {'ref': 0, 'block': 0, 'quote': 'Example paragraph.', 'note': 'Consider this.', 'sha256': entry.digest(b'Example paragraph.\n')}
        self.assertEqual(len(self.check({'comments': [comment]})['observations']), 1)
        self.assertTrue(self.check({'comments': [{**comment, 'sha256': '0' * 64}]})['problems'])
        self.assertTrue(self.check({'answer': {'kind': 'rows', 'rows': []}})['problems'])
        self.assertTrue(self.check({'answer': {'kind': 'rows', 'rows': [{'id': 'r', 'kind': 'adjust', 'note': ''}]}})['problems'])
        self.assertEqual(len(self.check({'answer': {'kind': 'rows', 'rows': [{'id': 'r', 'kind': 'adjust', 'note': 'Change it'}]}})['eligible']), 1)

    def test_modes_batch_and_regions(self):
        self.question['question']['response'] = {'mode': 'confirm'}
        self.assertEqual(len(self.check({'answer': {'kind': 'keep'}})['eligible']), 1)
        self.assertTrue(self.check({'answer': {'kind': 'adjust'}})['problems'])
        self.assertEqual(len(self.check({'answer': {'kind': 'adjust'}, 'note': 'Tune it'})['eligible']), 1)
        self.question['question']['response'] = {'mode': 'open'}
        self.assertTrue(self.check({'answer': {'kind': 'keep'}})['problems'])
        self.assertEqual(len(self.check({'note': 'An observation'})['observations']), 1)
        self.question['question']['response'] = {'mode': 'single', 'choices': [{'id': 'a', 'label': 'A'}]}
        self.question['reviewRequest'] = {'kind': 'decision', 'topic': 'Topic', 'batch': 'Scope', 'batchId': 'B'}
        self.assertTrue(self.check({'answer': {'kind': 'keep'}, 'batch': 'Scope', 'batchId': 'B'})['problems'])
        region = {'candidateId': 'A', 'frame': None, 'x': 1, 'y': 2, 'w': 3, 'h': 4, 'text': 'Detail'}
        self.assertEqual(len(self.check({'regions': [region]})['observations']), 1)
        self.assertTrue(self.check({'regions': [{**region, 'w': 0}]})['problems'])
        (self.root / 'image.png').write_bytes(b'changed')
        self.assertTrue(self.check({'regions': [region]})['problems'])

    def test_schema_and_stream_mode(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((PACKAGE / 'panels/review-kit/review-manifest.schema.json').read_text(encoding='utf8'))
        Draft202012Validator.check_schema(schema)
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'demo'}, 'items': [self.question]}
        self.assertFalse(list(Draft202012Validator(schema).iter_errors(manifest)))
        self.candidate['media']['stream'] = True
        with self.assertRaises(ValueError):
            entry.validate_manifest(manifest)
        self.assertTrue(list(Draft202012Validator(schema).iter_errors(manifest)))

    def test_report_markers_and_explicit_attachment(self):
        report = self.root / 'review.md'
        marker = '<!-- gamecaden:review:response {"item":"Q1","mode":"single","choices":[{"id":"a","label":"A","candidate":"A"}]} -->\n'
        marker += '<!-- gamecaden:review:candidates {"item":"Q1"} -->\n'
        report.write_text(marker + '## Items <!-- gamecaden:review:items -->\n| Item | Question | Position | Alternatives | Evidence | Impact |\n| --- | --- | --- | --- | --- | --- |\n| Q1 | Pick | - | - | [Doc](document.md) | - |\n', encoding='utf8')
        companion = {'schema':'gamecaden.review-manifest.v1','review':{'id':'demo','round':'1','baseline':'v1'},'items':[{'id':'Q1','candidates':[dict(self.candidate, media={'kind':'image','url':'image.png','sha256':entry.digest(b'example image')})]}]}
        (self.root / 'source.json').write_text(json.dumps(companion), encoding='utf8')
        dest = self.root / 'prepared'
        subprocess.run([sys.executable, '-B', str(PACKAGE / 'scripts/review_entry.py'), 'prepare', '--root', str(self.root), '--entry', 'prepared', '--report', 'review.md', '--manifest', 'source.json'], check=True, capture_output=True)
        item = json.loads((dest / entry.MANIFEST).read_bytes())['items'][0]
        self.assertEqual(item['candidates'][0]['id'], 'A')
        self.assertEqual(item['question']['options'], [])
        self.assertEqual(item['question']['response']['mode'], 'single')
        self.assertEqual(read_review_items(self.root, report)[0]['_attachCandidates'], True)


if __name__ == '__main__':
    unittest.main()

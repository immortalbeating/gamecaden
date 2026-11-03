from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path

from workflow_formats import Document, WorkflowError
from workflow_io import ProgressReporter, main
from workflow_project import Project
import workflow_storage
import test_workflow_io as fixture


class CLITests(unittest.TestCase):
    setUp = fixture.Integration.setUp
    request = fixture.Integration.request
    condition = fixture.Integration.condition
    run_request = fixture.Integration.run_request
    task_create = fixture.Integration.task_create
    def cli(self, args, data):
        return subprocess.run([sys.executable, str(fixture.CLI), '--project-root', str(self.root), *args],
                              input=json.dumps(data), text=True, encoding='utf-8', capture_output=True)

    def test_batch_reads_and_write_preflight(self):
        first = self.request('record.read', {'target': {'id': 'T-002'}})
        second = self.request('record.read', {'target': {'id': 'T-999999'}})
        run = self.cli(['--requests', '-'], [first, second])
        self.assertEqual(run.returncode, 2)
        self.assertEqual([x['status'] for x in json.loads(run.stdout)], ['ok', 'rejected'])
        self.assertEqual(run.stderr, '')
        write = self.task_create()
        run = self.cli(['--requests', '-'], [first, write])
        self.assertEqual(run.returncode, 2)
        self.assertEqual([x['status'] for x in json.loads(run.stdout)], ['rejected', 'rejected'])
        self.assertFalse((self.root / '.game-workflow-io').exists())
        run = self.cli(['--request', '-', '--quiet-progress'], first)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)['status'], 'ok')
        self.assertEqual(run.stderr, '')

    def test_revision_conflict_details(self):
        existing = 'tasks/T-002-feedback.md'
        request = self.request('record.update', {'target': {'id': 'T-002'}, 'body': 'Changed', 'reason': 'Test'},
                               [{'target': {'path': existing}, 'expected_revision': 'sha256:' + '0' * 64}])
        result = self.run_request(request, 'conflict')
        details = result['errors'][0]['details']
        self.assertEqual(details['expected_revision'], 'sha256:' + '0' * 64)
        self.assertTrue(details['actual_revision'].startswith('sha256:'))
        self.assertEqual(details['conflict_kind'], 'write_target')

    def test_batch_readonly_view_and_invalid_operation_are_json_results(self):
        view = self.request('view.build', {'view': 'progress'}, [])
        invalid = dict(view, operation=[])
        run = self.cli(['--requests', '-'], [view, invalid])
        self.assertEqual(run.returncode, 2)
        results = json.loads(run.stdout)
        self.assertEqual([item['status'] for item in results], ['ok', 'rejected'])
        self.assertEqual(run.stderr, '')
        self.assertFalse((self.root / '.game-workflow-io').exists())
        write_view = self.request('view.build', {'view': 'progress', 'output_path': 'views/progress.json'}, [])
        run = self.cli(['--requests', '-'], [view, write_view])
        self.assertEqual(run.returncode, 2)
        self.assertEqual([item['status'] for item in json.loads(run.stdout)], ['rejected', 'rejected'])
        self.assertFalse((self.root / 'game-workflow/views/progress.json').exists())

    def test_historical_number_prefix_attachment_stays_readable(self):
        path = self.root / 'game-workflow/tasks/T-002/EV-12notes.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Existing notes\n', encoding='utf-8')
        request = self.request('record.read', {'target': {'path': str(path)}})
        result = self.run_request(request)
        self.assertEqual(result['data']['body'], '# Existing notes\n')
        self.assertIsNone(result['data']['metadata'])

    def test_batch_reuses_checked_receipt_metadata_between_requests(self):
        self.run_request(self.task_create(), 'ok')
        request = self.request('record.read', {'target': {'id': 'T-002'}})
        output = io.StringIO()
        with patch('sys.stdin', io.StringIO(json.dumps([request, request]))), redirect_stdout(output), \
                patch('workflow_storage.decode_receipt', wraps=workflow_storage.decode_receipt) as decode:
            result = main(['--project-root', str(self.root), '--requests', '-', '--quiet-progress'])
        self.assertEqual(result, 0)
        self.assertEqual([item['status'] for item in json.loads(output.getvalue())], ['ok', 'ok'])
        self.assertEqual(decode.call_count, 1)

    def test_replay_checks_excluded_destination_before_apply(self):
        request = self.request('asset.upsert', {})
        self.api.request = request
        self.api.project = Project(self.root, request['context'])
        destination = self.root / 'game-workflow/assets/raw/ledger.yaml'
        receipt = {'request': request, 'plans': [{'path': str(destination), 'before': None}],
                   'data': {'source_registration_required': True}}
        with patch.object(self.api.project, 'excluded_output', return_value=True):
            with self.assertRaises(WorkflowError) as error:
                self.api.check_replay_authority(receipt)
            self.assertEqual(error.exception.code, 'unsupported_write')
            self.api.touched = []
            with self.assertRaises(WorkflowError) as error:
                self.api.write(destination, b'content', allocated=True)
            self.assertEqual(error.exception.code, 'unsupported_write')
        self.assertFalse(destination.exists())

    def test_reserved_attachment_names_preflight(self):
        for name in ('task.md', 'E-001.md', 'EV-12notes.md', 'D-001.md', 'A-001.md', 'T-001.md'):
            path = 'tasks/T-002/' + name
            request = self.request('record.create', {'record_type': 'attachment', 'owner': {'id': 'T-002'},
                                   'path': path, 'body': '# Notes\n'}, [self.condition(path)])
            result = self.run_request(request, 'rejected')
            self.assertIn('notes.md', result['errors'][0]['message'])
            self.assertFalse((self.root / 'game-workflow' / path).exists())
            self.assertNotIn('receipt', result)


class FeedbackTests(unittest.TestCase):
    def test_progress_fake_clock(self):
        current = [0.0]
        output = io.StringIO()
        reporter = ProgressReporter(output, clock=lambda: current[0])
        reporter.update('Discovering records')
        current[0] = 4.9
        reporter.tick()
        self.assertEqual(output.getvalue(), '')
        current[0] = 5
        reporter.tick()
        reporter.update('Checking source versions')
        current[0] = 14.9
        reporter.tick()
        current[0] = 15
        reporter.tick()
        reporter.close()
        self.assertEqual(len(output.getvalue().splitlines()), 3)
        self.assertIn('Discovering records', output.getvalue())
        self.assertIn('Checking source versions', output.getvalue())
        self.assertIn('finished in 15.0s', output.getvalue())

    def test_missing_frontmatter_explains_filename(self):
        with self.assertRaises(WorkflowError) as raised:
            Document(Path('T-900-design.md'), b'# Work\n', True, 'task', collection_root=Path('.'))
        self.assertIn('formal record filename', str(raised.exception))
        self.assertIn('notes.md', str(raised.exception))


if __name__ == '__main__':
    unittest.main()

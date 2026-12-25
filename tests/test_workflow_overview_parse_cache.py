import os
import shutil
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from overview_actions import CURRENT_PLATFORM, ActionError
from overview_entry import OverviewSession, PreparedEntry, prepare
from overview_sources import SourceError
from test_workflow_overview_entry import free_port
from test_workflow_overview_sources import FIXTURE
from workflow_formats import Document
from workflow_project import ParsedDocumentCache


class OverviewParseCacheTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = (Path(tmp.name) / 'project').resolve()
        shutil.copytree(FIXTURE, self.root)
        result = prepare(Namespace(root=self.root, entry='deliveries/entries/overview',
                                   delivery_root='deliveries', workspace='game-workflow/workspace.yaml',
                                   targets=None, language='en', platform=CURRENT_PLATFORM, port=free_port()))
        self.session = OverviewSession(PreparedEntry(result['entry']))

    def test_refresh_reuses_unchanged_parsing_and_invalidates_by_bytes_and_membership(self):
        calls = []
        def construct(path, *args, **kwargs):
            if 'tasks' in path.parts:
                calls.append(path)
            return Document(path, *args, **kwargs)
        with patch('workflow_project.Document', side_effect=construct):
            first = self.session.refresh()
            task = next(row for row in first['sections']['work'] if row['kind'] == 'task')
            path = self.root / task['path']
            self.assertIn(path, calls)
            calls.clear()
            self.session.refresh()
            self.assertNotIn(path, calls)
            old = path.read_bytes()
            stat = path.stat()
            path.write_bytes(old.replace(b'pause', b'Pause', 1))
            self.assertNotEqual(old, path.read_bytes())
            self.assertEqual(len(old), path.stat().st_size)
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            self.session.refresh()
            self.assertIn(path, calls)
            calls.clear()
            new_path = path.with_name('new-task.md')
            new_path.write_bytes(old)
            added = self.session.refresh()
            self.assertIn(new_path, calls)
            self.assertNotEqual(first['revision'], added['revision'])
            calls.clear()
            new_path.unlink()
            removed = self.session.refresh()
            self.assertNotEqual(added['revision'], removed['revision'])
            renamed = path.with_name('renamed-task.md')
            path.rename(renamed)
            self.session.refresh()
            self.assertIn(renamed, calls)

    def test_workspace_revision_reparses_even_when_file_bytes_do_not_change(self):
        calls = []
        def construct(path, *args, **kwargs):
            if 'tasks' in path.parts:
                calls.append(path)
            return Document(path, *args, **kwargs)
        with patch('workflow_project.Document', side_effect=construct):
            snapshot = self.session.refresh()
            task = next(row for row in snapshot['sections']['work'] if row['kind'] == 'task')
            path = self.root / task['path']
            calls.clear()
            self.session.refresh()
            self.assertNotIn(path, calls)
            workspace = self.root / 'game-workflow/workspace.yaml'
            workspace.write_bytes(workspace.read_bytes() + b'\n# mapping revision\n')
            self.session.refresh()
            self.assertIn(path, calls)

    def test_change_during_composition_preserves_previous_snapshot(self):
        from workflow_read_model import WorkflowReadModel
        old = self.session.refresh()
        task = next(row for row in old['sections']['work'] if row['kind'] == 'task')
        path = self.root / task['path']
        check = WorkflowReadModel._check_model
        def changed(model, candidate):
            path.write_bytes(path.read_bytes() + b'\nDuring refresh')
            return check(model, candidate)
        with patch.object(WorkflowReadModel, '_check_model', changed):
            with self.assertRaises(SourceError):
                self.session.refresh()
        self.assertIs(self.session.snapshot, old)
        with self.assertRaises(SourceError):
            self.session.source(task['id'], old['revision'])

    def test_failed_refresh_does_not_publish_candidate_or_share_mutable_documents(self):
        old = self.session.refresh()
        old_sources = self.session.sources
        task = next(row for row in old['sections']['work'] if row['kind'] == 'task')
        path = self.root / task['path']
        path.write_bytes(path.read_bytes() + b'\nChanged')
        with patch.object(self.session.actions, 'describe', side_effect=ActionError('unavailable', 'failure')):
            with self.assertRaises(ActionError):
                self.session.refresh()
        self.assertIs(self.session.snapshot, old)
        self.assertIs(self.session.sources, old_sources)
        with self.assertRaises(SourceError):
            self.session.source(task['id'], old['revision'])
        updated = self.session.refresh()
        self.assertIn('Changed', self.session.source(task['id'], updated['revision'])['text'])
        cache = self.session._parse_cache
        key = next(iter(cache._items))
        original = cache.get(key)
        original.main.kind = 'tampered'
        self.assertNotEqual(cache.get(key).main.kind, 'tampered')

    def test_cache_bounds(self):
        cache = ParsedDocumentCache(max_entries=1, max_bytes=100000)
        doc = Document(Path('a.md'), b'Hello', False)
        cache.put(('one',), doc)
        cache.put(('two',), doc)
        self.assertEqual(len(cache._items), 1)
        self.assertIsNone(cache.get(('one',)))
        self.assertLessEqual(cache._bytes, cache.max_bytes)
        small = ParsedDocumentCache(max_entries=10, max_bytes=1)
        small.put(('x',), doc)
        self.assertEqual(len(small._items), 0)

if __name__ == '__main__':
    unittest.main()

"""Small projects can register existing originals without a formal workflow."""
from argparse import Namespace
from pathlib import Path
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
sys.path.insert(0, str(PACKAGE / 'scripts'))
from overview_entry import CURRENT_PLATFORM, OverviewSession, PreparedEntry, prepare
from overview_sources import SourceError
from overview_actions import ActionError


class SelectedSources(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.args = Namespace(root=self.root, entry='viewer', delivery_root='deliveries', workspace=None,
                              port=None, language='en', platform=CURRENT_PLATFORM, targets=None,
                              document=['readme.md'], plan=['goals.md'], ledger=['list.txt'])
        (self.root / 'readme.md').write_text('# Prototype\n\nA short crossing.', encoding='utf-8')
        (self.root / 'goals.md').write_text('## Current goal\nCheck the route.\n- [x] Bridge\n- [ ] Pier\n', encoding='utf-8')
        (self.root / 'list.txt').write_text('Archive only', encoding='utf-8')

    def test_selection_is_portable_and_needs_no_services(self):
        before = {f: f.read_bytes() for f in self.root.iterdir()}
        first = prepare(self.args)
        self.assertEqual(first, prepare(self.args))
        self.assertEqual(before, {f: f.read_bytes() for f in self.root.iterdir() if f.is_file()})
        self.assertFalse((self.root / 'game-workflow').exists())
        entry = PreparedEntry(first['entry'])
        self.assertNotIn(str(self.root), entry.mapping.read_text(encoding='utf-8'))
        session = OverviewSession(entry)
        summary = session.overview()
        self.assertEqual(summary['narrative']['objective']['text'], 'Check the route.')
        self.assertEqual(summary['coverage']['originals'], 1)
        self.assertFalse(any(summary['tools'][k] for k in ('play','review','graph')))
        self.assertEqual(len(summary['sections']['design']), 2)
        row = summary['sections']['external_sources'][0]
        self.assertEqual(session.source(row['id'], summary['revision'])['text'], 'Archive only')
        (self.root / 'list.txt').write_text('Another copy', encoding='utf-8')
        with self.assertRaises(SourceError):
            session.source(row['id'], summary['revision'])
        self.assertNotEqual(summary['revision'], session.refresh()['revision'])

    def test_initial_view_and_preference_compatibility(self):
        import json
        entry = PreparedEntry(prepare(self.args)['entry'])
        self.assertEqual(OverviewSession(entry).overview()['defaultView'], 'simple')
        config = json.loads(entry.config_file.read_bytes())
        del config['defaultView']
        entry.config_file.write_text(json.dumps(config), encoding='utf-8')
        self.assertEqual(PreparedEntry(entry.path).default_view, 'full')
        self.assertEqual(PreparedEntry(prepare(self.args)['entry']).default_view, 'full')
        self.args.view = 'simple'
        self.assertEqual(PreparedEntry(prepare(self.args)['entry']).default_view, 'simple')
        self.args.view = 'unknown'
        with self.assertRaises(ActionError):
            prepare(self.args)

    def test_view_only_preparation_keeps_the_saved_sources_and_targets(self):
        import shutil
        shutil.copytree(PACKAGE / 'examples/v1/project/game-workflow', self.root / 'game-workflow')
        self.args.language = 'zh-CN'
        self.args.delivery_root = 'builds'
        self.args.targets = 'targets.json'
        target = self.root / self.args.targets
        target.write_text('{"schema":"gamecaden.overview-targets.v1"}', encoding='utf-8')
        before = PreparedEntry(prepare(self.args)['entry'])
        for name in ('plan', 'document', 'ledger', 'language', 'delivery_root', 'targets'):
            setattr(self.args, name, None)
        self.args.view = 'full'
        after = PreparedEntry(prepare(self.args)['entry'])
        for name in ('mapping', 'language', 'delivery_root', 'declaration', 'declaration_revision', 'port'):
            self.assertEqual(getattr(before, name), getattr(after, name))
        self.assertEqual(after.default_view, 'full')
        self.assertEqual(OverviewSession(after).overview()['narrative']['objective']['text'], 'Check the route.')
        target.write_bytes(target.read_bytes() + b'\n')
        with self.assertRaisesRegex(ActionError, 'declaration changed'):
            prepare(self.args)
        self.assertEqual(PreparedEntry(after.path).config_revision, after.config_revision)
        self.args.workspace = 'game-workflow/workspace.yaml'
        rebound = PreparedEntry(prepare(self.args)['entry'])
        self.assertEqual(rebound.mapping, self.root / self.args.workspace)

    def test_parallel_plans_and_preserved_mapping(self):
        self.args.plan.append('other.md')
        (self.root / 'other.md').write_text('## Current objective\nTry fishing.', encoding='utf-8')
        entry = PreparedEntry(prepare(self.args)['entry'])
        doc = OverviewSession(entry).overview()
        self.assertIsNone(doc['narrative']['objective'])
        self.assertCountEqual([f['text'] for f in doc['narrative']['tracks']], ['Try fishing.', 'Check the route.'])
        self.assertTrue(all(t['source_id'] in {r['id'] for r in doc['sections']['design']}
                            for t in doc['narrative']['tracks']))
        custom = entry.mapping.read_bytes() + b'\n# Keep me\n'
        entry.mapping.write_bytes(custom)
        with self.assertRaises(ActionError):
            prepare(self.args)
        self.assertEqual(custom, entry.mapping.read_bytes())

    def test_bad_selections_leave_no_entry(self):
        for path in ('../missing.md', '.git/data.md', 'goals.md', 'missing.md', 'viewer/entry.md'):
            self.args.document = [path]
            with self.subTest(path=path), self.assertRaises(ActionError):
                prepare(self.args)
        self.args.document = ['readme.md']
        self.args.workspace = 'elsewhere.yaml'
        with self.assertRaises(ActionError):
            prepare(self.args)
        self.assertFalse((self.root / 'viewer').exists())

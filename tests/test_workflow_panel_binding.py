"""Isolated package pin and prepared panel client regression checks."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'plugins/gamecaden'


class PanelBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='gamecaden-binding-')
        cls.base = Path(cls.tmp.name).resolve()
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SOURCE / 'scripts/gamecaden.py'),
                                 'build', '--source', str(SOURCE), '--output', str(cls.base / 'build')],
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            cls.tmp.cleanup()
            raise AssertionError(result.stdout + result.stderr)
        cls.package = cls.base / 'build/plugins/gamecaden'
        cls.inventory = json.loads((cls.package / '.gamecaden-package.json').read_text(encoding='utf-8'))
        cls.script = cls.package / 'scripts/gamecaden_project.py'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.project_temp = tempfile.TemporaryDirectory(prefix='gamecaden-project-')
        self.addCleanup(self.project_temp.cleanup)
        self.root = Path(self.project_temp.name).resolve() / 'project'
        shutil.copytree(SOURCE / 'examples/v1/project', self.root)
        self.pin_path = self.root / 'tools/gamecaden_runtime.json'
        self.pin_path.parent.mkdir(parents=True)
        self.pin = {'plugin_root': str(self.package), 'package_version': self.inventory['version'],
                    'package_digest': self.inventory['digest'], 'python_executable': str(Path(sys.executable).absolute())}
        self.write_pin()
        self.manifest = self.root / 'manifest.json'
        self.manifest.write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1',
            'review': {'id': 'fixture', 'round': 1}, 'items': []}), encoding='utf-8')

    def write_pin(self):
        self.pin_path.write_text(json.dumps(self.pin), encoding='utf-8')

    def call(self, *args, script=None):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(script or self.script),
                               '--root', str(self.root), *map(str, args)], cwd=self.root,
                              capture_output=True, text=True, encoding='utf-8')

    def ok(self, *args):
        result = self.call(*args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def reject(self, *args):
        result = self.call(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def prepare_review(self):
        self.ok('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
        return self.root / 'deliveries/entries/review'

    def prepare_overview(self, targets=None):
        args = ['overview', 'prepare', '--entry', 'deliveries/entries/overview']
        if targets:
            args.extend(['--targets', targets])
        self.ok(*args)
        return self.root / 'deliveries/entries/overview'

    def test_bound_prepare_and_deep_check_detects_replacement_and_stale_client(self):
        review = self.prepare_review()
        identity = {'version': self.inventory['version'], 'digest': self.inventory['digest']}
        self.assertEqual(json.loads((review / 'review-entry.json').read_text(encoding='utf-8'))['toolkit'], identity)
        declaration = self.root / 'targets.json'
        declaration.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': [
            {'id': 'review', 'title': 'Review', 'entry': 'deliveries/entries/review',
             'manifest_sha256': hashlib.sha256((review / 'review-manifest.json').read_bytes()).hexdigest()}]}), encoding='utf-8')
        overview = self.prepare_overview('targets.json')
        self.assertEqual(json.loads((overview / 'overview-entry.json').read_text(encoding='utf-8'))['toolkit'], identity)
        launcher = next(path for path in overview.iterdir() if path.name.startswith('open-project.'))
        self.assertIn(str(Path(sys.executable).absolute()), launcher.read_text(encoding='utf-8'))
        result = json.loads(self.ok('check', '--overview', 'deliveries/entries/overview', '--deep').stdout)
        self.assertEqual(result['reviews'], 1)
        self.assertTrue(result['readOnly'])
        client = review / 'app.mjs'
        original = client.read_bytes()
        client.write_bytes(original + b'\n// replaced\n')
        self.reject('check', '--overview', 'deliveries/entries/overview', '--deep')
        client.write_bytes(original)
        config_path = review / 'review-entry.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['toolkit']['version'] = '0.0.0'
        config_path.write_text(json.dumps(config), encoding='utf-8')
        self.reject('check', '--overview', 'deliveries/entries/overview', '--deep')
        config['toolkit'] = {**identity, 'digest': '0' * 64}
        config_path.write_text(json.dumps(config), encoding='utf-8')
        self.reject('check', '--overview', 'deliveries/entries/overview', '--deep')

    def test_binding_rejects_mismatch_and_modified_package_script_before_write(self):
        self.pin['package_digest'] = '0' * 64
        self.write_pin()
        self.reject('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
        self.assertFalse((self.root / 'deliveries/entries/review').exists())
        self.pin['package_digest'] = self.inventory['digest']
        self.pin['package_version'] = '0.0.0'
        self.write_pin()
        self.reject('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
        self.pin['package_version'] = self.inventory['version']
        self.write_pin()
        inventory_path = self.package / '.gamecaden-package.json'
        original_inventory = inventory_path.read_bytes()
        try:
            altered = json.loads(original_inventory)
            altered['files']['scripts/review_entry.py']['sha256'] = '0' * 64
            inventory_path.write_text(json.dumps(altered), encoding='utf-8')
            self.reject('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
            self.assertFalse((self.root / 'deliveries/entries/review').exists())
        finally:
            inventory_path.write_bytes(original_inventory)
        script = self.package / 'scripts/review_entry.py'
        original = script.read_bytes()
        try:
            script.write_bytes(original + b'\n# modified\n')
            self.reject('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
            self.assertFalse((self.root / 'deliveries/entries/review').exists())
        finally:
            script.write_bytes(original)

    def test_managed_commands_preserve_binding_and_check_extra_launchers(self):
        path = 'deliveries/entries/overview'
        self.ok('overview', 'prepare', '--entry', path, '--keep-running')
        entry = self.root / path
        config = json.loads((entry / 'overview-entry.json').read_bytes())
        self.assertTrue(config['keepRunning'])
        self.assertEqual(len(config['panelLaunchers']), 1)  # No current review.
        for name in config['panelLaunchers']:
            self.assertEqual(Path(name).stem, 'stop-panels')
        status = json.loads(self.ok('overview', 'status', '--entry', path).stdout)
        self.assertEqual(status['reviews'], [])
        self.reject('overview', 'stop', '--entry', '../outside')
        self.reject('overview', 'start', '--entry', path, '--entry', '../outside')
        self.reject('overview', 'open', '--entry', path, '--current-review', '--no-browser')
        self.ok('check', '--overview', path)
        launcher = entry / next(iter(config['panelLaunchers']))
        launcher.write_bytes(b'custom')
        self.reject('check', '--overview', path)
        self.reject('overview', 'prepare', '--entry', path)
        self.assertEqual(launcher.read_bytes(), b'custom')

    def test_pinned_session_opens_only_the_registered_client(self):
        review = self.prepare_review()
        target = {'id': 'current', 'title': 'Current', 'current': True, 'entry': 'deliveries/entries/review',
                  'manifest_sha256': hashlib.sha256((review / 'review-manifest.json').read_bytes()).hexdigest()}
        (self.root / 'targets.json').write_text(json.dumps({
            'schema': 'gamecaden.overview-targets.v1', 'review': [target]}), encoding='utf-8')
        overview = self.prepare_overview('targets.json')
        entry = overview.relative_to(self.root).as_posix()
        try:
            started = json.loads(self.ok('overview', 'start', '--entry', entry).stdout)
            self.assertEqual(started['currentReview']['id'], 'current')
            status = json.loads(self.ok('overview', 'status', '--entry', entry).stdout)
            self.assertEqual(status['overview']['state'], 'running')
            self.assertEqual(status['reviews'][0]['state'], 'running')
            self.assertEqual(status['reviews'][0]['port'], started['currentReview']['port'])
            self.ok('check', '--overview', entry, '--deep')
        finally:
            self.ok('overview', 'stop', '--entry', entry)

    def test_configured_python_and_path_escape(self):
        self.pin['python_executable'] = str(self.root / 'missing-python')
        self.write_pin()
        self.reject('review', 'prepare', '--entry', 'deliveries/entries/review', '--manifest', self.manifest)
        self.pin['python_executable'] = str(Path(sys.executable).absolute())
        self.write_pin()
        self.reject('review', 'prepare', '--entry', '../outside', '--manifest', self.manifest)
        self.reject('check', '--review', '../outside', '--deep')
        self.assertFalse((self.root.parent / 'outside').exists())
        review = self.prepare_review()
        declaration = self.root / 'targets.json'
        declaration.write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1', 'review': [
            {'id': 'review', 'title': 'Review', 'entry': 'deliveries/entries/review',
             'manifest_sha256': hashlib.sha256((review / 'review-manifest.json').read_bytes()).hexdigest()}]}), encoding='utf-8')
        overview = self.prepare_overview('targets.json')
        target_data = json.loads(declaration.read_text(encoding='utf-8'))
        target_data['review'][0]['entry'] = '../outside'
        declaration.write_text(json.dumps(target_data), encoding='utf-8')
        config_path = overview / 'overview-entry.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['targets_revision'] = 'sha256:' + hashlib.sha256(declaration.read_bytes()).hexdigest()
        config_path.write_text(json.dumps(config), encoding='utf-8')
        self.reject('check', '--overview', 'deliveries/entries/overview', '--deep')


    def test_different_installed_package_cannot_prepare_bound_project(self):
        alternative = self.root.parent / 'other-package'
        shutil.copytree(self.package, alternative)
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(alternative / 'scripts/review_entry.py'),
            'prepare', '--root', str(self.root), '--entry', 'deliveries/entries/review', '--manifest', str(self.manifest)],
            cwd=self.root, capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.root / 'deliveries/entries/review').exists())

    def test_refresh_updates_only_stock_code_and_keeps_custom_launcher_and_history(self):
        report = self.root / 'reviews/example/r1/review.md'
        report.parent.mkdir(parents=True)
        report.write_text('# Review\n', encoding='utf-8')
        directory = 'deliveries/entries/review'
        self.manifest.write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1',
            'review': {'id': 'example', 'round': 1, 'baseline': 'first'}, 'items': []}), encoding='utf-8')
        self.ok('review', 'prepare', '--entry', directory, '--report', report, '--manifest', self.manifest)
        entry = self.root / directory
        self.manifest.unlink()
        cfg_file = entry / 'review-entry.json'
        cfg = json.loads(cfg_file.read_bytes())
        cfg.pop('toolkit')
        cfg['reviewGuide'] = {'manifestSha256': cfg['roundFeedback']['manifestSha256'], 'items': {}}
        cfg_file.write_text(json.dumps(cfg), encoding='utf-8')
        before = cfg_file.read_bytes()
        frozen = (entry / 'review-manifest.json').read_bytes()
        launcher = next(entry.glob('open-review.*'))
        launcher.write_bytes(b'project launcher')
        receipt = report.parent / 'feedback.json'
        binding = cfg['roundFeedback']
        receipt.write_text(json.dumps({'schema': 'gamecaden.round-feedback.v1',
            'submissions': [], **{k: binding[k] for k in ('report', 'reportSha256', 'review', 'manifestSha256')}}), encoding='utf-8')
        original_receipt = receipt.read_bytes()
        args = ['review', 'refresh-client', '--entry', directory, '--from-package', self.package]
        preview = json.loads(self.ok(*args).stdout)
        self.assertFalse(preview['applied'])
        self.assertEqual(cfg_file.read_bytes(), before)
        app = entry / 'app.mjs'
        source = app.read_bytes()
        app.write_bytes(source + b'// customized')
        self.reject(*args, '--apply')
        self.assertEqual(cfg_file.read_bytes(), before)
        app.write_bytes(source)
        self.assertTrue(json.loads(self.ok(*args, '--apply').stdout)['applied'])
        current = json.loads(cfg_file.read_bytes())
        self.assertEqual(current.pop('toolkit')['digest'], self.inventory['digest'])
        self.assertEqual(current, cfg)
        self.assertFalse(json.loads(self.ok(*args, '--apply').stdout)['applied'])
        self.assertEqual((entry / 'review-manifest.json').read_bytes(), frozen)
        self.assertEqual(receipt.read_bytes(), original_receipt)
        self.assertEqual(launcher.read_bytes(), b'project launcher')

    def test_unbound_installed_prepare_remains_available(self):
        self.pin_path.unlink()
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(self.package / 'scripts/review_entry.py'),
            'prepare', '--root', str(self.root), '--entry', 'deliveries/entries/review', '--manifest', str(self.manifest)],
            cwd=self.root, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

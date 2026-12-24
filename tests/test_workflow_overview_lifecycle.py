"""Subprocess coverage for managed overview and review listener lifetimes."""
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
SCRIPTS = PACKAGE / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from overview_entry import OverviewServer, OverviewSession, PreparedEntry
from overview_panels import Endpoint


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


class LifecycleTest(unittest.TestCase):
    python = sys.executable

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='gamecaden-lifecycle-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'project'
        shutil.copytree(PACKAGE / 'examples/v1/project', self.root)
        self.overview = self.root / 'deliveries/entries/overview'
        self.ports = [free_port() for _ in range(3)]
        while len(set(self.ports)) < 3:
            self.ports = [free_port() for _ in range(3)]
        self.entries = [self.root / 'deliveries/entries/older', self.root / 'deliveries/entries/current']
        self.addCleanup(self.cleanup_servers)
        for i, entry in enumerate(self.entries):
            source = self.root / f'manifest-{i}.json'
            source.write_text(json.dumps({'schema': 'gamecaden.review-manifest.v1',
                'review': {'id': f'fixture-{i}', 'round': 1}, 'items': []}), encoding='utf-8')
            self.call('review_entry.py', 'prepare', '--root', self.root, '--entry', entry,
                      '--manifest', source, '--port', self.ports[i], '--idle-seconds', 3)
        self.prepare_overview(1)

    def call(self, script, *args, ok=True):
        result = subprocess.run([self.python, '-B', '-X', 'utf8', str(SCRIPTS / script),
                                 *map(str, args)], cwd=self.root, capture_output=True,
                                text=True, encoding='utf-8', timeout=20)
        if ok:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def command(self, action, *args, ok=True):
        return self.call('overview_entry.py', action, '--entry', self.overview, *args, ok=ok)

    def prepare_overview(self, current, keep=False):
        rows = []
        for i, entry in enumerate(self.entries):
            rows.append({'id': f'review-{i}', 'title': f'Review {i}',
                         'entry': entry.relative_to(self.root).as_posix(),
                         'manifest_sha256': hashlib.sha256((entry / 'review-manifest.json').read_bytes()).hexdigest(),
                         'current': i == current})
        (self.root / 'targets.json').write_text(json.dumps({'schema': 'gamecaden.overview-targets.v1',
                                                             'review': rows}), encoding='utf-8')
        extra = ['--keep-running'] if keep else []
        self.call('overview_entry.py', 'prepare', '--root', self.root, '--entry', self.overview,
                  '--targets', 'targets.json', '--port', self.ports[2], *extra)

    def listening(self, port):
        with socket.socket() as sock:
            sock.settimeout(.2)
            return sock.connect_ex(('127.0.0.1', port)) == 0

    def wait_for(self, port, expected, timeout=9):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.listening(port) == expected:
                return
            time.sleep(.1)
        self.fail(f'Port {port} listener did not become {expected}')

    def cleanup_servers(self):
        if self.overview.exists():
            try:
                self.command('stop', ok=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
        # Review services have a short idle timeout and are never killed by PID.
        deadline = time.monotonic() + 9
        while time.monotonic() < deadline and any(self.listening(p) for p in self.ports[:2]):
            time.sleep(.1)

    def protected(self):
        paths = [self.root / 'targets.json', self.overview / 'overview-entry.json']
        for entry in self.entries:
            paths += [entry / 'review-entry.json', entry / 'review-manifest.json']
        paths += list(self.root.rglob('*receipt*')) + list(self.root.rglob('feedback.json'))
        return {path: path.read_bytes() for path in paths if path.is_file()}

    def test_management_requires_exact_instance_and_a_nonbrowser_caller(self):
        entry = PreparedEntry(self.overview)
        server = OverviewServer(OverviewSession(entry))
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        endpoint = Endpoint.overview(entry)
        before = server.last
        info = endpoint.request()
        self.assertEqual(info['state'], 'running')
        self.assertEqual(Endpoint(entry.port, 'other').request()['state'], 'unavailable')
        self.assertEqual(endpoint.request('stop', 'old-instance')['state'], 'unavailable')
        for extra in ({'Origin': f'http://127.0.0.1:{entry.port}'}, {'Sec-Fetch-Site': 'same-origin'}):
            conn = http.client.HTTPConnection('127.0.0.1', entry.port, timeout=3)
            try:
                conn.request('GAMECADEN', '/stop', headers={'X-Gamecaden-Entry': endpoint.key,
                             'X-Gamecaden-Instance': info['instance'], **extra})
                self.assertEqual(conn.getresponse().status, 403)
            finally:
                conn.close()
        self.assertFalse(server.stopping.is_set())
        self.assertEqual(before, server.last)

    def test_unverified_round_is_not_renewed_or_selected_by_order(self):
        entry = PreparedEntry(self.overview)
        path = self.entries[1] / 'review-manifest.json'
        with OverviewServer(OverviewSession(entry)) as server:
            path.write_bytes(path.read_bytes() + b'\n')
            server.maintain(force=True)
            self.assertIn('manifest', server.heartbeat.error)
            self.assertFalse(any(self.listening(port) for port in self.ports[:2]))
            targets = self.root / 'targets.json'
            doc = json.loads(targets.read_bytes())
            doc['review'].append(dict(doc['review'][1], id='duplicate', item='different'))
            targets.write_text(json.dumps(doc), encoding='utf-8')
            result = self.call('overview_entry.py', 'prepare', '--root', self.root, '--entry', self.overview,
                               '--targets', 'targets.json', '--keep-running', ok=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('ambiguous_review', result.stderr)
            server.maintain(force=True)
            self.assertIn('target declaration changed', server.heartbeat.error)
            self.assertFalse(any(self.listening(port) for port in self.ports[:2]))

    def test_managed_lifecycle_and_follow_current(self):
        before = self.protected()
        started = json.loads(self.command('start').stdout)
        self.assertFalse(started['reused'])
        self.assertEqual(started['currentReview'], {'id': 'review-1', 'port': self.ports[1]})
        self.wait_for(self.ports[2], True)
        self.wait_for(self.ports[1], True)
        self.assertFalse(self.listening(self.ports[0]))
        self.assertTrue(json.loads(self.command('start').stdout)['reused'])
        self.command('open', '--keep-running', '--no-browser')
        selected = json.loads(self.command('open', '--current-review', '--no-browser').stdout)
        self.assertIn(f':{self.ports[1]}/deliveries/entries/current/index.html?', selected['url'])
        status = json.loads(self.command('status').stdout)
        self.assertTrue(status['overview']['keepRunning'])
        self.assertEqual([r['state'] for r in status['reviews']], ['stopped', 'running'])
        self.assertNotIn('instance', json.dumps(status))
        change = self.call('overview_entry.py', 'prepare', '--root', self.root, '--entry', self.overview,
                           '--targets', 'targets.json', '--port', free_port(), ok=False)
        self.assertNotEqual(change.returncode, 0)
        self.assertIn('entry_running', change.stderr)
        self.assertEqual(before, self.protected())

        # Opening an older round starts it; repeated passive status must not renew it.
        self.call('review_entry.py', 'open', '--entry', self.entries[0], '--no-browser')
        self.wait_for(self.ports[0], True)
        deadline = time.monotonic() + 7
        while time.monotonic() < deadline and self.listening(self.ports[0]):
            self.command('status')
            time.sleep(.35)
        self.assertFalse(self.listening(self.ports[0]), 'status kept a historical review alive')
        self.assertTrue(self.listening(self.ports[1]))

        self.prepare_overview(0, keep=True)
        after_prepare = self.protected()
        self.wait_for(self.ports[0], True)
        self.wait_for(self.ports[1], False)
        self.assertEqual(after_prepare, self.protected())
        self.command('restart')
        self.wait_for(self.ports[2], True)
        self.wait_for(self.ports[0], True)
        self.command('stop')
        self.command('stop')
        self.wait_for(self.ports[2], False)
        self.wait_for(self.ports[0], False)
        # The persisted prepare option makes an ordinary open managed.
        self.command('open', '--no-browser')
        self.wait_for(self.ports[2], True)
        self.wait_for(self.ports[0], True)
        self.assertEqual(after_prepare, self.protected())

    def test_generated_launchers_and_preserved_port(self):
        self.prepare_overview(1, keep=True)
        self.call('overview_entry.py', 'prepare', '--root', self.root, '--entry', self.overview,
                  '--targets', 'targets.json')
        cfg = json.loads((self.overview / 'overview-entry.json').read_bytes())
        self.assertTrue(cfg['keepRunning'])
        self.assertEqual(cfg['port'], self.ports[2])
        # Exercise the native launchers. Only the request to open a browser is intercepted.
        (self.root / 'sitecustomize.py').write_text(
            "import webbrowser, os, pathlib\n"
            "def record(url):\n"
            "    pathlib.Path(os.environ['TEST_OPENED']).write_text(url, encoding='utf-8')\n"
            "    return True\n"
            "webbrowser.open = record\n", encoding='utf-8')
        opened = self.root / 'opened.txt'
        env = {**os.environ, 'PYTHONPATH': str(self.root), 'TEST_OPENED': str(opened),
               'PYTHONDONTWRITEBYTECODE': '1'}
        for stem in ('open-project', 'open-current-review', 'stop-panels'):
            launcher = next(self.overview.glob(stem + '.*'))
            command = ([os.environ['COMSPEC'], '/D', '/V:ON', '/C', launcher.name] if os.name == 'nt'
                       else [str(launcher)])
            proc = subprocess.run(command, cwd=self.overview, env=env, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=25,
                                  creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            if stem == 'stop-panels':
                self.assertFalse(opened.exists())
            else:
                result = json.loads(proc.stdout)
                self.assertEqual(result['reused'], stem == 'open-current-review')
                self.assertEqual(opened.read_text(encoding='utf-8'), result['url'])
                self.assertTrue(result['keepRunning'])
                opened.unlink()
        for port in self.ports:
            self.wait_for(port, False)

    def foreign_listener(self, port):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
            def log_message(self, *_):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)

    def test_foreign_listener_is_never_stopped(self):
        self.foreign_listener(self.ports[2])
        self.assertNotEqual(self.command('start', ok=False).returncode, 0)
        self.assertNotEqual(self.command('stop', ok=False).returncode, 0)
        self.assertTrue(self.listening(self.ports[2]))
        self.assertFalse(any(self.listening(p) for p in self.ports[:2]))

    def test_conflicting_review_port_does_not_block_overview(self):
        self.foreign_listener(self.ports[0])
        self.command('start')
        restarted = json.loads(self.command('restart').stdout)
        self.assertEqual([r['id'] for r in restarted['skippedReviews']], ['review-0'])
        self.assertEqual(restarted['currentReview']['id'], 'review-1')
        self.prepare_overview(0, keep=True)
        result = json.loads(self.command('open', '--no-browser').stdout)
        self.assertIn('unavailable', result['reviewError'])
        self.assertIsNone(result['currentReview'])
        self.assertNotEqual(self.command('start', ok=False).returncode, 0)
        self.assertNotEqual(self.command('open', '--current-review', '--no-browser', ok=False).returncode, 0)
        conn = http.client.HTTPConnection('127.0.0.1', self.ports[2], timeout=3)
        try:
            conn.request('GET', '/')
            self.assertEqual(conn.getresponse().status, 200)
        finally:
            conn.close()
        self.assertTrue(self.listening(self.ports[0]))


if __name__ == '__main__':
    unittest.main()

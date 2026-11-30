#!/usr/bin/env python3
"""Prepare and serve an optional local review entry; never updates project sources."""
import argparse
import hashlib
import http.server
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import http.client
import webbrowser

CONFIG = 'review-entry.json'
MANIFEST = 'review-manifest.json'
HELPER = 'review_entry.py'
MODULE_TYPES = {'.mjs': 'text/javascript', '.js': 'text/javascript'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_manifest(path):
    return validate_manifest(json.loads(path.read_text(encoding='utf-8')))


def validate_manifest(data):
    if not isinstance(data, dict) or data.get('schema') != 'gamecaden.review-manifest.v1' or not isinstance(data.get('items'), list):
        raise ValueError('invalid manifest schema or items')
    if not isinstance(data.get('review'), dict) or not isinstance(data['review'].get('id'), str) or not data['review']['id']:
        raise ValueError('missing review id')
    ids = set()
    for item in data['items']:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'] or item['id'] in ids:
            raise ValueError('missing or duplicate item id')
        ids.add(item['id'])
        refs = item.get('refs', [])
        if not isinstance(refs, list) or any(not isinstance(ref, dict) for ref in refs):
            raise ValueError('invalid item references: ' + item['id'])
        primary = [ref for ref in refs if ref.get('primary') is True]
        if any('primary' in ref and type(ref['primary']) is not bool for ref in refs) or len(primary) > 1:
            raise ValueError('invalid primary reference: ' + item['id'])
        if primary:
            url = primary[0].get('url')
            try:
                if not isinstance(url, str) or not url or re.search(r'[\s\\\x00-\x1f\x7f]', url) or url.startswith('//'):
                    raise ValueError('invalid URL')
                parsed = urllib.parse.urlsplit(url)
                if parsed.scheme and (parsed.scheme.lower() not in ('http', 'https') or not re.match(r'^https?://', url, re.I) or not parsed.hostname):
                    raise ValueError('invalid URL')
                if parsed.hostname and ('%' in parsed.hostname or any(c in parsed.hostname for c in '<>^|')):
                    raise ValueError('invalid hostname')
                _ = parsed.port
            except ValueError:
                raise ValueError('invalid primary reference URL: ' + item['id'])
        candidates = item.get('candidates')
        if not isinstance(candidates, list) or not candidates:
            raise ValueError('missing candidates: ' + item['id'])
        candidate_ids = set()
        for c in candidates:
            if not isinstance(c, dict) or not isinstance(c.get('id'), str) or not c['id'] or c['id'] in candidate_ids or not isinstance(c.get('media'), dict) or not c['media'].get('kind'):
                raise ValueError('invalid or duplicate candidate: ' + item['id'])
            candidate_ids.add(c['id'])
    entry = data['review'].get('entry')
    if entry is not None:
        if not isinstance(entry, dict) or not isinstance(entry.get('item'), str) or not entry['item']:
            raise ValueError('invalid review entry item')
        item = next((item for item in data['items'] if item['id'] == entry['item']), None)
        if item is None:
            raise ValueError('review entry item unavailable')
        if 'candidate' in entry and (not isinstance(entry['candidate'], str) or not any(c['id'] == entry['candidate'] for c in item['candidates'])):
            raise ValueError('review entry candidate unavailable')
    elif 'entry' in data['review']:
        raise ValueError('invalid review entry item')
    return data


def inside(root, path):
    path = path.resolve()
    if not path.is_relative_to(root):
        raise ValueError('path escapes project boundary')
    return path


def urls(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'source':
                continue
            if isinstance(item, str) and (key == 'url' or key == 'poster' or key.endswith('Url')):
                yield item
            else:
                yield from urls(item)
    elif isinstance(value, list):
        for item in value:
            yield from urls(item)


def url_path(url, root, entry, port=None):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme or parsed.netloc) and not (port and parsed.scheme == 'http' and parsed.netloc == '127.0.0.1:%d' % port):
        raise ValueError('non-local URL')
    # Query/fragment affect the browser URL, not the local file boundary or bytes.
    if '\\' in parsed.path:
        raise ValueError('non-local URL')
    path = urllib.parse.unquote(parsed.path)
    if '\\' in path or '\x00' in path:
        raise ValueError('invalid URL path')
    return inside(root, root / path.lstrip('/') if path.startswith('/') else entry / path)



def rebase_urls(value, source_dir, entry, root):
    """Keep local manifest URLs pointed at the same project files after copying."""
    if isinstance(value, list):
        return [rebase_urls(item, source_dir, entry, root) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        if key == 'source':
            result[key] = item
        elif isinstance(item, str) and (key == 'url' or key == 'poster' or key.endswith('Url')):
            parts = urllib.parse.urlsplit(item)
            if parts.scheme or parts.netloc or parts.path.startswith('/') or not parts.path:
                result[key] = item
            else:
                decoded = urllib.parse.unquote(parts.path)
                if '\\' in decoded or '\x00' in decoded:
                    raise ValueError('invalid URL path')
                target = inside(root, source_dir / decoded)
                relative = Path(os.path.relpath(target, entry)).as_posix()
                result[key] = urllib.parse.urlunsplit(('', '', urllib.parse.quote(relative, safe='/'), parts.query, parts.fragment))
        else:
            result[key] = rebase_urls(item, source_dir, entry, root)
    return result

def load_config(entry):
    config, root, _ = read_config(entry)
    return config, root


def read_config(entry, expected=None):
    raw = (entry / CONFIG).read_bytes()
    sha = digest(raw)
    if expected is not None and sha != expected:
        raise ValueError('the prepared review configuration changed')
    config = json.loads(raw)
    root = Path(config['root']).resolve()
    if inside(root, entry) != entry.resolve():
        raise ValueError('invalid entry')
    return config, root, sha


def prepare(args):
    root = Path(args.root).resolve(strict=True)
    entry = inside(root, root / args.entry)
    manifest = inside(root, Path(args.manifest).resolve(strict=True))
    manifest_data = read_manifest(manifest)
    kit = Path(__file__).resolve().parent.parent / 'panels' / 'review-kit'
    if not kit.is_dir():
        raise ValueError('prepare must run from the installed Gamecaden package')
    kit = kit.resolve()
    if entry == kit or entry.is_relative_to(kit) or kit.is_relative_to(entry) or (entry / HELPER).resolve() == Path(__file__).resolve():
        raise ValueError('entry must not overlap the package kit or helper')
    entry.mkdir(parents=True, exist_ok=True)
    for child in kit.iterdir():
        if child.name == 'README.md':
            continue
        target = inside(root, entry / child.name)
        if child.is_dir():
            for source in child.rglob('*'):
                inside(root, target / source.relative_to(child))
            shutil.copytree(child, target, dirs_exist_ok=True)
        else:
            shutil.copy2(child, target)
    if manifest != entry / MANIFEST:
        rebased = rebase_urls(manifest_data, manifest.parent, entry, root)
        (entry / MANIFEST).write_text(json.dumps(rebased, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copy2(__file__, entry / HELPER)
    identity = digest((str(root) + '\n' + str(entry)).encode())
    port = args.port or (20000 + int(identity[:8], 16) % 30000)
    config = {'version': 1, 'root': str(root), 'entry': str(entry), 'python': sys.executable, 'port': port, 'idleSeconds': args.idle_seconds, 'kitFiles': [p.relative_to(kit).as_posix() for p in kit.rglob('*') if p.is_file() and p.name != 'README.md']}
    config['identity'] = digest(json.dumps({'root': str(root), 'entry': str(entry), 'port': port}, sort_keys=True).encode())
    (entry / CONFIG).write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    if args.platform == 'windows':
        (entry / 'open-review.cmd').write_text('@echo off\r\n"' + sys.executable + '" "%~dp0review_entry.py" open --entry "%~dp0"\r\n', encoding='utf-8')
    else:
        import shlex
        launcher = entry / 'open-review.command'
        launcher.write_text('#!/bin/sh\nexec ' + shlex.quote(sys.executable) + ' "$(dirname "$0")/review_entry.py" open --entry "$(dirname "$0")"\n', encoding='utf-8')
        launcher.chmod(0o755)
    print(json.dumps({'entry': str(entry), 'port': port}))


def allowed(root, entry, config=None):
    if config is None:
        config, _ = load_config(entry)
    return set(AllowedCache(root, entry).index(read_manifest(entry / MANIFEST), config))


class AllowedCache:
    """Cache manifest parsing and URL indexing, never a permanent path grant."""
    def __init__(self, root, entry):
        self.root, self.entry = root, entry
        self.lock = threading.Lock()
        self.key = None
        self.paths = {}

    def index(self, manifest, config):
        paths = {}
        sources = [('file', MANIFEST)] + [('file', name) for name in config.get('kitFiles', [])]
        sources += [('url', url) for url in set(urls(manifest))]
        for kind, value in sources:
            try:
                path = self._resolve(kind, value)
                if path is not None:
                    paths.setdefault(path, []).append((kind, value))
            except ValueError:
                if kind == 'file':
                    raise
        return paths

    def _resolve(self, kind, value):
        if kind == 'file':
            return inside(self.root, self.entry / value)
        path = url_path(value, self.root, self.entry)
        if path.name not in {CONFIG, HELPER, 'open-review.cmd', 'open-review.command'}:
            return path
        return None

    def contains(self, target, config):
        # Compare bytes, not metadata: same-size edits with restored timestamps
        # must take effect on the next request. The lock also serializes rebuilds.
        with self.lock:
            raw = (self.entry / MANIFEST).read_bytes()
            key = (raw, tuple(config.get('kitFiles', [])))
            if key != self.key:
                manifest = validate_manifest(json.loads(raw.decode('utf-8')))
                paths = self.index(manifest, config)
                self.key, self.paths = key, paths
                return target in paths
            sources = self.paths.get(target, ())
            for kind, value in sources:
                try:
                    if self._resolve(kind, value) == target:
                        return True
                except ValueError:
                    pass
            # A symlink may now point at a new target without changing the JSON.
            manifest = validate_manifest(json.loads(raw.decode('utf-8')))
            self.paths = self.index(manifest, config)
            return target in self.paths


def serve(entry, expected=None):
    config, root, _ = read_config(entry, expected)
    allowed_cache = AllowedCache(root, entry)
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            authority = self.headers.get('Host')
            port = config['port']
            if (self.headers.get_all('Host') != [authority]
                    or authority not in {f'127.0.0.1:{port}', f'localhost:{port}'}
                    or self.headers.get('Origin', 'http://' + authority) != 'http://' + authority
                    or self.headers.get('Sec-Fetch-Site') == 'cross-site'):
                self.send_error(403)
                return
            self.server.last = time.monotonic()
            try:
                current, current_root, config_sha = read_config(entry)
                if current_root != root or any(current[key] != config[key] for key in ('entry', 'port', 'identity')):
                    raise ValueError('review service binding changed')
                if self.path == '/favicon.ico':
                    self.send_response(204); self.end_headers(); return
                if self.path == '/__review_health__':
                    payload = json.dumps({'identity': config['identity'], 'configSha256': config_sha}).encode()
                    self.send_response(200); self.end_headers(); self.wfile.write(payload); return
                parsed = urllib.parse.urlsplit(self.path)
                decoded = urllib.parse.unquote(parsed.path)
                if '\\' in decoded or '\x00' in decoded:
                    raise ValueError('invalid path')
                target = inside(root, root / decoded.lstrip('/'))
                if not allowed_cache.contains(target, current) or not target.is_file():
                    raise ValueError('not available')
                payload = target.read_bytes()
                self.send_response(200)
                # Windows file associations can label module scripts as plain text.
                content_type = MODULE_TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0]
                self.send_header('Content-Type', content_type or 'application/octet-stream')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.end_headers(); self.wfile.write(payload)
            except (ValueError, OSError, KeyError, TypeError):
                self.send_error(404)
    class Server(http.server.ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True
    with Server(('127.0.0.1', config['port']), Handler) as server:
        server.timeout = 1
        server.last = time.monotonic()
        while time.monotonic() - server.last < config['idleSeconds']:
            server.handle_request()


def health(config, config_sha=None):
    conn = http.client.HTTPConnection('127.0.0.1', config['port'], timeout=.5)
    try:
        conn.request('GET', '/__review_health__')
        response = conn.getresponse()
        data = json.loads(response.read(4096)) if response.status == 200 else None
        return (isinstance(data, dict) and data.get('identity') == config['identity'] and
                (config_sha is None or data.get('configSha256') == config_sha))
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def bounded_project_file(root, path, limit):
    """Read only physical project files, rejecting symlinks and junctions."""
    root = root.resolve(strict=True)
    path = Path(path)
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink() or current.is_junction():
            raise ValueError('linked project path')
    if current.resolve(strict=True) != current:
        raise ValueError('invalid project path')
    with current.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('project file exceeds limit')
    return data


def overview_selection(entry):
    """Reuse only an exact, revision-bound sibling overview current target."""
    try:
        entry = Path(entry).absolute()
        # Validate the path from its volume before trusting the declared project root.
        config_bytes = bounded_project_file(Path(entry.anchor), entry / CONFIG, 65536)
        config = json.loads(config_bytes)
        declared_root = Path(config['root']).absolute()
        root = declared_root.resolve(strict=True)
        if declared_root != root:
            return None
        if bounded_project_file(root, entry / CONFIG, 65536) != config_bytes:
            return None
        raw_manifest = bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024)
        manifest = validate_manifest(json.loads(raw_manifest))
        if 'entry' in manifest['review']:
            return None
        overview = entry.parent / 'overview'
        raw_config = bounded_project_file(root, overview / 'overview-entry.json', 65536)
        if len(raw_config) > 65536:
            return None
        prepared = json.loads(raw_config)
        if (prepared.get('schema') != 'gamecaden.overview-entry.v1' or
            Path(prepared['root']).resolve(strict=True) != root or
            root / prepared['entry'] != overview or not prepared.get('targets')):
            return None
        target_path = root / prepared['targets']
        if Path(prepared['targets']).is_absolute() or '..' in Path(prepared['targets']).parts:
            return None
        raw = bounded_project_file(root, target_path, 8 * 1024 * 1024)
        if prepared.get('targets_revision') != 'sha256:' + digest(raw):
            return None
        targets = json.loads(raw.decode('utf-8-sig'))
        if targets.get('schema') != 'gamecaden.overview-targets.v1' or not isinstance(targets.get('review', []), list):
            return None
        rows = [row for row in targets['review'] if isinstance(row, dict) and row.get('current') is True]
        if len(rows) != 1:
            return None
        row = rows[0]
        if (not isinstance(row.get('entry'), str) or root / row['entry'] != entry or
            row.get('manifest_sha256') != digest(raw_manifest) or not isinstance(row.get('item'), str)):
            return None
        item = next((item for item in manifest['items'] if item['id'] == row['item']), None)
        if not item or ('candidate' in row and not any(c['id'] == row['candidate'] for c in item['candidates'])):
            return None
        if (bounded_project_file(root, overview / 'overview-entry.json', 65536) != raw_config or
            bounded_project_file(root, target_path, 8 * 1024 * 1024) != raw or
            bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024) != raw_manifest or
            bounded_project_file(root, entry / CONFIG, 65536) != config_bytes):
            return None
        return row, digest(raw_manifest)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def open_entry(entry, no_browser):
    result = ensure_entry(entry)
    selection = overview_selection(entry)
    if selection:
        row, sha = selection
        fragment = {'item': row['item']}
        if 'candidate' in row:
            fragment['candidate'] = row['candidate']
        result['url'] += '?' + urllib.parse.urlencode({'manifestSha256': sha}) + '#' + urllib.parse.urlencode(fragment)
    if not no_browser:
        webbrowser.open(result['url'])
    print(json.dumps(result))


def ensure_entry(entry, python=None, expected_config=None):
    """Start or reuse a prepared review service without opening a browser."""
    config, root, config_sha = read_config(entry, expected_config)
    read_manifest(entry / MANIFEST)
    reused = health(config, config_sha)
    if not reused:
        flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        helper = Path(__file__).resolve()
        subprocess.Popen([python or config['python'], str(helper), 'serve', '--entry', str(entry), '--config-sha256', config_sha], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, start_new_session=True)
        for _ in range(50):
            if health(config, config_sha):
                break
            time.sleep(.1)
        else:
            raise ValueError('port unavailable or review service failed; no foreign process was stopped')
    url = 'http://127.0.0.1:%d/%s/index.html' % (config['port'], urllib.parse.quote(entry.relative_to(root).as_posix(), safe='/'))
    return {'url': url, 'reused': reused}


def preflight(entry, feedback_path):
    config, root = load_config(entry)
    manifest_path = entry / MANIFEST
    manifest = read_manifest(manifest_path)
    feedback = json.loads(feedback_path.read_text(encoding='utf-8'))
    if not isinstance(feedback, dict) or feedback.get('schema') != 'gamecaden.review-feedback.v1' or feedback.get('writtenBack') is not False or not isinstance(feedback.get('entries'), list):
        raise ValueError('invalid feedback envelope')
    baseline = digest(manifest_path.read_bytes())
    items = {item['id']: item for item in manifest['items']}
    output = {'writtenBack': False, 'manifestSha256': baseline, 'eligible': [], 'problems': []}
    for row in feedback['entries']:
        problems = []
        if not isinstance(row, dict):
            output['problems'].append({'itemId': None, 'problems': ['invalid row']}); continue
        item = items.get(row.get('itemId'))
        candidate = next((c for c in item['candidates'] if c['id'] == row.get('candidateId')), None) if item else None
        if feedback.get('manifestSha256') != baseline or row.get('decisionManifestSha256') != baseline: problems.append('manifest baseline changed')
        if not candidate: problems.append('candidate identity missing or changed')
        if row.get('stale') is not False: problems.append('stale or missing stale state')
        if row.get('decision') not in ('accept', 'revise', 'reject'): problems.append('missing decision')
        if not isinstance(row.get('reviewDigest'), str) or not re.fullmatch(r'review:[0-9a-f]{64}', row['reviewDigest']) or row.get('digest') != row.get('reviewDigest'): problems.append('invalid review identity')
        if candidate:
            source = candidate.get('source')
            if not isinstance(source, dict) or row.get('source') != source or not source.get('path') or not source.get('sha256'):
                problems.append('original source reference or version hash missing or changed')
            else:
                try:
                    source_path = inside(root, root / source['path'])
                    if digest(source_path.read_bytes()) != source['sha256'].lower(): problems.append('original source version hash changed')
                except (ValueError, OSError, TypeError, AttributeError): problems.append('original source unavailable')
        verification = row.get('verification')
        if not isinstance(verification, dict) or verification.get('state') != 'bound' or not isinstance(verification.get('files'), list):
            problems.append('verification pending, failed, unbound, or invalid')
        else:
            files = verification['files']
            declared = set(urls(candidate['media'])) if candidate else set()
            verified = set()
            for f in files:
                try:
                    if not isinstance(f, dict) or not isinstance(f.get('url'), str) or not f.get('role'): raise ValueError('invalid verification file')
                    path = url_path(f['url'], root, entry, config['port'])
                    actual = digest(path.read_bytes())
                    if f.get('actualSha256') != actual or (f.get('expectedSha256') and f['expectedSha256'].lower() != actual): raise ValueError('dependency hash changed')
                    verified.add(path)
                except (OSError, ValueError) as exc:
                    problems.append('dependency: ' + str(exc))
            for url in declared:
                try:
                    if url_path(url, root, entry) not in verified: problems.append('dependency not verified: ' + url)
                except ValueError:
                    problems.append('dependency outside project: ' + url)
        if candidate:
            media = candidate['media']
            bindings = [(media.get('url'), candidate.get('sha256') or media.get('sha256')), (media.get('normalUrl'), media.get('normalSha256'))]
            bindings += [(f.get('url'), f.get('sha256')) for f in media.get('files', []) + media.get('layers', []) if isinstance(f, dict)]
            for url, expected in bindings:
                if url and expected:
                    try:
                        if digest(url_path(url, root, entry).read_bytes()) != expected.lower(): problems.append('manifest dependency hash changed: ' + url)
                    except (ValueError, OSError, AttributeError): problems.append('manifest dependency unavailable: ' + str(url))
        target = {'itemId': row.get('itemId'), 'candidateId': row.get('candidateId')}
        if problems:
            output['problems'].append({**target, 'problems': problems})
        else:
            output['eligible'].append(target)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return bool(output['problems'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command', required=True)
    prep = subs.add_parser('prepare')
    prep.add_argument('--root', required=True); prep.add_argument('--entry', default='deliveries/entries/review'); prep.add_argument('--manifest', required=True)
    prep.add_argument('--platform', choices=['windows', 'posix'], default='windows' if os.name == 'nt' else 'posix')
    prep.add_argument('--port', type=int); prep.add_argument('--idle-seconds', type=int, default=900)
    for name in ('open', 'serve', 'preflight'):
        sub = subs.add_parser(name); sub.add_argument('--entry', required=True)
        if name == 'open': sub.add_argument('--no-browser', action='store_true')
        if name == 'serve': sub.add_argument('--config-sha256')
        if name == 'preflight': sub.add_argument('--feedback', required=True)
    args = p.parse_args()
    try:
        if args.command == 'prepare':
            if args.port is not None and not 1 <= args.port <= 65535 or args.idle_seconds < 1: raise ValueError('invalid port or idle timeout')
            prepare(args)
        elif args.command == 'open': open_entry(Path(args.entry).resolve(), args.no_browser)
        elif args.command == 'serve': serve(Path(args.entry).resolve(), args.config_sha256)
        else: return int(preflight(Path(args.entry).resolve(), Path(args.feedback)))
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr); return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())

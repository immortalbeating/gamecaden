#!/usr/bin/env python3
"""Prepare and serve an optional local review entry; never updates project sources."""
import argparse
import contextlib
import secrets
import tempfile
import hashlib
import http.server
import json
import math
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

if __name__ == '__main__':
    sys.dont_write_bytecode = True

CONFIG = 'review-entry.json'
MANIFEST = 'review-manifest.json'
HELPER = 'review_entry.py'
CONTENT_TYPES = {
    '.mjs': 'text/javascript', '.js': 'text/javascript',
    '.md': 'text/plain; charset=utf-8', '.markdown': 'text/plain; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_manifest(path):
    return validate_manifest(json.loads(path.read_text(encoding='utf-8')))


EVIDENCE_LIMIT = 8 * 1024 * 1024


def round_number(value):
    match = re.fullmatch(r'r?([1-9][0-9]{0,8})', str(value))
    if not match:
        raise ValueError('Linked reviews require numbered rounds.')
    return int(match[1])


def validate_cycle(cycle, review):
    """Navigation and context are separate from decisions and acceptance."""
    basic = {'subject', 'type', 'focus'}
    history = {'previousRound', 'previousItem', 'feedback', 'change'}
    if (not isinstance(cycle, dict) or not {'subject', 'type'} <= cycle.keys()
            or any(not isinstance(value, str) or not value.strip() or len(value) > 2048 for value in cycle.values())):
        raise ValueError('Invalid review cycle.')
    if cycle['type'] in ('initial', 'consolidated') and cycle.keys() <= basic:
        return
    if (cycle['type'] not in ('revision', 'extension') or not history <= cycle.keys() or 'focus' not in cycle
            or cycle.keys() - basic - history - {'previousManifestSha256'}
            or not re.fullmatch(r'r[1-9][0-9]{0,8}', cycle['previousRound'])
            or round_number(cycle['previousRound']) >= round_number(review.get('round'))
            or ('previousManifestSha256' in cycle and not re.fullmatch('[a-f0-9]{64}', cycle['previousManifestSha256']))):
        raise ValueError('Invalid or incomplete review cycle. Link one earlier round and item.')


def previous_item(cycle, review, previous):
    if (previous['review']['id'] != review['id'] or
            round_number(previous['review'].get('round')) != round_number(cycle['previousRound'])):
        raise ValueError('The previous review scope or round differs.')
    item = next((row for row in previous['items'] if row['id'] == cycle['previousItem']), None)
    if not item or item.get('reviewCycle', {}).get('subject', cycle['subject']) != cycle['subject']:
        raise ValueError('The previous review item or stable subject differs.')
    return item


def bind_cycles(root, entry, manifest):
    """Read each explicitly referenced sibling once, never traverse the historical catalog."""
    loaded = {}
    for item in manifest['items']:
        cycle = item.get('reviewCycle')
        if not cycle or 'previousRound' not in cycle:
            continue
        name = cycle['previousRound']
        if name not in loaded:
            sibling = entry.parent / name
            raw = bounded_project_file(root, sibling / MANIFEST, 8 * 1024 * 1024)
            cfg = json.loads(bounded_project_file(root, sibling / CONFIG, 65536))
            if Path(cfg['entry']) != sibling or Path(cfg['root']) != root:
                raise ValueError('The previous review belongs to another location.')
            if cfg.get('roundFeedback'):
                binding = cfg['roundFeedback']
                if (binding['manifestSha256'] != digest(raw) or binding['reportSha256'] !=
                        digest(bounded_project_file(root, registered_path(root, binding['report']), 2 * 1024 * 1024))):
                    raise ValueError('The previous review changed.')
            loaded[name] = digest(raw), validate_manifest(json.loads(raw))
        sha, previous = loaded[name]
        previous_item(cycle, manifest['review'], previous)
        if cycle.get('previousManifestSha256', sha) != sha:
            raise ValueError('The previous review manifest changed.')
        cycle['previousManifestSha256'] = sha


def review_cycles(manifest, config, manifest_sha):
    """A local guide can annotate a frozen round without changing its reviewed bytes."""
    cycles = {item['id']: item['reviewCycle'] for item in manifest['items'] if 'reviewCycle' in item}
    guide = config.get('reviewGuide')
    if guide and isinstance(guide, dict) and guide.get('manifestSha256') == manifest_sha:
        labels = {item['id'] for item in manifest['items']}
        for key, cycle in guide['items'].items():
            if key in labels and key not in cycles:
                validate_cycle(cycle, manifest['review'])
                cycles[key] = cycle
    return cycles


def validate_request(item):
    """Only explicit, scoped requests describe work owed by a reviewer."""
    if 'reviewRequest' not in item:
        return
    request = item['reviewRequest']
    if (not isinstance(request, dict) or request.keys() - {'kind', 'topic', 'blocks', 'batch', 'batchId'}
            or request.get('kind') not in ('decision', 'experience', 'recheck', 'delegated', 'reference')
            or any(not isinstance(v, str) or not v.strip() for v in request.values())
            or (request['kind'] == 'reference') != (item.get('reviewPolicy') == 'reference')
            or ('blocks' in request and request['kind'] in ('delegated', 'reference'))
            or ('batch' in request) != ('batchId' in request)
            or ('batch' in request and (request['kind'] != 'decision' or 'topic' not in request))):
        raise ValueError('invalid review request: ' + item['id'])


def validate_response(response, candidates):
    if not isinstance(response, dict) or set(response) - {'mode', 'choices', 'recommended', 'min', 'max', 'exclusive', 'rows'}:
        raise ValueError('invalid question response')
    mode = response.get('mode')
    if mode not in ('confirm', 'single', 'multiple', 'checklist', 'open'):
        raise ValueError('invalid response mode')
    choices = response.get('choices', [])
    rows = response.get('rows', [])
    if not isinstance(choices, list) or not isinstance(rows, list):
        raise ValueError('invalid response choices or rows')
    if mode in ('single', 'multiple'):
        if not choices or rows:
            raise ValueError('choice response requires choices')
    elif choices or (rows and mode != 'checklist'):
        raise ValueError('response fields incompatible with mode')
    if mode == 'checklist' and not rows:
        raise ValueError('checklist requires rows')
    ids = set()
    for choice in choices:
        if (not isinstance(choice, dict) or set(choice) - {'id', 'label', 'detail', 'candidate'}
                or not all(isinstance(choice.get(k), str) and choice[k].strip() for k in ('id', 'label'))
                or ('detail' in choice and not isinstance(choice['detail'], str)) or choice['id'] in ids
                or ('candidate' in choice and (not isinstance(choice['candidate'], str) or choice['candidate'] not in candidates))):
            raise ValueError('invalid response choice or candidate')
        ids.add(choice['id'])
    row_ids = set()
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {'id', 'label', 'before', 'after'}
                or any(not isinstance(row.get(k), str) for k in ('id', 'label', 'before', 'after'))
                or not row['id'].strip() or not row['label'].strip() or row['id'] in row_ids):
            raise ValueError('invalid checklist row')
        row_ids.add(row['id'])
    for key in ('recommended', 'exclusive'):
        if key in response:
            values = response[key]
            if mode not in ('single', 'multiple') or not isinstance(values, list) or any(not isinstance(v, str) or v not in ids for v in values) or len(values) != len(set(values)):
                raise ValueError('invalid response ' + key)
    for key in ('min', 'max'):
        if key in response and (mode not in ('single', 'multiple') or type(response[key]) is not int or not 1 <= response[key] <= len(ids)):
            raise ValueError('invalid response ' + key)
    minimum, maximum = response.get('min', 1), response.get('max', 1 if mode == 'single' else len(ids))
    if mode in ('single', 'multiple'):
        recommended, exclusive = response.get('recommended', []), set(response.get('exclusive', []))
        if (minimum > maximum or (mode == 'single' and maximum > 1) or
                (minimum > 1 and exclusive) or len(recommended) > maximum or
                (len(recommended) > 1 and exclusive.intersection(recommended))):
            raise ValueError('invalid response selection bounds')


def validate_manifest(data, defer_entry=False):
    if not isinstance(data, dict) or data.get('schema') != 'gamecaden.review-manifest.v1' or not isinstance(data.get('items'), list):
        raise ValueError('invalid manifest schema or items')
    if not isinstance(data.get('review'), dict) or not isinstance(data['review'].get('id'), str) or not data['review']['id']:
        raise ValueError('missing review id')
    ids = set()
    for item in data['items']:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'] or item['id'] in ids:
            raise ValueError('missing or duplicate item id')
        ids.add(item['id'])
        if 'reviewPolicy' in item and item['reviewPolicy'] != 'reference':
            raise ValueError('invalid review policy: ' + item['id'])
        validate_request(item)
        if 'reviewCycle' in item:
            validate_cycle(item['reviewCycle'], data['review'])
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
        question = item.get('question')
        if question is not None:
            for ref in refs:
                if 'sha256' in ref and 'url' in ref and (not isinstance(ref['sha256'], str)
                                        or not re.fullmatch(r'[0-9a-fA-F]{64}', ref['sha256'])
                                        or not isinstance(ref.get('url'), str) or not ref['url']):
                    raise ValueError('invalid question evidence binding: ' + item['id'])
            if not isinstance(question, dict) or not isinstance(question.get('position'), str) or not isinstance(question.get('impact'), str) or not isinstance(question.get('options'), list) or any(not isinstance(o, str) or not o for o in question['options']) or len(set(question['options'])) != len(question['options']):
                raise ValueError('invalid question: ' + item['id'])
        candidates = item.get('candidates')
        if question is None and (not isinstance(candidates, list) or not candidates):
            raise ValueError('missing candidates: ' + item['id'])
        if candidates is not None and (not isinstance(candidates, list) or not candidates):
            raise ValueError('invalid candidates: ' + item['id'])
        candidate_ids = set()
        for c in candidates or []:
            if not isinstance(c, dict) or not isinstance(c.get('id'), str) or not c['id'] or c['id'] in candidate_ids or not isinstance(c.get('media'), dict) or not c['media'].get('kind'):
                raise ValueError('invalid or duplicate candidate: ' + item['id'])
            if 'reviewPolicy' in c and (c['reviewPolicy'] != 'reference' or question is not None):
                raise ValueError('invalid comparison candidate policy: ' + item['id'])
            if 'stream' in c['media'] and (c['media']['kind'] != 'video' or type(c['media']['stream']) is not bool):
                raise ValueError('stream is only supported for video: ' + item['id'])
            candidate_ids.add(c['id'])
        if (candidates and item.get('reviewPolicy') != 'reference'
                and all(c.get('reviewPolicy') == 'reference' for c in candidates)):
            raise ValueError('mark a reference-only item read-only: ' + item['id'])
        if question is not None and 'response' in question:
            if question['options']:
                raise ValueError('response requires empty legacy options')
            validate_response(question['response'], candidate_ids)
            if question['response']['mode'] == 'confirm' and not question['position'].strip():
                raise ValueError('A confirmation needs a proposal: ' + item['id'])
    if not defer_entry:
        entry = data['review'].get('entry')
        if entry is not None:
            if not isinstance(entry, dict) or not isinstance(entry.get('item'), str) or not entry['item']:
                raise ValueError('invalid review entry item')
            item = next((item for item in data['items'] if item['id'] == entry['item']), None)
            if item is None:
                raise ValueError('review entry item unavailable')
            if 'candidate' in entry and (not isinstance(entry['candidate'], str) or not any(c['id'] == entry['candidate'] for c in item.get('candidates', []))):
                raise ValueError('review entry candidate unavailable')
        elif 'entry' in data['review']:
            raise ValueError('invalid review entry item')
    return data


def inside(root, path):
    path = path.resolve()
    if not path.is_relative_to(root):
        raise ValueError('path escapes project boundary')
    return path


def media_bindings(value, primary=None):
    """Match the kit's media, poster, normal map and nested dependency hashes."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'source':
                continue
            if isinstance(item, str) and (key in ('url', 'poster') or key.endswith('Url')):
                field = 'sha256' if key == 'url' else 'posterSha256' if key == 'poster' else key[:-3] + 'Sha256'
                expected = value.get(field)
                if key == 'url' and primary:
                    if expected and str(primary).lower() != str(expected).lower():
                        yield item, expected
                    expected = primary
                yield item, expected
            else:
                yield from media_bindings(item)
    elif isinstance(value, list):
        for item in value:
            yield from media_bindings(item)


def urls(value):
    for url, _ in media_bindings(value):
        yield url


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
    if config.get('defaultView', 'full') not in ('simple', 'full'):
        raise ValueError('Invalid review view preference')
    root = Path(config['root']).resolve()
    if inside(root, entry) != entry.resolve():
        raise ValueError('invalid entry')
    return config, root, sha


def windows_launcher(python):
    # %~dp0 ends in a backslash. A final dot keeps the quote out of argv.
    program = str(python).replace('%', '%%')
    return ('@echo off\r\nsetlocal DisableDelayedExpansion\r\nchcp 65001 >nul\r\n'
            f'"{program}" -B -X utf8 "%~dp0review_entry.py" open --entry "%~dp0."\r\n'
            'exit /b %errorlevel%\r\n').encode('utf-8')


def prepare(args):
    for name in ('manifest', 'report', 'scope', 'round', 'baseline', 'language'):
        if not hasattr(args, name): setattr(args, name, None)
    root = Path(args.root).resolve(strict=True)
    entry = inside(root, root / args.entry)
    if entry == root or entry != Path(os.path.abspath(root / args.entry)):
        raise ValueError('Choose a dedicated, physical review entry directory.')
    package = Path(__file__).resolve().parents[1]
    stamp = None
    if (package / 'scripts/gamecaden_project.py').is_file():
        from gamecaden_project import prepare_identity
        stamp = prepare_identity(root, package, 'review')
    elif (package / '.gamecaden-package.json').exists() or any(
            (root / 'tools' / name).exists() for name in ('gamecaden_runtime.json', 'gamecaden-runtime.json')):
        raise ValueError('Missing project binding helper. Restore the installed package.')
    if not args.manifest and not args.report:
        raise ValueError('prepare requires --manifest or --report')
    manifest_arg = Path(args.manifest) if args.manifest else None
    manifest = inside(root, (manifest_arg if manifest_arg.is_absolute() else root / manifest_arg).resolve(strict=True)) if manifest_arg else None
    report_arg = Path(args.report) if args.report else None
    report = inside(root, (report_arg if report_arg.is_absolute() else root / report_arg).resolve(strict=True)) if report_arg else None
    report_bytes = bounded_project_file(root, report, 8 * 1024 * 1024) if report else None
    source_manifest_bytes = bounded_project_file(root, manifest, 8 * 1024 * 1024) if manifest else None
    manifest_data = validate_manifest(json.loads(source_manifest_bytes), defer_entry=bool(report)) if manifest else None
    if report and manifest == entry / MANIFEST:
        raise ValueError('AR source manifest cannot be the prepared manifest')
    if report:
        from review_report import read_review_items
        report_items = read_review_items(root, report, report_bytes)
        if manifest_data:
            review = manifest_data['review']
            for key, supplied in (('id', args.scope), ('round', args.round), ('baseline', args.baseline)):
                actual = review.get(key)
                if key == 'baseline' and isinstance(actual, dict):
                    actual = actual.get('label')
                if supplied is not None and str(actual) != supplied:
                    raise ValueError('manifest review ' + key + ' does not match supplied value')
            if 'round' not in review or 'baseline' not in review:
                raise ValueError('AR manifest needs review round and baseline')
            if re.fullmatch(r'r[0-9]+', report.parent.name, re.I) and (str(review['round']).removeprefix('r') != report.parent.name[1:] or review['id'] != report.parent.parent.name):
                raise ValueError('manifest scope or round does not match report location')
        else:
            inferred_round = report.parent.name if re.fullmatch(r'r[0-9]+', report.parent.name, re.I) else '1'
            inferred_scope = report.parent.parent.name if inferred_round != '1' else (report.parent.relative_to(root).as_posix() or 'project')
            review = {'id': args.scope or inferred_scope, 'round': args.round or inferred_round, 'baseline': {'label': args.baseline or digest(report_bytes), 'refs': []}}
            if args.language: review['language'] = args.language
            manifest_data = {'schema': 'gamecaden.review-manifest.v1', 'review': review, 'items': []}
        manifest_data = rebase_urls(manifest_data, manifest.parent if manifest else report.parent, entry, root)
        report_items = rebase_urls(report_items, report.parent, entry, root)
        companion = {item['id']: item for item in manifest_data['items']}
        attached = set()
        for item in report_items:
            if item.pop('_attachCandidates', False):
                source = companion.get(item['id'])
                if not source or 'question' in source or not source.get('candidates') or set(source) - {'id', 'candidates'}:
                    raise ValueError('Candidates marker requires a candidates-only companion item: ' + item['id'])
                item['candidates'] = source['candidates']
                attached.add(item['id'])
        manifest_data['items'] = report_items + [item for item in manifest_data['items'] if item['id'] not in attached]
        validate_manifest(manifest_data)
        # Only new, explicitly scoped report questions opt into local evidence binding.
        # A repair of navigation or the opening of an old round never hashes the catalog.
        evidence = {}
        for item in manifest_data['items'][:len(report_items)]:
            if item.get('reviewRequest', {}).get('kind') not in ('decision', 'experience', 'recheck'):
                continue
            for ref in item.get('refs', []):
                url = ref['url']
                if urllib.parse.urlsplit(url).scheme:
                    continue
                path = url_path(url, root, entry)
                if path not in evidence:
                    if path.suffix.lower() in ('.mp4', '.webm'):
                        evidence[path] = file_status(path, None).get('actualSha256')
                        if not evidence[path]:
                            raise ValueError('Cannot bind the local video: ' + item['id'])
                    else:
                        evidence[path] = digest(bounded_project_file(root, path, EVIDENCE_LIMIT)) if path.stat().st_size <= EVIDENCE_LIMIT else None
                if evidence[path]:
                    ref['sha256'] = evidence[path]
    bind_cycles(root, entry, manifest_data)
    if not report and manifest == entry / MANIFEST and manifest_data != json.loads(source_manifest_bytes):
        raise ValueError('Use a separate source manifest so the previous review can be bound.')
    kit = Path(__file__).resolve().parent.parent / 'panels' / 'review-kit'
    if not kit.is_dir():
        raise ValueError('prepare must run from the installed Gamecaden package')
    kit = kit.resolve()
    if entry == kit or entry.is_relative_to(kit) or kit.is_relative_to(entry) or (entry / HELPER).resolve() == Path(__file__).resolve():
        raise ValueError('entry must not overlap the package kit or helper')
    # Decline unsafe destination collisions before copying the first resource.
    if entry.exists() and not (entry / CONFIG).exists():
        for name in (HELPER, 'open-review.cmd', 'open-review.command', 'index.html', 'app.mjs'):
            if (entry / name).exists():
                raise ValueError('The destination contains an unregistered client or launcher.')
    # A submitted baseline is immutable even when a later author reuses its entry path.
    prepared = None
    if report or manifest != entry / MANIFEST:
        rebased = manifest_data if report else rebase_urls(manifest_data, manifest.parent, entry, root)
        prepared = (json.dumps(rebased, ensure_ascii=False, indent=2) + '\n').replace('\n', os.linesep).encode('utf-8')
    # Serialize replacement against the first reply to the old round. Recheck
    # under the same lock used by submit_feedback, before copying any files.
    snapshot = (entry / CONFIG).read_bytes() if (entry / CONFIG).is_file() else None
    paths = set()
    if snapshot is not None:
        active = json.loads(snapshot).get('roundFeedback')
        if active:
            paths.add(report_receipt_path(root, registered_path(root, active['report'])))
    if report and (snapshot is not None or report_receipt_path(root, report).exists()):
        paths.add(report_receipt_path(root, report))
    with contextlib.ExitStack() as locks:
        for path in sorted(paths):
            locks.enter_context(receipt_lock(path, root))
        if ((entry / CONFIG).read_bytes() if (entry / CONFIG).is_file() else None) != snapshot:
            raise ValueError('The review entry changed during preparation.')
        if report and digest(bounded_project_file(root, report, 8 * 1024 * 1024)) != digest(report_bytes):
            raise ValueError('The report changed during preparation.')
        if manifest and bounded_project_file(root, manifest, 8 * 1024 * 1024) != source_manifest_bytes:
            raise ValueError('The source manifest changed during preparation.')
        if snapshot is not None:
            prior, prior_root = load_config(entry)
            if prior_root != root or Path(prior['entry']) != entry:
                raise ValueError('A different project owns this review entry.')
            previous = prior.get('roundFeedback')
            if previous and report_receipt_path(root, registered_path(root, previous['report'])).exists():
                if (not report or previous['report'] != report.relative_to(root).as_posix()
                        or previous['reportSha256'] != digest(report_bytes)
                        or previous['manifestSha256'] != digest(prepared)
                        or previous.get('manifestSource') != (manifest.relative_to(root).as_posix() if manifest else None)
                        or previous.get('manifestSourceSha256') != (digest(source_manifest_bytes) if manifest else None)):
                    raise ValueError('This review has submitted feedback. Prepare changed content in a new round.')
                read_receipt(entry, root, previous)
        previous_view = prior.get('defaultView', 'full') if snapshot is not None else 'simple'
        default_view = getattr(args, 'view', None) or previous_view
        if default_view not in ('simple', 'full'):
            raise ValueError('Invalid initial review view')
        if report and report_receipt_path(root, report).exists():
            read_receipt(entry, root, {'report': report.relative_to(root).as_posix(), 'reportSha256': digest(report_bytes),
                                       'manifestSha256': digest(prepared), 'review': manifest_data['review']})
        import shlex
        if args.platform == 'windows':
            launcher = entry / 'open-review.cmd'
            launch = windows_launcher(sys.executable)
        else:
            launcher = entry / 'open-review.command'
            launch = ('#!/bin/sh\nexec ' + shlex.quote(sys.executable) +
                      ' "$(dirname "$0")/review_entry.py" open --entry "$(dirname "$0")"\n').encode()
        if launcher.is_symlink() or launcher.is_junction():
            raise ValueError('Linked review launcher.')
        if launcher.exists() and launcher.read_bytes() != launch:
            raise ValueError('Preserve the existing custom launcher. Use refresh-client or another directory.')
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
        if prepared is not None:
            (entry / MANIFEST).write_bytes(prepared)
        shutil.copy2(__file__, entry / HELPER)
        identity = digest((str(root) + '\n' + str(entry)).encode())
        port = args.port or (20000 + int(identity[:8], 16) % 30000)
        config = {'version': 1, 'root': str(root), 'entry': str(entry), 'python': sys.executable, 'port': port, 'idleSeconds': args.idle_seconds, 'kitFiles': [p.relative_to(kit).as_posix() for p in kit.rglob('*') if p.is_file() and p.name != 'README.md']}
        config['defaultView'] = default_view
        if stamp:
            config['toolkit'] = stamp
        if (snapshot is not None and isinstance(prior.get('reviewGuide'), dict)
                and prior['reviewGuide'].get('manifestSha256') == digest((entry / MANIFEST).read_bytes())):
            config['reviewGuide'] = prior['reviewGuide']
        if report:
            config['roundFeedback'] = {'report': report.relative_to(root).as_posix(), 'reportSha256': digest(report_bytes), 'manifestSource': manifest.relative_to(root).as_posix() if manifest else None, 'manifestSourceSha256': digest(source_manifest_bytes) if manifest else None, 'manifestSha256': digest((entry / MANIFEST).read_bytes()), 'review': manifest_data['review']}
        config['identity'] = digest(json.dumps({'root': str(root), 'entry': str(entry), 'port': port}, sort_keys=True).encode())
        (entry / CONFIG).write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
        if not launcher.exists():
            launcher.write_bytes(launch)
        if args.platform != 'windows':
            launcher.chmod(0o755)
        print(json.dumps({'entry': str(entry), 'port': port, 'toolkit': stamp}))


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



def round_state(entry, allow_retired_manifest=False):
    config, root = load_config(entry)
    binding = config.get('roundFeedback')
    source_status = 'current'
    if not isinstance(binding, dict):
        raise ValueError('round feedback is not enabled')
    for path_key, sha_key in (('report', 'reportSha256'), ('manifestSource', 'manifestSourceSha256')):
        name = binding.get(path_key)
        if name is None and path_key == 'manifestSource':
            continue
        if not isinstance(name, str) or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('invalid round source path')
        try:
            source = bounded_project_file(root, root / name, 8 * 1024 * 1024)
        except FileNotFoundError:
            if path_key == 'manifestSource' and allow_retired_manifest:
                source_status = 'missing'
                continue
            raise
        if digest(source) != binding.get(sha_key):
            if path_key == 'manifestSource' and allow_retired_manifest:
                source_status = 'changed'
                continue
            raise ValueError('round source changed: ' + path_key)
    raw = bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024)
    if digest(raw) != binding.get('manifestSha256'):
        raise ValueError('prepared manifest changed')
    manifest = validate_manifest(json.loads(raw))
    review = manifest['review']
    if any(review.get(k) != binding['review'].get(k) for k in ('id', 'round', 'baseline')):
        raise ValueError('round identity changed')
    if allow_retired_manifest:
        config = {**config, '_manifestSourceStatus': source_status}
    return config, root, binding, manifest


def report_receipt_path(root, report):
    report = Path(report).absolute()
    relative = report.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink() or current.is_junction():
            raise ValueError('linked project path')
    if not report.parent.is_dir():
        raise ValueError('report directory unavailable')
    name = 'feedback.json' if report.name == 'review.md' else report.stem + '.feedback.json'
    path = report.parent / name
    inside(root, path)
    if path.is_symlink() or path.is_junction():
        raise ValueError('linked feedback receipt')
    return path


def receipt_path(entry, root):
    config, _ = load_config(entry)
    return report_receipt_path(root, root / config['roundFeedback']['report'])


@contextlib.contextmanager
def receipt_lock(path, root):
    lock = path.with_name('.' + path.name + '.lock')
    inside(root, lock)
    if lock.is_symlink() or lock.is_junction():
        raise ValueError('linked feedback lock')
    with lock.open('ab') as handle:
        if handle.tell() == 0:
            handle.write(b'0')
            handle.flush()
        try:
            if os.name == 'nt':
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError('feedback receipt is busy') from exc
        try:
            yield
        finally:
            if os.name == 'nt':
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def read_receipt_path(path, root):
    if not path.exists():
        return None, None
    raw = bounded_project_file(root, path, 16 * 1024 * 1024)
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get('schema') != 'gamecaden.round-feedback.v1'
            or not isinstance(data.get('submissions'), list)):
        raise ValueError('invalid feedback receipt')
    return data, digest(raw)


def read_receipt(entry, root, binding, path=None):
    path = path or report_receipt_path(root, root / binding['report'])
    data, revision = read_receipt_path(path, root)
    if data is None:
        return {'schema': 'gamecaden.round-feedback.v1', 'review': binding['review'],
                'report': binding['report'], 'reportSha256': binding['reportSha256'],
                'manifestSha256': binding['manifestSha256'], 'submissions': []}, None
    if (data.get('review') != binding['review'] or data.get('report') != binding['report'] or
            data.get('reportSha256') != binding['reportSha256'] or
            data.get('manifestSha256') != binding['manifestSha256']):
        raise ValueError('feedback receipt belongs to another or historical round')
    return data, revision


def write_receipt_path(path, root, data, expected, check=None):
    _, current = read_receipt_path(path, root)
    if current != expected:
        raise ValueError('feedback receipt changed')
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError('feedback receipt exceeds limit')
    fd, name = tempfile.mkstemp(prefix='.feedback-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if check:
            check()
        _, latest = read_receipt_path(path, root)
        if latest != expected:
            raise ValueError('feedback receipt changed')
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return digest(raw)


def receipt_view(data, revision, pending=False):
    submissions = data['submissions']
    if pending:
        submissions = []
        for submission in data['submissions']:
            handling = submission.get('handling', {})
            feedback = submission['feedback']
            pending_items = [row['itemId'] for row in feedback['entries'] if row['itemId'] not in handling]
            if feedback['general'].strip() and '@general' not in handling:
                pending_items.append('@general')
            if pending_items:
                submissions.append({**submission, 'pending': pending_items})
    return {'enabled': True, 'submissions': submissions, 'manifestSha256': data['manifestSha256'],
            'revision': revision}


def feedback_view(entry, pending=False):
    config, root, binding, _ = round_state(entry, allow_retired_manifest=True)
    data, revision = read_receipt(entry, root, binding)
    view = receipt_view(data, revision, pending)
    view['manifestSourceStatus'] = config['_manifestSourceStatus']
    view['readOnly'] = view['manifestSourceStatus'] != 'current'
    return view


def direct_feedback(root, report, pending=False):
    path = report_receipt_path(root, report)
    data, revision = read_receipt_path(path, root)
    relative = report.relative_to(root).as_posix()
    if data is None:
        raw = bounded_project_file(root, report, 8 * 1024 * 1024) if report.exists() else None
        return {'enabled': True, 'submissions': [], 'manifestSha256': None, 'revision': None,
                'review': None, 'report': relative, 'reportSha256': digest(raw) if raw is not None else None,
                'sourceStatus': 'current' if raw is not None else 'missing'}
    if data.get('report') != relative or not isinstance(data.get('reportSha256'), str):
        raise ValueError('feedback receipt has no matching report identity')
    view = receipt_view(data, revision, pending)
    view['review'] = data['review']
    view['report'] = relative
    view['reportSha256'] = data['reportSha256']
    if not report.exists():
        view['sourceStatus'] = 'missing'
    else:
        view['sourceStatus'] = ('current' if digest(bounded_project_file(root, report, 8 * 1024 * 1024)) == data['reportSha256'] else 'historical')
    return view


def submit_feedback(entry, feedback):
    _, root, binding, manifest = round_state(entry)
    if not isinstance(feedback, dict):
        raise ValueError('invalid feedback envelope')
    feedback = dict(feedback)
    expected_revision = feedback.pop('expectedRevision', ...)
    if expected_revision is not ... and expected_revision is not None and not isinstance(expected_revision, str):
        raise ValueError('invalid expectedRevision')
    sid = feedback.get('submissionId')
    if not isinstance(sid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,128}', sid):
        raise ValueError('invalid submissionId')
    if feedback.get('review') != {k: manifest['review'].get(k) for k in ('id', 'round', 'baseline')}:
        raise ValueError('round identity changed')
    if not isinstance(feedback.get('general'), str):
        raise ValueError('invalid general feedback')
    if not feedback['general'].strip() and not feedback.get('entries'):
        raise ValueError('empty submission')
    output = validate_feedback(entry, feedback)
    if output['problems']:
        raise ValueError('feedback invalid: ' + json.dumps(output['problems'], ensure_ascii=False))
    path = report_receipt_path(root, root / binding['report'])
    def check_binding():
        _, current_root, current_binding, _ = round_state(entry)
        if current_root != root or current_binding != binding:
            raise ValueError('review round binding changed')
    with receipt_lock(path, root):
        check_binding()
        data, revision = read_receipt(entry, root, binding, path)
        existing = next((row for row in data['submissions'] if row['submissionId'] == sid), None)
        if existing:
            if existing['feedback'] != feedback:
                raise ValueError('submissionId already used for different feedback')
        else:
            rows = feedback.get('entries', [])
            if any('batch' in row or row.get('deferred') is True for row in rows) and expected_revision is ...:
                raise ValueError('batch or deferred feedback requires expectedRevision')
            if expected_revision is not ... and revision != expected_revision:
                raise ValueError('feedback receipt changed; refresh revision')
            prior = {row['itemId'] for submission in data['submissions']
                     for row in submission['feedback'].get('entries', [])}
            if any('batch' in row and row['itemId'] in prior for row in rows):
                raise ValueError('batch item already has submitted feedback')
            data['submissions'].append({'submissionId': sid, 'feedback': feedback, 'handling': {}})
            write_receipt_path(path, root, data, revision, check_binding)
    return feedback_view(entry)


def resolve_path(root, report, submission, item, result, work, expected, check=None):
    if not result.strip():
        raise ValueError('result is required')
    path = report_receipt_path(root, report)
    with receipt_lock(path, root):
        direct_feedback(root, report)
        if check:
            check()
        data, revision = read_receipt_path(path, root)
        if data is None:
            raise ValueError('feedback receipt does not exist')
        if revision != expected:
            raise ValueError('feedback receipt changed; refresh revision')
        row = next((s for s in data['submissions'] if s['submissionId'] == submission), None)
        if not row:
            raise ValueError('submission unavailable')
        if item == '@general':
            if not row['feedback']['general'].strip():
                raise ValueError('general feedback unavailable')
        elif not any(r['itemId'] == item for r in row['feedback']['entries']):
            raise ValueError('feedback item unavailable')
        row['handling'][item] = {'result': result, 'work': work}
        write_receipt_path(path, root, data, revision, check)
    return direct_feedback(root, report)


def resolve_feedback(entry, submission, item, result, work, expected):
    _, root, binding, _ = round_state(entry)
    def check_binding():
        _, current_root, current_binding, _ = round_state(entry)
        if current_root != root or current_binding != binding:
            raise ValueError('review round binding changed')
    return resolve_path(root, root / binding['report'], submission, item, result, work, expected, check_binding)

def check_client(root, entry, config):
    # This helper is also copied into standalone entries. Read the small pin at
    # service boundaries without importing modules from the project.
    pins = [root / 'tools' / name for name in ('gamecaden_runtime.json', 'gamecaden-runtime.json')
            if os.path.lexists(root / 'tools' / name)]
    if not pins:
        return
    if len(pins) != 1:
        raise ValueError('Ambiguous project runtime binding.')
    pin = json.loads(bounded_project_file(root, pins[0], 65536))
    toolkit = {'version': pin['package_version'], 'digest': pin['package_digest']}
    if config.get('toolkit') != toolkit:
        raise ValueError('Review client does not match the project binding. Refresh the frozen client.')
    package = Path(pin.get('plugin_root') or pin.get('package_root') or '')
    if not package.is_absolute() or (package / '.orphaned_at').exists():
        raise ValueError('Missing or retired review package.')
    manifest = json.loads(bounded_project_file(package, package / '.gamecaden-package.json', 1024 * 1024))
    expected = manifest['files']['scripts/review_entry.py']['sha256']
    if (not all(manifest.get(k) == v for k, v in toolkit.items()) or
            digest(bounded_project_file(root, entry / HELPER, 1024 * 1024)) != expected or
            digest(Path(__file__).read_bytes()) != expected):
        raise ValueError('Review helper does not match the project binding.')


def panel_key(kind, root, entry, toolkit):
    """Bind local control to the actual entry, independent of user-supplied IDs."""
    return digest(json.dumps([kind, os.path.normcase(str(root)), os.path.normcase(str(entry)), toolkit],
                             sort_keys=True).encode())


class PanelServer(http.server.ThreadingHTTPServer):
    """Shared with the overview. A copied review helper must remain standalone."""
    daemon_threads = False  # Finish accepted feedback writes before closing.
    allow_reuse_address = os.name != 'nt'
    timeout = .5

    def __init__(self, address, handler, key):
        self.panel_key = key
        self.instance = secrets.token_hex(24)
        self.stopping = threading.Event()
        self.action_lock = threading.Lock()
        self.active_actions = 0
        self.last = time.monotonic()
        super().__init__(address, handler)

    def server_bind(self):
        if os.name == 'nt':
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def panel_status(self):
        return {}

    def running(self, active):
        with self.action_lock:
            return self.active_actions > 0 or (active and not self.stopping.is_set())


class PanelHandler(http.server.BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def do_POST(self):
        # During a graceful stop, keep answering control probes until accepted
        # submissions finish. No new action may enter the draining session.
        with self.server.action_lock:
            if self.server.stopping.is_set():
                self.send_error(409)
                return
            self.server.active_actions += 1
        try:
            self.handle_action()
        finally:
            with self.server.action_lock:
                self.server.active_actions -= 1

    def do_GAMECADEN(self):
        """Loopback CLI only. No browser action, health heartbeat or PID signalling."""
        server = self.server
        if (self.headers.get_all('Host') != [f'127.0.0.1:{server.server_port}']
                or self.headers.get_all('X-Gamecaden-Entry') != [server.panel_key]
                or any(name.lower().startswith('sec-fetch-') or name.lower() in ('origin', 'referer')
                       for name in self.headers)):
            self.send_error(403)
            return
        if self.path != '/status':
            if self.headers.get_all('X-Gamecaden-Instance') != [server.instance]:
                self.send_error(409)
                return
            if self.path == '/stop':
                server.stopping.set()
            elif self.path == '/start' and hasattr(server, 'start_panels'):
                if self.headers.get_all('X-Gamecaden-Config') != [server.session.entry.identity]:
                    self.send_error(409)
                    return
                server.start_panels()
            else:
                self.send_error(404)
                return
        payload = json.dumps({'entry': server.panel_key, 'instance': server.instance,
                              'stopping': server.stopping.is_set(), **server.panel_status()}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(payload)


def serve(entry, expected=None):
    config, root, _ = read_config(entry, expected)
    check_client(root, entry, config)
    allowed_cache = AllowedCache(root, entry)
    token = secrets.token_urlsafe(32)
    class Handler(PanelHandler):
        def log_message(self, *args):
            pass
        def send_json(self, data, status=200):
            payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
            self.send_response(status); self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store'); self.send_header('Content-Length', str(len(payload)))
            self.end_headers(); self.wfile.write(payload)
        def handle_action(self):
            authority = self.headers.get('Host')
            if (self.headers.get_all('Host') != [authority] or authority not in {f'127.0.0.1:{config["port"]}', f'localhost:{config["port"]}'}
                    or self.headers.get('Origin') != 'http://' + authority or self.headers.get('Sec-Fetch-Site') == 'cross-site'
                    or self.headers.get('X-Gamecaden-Token') != token
                    or self.path not in ('/api/round-feedback', '/api/round-feedback-preflight', '/api/open-review-round')
                    or self.headers.get_content_type() != 'application/json'):
                self.send_error(403); return
            try:
                current, current_root, _ = read_config(entry)
                if current_root != root or current.get('toolkit') != config.get('toolkit') or any(current[k] != config[k] for k in ('entry', 'port', 'identity')):
                    raise ValueError('review service binding changed')
                size = int(self.headers.get('Content-Length', '0'))
                if size < 1 or size > 1024 * 1024: raise ValueError('invalid content length')
                data = json.loads(self.rfile.read(size))
                if self.path == '/api/open-review-round':
                    try:
                        view = open_registered_round(root, entry, data)
                    except (ValueError, KeyError, TypeError, OSError):
                        self.send_json({'error': 'review_round_unavailable'}, 409)
                        return
                elif self.path == '/api/round-feedback-preflight':
                    _, _, binding, manifest = round_state(entry)
                    expected_review = {k: manifest['review'].get(k) for k in ('id', 'round', 'baseline')}
                    if not isinstance(data, dict) or data.get('review') != expected_review or data.get('manifestSha256') != binding['manifestSha256']:
                        raise ValueError('round identity or manifest changed')
                    view = validate_feedback(entry, data)
                else:
                    view = submit_feedback(entry, data)
                    view['token'] = token
                self.server.last = time.monotonic()
                self.send_json(view)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                self.send_json({'error': str(exc)}, 400)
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
                if current_root != root or current.get('toolkit') != config.get('toolkit') or any(current[key] != config[key] for key in ('entry', 'port', 'identity')):
                    raise ValueError('review service binding changed')
                parsed = urllib.parse.urlsplit(self.path)
                if parsed.path == '/api/review-rounds':
                    query = urllib.parse.parse_qs(parsed.query)
                    if len(query.get('manifestSha256', [])) != 1:
                        raise ValueError('missing review manifest')
                    try:
                        view = registered_rounds(root, entry, query['manifestSha256'][0])[0]
                    except ReviewToolkitMismatch as exc:
                        self.send_json({'error': 'review_incompatible', 'versions': exc.versions}, 409)
                        return
                    self.send_json({**view, 'token': token})
                    return
                if self.path == '/api/round-feedback':
                    view = feedback_view(entry); view['token'] = token
                    self.send_json(view); return
                if self.path == '/favicon.ico':
                    self.send_response(204); self.end_headers(); return
                if self.path == '/__review_health__':
                    payload = json.dumps({'identity': config['identity'], 'configSha256': config_sha, 'idleSeconds': config['idleSeconds'], 'expectedRevision': True, 'toolkit': config.get('toolkit')}).encode()
                    self.send_response(200); self.end_headers(); self.wfile.write(payload); return
                decoded = urllib.parse.unquote(parsed.path)
                if '\\' in decoded or '\x00' in decoded:
                    raise ValueError('invalid path')
                target = inside(root, root / decoded.lstrip('/'))
                binding = current.get('roundFeedback')
                if binding:
                    name = binding.get('report')
                    if not isinstance(name, str) or Path(name).is_absolute() or '..' in Path(name).parts:
                        raise ValueError('invalid round report path')
                    report = root / name
                    receipt_name = 'feedback.json' if report.name == 'review.md' else report.stem + '.feedback.json'
                    reserved = report.parent / receipt_name
                    if target in {inside(root, reserved), inside(root, reserved.with_name('.' + receipt_name + '.lock'))}:
                        raise ValueError('feedback receipt is private')
                if not allowed_cache.contains(target, current) or not target.is_file():
                    raise ValueError('not available')
                with target.open('rb') as stream:
                    size = os.fstat(stream.fileno()).st_size
                    # Only served video files support single byte ranges; authorization above
                    # applies identically to complete and partial reads.
                    content_type = CONTENT_TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0]
                    video = target.suffix.lower() in {'.mp4', '.webm', '.m4v', '.ogv', '.mov'}
                    start, end = 0, size - 1
                    range_value = self.headers.get('Range') if video else None
                    if range_value is not None:
                        match = re.fullmatch(r'bytes=(\d*)-(\d*)', range_value.strip())
                        if not match or not any(match.groups()) or not size:
                            self.send_response(416)
                            self.send_header('Content-Range', f'bytes */{size}')
                            self.send_header('Content-Length', '0')
                            self.end_headers()
                            return
                        first, last = match.groups()
                        if first:
                            start = int(first)
                            end = min(int(last), size - 1) if last else size - 1
                        else:
                            length = int(last)
                            start = max(0, size - length)
                        if start >= size or start > end:
                            self.send_response(416)
                            self.send_header('Content-Range', f'bytes */{size}')
                            self.send_header('Content-Length', '0')
                            self.end_headers()
                            return
                        self.send_response(206)
                        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                        stream.seek(start)
                    else:
                        self.send_response(200)
                    if video:
                        self.send_header('Accept-Ranges', 'bytes')
                    self.send_header('Content-Type', content_type or 'application/octet-stream')
                    self.send_header('Content-Length', str(end - start + 1))
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('X-Content-Type-Options', 'nosniff')
                    if target == entry / MANIFEST:
                        # Presentation hints never enter manifest bytes, URLs or feedback identities.
                        self.send_header('X-Gamecaden-View', current.get('defaultView', 'full'))
                        self.send_header('X-Gamecaden-Project', digest(os.path.normcase(str(root)).encode()))
                    try:
                        self.end_headers()
                        remaining = end - start + 1
                        while remaining:
                            chunk = stream.read(min(1024 * 1024, remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                    except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                        self.close_connection = True
            except (ValueError, OSError, KeyError, TypeError):
                self.send_error(404)
    key = panel_key('review', root, entry, config.get('toolkit'))
    with PanelServer(('127.0.0.1', config['port']), Handler, key) as server:
        while server.running(time.monotonic() - server.last < config['idleSeconds']):
            server.handle_request()


def health(config, config_sha=None):
    conn = http.client.HTTPConnection('127.0.0.1', config['port'], timeout=.5)
    try:
        conn.request('GET', '/__review_health__')
        response = conn.getresponse()
        data = json.loads(response.read(4096)) if response.status == 200 else None
        return (isinstance(data, dict) and data.get('identity') == config['identity'] and
                data.get('toolkit') == config.get('toolkit') and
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


def registered_path(root, relative):
    if (not isinstance(relative, str) or not relative or '\\' in relative
            or Path(relative).anchor or '..' in Path(relative).parts
            or Path(relative).as_posix() != relative or relative == '.'
            or any(part.casefold() in ('.git', '.game-workflow-io') for part in Path(relative).parts)):
        raise ValueError('invalid registered path')
    return root / relative


class ReviewToolkitMismatch(ValueError):
    def __init__(self, overview, review):
        super().__init__('The overview and review were prepared by different toolkits.')
        self.versions = {name: value.get('version', '')[:64] for name, value in
                         (('overview', overview), ('review', review))
                         if isinstance(value, dict) and isinstance(value.get('version'), str)}


def registered_rounds(root, entry, manifest_sha):
    """Use a nearby prepared overview, without discovering other project folders."""
    source = bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024)
    if digest(source) != manifest_sha:
        raise ValueError('review manifest changed')
    for parent in entry.parents:
        if not parent.is_relative_to(root):
            break
        overview = parent / 'overview'
        try:
            config = bounded_project_file(root, overview / 'overview-entry.json', 65536)
        except FileNotFoundError:
            continue
        prepared = json.loads(config)
        if (not isinstance(prepared, dict) or prepared.get('schema') != 'gamecaden.overview-entry.v1'
                or Path(prepared['root']) != root or registered_path(root, prepared['entry']) != overview):
            raise ValueError('invalid overview binding')
        target = registered_path(root, prepared['targets'])
        raw = bounded_project_file(root, target, 8 * 1024 * 1024)
        if prepared.get('targets_revision') != 'sha256:' + digest(raw):
            raise ValueError('review registration changed')
        declaration = json.loads(raw.decode('utf-8-sig'))
        if (not isinstance(declaration, dict) or declaration.get('schema') != 'gamecaden.overview-targets.v1'
                or not isinstance(declaration.get('review'), list) or len(declaration['review']) > 100
                or not isinstance(declaration.get('reports', []), list) or len(declaration.get('reports', [])) > 1000):
            raise ValueError('invalid review registrations')
        grouped, seen = {}, set()
        for row in declaration['review']:
            if not isinstance(row, dict):
                raise ValueError('invalid review registration')
            key = row['id']
            if (not re.fullmatch(r'[A-Za-z0-9_.-]{1,96}', key) or key in seen
                    or not isinstance(row['title'], str) or not row['title'].strip() or len(row['title']) > 2048
                    or type(row.get('current', False)) is not bool
                    or not re.fullmatch(r'[a-f0-9]{64}', row['manifest_sha256'])):
                raise ValueError('invalid review identity')
            seen.add(key)
            binding = registered_path(root, row['entry']), row['manifest_sha256']
            # One round can have several item links. Prefer its current or general link.
            previous = grouped.get(binding)
            if not previous or row.get('current') or (
                    not previous.get('current') and 'item' in previous and 'item' not in row):
                grouped[binding] = row
        selected = grouped.get((entry, manifest_sha))
        if not selected:
            raise ValueError('unregistered review')
        choices = [{'id': row['id'], 'title': row['title'], 'current': row.get('current', False)}
                   for row in grouped.values()]
        rows = {row['id']: row for row in grouped.values()}
        current_config = bounded_project_file(root, entry / CONFIG, 65536)
        current = json.loads(current_config)
        if current.get('toolkit') and prepared.get('toolkit') and current['toolkit'] != prepared['toolkit']:
            raise ReviewToolkitMismatch(prepared['toolkit'], current['toolkit'])
        cycles = review_cycles(json.loads(source), current, manifest_sha)
        revision = digest(config + b'\0' + raw + b'\0' + source + b'\0' + current_config)
        view = {'selected': selected['id'], 'revision': revision, 'rounds': choices}
        if cycles:
            # Use exact registered siblings. A similarly named target is not sufficient.
            view['history'] = []
            for key, cycle in cycles.items():
                link = {'item': key, 'cycle': cycle}
                if 'previousRound' in cycle:
                    prior = grouped.get((entry.parent / cycle['previousRound'], cycle.get('previousManifestSha256')))
                    if prior:
                        link['target'] = prior['id']
                view['history'].append(link)
        return view, rows, prepared, declaration
    raise ValueError('no registered overview')


def check_registered_report(root, prepared, declaration, row, binding):
    # Viewing a frozen round validates its report. Submitting feedback also
    # revalidates its mutable source manifest in round_state().
    name = row.get('report')
    if binding:
        if not isinstance(binding, dict) or (name and name != binding['report']):
            raise ValueError('wrong round report')
        name = binding['report']
    if not name:
        return
    path = registered_path(root, name)
    sha = digest(bounded_project_file(root, path, 2 * 1024 * 1024))
    if binding and sha != binding['reportSha256']:
        raise ValueError('changed round report')
    if 'report' not in row:
        return
    location = prepared.get('delivery_root', 'deliveries')
    delivery = root if location == '.' else registered_path(root, location)
    canonical = (path.parent.parent.parent == delivery / 'reviews' and path.name == 'review.md'
                 and re.fullmatch(r'r[1-9][0-9]*', path.parent.name))
    identity = (path.parent.parent.name.casefold(), path.parent.name) if canonical else None
    claims = {}
    for report in declaration.get('reports', []):
        if (not isinstance(report, dict) or not isinstance(report.get('scope'), str)
                or not isinstance(report.get('round'), str)):
            raise ValueError('invalid report registration')
        registered = registered_path(root, report['path'])
        key = report['scope'].casefold(), report['round']
        if registered == path:
            if (identity and identity != key) or report.get('sha256', sha) != sha:
                raise ValueError('changed report registration')
            identity = key
        if claims.setdefault(key, registered) != registered:
            raise ValueError('conflicting report registration')
    if not identity or claims.get(identity, path) != path:
        raise ValueError('unregistered report')


def open_registered_round(root, entry, request):
    """Only the server may resolve a registered ID to a local entry or executable."""
    if (not isinstance(request, dict) or set(request) - {'previousOf'} != {'id', 'manifestSha256', 'revision'}
            or ('previousOf' in request and not isinstance(request['previousOf'], str))):
        raise ValueError('invalid round request')
    view, rows, prepared, declaration = registered_rounds(root, entry, request['manifestSha256'])
    if view['revision'] != request['revision'] or view['selected'] == request['id']:
        raise ValueError('review list changed or already selected')
    row = rows[request['id']]
    target = registered_path(root, row['entry'])
    config_raw = bounded_project_file(root, target / CONFIG, 65536)
    config = json.loads(config_raw)
    if (not isinstance(config, dict) or Path(config['root']) != root or Path(config['entry']) != target
            or type(config['port']) is not int or not 1024 <= config['port'] <= 65535):
        raise ValueError('wrong review binding')
    check_client(root, target, config)
    protocol = json.loads(bounded_project_file(root, target / 'link-protocol.json', 1024))
    if not isinstance(protocol, dict) or protocol.get('schema') != 'gamecaden.review-link.v1':
        raise ValueError('incompatible review entry')
    raw = bounded_project_file(root, target / MANIFEST, 8 * 1024 * 1024)
    if digest(raw) != row['manifest_sha256']:
        raise ValueError('target manifest changed')
    manifest = validate_manifest(json.loads(raw))
    check_registered_report(root, prepared, declaration, row, config.get('roundFeedback'))
    fragment = {key: row[key] for key in ('item', 'candidate') if key in row}
    if 'previousOf' in request:
        link = next((v for v in view.get('history', []) if v['item'] == request['previousOf']), None)
        if not link or link.get('target') != row['id']:
            raise ValueError('The requested prior item is not registered for this review.')
        current = json.loads(bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024))
        previous = previous_item(link['cycle'], current['review'], manifest)
        fragment = {'item': previous['id']}
    if fragment:
        item = next((item for item in manifest['items'] if item['id'] == fragment.get('item')), None)
        if not item or ('candidate' in fragment and not any(
                c['id'] == fragment['candidate'] for c in item.get('candidates', []))):
            raise ValueError('unknown review selection')
    if registered_rounds(root, entry, request['manifestSha256'])[0]['revision'] != view['revision']:
        raise ValueError('review registration changed')
    result = ensure_entry(target, python=sys.executable, expected_config=digest(config_raw))
    url = result['url'] + '?manifestSha256=' + row['manifest_sha256']
    return {'url': url + ('#' + urllib.parse.urlencode(fragment) if fragment else '')}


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
        if not item or ('candidate' in row and not any(c['id'] == row['candidate'] for c in item.get('candidates', []))):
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
    check_client(root, entry, config)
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
            raise ValueError('port unavailable or review service failed; no foreign process was stopped. Check for an older service and restart only the matching entry.')
    url = 'http://127.0.0.1:%d/%s/index.html' % (config['port'], urllib.parse.quote(entry.relative_to(root).as_posix(), safe='/'))
    return {'url': url, 'reused': reused}


def has_observation(row):
    note = row.get('note')
    if isinstance(row.get('comments'), list) and row['comments']:
        return True
    if isinstance(note, str) and note.strip():
        return True
    aspects = row.get('aspects')
    if isinstance(aspects, list) and any(isinstance(a, str) and a.strip() for a in aspects):
        return True
    annotations = row.get('annotations')
    def coordinate(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))
    return isinstance(annotations, list) and any(
        isinstance(a, dict) and all(coordinate(a.get(k)) for k in ('x', 'y', 'w', 'h'))
        and a['w'] > 0 and a['h'] > 0 for a in annotations)


def validate_question_answer(question, answer, note):
    response = question.get('response')
    if not isinstance(answer, dict):
        return ['invalid question answer']
    kind = answer.get('kind')
    if response is None:
        if kind not in ('keep', 'choose', 'revise'):
            return ['invalid question answer']
        if kind == 'keep' and not question['position'].strip():
            return ['no position to agree with']
        if kind == 'choose':
            return [] if set(answer) == {'kind', 'option'} and answer.get('option') in question['options'] else ['question option unavailable']
        return [] if set(answer) == {'kind'} else ['invalid question answer']
    mode = response['mode']
    allowed = {'confirm': ('keep', 'adjust', 'revise', 'reject'), 'single': ('choice', 'revise', 'reject'),
               'multiple': ('choice', 'revise', 'reject'), 'checklist': ('rows', 'revise', 'reject'), 'open': ()}[mode]
    if kind not in allowed:
        return ['answer incompatible with response mode']
    if kind == 'keep' and not question['position'].strip():
        return ['no position to agree with']
    if kind == 'choice':
        ids = answer.get('ids')
        available = {c['id'] for c in response['choices']}
        if (set(answer) != {'kind', 'ids'} or not isinstance(ids, list) or any(not isinstance(i, str) or i not in available for i in ids)
                or len(set(ids)) != len(ids) or not max(1, response.get('min', 1)) <= len(ids) <= response.get('max', 1 if mode == 'single' else len(available))
                or (len(ids) > 1 and any(i in response.get('exclusive', []) for i in ids))):
            return ['invalid choice selection']
    elif kind == 'rows':
        rows = answer.get('rows')
        if set(answer) != {'kind', 'rows'} or not isinstance(rows, list):
            return ['invalid checklist answer']
        ids = set()
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {'id', 'kind', 'note'} or not isinstance(row.get('id'), str)
                    or row['id'] in ids or row.get('kind') not in ('keep', 'revise', 'reject', 'adjust')
                    or not isinstance(row.get('note'), str) or (row['kind'] == 'adjust' and not row['note'].strip())):
                return ['invalid checklist row answer']
            ids.add(row['id'])
        if ids != {r['id'] for r in response['rows']}:
            return ['checklist rows incomplete or unknown']
    elif set(answer) != {'kind'} or (kind == 'adjust' and (not isinstance(note, str) or not note.strip())):
        return ['invalid question answer']
    return []


def validate_comments(comments, item, root, entry):
    if not isinstance(comments, list) or len(comments) > 100:
        return ['invalid comments']
    problems = []
    seen = set()
    for comment in comments:
        if (not isinstance(comment, dict) or set(comment) != {'ref', 'block', 'quote', 'note', 'sha256'}
                or type(comment.get('ref')) is not int or not 0 <= comment['ref'] < len(item.get('refs', []))
                or type(comment.get('block')) is not int or not 0 <= comment['block'] <= 100000
                or not isinstance(comment.get('quote'), str) or not comment['quote'].strip() or len(comment['quote']) > 4096
                or not isinstance(comment.get('note'), str) or not comment['note'].strip() or len(comment['note']) > 4096
                or not isinstance(comment.get('sha256'), str) or not re.fullmatch(r'[a-f0-9]{64}', comment['sha256'])):
            problems.append('invalid comment'); continue
        key = (comment['ref'], comment['block'], comment['quote'], comment['note'], comment['sha256'])
        if key in seen:
            problems.append('duplicate comment'); continue
        seen.add(key)
        try:
            path = url_path(item['refs'][comment['ref']]['url'], root, entry)
            data = bounded_project_file(root, path, EVIDENCE_LIMIT)
            if digest(data) != comment['sha256'] or (item['refs'][comment['ref']].get('sha256') and digest(data) != item['refs'][comment['ref']]['sha256'].lower()):
                raise ValueError('document changed')
        except (ValueError, OSError, UnicodeError, KeyError) as exc:
            problems.append('comment evidence: ' + str(exc))
    return problems


def validate_candidate_bindings(item, ids, root, entry):
    problems = []
    for candidate in item.get('candidates', []):
        if candidate['id'] not in ids:
            continue
        if source_status(root, candidate.get('source'))['status'] != 'match':
            problems.append('selected candidate source unavailable or changed')
        bindings = list(media_bindings(candidate['media'], candidate.get('sha256')))
        if not bindings and candidate['media']['kind'] not in ('text', 'data'):
            problems.append('selected candidate has no bound media')
        for url, expected in bindings:
            try:
                if not isinstance(expected, str) or not re.fullmatch(r'[a-fA-F0-9]{64}', expected):
                    raise ValueError('missing media hash')
                if file_status(url_path(url, root, entry), expected)['status'] != 'match':
                    raise ValueError('media changed')
            except (OSError, ValueError):
                problems.append('selected candidate media unavailable or changed')
    return problems


def validate_choice_candidates(item, answer, root, entry):
    if answer['kind'] == 'choice':
        selected = set(answer['ids'])
        choices = item['question']['response']['choices']
        ids = {c['candidate'] for c in choices if c['id'] in selected and 'candidate' in c}
    else:
        ids = {c['id'] for c in item.get('candidates', [])}
    return validate_candidate_bindings(item, ids, root, entry)


def validate_regions(regions, item, root, entry):
    if not isinstance(regions, list) or len(regions) > 100:
        return ['invalid regions']
    ids = set()
    candidates = {c['id']: c for c in item.get('candidates', [])}
    for region in regions:
        if (not isinstance(region, dict) or set(region) != {'candidateId', 'frame', 'x', 'y', 'w', 'h', 'text'}
                or not isinstance(region.get('candidateId'), str) or region['candidateId'] not in candidates
                or candidates[region['candidateId']]['media']['kind'] not in ('image', 'sprite', 'tilemap')
                or (region.get('frame') is not None and (type(region['frame']) is not int or region['frame'] < 0))
                or any(type(region.get(k)) not in (int, float) or not math.isfinite(region[k]) for k in ('x', 'y', 'w', 'h'))
                or region['x'] < 0 or region['y'] < 0 or region['w'] <= 0 or region['h'] <= 0
                or not isinstance(region.get('text'), str) or len(region['text']) > 4096):
            return ['invalid region']
        ids.add(region['candidateId'])
    return validate_candidate_bindings(item, ids, root, entry)


def validate_feedback(entry, feedback):
    config, root = load_config(entry)
    manifest_path = entry / MANIFEST
    manifest_raw = manifest_path.read_bytes()
    manifest = validate_manifest(json.loads(manifest_raw))
    if not isinstance(feedback, dict) or feedback.get('schema') != 'gamecaden.review-feedback.v1' or feedback.get('writtenBack') is not False or not isinstance(feedback.get('entries'), list):
        raise ValueError('invalid feedback envelope')
    baseline = digest(manifest_raw)
    items = {item['id']: item for item in manifest['items']}
    output = {'writtenBack': False, 'manifestSha256': baseline, 'eligible': [], 'observations': [], 'problems': [],
              'warnings': []}
    if feedback.get('manifestSha256') != baseline:
        output['problems'].append({'itemId': None, 'problems': ['manifest baseline changed']})
    seen = set()
    evidence = {}
    for row in feedback['entries']:
        problems = []
        if not isinstance(row, dict):
            output['problems'].append({'itemId': None, 'problems': ['invalid row']}); continue
        item_id = row.get('itemId')
        item = items.get(item_id) if isinstance(item_id, str) else None
        if not isinstance(item_id, str) or item_id in seen:
            output['problems'].append({'itemId': item_id, 'problems': ['invalid or duplicate item']})
            continue
        seen.add(item_id)
        if item and item.get('reviewPolicy') == 'reference':
            output['problems'].append({'itemId': item_id, 'problems': ['reference item is read-only']})
            continue
        deferred = row.get('deferred') is True
        if 'deferred' in row and (not deferred or row.get('answer') is not None or row.get('decision') is not None):
            problems.append('invalid deferral')
        if 'batch' in row or 'batchId' in row:
            request = item.get('reviewRequest', {}) if item else {}
            if (not request.get('batch') or request['batch'] != row.get('batch') or request['batchId'] != row.get('batchId') or deferred
                    or (item.get('question') and (item.get('candidates') or row.get('answer') != {'kind': 'keep'} or item['question'].get('response', {}).get('mode', 'confirm') != 'confirm'))
                    or (not item.get('question') and (row.get('decision') != 'accept'
                        or len(item['candidates']) != 1 or row.get('checks') != 'pass'))):
                problems.append('invalid batch scope or action')
        if item and 'question' in item:
            output['warnings'].extend({'itemId': item_id, **warning} for warning in reference_warnings(item, root, entry))
            answer = row.get('answer')
            note = row.get('note')
            if feedback.get('manifestSha256') != baseline:
                problems.append('manifest baseline changed')
            if set(row) - {'itemId', 'answer', 'note', 'deferred', 'batch', 'batchId', 'comments', 'regions'} or not isinstance(note, str):
                problems.append('invalid question feedback')
            if answer is not None:
                problems.extend(validate_question_answer(item['question'], answer, note))
                if not problems:
                    problems.extend(validate_choice_candidates(item, answer, root, entry))
                for ref in item.get('refs', []):
                    if not ref.get('sha256') or not ref.get('url'):
                        if 'batch' in row:
                            problems.append('unbound batch evidence')
                        continue
                    try:
                        path = url_path(ref['url'], root, entry)
                        if path not in evidence:
                            evidence[path] = (file_status(path, None).get('actualSha256') if path.suffix.lower() in ('.mp4', '.webm')
                                              else digest(bounded_project_file(root, path, EVIDENCE_LIMIT)))
                        if evidence[path] != ref['sha256'].lower():
                            problems.append('question evidence changed')
                    except (OSError, ValueError):
                        problems.append('question evidence unavailable')
            if 'comments' in row:
                problems.extend(validate_comments(row['comments'], item, root, entry))
            if 'regions' in row:
                problems.extend(validate_regions(row['regions'], item, root, entry))
            if answer is None and not deferred and not row.get('comments') and not row.get('regions') and (not isinstance(note, str) or not note.strip()):
                problems.append('empty question feedback')
            target = {'itemId': item_id}
            if problems:
                output['problems'].append({**target, 'problems': problems})
            else:
                output['observations' if answer is None else 'eligible'].append(target)
            continue
        if item and 'comments' in row:
            problems.extend(validate_comments(row['comments'], item, root, entry))
        candidate = next((c for c in item.get('candidates', []) if c['id'] == row.get('candidateId')), None) if item else None
        if feedback.get('manifestSha256') != baseline or row.get('decisionManifestSha256') != baseline: problems.append('manifest baseline changed')
        if candidate and candidate.get('reviewPolicy') == 'reference':
            output['problems'].append({'itemId': item_id, 'problems': ['comparison candidate is read-only']})
            continue
        if not candidate: problems.append('candidate identity missing or changed')
        if row.get('stale') is not False: problems.append('stale or missing stale state')
        observation = 'decision' in row and row['decision'] is None and (deferred or has_observation(row))
        if row.get('decision') not in ('accept', 'revise', 'reject') and not observation: problems.append('missing decision')
        if not isinstance(row.get('reviewDigest'), str) or not re.fullmatch(r'review:[0-9a-f]{64}', row['reviewDigest']) or row.get('digest') != row.get('reviewDigest'): problems.append('invalid review identity')
        if candidate:
            source = candidate.get('source')
            status = source_status(root, source).get('status')
            if not isinstance(source, dict) or row.get('source') != source or status in ('missing-or-invalid-path', 'missing-or-invalid-hash', 'outside-project'):
                problems.append('original source reference or version hash missing or changed')
            else:
                try:
                    if status == 'changed': problems.append('original source version hash changed')
                    elif status == 'unavailable': problems.append('original source unavailable')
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
            for url, expected in media_bindings(candidate['media'], candidate.get('sha256')):
                if url and expected:
                    try:
                        if digest(url_path(url, root, entry).read_bytes()) != expected.lower(): problems.append('manifest dependency hash changed: ' + url)
                    except (ValueError, OSError, AttributeError): problems.append('manifest dependency unavailable: ' + str(url))
        target = {'itemId': row.get('itemId'), 'candidateId': row.get('candidateId')}
        if problems:
            output['problems'].append({**target, 'problems': problems})
        else:
            output['observations' if observation else 'eligible'].append(target)
    return output


def file_status(path, expected):
    """Stream file hashes for explicit preparation, diagnostics and version checks."""
    valid_hash = isinstance(expected, str) and bool(re.fullmatch(r'[0-9a-fA-F]{64}', expected))
    try:
        if not path.is_file():
            return {'status': 'unavailable'}
        h = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(chunk)
        actual = h.hexdigest()
        return {'status': ('match' if actual == expected.lower() else 'changed') if valid_hash else 'missing-or-invalid-hash', 'actualSha256': actual}
    except OSError:
        return {'status': 'unavailable'}


def source_status(root, source):
    if not isinstance(source, dict) or not isinstance(source.get('path'), str) or not source['path'].strip():
        return {'status': 'missing-or-invalid-path'}
    name = source['path']
    if re.match(r'^(?:[a-zA-Z]:|[\\/])', name) or '..' in re.split(r'[\\/]', name):
        return {'status': 'outside-project'}
    try:
        return file_status(inside(root, root / name), source.get('sha256'))
    except (ValueError, OSError):
        return {'status': 'outside-project'}


def reference_warnings(item, root, entry):
    warnings = []
    supported = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.md', '.markdown', '.txt', '.html', '.htm', '.mp3', '.wav', '.ogg', '.mp4', '.webm'}
    for index, ref in enumerate(item.get('refs', [])):
        url = ref.get('url')
        if not isinstance(url, str) or not url:
            warnings.append({'ref': index, 'issue': 'missing URL', 'action': 'Register a local readable material or original link.'}); continue
        try:
            path = url_path(url, root, entry)
            if not path.is_file():
                raise OSError('missing file')
            ext = path.suffix.lower()
            if ext not in supported:
                warnings.append({'ref': index, 'issue': 'unsupported preview type', 'action': 'Open the original or provide a supported copy.'})
            limit = 2 * 1024 * 1024 if ext in ('.md', '.markdown', '.html', '.htm') else 4 * 1024 * 1024
            if path.stat().st_size > limit and ext not in ('.mp4', '.webm'):
                warnings.append({'ref': index, 'issue': 'preview exceeds size limit', 'action': 'Split the material or open the original.'})
            elif ext in ('.html', '.htm'):
                data = bounded_project_file(root, path, limit)
                if re.search(br'<(?:video|audio|iframe)\b|data:(?:video|audio)/', data, re.I):
                    warnings.append({'ref': index, 'issue': 'compound HTML includes embedded media', 'action': 'Provide separate media and retain the original link.'})
        except (OSError, ValueError):
            warnings.append({'ref': index, 'issue': 'missing, external or unavailable reference', 'action': 'Check registration and open the original link.'})
    return warnings


def diagnose(entry):
    config, root = load_config(entry)
    raw = (entry / MANIFEST).read_bytes()
    manifest = validate_manifest(json.loads(raw))
    binding = config.get('roundFeedback')
    baseline = {'status': 'unbound'}
    if isinstance(binding, dict):
        baseline = {'status': 'match' if digest(raw) == binding.get('manifestSha256') else 'changed', 'sources': {}}
        for key, sha_key in (('report', 'reportSha256'), ('manifestSource', 'manifestSourceSha256')):
            if binding.get(key) is not None:
                baseline['sources'][key] = source_status(root, {'path': binding[key], 'sha256': binding.get(sha_key)})
    declared = manifest['review'].get('baseline')
    declared_refs = declared.get('refs', []) if isinstance(declared, dict) else []
    if not isinstance(declared_refs, list):
        raise ValueError('invalid baseline references')
    refs = [dict(ref, **source_status(root, ref)) if isinstance(ref, dict) else {'status': 'invalid-reference'}
            for ref in declared_refs]
    rows = []
    for item in manifest['items']:
        row = {'itemId': item['id'], 'policy': item.get('reviewPolicy', 'review'),
               'candidates': [], 'referenceWarnings': reference_warnings(item, root, entry)}
        row['requestKind'] = 'reference' if row['policy'] == 'reference' else item.get('reviewRequest', {}).get('kind', 'unclassified')
        if 'question' in item:
            row['responseMode'] = item['question'].get('response', {}).get('mode', 'legacy')
        for candidate in item.get('candidates') or []:
            files = []
            for url, expected in media_bindings(candidate['media'], candidate.get('sha256')):
                try:
                    result = file_status(url_path(url, root, entry, config.get('port')), expected)
                except (ValueError, OSError):
                    result = {'status': 'outside-project-or-nonlocal'}
                files.append({'url': url, **result})
            row['candidates'].append({'candidateId': candidate['id'], 'policy': candidate.get('reviewPolicy', row['policy']),
                                      'source': source_status(root, candidate.get('source')), 'media': files})
        rows.append(row)
    candidates = [c for row in rows for c in row['candidates'] if c['policy'] == 'review']
    counts = {'referenceItems': sum(row['policy'] == 'reference' for row in rows),
              'reviewCandidates': len(candidates),
              'sourceIssues': sum(c['source']['status'] != 'match' for c in candidates),
              'mediaIssues': sum(any(f['status'] != 'match' for f in c['media']) for c in candidates),
              'baselineRefIssues': sum(ref['status'] != 'match' for ref in refs)}
    if (entry / MANIFEST).read_bytes() != raw or load_config(entry) != (config, root):
        raise ValueError('review entry changed during diagnosis')
    return {'readOnly': True, 'toolkit': config.get('toolkit'), 'manifestSha256': digest(raw), 'baseline': baseline, 'baselineRefs': refs,
            'counts': counts, 'items': rows}


def preflight(entry, feedback_path):
    feedback = json.loads(feedback_path.read_text(encoding='utf-8'))
    output = validate_feedback(entry, feedback)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return bool(output['problems'])


def refresh_client(args):
    """Replace only a verified stock client, preserving the complete review binding."""
    import gamecaden as gc
    import gamecaden_project as project
    root = Path(args.root).resolve(strict=True)
    package = Path(__file__).resolve().parents[1]
    entry = project.project_path(root, args.entry)
    stamp = project.prepare_identity(root, package, 'review')
    previous = Path(args.from_package).resolve(strict=True)
    if (entry.is_relative_to(package) or package.is_relative_to(entry)
            or entry.is_relative_to(previous) or previous.is_relative_to(entry)):
        raise ValueError('Keep installed packages and prepared entries separate.')
    old, new = project.inventory(previous), project.inventory(package)
    before = bounded_project_file(root, entry / CONFIG, 65536)
    config = json.loads(before)
    if Path(config['root']) != root or Path(config['entry']) != entry:
        raise ValueError('The prepared entry does not belong to this project.')
    if 'toolkit' in config:
        project.check_stamp(config, project.identity(old))
    raw = bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024)
    validate_manifest(json.loads(raw))
    def resources(data):
        result = {HELPER: 'scripts/' + HELPER}
        for key in data['files']:
            if not key.startswith('panels/review-kit/') or key == 'panels/review-kit/README.md':
                continue
            name = key.removeprefix('panels/review-kit/')
            if ('\\' in name or ':' in name or name in {HELPER, MANIFEST, CONFIG, 'open-review.cmd', 'open-review.command'}
                    or any(part in ('', '.', '..') for part in name.split('/'))):
                raise ValueError('Invalid kit resource.')
            result[name] = key
        return result
    prior, next_files = resources(old), resources(new)
    if (set(config['kitFiles']) != prior.keys() - {HELPER} or not prior.keys() <= next_files.keys()):
        raise ValueError('The previous kit is custom or needs a manual migration. Preserve the adapter.')
    changes = []
    for name, key in next_files.items():
        target = project.project_path(root, entry / name)
        source = project.project_path(package, key)
        project.check_file(source, new['files'][key])
        if name in prior:
            project.check_file(target, old['files'][prior[name]])
        elif os.path.lexists(target):
            raise ValueError(f'Preserve the existing custom file: {name}')
        data = source.read_bytes()
        original = target.read_bytes() if name in prior else None
        if original != data:
            changes.append((target, original, data))
    binding = config.get('roundFeedback')
    def check_frozen():
        if bounded_project_file(root, entry / MANIFEST, 8 * 1024 * 1024) != raw:
            raise ValueError('Prepared manifest changed during client refresh.')
        if binding:
            _, _, actual, _ = round_state(entry, allow_retired_manifest=True)
            if binding != actual:
                raise ValueError('Review changed during client refresh.')
            read_receipt(entry, root, binding)
    check_frozen()
    config['toolkit'] = stamp
    config['kitFiles'] += sorted(next_files.keys() - prior.keys())
    if config != json.loads(before):
        changes.append((entry / CONFIG, before, (json.dumps(config, indent=2) + '\n').encode()))
    if args.apply and changes:
        guard = receipt_lock(receipt_path(entry, root), root) if binding else contextlib.nullcontext()
        with guard:
            if before != bounded_project_file(root, entry / CONFIG, 65536):
                raise ValueError('Configuration changed during client refresh.')
            check_frozen()
            written = []
            try:
                for target, original, data in changes:
                    gc.atomic(target, data, expected=original)
                    written.append((target, original, data))
                check_frozen()
                project.check_entry(root, package, new, entry, 'review', deep=True)
            except BaseException:
                for target, original, data in reversed(written):
                    if target.resolve() != target or target.read_bytes() != data:
                        continue
                    if original is None:
                        target.unlink()
                    else:
                        gc.atomic(target, original, expected=data)
                raise
    print(json.dumps({'entry': str(entry), 'from': project.identity(old), 'toolkit': stamp,
                      'manifestSha256': digest(raw), 'applied': bool(args.apply and changes),
                      'changes': [f.relative_to(entry).as_posix() for f, _, _ in changes]}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command', required=True)
    refresh = subs.add_parser('refresh-client', help='Preview or apply a stock client update without rebuilding the round')
    refresh.add_argument('--root', required=True)
    refresh.add_argument('--entry', required=True)
    refresh.add_argument('--from-package', required=True)
    refresh.add_argument('--apply', action='store_true')
    prep = subs.add_parser('prepare')
    prep.add_argument('--view', choices=('simple','full'), help='Initial review view when the browser has no preference')
    prep.add_argument('--root', required=True); prep.add_argument('--entry', default='deliveries/entries/review'); prep.add_argument('--manifest'); prep.add_argument('--report'); prep.add_argument('--scope'); prep.add_argument('--round'); prep.add_argument('--baseline'); prep.add_argument('--language')
    prep.add_argument('--platform', choices=['windows', 'posix'], default='windows' if os.name == 'nt' else 'posix')
    prep.add_argument('--port', type=int); prep.add_argument('--idle-seconds', type=int, default=900)
    for name in ('open', 'serve', 'preflight', 'diagnose'):
        sub = subs.add_parser(name); sub.add_argument('--entry', required=True)
        if name == 'open': sub.add_argument('--no-browser', action='store_true')
        if name == 'serve': sub.add_argument('--config-sha256')
        if name == 'preflight': sub.add_argument('--feedback', required=True)
    feedback_cmd = subs.add_parser('feedback')
    resolve = subs.add_parser('resolve')
    for command in (feedback_cmd, resolve):
        command.add_argument('--entry')
        command.add_argument('--root')
        command.add_argument('--report')
    feedback_cmd.add_argument('--pending', action='store_true')
    resolve.add_argument('--submission', required=True)
    resolve.add_argument('--item', required=True)
    resolve.add_argument('--result', required=True)
    resolve.add_argument('--work', default='')
    resolve.add_argument('--revision', required=True)
    args = p.parse_args()
    try:
        if args.command == 'prepare':
            if args.port is not None and not 1 <= args.port <= 65535 or args.idle_seconds < 1: raise ValueError('invalid port or idle timeout')
            prepare(args)
        elif args.command == 'refresh-client':
            import gamecaden as gc
            try:
                refresh_client(args)
            except gc.DistributionError as exc:
                raise ValueError(str(exc)) from exc
        elif args.command == 'open': open_entry(Path(args.entry).resolve(), args.no_browser)
        elif args.command == 'serve': serve(Path(args.entry).resolve(), args.config_sha256)
        elif args.command == 'preflight': return int(preflight(Path(args.entry).resolve(), Path(args.feedback)))
        elif args.command == 'diagnose': print(json.dumps(diagnose(Path(args.entry).resolve()), ensure_ascii=False, indent=2))
        else:
            if bool(args.entry) == bool(args.root and args.report) or bool(args.root) != bool(args.report):
                raise ValueError('supply --entry or both --root and --report')
            if args.entry:
                entry = Path(args.entry).resolve()
                if args.command == 'feedback':
                    result = feedback_view(entry, args.pending)
                else:
                    result = resolve_feedback(entry, args.submission, args.item, args.result, args.work, args.revision)
            else:
                root = Path(args.root).resolve(strict=True)
                report_arg = Path(args.report)
                report = (report_arg if report_arg.is_absolute() else root / report_arg).absolute()
                if not report.is_relative_to(root) or '..' in report.relative_to(root).parts:
                    raise ValueError('path escapes project boundary')
                if args.command == 'feedback':
                    result = direct_feedback(root, report, args.pending)
                else:
                    result = resolve_path(root, report, args.submission, args.item, args.result, args.work, args.revision)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr); return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())

"""Project-local entry point for a pinned Gamecaden installation (standard library only).

Copy beside the project's trusted runtime JSON in tools/. Call from the project
root, or use the installed script with --root. Nothing here installs a package,
selects a newer release or deletes a cache.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


PINS = ('tools/gamecaden_runtime.json', 'tools/gamecaden-runtime.json')
TOOLS = {'review': 'review_entry.py', 'overview': 'overview_entry.py',
         'io': 'workflow_io.py', 'governance': 'workflow_governance.py'}
INVENTORY = '.gamecaden-package.json'


def read_json(path, limit=1024 * 1024):
    if path.is_symlink() or path.is_junction() or not path.is_file():
        raise ValueError(f'Expected a regular file: {path}')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f'Oversize configuration: {path}')
    data = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError(f'Expected an object: {path}')
    return data


def pin(root):
    paths = [root / name for name in PINS if os.path.lexists(root / name)]
    if not paths:
        return None
    if len(paths) != 1 or paths[0].resolve() != paths[0]:
        raise ValueError('Use a single, physical Gamecaden runtime binding under tools/.')
    config = read_json(paths[0], 65536)
    values = [config[k] for k in ('plugin_root', 'package_root') if k in config]
    if (not values or any(not isinstance(v, str) or not Path(v).is_absolute() for v in values)
            or len({Path(v) for v in values}) != 1 or not config.get('package_version')
            or not re.fullmatch(r'[0-9a-f]{64}', str(config.get('package_digest', '')))):
        raise ValueError(f'Incomplete or conflicting package binding: {paths[0]}')
    return config


def inventory(package):
    data = read_json(package / INVENTORY)
    files = data['files']
    encoded = (json.dumps(files, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    if (data.get('name') != 'gamecaden' or data.get('format_version') != 1 or not isinstance(files, dict)
            or hashlib.sha256(encoded).hexdigest() != data.get('digest')
            or read_json(package / 'plugin.json').get('version') != data.get('version')):
        raise ValueError('Invalid Gamecaden package identity. Repair the installation first.')
    return data


def identity(data):
    return {'version': data['version'], 'digest': data['digest']}


def check_file(path, record):
    if (path.is_symlink() or path.is_junction() or not path.is_file()
            or path.stat().st_size != record['size']
            or hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']):
        raise ValueError(f'Gamecaden file differs from the bound installation: {path}')


def bound_package(root, actual=None, *, required=False):
    """Check the chosen package before dispatch. No fallback to cache directory order."""
    config = pin(root)
    if config is None:
        if required:
            raise ValueError('No Gamecaden runtime binding under tools/.')
        return None
    package = Path(config.get('plugin_root', config.get('package_root')))
    if actual is not None and package.resolve() != Path(actual).resolve():
        raise ValueError(f'Gamecaden package mismatch. Use the project binding ({config["package_version"]}) for this operation.')
    if package.is_symlink() or package.is_junction() or (package / '.orphaned_at').exists():
        raise ValueError('The pinned installation is linked or retired. Rebind it explicitly.')
    manifest = inventory(package)
    if identity(manifest) != {'version': config['package_version'], 'digest': config['package_digest']}:
        raise ValueError('Gamecaden version or digest differs from the project binding.')
    return package, manifest, config


def prepare_identity(root, package, tool):
    """Unbound standalone kits remain usable. Pinned projects must match before any writes."""
    binding = bound_package(root, package)
    if binding:
        _, data, _ = binding
        for name in ('gamecaden_project.py', TOOLS[tool], *(['overview_panels.py'] if tool == 'overview' else [])):
            check_file(package / 'scripts' / name, data['files']['scripts/' + name])
        prefix = 'panels/review-kit/' if tool == 'review' else 'panels/overview/'
        for key, record in data['files'].items():
            if key.startswith(prefix):
                check_file(package / key, record)
        return identity(data)
    return identity(inventory(package)) if (package / INVENTORY).is_file() else None


def check_stamp(config, expected):
    if config.get('toolkit') != expected:
        observed = config.get('toolkit')
        version = observed.get('version') if isinstance(observed, dict) else 'unversioned'
        raise ValueError(f'Prepared entry uses {version}, expected Gamecaden {expected["version"]} with the pinned digest. '
                         'Refresh the helper, client and configuration without replacing historical feedback.')


def project_path(root, value):
    path = Path(os.path.abspath(root / value))
    if path == root or not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError('Entry must be a physical path inside this project.')
    return path


def check_entry(root, package, data, entry, tool, *, deep=False):
    """Audit generated code, never read candidate media or start a service."""
    entry = project_path(root, entry)
    config = read_json(entry / (tool + '-entry.json'), 65536)
    if Path(config['root']) != root or project_path(root, config['entry']) != entry:
        raise ValueError('Prepared entry belongs to another project or location.')
    check_stamp(config, identity(data))
    if tool == 'review':
        check_file(entry / 'review_entry.py', data['files']['scripts/review_entry.py'])
        expected = {k.removeprefix('panels/review-kit/'): record for k, record in data['files'].items()
                    if k.startswith('panels/review-kit/') and k != 'panels/review-kit/README.md'}
        if set(config['kitFiles']) != set(expected):
            raise ValueError('The review allowlist differs from the pinned kit.')
        if deep:
            for rel, record in expected.items():
                check_file(project_path(root, entry / rel), record)
    else:
        name = {'windows': 'open-project.cmd', 'macos': 'open-project.command', 'linux': 'open-project.sh'}[config['platform']]
        raw = project_path(root, entry / name).read_bytes()
        if 'launcherScript' in config and Path(config['launcherScript']) != package / 'scripts/overview_entry.py':
            raise ValueError('The overview launcher was prepared from a different installation.')
        if 'sha256:' + hashlib.sha256(raw).hexdigest() != config.get('launcher_revision'):
            raise ValueError('The overview launcher changed. Reconcile the project launcher first.')
        launchers = config.get('panelLaunchers', {})
        valid = {stem + Path(name).suffix for stem in ('open-current-review', 'stop-panels')}
        if not isinstance(launchers, dict) or not set(launchers) <= valid:
            raise ValueError('Invalid panel launcher bindings.')
        for extra, revision in launchers.items():
            raw = project_path(root, entry / extra).read_bytes()
            if 'sha256:' + hashlib.sha256(raw).hexdigest() != revision:
                raise ValueError('A managed panel launcher changed. Reconcile the project launcher first.')
    return config


def audit(root, package, data, argv):
    parser = argparse.ArgumentParser(description='Check the pin and the specified or registered panel clients.')
    parser.add_argument('--overview')
    parser.add_argument('--review', action='append', default=[])
    parser.add_argument('--deep', action='store_true', help='Compare the entire stock kit. Check custom adapters separately.')
    options = parser.parse_args(argv)
    reviews = options.review[:]
    if options.overview:
        config = check_entry(root, package, data, options.overview, 'overview')
        if config.get('targets'):
            target = project_path(root, config['targets'])
            declaration = read_json(target, 8 * 1024 * 1024)
            if 'sha256:' + hashlib.sha256(target.read_bytes()).hexdigest() != config['targets_revision']:
                raise ValueError('The registered targets have changed.')
            reviews += [row['entry'] for row in declaration.get('review', [])]
    for rel in dict.fromkeys(reviews):
        try:
            check_entry(root, package, data, rel, 'review', deep=options.deep)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise ValueError(f'{rel}: {exc}') from exc
    return {'toolkit': identity(data), 'package': str(package), 'reviews': len(set(reviews)),
            'overview': bool(options.overview), 'deep': options.deep, 'readOnly': True}


def dispatch(root, tool, args):
    package, data, config = bound_package(root, required=True)
    if tool == 'check':
        print(json.dumps(audit(root, package, data, args), ensure_ascii=False))
        return 0
    python = Path(config['python_executable'])
    if not python.is_absolute() or not python.is_file():
        raise ValueError('The configured project Python is unavailable.')
    script = package / 'scripts' / TOOLS[tool]
    check_file(script, data['files']['scripts/' + script.name])
    if tool == 'overview' and 'scripts/overview_panels.py' in data['files']:
        check_file(package / 'scripts/overview_panels.py', data['files']['scripts/overview_panels.py'])
    # The forwarded parsers accept abbreviated options. Make the authority
    # parameters unambiguous before forwarding any project operation.
    protected = ('--root', '--entry') if tool in ('review', 'overview') else ('--project-root',)
    if any(arg.startswith('--') and arg != '--' and any(flag.startswith(arg.split('=', 1)[0]) and
           flag != arg.split('=', 1)[0] for flag in protected) for arg in args):
        raise ValueError('Spell out project and entry options.')
    if tool in ('review', 'overview'):
        command = args[0] if args else ''
        options = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        options.add_argument('--root', action='append', default=[])
        options.add_argument('--entry', action='append', default=[])
        selected, _ = options.parse_known_args(args[1:])
        if len(selected.root) > 1 or len(selected.entry) > 1:
            raise ValueError('Specify one entry and one project root.')
        if selected.root and (root / selected.root[0]).resolve() != root:
            raise ValueError('The requested root differs from the bound project.')
        if selected.entry:
            project_path(root, selected.entry[0])
            if command not in ('prepare', 'refresh-client'):
                check_entry(root, package, data, selected.entry[0], tool)
        if not selected.root and (command in ('prepare', 'refresh-client') or command in ('feedback', 'resolve') and not selected.entry):
            args = [*args, '--root', str(root)]
    else:
        supplied = [i for i, arg in enumerate(args) if arg.split('=', 1)[0] == '--project-root']
        if supplied:
            i = supplied[0]
            raw = args[i].split('=', 1)[1] if '=' in args[i] else (args[i + 1] if i + 1 < len(args) else '')
            if len(supplied) != 1 or not raw or (root / raw).resolve() != root:
                raise ValueError('The requested root differs from the bound project.')
        else:
            args = [*args, '--project-root', str(root)]
    return subprocess.call([str(python), '-B', '-s', '-X', 'utf8', str(script), *args], cwd=root)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('tool', choices=['check', *TOOLS])
    parser.add_argument('args', nargs=argparse.REMAINDER)
    opts = parser.parse_args()
    try:
        return dispatch(opts.root.resolve(strict=True), opts.tool, opts.args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f'Gamecaden binding: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

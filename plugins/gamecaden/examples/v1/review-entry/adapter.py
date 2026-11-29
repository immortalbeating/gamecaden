"""Anonymous example adapter. Run explicitly when its source ledger changes."""
import argparse
import hashlib
import os
import json
from pathlib import Path

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', default='manifest.json', help='Manifest path relative to the sample project root')
out = (root / parser.parse_args().out).resolve()
if not out.is_relative_to(root):
    raise ValueError('output must be within the sample project')
ledger = json.loads((root / 'ledger.json').read_text(encoding='utf-8'))
items = []
for row in ledger['items']:
    file = root / row['file']
    sha = hashlib.sha256(file.read_bytes()).hexdigest()
    items.append({'id': row['id'], 'title': row['title'], 'group': 'sample', 'candidates': [
        {'id': row['candidateId'], 'sha256': sha,
         'source': {'path': 'ledger.json', 'sha256': hashlib.sha256((root / 'ledger.json').read_bytes()).hexdigest(), 'version': ledger['version'], 'itemId': row['id']},
         'media': {'kind': 'image', 'url': Path(os.path.relpath(file, out.parent)).as_posix()}}]})
manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'anonymous-sample', 'title': 'Sample review', 'entry': {'item': items[0]['id']}, 'baseline': {'label': ledger['version'], 'refs': [{'path': 'ledger.json', 'sha256': hashlib.sha256((root / 'ledger.json').read_bytes()).hexdigest()}]}}, 'items': items}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')

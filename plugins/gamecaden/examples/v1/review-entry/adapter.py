"""Anonymous example adapter. Run explicitly when its source ledger changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', default='manifest.json', help='Manifest path relative to the sample project root')
parser.add_argument('--questions', action='store_true', help='Start on the first question when preparing with review.md')
args = parser.parse_args()
out = (root / args.out).resolve()
if not out.is_relative_to(root):
    raise ValueError('output must be within the sample project')

ledger_bytes = (root / 'ledger.json').read_bytes()
ledger = json.loads(ledger_bytes)
ledger_ref = {'path': 'ledger.json', 'sha256': hashlib.sha256(ledger_bytes).hexdigest()}
items = []
for row in ledger['items']:
    file = root / row['file']
    candidate = {
        'id': row['candidateId'],
        'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
        'source': {**ledger_ref, 'version': ledger['version'], 'itemId': row['id']},
        'media': {'kind': 'image', 'url': Path(os.path.relpath(file, out.parent)).as_posix()},
    }
    items.append({'id': row['id'], 'title': row['title'], 'group': 'sample', 'candidates': [candidate]})

review = {
    'id': 'anonymous-sample',
    'title': 'Sample review',
    'entry': {'item': 'A' if args.questions else items[0]['id']},
    'baseline': {'label': ledger['version'], 'refs': [ledger_ref]},
}
if 'round' in ledger:
    review['round'] = ledger['round']
manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': review, 'items': items}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')

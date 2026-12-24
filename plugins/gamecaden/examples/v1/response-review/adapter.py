"""Create the anonymous companion manifest in this sample project."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / 'scene.md'
binding = {'path': 'scene.md', 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
items = [{'id': 'Q1', 'candidates': [
    {'id': 'soft-v1', 'label': 'Soft', 'source': binding,
     'media': {'kind': 'data', 'fields': {'Palette': 'Soft', 'Contrast': 'Moderate'}}},
    {'id': 'bright-v1', 'label': 'Bright', 'source': binding,
     'media': {'kind': 'data', 'fields': {'Palette': 'Bright', 'Contrast': 'High'}}},
]}]
manifest = {'schema': 'gamecaden.review-manifest.v1',
            'review': {'id': 'response-example', 'round': '1', 'baseline': 'sample-v1'},
            'items': items}
(root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')

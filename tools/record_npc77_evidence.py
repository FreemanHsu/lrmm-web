"""Compare retained before/after exports; run from repository root."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / 'var/t809-assets'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def file_sha(path):
    return sha(path.read_bytes())
def actor_sha(actor):
    return sha(json.dumps(actor, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())
before = json.loads((base / 'before/npc-assets.json').read_text())
after = json.loads((base / 'after/npc-assets.json').read_text())
assert set(after) == set(before) | {'npc:77'}
rows = {}
for key, old in before.items():
    new = after[key]
    assert old == new, key
    old_png = base / 'before' / old['atlas']
    new_png = base / 'after' / new['atlas']
    assert old_png.read_bytes() == new_png.read_bytes(), key
    rows[key] = {'actor_sha256': actor_sha(old), 'png_sha256': file_sha(old_png), 'unchanged': True}
validation = json.loads((base / 'after/npc-assets-validation.json').read_text())
report = {
    'task': 'T809', 'baseline_commit': '10b7e4e',
    'new_resource': 77, 'old_actor_count': len(before), 'old_actors': rows,
    'new_actor_sha256': actor_sha(after['npc:77']),
    'npc77_matches_npc90_png': (base / 'after/npc/77.png').read_bytes() == (base / 'after/npc/90.png').read_bytes(),
    'input_sha256': validation['source_sha256'],
    'output_sha256': {str(path.relative_to(base)): file_sha(path) for part in ('before', 'after') for path in sorted((base / part).rglob('*')) if path.is_file()},
    'evidence_sha256': {path: file_sha(root/path) for path in ('docs/evidence/t555-service-npc-source.json', 'docs/evidence/t804-random-enchant-source.json')},
    'limitations': validation['limitations'] + ['No live shop, actual9C, browser placement or Windows runtime acceptance.'],
}
(base / 'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'old_actors_unchanged': len(rows), 'npc77_png_sha256': file_sha(base / 'after/npc/77.png'), 'report': str(base / 'comparison.json')}))

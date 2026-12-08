"""T816: fixed static gate members only; no game/SQL/config/network access."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from research_return_shop_route import GATE_SHA, RawExt, static_member

image = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
fs = RawExt(image)
try:
    members = {name: static_member(fs, name) for name in GATE_SHA}
finally:
    fs.f.close()
raw = members['s_gate.MYD']
assert len(raw) == 1260 and all(raw[i] == 255 for i in range(0, len(raw), 9))
rows = [[i, *struct.unpack_from('<4H', raw, i + 1)] for i in range(0, len(raw), 9)]
selected = [row for row in rows if row[1] in (113, 114)]
assert selected == [[909, 113, 151, 111, 151], [918, 113, 152, 114, 101], [927, 114, 101, 113, 152]]
references = ['tools/research_return_shop_route.py', 'docs/research/return-to-ordinary-shop.md',
              'docs/research/t791-next-map-frontier.md', 'docs/tasks/T803-map114.md']
result = {
    'scope': 'Original pinned static snapshot; no current-server assertion or new live verification',
    'gate_source_sha256': {name: hashlib.sha256(data).hexdigest() for name, data in members.items()},
    'format': {'bytes': len(raw), 'row_bytes': 9, 'row_count': len(rows), 'marker': 255, 'payload': '<4H'},
    'fields': ['MYD_offset', 'from_zone_idx', 'from_zone_attr', 'dest_zone_idx', 'dest_zone_layer'],
    'all_113_114_outgoing': selected,
    'ordinary_113_to_116': [row for row in selected if row[1] == 113 and row[3] == 116],
    'other_114_outgoing': [row for row in selected if row[1] == 114 and row[3] != 113],
    'historical_116_clue': {
        'source': 'docs/research/return-to-ordinary-shop.md, T088 historical NPC excerpt',
        'npc': 300, 'type': 51, 'map': 113, 'position': [63, 41],
        'quest': 'quest54.lua', 'quest_sha256': '7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7',
        'prototype_offset': '0xa3', 'source_lines': [1, 54], 'target_zone_layer': [116, 254],
        'limitations': 'Historical report reused, not new script analysis; prerequisites/consumption/return route unreviewed',
    },
    'reference_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in references},
}
print(json.dumps(result, ensure_ascii=False, indent=2) + '\n', end='')

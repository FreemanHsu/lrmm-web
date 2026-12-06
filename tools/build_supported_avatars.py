"""Build the evidenced baseline outfit and a compact browser resource index.

The default input is a reviewed historical fixture, not a live account query.
Runtime selects only exact character/equipment matches from this cache.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from build_avatar import build_avatar
from decode import CLIENT, OUT, PROJECT
from entry import map_entry
from gameplay import inventory_entry


def build():
    entry = json.loads((PROJECT / 'tests/fixtures/entry-packets.json').read_text())
    # Fixture containers differ; find only a 0x66 packet, never authentication data.
    def packets(value):
        if isinstance(value, str):
            try:
                yield bytes.fromhex(value)
            except ValueError:
                pass
        elif isinstance(value, list):
            for item in value:
                yield from packets(item)
        elif isinstance(value, dict):
            for item in value.values():
                yield from packets(item)
    player = map_entry(next(b for b in packets(entry) if b[:1] == b'\x66'), 0)['player']
    fixture = json.loads((PROJECT / 'tests/fixtures/gameplay-fixture.json').read_text())
    equipment = inventory_entry(next(b for b in packets(fixture) if b[:1] == b'\x68'))['equipment']
    folder = OUT / 'appearance'
    folder.mkdir(parents=True, exist_ok=True)
    for color in sorted({65535, player['color']}):
        with tempfile.TemporaryDirectory(dir=folder, prefix='.build-') as temporary:
            actor = build_avatar(CLIENT, temporary, player['type'], equipment['1']['item'], equipment['3']['item'], color)
            shutil.copytree(temporary, folder / actor['key'], dirs_exist_ok=True)
    catalog = {}
    for path in sorted(folder.glob('*/avatar.json')):
        actor = json.loads(path.read_text())
        key = f"{actor['character_type']}:{actor['equipment']['weapon']['item']}:{actor['equipment']['armor']['item']}:{actor.get('color',65535)}"
        runtime = {name: actor[name] for name in ('key', 'atlas', 'atlas_columns', 'tile_width', 'tile_height',
                   'anchor', 'character_type', 'equipment', 'limitations', 'supported')}
        runtime['color'] = actor.get('color',65535)
        runtime['clips'] = [{k: v for k, v in clip.items() if k in ('action', 'direction', 'duration_ms')} |
                            {'steps': [{'tile': step['tile'], 'ms': step['ms']} for step in clip['steps']]}
                            for clip in actor['clips']]
        catalog[key] = runtime
    (OUT / 'avatar-assets.js').write_text('window.LRMM_AVATARS=' + json.dumps(catalog, separators=(',', ':')) + ';\n')
    return catalog


if __name__ == '__main__':
    print(json.dumps({'built_combinations': list(build()), 'basis': 'reviewed historical packet fixtures'}))

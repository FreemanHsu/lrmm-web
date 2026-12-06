"""Build the evidenced baseline outfit and a compact browser resource index.

The default input is a reviewed historical fixture, not a live account query.
Runtime selects only exact character/equipment matches from this cache.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from build_avatar import RENDER_PROFILE, build_avatar
from entry import map_entry
from gameplay import inventory_entry

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / 'web'


def build(client_root=None):
    if client_root is None:
        from decode import CLIENT
    else:
        CLIENT = Path(client_root)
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
    combinations = [(player['type'], equipment['1']['item'], equipment['3']['item'], color,
                     'reviewed historical packet fixtures')
                    for color in sorted({65535, player['color']})]
    # Conditional resource support only: the chosen creation head is known, but
    # this build does not assert any live or initial Zone equipment snapshot.
    combinations.append((0, 0, 0, 8569,
                         'conditional ordinary type0 empty equipment; chosen creation head8569; not live state'))
    for character_type, weapon, armor, color, basis in combinations:
        with tempfile.TemporaryDirectory(dir=folder, prefix='.build-') as temporary:
            actor = build_avatar(CLIENT, temporary, character_type, weapon, armor, color)
            actor['build_basis'] = basis
            (Path(temporary) / 'avatar.json').write_text(json.dumps(actor, ensure_ascii=False, indent=2) + '\n')
            shutil.copytree(temporary, folder / actor['key'], dirs_exist_ok=True)
    catalog = collect_catalog(folder)
    (OUT / 'avatar-assets.js').write_text('window.LRMM_AVATARS=' + json.dumps(catalog, separators=(',', ':')) + ';\n')
    return catalog


def collect_catalog(folder):
    """Publish only packs rebuilt under the corrected layer/empty contract."""
    catalog = {}
    for path in sorted(folder.glob('*/avatar.json')):
        actor = json.loads(path.read_text())
        if actor.get('render_profile') != RENDER_PROFILE:
            continue
        rendering = actor.get('color_rendering', {})
        color = actor.get('color')
        if type(color) is not int or not 0 <= color <= 65535 or rendering.get('layer') != 4:
            continue
        if rendering.get('mode') != ('original_pixels' if color == 65535 else 'hair_tint'):
            continue
        if color != 65535 and not actor.get('key', '').endswith(f'-c{color}-{RENDER_PROFILE}'):
            continue
        key = f"{actor['character_type']}:{actor['equipment']['weapon']['item']}:{actor['equipment']['armor']['item']}:{actor.get('color',65535)}"
        runtime = {name: actor[name] for name in ('key', 'atlas', 'atlas_columns', 'tile_width', 'tile_height',
                   'anchor', 'character_type', 'equipment', 'limitations', 'supported', 'render_profile', 'color_rendering')}
        runtime['color'] = color
        if 'build_basis' in actor:
            runtime['build_basis'] = actor['build_basis']
        runtime['clips'] = [{k: v for k, v in clip.items() if k in ('action', 'direction', 'duration_ms')} |
                            {'steps': [{'tile': step['tile'], 'ms': step['ms']} for step in clip['steps']]}
                            for clip in actor['clips']]
        catalog[key] = runtime
    return catalog


if __name__ == '__main__':
    print(json.dumps({'built_combinations': list(build()), 'basis': 'reviewed historical fixtures and conditional empty type0 creation-head support'}))

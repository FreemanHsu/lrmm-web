"""Resolve dye colors against the published appearance banks, without duplicating animation data."""
import json
import shutil
import tempfile
from pathlib import Path

from build_avatar import render_pack
from characters import HEADS, build_portraits, collect_catalog

DYES = (8569, 23017, 22176)


def index(path, name):
    prefix = 'window.' + name + '='
    source = path.read_text().strip()
    if not source.startswith(prefix) or not source.endswith(';'):
        raise ValueError('Unexpected motion index')
    return json.loads(source[len(prefix):-1])


def build(client, source, output):
    base = index(source/'avatar-assets.js', 'LRMM_AVATARS')
    banks = index(source/'gear-motion.js', 'GEAR_MOTION')['packs']
    colors = [(t, tint) for t, default in enumerate(HEADS) for tint in DYES if tint != default]
    build_portraits(client, output, colors)
    (output/'appearance').mkdir(exist_ok=True)
    for t, tint in colors:
        for bank in (0, 1, 2, 3, 4, 9):
            typical = (base[f'{t}:{5911+t if bank else 0}:0:{HEADS[t]}'] if bank < 2
                       else banks[f'{t}-{bank}'])
            equip = typical['equipment']
            if (typical['character_type'] != t or typical['color'] != HEADS[t] or
                    (equip['weapon']['image_number'] or 0) != bank or equip['armor']['item'] or
                    typical['color_rendering']['layer'] != 4):
                raise ValueError('Unexpected default appearance')
            with tempfile.TemporaryDirectory(dir=output) as temp:
                directory = Path(temp)
                render_pack(client, directory/'actor', t, tint, equip['weapon'], equip['armor'])
                actor, = collect_catalog(directory).values()
                for key in ('equipment', 'character_type', 'render_profile', 'color_rendering',
                            'tile_width', 'tile_height', 'atlas_columns', 'anchor', 'clips'):
                    if actor[key] != typical[key]:
                        raise ValueError(f'Appearance {t}/{bank}/{tint} changed {key}')
                target = output/'appearance'/f'dye-{t}-{bank}-{tint}.png'
                shutil.copyfile(directory/'actor/atlas.png', target)

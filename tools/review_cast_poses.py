"""Rebuild player sprites from the supplied client and check action 3 in the browser catalog."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from build_avatar import build_avatar
from build_supported_avatars import ordinary_banks

WEB = Path(__file__).resolve().parents[1] / 'web'
SOURCES = (
    '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
    'e3bd541cfc0e54f07e6aa57e4899939d8937a5a64257b68175eaee1f62f6b7af',
    '3055cfe1a9c576ea9e4ce09241a086f76194b05e4a2a2a8215be6536fd9010d2',
    'a5672540f21583ec8a82cf3593b01de901282b928fd2e63abaee9a93248f8f0c',
)


def cast_clips(pack):
    clips = [c for c in pack['clips'] if c['action'] == 3]
    if sorted(c['direction'] for c in clips) != list(range(8)):
        raise ValueError(f"Invalid cast directions in {pack['key']}")
    return sorted(clips, key=lambda c: c['direction'])


def check(root, key, pack, tmp):
    kind, weapon, armor, color = map(int, key.split(':'))
    source = build_avatar(root, tmp, kind, weapon, armor, color)
    if source['source_sha256'][f'data/sprite/hg{kind}00.ina'] != SOURCES[kind]:
        raise ValueError(f'Unexpected source timeline for {key}')
    for field in ('key', 'atlas', 'anchor', 'atlas_columns', 'tile_width', 'tile_height',
                  'character_type', 'color', 'equipment', 'render_profile', 'supported'):
        if source[field] != pack[field]:
            raise ValueError(f'{key} mismatch in {field}')
    durations = [50, 25] * 10 + ([50] if kind >= 2 else [])
    counts = Counter(packs=1)
    with Image.open(tmp / 'atlas.png') as original, Image.open(WEB / source['atlas']) as actual:
        if original.mode != 'RGBA' or actual.mode != original.mode or actual.size != original.size:
            raise ValueError(f'{key} atlas format')
        w, h, cols = (source[k] for k in ('tile_width', 'tile_height', 'atlas_columns'))
        for expected, clip in zip(cast_clips(source), cast_clips(pack)):
            steps = expected['steps']
            if ([s['ms'] for s in steps] != durations or clip['duration_ms'] != sum(durations)
                    or clip['steps'] != [dict(tile=s['tile'], ms=s['ms']) for s in steps]):
                raise ValueError(f"{key} timing or tile mismatch at direction {clip['direction']}")
            counts['clips'] += 1
            for step in steps:
                tile = step['tile']
                x, y = tile % cols * w, tile // cols * h
                box = (x, y, x + w, y + h)
                if original.crop(box).tobytes() != actual.crop(box).tobytes():
                    raise ValueError(f'{key} RGBA mismatch at tile {tile}')
                counts['steps'] += 1
                counts['ticks'] += step['ms'] // 25
                counts['mirrored_layers'] += sum(ref['mirror'] for ref in step['refs'])
    return counts


def review(root):
    script = (WEB / 'avatar-assets.js').read_text().strip()
    catalog = json.loads(script.removeprefix('window.LRMM_AVATARS=').removesuffix(';'))
    required = {f'{t}:{w}:{a}:{c}' for t, w, a, c, _ in ordinary_banks()}
    if not required.issubset(catalog):
        raise ValueError('Missing ordinary banks')
    totals = [Counter() for _ in SOURCES]
    for key, pack in catalog.items():
        with TemporaryDirectory(prefix='cast-check-') as tmp:
            totals[pack['character_type']].update(check(root, key, pack, Path(tmp)))
    return totals


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    print(json.dumps(review(parser.parse_args().client_root)))

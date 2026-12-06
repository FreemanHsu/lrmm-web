#!/usr/bin/env python3
"""T169: fingerprinted original creation figures, action/direction/step 0 only.

No game, network, equipment catalog, or build_avatar/decode side effects. Pillow
is imported only after every original source passes the fingerprint gate.
"""
import argparse
import os
from pathlib import Path
import struct
import tempfile

try:
    from . import build_character_heads as heads
except ImportError:
    import build_character_heads as heads

from ina import parse_ina_bytes, resolve
from research_core_icons import an_frames

ROOT = heads.ROOT
OUTPUT = ROOT / 'var/t169-creation-preview'
PRODUCTION_OUTPUT = ROOT / 'web/character-creation'
PROFILE = '1707-creation-figure-a0-d0-s0-v1'
MANIFEST = 'character-creation-preview.json'
BuildError, require, digest, write_json = heads.BuildError, heads.require, heads.digest, heads.write_json
SOURCE_SHA256 = dict(heads.SOURCE_SHA256, **{
    'data/sprite/he000.an': 'eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3',
    'data/sprite/hb000.an': 'b3295a93eeb0978b8f2a9603e1041be04f982b43b9d3576c0935cb96e4e66337',
    'data/sprite/he100.an': '8820850bd9e472c0635c47002912783d30d8d07836aa1135871077ba01197b6e',
    'data/sprite/hb100.an': '6b892d4eff1627bc45a4dfe7c2fe05ee61beec55bd3c280a6447456c3dd5b132',
    'data/sprite/he200.an': 'ad43f2a9fb0a06f811151d71874130ebb50fa9307dcac7d246eced2d942a6a2d',
    'data/sprite/hb200.an': '2b0cbdeb8547d1819239a2c5ff24953ddbc9db1b4a358f36ec050a9d8627dc9c',
    'data/sprite/he300.an': 'fa8abd042d05e5f1c1facefe0f211afe276788c35601ce7868728a195a08552d',
    'data/sprite/hb300.an': '15683eadb3919731aa535946a6f08943870e97b2d5b60f21a9c5141513117af5',
})
EXTRA_WINDOWS = [
    (0x424538, 51, '94ba5d43ea0cffd4b4fc93cc440dbb603f291dd40cda8e3e1003eba39d1bf0c0'),
    (0x458e40, 156, '9131d23276a9ddf5be0cd06ce05f3b34f6e406dfa1a039d3103feabae90045d9'),
    (0x458ee0, 84, 'e2445166969ddac899b8b6c0b50cf9074ddb56bbd88ed05abdb31b1b97582e3c'),
    (0x45b328, 97, 'b6074803b87612938b87b2da4f785060f4bae9a18523df0cfd3386b90a65f22b'),
    (0x45b8d7, 169, '42410f070a8a890834d4c1d8b6cb8f0813b5c5850d734cc6600522f1380685a9'),
    (0x45b972, 212, '83f64114a4b9972ea6800173bea11e39628d532cf445e0982ec1bd12360028a1'),
    (0x45bab0, 37, '52293cbf4be34a5cf17891adaf36c5ae39bdf31fe5b9b56337abd5f2ce4b4ddd'),
    (0x454ca0, 156, '2d61e2fc0297400ef047e227cf4d9ac54b23abbb8726fc16b10b01a8e9bc5ce2'),
    (0x458f9b, 33, 'ad8a69c57a14bfda18d61967f0df3312b39f7530502440bf545d80e233c1eb9d'),
    (0x455070, 100, 'e0effe9930c5f3018a915dc569148e2b0884fb972abecaa2a374a21cd11a6823'),
]
LIMITATIONS = [
    'Offline original creation figure reconstruction; no Windows running visual comparison.',
    'Only action 0, direction 0, step 0; no animation or other equipment/state.',
    'RGB555 and RGB565 exported separately; active Windows display mode unknown.',
    'AN origins preserved; original screen/control geometry, backdrop and clipping not recreated.',
    'No browser integration, network, account, creation/save or live-server validation.',
]


def checked_output(path):
    path = Path(path).expanduser().resolve()
    require(OUTPUT.resolve() == OUTPUT.absolute(), 'Dedicated output root must not be a symlink')
    require(PRODUCTION_OUTPUT.resolve() == PRODUCTION_OUTPUT.absolute(), 'Production output must not be a symlink')
    require(path == OUTPUT or OUTPUT in path.parents or path == PRODUCTION_OUTPUT, 'Output must be a dedicated creation resource directory')
    return path


def source_color(word, output_format, tint=None):
    """Ordinary sprites: null skips; zero overwrites; 565 green low bit stays 0."""
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    if word is None:
        return None
    require(type(word) is int and 0 <= word <= 65535, 'Invalid source word')
    if tint is not None:
        return heads.tint_word(word, tint, output_format)
    if output_format == 'RGB555':
        return word
    return ((word >> 10 & 31) << 11) | ((word >> 5 & 31) << 6) | (word & 31)


def draw_order(step, direction=0):
    """45b900: order 0..7, first matching target layer, even if disabled."""
    return [next((i for i, layer in enumerate(step['layers'])
                  if layer['order'][direction] == order), None) for order in range(8)]


def creation_mapping(ina, character_type):
    require(type(character_type) is int and character_type in range(4), 'Unsupported type')
    require(ina['directions'] == 8 and ina['enabled'] == [0, 0, 1, 0, 1, 0, 0, 0],
            'Unexpected original enabled layers')
    require(ina['names'][2] == f'he{character_type}00' and
            ina['names'][4] == f'hh{character_type}00', 'Unexpected original layer names')
    actions = [a for a in ina['actions'] if a['id'] == 0]
    require(len(actions) == 1, 'Missing or duplicate creation action 0')
    action, step = actions[0], actions[0]['steps'][0]
    mapping = {1: (2, 'hb'), 2: (2, 'he'), 4: (4, 'hh')}
    result = []
    for target in draw_order(step):
        if target not in mapping:
            continue
        timeline, prefix = mapping[target]
        rec = step['layers'][timeline]
        require(rec['frame'] >= 0 and rec['flags'] == 32, 'Unsupported creation visibility/flags')
        require(rec['raw_aux'] == [0, 0, 0], 'Unsupported creation placement offset')
        frame, mirror = resolve(ina, action, step, timeline, 0)
        require(frame == 0 and not mirror, 'Unsupported creation frame/mirror')
        result.append(dict(layer=target, timeline_layer=timeline, frame=frame, mirror=mirror,
                           order=step['layers'][target]['order'][0],
                           an=f'data/sprite/{prefix}{character_type}00.an',
                           stride=ina['strides'][timeline], banks=ina['banks'][timeline],
                           flags=rec['flags'], rotation=rec['rotation'], raw_aux=rec['raw_aux'],
                           tint='avatar_head' if target == 4 else None))
    require({r['layer'] for r in result} == {1, 2, 4}, 'Missing creation layer in draw order')
    return step, result


def compose(parts, bounds, tint, output_format):
    """Ordered opaque overwrite, preserving transparency and the original anchor."""
    left, top, right, bottom = bounds
    width, height = right - left, bottom - top
    require(width > 0 and height > 0, 'Invalid canvas bounds')
    canvas = [None] * (width * height)
    for ref, words in parts:
        x, y = ref['source_xy']
        w, h = ref['w'], ref['h']
        require(len(words) == w * h and left <= x and top <= y and
                x + w <= right and y + h <= bottom, 'Layer outside canvas')
        for i, word in enumerate(words):
            if word is not None:
                canvas[(y - top + i // w) * width + x - left + i % w] = source_color(
                    word, output_format, tint if ref['layer'] == 4 else None)
    return canvas


def build_character_creation_preview(client_root, output_dir=OUTPUT):
    output = checked_output(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / MANIFEST).unlink(missing_ok=True)
    missing, mismatched = [], []
    try:
        client = Path(client_root).expanduser()
        missing = [name for name in SOURCE_SHA256 if not (client / name).is_file()]
        require(not missing, 'Missing original resources: ' + ', '.join(missing))
        blobs = {name: (client / name).read_bytes() for name in SOURCE_SHA256}
        hashes = {name: digest(blob) for name, blob in blobs.items()}
        mismatched = [name for name, expected in SOURCE_SHA256.items() if hashes[name] != expected]
        require(not mismatched, 'Fingerprint mismatch: ' + ', '.join(mismatched))
        rows = heads.verify_exe(blobs['MixMaster.exe'])
        for va, size, expected in EXTRA_WINDOWS:
            require(digest(heads.pe_read(blobs['MixMaster.exe'], va, size)) == expected,
                    f'Changed code window {va:#x}')
        require(heads.pe_read(blobs['MixMaster.exe'], 0x51bf00, 9) == b'hb%d%02d\0',
                'Changed default body resource format')
        from PIL import Image
        from build_core_icons import decode_words
        references, raw_frames, all_parts = [], [], []
        for t in range(4):
            ina_name = f'data/sprite/hg{t}00.ina'
            ina = parse_ina_bytes(blobs[ina_name])
            step, refs = creation_mapping(ina, t)
            parts = []
            for ref in refs:
                frames = an_frames(blobs[ref['an']])
                frame = frames[ref['frame']]
                require(frame is not None, 'Missing original frame')
                words = decode_words(frame)
                require(any(w is not None for w in words), 'Empty original frame')
                ref.update(w=frame['w'], h=frame['h'], source_xy=[frame['x'], frame['y']],
                           anchor=[-frame['x'], -frame['y']], an_frame_offset=frame['offset'],
                           an_frame_count=len(frames), payload_sha256=digest(frame['payload']),
                           source_sha256=hashes[ref['an']], opaque_pixels=sum(w is not None for w in words))
                parts.append((ref, words))
                raw_frames.append(dict(character_type=t, layer=ref['layer'], words=words))
            bounds = [min(r['source_xy'][0] for r in refs), min(r['source_xy'][1] for r in refs),
                      max(r['source_xy'][0] + r['w'] for r in refs),
                      max(r['source_xy'][1] + r['h'] for r in refs)]
            references.append(dict(character_type=t, ina=ina_name, ina_sha256=hashes[ina_name],
                                   action=0, direction=0, step=0, ina_step_offset=step['offset'],
                                   draw_order=[r['layer'] for r in refs], layers=refs, bounds=bounds,
                                   anchor=[-bounds[0], -bounds[1]],
                                   inactive_layers=[0, 3, 5, 6, 7], unresolved_layers=[]))
            all_parts.append(parts)
        cell_w = max(r['bounds'][2] - r['bounds'][0] for r in references)
        cell_h = max(r['bounds'][3] - r['bounds'][1] for r in references)
        atlases = {fmt: Image.new('RGBA', (cell_w * 3, cell_h * 4)) for fmt in ('RGB555', 'RGB565')}
        manifest = dict(profile=PROFILE, supported=True, content='original static creation figure',
                        candidates=[], references=references, source_sha256=hashes,
                        code_windows=[dict(va=f'{va:#x}', size=n, sha256=s)
                                      for va, n, s in heads.CODE_WINDOWS + EXTRA_WINDOWS],
                        atlases={fmt: f'creation-preview-{fmt.lower()}.png' for fmt in atlases},
                        atlas_size=[cell_w * 3, cell_h * 4], raw_pixels='creation-preview-pixels.json',
                        color_rules=dict(untinted='RGB555 source; RGB565=(r5<<11)|(g5<<6)|b5',
                                         hair='floor((source_word&31)*tint_channel5/31); same packing',
                                         alpha='null transparent; source zero opaque; ordered overwrite',
                                         rgba='floor(channel*255/max); max=31 except green565=63'),
                        placement='Union of original AN rectangles; no trim/resize; anchor is negative union origin',
                        unresolved_layers=[], limitations=LIMITATIONS)
        with tempfile.TemporaryDirectory(prefix='.build-', dir=output) as temporary:
            folder = Path(temporary)
            for t, row in enumerate(rows):
                ref = references[t]
                l, top, r, b = ref['bounds']
                for option, tint in enumerate(row['avatar_heads']):
                    names, alpha_bounds = {}, None
                    for fmt, atlas in atlases.items():
                        words = compose(all_parts[t], ref['bounds'], tint, fmt)
                        image = Image.new('RGBA', (r - l, b - top))
                        image.putdata([heads.rgba(word, fmt) for word in words])
                        alpha_bounds = list(image.getchannel('A').getbbox())
                        name = f'type{t}-head{tint}-{fmt.lower()}.png'
                        image.save(folder / name)
                        names[fmt] = name
                        atlas.paste(image, (option * cell_w, t * cell_h))
                    manifest['candidates'].append(dict(character_type=t, name=row['name'], option=option,
                        control_id=0x35 + option, avatar_head=tint, reference=t, images=names,
                        crop=[option * cell_w, t * cell_h, r - l, b - top],
                        bounds=ref['bounds'], anchor=ref['anchor'], alpha_bounds=alpha_bounds))
            for fmt, atlas in atlases.items():
                atlas.save(folder / manifest['atlases'][fmt])
            write_json(folder / manifest['raw_pixels'], dict(encoding='row-major uint16; null transparent', frames=raw_frames))
            manifest['output_sha256'] = {p.name: digest(p.read_bytes()) for p in sorted(folder.iterdir())}
            write_json(folder / MANIFEST, manifest)
            write_json(folder / 'build-report.json', dict(status='passed', profile=PROFILE, candidates=12,
                       layers=12, missing=[], mismatched=[], skipped=[], unresolved_layers=[],
                       source_sha256=hashes, output_sha256=manifest['output_sha256'], limitations=LIMITATIONS))
            for p in sorted(folder.iterdir(), key=lambda p: p.name == MANIFEST):
                os.replace(p, output / p.name)
        return manifest
    except (OSError, ValueError, IndexError, KeyError, struct.error, ImportError) as exc:
        with tempfile.TemporaryDirectory(prefix='.failed-', dir=output) as temporary:
            path = Path(temporary) / 'build-report.json'
            write_json(path, dict(status='failed', profile=PROFILE, error=str(exc), missing=missing,
                                  mismatched=mismatched, skipped=[], usable_manifest=False))
            os.replace(path, output / path.name)
        raise BuildError(str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        result = build_character_creation_preview(args.client_root, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'Creation preview failed: {exc}\n')
    print(f"Built {len(result['candidates'])} static candidates in {args.output}")


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""T163: fingerprinted creation-page layer-4 hair crops, entirely offline.

The twelve avatar_head values are tint words, NOT image IDs. Output deliberately
contains only the original hair layer, not fabricated complete portrait art.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_core_icons import an_frames
from research_character_options import check_archive, pe_read
from ina import parse_ina_bytes, resolve

OUTPUT = ROOT / 'var/t163-character-heads'
PROFILE = '1707-creation-hair-layer4-v1'
MANIFEST = 'character-heads.json'
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
    'data/sprite/hg100.ina': 'e3bd541cfc0e54f07e6aa57e4899939d8937a5a64257b68175eaee1f62f6b7af',
    'data/sprite/hg200.ina': '3055cfe1a9c576ea9e4ce09241a086f76194b05e4a2a2a8215be6536fd9010d2',
    'data/sprite/hg300.ina': 'a5672540f21583ec8a82cf3593b01de901282b928fd2e63abaee9a93248f8f0c',
    'data/sprite/hh000.an': '2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417',
    'data/sprite/hh100.an': '920b1714886bf18d64da4d3085ab41f33f204eed26305c222e612e9f0dfc8c90',
    'data/sprite/hh200.an': '1f7129af5f4acec5cbaa04bf686843418b311d5cd901a7ef84df8f565360e431',
    'data/sprite/hh300.an': '80824c594771c6f08c1d16bf01548fefc62a6205d967b80d3a7d42ee3e05918a',
}
# VA, byte length, SHA-256 of the exact original PE window; see research note.
CODE_WINDOWS = [
    (0x4244c0, 64, 'aea9c85e8a1317264710b1fc3008151ec557f1768a9c3e69679248506a431992'),
    (0x45aeb0, 11, '1b1f22f9865dd80b7feec47f2ac682d12500b167181797d6f5f2734cea8c8657'),
    (0x45b1ce, 33, '012f37ceb9d4cb15a707dcf3347eac544c4979539774bb0dfc440bb3ec9334da'),
    (0x45b680, 43, 'a8e62feb41bb832d2fd7a9fcc28cea3da410d01f37b204932e8a451ae9d6912d'),
    (0x4932a5, 129, '0188fd8771b42cddd0f2b269278956e1cec90bd4e381f59a988b2059f63a5706'),
    (0x45ba85, 41, 'b2983eb436fe75f4873cb9104c530b8f74a28dfb403d1645c8bf9aa1ab05f67f'),
    (0x45ac19, 73, '1614705f8b4ada7cf05eef96cabdc32c64efbc4dbcf77ed43b9a89e7ef4ec3d7'),
    (0x4543e0, 72, '4ed94e6efe6d5912015d91d338aded266750102dc6b1fb21fbc9e768e79064b1'),
    (0x454536, 126, 'ace490993ea139ea1761a35991102227b155d11d73893917a499a8e80b771f4d'),
    (0x454610, 72, '4ed94e6efe6d5912015d91d338aded266750102dc6b1fb21fbc9e768e79064b1'),
    (0x454766, 126, '661175c9c0455ce4d11a97b2f416586bf14fd0bdca3800f89bd5e0ea40feb370'),
]
LIMITATIONS = [
    'Hair layer 4 only; these crops are not complete faces or portraits.',
    'Original creation draw selects action 0, direction 0, step 0; no animation export.',
    'No Windows running screenshot or pixel/position comparison has been performed.',
    'Both static RGB555 and RGB565 branches exported; active Windows display mode unknown.',
    'Original full figure additionally uses he/body layers; screen control placement not recreated.',
    'No browser integration, network, account, character creation or persistence validation.',
]


class BuildError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise BuildError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def configured_client_root():
    """Use existing environment/config mechanism; never expose other settings."""
    value = os.environ.get('LRMM_CLIENT_ROOT')
    if not value:
        from settings import local_config
        value = local_config().get('client_root')
    require(isinstance(value, str) and bool(value), 'Missing client resource root')
    return Path(value).expanduser()


def checked_output(path):
    path = Path(path).expanduser().resolve()
    # A symlink replacing the dedicated root must not redirect output elsewhere.
    require(OUTPUT.resolve() == OUTPUT.absolute(), 'Dedicated output root must not be a symlink')
    require(path == OUTPUT or OUTPUT in path.parents, 'Output must be within var/t163-character-heads')
    return path


def tint_word(word, tint, output_format):
    """4543e0/454610: masked RGB555 channels, low B5 intensity, integer /31.

    These sprite blitters MASK tint bit15, unlike the separate core-icon path.
    65535 is handled by the caller's uncolored branch and is not accepted here.
    """
    require(type(word) is int and 0 <= word <= 65535, 'Invalid source word')
    require(type(tint) is int and 0 <= tint < 65535, 'Invalid explicit tint')
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    r, g, b = ((word & 31) * (tint >> shift & 31) // 31 for shift in (10, 5, 0))
    return (r << 10 | g << 5 | b) if output_format == 'RGB555' else (r << 11 | g << 6 | b)


def rgba(word, output_format):
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    if word is None:
        return (0, 0, 0, 0)
    if output_format == 'RGB555':
        return tuple((word >> s & 31) * 255 // 31 for s in (10, 5, 0)) + (255,)
    return ((word >> 11 & 31) * 255 // 31, (word >> 5 & 63) * 255 // 63,
            (word & 31) * 255 // 31, 255)


def reference(ina_data, an_data, character_type):
    require(type(character_type) is int and character_type in range(4), 'Unsupported type')
    from build_core_icons import decode_words
    ina = parse_ina_bytes(ina_data)
    require(ina['directions'] == 8 and ina['enabled'][4] == 1 and
            ina['names'][4] == f'hh{character_type}00', 'Unexpected head layer mapping')
    actions = [a for a in ina['actions'] if a['id'] == 0]
    require(len(actions) == 1, 'Missing or duplicate creation action 0')
    action, step = actions[0], actions[0]['steps'][0]
    layer = step['layers'][4]
    require(layer['frame'] >= 0 and layer['flags'] & 0xf0 > 0x10,
            'Hidden creation head reference')
    require(layer['raw_aux'] == [0, 0, 0], 'Unsupported creation placement offset')
    frame_id, mirror = resolve(ina, action, step, 4, 0)
    require(frame_id == 0 and not mirror, 'Unexpected creation frame/mirror')
    frames = an_frames(an_data)
    require(frame_id < len(frames) and frames[frame_id] is not None, 'Missing head frame')
    frame = frames[frame_id]
    words = decode_words(frame)
    require(any(v is not None for v in words), 'Empty head pixels')
    meta = dict(ina=f'data/sprite/hg{character_type}00.ina',
                an=f'data/sprite/hh{character_type}00.an', layer=4, action=0,
                direction=0, step=0, frame=frame_id, mirror=mirror,
                ina_step_offset=step['offset'], an_frame_offset=frame['offset'],
                an_frame_count=len(frames), payload_sha256=digest(frame['payload']),
                w=frame['w'], h=frame['h'], source_xy=[frame['x'], frame['y']],
                anchor=[-frame['x'], -frame['y']],
                opaque_pixels=sum(v is not None for v in words))
    return meta, words


def verify_exe(data):
    for va, size, expected in CODE_WINDOWS:
        require(digest(pe_read(data, va, size)) == expected, f'Changed code window {va:#x}')
    for va, expected in [(0x51d320, b'hg%d00.ina\0'), (0x51bf0c, b'.\\Data\\sprite\\\0'),
                         (0x51d234, b'%s%s.AN\0')]:
        require(pe_read(data, va, len(expected)) == expected, f'Changed resource format {va:#x}')
    rows = check_archive()
    require(list(struct.unpack('<12H', pe_read(data, 0x52d240, 24))) ==
            [v for row in rows for v in row['avatar_heads']], 'Changed candidate table')
    return rows


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build_character_heads(client_root, output_dir=OUTPUT):
    output = checked_output(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / MANIFEST).unlink(missing_ok=True)
    missing, mismatched = [], []
    try:
        client_root = Path(client_root).expanduser()
        missing = [name for name in SOURCE_SHA256 if not (client_root / name).is_file()]
        require(not missing, 'Missing original resources: ' + ', '.join(missing))
        blobs = {name: (client_root / name).read_bytes() for name in SOURCE_SHA256}
        hashes = {name: digest(data) for name, data in blobs.items()}
        mismatched = [name for name, expected in SOURCE_SHA256.items() if hashes[name] != expected]
        require(not mismatched, 'Fingerprint mismatch: ' + ', '.join(mismatched))
        # The default unit suite has no Pillow dependency. Load image tooling
        # only after actual resource presence and fingerprint validation.
        from PIL import Image
        rows = verify_exe(blobs['MixMaster.exe'])
        references, pixels = [], []
        for t in range(4):
            ref, words = reference(blobs[f'data/sprite/hg{t}00.ina'],
                                   blobs[f'data/sprite/hh{t}00.an'], t)
            references.append(ref)
            pixels.append(dict(character_type=t, w=ref['w'], h=ref['h'], words=words))
        width = max(ref['w'] for ref in references) + 2
        height = max(ref['h'] for ref in references) + 2
        atlases = {fmt: Image.new('RGBA', (width * 3, height * 4)) for fmt in ('RGB555', 'RGB565')}
        candidates = []
        for t, row in enumerate(rows):
            ref, words = references[t], pixels[t]['words']
            for option, tint in enumerate(row['avatar_heads']):
                rect = [option * width, t * height, ref['w'], ref['h']]
                for fmt, atlas in atlases.items():
                    image = Image.new('RGBA', (ref['w'], ref['h']))
                    image.putdata([rgba(None if v is None else tint_word(v, tint, fmt), fmt) for v in words])
                    atlas.paste(image, tuple(rect[:2]))
                candidates.append(dict(character_type=t, name=row['name'], option=option,
                                       control_id=0x35 + option, avatar_head=tint,
                                       reference=t, crop=rect))
        manifest = dict(profile=PROFILE, supported=True, content='original hair layer only',
                        candidates=candidates, references=references,
                        atlases={fmt: f'character-heads-{fmt.lower()}.png' for fmt in atlases},
                        atlas_size=[width * 3, height * 4], raw_pixels='character-heads-pixels.json',
                        source_sha256=hashes,
                        code_windows=[dict(va=f'{va:#x}', size=size, sha256=sha) for va, size, sha in CODE_WINDOWS],
                        color_rules={'intensity': 'source_word & 31', 'input': 'RGB555 tint, mask all channels to 31',
                                     'channels': 'floor(intensity * tint_channel / 31)',
                                     'RGB555': '(r<<10)|(g<<5)|b', 'RGB565': '(r<<11)|(g<<6)|b',
                                     'alpha': 'null is transparent; zero source word remains opaque',
                                     'sentinel': '65535 means untinted in original; absent from all 12 candidates'},
                        placement={'source_xy': 'AN signed origin offset, no trim or rescaling',
                                   'anchor': 'negative source_xy; preserve outside-crop anchor',
                                   'screen': 'original control 0x34: x=left+width/2; y=top+height-10; control geometry not exported'},
                        limitations=LIMITATIONS)
        with tempfile.TemporaryDirectory(prefix='.build-', dir=output) as temporary:
            folder = Path(temporary)
            for fmt, atlas in atlases.items():
                atlas.save(folder / manifest['atlases'][fmt])
            write_json(folder / manifest['raw_pixels'], dict(encoding='row-major uint16; null=transparent', frames=pixels))
            manifest['output_sha256'] = {p.name: digest(p.read_bytes()) for p in sorted(folder.iterdir())}
            write_json(folder / MANIFEST, manifest)
            write_json(folder / 'build-report.json', dict(status='passed', profile=PROFILE,
                       candidates=12, references=4, code_windows=len(CODE_WINDOWS), source_sha256=hashes,
                       missing=[], mismatched=[], skipped=[], limitations=LIMITATIONS))
            # Assets and report first; manifest is the last publication step.
            for path in sorted(folder.iterdir(), key=lambda p: p.name == MANIFEST):
                os.replace(path, output / path.name)
        return manifest
    except (OSError, ValueError, IndexError, KeyError, struct.error) as exc:
        # Atomic report replacement also avoids following a report-file symlink.
        with tempfile.TemporaryDirectory(prefix='.failed-', dir=output) as temporary:
            report = Path(temporary) / 'build-report.json'
            write_json(report, dict(status='failed', profile=PROFILE, error=str(exc),
                       missing=missing, mismatched=mismatched, skipped=[], usable_manifest=False))
            os.replace(report, output / report.name)
        raise BuildError(str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        result = build_character_heads(args.client_root or configured_client_root(), args.output)
    except (OSError, ValueError) as exc:
        print(json.dumps(dict(status='failed', error=str(exc)), ensure_ascii=False))
        return 1
    print(json.dumps(dict(status='passed', candidates=len(result['candidates']),
                         references=len(result['references']), output=str(args.output),
                         content=result['content']), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""T038: compile fingerprinted it001/fi001 and every monster icon reference.

Offline only. Named client resources are fingerprint checked on every build.
Optional disassemblies/server enable the full T034 research replay.
"""
import argparse
import json
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from PIL import Image
import research_core_icons as evidence
from ina import parse_ina_bytes, resolve

OUTPUT = ROOT / 'var/t038-core-icons'
PROFILE = '1707-core-icons-v1'


class BuildError(ValueError):
    """A missing or changed source/mapping must not produce usable assets."""


def require(condition, message):
    if not condition:
        raise BuildError(message)


def decode_words(frame):
    """Strict ordinary AN scanlines, retaining opaque zero and all 16 bits."""
    data, w, h = frame['payload'], frame['w'], frame['h']
    pos, x, y = 2, 0, 0
    require(len(data) >= 2, 'Missing AN pixel header')
    words = [None] * (w * h)

    def take():
        nonlocal pos
        require(pos + 2 <= len(data), 'Truncated AN pixel command')
        value = struct.unpack_from('<H', data, pos)[0]
        pos += 2
        return value

    while pos < len(data):
        require(y < h, 'AN command beyond final scanline')
        op = take()
        if op == 0:
            x += take()
            require(x <= w, 'AN transparent run outside extent')
        elif op == 65535:
            require(take() == x == w, 'AN scanline width mismatch')
            x, y = 0, y + 1
        else:
            require(x + op <= w, 'AN opaque run outside extent')
            for _ in range(op):
                words[y * w + x] = take()
                x += 1
    require(y == h and x == 0, 'AN scanline count mismatch')
    return words


def tint_word(source_word, tint, output_format='RGB555'):
    """0x456ce6 unpack; 0x456e20 RGB565 / 0x456f70 RGB555 arithmetic.

    Red deliberately keeps tint bit15 before multiplication; the final store
    truncates to 16 bits. There is no 65535 sentinel in explicit-color blits.
    """
    require(type(source_word) is int and 0 <= source_word <= 65535, 'Invalid source word')
    require(type(tint) is int and 0 <= tint <= 65535, 'Invalid tint word')
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported pixel format')
    intensity = source_word & 31
    r, g, b = (intensity * channel // 31
               for channel in (tint >> 10, tint >> 5 & 31, tint & 31))
    return (((r << 10) | (g << 5) | b) if output_format == 'RGB555'
            else ((r << 11) | (g << 6) | b)) & 65535


def read_monsters(data):
    result = {}
    for line in evidence.crypt(data, 123, evidence.TABLE[500]).decode('gb18030').splitlines():
        row = line.split('\t')
        if not row[0].isdigit():
            continue
        require(len(row) >= 9, 'Incomplete monster.sct row ' + row[0])
        resource, sprite, portrait, race, effect = (int(row[i]) for i in (0, 2, 3, 4, 8))
        key = str(resource)
        require(key not in result, 'Duplicate monster resource ' + key)
        require(0 <= race < 8, f'Monster {resource}: invalid race {race}')
        require(0 <= portrait < 567, f'Monster {resource}: invalid portrait {portrait}')
        result[key] = dict(resource=resource, name=row[1], sprite=sprite,
                           portrait=portrait, race=race, effect=effect)
    require(result, 'No monster resources')
    return result


def select_icon(monsters, resource, variant, usage, record91=0):
    """Reference consumer contract. Sex does not participate in icon selection."""
    require(type(resource) is int and str(resource) in monsters, 'Unknown monster resource')
    require(type(variant) is int and variant in (0, 1), 'Unsupported variant (only 0/1)')
    require(type(record91) is int and 0 <= record91 <= 255, 'Invalid raw record91')
    require(usage in ('ground', 'pocket', 'portrait'), 'Unknown icon usage')
    monster = monsters[str(resource)]
    special = monster['effect'] != 0
    action = (2 if variant == 0 else 1) if usage == 'ground' else 0
    step = monster['portrait'] if usage == 'portrait' else monster['race']
    tint = None
    if variant:
        tint = 31 if special else (None if usage == 'ground' else 31744)
    elif usage == 'pocket' and record91 > 0:
        tint = 29632
    elif special:
        tint = 'random16_mod65535'
    return dict(source='fi001' if usage == 'portrait' else 'it001', layer=0,
                action=action, direction=0, step=step,
                frame=step if usage == 'portrait' else action * 8 + step, tint=tint)


COLOR_RULES = {
    'variant_supported': [0, 1], 'unknown_variant': 'unsupported',
    'sex': 'record29; independent; never used for frame or tint',
    'record91': 'raw unsigned byte; business meaning unknown',
    'ground': {'0': {'effect_zero': None, 'effect_nonzero': 'random16_mod65535'},
               '1': {'effect_zero': None, 'effect_nonzero': 31}},
    'pocket': {'0': {'record91_positive_first': 29632, 'effect_zero': None,
                     'effect_nonzero': 'random16_mod65535'},
               '1': {'effect_zero': 31744, 'effect_nonzero': 31}},
    'portrait': {'0': {'effect_zero': None, 'effect_nonzero': 'random16_mod65535'},
                 '1': {'effect_zero': 31744, 'effect_nonzero': 31}},
    'random': 'Original draw calls rand()%65535; global sequence/cadence unverified; do not bake a fixed tint.',
    'intensity': 'source_word & 31; B5 atlas channels contain integer 0..31, NOT normalized 0..255',
    'channels': 'r=floor(I*(tint>>10)/31); g=floor(I*((tint>>5)&31)/31); b=floor(I*(tint&31)/31)',
    'RGB555': '((r<<10)|(g<<5)|b)&65535',
    'RGB565': '((r<<11)|(g<<6)|b)&65535',
    'rgb8': 'floor(channel*255/channel_max), channel_max=31 or green565=63',
    'bit15': 'Do not mask tint red to 31 before multiplication; truncate final packed word to uint16.',
    'alpha': 'null source word is transparent; source word 0 and B5=0 remain opaque.',
}


def compile_source(name, ina_data, an_data, folder):
    ina = parse_ina_bytes(ina_data)
    frames = evidence.an_frames(an_data)
    count = 24 if name == 'it001' else 567
    expected = {0: 8, 1: 8, 2: 8} if name == 'it001' else {0: 567}
    require(len(frames) == count, name + ': unexpected AN frame count')
    require(ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0] and ina['directions'] == 1,
            name + ': unexpected layers/directions')
    require(len(ina['actions']) == len(expected) and
            {a['id']: len(a['steps']) for a in ina['actions']} == expected,
            name + ': unexpected actions/steps')
    clips = []
    for action in ina['actions']:
        require(action['direction_offsets'] == [0], name + ': unexpected direction offset')
        steps = []
        for step_id, step in enumerate(action['steps']):
            frame, mirror = resolve(ina, action, step, 0, 0)
            expected_frame = action['id'] * 8 + step_id if name == 'it001' else step_id
            require(frame == expected_frame and not mirror and step['layers'][0]['rotation'] == 0,
                    f'{name}: wrong mapping action={action["id"]} step={step_id} frame={frame}')
            require(0 <= frame < count and frames[frame] is not None,
                    f'{name}: missing frame {frame}')
            steps.append(dict(step=step_id, frame=frame, ina_offset=step['offset']))
        clips.append(dict(action=action['id'], direction=0, layer=0, steps=steps))
    textures, raw, images = [], [], []
    x = y = row_height = 0
    for index, frame in enumerate(frames):
        require(frame is not None, f'{name}: empty AN frame {index}')
        words = decode_words(frame)
        w, h = frame['w'], frame['h']
        image, intensity = Image.new('RGBA', (w, h)), Image.new('RGBA', (w, h))
        image.putdata([(0, 0, 0, 0) if v is None else
                       ((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31,
                        (v & 31) * 255 // 31, 255) for v in words])
        intensity.putdata([(0, 0, 0, 0) if v is None else (v & 31, v & 31, v & 31, 255)
                           for v in words])
        if x + w > 1024:
            x, y, row_height = 0, y + row_height + 2, 0
        textures.append(dict(frame=index, sx=x, sy=y, w=w, h=h,
                             source_xy=[frame['x'], frame['y']],
                             anchor=[-frame['x'], -frame['y']], source_offset=frame['offset'],
                             payload_sha256=evidence.digest(frame['payload']),
                             opaque_pixels=sum(v is not None for v in words)))
        raw.append(dict(frame=index, w=w, h=h, words=words))
        images.append((image, intensity))
        x += w + 2
        row_height = max(row_height, h)
    atlas = Image.new('RGBA', (1024, y + row_height))
    b5 = Image.new('RGBA', atlas.size)
    for meta, (image, intensity) in zip(textures, images):
        atlas.paste(image, (meta['sx'], meta['sy']))
        b5.paste(intensity, (meta['sx'], meta['sy']))
    atlas.save(folder / (name + '.png'))
    b5.save(folder / (name + '-b5.png'))
    write_json(folder / (name + '-pixels.json'),
               dict(profile=PROFILE, encoding='row-major uint16 source word; null=transparent', frames=raw))
    return dict(atlas=name + '.png', intensity_atlas=name + '-b5.png',
                pixels=name + '-pixels.json', atlas_width=atlas.width, atlas_height=atlas.height,
                frame_count=count, textures=textures, clips=clips)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


def checked_output(path):
    path = Path(path).expanduser().resolve()
    require(path == OUTPUT.resolve() or OUTPUT.resolve() in path.parents or path == (ROOT/'web/core-icons').resolve(),
            'Output must be within var/t038-core-icons or the dedicated web/core-icons cache')
    return path


def build_core_icons(client_root, output_dir=OUTPUT, *, client_asm=None, server=None, server_asm=None):
    output = checked_output(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    # A failed rebuild must not leave a previous manifest advertising success.
    for name in ('core-icons.json', 'core-icons.js'):
        (output / name).unlink(missing_ok=True)
    try:
        client_root = Path(client_root).expanduser()
        count = evidence.verify_archive()
        if any(p is not None for p in (client_asm,server,server_asm)):
            require(all(p is not None for p in (client_asm,server,server_asm)), 'Full-source replay requires all three research paths')
            actual = evidence.capture(client_root, Path(client_asm), Path(server), Path(server_asm))
            require(actual == evidence.ARCHIVE, 'T034 full-source fingerprints/code/resource anchors differ')
            verification='T034 full-source byte-identical'
        else:
            paths={'client':client_root/'MixMaster.exe','monster.sct':client_root/'data/script/monster.sct'}
            paths.update({name+'.'+ext:client_root/'data/sprite'/f'{name}.{ext}' for name in ('it001','fi001') for ext in ('ina','an')})
            hashes={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in paths.items()}
            require(all(evidence.ARCHIVE['source_sha256'][name]==digest for name,digest in hashes.items()),'Client resource fingerprints differ from T034')
            actual={'source_sha256':hashes,'code':{}}
            verification='Archived code anchors plus current client/resource hashes; server/asm not reread'
        monsters = read_monsters((client_root / 'data/script/monster.sct').read_bytes())
        with tempfile.TemporaryDirectory(prefix='.build-', dir=output) as temporary:
            folder = Path(temporary)
            sources = {}
            for name in ('it001', 'fi001'):
                sprite = client_root / 'data/sprite'
                sources[name] = compile_source(name, (sprite / (name + '.ina')).read_bytes(),
                                                (sprite / (name + '.an')).read_bytes(), folder)
            for resource in monsters:
                for usage in ('ground', 'pocket', 'portrait'):
                    for variant in (0, 1):
                        ref = select_icon(monsters, int(resource), variant, usage)
                        require(ref['frame'] < sources[ref['source']]['frame_count'],
                                f'Monster {resource}: missing {usage} frame')
            manifest = dict(profile=PROFILE, supported=True, sources=sources, monsters=monsters,
                            color_rules=COLOR_RULES,
                            placement={'ground_logical_offset': [-20, -20],
                                       'source_xy': 'AN signed x/y, retained for INA placement; direct UI blit origin is a separate consumer decision',
                                       'anchor': 'negative source_xy, not a normalized thumbnail center'},
                            source_sha256=actual['source_sha256'],
                            limitations=['No Windows live pixel/position comparison.',
                                         'Original random color sequence and cadence unverified.',
                                         'PNG previews use RGB555 expansion; raw words support RGB565 output.',
                                         'Variant business meaning, record91 meaning and sex badges unknown.',
                                         'Runtime UI integration is outside this builder.'])
            write_json(folder / 'core-icons.json', manifest)
            (folder / 'core-icons.js').write_text('window.LRMM_CORE_ICONS=' +
                    json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
            report = dict(status='passed', profile=PROFILE, verification=verification,
                          source_sha256=actual['source_sha256'], code_blocks=len(actual['code']),
                          archived_references=count, monsters=len(monsters),
                          frame_counts={name: source['frame_count'] for name, source in sources.items()},
                          missing=[], skipped=[], limitations=manifest['limitations'])
            # Publish data before the manifest; each file replacement is atomic.
            for path in sorted(folder.iterdir(), key=lambda p: p.name.startswith('core-icons.')):
                os.replace(path, output / path.name)
            write_json(output / 'build-report.json', report)
        return manifest
    except (OSError, ValueError, IndexError, KeyError, struct.error) as exc:
        write_json(output / 'build-report.json', dict(status='failed', profile=PROFILE,
                   error=f'{type(exc).__name__}: {exc}', skipped=[], usable_manifest=False))
        raise BuildError(str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('client-root', 'client-asm', 'server', 'server-asm'):
        parser.add_argument('--' + name, type=Path, required=name=='client-root')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        result = build_core_icons(args.client_root, args.output, client_asm=args.client_asm,
                                  server=args.server, server_asm=args.server_asm)
    except (BuildError, OSError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({'status': 'passed', 'output': str(args.output), 'monsters': len(result['monsters']),
                      'frames': {k: v['frame_count'] for k, v in result['sources'].items()}}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

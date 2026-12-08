#!/usr/bin/env python3
"""Build pinned fireball8 levels1..4 assets below var/t767-build or at web/fireball-low."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import wave

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from fireball_effect import decode_marked_an
from ina import FormatError, parse_ina_bytes
from protocol import TABLE, crypt

PROFILE = 'fireball8-levels1to4-original-v1'
EVIDENCE = ROOT / 'docs/evidence/t766-fireball-level-source.json'
EVIDENCE_SHA256 = '912479fbbe29c527fc1768df41142620b3d1bcd3aa2b5f26c2ce1e39a8429235'
RESOURCES = ('ef002', 'ef011', 'ef010')
INPUTS = ('MixMaster.exe', 'data/script/Sound.sct') + tuple(
    f'data/script/spl{number}.sct' for number in range(170, 174)
) + tuple(f'data/sprite/{resource}.{ext}' for resource in RESOURCES for ext in ('an', 'ina')) + tuple(
    f'data/effect/{number:04}.wav' for number in (85, 86, 87)
)
# JS is the availability marker: publish it only after every other fixed file.
OUTPUTS = ('0085.wav', '0086.wav', '0087.wav', 'manifest.json', 'low-fireball-assets.js')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T766 evidence SHA256 differs')
    return json.loads(raw)


def resource_pack(resource, sources, ref):
    an = decode_marked_an(sources[f'data/sprite/{resource}.an'], max_frames=19, max_pixels=100000)
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina['names'][0] == resource, 'INA resource differs')
    require(ina['directions'] == ref['directions'] == 1 and ina['banks'] == ref['banks'] == [0] * 8
            and ina['enabled'] == [1] + [0] * 7, 'INA layers/directions differ')
    require(ina['strides'][0] == len(an['frames']) == len(ref['frames']), 'AN/INA frame counts differ')
    require([a['id'] for a in ina['actions']] == [a['id'] for a in ref['actions']], 'INA actions differ')
    actions = {}
    for action, expected in zip(ina['actions'], ref['actions']):
        require(action['direction_offsets'] == [0]
                and len(action['steps']) == len(expected['frames_by_step']), 'INA step count/direction differs')
        steps = []
        for index, step in enumerate(action['steps']):
            frame, flags = expected['frames_by_step'][index], expected['flags_by_step'][index]
            require(step['events'] == expected['events'] == [-1] * 5, 'INA events differ')
            require(len(step['layers']) == 8, 'INA layer count differs')
            for layer_index, layer in enumerate(step['layers']):
                require(layer['order'] == expected['layer_order_by_step'][index][layer_index]
                        and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3, 'INA transform differs')
                require(layer['frame'] == (frame if layer_index == 0 else -1)
                        and layer['flags'] == (flags if layer_index == 0 else 0), 'INA frame/flags differ')
            steps.append(dict(frame=frame, flags=flags, visible=(flags & 0xf0) > 0x10,
                              events=step['events']))
        actions[str(action['id'])] = dict(steps=steps)
    counts, overflow = Counter(), 0
    for actual, expected in zip(an['frames'], ref['frames']):
        require(all(actual[k] == value for k, value in expected.items() if k != 'recorded_pixels'),
                'AN frame layout/pixel digest differs')
        require(len(actual['pixels']) == expected['recorded_pixels'], 'AN pixel count differs')
        for _, _, keep, color in actual['pixels']:
            counts[str(keep)] += 1
            overflow += any(((color >> shift) & 31) + 31 * keep // 30 > 31 for shift in (10, 5, 0))
    require(dict(counts) == ref['keep_counts'] and sum(counts.values()) == ref['recorded_pixels']
            and overflow == ref['overflow_pixels_on_white'], 'AN keep/pixel/overflow totals differ')
    frames = [{key: frame[key] for key in ('x', 'y', 'width', 'height', 'pixels')} for frame in an['frames']]
    return dict(frames=frames, actions=actions, metadata=dict(
        recorded_pixels=sum(counts.values()), keep_counts=dict(counts), overflow_pixels_on_white=overflow,
        decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
        bounds=[min(f['x'] for f in frames), min(f['y'] for f in frames),
                max(f['x'] + f['width'] for f in frames), max(f['y'] + f['height'] for f in frames)]))


def family_packs(sources, ref):
    scripts = []
    for number, expected in zip(range(170, 174), ref['scripts']):
        plaintext = crypt(sources[f'data/script/spl{number}.sct'], 123, TABLE[500]).decode('gb18030')
        require(plaintext == expected['plaintext'], 'SCT plaintext differs')
        rows = plaintext.splitlines()
        numeric = [list(map(int, row.split())) for row in rows[1:13]]
        require(len(numeric) == 12 and all(len(row) == 6 for row in numeric), 'SCT slot layout differs')
        slots = [list(values) for values in zip(*numeric)]
        require(slots == expected['slots'] and int(rows[0].split()[8]) == expected['projectile_speed'] == 15,
                'SCT slots/speed differ')
        scripts.append(slots)
    require(scripts[0] == scripts[1] and scripts[2] == scripts[3], 'SCT family pair differs')
    families = {}
    for key, levels, index in (('1-2', [1, 2], 0), ('3-4', [3, 4], 2)):
        slots = []
        for slot, row in enumerate(scripts[index]):
            active, trigger, attach, raw44, draw_pass, action, ticks, motion, posture, y, sound, resource = row
            if not active:
                require(row == [0] * 12, 'Unexpected inactive SCT slot')
                continue
            require(active == 1 and raw44 == motion, 'Unexpected active SCT slot')
            slots.append(dict(slot=slot, trigger=trigger, resource=f'ef{resource:03}', action=action,
                              attach=attach, **{'pass': draw_pass}, ticks_per_step=ticks,
                              motion=motion, posture=posture, offset=[0, y], sound=sound))
        families[key] = dict(levels=levels, scripts=[170 + index, 171 + index], speed=15, slots=slots)
    return families


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported low fireball profile')
    ref = evidence()
    pins = {name: ref['source_sha256'][name] for name in INPUTS}
    sources = {}
    for name, digest in pins.items():
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == digest, name + ' SHA256 differs')
        sources[name] = raw
    families = family_packs(sources, ref)
    resources = {resource: resource_pack(resource, sources, ref['assets'][resource]) for resource in RESOURCES}
    require(sum(len(r['frames']) for r in resources.values()) == 33
            and sum(r['metadata']['recorded_pixels'] for r in resources.values()) == 160270
            and sum(len(r['actions']) for r in resources.values()) == 5, 'Incomplete low fireball resources')
    sound_rows = crypt(sources['data/script/Sound.sct'], 123, TABLE[500]).decode('gb18030').splitlines()
    sounds, wavs = {}, {}
    for expected in ref['sounds']:
        number = expected['slot']
        name = f'{number:04}.wav'
        raw = sources['data/effect/' + name]
        require(expected['sound_row'] in sound_rows, 'Sound.sct row differs')
        with wave.open(io.BytesIO(raw)) as wav:
            require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                    == (expected['sample_rate'], expected['sample_frames'], expected['channels'], 2, 'NONE'),
                    'Unexpected original PCM')
            require(len(wav.readframes(wav.getnframes())) == expected['sample_frames'] * expected['channels'] * 2,
                    'Truncated original PCM')
        sounds[str(number)] = dict(id=number, file=name, sha256=sha(raw), sample_rate=expected['sample_rate'],
                                   sample_frames=expected['sample_frames'], channels=expected['channels'],
                                   sample_width=2, trigger='effect_creation')
        wavs[name] = raw
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'],
                source_sha256=pins, resources=resources, families=families, sounds=sounds, metadata=dict(
                    skill=8, levels=[1, 2, 3, 4], evidence_sha256=EVIDENCE_SHA256,
                    evidence='docs/research/t766-fireball-level-presentation.md',
                    limitations=['Windows playback/tick phase, RGB555 display and audio unmeasured',
                                 'Low-level live casts, refusal/random results and recovery remain unverified',
                                 'Target action4 complete clips and sounds excluded; server state is authoritative'])), wavs


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_low_fireball_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_LOW_FIREBALL_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_low_fireball_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t767-build'
    publish = output_dir == ROOT / 'web/fireball-low'
    require(publish or (output_dir.is_relative_to(allowed) and output_dir != allowed),
            'Output must be below this checkout var/t767-build or exactly web/fireball-low')
    require(publish or not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.exists() or output_dir.is_dir(), 'Output must be a directory')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    for name in OUTPUTS:
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, files = build_pack(client_root, profile=profile)
    files['low-fireball-assets.js'] = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={name: sha(raw) for name, raw in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.low-fireball-', dir=output_dir.parent))
    try:
        for name in OUTPUTS:
            (stage / name).write_bytes(files[name])
        if publish and output_dir.exists():
            # As for stun, fixed-file replacement is not a cross-file transaction
            # if rename itself fails. Validation/staging failures publish nothing.
            for name in OUTPUTS:
                (stage / name).replace(output_dir / name)
        else:
            require(not output_dir.exists(), 'Output appeared during build')
            stage.rename(output_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-dir', '--client-root', dest='client_dir', type=Path, required=True)
    parser.add_argument('--output', '--output-dir', dest='output', type=Path, required=True)
    args = parser.parse_args()
    pack = build_low_fireball_assets(args.client_dir, args.output)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(r['frames']) for r in pack['resources'].values()),
                         pixels=sum(r['metadata']['recorded_pixels'] for r in pack['resources'].values()),
                         output=str(args.output.resolve()))))


if __name__ == '__main__':
    main()

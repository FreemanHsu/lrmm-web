#!/usr/bin/env python3
"""Build pinned skill11/lv1 assets offline, isolated or at exact web/area-stun."""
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
from ina import FormatError, parse_ina_bytes
from area_stun_effect import PROFILE, decode_area_stun_an

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/evidence/t779-area-stun-presentation-source.json'
EVIDENCE_SHA256 = 'a0e3d556690a422c19a3f9cea36a24ff730e306aaed76d19753558ffb5995a24'
INPUTS = ['MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct',
          'data/script/spl210.sct', 'data/script/spl211.sct'] + [
          f'data/sprite/{r}.{e}' for r in ('ef150', 'ef161', 'ef411') for e in ('an', 'ina')
          ] + ['data/effect/0092.wav', 'data/effect/0093.wav']
FILES = ('0092.wav', '0093.wav', 'manifest.json', 'area-stun-assets.js')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T779 evidence SHA256 differs')
    return json.loads(raw)


def effect_pack(resource, sources, ref):
    slot = 1 if resource == 'ef161' else 0
    ground = resource == 'ef411'
    an = decode_area_stun_an(sources[f'data/sprite/{resource}.an'], resource=resource)
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina['directions'] == 1 and ina['enabled'] == [1] + [0] * 7, 'INA layer/direction differs')
    require(ina['names'][0] == resource, 'INA resource differs')
    require(ina['banks'] == [0] * 8 and ina['strides'] == [len(an['frames'])] + [0] * 7,
            'INA banks/strides differ')
    require([a['id'] for a in ina['actions']] == [slot], 'INA actions differ')
    action = ina['actions'][0]
    require(action['direction_offsets'] == [0] and len(action['steps']) == len(ref['steps']),
            'INA direction/step count differs')
    steps = []
    for step, expected in zip(action['steps'], ref['steps']):
        require(step['events'] == [-1] * 5, 'Unexpected INA event')
        for index, layer in enumerate(step['layers']):
            require(layer['order'] == [index] and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3,
                    'Unexpected INA transform')
            require(layer['frame'] == (expected['frame'] if index == 0 else -1)
                    and layer['flags'] == (expected['flags'] if index == 0 else 0), 'INA frame/flags differ')
        require(0 <= expected['frame'] < len(an['frames']), 'INA frame outside AN')
        steps.append(dict(expected, visible=(expected['flags'] & 0xf0) > 0x10, events=step['events']))
    require(len(an['frames']) == len(ref['an_headers']), 'AN frame count differs')
    for actual, header in zip(an['frames'], ref['an_headers']):
        require(all(actual[k] == v for k, v in header.items()), 'AN header differs')
    # The two narrow effects already have full T779 pixel evidence.
    for actual, expected in zip(an['frames'], ref['frames']):
        require(all(actual[k] == v for k, v in expected.items()), 'AN pixel/layout digest differs')
    counts = Counter(str(p[2]) for f in an['frames'] for p in f['pixels'])
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    overflow = sum(any(((color >> s) & 31) + 31 * keep // 30 > 31 for s in (10, 5, 0))
                   for f in frames for x, y, keep, color in f['pixels'])
    return dict(resource=resource, script='spl211' if ground else 'spl210', slot=slot,
                trigger=slot + 1, active=1, attach=2, **{'pass': 4 if ground else 1},
                direction=0, action=slot, offset=[0, 0], ticks_per_step=2,
                timer_calls_per_tick=2 if ground else 1, completion_step=len(steps) - 1,
                completion_frame=0, successor_trigger=2 if resource == 'ef150' else None,
                creation_sound=0 if ground else 92 + slot, cleanup_rule='target_completed_check',
                steps=steps, frames=frames,
                metadata=dict(recorded_pixels=sum(counts.values()), keep_counts=dict(counts),
                    overflow_pixels_on_white=overflow,
                    decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                    source_frames=[{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')}
                                   for f in an['frames']],
                    bounds=[min(f['x'] for f in frames), min(f['y'] for f in frames),
                            max(f['x'] + f['width'] for f in frames),
                            max(f['y'] + f['height'] for f in frames)]))


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported area stun profile')
    ref = evidence()
    pins = {name: ref['sources'][name] for name in INPUTS}
    sources = {}
    for name, digest in pins.items():
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == digest, name + ' SHA256 differs')
        sources[name] = raw
    effects = [effect_pack(r, sources, ref['effects'][r]) for r in ('ef150', 'ef161', 'ef411')]
    sounds, wavs = [], {}
    for number, frames in ((92, 15126), (93, 19784)):
        name = f'{number:04}.wav'
        raw = sources['data/effect/' + name]
        with wave.open(io.BytesIO(raw)) as wav:
            require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                    == (22050, frames, 2, 2, 'NONE'), 'Unexpected original PCM')
            require(len(wav.readframes(frames)) == frames * 4, 'Truncated PCM')
        sounds.append(dict(id=number, file=name, sha256=sha(raw), sample_rate=22050,
                           sample_frames=frames, channels=2, sample_width=2, trigger='effect_creation'))
        wavs[name] = raw
    return dict(schema_version=1, profile=PROFILE, source_sha256=pins,
                evidence_sha256=EVIDENCE_SHA256, tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'],
                effects=effects, sounds=sounds,
                metadata=dict(skill=11, level=1, evidence='docs/research/t779-area-stun-presentation-scope.md',
                    limitations=['Only success row1; resist ef308 excluded',
                                 'Windows playback/tick phase and multi-target sound mix unmeasured',
                                 'Finite effects do not control server state'])), wavs


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_area_stun_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_AREA_STUN_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_area_stun_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t780-build'
    publish = output_dir == ROOT / 'web/area-stun'
    require(publish or (output_dir.is_relative_to(allowed) and output_dir != allowed),
            'Output must be below this checkout var/t780-build or exactly web/area-stun')
    require(publish or not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.exists() or output_dir.is_dir(), 'Output must be a directory')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    for name in FILES:
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, files = build_pack(client_root, profile=profile)
    files['area-stun-assets.js'] = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={n: sha(b) for n, b in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.area-stun-', dir=output_dir.parent))
    try:
        for name, raw in files.items():
            (stage / name).write_bytes(raw)
        if publish and output_dir.exists():
            # Validate/stage everything first; JS availability marker goes last.
            # Multiple replacements are not a cross-file transaction.
            for name in FILES:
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
    pack = build_area_stun_assets(args.client_dir, args.output)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects']),
                         pixels=sum(e['metadata']['recorded_pixels'] for e in pack['effects']),
                         output=str(args.output.resolve()))))


if __name__ == '__main__':
    main()

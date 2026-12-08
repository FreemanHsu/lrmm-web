#!/usr/bin/env python3
"""Build fixed stun4/lv6 assets offline: new var/t754-build directory or exact web/stun."""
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
from stun_effect import PROFILE, decode_stun_an

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/evidence/t750-original-source/evidence.json'
EVIDENCE_SHA256 = '5f11db0f8da3bf939441171a75bd8e4e7f189c32724439c099d7e1e38ff8f214'
INPUTS = ['MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct',
          'data/script/spl135.sct'] + [f'data/sprite/{r}.{e}' for r in ('ef170', 'ef171')
                                     for e in ('an', 'ina')] + ['data/effect/0092.wav', 'data/effect/0093.wav']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T750 evidence SHA256 differs')
    return json.loads(raw)


def effect_pack(resource, slot, sources, ref):
    an = decode_stun_an(sources[f'data/sprite/{resource}.an'])
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    for name in ('directions', 'enabled', 'banks', 'strides'):
        require(ina[name] == ref[name], f'{resource}: INA {name} differs')
    require(ina['names'][0] == resource, 'Unexpected INA resource')
    require([a['id'] for a in ina['actions']] == [a['id'] for a in ref['actions']], 'INA actions differ')
    steps = None
    for action, expected in zip(ina['actions'], ref['actions']):
        require(action['direction_offsets'] == [0] and len(action['steps']) == len(expected['steps']),
                'INA direction or step count differs')
        rendered = []
        for step, exp in zip(action['steps'], expected['steps']):
            require(step['events'] == [-1] * 5, 'Unexpected INA event')
            for j, layer in enumerate(step['layers']):
                require(layer['order'] == [j] and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3,
                        'Unexpected INA transform')
                require(layer['frame'] == (exp['frame'] if j == 0 else -1)
                        and layer['flags'] == (exp['flags'] if j == 0 else 0), 'INA frame/flags differ')
            rendered.append(dict(exp, visible=(exp['flags'] & 0xf0) > 0x10, events=step['events']))
        if action['id'] == slot:
            steps = rendered
    require(steps is not None, 'Required INA action missing')
    require(len(an['frames']) == len(ref['frames']), 'AN frame count differs')
    for actual, expected in zip(an['frames'], ref['frames']):
        require(all(actual[k] == v for k, v in expected.items()), 'AN layout/pixel digest differs')
    counts = Counter(str(p[2]) for f in an['frames'] for p in f['pixels'])
    require(dict(counts) == ref['keep_counts'], 'Sparse keep distribution differs')
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    return dict(resource=resource, script='spl135', slot=slot, trigger=slot + 1,
                active=1, attach=2, **{'pass': 1}, direction=0, action=slot, offset=[0, 0],
                ticks_per_step=2, timer_calls_per_tick=1, completion_step=len(steps) - 1,
                completion_frame=0, successor_trigger=slot + 2 if slot == 0 else None,
                creation_sound=92 + slot, cleanup_rule='target_completed_check', steps=steps, frames=frames,
                metadata=dict(recorded_pixels=ref['pixels'], keep_counts=dict(counts),
                              overflow_pixels_on_white=ref['overflow_pixels_on_white'],
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                              bounds=[min(f['x'] for f in frames), min(f['y'] for f in frames),
                                      max(f['x'] + f['width'] for f in frames),
                                      max(f['y'] + f['height'] for f in frames)]))


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported stun profile')
    ref = evidence()
    pins = {name: ref['source_sha256'][name] for name in INPUTS}
    sources = {}
    for name, digest in pins.items():
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == digest, name + ' SHA256 differs')
        sources[name] = raw
    effects = [effect_pack(resource, slot, sources, ref['effects'][resource])
               for slot, resource in enumerate(('ef170', 'ef171'))]
    sounds, wavs = [], {}
    for number in (92, 93):
        name = f'{number:04}.wav'
        raw = sources['data/effect/' + name]
        expected = ref['sounds'][str(number)]
        with wave.open(io.BytesIO(raw)) as wav:
            require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                    == (22050, expected['frames'], 2, 2, 'NONE'), 'Unexpected original PCM')
            require(len(wav.readframes(wav.getnframes())) == expected['frames'] * 4, 'Truncated PCM')
        sounds.append(dict(id=number, file=name, sha256=sha(raw), sample_rate=22050,
                           sample_frames=expected['frames'], channels=2, sample_width=2,
                           trigger='effect_creation'))
        wavs[name] = raw
    return dict(schema_version=1, profile=PROFILE, source_sha256=pins,
                evidence_sha256=EVIDENCE_SHA256, tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'],
                effects=effects, sounds=sounds,
                metadata=dict(skill=4, level=6, evidence='docs/research/t750-stun-presentation-contract.md',
                              limitations=['Windows playback/tick phase and RGB555 display unmeasured',
                                           'Only success raw1; resist ef308 and lower-level assets excluded',
                                           'Target373 pose and slot21 audio excluded; finite effects do not control server state'])), wavs


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_stun_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_STUN_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_stun_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t754-build'
    publish = output_dir == ROOT / 'web/stun'
    require(publish or (output_dir.is_relative_to(allowed) and output_dir != allowed),
            'Output must be below this checkout var/t754-build or exactly web/stun')
    require(publish or not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.exists() or output_dir.is_dir(), 'Output must be a directory')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    names = ('0092.wav', '0093.wav', 'manifest.json', 'stun-assets.js')
    for name in names:
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, files = build_pack(client_root, profile=profile)
    files['stun-assets.js'] = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={n: sha(b) for n, b in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.stun-', dir=output_dir.parent))
    try:
        for name, raw in files.items():
            (stage / name).write_bytes(raw)
        if publish and output_dir.exists():
            # Fixed files only, after all source checks and every staged write.
            # JS is the availability marker and is replaced last, as for fireball.
            # This is not a cross-file transaction if a rename itself fails.
            for name in names:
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
    pack = build_stun_assets(args.client_dir, args.output)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects']),
                         pixels=sum(e['metadata']['recorded_pixels'] for e in pack['effects']),
                         output=str(args.output.resolve()))))


if __name__ == '__main__':
    main()

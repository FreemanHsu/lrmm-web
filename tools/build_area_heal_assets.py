#!/usr/bin/env python3
"""Build pinned skill12/lv1+2 assets offline; explicit source and output only."""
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
from area_heal_effect import PROFILE, decode_area_heal_an

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/evidence/t869-area-heal-visual-source/source.json'
EVIDENCE_SHA256 = 'b7b0f04c80692c0e6521f61a75bac1438f16eca05ac2f6135ab8f2752823303c'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/spl220.sct',
          'data/script/spl221.sct', 'data/script/spl222.sct', 'data/effect/0095.wav',
          'data/sprite/ef120.an', 'data/sprite/ef120.ina',
          'data/sprite/ef130.an', 'data/sprite/ef130.ina',
          'data/sprite/ef412.an', 'data/sprite/ef412.ina')
FILES = ('0095.wav', 'manifest.json', 'area-heal-assets.js')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T869 evidence SHA256 differs')
    return json.loads(raw)


def effect_pack(resource, sources, ref):
    """Check full parsed INA and every decoded frame against pinned T869 evidence."""
    ground = resource == 'ef412'
    script = {'ef120': 'spl220', 'ef130': 'spl221', 'ef412': 'spl222'}[resource]
    an = decode_area_heal_an(sources[f'data/sprite/{resource}.an'], resource=resource)
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina == ref['ina'], 'INA differs from T869 layer/action/step evidence')
    require(len(an['frames']) == len(ref['frames']), 'AN frame count differs')
    for actual, expected in zip(an['frames'], ref['frames']):
        summary = {k: v for k, v in actual.items() if k not in ('pixels', 'record_stream')}
        require(summary == expected, 'AN frame layout/pixel digest differs')
    steps = []
    for step in ina['actions'][0]['steps']:
        layer = step['layers'][0]
        require(0 <= layer['frame'] < len(an['frames']), 'INA frame outside AN')
        steps.append(dict(frame=layer['frame'], flags=layer['flags'],
                          visible=(layer['flags'] & 0xf0) > 0x10, events=step['events']))
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    counts = Counter(str(p[2]) for f in frames for p in f['pixels'])
    overflow = sum(any(((color >> s) & 31) + 31 * keep // 30 > 31 for s in (10, 5, 0))
                   for f in frames for x, y, keep, color in f['pixels'])
    bounds = [min(f['x'] for f in frames), min(f['y'] for f in frames),
              max(f['x'] + f['width'] for f in frames), max(f['y'] + f['height'] for f in frames)]
    require(sum(counts.values()) == ref['pixels'] and counts == ref['keep_counts'],
            'AN pixel totals/keep counts differ')
    require(overflow == ref['overflow_pixels_on_white'] and bounds == ref['bounds'],
            'AN overflow/bounds differ')
    return dict(resource=resource, script=script, slot=0, trigger=1, active=1, attach=2,
                **{'pass': 4 if ground else 1}, direction=0, action=0, offset=[0, 0],
                ticks_per_step=2, timer_calls_per_tick=2 if ground else 1,
                completion_step=len(steps) - 1, completion_frame=0, successor_trigger=None,
                creation_sound=0 if ground else 95, cleanup_rule='target_completed_check',
                steps=steps, frames=frames,
                metadata=dict(recorded_pixels=sum(counts.values()), keep_counts=dict(counts),
                    overflow_pixels_on_white=overflow, bounds=bounds,
                    decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                    source_frames=[{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')}
                                   for f in an['frames']]))


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported area heal profile')
    ref = evidence()
    require(set(ref['source_sha256']) == set(INPUTS), 'T869 source inventory differs')
    pins = {name: ref['source_sha256'][name] for name in INPUTS}
    sources = {}
    for name, digest in pins.items():
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == digest, name + ' SHA256 differs')
        sources[name] = raw
    effects = [effect_pack(r, sources, ref['effects'][r]) for r in ('ef120', 'ef130', 'ef412')]
    raw = sources['data/effect/0095.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                == (22050, 49376, 2, 2, 'NONE'), 'Unexpected original PCM')
        require(len(wav.readframes(49376)) == 49376 * 4, 'Truncated PCM')
    sounds = [dict(id=95, file='0095.wav', sha256=sha(raw), sample_frames=49376,
                   sample_rate=22050, channels=2, sample_width=2, trigger='effect_creation')]
    return dict(schema_version=1, profile=PROFILE, source_sha256=pins,
                evidence_sha256=EVIDENCE_SHA256, tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'],
                effects=effects, sounds=sounds,
                metadata=dict(skill=12, levels=[1, 2], evidence='docs/research/t869-area-heal-visual.md',
                    limitations=['Only success row1; foreign actors and other results excluded',
                                 'Windows playback/tick phase and multi-target sound mix unmeasured',
                                 'Finite effects do not control server state'])), {'0095.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_area_heal_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_AREA_HEAL_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_area_heal_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var'
    publish = output_dir == ROOT / 'web/area-heal'
    require(publish or (output_dir.is_relative_to(allowed) and output_dir != allowed),
            'Output must be below this checkout var or exactly web/area-heal')
    require(publish or not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.exists() or output_dir.is_dir(), 'Output must be a directory')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    for name in FILES:
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, files = build_pack(client_root, profile=profile)
    files = dict(files)
    files['area-heal-assets.js'] = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={n: sha(b) for n, b in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.area-heal-', dir=output_dir.parent))
    try:
        for name, raw in files.items():
            (stage / name).write_bytes(raw)
        if publish and output_dir.exists():
            # Stage all bytes first; JS availability marker goes last. Replacement
            # of an existing published pack is not a cross-file transaction.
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
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    pack = build_area_heal_assets(args.client_root, args.output)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects']),
                         pixels=sum(e['metadata']['recorded_pixels'] for e in pack['effects']),
                         output=str(args.output.resolve()))))


if __name__ == '__main__':
    main()

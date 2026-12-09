#!/usr/bin/env python3
"""Build pinned skill13/lv1+2 assets offline; explicit source and output only."""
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
from fireball_effect import decode_marked_an

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import TABLE, crypt

PROFILE = 'area-damage13-low-fireball-ef296-original-v1'
EVIDENCE = ROOT / 'docs/evidence/t883-area-damage-visual-source/source.json'
EVIDENCE_SHA256 = '62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839'
INPUTS = ('MixMaster.exe', 'data/script/Sound.sct') + tuple(
    f'data/script/spl{n}.sct' for n in (170, 171, 172, 173)
) + tuple(f'data/sprite/{r}.{ext}' for r in ('ef002', 'ef011', 'ef010') for ext in ('an', 'ina')) + tuple(
    f'data/effect/{n:04}.wav' for n in (85, 86, 87)
) + ('data/script/skillinfo.sct', 'data/script/spl230.sct', 'data/script/spl231.sct',
     'data/script/spl232.sct', 'data/sprite/ef296.an', 'data/sprite/ef296.ina', 'data/effect/0219.wav')
# JS is published last as the availability marker. No WAV is emitted.
FILES = ('manifest.json', 'area-damage-assets.js')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T883 evidence SHA256 differs')
    return json.loads(raw)


def effect_pack(sources, ref):
    """Check complete INA and each sparse frame against the fixed T883 evidence."""
    resource = 'ef296'
    an = decode_marked_an(sources['data/sprite/ef296.an'], max_frames=13, max_pixels=562739)
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina == ref['ina'], 'INA differs from T883 layer/action/step evidence')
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
    require(sum(counts.values()) == ref['recorded_pixels'] and counts == ref['keep_counts'],
            'AN pixel totals/keep counts differ')
    require(overflow == ref['overflow_pixels_on_white'] and bounds == ref['bounds'],
            'AN overflow/bounds differ')
    return dict(resource=resource, script='spl232', slot=0, trigger=1, active=1, attach=2,
                **{'pass': 4}, direction=0, action=0, offset=[0, 0],
                ticks_per_step=2, timer_calls_per_tick=2,
                completion_step=len(steps) - 1, completion_frame=0, successor_trigger=None,
                creation_sound=219, cleanup_rule='target_completed_check',
                motion=0, posture=1, loaded_by_sound_sct=False, playable_sound=None,
                steps=steps, frames=frames,
                metadata=dict(recorded_pixels=sum(counts.values()), keep_counts=dict(counts),
                    overflow_pixels_on_white=overflow, bounds=bounds,
                    decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                    source_frames=[{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')}
                                   for f in an['frames']]))


def validate_scripts(sources, ref):
    scripts = {}
    for n in (170, 171, 172, 173, 230, 231, 232):
        plaintext = crypt(sources[f'data/script/spl{n}.sct'], 123, TABLE[500]).decode('gb18030')
        rows = plaintext.splitlines()
        numeric = [list(map(int, row.split())) for row in rows[1:13]]
        require(len(numeric) == 12 and all(len(row) == 6 for row in numeric), 'SCT slot layout differs')
        slots = [list(values) for values in zip(*numeric)]
        require(int(rows[0].split()[8]) == 15, 'SCT projectile speed differs')
        if n >= 230:
            require(plaintext == ref['scripts'][str(n)]['plaintext']
                    and slots == ref['scripts'][str(n)]['slots'], 'SCT evidence differs')
        scripts[n] = slots
    require(scripts[230] == scripts[170] == scripts[171]
            and scripts[231] == scripts[172] == scripts[173], 'SCT low-fireball family differs')
    require(scripts[232] == [[1, 1, 2, 0, 4, 0, 2, 0, 1, 0, 219, 296]] + [[0] * 12 for _ in range(5)],
            'SCT center slot differs')
    skill_rows = crypt(sources['data/script/skillinfo.sct'], 123, TABLE[500]).decode('gb18030').splitlines()
    require([r for r in skill_rows if r.startswith('13\t')] == [ref['skill13_row']]
            and ref['skill13_row'].split()[3:5] == ['230', '231'], 'Skill13 mapping differs')
    sound_text = crypt(sources['data/script/Sound.sct'], 123, TABLE[500]).decode('gb18030')
    sound_rows = [list(map(int, row.split())) for row in sound_text.splitlines()]
    require(sound_rows == ref['sound_table_rows'] and len(sound_rows) == 189
            and all(len(row) == 2 for row in sound_rows), 'Sound table differs')
    require(not any(row[1] == 219 for row in sound_rows)
            and all(any(row[1] == n for row in sound_rows) for n in (85, 86, 87)), 'Sound slots differ')


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported area damage profile')
    ref = evidence()
    require(set(ref['source_sha256']) == set(INPUTS), 'T883 source inventory differs')
    pins = {name: ref['source_sha256'][name] for name in INPUTS}
    sources = {}
    for name, digest in pins.items():
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == digest, name + ' SHA256 differs')
        sources[name] = raw
    validate_scripts(sources, ref)
    effects = [effect_pack(sources, ref['center_effect'])]
    # The WAV exists but the original loader never loads slot219. Verify its
    # source metadata, then keep it out of both output files and playable sounds.
    with wave.open(io.BytesIO(sources['data/effect/0219.wav'])) as wav:
        require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                == (22050, 22048, 1, 2, 'NONE'), 'Unexpected original PCM219')
        require(len(wav.readframes(22048)) == 44096, 'Truncated PCM219')
    return dict(schema_version=1, profile=PROFILE, source_sha256=pins,
                evidence_sha256=EVIDENCE_SHA256, tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'],
                target_families={'1': {'script': 230, 'low_family': '1-2'},
                                 '2': {'script': 231, 'low_family': '3-4'}},
                effects=effects, sounds=[],
                metadata=dict(skill=13, levels=[1, 2], evidence='docs/research/t883-area-damage-visual-delta.md',
                    sound219=ref['sound219'],
                    limitations=['Target frames and sounds85/86/87 use the existing low-fireball pack',
                                 'Windows playback/tick phase and multi-target sound mix unmeasured',
                                 'Center posture1/state2 is only partially supported by presentation',
                                 'Finite effects do not control server state'])), {}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_area_damage_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_AREA_DAMAGE_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_area_damage_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var'
    publish = output_dir == ROOT / 'web/area-damage'
    require(publish or (output_dir.is_relative_to(allowed) and output_dir != allowed),
            'Output must be below this checkout var or exactly web/area-damage')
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
    files['area-damage-assets.js'] = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={n: sha(b) for n, b in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.area-damage-', dir=output_dir.parent))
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
    pack = build_area_damage_assets(args.client_root, args.output)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects']),
                         pixels=sum(e['metadata']['recorded_pixels'] for e in pack['effects']),
                         output=str(args.output.resolve()))))


if __name__ == '__main__':
    main()

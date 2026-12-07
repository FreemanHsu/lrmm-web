#!/usr/bin/env python3
"""Build only pinned skill1/lv1 self-cast resources into an isolated build or the production evasion cache."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import wave
sys.dont_write_bytecode = True
from ina import parse_ina_bytes, duration_ms
from evasion_effect import PROFILE, decode_evasion_an, require

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/skillinfo.sct': 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899',
    'data/script/spl100.sct': 'ff7e4fa782d4ded9fb8a0c62002eaeafa1f4bded99ed91d0efd2460925c2fd0c',
    'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
    'data/sprite/ef413.ina': '71f8683f1305f3787a58b98eb8665b60683dcab5978d8912e508935c0b265164',
    'data/sprite/ef413.an': '7fe2b9a70fe9b3442eeb1dd2912172314460924466620fc00068e6d4b4cb4d4f',
    'data/effect/0088.wav': '076a03932244b78d123afdbcc84b1e45890dc8fd2ef3cb9a01005037e1232f93',
    'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
}


def build_pack(client_root):
    sources = {}
    for name, expected in SOURCE_SHA256.items():
        raw = (Path(client_root) / name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, name + ' SHA256 differs')
        sources[name] = raw
    an = decode_evasion_an(sources['data/sprite/ef413.an'])
    ina = parse_ina_bytes(sources['data/sprite/ef413.ina'])
    require(ina['directions'] == 1 and [a['id'] for a in ina['actions']] == [0], 'Expected direction0/action0')
    timeline = ina['actions'][0]['steps']
    steps = [s['layers'][0]['frame'] for s in timeline]
    require(steps == list(range(21)), 'Expected complete 21-step ef413 timeline')
    require(all(s['events'] == [-1] * 5 for s in timeline), 'Unexpected INA event')
    actor = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    actor_steps = next(a['steps'] for a in actor['actions'] if a['id'] == 3)
    require(len(actor_steps) == 20 and all(s['events'] == [-1] * 5 for s in actor_steps), 'Unexpected actor action3')
    wav_data = sources['data/effect/0088.wav']
    with wave.open(io.BytesIO(wav_data)) as wav:
        require((wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes(), wav.getcomptype())
                == (2, 2, 22050, 30749, 'NONE'), 'Unexpected original WAV88')
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    visible = [f for f in frames if f['pixels']]
    overflow = sum(any(((c >> shift) & 31) + 31 * k // 30 > 31 for shift in (10, 5, 0))
                   for f in frames for _, _, k, c in f['pixels'])
    pack = dict(schema_version=1, profile=PROFILE, skill=1, level=1,
                steps=steps, tick_ms=25, ticks_per_step=2, completion_step=20,
                cleanup_next_tick=True, offset=[0, 0], frames=frames,
                actor=dict(type=0, action=3, direction=0,
                           step_ms=[duration_ms('player', i) for i in range(20)]),
                sound=dict(id=88, url='0088.wav', sample_rate=22050, sample_frames=30749,
                           channels=2, sample_width=2),
                source_sha256=dict(SOURCE_SHA256),
                metadata=dict(resource='ef413', attach='self', draw_pass=1,
                              completion_ms=1000, cleanup_ms=1025, nominal_duration_ms=1050,
                              completion_frame=0, empty_frames=[0], actor_duration_ms=750,
                              recorded_pixels=sum(len(f['pixels']) for f in frames),
                              overflow_possible_pixels=overflow,
                              bounds=[min(f['x'] for f in visible), min(f['y'] for f in visible),
                                      max(f['x'] + f['width'] for f in visible),
                                      max(f['y'] + f['height'] for f in visible)],
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                              state_lifetime='authoritative45/66; never loop or replay this cast from active state',
                              evidence='docs/evidence/t447-evasion-presentation.json',
                              limitations=['Static original evidence; Windows playback unmeasured',
                                           'RGB565 only; browser and real cast validation remain root work',
                                           'Fixed self result1/value0; nonzero value number presentation not exported']))
    return pack, wav_data


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Pinned ef413 sparse writes; native OR plus u16 store, never saturate. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_EVASION=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_evasion_assets(client_root, output_dir):
    source, output = Path(client_root).resolve(), Path(output_dir).resolve()
    isolated = ROOT.resolve() / 'var/t447-evasion'
    require(output.is_relative_to(isolated) or output == ROOT.resolve() / 'web/evasion',
            'Output must be under this checkout var/t447-evasion or exactly web/evasion')
    require(not output.is_relative_to(source) and not source.is_relative_to(output), 'Output overlaps source')
    for name in ('evasion-assets.js', '0088.wav'):
        path = output / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()), 'Unsafe output file')
    pack, wav_data = build_pack(source)
    rendered = javascript(pack).encode()
    output.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for name, data in (('0088.wav', wav_data), ('evasion-assets.js', rendered)):
            fd, temporary = tempfile.mkstemp(prefix='.' + name + '.', dir=output)
            os.close(fd)
            path = Path(temporary)
            staged.append((path, output / name))
            path.write_bytes(data)
        for path, destination in staged:
            os.replace(path, destination)
    finally:
        for path, _ in staged:
            path.unlink(missing_ok=True)
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    pack = build_evasion_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], metadata=pack['metadata'],
                         output_dir=str(args.output_dir.resolve()))))


if __name__ == '__main__':
    main()

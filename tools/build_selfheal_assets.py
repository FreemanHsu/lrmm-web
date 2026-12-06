#!/usr/bin/env python3
"""Build only pinned skill6/lv5 ef140 + original WAV95, entirely offline.

Reads named original files, never configuration or live state. Source pins are
T064's full files, including the EXE that establishes the timing/blend rules.
The explicit output may be the isolated T068 directory or web/selfheal for
root integration. No generated path may overlap the read-only client.
"""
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
from ina import FormatError, parse_ina_bytes, duration_ms
from selfheal_effect import PROFILE, decode_selfheal_an

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/skillinfo.sct': 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899',
    'data/script/spl154.sct': 'c6fb33196a96304292cb7c3ce1a1cc7c457c3c45c5c5bad6d583fdbbe394651d',
    'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
    'data/sprite/ef140.ina': 'b659b8196d797394d21e5cfb12b7283defdbfd5a1830be894595195cc63b2d00',
    'data/sprite/ef140.an': 'b625ee89b3f36b335f34ae6d1f5ec2d981170384e02c9776a39b8c48e2815799',
    'data/effect/0095.wav': 'bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8',
    'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
    'data/sprite/hg100.ina': 'e3bd541cfc0e54f07e6aa57e4899939d8937a5a64257b68175eaee1f62f6b7af',
    'data/sprite/hg200.ina': '3055cfe1a9c576ea9e4ce09241a086f76194b05e4a2a2a8215be6536fd9010d2',
    'data/sprite/hg300.ina': 'a5672540f21583ec8a82cf3593b01de901282b928fd2e63abaee9a93248f8f0c',
}


def require(ok, message):
    if not ok:
        raise FormatError(message)


def build_pack(client_root):
    """Authenticate every original before decoding or generating anything."""
    sources = {}
    for name, digest in SOURCE_SHA256.items():
        data = (Path(client_root) / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == digest, name + ' SHA256 differs')
        sources[name] = data
    an = decode_selfheal_an(sources['data/sprite/ef140.an'])
    ina = parse_ina_bytes(sources['data/sprite/ef140.ina'])
    require(ina['directions'] == 1 and [a['id'] for a in ina['actions']] == [0],
            'Expected ef140 direction0/action0')
    steps = [s['layers'][0]['frame'] for s in ina['actions'][0]['steps']]
    require(steps == [i // 2 for i in range(42)], 'Expected all 42 original INA steps')
    actor_ina = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    actor_steps = next(a['steps'] for a in actor_ina['actions'] if a['id'] == 3)
    require(len(actor_steps) == 20, 'Expected type0 action3 20 steps')
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    total = sum(len(f['pixels']) for f in frames)
    keep30 = sum(p[2] == 30 for f in frames for p in f['pixels'])
    require(len(frames) == 21 and total == 183322 and keep30 == 24332,
            'Expected complete ef140 sparse writes')
    wav_data = sources['data/effect/0095.wav']
    with wave.open(io.BytesIO(wav_data)) as wav:
        require((wav.getframerate(), wav.getnframes(), wav.getnchannels(),
                 wav.getsampwidth(), wav.getcomptype()) == (22050, 49376, 2, 2, 'NONE'),
                'Expected original PCM WAV95')
    pack = dict(schema_version=1, profile=PROFILE, steps=steps,
                tick_ms=25, ticks_per_step=2, completion_step=41,
                cleanup_next_tick=True, offset=[0, 0], frames=frames,
                actor=dict(type=0, action=3, direction=0,
                           step_ms=[duration_ms('player', i) for i in range(len(actor_steps))]),
                sound=dict(id=95, url='0095.wav', sample_rate=22050,
                           sample_frames=49376, channels=2, sample_width=2),
                source_sha256=dict(SOURCE_SHA256),
                metadata=dict(resource='ef140', skill=6, level=5,
                              completion_ms=2050, cleanup_ms=2075,
                              nominal_duration_ms=2100, completion_frame=0,
                              actor_duration_ms=750, recorded_pixels=total,
                              keep30_zero_writes=keep30,
                              bounds=[min(f['x'] for f in frames), min(f['y'] for f in frames),
                                      max(f['x'] + f['width'] for f in frames),
                                      max(f['y'] + f['height'] for f in frames)],
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                              evidence='docs/research/selfheal-visual.md',
                              limitations=['Static source timing; original Windows playback unmeasured',
                                           'RGB565 marked profile only; RGB555 display mode unverified',
                                           'Browser composition and audio latency require separate verification']))
    return pack, wav_data


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_selfheal_assets.py; pinned original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_SELF_HEAL=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_selfheal_assets(client_root, output_dir):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir).resolve()
    isolated = (ROOT / 'var/t068-selfheal-assets').resolve()
    production = ROOT / 'web/selfheal'
    require(output_dir.is_relative_to(isolated) or output_dir == production,
            'Output must be under var/t068-selfheal-assets or exactly web/selfheal')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    for name in ('selfheal-assets.js', '0095.wav'):
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, wav_data = build_pack(client_root)
    rendered = javascript(pack).encode('utf-8')
    output_dir.mkdir(parents=True, exist_ok=True)
    # Fully stage both bytestrings before replacing either published file.
    # WAV goes first; the JS is the availability marker for this fixed pack.
    staged = []
    try:
        for name, data in (('0095.wav', wav_data), ('selfheal-assets.js', rendered)):
            fd, temporary = tempfile.mkstemp(prefix='.' + name + '.', suffix='.tmp', dir=output_dir)
            os.close(fd)
            path = Path(temporary)
            staged.append((path, output_dir / name))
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
    pack = build_selfheal_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=len(pack['frames']),
                          steps=len(pack['steps']), recorded_pixels=pack['metadata']['recorded_pixels'],
                          output_dir=str(args.output_dir.resolve()))))


if __name__ == '__main__':
    main()

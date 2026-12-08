#!/usr/bin/env python3
"""Build pinned fireball8/lv5 dual effects and original WAV94, offline only.

Explicit output is restricted to this checkout's var/t738-assets or web/fireball. Whole-source
SHA checks precede parsing, and all structural checks precede staging output.
No renderer, actor pose, live state or configuration is modified.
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
from ina import FormatError, parse_ina_bytes
from fireball_effect import PROFILE, decode_fireball_an

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = {'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
 'data/script/spl174.sct': '12d851744f725f5bf390cf4cb6f6b83d69516e90718a339da3d85987dd81992f',
 'data/script/spl175.sct': '54313856203c3365ee35165e9080f890aa33e91ac6d108cddbb8bb4039e5a12d',
 'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
 'data/script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
 'data/sprite/ef021.an': 'dfd50266aa9e5b52144abf8ff7f6747accb2737d45e842d74cbf43f16d21b899',
 'data/sprite/ef021.ina': '488a9339b9629886e46fb9398c1ee5860de7bf77a120f04c175f3ea227e3c98f',
 'data/sprite/ef020.an': '4e027bcf2df3beaf1cef95249ea356e4831057ac0766475114c9b56e6d19909c',
 'data/sprite/ef020.ina': '108d23f009c8f0d9820944cad64a2fc421137ecbaf3e99e5269b6d179664ceb5',
 'data/effect/0094.wav': '930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93',
 'data/sprite/mh537.ina': 'a3e54ee7ace7fa5e38d2f9380e2a961c6ccf9d3caba4df792fdc1eabe87131e7'}
EXPECTED_EFFECTS = {'ef021': {'directions': 1,
           'banks': [0, 0, 0, 0, 0, 0, 0, 0],
           'action': 0,
           'frames_by_step': [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7],
           'flags_by_step': [32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32],
           'events': [[-1, -1, -1, -1, -1]],
           'keep_counts': {'0': 14795,
                           '1': 883,
                           '2': 862,
                           '3': 884,
                           '4': 947,
                           '5': 910,
                           '6': 974,
                           '7': 950,
                           '8': 976,
                           '9': 982,
                           '10': 985,
                           '11': 970,
                           '12': 983,
                           '13': 1027,
                           '14': 1122,
                           '15': 1061,
                           '16': 1130,
                           '17': 1224,
                           '18': 1238,
                           '19': 1379,
                           '20': 1391,
                           '21': 1582,
                           '22': 1766,
                           '23': 1959,
                           '24': 2080,
                           '25': 2513,
                           '26': 3156,
                           '27': 3862,
                           '28': 4475,
                           '29': 6320,
                           '30': 10473},
           'overflow_pixels_on_white': 10473,
           'first_overflow_pixel': [0, 46, 0, 30, 1024],
           'frames': [{'index': 0,
                       'anchor': [66, -300],
                       'dimensions': [80, 111],
                       'offset': 4,
                       'end': 17921,
                       'pixels': 5397,
                       'decoded_xy_keep_rgb555_sha256': '9da6b882488bfd4e2644c7eeda13e6544d435cb260d70a1274aa7c96b7455ee3'},
                      {'index': 1,
                       'anchor': [40, -266],
                       'dimensions': [111, 137],
                       'offset': 17921,
                       'end': 45583,
                       'pixels': 8556,
                       'decoded_xy_keep_rgb555_sha256': '3304782d59de0eb2606090869d2490b4cceb5c29fe752b170a2848323ee6b9bc'},
                      {'index': 2,
                       'anchor': [15, -279],
                       'dimensions': [168, 207],
                       'offset': 45583,
                       'end': 91664,
                       'pixels': 14301,
                       'decoded_xy_keep_rgb555_sha256': '51a168afb2473e50cae5c481e0921d57ceba518e5d6fb0f3b82c0ab357b05740'},
                      {'index': 3,
                       'anchor': [-9, -156],
                       'dimensions': [112, 140],
                       'offset': 91664,
                       'end': 120691,
                       'pixels': 8999,
                       'decoded_xy_keep_rgb555_sha256': 'f7a4f56a0a68a330eb9aa1f06e61af04109d7ad5c01667142f7ab8429396959f'},
                      {'index': 4,
                       'anchor': [-58, -169],
                       'dimensions': [176, 197],
                       'offset': 120691,
                       'end': 173202,
                       'pixels': 16459,
                       'decoded_xy_keep_rgb555_sha256': '5ccb16341e3f610be81937e6d345e4e4875ab8482937ab15e9f32de4d26c93f6'},
                      {'index': 5,
                       'anchor': [-68, -86],
                       'dimensions': [132, 120],
                       'offset': 173202,
                       'end': 209572,
                       'pixels': 11372,
                       'decoded_xy_keep_rgb555_sha256': 'db1ca9685e0bad5e55cacdbc3e9243451c223915f924a5721d0d00eab03071f3'},
                      {'index': 6,
                       'anchor': [-70, -81],
                       'dimensions': [138, 122],
                       'offset': 209572,
                       'end': 233922,
                       'pixels': 7366,
                       'decoded_xy_keep_rgb555_sha256': '4eed890d29c08d9dd17e9948aaa124813d206f0ff7dde65e86980d7b64bd30c5'},
                      {'index': 7,
                       'anchor': [-21, -68],
                       'dimensions': [62, 36],
                       'offset': 233922,
                       'end': 238693,
                       'pixels': 1409,
                       'decoded_xy_keep_rgb555_sha256': 'eeaa8d6942a7f16a7551fd709f4e609a29fb1249466189ba6ff4c5cc74be7960'}]},
 'ef020': {'directions': 1,
           'banks': [0, 0, 0, 0, 0, 0, 0, 0],
           'action': 0,
           'frames_by_step': [0, 0, 1, 1, 2, 2, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2],
           'flags_by_step': [0, 0, 0, 0, 0, 0, 0, 0, 32, 32, 32, 32, 32, 32, 32, 32],
           'events': [[-1, -1, -1, -1, -1]],
           'keep_counts': {'0': 6693,
                           '1': 226,
                           '2': 206,
                           '3': 192,
                           '4': 177,
                           '5': 159,
                           '6': 177,
                           '7': 173,
                           '8': 172,
                           '9': 179,
                           '10': 168,
                           '11': 163,
                           '12': 138,
                           '13': 149,
                           '14': 171,
                           '15': 172,
                           '16': 189,
                           '17': 201,
                           '18': 199,
                           '19': 216,
                           '20': 266,
                           '21': 293,
                           '22': 298,
                           '23': 297,
                           '24': 335,
                           '25': 363,
                           '26': 401,
                           '27': 511,
                           '28': 637,
                           '29': 778,
                           '30': 1189},
           'overflow_pixels_on_white': 1189,
           'first_overflow_pixel': [0, 100, 0, 30, 1024],
           'frames': [{'index': 0,
                       'anchor': [-67, -38],
                       'dimensions': [144, 80],
                       'offset': 4,
                       'end': 19725,
                       'pixels': 6025,
                       'decoded_xy_keep_rgb555_sha256': 'ee64bfda3ed2225a3a2577cbd712f9b990ed9a2e3f5e180ab19ffad021092dac'},
                      {'index': 1,
                       'anchor': [-71, -40],
                       'dimensions': [150, 84],
                       'offset': 19725,
                       'end': 37909,
                       'pixels': 5480,
                       'decoded_xy_keep_rgb555_sha256': 'e5da162d1072b9742e33c033506fc5698ff4c764083cca0e35452db14c7f1c0b'},
                      {'index': 2,
                       'anchor': [-75, -42],
                       'dimensions': [156, 88],
                       'offset': 37909,
                       'end': 51676,
                       'pixels': 3983,
                       'decoded_xy_keep_rgb555_sha256': 'ed0b05ed84f663afb294c29b76345f5711127c459a6f85f9ced3de01bd6da132'}]}}


def require(ok, message):
    if not ok:
        raise FormatError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def effect_pack(resource, sources, draw_pass, script, calls):
    expected = EXPECTED_EFFECTS[resource]
    an = decode_fireball_an(sources[f'data/sprite/{resource}.an'])
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina['directions'] == 1 and ina['banks'] == [0] * 8
            and ina['enabled'] == [1] + [0] * 7
            and ina['names'][0] == resource
            and ina['strides'] == [len(expected['frames'])] + [0] * 7
            and [a['id'] for a in ina['actions']] == [0],
            f'{resource}: expected direction0/action0 and sole enabled layer0')
    action = ina['actions'][0]
    require(action['direction_offsets'] == [0], 'Expected fixed direction0')
    require(len(action['steps']) == len(expected['frames_by_step']), 'Incomplete INA steps')
    steps = []
    for index, step in enumerate(action['steps']):
        require(step['events'] == [-1] * 5, 'Unexpected INA event')
        for layer_index, layer in enumerate(step['layers']):
            require(layer['order'] == [layer_index] and layer['rotation'] == 0
                    and layer['raw_aux'] == [0, 0, 0], 'Unexpected INA layer transform')
            require(layer['frame'] == (expected['frames_by_step'][index] if layer_index == 0 else -1)
                    and layer['flags'] == (expected['flags_by_step'][index] if layer_index == 0 else 0),
                    'Unexpected original INA frame/flags')
        layer = step['layers'][0]
        steps.append(dict(frame=layer['frame'], flags=layer['flags'],
                          visible=(layer['flags'] & 0xf0) > 0x10, events=step['events']))
    require(len(an['frames']) == len(expected['frames']), 'Incomplete AN frames')
    counts = {}
    for frame, ref in zip(an['frames'], expected['frames']):
        require([frame['x'], frame['y']] == ref['anchor']
                and [frame['width'], frame['height']] == ref['dimensions']
                and frame['source_offset'] == ref['offset'] and frame['next_offset'] == ref['end']
                and len(frame['pixels']) == ref['pixels']
                and frame['decoded_xy_keep_rgb555_sha256'] == ref['decoded_xy_keep_rgb555_sha256'],
                'Original AN frame layout/pixel digest differs')
        for _, _, keep, _ in frame['pixels']:
            counts[str(keep)] = counts.get(str(keep), 0) + 1
    require(counts == expected['keep_counts'], 'Original sparse keep distribution differs')
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    return dict(resource=resource, script=script, attach=2, **{'pass': draw_pass},
                direction=0, action=0, offset=[0, 0], ticks_per_step=2,
                timer_calls_per_tick=calls, completion_step=len(steps) - 1,
                completion_frame=0, cleanup_rule='target_completed_check', steps=steps, frames=frames,
                metadata=dict(bounds=[min(f['x'] for f in frames), min(f['y'] for f in frames),
                                      max(f['x'] + f['width'] for f in frames),
                                      max(f['y'] + f['height'] for f in frames)],
                              recorded_pixels=sum(len(f['pixels']) for f in frames),
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                              keep_counts=counts,
                              overflow_pixels_on_white=expected['overflow_pixels_on_white']))


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported fireball profile')
    sources = {}
    for name, digest in SOURCE_SHA256.items():
        data = (Path(client_root) / name).read_bytes()
        require(sha(data) == digest, name + ' SHA256 differs')
        sources[name] = data
    effects = [effect_pack('ef021', sources, 1, 'spl174', 1),
               effect_pack('ef020', sources, 4, 'spl175', 2)]
    wav_data = sources['data/effect/0094.wav']
    with wave.open(io.BytesIO(wav_data)) as wav:
        require((wav.getframerate(), wav.getnframes(), wav.getnchannels(),
                 wav.getsampwidth(), wav.getcomptype()) == (22050, 40435, 2, 2, 'NONE'),
                'Expected original PCM WAV94')
        require(len(wav.readframes(wav.getnframes())) == 40435 * 4, 'Truncated PCM WAV94')
    pack = dict(schema_version=1, profile=PROFILE, source_sha256=dict(SOURCE_SHA256),
                tick_ms=25, pixel_fields=['x', 'y', 'keep', 'rgb555'], effects=effects,
                sound=dict(id=94, file='0094.wav', sha256=sha(wav_data), sample_rate=22050,
                           sample_frames=40435, channels=2, sample_width=2, trigger='effect_creation'),
                metadata=dict(skill=8, level=5, evidence='docs/tasks/T735-fireball-visual-contract.md',
                              limitations=[
                                  'Static RGB565 source contract; Windows playback/display mode unmeasured',
                                  'Cleanup occurs at target completed check; actual update phase unmeasured',
                                  'Renderer, caster/target poses, browser audio and live playback not included',
                                  'Target mh537 action sound slot10/0010.wav not included or verified']))
    return pack, wav_data


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_fireball_assets.py; original sparse RGB565 writes. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_FIREBALL_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_fireball_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output directory must not be a symlink')
    output_dir = output_dir.resolve()
    # Do not resolve the allowed root: a redirected var/ must not grant new scope.
    isolated = ROOT / 'var/t738-assets'
    require(output_dir.is_relative_to(isolated) or output_dir == ROOT / 'web/fireball',
            'Output must be under this checkout var/t738-assets or exactly web/fireball')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir),
            'Output must not overlap read-only source')
    names = ('0094.wav', 'manifest.json', 'fireball-assets.js')
    for name in names:
        path = output_dir / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                'Output file must not be a symlink or directory')
    pack, wav_data = build_pack(client_root, profile=profile)
    rendered = javascript(pack).encode('utf-8')
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=dict(SOURCE_SHA256),
                    output_sha256={'0094.wav': sha(wav_data), 'fireball-assets.js': sha(rendered)})
    manifest_bytes = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.mkdir(parents=True, exist_ok=True)
    # All validation and serialization finish first. Stage every complete file
    # before publishing; JS is last, and remains the availability marker.
    staged = []
    try:
        for name, data in zip(names, (wav_data, manifest_bytes, rendered)):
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
    parser.add_argument('--profile', default=PROFILE, choices=[PROFILE])
    args = parser.parse_args()
    pack = build_fireball_assets(args.client_root, args.output_dir, profile=args.profile)
    print(json.dumps(dict(profile=pack['profile'],
                          frames=sum(len(e['frames']) for e in pack['effects']),
                          recorded_pixels=sum(e['metadata']['recorded_pixels'] for e in pack['effects']),
                          output_dir=str(args.output_dir.resolve()))))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Build pinned skill 3 self-cast resources for the original five levels."""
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
from evasion_effect import require
from fireball_effect import decode_marked_an

PROFILE = "counter3lv5-ef270-rgb565-or-v1"

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/skillinfo.sct': 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899',
    'data/script/spl124.sct': '319f2534c3e024e31c1378cf6831183bbba7873de5827b104f1d0d089877e1c9',
    'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
    'data/sprite/ef270.ina': '645eb8d7c3ac0c275d9c3c34a08d562b86cc9384e9f36f9efae58056607ef24c',
    'data/sprite/ef270.an': '9b9902b0b51b55ac1625243129ee1a19d907e3b7a80adf471088ef20087d242e',
    'data/effect/0091.wav': 'a0e406217a6262ea9742c0399ce480fc2f9b4bc14a2b70a2e2d54821f14b75b7',
    'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
}


LOWER_SOURCES = {
    'script/spl120.sct': 'be1999decaaaa81f346dea06ad48fe8331e6ebb14b1ff27662b3c9ee39f025bc',
    'script/spl121.sct': '0e8dff5a57a62036357a09ee9b5e99088e591bf7b84446524707081961c2a612',
    'script/spl122.sct': '7f8c2160b249cee786d757bf3d5d046593743d9a187b910ddd262c4aba1b8e37',
    'script/spl123.sct': '96de536d971b8fe3eebab5de576ad143837249599b6e1e574cf054ad4a736ab0',
    'sprite/ef414.ina': '1c4ef1d7b9c3726b0e8a779a225af1b4e40a15973400c873fac7e8865a66ab9c',
    'sprite/ef414.an': '4e027bcf2df3beaf1cef95249ea356e4831057ac0766475114c9b56e6d19909c',
    'sprite/ef290.ina': 'b99bdd50f6109d9f15c3353720fede56490d1433cfcea4ff38dc59a4b2af957c',
    'sprite/ef290.an': 'ee5caa8c1656a31fc7b49f4ed8ba375647d6f02dedf77833e424b5ac222ad921',
}


def lower_effects(root):
    def read(path):
        raw = (Path(root)/'data'/path).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==LOWER_SOURCES[path], 'Counter input changed: '+path)
        return raw

    for script in range(120,124):
        read(f'script/spl{script}.sct')
    result = {}
    for number,frames,pixels in ((414,3,15488),(290,9,34669)):
        resource = 'ef'+str(number)
        decoded = decode_marked_an(read('sprite/'+resource+'.an'),max_frames=frames,max_pixels=pixels)
        images = decoded['frames']
        require(len(images)==frames and sum(len(f['pixels']) for f in images)==pixels,'Unexpected frame data')
        ina = parse_ina_bytes(read('sprite/'+resource+'.ina'))
        require(ina['directions']==1 and [a['id'] for a in ina['actions']]==[0],'Unexpected actions')
        timeline = ina['actions'][0]['steps']
        expected = ([0,0,1,1,2,2,0,0,0,0,1,1,1,2,2,2] if number==414
                    else [i//2 for i in range(18)])
        require([s['layers'][0]['frame'] for s in timeline]==expected,'Unexpected counter steps')
        steps = []
        for i,step in enumerate(timeline):
            require(step['events']==[-1]*5,'Unexpected counter event')
            for j,layer in enumerate(step['layers']):
                enabled = j==0 and (number!=414 or i>=8)
                require(layer['order']==[j] and not layer['rotation'] and layer['raw_aux']==[0]*3
                        and layer['flags']==(32 if enabled else 0) and (not j or layer['frame']==-1),
                        'Unexpected counter layer')
            # A valid frame index on a disabled layer still draws nothing.
            steps.append(expected[i] if step['layers'][0]['flags']==32 else -1)
        result[resource] = dict(steps=steps,frames=[
            {k:f[k] for k in ('x','y','width','height','pixels')} for f in images])
    return result


def build_pack(client_root):
    sources = {}
    for name, expected in SOURCE_SHA256.items():
        raw = (Path(client_root) / name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, name + ' SHA256 differs')
        sources[name] = raw
    an = decode_marked_an(sources['data/sprite/ef270.an'], max_frames=17, max_pixels=188844)
    ina = parse_ina_bytes(sources['data/sprite/ef270.ina'])
    require(ina['directions'] == 1 and [a['id'] for a in ina['actions']] == [0], 'Expected direction0/action0')
    timeline = ina['actions'][0]['steps']
    steps = [s['layers'][0]['frame'] for s in timeline]
    require(steps == [i // 2 for i in range(34)], 'Expected complete 34-step ef270 timeline')
    require(len(an['frames']) == 17 and sum(len(f['pixels']) for f in an['frames']) == 188844, 'Unexpected ef270 frame/pixel count')
    for step in timeline:
        for j, layer in enumerate(step['layers']):
            require(layer['order'] == [j] and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3, 'Unexpected layer transform')
            require(layer['flags'] == (32 if j == 0 else 0) and (j == 0 or layer['frame'] == -1), 'Unexpected layer flags/frame')
    require(all(s['events'] == [-1] * 5 for s in timeline), 'Unexpected INA event')
    actor = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    actor_steps = next(a['steps'] for a in actor['actions'] if a['id'] == 3)
    require(len(actor_steps) == 20 and all(s['events'] == [-1] * 5 for s in actor_steps), 'Unexpected actor action3')
    wav_data = sources['data/effect/0091.wav']
    with wave.open(io.BytesIO(wav_data)) as wav:
        require((wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes(), wav.getcomptype())
                == (2, 2, 22050, 29805, 'NONE'), 'Unexpected original WAV91')
    frames = [{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in an['frames']]
    visible = [f for f in frames if f['pixels']]
    overflow = sum(any(((c >> shift) & 31) + 31 * k // 30 > 31 for shift in (10, 5, 0))
                   for f in frames for _, _, k, c in f['pixels'])
    pack = dict(schema_version=1, profile=PROFILE, skill=3, level=5,
                steps=steps, tick_ms=25, ticks_per_step=2, completion_step=33,
                cleanup_next_tick=True, offset=[0, 0], frames=frames,
                actor=dict(type=0, action=3, direction=0,
                           step_ms=[duration_ms('player', i) for i in range(20)]),
                sound=dict(id=91, url='0091.wav', sample_rate=22050, sample_frames=29805,
                           channels=2, sample_width=2),
                source_sha256=dict(SOURCE_SHA256),
                metadata=dict(resource='ef270', attach='self', draw_pass=1,
                              completion_ms=1650, cleanup_ms=1675, nominal_duration_ms=1700,
                              completion_frame=0, empty_frames=[], actor_duration_ms=750,
                              recorded_pixels=sum(len(f['pixels']) for f in frames),
                              overflow_possible_pixels=overflow,
                              bounds=[min(f['x'] for f in visible), min(f['y'] for f in visible),
                                      max(f['x'] + f['width'] for f in visible),
                                      max(f['y'] + f['height'] for f in visible)],
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256'] for f in an['frames']],
                              state_lifetime='authoritative45/66; never loop or replay this cast from active state',
                              evidence='docs/tasks/T842-counter-presentation.md',
                              limitations=['Static original evidence; Windows playback unmeasured',
                                           'RGB565 only; browser and real cast validation remain root work',
                                           'Self result1 cast presentation; nonzero value numbers not exported']))
    pack['lower'] = lower_effects(client_root)
    return pack, wav_data


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Pinned counter effects. Sparse RGB565 writes and native OR. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_COUNTER=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_counter_assets(client_root, output_dir):
    source, output = Path(client_root).resolve(), Path(output_dir).resolve()
    isolated = ROOT.resolve() / 'var/t842-assets'
    require(output.is_relative_to(isolated) or output == ROOT.resolve() / 'web/counter',
            'Output must be under this checkout var/t842-assets or exactly web/counter')
    require(not output.is_relative_to(source) and not source.is_relative_to(output), 'Output overlaps source')
    for name in ('counter-assets.js', '0091.wav'):
        path = output / name
        require(not path.is_symlink() and (not path.exists() or path.is_file()), 'Unsafe output file')
    pack, wav_data = build_pack(source)
    rendered = javascript(pack).encode()
    output.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for name, data in (('0091.wav', wav_data), ('counter-assets.js', rendered)):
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
    pack = build_counter_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], metadata=pack['metadata'],
                         output_dir=str(args.output_dir.resolve()))))


if __name__ == '__main__':
    main()

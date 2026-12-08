#!/usr/bin/env python3
"""T766 bounded, read-only original-client probe; JSON to stdout, no live IO.

Only fireball levels 1..4; level 5 reuses T735. No build/cache mutations.
Run with python3 -B. All newly interpreted source files are SHA pinned.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import wave

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes
from protocol import crypt, TABLE
from research_effect_timing import PE

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
PINS = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
    'data/script/spl170.sct': '02698565d503b1a97481cb7ed7311faa6e3e234d7088d11685cd0b09c62bb2ec',
    'data/script/spl171.sct': 'e1652563213bba7e4f46e7027de631fca16ff7f8d1d02d165c52afdd7652d01a',
    'data/script/spl172.sct': '440c325d72865e56341fd8268ea585761a95f1d86bc14415c249a207d2f0f953',
    'data/script/spl173.sct': '8ff396112d5c73f9eb5556599b89a0846d1b951ae0090ff79cdaf82a360f37de',
    'data/sprite/ef002.an': '8b00d20dc5190abecf94a85a76f6845eb9e0c5169cb841b3d6dea93de568175d',
    'data/sprite/ef002.ina': '16f38bdbd1014e5c39d46edbe9c75386342fe1cd4d5e0fd3d505830d28b7e8cb',
    'data/sprite/ef011.an': '31871ae4097b2c44c04f15b5884fae90512b6043cfdf056b0dfff8d85d0e43a0',
    'data/sprite/ef011.ina': '2da0839afbc81035556853f07bfc8f17a0930ded85981efcc4a2d67a105d8ba9',
    'data/sprite/ef010.an': 'a88158d55aa486d0fa0ab0cfb377f185410abf36f6d03449e9cde4a3936577b8',
    'data/sprite/ef010.ina': '6696fc472189787b31a0c6a8f038ce9a1b97881cedf34bdb4aa6a4152429529e',
    'data/effect/0085.wav': '772a74c087ba4f41ba327b8f06974f3a110b63713ac90f678ab8e6747380e492',
    'data/effect/0086.wav': '9b7ee970e3ad19856cd0b984e83a48f342056df4b36519aafeff6cfc7773fa87',
    'data/effect/0087.wav': '481c583737a6f95ec7f0dd4fa77d521e58d113a4a83e29562dffbff8b669ae02',
}
WINDOWS = [
    ('level-script selection', 0x41aab7, 0x41aafa),
    ('fireball dispatch and lv5-only extra', 0x41ac7c, 0x41ace7),
    ('caster state3 after creation', 0x41aee7, 0x41af1a),
    ('header fields including speed', 0x436d5a, 0x436e6a),
    ('effect slot copy and direction0', 0x435d0b, 0x435d5f),
    ('effect construction args', 0x435e6f, 0x435ea6),
    ('initial exact trigger gate', 0x437990, 0x4379ab),
    ('effect construction attach and sound', 0x4379cd, 0x437af4),
    ('stationary and moving init, posture', 0x43635d, 0x436589),
    ('completion and type1 successor', 0x435ee0, 0x435fa9),
    ('successor resolves actor ids', 0x437ea0, 0x438020),
    ('finite, pingpong, looping timer', 0x436180, 0x43628b),
    ('moving target update and tile arrival', 0x436894, 0x4369fc),
    ('speed byte setter', 0x450540, 0x45054d),
    ('motion constructor residual0', 0x450a68, 0x450a7f),
    ('integer pixel motion', 0x4507bb, 0x4509ee),
    ('pixel to map cell', 0x44e51e, 0x44e590),
    ('monster update and cleanup', 0x4177a0, 0x417821),
    ('caster update and cleanup', 0x419880, 0x419993),
    ('monster pass01 draw', 0x4175b0, 0x4175f0),
    ('caster pass01 draw', 0x419b00, 0x419b40),
    ('effect draw entry', 0x436160, 0x43617e),
    ('draw arguments no motion angle', 0x451426, 0x451457),
    ('monster posture setter', 0x416a70, 0x416b1c),
    ('monster action from state', 0x416b90, 0x416c81),
    ('effect vtable', 0x51c700, 0x51c740),
    ('fireball dispatch jump tables', 0x41affc, 0x41b044),
]
EXPECTED_STEPS = {
    'ef002': [[i for i in range(5) for _ in range(2)],
              [i for i in range(5, 11) for _ in range(2)],
              [i for i in range(11, 19) for _ in range(2)]],
    'ef011': [list(range(6))], 'ef010': [list(range(8))],
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def probe(client=CLIENT, asm=ASM):
    sources = {}
    for name, digest in PINS.items():
        raw = (client / name).read_bytes()
        assert sha(raw) == digest, name
        sources[name] = raw
    asm_raw = asm.read_bytes()
    assert sha(asm_raw) == 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
    pe = PE(sources['MixMaster.exe'])
    lines = asm_raw.decode().splitlines()
    windows = []
    for label, start, end in WINDOWS:
        raw = pe.read(start, end - start)
        excerpt = [line for line in lines if start <= int(line[:8], 16) < end]
        windows.append(dict(label=label, va=hex(start), end_exclusive=hex(end),
                            sha256=sha(raw), hex=raw.hex(), disassembly=excerpt))
    # Linear source disassembly loses alignment before this tiny function.
    assert pe.read(0x436160, 30).hex() == '6683b92601000000750532c0c204008b44240450e8c7b10100b001c20400'
    next(w for w in windows if w['label'] == 'effect draw entry')['disassembly_note'] = 'Use exact function bytes; linear listing begins at 436162 and is misaligned.'
    assert pe.u32(0x51c700 + 8) == 0x436870
    assert pe.u32(0x51c700 + 12) == 0x436180
    assert pe.u32(0x51c700 + 20) == 0x436160
    assert pe.u32(0x51c700 + 44) == 0x450540
    jump = pe.read(0x41b028 + 8 - 2, 1)[0]
    assert pe.u32(0x41affc + 4 * jump) == 0x41acc2
    scripts = []
    for number in range(170, 174):
        raw = sources[f'data/script/spl{number}.sct']
        text = crypt(raw, 123, TABLE[500]).decode('gb18030')
        rows = text.splitlines()
        numeric = [list(map(int, row.split())) for row in rows[1:13]]
        assert all(len(row) == 6 for row in numeric)
        slots = [list(values) for values in zip(*numeric)]
        header = rows[0].split()
        assert header[8] == '15'
        scripts.append(dict(script=number, plaintext=text, slots=slots, projectile_speed=15))
    assert scripts[0]['slots'] == scripts[1]['slots']
    assert scripts[2]['slots'] == scripts[3]['slots']
    assert scripts[0]['slots'][:3] == [
        [1,1,1,0,1,0,2,0,1,0,85,2],
        [1,2,2,1,0,1,3,1,0,-20,86,2],
        [1,3,2,0,1,2,2,0,2,0,87,2]]
    assert scripts[2]['slots'][:2] == [
        [1,1,2,1,0,0,3,1,0,-20,86,11],
        [1,2,2,0,1,0,2,0,2,0,87,10]]
    assets = {}
    for resource, sequences in EXPECTED_STEPS.items():
        ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
        assert ina['enabled'] == [1] + [0] * 7
        assert ina['directions'] == 1 and ina['banks'] == [0] * 8
        assert [a['id'] for a in ina['actions']] == list(range(len(sequences)))
        actions = []
        for action, frames in zip(ina['actions'], sequences):
            assert action['direction_offsets'] == [0]
            assert [s['layers'][0]['frame'] for s in action['steps']] == frames
            for step_index, step in enumerate(action['steps']):
                assert step['events'] == [-1] * 5
                for i, layer in enumerate(step['layers']):
                    expected_order = 0 if resource == 'ef011' and step_index == 0 else i
                    assert layer['order'] == [expected_order] and layer['rotation'] == 0
                    assert layer['raw_aux'] == [0, 0, 0]
                    assert layer['flags'] == (32 if i == 0 else 0)
                    assert i == 0 or layer['frame'] == -1
            actions.append(dict(id=action['id'], frames_by_step=frames,
                                flags_by_step=[32]*len(frames), events=[-1]*5,
                                layer_order_by_step=[[l['order'] for l in s['layers']] for s in action['steps']]))
        an = decode_marked_an(sources[f'data/sprite/{resource}.an'], max_frames=19, max_pixels=100000)
        assert len(an['frames']) == ina['strides'][0] == {'ef002':19,'ef011':6,'ef010':8}[resource]
        frames, keep_counts, overflow = [], {}, 0
        for frame in an['frames']:
            for _, _, keep, color in frame['pixels']:
                keep_counts[str(keep)] = keep_counts.get(str(keep), 0) + 1
                overflow += any(((color >> s) & 31) + 31 * keep // 30 > 31 for s in (10,5,0))
            frames.append({k:v for k,v in frame.items() if k not in ('pixels','record_stream')})
            frames[-1]['recorded_pixels'] = len(frame['pixels'])
        assets[resource] = dict(actions=actions, directions=1, banks=ina['banks'],
                                frames=frames, keep_counts=keep_counts,
                                recorded_pixels=sum(f['recorded_pixels'] for f in frames),
                                overflow_pixels_on_white=overflow)
    sound_rows = crypt(sources['data/script/Sound.sct'],123,TABLE[500]).decode('gb18030').splitlines()
    sounds = []
    for slot, rowid, channels, count in ((85,74,2,4396),(86,75,1,15797),(87,76,2,7191)):
        row = f'{rowid}\t{slot}'
        assert row in sound_rows
        with wave.open(io.BytesIO(sources[f'data/effect/{slot:04d}.wav'])) as wav:
            assert (wav.getnchannels(),wav.getsampwidth(),wav.getframerate(),wav.getnframes(),wav.getcomptype()) == (channels,2,22050,count,'NONE')
            assert len(wav.readframes(count)) == channels*2*count
        sounds.append(dict(slot=slot, sound_row=row, channels=channels, sample_width=2,
                           sample_rate=22050, sample_frames=count, seconds=count/22050))
    return dict(schema_version=1, task='T766', baseline='53afc37', offline_only=True,
                live_verified=False, client_root=str(client), asm=str(asm),
                source_sha256=PINS, asm_sha256=sha(asm_raw), scripts=scripts,
                assets=assets, sounds=sounds, windows=windows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, default=CLIENT)
    parser.add_argument('--disassembly', type=Path, default=ASM)
    args = parser.parse_args()
    print(json.dumps(probe(args.client_root, args.disassembly), ensure_ascii=False, indent=2) + '\n', end='')

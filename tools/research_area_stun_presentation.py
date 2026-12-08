#!/usr/bin/env python3
"""T779 bounded offline probe; stdout only, no network/config/cache writes."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from protocol import crypt, TABLE
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from ina import FormatError, parse_ina_bytes
from fireball_effect import decode_marked_an


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    exe, asm = CLIENT.read_bytes(), CLIENT_ASM.read_bytes()
    assert sha(exe) == HASHES['client'] and sha(asm) == HASHES['client_asm']
    result = dict(task='T779', offline_only=True, sources={}, scripts={}, effects={}, windows=[])
    result['sources'].update({'MixMaster.exe': sha(exe), 'client-disassembly.txt': sha(asm)})

    def read(name):
        raw = (CLIENT.parent / name).read_bytes()
        result['sources'][name] = sha(raw)
        return raw

    for name in ['skillinfo', 'spl135', 'spl210', 'spl211', 'spl212', 'Sound']:
        text = crypt(read(f'data/script/{name}.sct'), 123, TABLE[500]).decode('gb18030')
        if name == 'skillinfo':
            text = '\n'.join(line for line in text.splitlines() if line.startswith(('4\t', '11\t')))
        if name == 'Sound':
            text = '\n'.join(line for line in text.splitlines() if line in ['81\t92', '82\t93'])
        result['scripts'][name] = text
    assert result['scripts']['skillinfo'].splitlines()[1].split('\t')[3] == '210'
    for script, resources in [('spl210', ['150', '161']), ('spl211', ['411', '0']), ('spl212', ['150', '0'])]:
        assert result['scripts'][script].splitlines()[12].split()[:2] == resources
    for name, action_id in [('ef150', 0), ('ef161', 1), ('ef411', 0)]:
        ina = parse_ina_bytes(read(f'data/sprite/{name}.ina'))
        an_raw = read(f'data/sprite/{name}.an')
        try:
            an = decode_marked_an(an_raw, max_frames=26, max_pixels=1_000_000)
            decode_error = None
        except FormatError as error:
            an = {'frames': []}
            decode_error = str(error)
        headers, offset = [], 4
        for index in range(struct.unpack_from('<I', an_raw)[0]):
            marker, x, y, width, height, size = struct.unpack_from('<HhhHHI', an_raw, offset)
            assert marker == 0x7531 and offset + 14 + size <= len(an_raw)
            headers.append(dict(index=index, x=x, y=y, width=width, height=height, payload_bytes=size))
            offset += 14 + size
        assert offset == len(an_raw)
        action = next(a for a in ina['actions'] if a['id'] == action_id)
        assert ina['directions'] == 1 and ina['enabled'] == [1] + [0] * 7
        assert action['direction_offsets'] == [0]
        steps = []
        for step in action['steps']:
            assert step['events'] == [-1] * 5
            for index, layer in enumerate(step['layers']):
                assert layer['order'] == [index] and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3
                if index:
                    assert layer['frame'] == -1 and layer['flags'] == 0
            steps.append(dict(frame=step['layers'][0]['frame'], flags=step['layers'][0]['flags']))
        result['effects'][name] = dict(action=action_id, directions=ina['directions'], decode_error=decode_error, an_headers=headers,
            steps=steps, frames=[{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')}
                                for f in an['frames']], pixels=sum(len(f['pixels']) for f in an['frames']))
    ref = json.loads((ROOT / 'docs/evidence/t750-original-source/evidence.json').read_text())
    for number in [92, 93]:
        name = f'data/effect/{number:04}.wav'
        assert sha(read(name)) == ref['source_sha256'][name]
    windows = [(0x401470, 0x401540), (0x41affc, 0x41b044)]
    archived = json.loads((ROOT / 'docs/evidence/t773-area-stun-source.json').read_text())
    for window in archived['windows']:
        if window['source'] == 'client' and ('95 complete' in window['label'] or 'presentation dispatch' in window['label'] or '45 monster' in window['label']):
            raw = virtual_read(exe, int(window['va'], 16), int(window['end_exclusive'], 16) - int(window['va'], 16))
            assert sha(raw) == window['sha256']
            result['windows'].append(window)
    lines = []
    for line in asm.decode().splitlines():
        try:
            address = int(line.split()[0], 16)
        except (ValueError, IndexError):
            continue
        lines.append((address, line))
    for start, end in windows:
        raw = virtual_read(exe, start, end - start)
        result['windows'].append(dict(va=hex(start), end_exclusive=hex(end), hex=raw.hex(), sha256=sha(raw),
            disassembly=[line for address, line in lines if start <= address < end]))
    dispatch = {}
    for skill in [4, 11]:
        index = virtual_read(exe, 0x41b028 + skill - 2, 1)[0]
        dispatch[str(skill)] = hex(struct.unpack('<I', virtual_read(exe, 0x41affc + index * 4, 4))[0])
    assert dispatch == {'4': '0x41aeaa', '11': '0x41ae0a'}
    assert 0x9876a8 + 211 * 0x278 == 0x9a7f90
    result['dispatch'] = dispatch
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

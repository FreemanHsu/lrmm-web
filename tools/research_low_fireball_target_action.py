#!/usr/bin/env python3
"""T770: bounded read-only action4/419 audit; stdout only; run python3 -B."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from PIL import Image
from ina import parse_ina_bytes, resolve
from protocol import crypt, TABLE
from research_effect_timing import PE

REPO = Path(__file__).resolve().parents[1]
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
PINS = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
    'data/sprite/mh537.ina': 'a3e54ee7ace7fa5e38d2f9380e2a961c6ccf9d3caba4df792fdc1eabe87131e7',
    'data/sprite/mh537.an': '49817f78ae4012acc652ab39b6175e50250a8bbcb1b0176918f59155323f4e35',
}
CACHE_PINS = {
    'web/gameplay-assets.js': '2a1847df46d3e555871fa0189aa57fcd259260795dd53d2670d1b6fa7694e057',
    'web/gameplay/419.png': 'b2dd66b8199ac1994314f65e6468f8d3843c27aa44b99874552a68210ef7c744',
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def frames(raw):
    """Read AN framing; decode only the eight referenced action4 source frames."""
    count, = struct.unpack_from('<I', raw)
    pos = 4
    result = {}
    for index in range(count):
        if raw[pos:pos + 2] == b'\x30\x75':
            pos += 2
            continue
        x, y, w, h, size = struct.unpack_from('<hhHHI', raw, pos)
        pos += 12
        payload = raw[pos:pos + size]
        assert len(payload) == size
        pos += size
        if index not in {47, 48, 49, 50, 99, 100, 101, 102}:
            continue
        # Ordinary actor AN has its existing two-byte payload header, not the
        # effect-only 0x7531 marker. Match the established ordinary decoder.
        image = Image.new('RGBA', (w, h))
        p, cx, cy = 2, 0, 0
        while p < len(payload):
            op, = struct.unpack_from('<H', payload, p)
            p += 2
            if op == 0:
                skip, = struct.unpack_from('<H', payload, p)
                p += 2
                cx += skip
            elif op == 65535:
                width, = struct.unpack_from('<H', payload, p)
                p += 2
                assert cx == width == w
                cx, cy = 0, cy + 1
            else:
                for value in struct.unpack_from('<' + 'H' * op, payload, p):
                    image.putpixel((cx, cy), tuple(((value >> shift) & 31) * 255 // 31 for shift in (10, 5, 0)) + (255,))
                    cx += 1
                p += op * 2
        assert p == len(payload) and cy == h and cx == 0
        result[index] = (x, y, image)
    assert pos == len(raw) and len(result) == 8
    return result


def main():
    source = {}
    for name, digest in PINS.items():
        source[name] = (CLIENT / name).read_bytes()
        assert sha(source[name]) == digest, name
    for name, digest in CACHE_PINS.items():
        assert sha((REPO / name).read_bytes()) == digest, name
    asm = ASM.read_bytes()
    assert sha(asm) == 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
    rows = crypt(source['data/script/monster.sct'], 123, TABLE[500]).decode('gb18030').splitlines()
    monster = next(r.split('\t') for r in rows if r.split('\t')[0] == '419')
    assert monster[2] == '537'
    ina = parse_ina_bytes(source['data/sprite/mh537.ina'])
    action = next(a for a in ina['actions'] if a['id'] == 4)
    assert ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0] and len(action['steps']) == 12
    assert all(s['events'] == [-1] * 5 and s['layers'][0]['flags'] == 32 for s in action['steps'])
    raw_pack = (REPO / 'web/gameplay-assets.js').read_text()
    packs = json.loads(raw_pack.split('=', 1)[1].strip().removesuffix(';'))
    pack = packs['419']
    assert pack['source'] == 'mh537'
    original = frames(source['data/sprite/mh537.an'])
    atlas = Image.open(REPO / 'web/gameplay/419.png').convert('RGBA')
    directions = []
    for direction in range(8):
        clip = pack['clips'][f'4:{direction}']
        assert len(clip['steps']) == 12 and clip['duration'] == 600
        refs = []
        for step, exported in zip(action['steps'], clip['steps']):
            index, flip = resolve(ina, action, step, 0, direction)
            texture = pack['textures'][exported['texture']]
            x, y, image = original[index]
            if flip:
                x = -x - image.width
                image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            assert exported['ms'] == 50
            assert (texture['source_frame'], texture['flip'], texture['dx'], texture['dy'], texture['w'], texture['h']) == (index, flip, x, y, image.width, image.height)
            sx, sy = texture['sx'], texture['sy']
            assert atlas.crop((sx, sy, sx + image.width, sy + image.height)).tobytes() == image.tobytes()
            refs.append({'frame': index, 'flip': flip, 'rgba_sha256': sha(image.tobytes())})
        directions.append({'direction': direction, 'steps': refs})
    pe = PE(source['MixMaster.exe'])
    tables = [0x51ba88, 0x51bb90]
    for table in tables:
        assert pe.u32(table + 0x28) == 0x416a70 and pe.u32(table + 0xc) == 0x416b90
    windows = []
    lines = asm.decode().splitlines()
    for label, start, end in [
        ('state setter/restart/attack precedence', 0x416a70, 0x416b1c),
        ('action timer/end/death clamp', 0x416b90, 0x416c81),
        ('posture death gate', 0x436531, 0x436589),
    ]:
        raw = pe.read(start, end - start)
        windows.append({'label': label, 'start': hex(start), 'end_exclusive': hex(end), 'sha256': sha(raw), 'hex': raw.hex(), 'disassembly': [line for line in lines if start <= int(line[:8], 16) < end]})
    print(json.dumps({'scope': '419 action4 only; static originals/cache, not Windows/live acceptance', 'source_sha256': PINS, 'cache_sha256': CACHE_PINS, 'asm_sha256': sha(asm), 'monster': monster[:3], 'steps': 12, 'tick_ms': 25, 'ticks_per_step': 2, 'duration_ms': 600, 'events': [-1] * 5, 'directions': directions, 'existing_action4_inventory_not_source_verified': {k: len(v['clips'].get('4:0', {}).get('steps', [])) for k, v in packs.items()}, 'vtables': [hex(t) for t in tables], 'windows': windows}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

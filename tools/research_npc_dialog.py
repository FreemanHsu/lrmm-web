#!/usr/bin/env python3
"""Static T014 evidence only. No network, game session, config, Lua execution or writes."""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read

SCRIPT_ROOT = Path('/private/tmp/lrmm-pets.a88Xku/script')
SCRIPT_MANIFEST = '7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9'
QUEST281_SHA = '4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae'
LUA_OPS = ('MOVE LOADK LOADBOOL LOADNIL GETUPVAL GETGLOBAL GETTABLE SETGLOBAL SETUPVAL '
           'SETTABLE NEWTABLE SELF ADD SUB MUL DIV MOD POW UNM NOT LEN CONCAT JMP EQ LT LE '
           'TEST TESTSET CALL TAILCALL RETURN FORLOOP FORPREP TFORLOOP SETLIST CLOSE CLOSURE VARARG').split()


class Lua51Reader:
    """Read the pinned 32-bit little-endian Lua 5.1 chunk. Never executes bytecode."""
    def __init__(self, data):
        if data[:12] != bytes.fromhex('1b4c75615100010404040800'):
            raise ValueError('Unexpected Lua ABI/header')
        self.data, self.pos = data, 12

    def number(self, fmt):
        result = struct.unpack_from('<' + fmt, self.data, self.pos)[0]
        self.pos += struct.calcsize(fmt)
        return result

    def string(self):
        size = self.number('I')
        if not size:
            return None
        raw = self.data[self.pos:self.pos + size]
        self.pos += size
        if len(raw) != size or raw[-1:] != b'\0':
            raise ValueError('Malformed Lua string')
        return raw[:-1].decode('gb18030', errors='replace')

    def prototype(self):
        offset = self.pos
        source = self.string()
        first, last = self.number('I'), self.number('I')
        attrs = [self.number('B') for _ in range(4)]
        code = [self.number('I') for _ in range(self.number('I'))]
        constants = []
        for _ in range(self.number('I')):
            tag = self.number('B')
            if tag == 0:
                value = None
            elif tag == 1:
                value = bool(self.number('B'))
            elif tag == 3:
                value = self.number('d')
            elif tag == 4:
                value = self.string()
            else:
                raise ValueError('Unknown Lua constant')
            constants.append(value)
        children = [self.prototype() for _ in range(self.number('I'))]
        lines = [self.number('I') for _ in range(self.number('I'))]
        locals_ = [(self.string(), self.number('I'), self.number('I')) for _ in range(self.number('I'))]
        upvalues = [self.string() for _ in range(self.number('I'))]
        return dict(offset=offset, source=source, first=first, last=last, attrs=attrs,
                    code=code, constants=constants, children=children, lines=lines,
                    locals=locals_, upvalues=upvalues)


def quest281(root):
    path = root / 'quest41_传送猪和GP场传送.lua'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != QUEST281_SHA:
        raise ValueError('Quest281 script differs from reviewed copy')
    reader = Lua51Reader(data)
    top = reader.prototype()
    assert reader.pos == len(data)
    assignments = [i for i, w in enumerate(top['code'])
                   if w & 63 == 7 and top['constants'][w >> 14] == 'NPC_QUEST_281']
    assert len(assignments) == 1
    assignment = assignments[0]
    register = (top['code'][assignment] >> 6) & 255
    closure = next(i for i in range(assignment - 1, -1, -1)
                   if top['code'][i] & 63 == 36 and (top['code'][i] >> 6) & 255 == register)
    function = top['children'][top['code'][closure] >> 14]
    assert (function['offset'], function['first'], function['last']) == (12125, 277, 301)
    # req==1 path is PC1..36: EQ(req,K0=1) skips JMP; exactly one named read call.
    code, constants = function['code'], function['constants']
    assert constants[0] == 1 and (code[2] & 63) == 23
    assert [i + 1 for i, w in enumerate(code[:36]) if w & 63 in (28, 29)] == [9]
    assert code[6] & 63 == 5 and constants[code[6] >> 14] == 'GetHeroName'
    assert code[35] & 63 == 30 and code[35] >> 23 == 16
    assert not any(w & 63 in (7, 8, 9) for w in code[:36])
    helper = top['children'][0]
    helper_globals = sorted(set(helper['constants'][w >> 14] for w in helper['code'] if w & 63 == 5))
    assert helper_globals == ['AddMoney', 'GetItemCount', 'GetMoney', 'MoveZone']
    print(f'Quest281 SHA256 {QUEST281_SHA}; prototype offset=0x{function["offset"]:x}; debug lines 277..301')
    print(f'Transport helper prototype offset=0x{helper["offset"]:x}; globals={helper_globals}')
    print('Upvalues: ' + repr(function['upvalues']))
    print('Constants: ' + repr(list(enumerate(constants))))
    for pc, word in enumerate(code, 1):
        opcode, a, b, c = word & 63, (word >> 6) & 255, word >> 23, (word >> 14) & 511
        extra = ''
        if opcode in (1, 5, 7):
            extra = repr(constants[word >> 14])
        elif opcode in (22, 31, 32):
            extra = 'target=' + str(pc + 1 + (word >> 14) - 131071)
        print(f'PC{pc:02d} line={function["lines"][pc - 1]} {LUA_OPS[opcode]} A={a} B={b} C={c} {extra}')
    print('Quest281 choice1 path verified statically: read name, return menu; no Lua executed.')


def request(npc, choice):
    if type(npc) is not int or not 0 <= npc <= 63:
        raise ValueError('NPC must be current-map index 0..63')
    if type(choice) is not int or not 1 <= choice <= 65535:
        raise ValueError('Choice must be a nonzero validated script selector')
    return struct.pack('<BHH', 0xa6, npc, choice)


def parse_dialog(body):
    """Wire parser with local total cap; count is wire u8, not an invented UI cap."""
    if not 4 <= len(body) <= 1000 or body[0] != 0xa7:
        raise ValueError('Invalid A7 size/opcode')
    npc, count = struct.unpack_from('<HB', body, 1)
    if npc > 63:
        raise ValueError('Invalid NPC index')
    pos, items = 4, []
    for _ in range(count):
        if pos + 2 > len(body):
            raise ValueError('Truncated selector')
        selector = struct.unpack_from('<H', body, pos)[0]
        pos += 2
        end = body.find(b'\0', pos)
        if end < 0:
            raise ValueError('Unterminated string')
        items.append({'id': selector, 'text': body[pos:end].decode('gb18030', errors='replace')})
        pos = end + 1
    if pos != len(body):
        raise ValueError('Unexpected tail')
    return {'npc': npc, 'count': count, 'items': items}


def synthetic_checks():
    assert request(63, 256).hex() == 'a63f000001'
    for args in [(64, 1), (True, 1), (0, 0), (0, 65536), (0, False)]:
        try:
            request(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(args)
    b = b'\xa7\x03\x00\x02\x00\x00' + '正文'.encode('gb18030') + b'\0\x00\x01' + '继续'.encode('gb18030') + b'\0'
    assert parse_dialog(b)['items'][1] == {'id': 256, 'text': '继续'}
    assert parse_dialog(b'\xa7\0\0\0')['items'] == []
    for bad in [b[:3], b[:-1], b + b'\0', b'\xa7\0\0\1\0', b'\xa7\x40\0\0']:
        try:
            parse_dialog(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad.hex())


def scripts(root, manifest):
    rows, ids = [], collections.defaultdict(list)
    for path in sorted(root.glob('*.lua')):
        data = path.read_bytes()
        kind = 'lua51-bytecode' if data.startswith(b'\x1bLua\x51') else 'source'
        rows.append({'file': path.name, 'sha256': hashlib.sha256(data).hexdigest(), 'kind': kind})
        # An index of literal names, NOT proof that each global is installed or reachable.
        for match in set(re.findall(rb'NPC_QUEST_(\d+)', data)):
            ids[int(match)].append(path.name)
    if not rows:
        raise ValueError('Script copy unavailable; supply --script-root from reviewed source')
    digest = hashlib.sha256(''.join(r['file'] + '\0' + r['sha256'] + '\n' for r in rows).encode()).hexdigest()
    if digest != SCRIPT_MANIFEST:
        raise ValueError('Script directory differs from T014 reference')
    print(json.dumps({'script_manifest_sha256': digest, 'files': len(rows),
                      'kinds': dict(collections.Counter(r['kind'] for r in rows)),
                      'literal_function_ids': len(ids), 'id_range': [min(ids), max(ids)],
                      'duplicate_literal_ids': len([v for v in ids.values() if len(v) > 1])}, ensure_ascii=False))
    if manifest:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    path = root / '任务quest_220.lua'
    source = path.read_bytes().decode('gb18030')
    candidate = source[:source.index('function NPC_QUEST_263')].strip()
    assert 'function NPC_QUEST_295' in candidate and 'return 1, 0,' in candidate
    print('Static candidate (not current deployment verification):\n' + candidate)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name, default in [('client', CLIENT), ('server', SERVER), ('client-asm', CLIENT_ASM), ('server-asm', SERVER_ASM)]:
        ap.add_argument('--' + name, type=Path, default=default)
    ap.add_argument('--script-root', type=Path, default=SCRIPT_ROOT)
    ap.add_argument('--scripts', action='store_true')
    ap.add_argument('--manifest', action='store_true')
    ap.add_argument('--quest281', action='store_true', help='Decode pinned quest281 bytecode without executing it')
    ap.add_argument('--excerpts', action='store_true')
    args = ap.parse_args()
    data = {}
    for name, expected in HASHES.items():
        data[name] = getattr(args, name).read_bytes()
        actual = hashlib.sha256(data[name]).hexdigest()
        if actual != expected:
            raise ValueError(name + ' differs from researched baseline')
        print(name + ' SHA256 ' + actual)
    for opcode, expected in [(0xa6, 0x080889f6), (0x9b, 0x0808896c)]:
        actual = struct.unpack('<I', virtual_read(data['server'], 0x0812cdd8 + 4 * (opcode - 0x3f), 4))[0]
        assert actual == expected, (opcode, hex(actual))
        print(f'Dispatch {opcode:02x} -> {actual:08x}')
    assert virtual_read(data['client'], 0x4609e5, 5).hex() == '68a6000000'
    # Local client type51 routes to A6; type52 fails the earlier type-2 <=49 bound.
    case = virtual_read(data['client'], 0x4868cc + 51 - 2, 1)[0]
    assert struct.unpack('<I', virtual_read(data['client'], 0x486898 + case * 4, 4))[0] == 0x486821
    for address, expected in [(0x812b0ff, b'NPC_QUEST_%d'), (0x812b2a6, b'.lua'), (0x812f5bd, b'script')]:
        assert virtual_read(data['server'], address, len(expected) + 1) == expected + b'\0'
    synthetic_checks()
    print('Synthetic request/response bounds passed; nothing sent.')
    if args.scripts or args.manifest:
        scripts(args.script_root, args.manifest)
    if args.quest281:
        quest281(args.script_root)
    if args.excerpts:
        ranges = [(0x4609b0, 0x460a62), (0x49271b, 0x492750), (0x40fed0, 0x4100ed),
                  (0x4860e2, 0x486190), (0x486821, 0x486879),
                  (0x4215bc, 0x4215e4), (0x42165d, 0x4216f8), (0x46e494, 0x46e4ad)]
        for line in data['client_asm'].decode().splitlines():
            if re.match(r'^[0-9a-f]{8} ', line) and any(lo <= int(line[:8], 16) < hi for lo, hi in ranges):
                print(line)
        names = ('HZC_Request_NPC_Quest(', 'XHERO::onQuest(', 'xGetTileDistance(',
                 'CQuest::doQuest(', 'MakeSystemMsg(', 'CScript::readScript(', 'HZC_Request_Npc_Contact(',
                 'LoadSNpcData(', 'X_ZONE::MakeMyNpc(', 'GetHeroName(', 'MakeNewNpcPacket(', 'MakeNormalNpcPacket(')
        for block in re.split(r'(?m)(?=^[0-9a-f]+ <)', data['server_asm'].decode()):
            if any(name in block.split('\n', 1)[0] for name in names):
                print(block)
    print('Static T014 checks passed; no real-server operation performed.')


if __name__ == '__main__':
    main()

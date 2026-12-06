#!/usr/bin/env python3
"""T213 bounded historic starter evidence. Default is offline archive-only.

--full-source additionally authenticates only the five fixed original files.
No game, Lua execution, configuration, image members, network or file writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'tests/fixtures/starter-source-evidence.json'
MAX_ARCHIVE_BYTES = 100_000
ARCHIVE_SHA = 'df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db'
SOURCES = {'client': {'path': '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe',
            'sha256': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
            'size': 1306624},
 'client_asm': {'path': '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt',
                'sha256': 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e',
                'size': 9761426},
 'quest534': {'path': '/private/tmp/lrmm-pets.a88Xku/script/quest534_新手村传送猪.lua',
              'sha256': '0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b',
              'size': 1975},
 'server': {'path': '/private/tmp/lrmm-growth.eTFN7n/ZoneServer',
            'sha256': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
            'size': 2302642},
 'server_asm': {'path': '/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm',
                'sha256': 'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea',
                'size': 11712355}}
ADDRESS_MAPPING = {'client': {'file_offset': 4096,
            'file_size': 1155072,
            'format': 'PE32',
            'va_start': 4198400},
 'server': {'file_offset': 0,
            'file_size': 1064852,
            'format': 'ELF32-LE-PT_LOAD',
            'va_start': 134512640}}
WINDOWS = (('client', 4211200, 4211254, '6da0608c85d040561799afd31d6b0cde4f312985d4294b0d54f6f0d81c536592'),
 ('client', 4275384, 4275398, '8aa8645a9d802ff0bf41f247eee03f064233e920335a4cb64943da3257411c87'),
 ('client', 4276144, 4276341, '6f7b91442eb76d972dbf111da9ff73c591041d7b57330a9122432ec9e0d52554'),
 ('client', 4279070, 4279075, '8c83a45268b301d510ffeceb966f4283ac59b1e2dea6cd86b055774793c8d1d7'),
 ('client', 4279100, 4279105, '2e0864d15459627d591e3bb1ce3fb5cb546debf0bfa4726aed19d3e44b438988'),
 ('client', 4280148, 4280152, '7d3f4334402df00aa1d783786bcba9cebe6c653418b7fe4ecca6ffa5b1c1a965'),
 ('client', 4280188, 4280192, '95afc322d1bbbc1f4007f9191527c9e2592fef46c17bbb83baa95cf2c4b1e883'),
 ('client', 4280499, 4280500, 'f67ab10ad4e4c53121b6a5fe4da9c10ddee905b978d3788d2723d7bfacbe28a9'),
 ('client', 4280520, 4280521, '5c62e091b8c0565f1bafad0dad5934276143ae2ccef7a5381e8ada5b1a8d26d2'),
 ('client', 4310423, 4310518, 'c8d6e95781388cbb9c7b92adb5e7f5451f09556ec0c8413e98b319e52db6062e'),
 ('client', 4313952, 4314306, '918c5dc0417eac862e642e546a7e906615e1598622bbd31892a9d421b277fcf2'),
 ('client', 4733403, 4733452, 'edcb7ec5ed58442ab542c3cd8ba5ad43611eeb65be1d63d3f5e6ffbdf82f68c0'),
 ('client', 4763863, 4763899, '9f63d4623f99ba650c262da04b01aff181e743e4b80c72bc37ea48d698a22713'),
 ('client', 4764771, 4765180, '08e08ffdbb0f032106fe366937801ea9a6456ba404d84250c180833f23043cb2'),
 ('client', 4769829, 4770100, '1b0176a315edb03926e4bc2bf57d6c82f81adcaaf659e2d58e456d6b847e379e'),
 ('client', 4770100, 4770307, '344780a4067ce66a300f1f487df7ccf29df682de507e354a387faf415a73ab42'),
 ('server', 134684704, 134684840, 'def893402647c0c68c17304cad9677a081e9a776998f59f0fe0c4465b5e3b06e'),
 ('server', 134687648, 134687847, '6c74cc0e4ab59950a0344aec2c932d2c62a2e5c718628c92a9dcb20059c23cce'),
 ('server', 134698416, 134698421, '5dd6571bbe3f2b9faf7225dc5e703110fb7201021b23acf60e5ad57dfd35f62c'),
 ('server', 134701921, 134701926, 'a3d110243b4c081ab8594f8a333ebb62ac0b53b9876641fe7ca5165d14ff7eb1'),
 ('server', 134702114, 134702119, 'ea1da3b9634045e71ab448ecdf5d1d01444c193291cb144afb1bc56da8206d3e'),
 ('server', 134703792, 134703797, '01892cc83ac2133dce6364c4c44b98b290f7a651658d5d936e4875fdae4b224d'),
 ('server', 134705200, 134705458, '863bba0ada7e25018669100379cf0d1f88c1fb165a32fc02d257399ed57a0e94'),
 ('server', 134709072, 134709328, 'a92433ef653148214ff2774b134f247644eec127ca6cf8f59354c9f05154682e'),
 ('server', 134777117, 134777122, '65b726c091410b435e54c923e298da64b1135656af4331d1c08967b24733683a'),
 ('server', 134777278, 134777283, '3575e67313e2382300b1c8f414a9895c40d80725b8672e06486c2ee893d4dcd6'),
 ('server', 134777639, 134777644, '5897c9e6d8a41cfefefba80c2d02fe3b74b01f9b7de2ee43a08da7751f61ebb1'),
 ('server', 134828560, 134828827, 'fbd1ca74cc78f457d3d50fb448cd94925d76487c58f7e0ddb3c44e1e9a0306ee'),
 ('server', 134828641, 134828663, '72cd01771081f6dc8ec6b09c9d288befe21ea8a0d8de51ffdb1cfc84e8e07a60'),
 ('server', 134830224, 134830314, 'dd27ba630f8069145487fcc6c2da665571948d5afa35c8801a0a42d3748f768a'),
 ('server', 134847840, 134848987, '4031919d9f639dff043e6dd6af43b52c86fbdd7a496dcd7b87d023aa930c62da'),
 ('server', 134848000, 134848026, '79f68284c61281d10f49a62598aaef162896323bcae85692c3ee69793942495d'),
 ('server', 134848992, 134849179, 'bf48160f4b01ae2e4e51b74f030f6a39269e9542e3b0b5fe97431a41467b80f9'),
 ('server', 134848992, 134849182, '98068150d4e9f0e13b5c2915fb5e5ef0b5641dbf0d55c2699d1602723719a592'),
 ('server', 134850832, 134850861, 'e6b24ee09003d447657ec7fc734e892451a08defd8967529a89a8fae3e6145a6'),
 ('server', 134857408, 134857545, 'cf7405422266040e1716db960d225a00d8480d8904c8820b6b19f2ca646b591e'),
 ('server', 134858416, 134858513, 'd0b478f51fb1ae18fbb801df04accaa1b65d51ed7a9b5b1417b34713b5717e48'),
 ('server', 134859272, 134859277, '32877f0f23bfc721ee7f30fcb6e89bc665f8c1873d5571521518fbc51593190a'),
 ('server', 134861072, 134861200, 'e36848621b4cfe33b7420ae1020e126cadb6cc6f2bf8cee8db76dd5dbcab9902'),
 ('server', 134861158, 134861163, '61a2253bc80313d1ff281fd6d152a76be93d40ff8149a7496a1a233e94341aa2'),
 ('server', 134871360, 134871674, 'dbbcad851da8fe3e74cb597852c3c6057d4fbbe4707ad1b01e981bdf0b87ed1d'),
 ('server', 134889456, 134889958, '0ad825298e1c43f77192d3981de434d31938377f0c2b48d2df5c0cbd41d7ae21'),
 ('server', 134895392, 134895498, '3c0c48a03658a33f2c712c4638b396bd6f964833eabb07cbe6ea8dee2548d3ba'),
 ('server', 134898992, 134900022, 'e193a69105bc6dbe3d89605f414dce6802163097620ebcc60568373ee6b8f58b'),
 ('server', 134912320, 134913712, '87c08865f3f96952920865c725c20045482e44a8b2f28a772bc289c37386768a'),
 ('server', 134954096, 134954304, '204e34f5e62140c0ab86db6b5e60caf0a9599c0a42cf1eebd0057640c56aa854'),
 ('server', 134954332, 134954426, '2b83c427fd0cce849362de98db63fa05333e57baeb3c0b09e7a38d4a3ff5d60d'),
 ('server', 134969136, 134970128, '9cff1f7f0e7c02f339ac8fa4da3cbfed6e789ef9570eb50d37b9375a31040bf5'),
 ('server', 134969240, 134969297, '7f1fe2de2b8b470f7caa2ff2ea24dc837ec614cd1779aff07efbcb840ff22980'),
 ('server', 135041552, 135041980, '3ec1d546a30ceb8f646202f9e681a47c885c49c3a01cdaf83e0ebff3834c629b'),
 ('server', 135042528, 135042776, '5c9c989bbb3d024e17ed86e83ef39488997dc0581db83250b5531204e653f58c'),
 ('server', 135060336, 135060416, '52afe83dde28441c587a759e923851007eb897738cb8ceb1155b7e81145bd3af'),
 ('server', 135133360, 135133520, 'b86cc0198420c6f6155edaddf4b68ef42036459937e721b8a7936d8366f341cd'),
 ('server', 135133520, 135133875, 'ecb1f7e96176226b64b97eb69d0f1fe27c73e68c479e7473bfad498fa9c79b15'),
 ('server', 135139659, 135139741, '8f529b56b8f53392e92e5355f4cb8b5054a6d4351d86276c354e657609354e5f'),
 ('server', 135428996, 135429000, 'd99e58435243d9fef9c88273b8d553b4fba4d0baf8009d29eae74fa99e0d9f57'),
 ('server', 135450384, 135450388, 'bc1b83e2d1157ecc798128f3ddb889dcb5e99807b010da5519653689fba86b85'),
 ('server', 135450456, 135450460, '8911f4734fa6f9429f6c0162ba3053b7c6de1995fd1109a75887635a3949bc74'),
 ('server', 135450616, 135450620, '635f6d19c8453870a2ce9e6b48c8dd187761594662a0bd9bbfd8998132052ca2'))
CALLS = (('client', 4279070, 4276144),
 ('client', 4279100, 4211200),
 ('server', 134687814, 134684704),
 ('server', 134698416, 134859232),
 ('server', 134701921, 134895392),
 ('server', 134702114, 134850832),
 ('server', 134703792, 134861072),
 ('server', 134705366, 134969136),
 ('server', 134709313, 134898992),
 ('server', 134777117, 135135600),
 ('server', 134777278, 135133520),
 ('server', 134777639, 135133360),
 ('server', 134849169, 134847840),
 ('server', 134859272, 134687648),
 ('server', 134861158, 135086176),
 ('server', 134889803, 134871360),
 ('server', 134899189, 134889456),
 ('server', 134899447, 134871360),
 ('server', 134899679, 134871360),
 ('server', 134969292, 134848992),
 ('server', 134969514, 134830224),
 ('server', 134969543, 135153600),
 ('server', 135042723, 134858416),
 ('server', 135042735, 134857408))
EXPECTED_CALLS = [('EndQuest', [161]),
 ('EndQuest', [162]),
 ('EndQuest', [163]),
 ('AddItemCount', [8423, -999]),
 ('AddItemCount', [8326, 1]),
 ('AddItemCount', [8593, 99]),
 ('AddItemCount', [8115, 10]),
 ('AddHench', [208, 1]),
 ('AddHench', [208, 1]),
 ('AddHench', [208, 1]),
 ('AddHench', [341, 1]),
 ('AddHench', [327, 1]),
 ('AddHench', [278, 1]),
 ('AddItemCount', [5904, 1]),
 ('AddItemCount', [5905, 1]),
 ('AddItemCount', [5906, 1]),
 ('AddItemCount', [5907, 1]),
 ('AddItemCount', [5908, 1]),
 ('AddItemCount', [5908, 1]),
 ('AddItemCount', [5909, 1]),
 ('AddItemCount', [5909, 1]),
 ('AddItemCount', [5910, 1]),
 ('SetNickname', [1]),
 ('MoveZone', [57, 254]),
 ('SetReviveZone', [57])]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class LuaReader:
    """Bounded Lua 5.1 structural reader; never evaluates bytecode."""

    def __init__(self, data):
        require(len(data) == 1975 and data[:12].hex() == '1b4c75615100010404040800',
                'Lua size/ABI differs')
        self.data, self.pos = data, 12

    def number(self, fmt):
        size = struct.calcsize('<' + fmt)
        require(self.pos + size <= len(self.data), 'Truncated Lua field')
        value = struct.unpack_from('<' + fmt, self.data, self.pos)[0]
        self.pos += size
        return value

    def count(self):
        count = self.number('I')
        require(count <= len(self.data) - self.pos, 'Lua count exceeds remaining bytes')
        return count

    def string(self):
        size = self.count()
        if not size:
            return None
        raw = self.data[self.pos:self.pos + size]
        self.pos += size
        require(raw[-1:] == b'\0', 'Lua string lacks terminator')
        return raw[:-1].decode('gb18030', errors='strict')

    def prototype(self, depth=0):
        require(depth <= 1, 'Unexpected nested Lua prototype')
        offset = self.pos
        self.string()
        first, last = self.number('I'), self.number('I')
        attrs = [self.number('B') for _ in range(4)]
        count = self.count()
        code_offset = self.pos
        code = [self.number('I') for _ in range(count)]
        constants = []
        for _ in range(self.count()):
            tag = self.number('B')
            require(tag in (0, 1, 3, 4), 'Unknown Lua constant')
            constants.append(None if tag == 0 else bool(self.number('B')) if tag == 1
                             else self.number('d') if tag == 3 else self.string())
        children = [self.prototype(depth + 1) for _ in range(self.count())]
        lines = [self.number('I') for _ in range(self.count())]
        for _ in range(self.count()):
            self.string(), self.number('I'), self.number('I')
        for _ in range(self.count()):
            self.string()
        return dict(offset=offset, code_offset=code_offset, first=first, last=last,
                    attrs=attrs, code=code, constants=constants, children=children, lines=lines)


def instruction(word):
    return word & 63, (word >> 6) & 255, word >> 23, (word >> 14) & 511


def verify_lua(script):
    reader = LuaReader(script)
    top = reader.prototype()
    require(reader.pos == len(script) and top['constants'] == ['NPC_QUEST_383'] and
            len(top['children']) == 1, 'Lua binding/prototype differs')
    # CLOSURE R0 child0; SETGLOBAL R0 K0; RETURN R0 no values.
    require([instruction(w) for w in top['code']] == [(36, 0, 0, 0), (7, 0, 0, 0),
                                                      (30, 0, 1, 0)], 'Lua binding code differs')
    function = top['children'][0]
    code, constants = function['code'], function['constants']
    require((function['offset'], function['first'], function['last'], len(code)) ==
            (137, 1, 35, 142), 'Lua function boundary differs')
    require(function['attrs'][1] == 2 and len(function['lines']) == 142,
            'Lua parameter/debug structure differs')

    def constant(pc, op, register, value):
        word = code[pc - 1]
        require(instruction(word)[:2] == (op, register) and word >> 14 < len(constants)
                and constants[word >> 14] == value, f'Lua PC{pc} constant differs')

    def jump(pc, target):
        word = code[pc - 1]
        require(word & 63 == 22 and pc + 1 + (word >> 14) - 131071 == target,
                f'Lua PC{pc} branch differs')

    constant(1, 5, 2, 'GetHeroName')
    require(instruction(code[1]) == (0, 3, 0, 0) and instruction(code[2]) == (28, 2, 2, 2),
            'Lua name call differs')
    constant(4, 7, 2, 'name')
    constant(5, 7, 1, 'req')
    for pc, choice, destination in ((6, 1, 16), (16, 2, 140)):
        constant(pc, 5, 2, 'req')
        op, a, b, c = instruction(code[pc])
        require((op, a, b) == (23, 0, 2) and c >= 256 and c - 256 < len(constants)
                and constants[c - 256] == choice, 'Lua choice guard differs')
        jump(pc + 2, destination)
    constant(9, 1, 2, 2)
    constant(10, 1, 3, 0)
    constant(12, 1, 5, 2)
    require(instruction(code[13]) == (30, 2, 6, 0), 'Lua choice1 menu return differs')
    jump(15, 142)
    jump(139, 142)
    constant(140, 1, 2, 0)
    require(instruction(code[140]) == (30, 2, 2, 0) and
            instruction(code[141]) == (30, 0, 1, 0), 'Lua terminal return differs')
    registers, calls = {0: 'cnum'}, []
    for pc in range(19, 139):
        word = code[pc - 1]
        op, a, b, c = instruction(word)
        require(op in (0, 1, 5, 28), 'Unexpected Lua reward control flow')
        if op in (1, 5):
            require(word >> 14 < len(constants), 'Lua constant index out of range')
            registers[a] = constants[word >> 14]
        elif op == 0:
            require(b in registers, 'Uninitialized Lua register')
            registers[a] = registers[b]
        else:
            require(c == 1 and b in (3, 4) and registers.get(a + 1) == 'cnum',
                    'Lua reward actor/return convention differs')
            require(all(r in registers for r in range(a, a + b)), 'Missing Lua arguments')
            calls.append((registers[a], [registers[r] for r in range(a + 2, a + b)]))
    require(calls == EXPECTED_CALLS and len(calls) == 25, 'Lua reward order/arguments differ')
    return calls


def window_reader(windows):
    def read(source, address, size):
        require(type(size) is int and size > 0, 'Invalid bounded read')
        matches = [data[address - start:address - start + size]
                   for (name, start, end), data in windows.items()
                   if name == source and start <= address and address + size <= end]
        require(bool(matches), 'Address outside bounded archive')
        require(all(data == matches[0] for data in matches), 'Overlapping windows disagree')
        return matches[0]
    return read


def verify_machine_semantics(read):
    for source, address, target in CALLS:
        raw = read(source, address, 5)
        require(raw[0] == 0xe8 and address + 5 + struct.unpack('<i', raw[1:])[0] == target,
                'Direct call target differs')
    for opcode, stub in ((0x8f, 0x414b19), (0xa4, 0x414b37)):
        index = read('client', 0x415024 + opcode, 1)[0]
        target, = struct.unpack('<I', read('client', 0x414e3c + index * 4, 4))
        require(target == stub, 'Client dispatch differs')
    for opcode, stub in ((0x8d, 0x8088910), (0x9f, 0x80889b1), (0xc7, 0x8088b1a)):
        target, = struct.unpack('<I', read('server', 0x812cdd8 + 4 * (opcode - 0x3f), 4))
        require(target == stub, 'Server dispatch differs')
    # Reviewed x86 instructions: -1/allow-insufficient arguments; variant write,
    # record30 copy; state1 summon rejection; revive state/HP/MP writes and A4.
    for source, address, encoded in (
        ('server', 0x8078003, 'c7442410ffffffffc744240c01000000'),
        ('server', 0x8099e13, '88472a'),
        ('server', 0x8095268, '0fb6462a88431e'),
        ('server', 0x80b3ca5, '80bb3e120000017434'),
        ('server', 0x809c2d7, '0fb7908a120000c6803e12000000668990861200000fb7908c12000066899088120000'),
        ('server', 0x809c306, 'c7442404a4000000'),
        ('client', 0x4839ff, '80bec8748900010f84'),
        ('client', 0x48b0ee, '80bac8748900010f84'),
        ('client', 0x404212, '668b8838758900668b903a758900c680c87489000066898834758900'),
    ):
        expected = bytes.fromhex(encoded)
        require(read(source, address, len(expected)) == expected, 'Machine semantic anchor differs')
    require(struct.unpack('<f', read('server', 0x8127b84, 4))[0] == 0.5,
            'Tax rounding constant differs')
    return {'direct_calls': len(CALLS), 'dispatches': 5, 'machine_semantic_anchors': 10}


def verify_contents(archive):
    """Independent fixed window pins and semantics; also used by corruption tests."""
    require(set(archive) == {'schema', 'baseline_commit', 'scope', 'sources',
                            'address_mapping', 'windows', 'quest534'}, 'Archive keys differ')
    require(archive['schema'] == 'lrmm-starter-source-evidence-v1' and
            archive['baseline_commit'] == 'bec7249', 'Archive provenance differs')
    require(archive['sources'] == SOURCES and archive['address_mapping'] == ADDRESS_MAPPING,
            'Source pins or mapping differs')
    rows = archive['windows']
    require(len(rows) == len(WINDOWS), 'Archive window inventory differs')
    windows = {}
    for row, (source, start, end, digest) in zip(rows, WINDOWS):
        require(set(row) == {'source', 'va', 'end_exclusive', 'file_offset', 'sha256', 'origin', 'hex'},
                'Window keys differ')
        require((row['source'], row['va'], row['end_exclusive'], row['sha256']) ==
                (source, start, end, digest), 'Fixed window manifest differs')
        raw = bytes.fromhex(row['hex'])
        require(len(raw) == end - start and sha(raw) == digest, 'Window checksum differs')
        mapping = ADDRESS_MAPPING[source]
        require(mapping['va_start'] <= start < end <= mapping['va_start'] + mapping['file_size']
                and row['file_offset'] == mapping['file_offset'] + start - mapping['va_start'],
                'Window address mapping differs')
        windows[(source, start, end)] = raw
    lua = archive['quest534']
    require(set(lua) == {'size', 'sha256', 'hex'} and lua['size'] == 1975 and
            lua['sha256'] == SOURCES['quest534']['sha256'], 'Lua manifest differs')
    script = bytes.fromhex(lua['hex'])
    require(len(script) == 1975 and sha(script) == SOURCES['quest534']['sha256'], 'Lua checksum differs')
    require(sum(len(w) for w in windows.values()) + len(script) < MAX_ARCHIVE_BYTES,
            'Decoded evidence budget exceeded')
    result = verify_machine_semantics(window_reader(windows))
    result.update(windows=len(windows), window_bytes=sum(len(w) for w in windows.values()),
                  lua_bytes=len(script), lua_choice2_calls=len(verify_lua(script)))
    return result


def load_archive(path=ARCHIVE):
    with Path(path).open('rb') as handle:
        raw = handle.read(MAX_ARCHIVE_BYTES + 1)
    require(len(raw) < MAX_ARCHIVE_BYTES, 'Archive exceeds byte budget')
    require(sha(raw) == ARCHIVE_SHA, 'Archive SHA differs')
    archive = json.loads(raw)
    return archive, verify_contents(archive)


def full_source_check(archive):
    """Optional exact-path authentication; no search or fallback to other sources."""
    for name, pin in SOURCES.items():
        data = Path(pin['path']).read_bytes()
        require(len(data) == pin['size'] and sha(data) == pin['sha256'],
                'Original full source differs: ' + name)
        if name in ADDRESS_MAPPING:
            # Independently rederive the VA->file relation from authenticated headers.
            if name == 'server':
                require(data[:6] == b'\x7fELF\x01\x01', 'ELF format differs')
                offset = struct.unpack_from('<I', data, 28)[0]
                stride, count = struct.unpack_from('<HH', data, 42)
                maps = []
                for n in range(count):
                    kind, raw, va, _, size = struct.unpack_from('<5I', data, offset + stride * n)
                    if kind == 1:
                        maps.append((va, raw, size))
            else:
                require(data[:2] == b'MZ', 'PE format differs')
                pe = struct.unpack_from('<I', data, 0x3c)[0]
                require(data[pe:pe + 4] == b'PE\0\0', 'PE signature differs')
                count = struct.unpack_from('<H', data, pe + 6)[0]
                optional = struct.unpack_from('<H', data, pe + 20)[0]
                base = struct.unpack_from('<I', data, pe + 52)[0]
                maps = []
                for n in range(count):
                    _, rva, size, raw = struct.unpack_from('<4I', data, pe + 24 + optional + n * 40 + 8)
                    maps.append((base + rva, raw, size))
            expected = ADDRESS_MAPPING[name]
            require((expected['va_start'], expected['file_offset'], expected['file_size']) in maps,
                    'Original address mapping differs')
            for row in archive['windows']:
                if row['source'] == name:
                    start = row['file_offset']
                    require(data[start:start + row['end_exclusive'] - row['va']] == bytes.fromhex(row['hex']),
                            'Original source window differs')
        elif name == 'quest534':
            require(data == bytes.fromhex(archive['quest534']['hex']), 'Original Lua bytes differ')
    return len(SOURCES)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--full-source', action='store_true',
                        help='Additionally read/authenticate the five fixed original paths')
    args = parser.parse_args(argv)
    archive, report = load_archive()
    checked = full_source_check(archive) if args.full_source else 0
    report.update(status='PASS', mode='full-source' if args.full_source else 'archive-only',
                  archive_sha256=ARCHIVE_SHA, original_sources_reauthenticated=checked,
                  live_or_deployment_or_persistence_verified=False,
                  scope='Fixed historical byte evidence; archive-only does not reauthenticate original files')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""T201 fixed-source static verification; no Lua/game/SQL/network or file writes."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from research_inventory import SERVER, SERVER_ASM, HASHES, virtual_read
from research_npc_dialog import Lua51Reader

SCRIPT = Path('/private/tmp/lrmm-pets.a88Xku/script/quest534_新手村传送猪.lua')
SCRIPT_SHA = '0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b'
# End-exclusive ELF virtual ranges, pinned independently of the disassembly text.
RANGES = [
    (0x8077f50, 0x8078050, 'a92433ef653148214ff2774b134f247644eec127ca6cf8f59354c9f05154682e'),
    (0x80a6530, 0x80a6936, 'e193a69105bc6dbe3d89605f414dce6802163097620ebcc60568373ee6b8f58b'),
    (0x80a3ff0, 0x80a41e6, '0ad825298e1c43f77192d3981de434d31938377f0c2b48d2df5c0cbd41d7ae21'),
    (0x8077030, 0x8077132, '863bba0ada7e25018669100379cf0d1f88c1fb165a32fc02d257399ed57a0e94'),
    (0x80b7730, 0x80b7b10, '9cff1f7f0e7c02f339ac8fa4da3cbfed6e789ef9570eb50d37b9375a31040bf5'),
    (0x809a1e0, 0x809a29b, 'bf48160f4b01ae2e4e51b74f030f6a39269e9542e3b0b5fe97431a41467b80f9'),
    (0x8099d60, 0x809a1db, '4031919d9f639dff043e6dd6af43b52c86fbdd7a496dcd7b87d023aa930c62da'),
    (0x8095890, 0x80958ea, 'dd27ba630f8069145487fcc6c2da665571948d5afa35c8801a0a42d3748f768a'),
    (0x809f940, 0x809fa7a, 'dbbcad851da8fe3e74cb597852c3c6057d4fbbe4707ad1b01e981bdf0b87ed1d'),
    (0x8072ba0, 0x8072c67, '6c74cc0e4ab59950a0344aec2c932d2c62a2e5c718628c92a9dcb20059c23cce'),
    (0x8072020, 0x80720a8, 'def893402647c0c68c17304cad9677a081e9a776998f59f0fe0c4465b5e3b06e'),
    (0x80a5720, 0x80a578a, '3c0c48a03658a33f2c712c4638b396bd6f964833eabb07cbe6ea8dee2548d3ba'),
    (0x809a910, 0x809a92d, 'e6b24ee09003d447657ec7fc734e892451a08defd8967529a89a8fae3e6145a6'),
    (0x8095210, 0x809531b, 'fbd1ca74cc78f457d3d50fb448cd94925d76487c58f7e0ddb3c44e1e9a0306ee'),
]
CALLS = [
    (0x8078041, 0x80a6530), (0x80a65f5, 0x80a3ff0),
    (0x80a66f7, 0x809f940), (0x80a67df, 0x809f940),
    (0x80a414b, 0x809f940), (0x80770d6, 0x80b7730),
    (0x80b77cc, 0x809a1e0), (0x809a291, 0x8099d60),
    (0x80b78aa, 0x8095890), (0x80b78c7, 0x80e47c0),
    (0x80755b0, 0x809c9e0), (0x809ca08, 0x8072ba0),
    (0x8072c46, 0x8072020), (0x8076361, 0x80a5720),
    (0x8076422, 0x809a910),
]
EXPECTED = (
    [('EndQuest', [n]) for n in (161, 162, 163)] +
    [('AddItemCount', [i, n]) for i, n in ((8423, -999), (8326, 1), (8593, 99), (8115, 10))] +
    [('AddHench', [i, 1]) for i in (208, 208, 208, 341, 327, 278)] +
    [('AddItemCount', [i, 1]) for i in (5904, 5905, 5906, 5907, 5908, 5908, 5909, 5909, 5910)] +
    [('SetNickname', [1]), ('MoveZone', [57, 254]), ('SetReviveZone', [57])]
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, digest):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, 'Fixed source changed: ' + str(path))
    return data


def main():
    server = pinned(SERVER, HASHES['server'])
    pinned(SERVER_ASM, HASHES['server_asm'])
    script = pinned(SCRIPT, SCRIPT_SHA)
    spans = []
    for lo, hi, expected in RANGES:
        actual = hashlib.sha256(virtual_read(server, lo, hi - lo)).hexdigest()
        require(actual == expected, 'ELF range mismatch')
        spans.append({'start': hex(lo), 'end_exclusive': hex(hi), 'sha256': actual})
    calls = []
    for address, target in CALLS:
        raw = virtual_read(server, address, 5)
        require(raw[0] == 0xe8 and address + 5 + struct.unpack('<i', raw[1:])[0] == target,
                'ELF direct call mismatch')
        calls.append({'address': hex(address), 'target': hex(target), 'hex': raw.hex()})
    reader = Lua51Reader(script)
    top = reader.prototype()
    require(reader.pos == len(script) and top['constants'] == ['NPC_QUEST_383'] and
            len(top['children']) == 1 and [w & 63 for w in top['code']] == [36, 7, 30],
            'Lua top-level binding differs')
    function = top['children'][0]
    require(function['offset'] == 137 and len(function['code']) == 142, 'Lua prototype differs')
    registers = {0: 'cnum'}
    observed, rows = [], []
    # The reviewed choice2 straight-line body. This decodes constants/moves/calls only;
    # it never evaluates Lua, invokes a binding, or models the server as a live result.
    for pc in range(19, 139):
        word = function['code'][pc - 1]
        op, a, b, c = word & 63, (word >> 6) & 255, word >> 23, (word >> 14) & 511
        require(op in (0, 1, 5, 28), 'Unexpected control flow in reviewed Lua body')
        if op in (1, 5):
            registers[a] = function['constants'][word >> 14]
        elif op == 0:
            registers[a] = registers[b]
        else:
            require(c == 1 and registers[a + 1] == 'cnum', 'Call result or actor convention differs')
            args = [registers[x] for x in range(a + 2, a + b)]
            observed.append((registers[a], args))
            rows.append({'pc': pc, 'binding': registers[a], 'args_after_cnum': args, 'C': c})
    require(observed == EXPECTED, 'Lua reward call sequence differs')
    print(json.dumps({'scope': 'static source verification only; no live or persistence claim',
        'sources': {'ZoneServer': HASHES['server'], 'ZoneServer.asm': HASHES['server_asm'],
                    'quest534': SCRIPT_SHA},
        'elf_ranges': spans, 'direct_calls': calls, 'choice2_calls': rows,
        'result': 'PASS'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

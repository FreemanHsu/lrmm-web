#!/usr/bin/env python3
"""T199 fixed offline map130 evidence; no SQL/network/Lua execution or writes."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from research_basic_shop import lp_fields, static_member as npc_member
from research_hp_item import RawExt, crypt, TABLE
from research_inventory import HASHES, SERVER, SERVER_ASM, virtual_read
from research_npc_dialog import Lua51Reader, LUA_OPS
from research_return_shop_route import GATE_SHA, map_info, static_member as gate_member

ROOT = Path(__file__).resolve().parents[1]
CLIENT_DATA = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data')
SCRIPT = Path('/private/tmp/lrmm-pets.a88Xku/script/quest534_新手村传送猪.lua')
PINS = {
    's_npc.frm': 'c37b5f7bcc5cd92c2b3e348abfead395baaa48f70489c81184d843e4c3d4bc46',
    's_npc.MYD': '8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed',
    'script': '0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b',
    '130': '3bb94fc3b4762ecd5024292709b76bbb6b938a96d3054b7449d3d6d2de4330e8',
    '057': '8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076',
    'N0383': 'abde6e37c8ec50328b3ef4c765337ac2730650a5787e14a3748cf3e36f9dc33a',
}
NPC_ROW = '033338330fe696b0e6898be4bca0e98081e78caa0235310331333003313334033135310130013001300130'


def pinned(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Source differs from T199 fixed evidence')
    return data


def main():
    fs = RawExt(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
    try:
        gates = {n: gate_member(fs, n) for n in GATE_SHA}
        npcs = {n: pinned(npc_member(fs, n), PINS[n]) for n in ('s_npc.frm', 's_npc.MYD')}
    finally:
        fs.f.close()
    gate = gates['s_gate.MYD']
    assert len(gate) == 1260 and all(gate[i] == 255 for i in range(0, len(gate), 9))
    rows = [(i, *struct.unpack_from('<4H', gate, i + 1)) for i in range(0, len(gate), 9)]
    touching = [r for r in rows if r[1] == 130 or r[3] == 130]
    assert touching == []
    payload = bytes.fromhex(NPC_ROW)
    assert npcs['s_npc.MYD'][12701:12744] == payload
    fields = lp_fields(payload, 10)
    assert fields == ['383', '新手传送猪', '51', '130', '134', '151', '0', '0', '0', '0']
    maps = {}
    for number in ('130', '057'):
        info = map_info(CLIENT_DATA / 'map' / (number + '.xmp'))
        assert info['sha256'] == PINS[number]
        maps[number] = {'sha256': info['sha256'], 'arrival_layer254': [r for r in info['arrival_layers']
                        if r['id_xmin_xmax_ymin_ymax'][0] == 254]}
        if number == '130':
            maps[number]['attributes'] = info['attributes']
    sct = pinned((CLIENT_DATA / 'script/N0383.sct').read_bytes(), PINS['N0383'])
    plain = crypt(sct, 123, TABLE[500]).decode('gb18030')
    assert plain == '383\t莫纳斯\t28\t5\t0\t51\t0\r\n'
    reader = Lua51Reader(pinned(SCRIPT.read_bytes(), PINS['script']))
    top = reader.prototype()
    assert reader.pos == len(reader.data)
    assert top['constants'] == ['NPC_QUEST_383'] and len(top['children']) == 1
    assert [w & 63 for w in top['code']] == [36, 7, 30]
    function = top['children'][0]
    assert (function['offset'], function['first'], function['last'], len(function['code'])) == (137, 1, 35, 142)
    # Preserve direct instruction evidence; omit menu prose, which is not route authority.
    instructions = []
    for pc, word in enumerate(function['code'], 1):
        op = word & 63
        row = {'pc': pc, 'line': function['lines'][pc - 1], 'op': LUA_OPS[op],
               'A': (word >> 6) & 255, 'B': word >> 23, 'C': (word >> 14) & 511}
        if op in (1, 5, 7):
            value = function['constants'][word >> 14]
            row['constant'] = '[menu text]' if isinstance(value, str) and len(value) > 40 else value
        if op in (22, 31, 32):
            row['target'] = pc + 1 + (word >> 14) - 131071
        instructions.append(row)
    server = pinned(SERVER.read_bytes(), HASHES['server'])
    pinned(SERVER_ASM.read_bytes(), HASHES['server_asm'])
    calls = []
    for address, target in ((0x8076ab0, 0x809d110), (0x809d166, 0x80d4060),
                            (0x8076422, 0x809a910), (0x80770d6, 0x80b7730),
                            (0x8078041, 0x80a6530)):
        code = virtual_read(server, address, 5)
        assert code[0] == 0xe8 and address + 5 + struct.unpack('<i', code[1:])[0] == target
        calls.append({'address': hex(address), 'target': hex(target), 'hex': code.hex()})
    print(json.dumps({'scope': 'fixed offline source evidence only; no live or transaction claim',
        'source_sha256': PINS, 'gate_sha256': GATE_SHA, 'server_sha256': HASHES['server'],
        'server_asm_sha256': HASHES['server_asm'], 'gate_rows': len(rows), 'gate_rows_touching_130': touching,
        'npc_payload_offset': 12701, 'npc_payload_hex': NPC_ROW, 'npc_fields': fields,
        'npc_scope': 'one pinned payload; not a complete MyISAM active-row inventory',
        'client_npc_sct': plain, 'maps': maps, 'script_prototype_offset': 137,
        'script_instructions': instructions, 'server_call_anchors': calls}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

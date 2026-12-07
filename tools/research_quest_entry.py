#!/usr/bin/env python3
"""T558 bounded q1 extraction; no network, SQL, Lua execution, cache or game I/O.

Writes only JSON to stdout. Fixed original-image business members only; database
rows are pinned payload excerpts, not a generic MyISAM active-row inventory.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
from research_hp_item import RawExt, crypt, TABLE
from research_return_shop_route import map_info

ROOT = Path(__file__).resolve().parents[1]
DATA = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data')
IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
SCRIPT = 'root/mm2/server/zs1/script/任务quest_210.lua'
PINS = {
    SCRIPT: 'cc5d7892074664bcfe834dc081a84894959e83a3522a9dd5da724a47167ff9b6',
    's_npc.frm': 'c37b5f7bcc5cd92c2b3e348abfead395baaa48f70489c81184d843e4c3d4bc46',
    's_npc.MYD': '8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed',
    's_item.frm': '33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b',
    's_item.MYD': '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
    's_mobitem.frm': '4a145daadc2b1a1a4e28ea48100a07bbea4ce4a6ac8874930c1d7db672666e1b',
    's_mobitem.MYD': '729b343c43e70e4860b6980dd5f78db095eb54b74c07d6dff850f8266cdef601',
    's_mob.frm': '82b7d9c5f14d851803d69edb9e6b2bc5e4a0cab1451344929146fe1cdeb8809f',
    's_mob.MYD': 'ad698a37ce0339d7a8b9fd0d493803702d91f958c3ca5881f7e90362c34d4e33',
    's_gate.frm': '46c8b52321614576ab6d4ff109e5018ce15c77040dbe87f5ddeafe21568980dc',
    's_gate.MYD': 'd8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a',
}
CLIENT_PINS = {
    'script/N0210.sct': '9b5fc1c5a4bc189dbd9b8a3d4bfd97e9e2f29365796239d28801cb8a4650abb3',
    'script/QuestLog.sct': 'bd5724f179ea7d1247cde5424641b9a05ea41b219bed14d2f34833fab9378b53',
    'map/003.xmp': '4ecae0ae58ca452b4b479b14e8257105f7714c0fd858c5c1a0f99d39b48603ef',
    'map/057.xmp': '8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076',
}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def pinned(b, expected):
    if digest(b) != expected:
        raise ValueError('Fixed original source changed')
    return b


def member(fs, name):
    if name not in PINS:
        raise ValueError('Member not whitelisted')
    path = name if name == SCRIPT else 'var/lib/mysql/S_Data/' + name
    parent = 2
    for part in path.split('/'):
        data, at = fs.content(parent), 0
        while at < len(data):
            child, length, count, _ = struct.unpack_from('<IHBB', data, at)
            if length < 8 or at + length > len(data):
                raise ValueError('Bad directory')
            if child and data[at + 8:at + 8 + count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    return pinned(fs.content(parent), PINS[name])


def row(data, start, count, expected_id):
    at, values = start, []
    for _ in range(count):
        size = data[at]
        at += 1
        if not 1 <= size <= 100:
            raise ValueError('Bad pinned field length')
        raw = data[at:at + size]
        try:
            value = raw.decode('utf8')
        except UnicodeError:
            value = raw.decode('gb18030')
        values.append(value)
        at += size
    assert values[0] == str(expected_id)
    raw = data[start:at]
    return dict(offset=start, end_exclusive=at, hex=raw.hex(), sha256=digest(raw), fields=values)


def sample(name, choice, items):
    # Synthetic current-map index 3. Resource210 MUST NOT be encoded as NPC index.
    body = b'\xa7\x03\x00' + bytes([len(items)])
    for selector, text in items:
        body += struct.pack('<H', selector) + text.encode('gb18030') + b'\0'
    return dict(name=name, synthetic=True, npc_index=3,
                request_hex=struct.pack('<BHH', 0xa6, 3, choice).hex(),
                response_hex=body.hex(), items=[dict(id=i, text=t) for i, t in items])


def main():
    fs = RawExt(IMAGE)
    try:
        sources = {n: member(fs, n) for n in PINS}
    finally:
        fs.f.close()
    client = {n: pinned((DATA / n).read_bytes(), h) for n, h in CLIENT_PINS.items()}
    lua = sources[SCRIPT].decode('gb18030')
    lines = lua.splitlines()
    uncommented = '\n'.join(line.split('--', 1)[0] for line in lines)
    assert 'StartQuest(cnum, 1)' in uncommented and 'EndQuest(cnum, 1)' in uncommented
    assert all(f'GetItemCount(cnum,{i},0)' in uncommented.replace(' ', '') for i in (354, 355, 356))
    assert not any(name in uncommented for name in ('AddMoney', 'AddItemCount', 'GetHeroLv', 'GetHench', 'AddHench'))
    assert len(re.findall(r'function\s+NPC_QUEST_210\(', lua)) == 1
    # Preserve exact numbered source, including the commented-out reward.
    script = dict(member=SCRIPT, sha256=digest(sources[SCRIPT]), bytes=len(sources[SCRIPT]),
                  raw_hex=sources[SCRIPT].hex(), lines=[dict(line=i, text=s) for i, s in enumerate(lines, 1)])
    tables = {}
    for name, count, specs in (
        ('s_npc', 10, [(5034, 210)]),
        ('s_item', 50, [(45114, 354), (45238, 355), (45362, 356)]),
        ('s_mobitem', 33, [(1157, 14), (1329, 16), (1505, 18)]),
        ('s_mob', 61, [(2616, 18), (2764, 20), (3051, 22)]),
    ):
        frm = sources[name + '.frm']
        # Final schema string list is contiguous (earlier binary fields can look like ASCII).
        symbols = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', frm)
        index = max(i for i, s in enumerate(symbols) if s == b'idx')
        columns = [s.decode() for s in symbols[index:index + count]]
        assert len(columns) == count
        rows = [row(sources[name + '.MYD'], off, count, identity) for off, identity in specs]
        tables[name] = dict(columns=columns, rows=rows)
    assert tables['s_npc']['rows'][0]['fields'][2:6] == ['52', '57', '163', '89']
    for r, target in zip(tables['s_mobitem']['rows'], (354, 355, 356)):
        assert str(target) in r['fields'][3:13]
    for r, drop in zip(tables['s_mob']['rows'], (14, 16, 18)):
        assert r['fields'][1] == '3' and r['fields'][18] == str(drop)
    gates = []
    for at, expected in ((432, (57, 101, 3, 103)), (45, (3, 103, 57, 101))):
        b = sources['s_gate.MYD'][at:at + 9]
        assert b[0] == 255 and struct.unpack_from('<4H', b, 1) == expected
        gates.append(dict(offset=at, hex=b.hex(), fields=list(expected)))
    maps = {n: map_info(DATA / 'map' / (n + '.xmp')) for n in ('057', '003')}
    # Only existence/identity of 003's required tile/object sources, never render/build.
    b = client['map/003.xmp']; _, _, _, w, h, tile, second = struct.unpack_from('<B4I2H', b)
    at = 21 + w * h * 5; count, = struct.unpack_from('<I', b, at); at += 4
    names = [b[at+i*16:at+(i+1)*16].split(b'\0')[0].decode('ascii') for i in range(count)]
    refs = [f'tile/{tile}.tile', 'script/003.sct', 'map/mm003.an']
    for n in names:
        match = re.fullmatch(r'(?:mo|ob)([0-9]{1,9})\.xsr', n, re.IGNORECASE)
        assert match
        refs += [f'objects/ob{int(match[1]):03d}.{ext}' for ext in ('an', 'ina')]
    resources = []
    for n in sorted(set(refs)):
        p = DATA / n
        resources.append(dict(path=n, exists=p.is_file(), bytes=p.stat().st_size if p.is_file() else None))
    texts = {n: crypt(client[n], 123, TABLE[500]).decode('gb18030') for n in ('script/N0210.sct', 'script/QuestLog.sct')}
    quest_row = next(s for s in texts['script/QuestLog.sct'].splitlines() if s.startswith('1\t'))
    samples = []
    # Lua RETURNs are literal on this path; copy exact prose directly from source.
    # Pick lines by unique option literal; no Lua evaluation.
    for choice, option in ((1, '我来帮你！'), (2, '什么秘密？'), (3, '哇！太可怕了！'), (4, '我会帮你的！'), (5, '好的，我现在就去'), (1, '好的')):
        candidates = [line for line in lines if re.search(r'"' + re.escape(option) + r'"\s*$', line)]
        assert len(candidates) == 1
        match = re.search(r'return 2,\s*0,\s*"(.*?)",\s*(\d+),\s*"(.*?)"', candidates[0])
        assert match
        samples.append(sample('menu_' + str(choice) + '_' + match[2], choice,
                              [(0, match[1]), (int(match[2]), match[3])]))
    accepted = next(re.search(r'return 1,\s*0,\s*"(.*?)"', l)[1] for l in lines if '太好了，我忘了说了' in l)
    success = next(re.search(r'return 1,\s*0,\s*"(.*?)"', l)[1] for l in lines if '天哪，你太棒了' in l)
    samples += [sample('accept', 6, [(0, accepted)]), sample('submit', 12, [(0, success)]),
                sample('missing_three', 12, [(0, '你有没有物品 声音的起源,声音的传播,声音的消失')])]
    # Selected deterministic inputs for implementation; not captures or ACK evidence.
    states = dict(empty43='430000', accepted42='42010001', accepted43='430100010001',
                  completed42='42010002', completed43='430100010002',
                  preserve_unknown43='430200010001fffffe')
    sys.path.insert(0, str(ROOT / 'gateway'))
    from npc import npc_dialog, npc_request
    from quest_state import parse_quest_snapshot, parse_quest_update
    for s in samples:
        assert npc_dialog(bytes.fromhex(s['response_hex']))['items'] == [dict(**i, text_encoding_valid=True) for i in s['items']]
        assert npc_request(3, int.from_bytes(bytes.fromhex(s['request_hex'])[3:5], 'little')).hex() == s['request_hex']
    for name, value in states.items():
        (parse_quest_snapshot if name.endswith('43') else parse_quest_update)(bytes.fromhex(value))
    result = dict(task='T558', status='offline_source_and_synthetic_vectors_only',
                  current_deployment_verified=False, game_actions=False, lua_executed=False,
                  image_path=str(IMAGE), image_hash_not_computed=True,
                  source_members={n: dict(bytes=len(b), sha256=digest(b)) for n, b in sources.items()},
                  client_sources=CLIENT_PINS, script=script, tables=tables,
                  npc_sct=texts['script/N0210.sct'], quest_catalog_row=quest_row,
                  gate_columns=['from_zone', 'from_attr', 'to_zone', 'to_layer'], gates=gates,
                  maps=maps, map003=dict(tile_set=tile, second_set=second, object_names=names,
                                        source_existence=resources, registered_at_baseline=False),
                  samples=samples, state_vectors=states,
                  progress_vectors=[dict(items={str(i): (1 if i in have else 0) for i in (354, 355, 356)},
                                         locally_ready=len(have)==3, server_must_decide=True)
                                    for have in ((), (354,), (354,355), (354,355,356))],
                  validation=dict(dialog_vectors=len(samples), state_vectors=len(states), result='PASS'),
                  limits=['Pinned MYD payloads are not active-row enumeration.',
                          'Original-image script hash matches historical deployment only; no current Lua VM attestation.',
                          'No random probability conversion, live drop, route walk, reward or save verification.',
                          'GetItemCount third-argument runtime semantics not newly reverse engineered; progress UI is advisory.'])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

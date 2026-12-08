#!/usr/bin/env python3
"""T822 bounded static 319 -> option1/level1 201/5910. JSON stdout only.

No network, SQL, game, credentials, processes, configuration or cache access.
Read only fixed original executable/catalogs and eight static business tables.
"""
import json
import re
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from research_hp_item import RawExt, ROOT_IMAGE, TABLE_HASHES, digest, CLIENT, CLIENT_ASM, HASHES, SCT, crypt, TABLE, virtual_read
from research_ordinary_consumables import excerpt, SCT_HASH
from research_random_enchant import EXTRA_PINS

PINS = {k: TABLE_HASHES[k] for k in ('s_item.frm', 's_item.MYD')}
PINS.update(EXTRA_PINS)
PINS.update({
    's_OptLvInfo.frm': '91c6ad8c76f2e303014689db3df9c08ea7a9c2c606dc6b3e0f087bdc0795369e',
    's_OptLvInfo.MYD': 'bd658ec119d7145fbe7690fe44ee2125a1108494e0c6081b0811b0ce6c5c8b0f',
})


def member(fs, name):
    assert name in PINS
    parent = 2
    for part in ('var', 'lib', 'mysql', 'S_Data', name):
        data, at = fs.content(parent), 0
        while at < len(data):
            child, length, count, _ = struct.unpack_from('<IHBB', data, at)
            assert length >= 8 and at + length <= len(data)
            if child and data[at + 8:at + 8 + count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    data = fs.content(parent)
    assert digest(data) == PINS[name], name
    return data


def main():
    sources = {name: path.read_bytes() for name, path in {
        'server': ROOT / 'var/research-sources/ZoneServer',
        'server_asm': ROOT / 'var/research-sources/ZoneServer.asm',
        'client': CLIENT, 'client_asm': CLIENT_ASM}.items()}
    assert all(digest(data) == HASHES[name] for name, data in sources.items())
    fs = RawExt(ROOT_IMAGE)
    try:
        tables = {name: member(fs, name) for name in PINS}
    finally:
        fs.f.close()
    symbols = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    fields = [s.decode() for s in symbols[symbols.index(b'idx'):][:50]]
    rows = []
    for item, offset in ((319, 41315), (201, 26262), (5910, 337383)):
        values, raw = excerpt(tables['s_item.MYD'], offset, 50)
        assert values[0] == str(item)
        rows.append(dict(item=item, offset=offset, fields=dict(zip(fields, values)), raw_hex=raw))
    assert {k: int(v) for k, v in rows[0]['fields'].items() if k != 'name' and int(v)} == dict(idx=319, type=4, maxCnt=999, equip_type=2)
    ranks = tables['s_ItemRankInfo.MYD']
    assert len(ranks) == 110 and all(ranks[o] == 255 for o in range(0, 110, 11))
    assert [ranks[o + 1] for o in range(0, 110, 11)] == list(range(1, 11))
    assert ranks[22:33].hex() == 'ff033c822228cb54000028'
    rankfields = ['rank','ect_broken_rate','ect_up_rate','ect_up_down_rate','ect_up_broken_rate','g_rank_rate','g_opt_rate']
    assert all(f.encode() in tables['s_ItemRankInfo.frm'] for f in rankfields)
    levels = tables['s_OptLvInfo.MYD']
    assert len(levels) == 70 and all(levels[o] == 255 for o in range(0, 70, 7))
    assert [levels[o+1] for o in range(0, 70, 7)] == list(range(1, 11))
    assert levels[7:14].hex() == 'ff021910270000'
    lvfields = ['opt_lv', 'enchant_rate', 'gamble_rate']
    assert all(f.encode() in tables['s_OptLvInfo.frm'] for f in lvfields)
    sales, b = [], tables['s_npc_sale.MYD']
    assert len(b) % 10 == 0
    for at in range(0, len(b), 10):
        marker, npc, kind, item, ratio = struct.unpack_from('<BHBIH', b, at)
        if marker == 255 and item == 319:
            sales.append(dict(offset=at, npc=npc, kind=kind, item=item, buy_ratio=ratio, raw_hex=b[at:at+10].hex()))
    assert sales == [dict(offset=11070, npc=77, kind=2, item=319, buy_ratio=50, raw_hex='ff4d00023f0100003200')]
    npc, npc_hex = excerpt(tables['s_npc.MYD'], 3645, 10)
    assert npc[0] == '77' and npc[2:] == ['2','57','155','50','0','2','50','0']
    catalog = SCT.read_bytes()
    assert digest(catalog) == SCT_HASH
    client_rows = [line.split('\t') for line in crypt(catalog,123,TABLE[500]).decode('gb18030').splitlines() if line.split('\t')[0] in ('319','201','5910')]
    message_blob = (CLIENT.parent / 'data/script/gamemessage.sct').read_bytes()
    assert digest(message_blob) == 'e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f'
    messages = [line.split('\t') for line in crypt(message_blob,123,TABLE[500]).decode('gb18030').splitlines() if line.split('\t')[0] in ('162','163','164','165','166')]
    dispatch = virtual_read(sources['server'], 0x812dedc + 2*4, 4)
    assert struct.unpack('<I', dispatch)[0] == 0x80bc817
    jumps = virtual_read(sources['client'], 0x403f70, 20)
    assert struct.unpack('<5I', jumps) == (0x403e68,0x403e6f,0x403e95,0x403e9c,0x403ea3)
    windows = []
    specs = {
        'server': [('rank_loader',0x8085a9e,0x8085c0a),('level_loader',0x8085e53,0x8085f3c),
                   ('rank_zero_initializer',0x80e9ade,0x80e9b26),('source_dispatch',0x80bc6c0,0x80bc832),
                   ('target_checks',0x80a8680,0x80a8755),('consume_and_results',0x80a8850,0x80a8910),
                   ('level_gate_rejection_delete',0x80a8950,0x80a8a18),('level_success_and_limit',0x80a8abb,0x80a8b88),
                   ('upgrade_random_all_failures',0x80a8bb0,0x80a8cb2),('random_function',0x807fd00,0x807fd44)],
        'client': [('source_entry',0x48400f,0x4840ed),('target_packet',0x487533,0x4876ae),('result_feedback',0x403d70,0x403f34)]}
    for source, spans in specs.items():
        lines = sources[source+'_asm'].decode().splitlines()
        for label, lo, hi in spans:
            excerpt_lines = []
            for line in lines:
                m = re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',line)
                if m and lo <= int(m[1],16) < hi:
                    excerpt_lines.append(line)
            assert excerpt_lines
            raw = virtual_read(sources[source],lo,hi-lo)
            windows.append(dict(source=source,label=label,start=hex(lo),end_exclusive=hex(hi),raw_hex=raw.hex(),sha256=digest(raw),assembly=excerpt_lines))
    print(json.dumps(dict(task='T822',kind='static_only_not_live',source_sha256=HASHES,table_sha256=PINS,
        item_rows=rows,rank3=dict(offset=22,fields=dict(zip(rankfields,struct.unpack('<5BIB',ranks[23:33]))),raw_hex=ranks[22:33].hex()),rank0_absent=True,
        next_level2=dict(offset=7,fields=dict(zip(lvfields,struct.unpack('<BBI',levels[8:14]))),raw_hex=levels[7:14].hex()),
        sale_rows=sales,npc77=dict(offset=3645,fields=npc,raw_hex=npc_hex),
        client_catalog_sha256=SCT_HASH,client_rows=client_rows,messages_sha256=digest(message_blob),messages=messages,
        dispatch=dict(address=hex(0x812dedc+8),raw_hex=dispatch.hex()),client_results=dict(address='0x403f70',raw_hex=jumps.hex()),windows=windows,
        contract=dict(material=319,material_max=999,consumed=1,initial_option=1,initial_level=1,
          target201=dict(success='R10000 < 130*25',failed_then='R101<=40 delete; 40<R101<=74 downgrade; R101>74 keep',downgrade=dict(option=0,option_level=0)),
          target5910=dict(success_threshold=0,reachable_results=[2],reason='absent rank0 zero initialization; R10000<0 false; missing row routes kept'),
          request='c3 00 T M',results={'0':'rejected unchanged','1':'option1 level2','2':'original option1 level1 kept','3':'target deleted (201 only)','4':'option0 level0 (201 only)'},
          order={'1,2,4':['85 material','C4','85 target'],'3':['85 target empty','85 material','C4','85 target empty']},gold_delta=0),
        limits=['No live deployment,9C,purchase,upgrade,recovery,save,Windows evidence','No drop-table scan: exact normal NPC sale found; fresh9C still required','Only option1 level1 ordinary 201/5910; no other levels,options,materials or manufacturing']),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()

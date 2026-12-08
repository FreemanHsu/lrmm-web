#!/usr/bin/env python3
"""T804 bounded read-only 311 random-enchant evidence. JSON stdout only.

No SQL/network/game/credentials/config/cache writes. Original sources pinned;
exact three item rows, one effect, rank3 and absent rank0, one sale, NPC77.
"""
import json
import re
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from research_hp_item import (RawExt, ROOT_IMAGE, TABLE_HASHES, digest, CLIENT,
                              CLIENT_ASM, HASHES, SCT, crypt, TABLE, virtual_read)
from research_ordinary_consumables import excerpt, SCT_HASH
from research_basic_shop import static_member
from research_enchant_shop_generation import CONFIG_FIELDS

ROOT = Path(__file__).resolve().parents[1]
EXTRA_PINS = {
    's_ItemRankInfo.frm': '17eb636cf60873da8fe8b6ec8094955be66c476123427030e765fa60ea905242',
    's_ItemRankInfo.MYD': '34c4bd2b25839f3bd1fbce477b00ba0aa7ab7db35f92977f74faa085727f4a99',
    's_npc_sale.MYD': '21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc',
    's_npc.MYD': '8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed',
}
WINDOWS = {
    'server': [('rank_field_loader', 0x8081335, 0x808137d),
               ('rank_info_loader', 0x8085a9e, 0x8085c0a),
               ('target_checks_rank_selection', 0x80a8680, 0x80a8755),
               ('consume_reply_refresh', 0x80a8850, 0x80a8910),
               ('reject_success_slot_delete_and_effect', 0x80a8975, 0x80a8ab8),
               ('random_initial', 0x80a8b88, 0x80a8bc0),
               ('random_delete', 0x80a8c31, 0x80a8c5f),
               ('remove', 0x80a7240, 0x80a7331),
               ('refresh_pocket', 0x809f940, 0x809fa80),
               ('random_function', 0x807fd00, 0x807fd44)],
    'client': [('result_messages', 0x403d70, 0x403f34)],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rank_table(fs, name):
    require(name in ('s_ItemRankInfo.frm', 's_ItemRankInfo.MYD'), 'Non-whitelisted table')
    parent = 2
    for part in ('var', 'lib', 'mysql', 'S_Data', name):
        data, at = fs.content(parent), 0
        while at < len(data):
            child, length, count, _ = struct.unpack_from('<IHBB', data, at)
            require(length >= 8 and at + length <= len(data), 'Invalid directory')
            if child and data[at + 8:at + 8 + count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    return fs.content(parent)


def investigate():
    paths = {'server': ROOT / 'var/research-sources/ZoneServer',
             'server_asm': ROOT / 'var/research-sources/ZoneServer.asm',
             'client': CLIENT, 'client_asm': CLIENT_ASM}
    sources = {key: path.read_bytes() for key, path in paths.items()}
    for key, data in sources.items():
        require(digest(data) == HASHES[key], key + ' source hash changed')
    fs = RawExt(ROOT_IMAGE)
    try:
        tables = {name: fs.static_table(name) for name in TABLE_HASHES}
        tables.update({name: (rank_table(fs, name) if name.startswith('s_ItemRankInfo')
                             else static_member(fs, name)) for name in EXTRA_PINS})
    finally:
        fs.f.close()
    for name, data in tables.items():
        require(digest(data) == {**TABLE_HASHES, **EXTRA_PINS}[name], name + ' hash changed')
    names = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    names = [v.decode() for v in names[names.index(b'idx'):][:50]]
    require(names[44:46] == ['kind', 'rank'], 'Rank field position differs')
    items = []
    for item, offset in ((311, 40323), (201, 26262), (5910, 337383)):
        values, raw = excerpt(tables['s_item.MYD'], offset, 50)
        require(values[0] == str(item), 'Item offset differs')
        items.append(dict(item=item, offset=offset, fields=dict(zip(names, values)), raw_hex=raw))
    material = items[0]['fields']
    require({k: int(v) for k, v in material.items() if k != 'name' and int(v)} ==
            dict(idx=311, type=4, maxCnt=999, equip_type=1, ech_type0=3, ech_typenum0=1),
            '311 numeric configuration differs')
    effect, effect_hex = excerpt(tables['s_ItemEffectiveData.MYD'], 24524, 6)
    require(effect == ['311', '物品名字', '3', '1', '0', '暂无'], '311 effect differs')
    rank_fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_ItemRankInfo.frm'])
    rank_fields = [v.decode() for v in rank_fields[rank_fields.index(b'rank'):][:7]]
    ranks = tables['s_ItemRankInfo.MYD']
    require(len(ranks) == 110 and all(ranks[o] == 255 for o in range(0, 110, 11)), 'Rank layout differs')
    present = [ranks[o + 1] for o in range(0, 110, 11)]
    require(present == list(range(1, 11)) and 0 not in present, 'Rank0 absence differs')
    raw_rank = ranks[22:33]
    require(raw_rank.hex() == 'ff033c822228cb54000028', 'Rank3 differs')
    rank_values = struct.unpack('<5BIB', raw_rank[1:])
    sale = tables['s_npc_sale.MYD']
    sales = []
    require(len(sale) % 10 == 0, 'Sale layout differs')
    for offset in range(0, len(sale), 10):
        marker, npc, kind, item, ratio = struct.unpack_from('<BHBIH', sale, offset)
        if marker == 255 and item == 311:
            sales.append(dict(offset=offset, npc=npc, kind=kind, item=item, buy_ratio=ratio,
                              raw_hex=sale[offset:offset + 10].hex()))
    require([(r['offset'], r['npc'], r['kind'], r['buy_ratio']) for r in sales] ==
            [(10990, 77, 2, 50)], '311 sale differs')
    npc_values, npc_hex = excerpt(tables['s_npc.MYD'], 3645, 10)
    require(npc_values[0] == '77' and npc_values[2:] == ['2','57','155','50','0','2','50','0'], 'NPC77 differs')
    sct = SCT.read_bytes()
    require(digest(sct) == SCT_HASH, 'Item SCT changed')
    catalog = [line.split('\t') for line in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines()]
    selected_catalog = [row for row in catalog if row and row[0] in ('311','201','5910')]
    messages_blob = (CLIENT.parent / 'data/script/gamemessage.sct').read_bytes()
    require(digest(messages_blob) == 'e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f', 'Messages changed')
    messages = [line.split('\t') for line in crypt(messages_blob, 123, TABLE[500]).decode('gb18030').splitlines()
                if line.split('\t')[0] in ('162', '163', '164', '165')]
    npc_sct = (CLIENT.parent / 'data/script/N0077.sct').read_bytes()
    require(digest(npc_sct) == 'b278fbe9e48aaae91beb0a9e08d111b625c3758b98f9ffd151b15df72075fe90', 'NPC77 SCT changed')
    npc_text = crypt(npc_sct, 123, TABLE[500]).decode('gb18030')
    require(npc_text.splitlines()[0] == '77\t预备商人\t44\t5\t0\t2\t1'
            and npc_text.splitlines()[-1].split('\t')[0] == '买@卖', 'NPC77 menu changed')
    random_scale = virtual_read(sources['server'], 0x812bda8, 4)
    require(random_scale.hex() == '00000030', 'Random scale changed')
    jumps = struct.unpack('<4I', virtual_read(sources['client'], 0x403f70, 16))
    require(jumps == (0x403e68, 0x403e6f, 0x403e95, 0x403e9c), 'Result jump table changed')
    windows = []
    for key, spans in WINDOWS.items():
        lines = sources[key + '_asm'].decode().splitlines()
        for label, lo, hi in spans:
            selected = []
            for line in lines:
                match = re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )', line)
                if match and lo <= int(match[1], 16) < hi:
                    selected.append(line)
            require(selected, 'Empty window')
            raw = virtual_read(sources[key], lo, hi - lo)
            windows.append(dict(source=key, label=label, start=hex(lo), end_exclusive=hex(hi),
                                raw_hex=raw.hex(), sha256=digest(raw), assembly=selected))
    return dict(task='T804', kind='bounded_original_static_not_live',
                source_sha256={key: digest(value) for key, value in sources.items()},
                static_table_sha256={name: digest(data) for name, data in tables.items()},
                item_rows=items, material_configuration={field:int(material[field]) for field in CONFIG_FIELDS},
                material_effect=dict(offset=24524, values=effect, raw_hex=effect_hex),
                rank_index_field='s_item.rank (field45), NOT kind (field44)',
                rank_fields=rank_fields, selected_rank=dict(offset=22, fields=dict(zip(rank_fields, rank_values)), raw_hex=raw_rank.hex()),
                rank0_absent=True, rank_keys=present, sale_rows=sales,
                npc77=dict(offset=3645, values=npc_values, raw_hex=npc_hex),
                npc77_menu=dict(path='data/script/N0077.sct', sha256=digest(npc_sct), plaintext=npc_text,
                                resource=77, sprite=44, menu_type=2, body_count=1,
                                registered_in_existing_parser=False),
                random_scale=dict(address='0x812bda8', raw_hex=random_scale.hex(),
                                  float32=struct.unpack('<f', random_scale)[0]),
                client_catalog_sha256=SCT_HASH, client_rows=selected_catalog,
                messages_sha256=digest(messages_blob), messages=messages,
                client_result_jumps=[hex(v)for v in jumps], windows=windows,
                branch_contracts={
                    'reject':dict(result_hex='c40000',material='unchanged',target='unchanged'),
                    'success':dict(condition='GetRandom(101)>50',result_hex='c40100TT',material='count-1 or empty',target='option1/level1',order=['85 material','C4','85 target']),
                    'failure_kept':dict(condition='GetRandom(101)<=50 and (rank row absent OR GetRandom(100)>ect_broken_rate)',result_hex='c40200',material='count-1 or empty',target='unchanged with actual85 required',order=['85 material','C4','85 target unchanged']),
                    'failure_deleted':dict(condition='GetRandom(101)<=50 and rank row present and GetRandom(100)<=ect_broken_rate',result_hex='c40300',material='count-1 or empty',target='empty',order=['85 target empty','85 material','C4','85 target empty again']),
                },
                limits=['No live configuration/stock/purchase/enchant/save/Windows evidence',
                        '311 source only; no 319 upgrade table or manufacturing scope',
                        'Root must verify deployment rank3 and absent rank0, normal9C, original records',
                        'NPC77 SCT body says shop not open; only actual9C proves current stock/service',
                        'Public code and shared documents not edited; no request generated or sent'])

def investigate_zero_price():
    """Finite additive probe; preserve the original T804 JSON unchanged."""
    archived = ROOT / 'docs/evidence/t804-random-enchant-source.json'
    original = archived.read_bytes()
    require(digest(original) == 'c4769793e9f59e43a3b93b244173662e6b52cb77d2c38b460a18ba34282daee2',
            'Archived T804 source changed')
    data = (ROOT / 'var/research-sources/ZoneServer').read_bytes()
    asm = (ROOT / 'var/research-sources/ZoneServer.asm').read_bytes()
    require(digest(data) == HASHES['server'] and digest(asm) == HASHES['server_asm'],
            'Server sources changed')
    spans = [('ordinary_sale_base_price', 0x8085839, 0x80858b1),
             ('ordinary_call_and_unconditional_gold', 0x80c9ac3, 0x80c9bf5),
             ('buy_tax_limits_balance_and_add', 0x80c85c9, 0x80c8649),
             ('buy_debit_and_stack_count', 0x80c86e4, 0x80c871e),
             ('current_tax_price', 0x80cdb70, 0x80cdbc0),
             ('maximum_tax_price', 0x80d00d0, 0x80d00f9),
             ('unconditional_absolute_BE', 0x809c6b0, 0x809c711),
             ('pocket_add_and_85', 0x80a3ff0, 0x80a41c1)]
    lines = asm.decode().splitlines()
    windows = []
    for label, lo, hi in spans:
        selected = []
        for line in lines:
            match = re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )', line)
            if match and lo <= int(match[1], 16) < hi:
                selected.append(line)
        require(selected, 'Empty zero-price window')
        raw = virtual_read(data, lo, hi - lo)
        windows.append(dict(label=label, start=hex(lo), end_exclusive=hex(hi),
                            raw_hex=raw.hex(), sha256=digest(raw), assembly=selected))
    constants = []
    for address, value in ((0x8127b84, 0.5), (0x812e1f0, 1.25), (0x8127bc0, 100.0)):
        raw = virtual_read(data, address, 4)
        require(struct.unpack('<f', raw)[0] == value, 'Price constant changed')
        constants.append(dict(address=hex(address), raw_hex=raw.hex(), float32=value))
    source = json.loads(original)
    require(source['material_configuration']['price'] == 0
            and source['sale_rows'][0]['buy_ratio'] == 50, '311 price evidence differs')
    return dict(task='T804-zero-price-addendum', kind='bounded_original_static_not_live',
                reused_original=dict(path=str(archived.relative_to(ROOT)), sha256=digest(original)),
                source_sha256=dict(server=digest(data), server_asm=digest(asm)),
                windows=windows, constants=constants,
                contract=dict(item=311, base_price=0, unit_price=0, total_price=0,
                              original_zero_price_supported=True, minimum_one_clamp=False,
                              gold_after='gold_before', expected_packets=['85 exact ordinary item increase', 'BE same absolute balance'],
                              same_balance_BE_without_85='insufficient, may be failed purchase',
                              same_balance_snapshot_without_actual_BE='insufficient'),
                limits=['No new current-server query,9C,9D,85,BE or persistence evidence',
                        'Only approved311 ordinary zero generation and current trusted zero quote; not permission for unknown zero-price items',
                        'No client Windows UI proof; modern quote/model/UI edits belong to root',
                        'Original evidence JSON unchanged; no original table reread, drop scan or production write'])


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--zero-price']), 'Only --zero-price is supported')
    print(json.dumps(investigate_zero_price() if sys.argv[1:] else investigate(), ensure_ascii=False, indent=2))

#!/usr/bin/env python3
"""T091 read-only static verifier: no network, SQL, game request or writes.

Default validates the checked-in archive. All four explicit source paths enable
original table/SCT/ELF/assembly verification; no temporary-path defaults.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from research_basic_shop import lp_fields
from research_inventory import HASHES, virtual_read


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    names = ('root_image', 'item_sct', 'server', 'server_asm')
    for name in names:
        ap.add_argument('--' + name.replace('_', '-'), type=Path)
    args = ap.parse_args()
    supplied = [getattr(args, name) is not None for name in names]
    require(not any(supplied) or all(supplied), 'Provide all four original paths or none')
    report = (ROOT / 'docs/research/shop66-purchase-candidate.md').read_text()
    archive = json.loads(report.split('<!-- T091-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    evidence = (ROOT / 'docs/evidence/t089-bumai-shop-context.json').read_bytes()
    require(sha(evidence) == archive['t089_sha256'], 'T089 evidence changed')
    context = json.loads(evidence)
    require(context['read_only'] is True and context['console_logged_out'] is True, 'T089 context differs')
    require(context['rows'][0] == [1, 66, 2, 111, 175, 120, 0], 'NPC placement differs')
    sales = [r for r in context['rows'] if r[0] == 2]
    require(sales == archive['sale_rows'], 'Sale rows/order changed')
    require(len(sales) == 21 and all(r[1:3] == [66, 2] and r[4:] == [50, 0, 0] for r in sales), 'Sale shape differs')
    counts = Counter(r[3] for r in sales)
    require(all(counts[i] == 2 for i in (806, 807, 808)) and counts[3704] == 0, 'Duplicate/item coverage differs')
    require(len(archive['fields']) == 50, 'Field count differs')
    zero_fields = ('barter_price', 'rarity', 'require_level', 'require_type', 'require_value',
                   'equip_type', 'equip_part0', 'equip_part1', 'equip_part2', 'block_part0',
                   'block_part1', 'roll_spell_idx', 'roll_spell_level', 'duration', 'duration_type',
                   'restrict_type', 'make_synergy_type', 'make_synergy_level')
    require([r['item'] for r in archive['items']] == [806, 807, 808], 'Candidate scope differs')
    for item in archive['items']:
        raw = bytes.fromhex(item['hex'])
        require(sha(raw) == item['sha256'], 'Item excerpt checksum differs')
        values = lp_fields(raw, 50, 'gb18030')
        record = dict(zip(archive['fields'], values))
        sct = item['sct_row'].split('\t')
        require(record['idx'] == str(item['item']) == sct[0], 'Candidate ID differs')
        require((record['name'], record['price'], record['type'], record['maxCnt']) ==
                (sct[1], '200', '2', '0'), 'Candidate attributes differ')
        require((sct[2], sct[7], sct[9]) == ('200', '0', '2'), 'SCT price/stack/type differ')
        require(all(record[f] == '0' for f in zero_fields), 'Candidate restrictions differ')
        require(sct[10:19] == ['0'] * 9, 'SCT requirements/equipment differ')
        require(sct[22] == '角色装扮道具' and sct[23] == item['description'], 'Description differs')
    for anchor in archive['anchors']:
        require(sha(bytes.fromhex(anchor['hex'])) == anchor['sha256'], 'Machine excerpt checksum differs')
    require(archive['source_sha256']['server'] == HASHES['server'] and
            archive['source_sha256']['server_asm'] == HASHES['server_asm'], 'T066 source pins differ')
    if all(supplied):
        from research_hp_item import RawExt, TABLE_HASHES, crypt, TABLE
        fs = RawExt(args.root_image)
        try:
            tables = {name: fs.static_table(name) for name in ('s_item.frm', 's_item.MYD')}
        finally:
            fs.f.close()
        for name, raw in tables.items():
            require(sha(raw) == archive['source_sha256'][name] == TABLE_HASHES[name], 'Original table differs: ' + name)
        fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
        start = fields.index(b'idx')
        require([f.decode() for f in fields[start:start + 50]] == archive['fields'], 'Original columns differ')
        sct = args.item_sct.read_bytes()
        require(sha(sct) == archive['source_sha256']['item.sct'], 'Original SCT differs')
        lines = crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines()
        for item in archive['items']:
            raw = bytes.fromhex(item['hex'])
            at = item['offset']
            require(tables['s_item.MYD'][at:at + len(raw)] == raw, 'Original candidate row differs')
            require([r for r in lines if r.startswith(str(item['item']) + '\t')] == [item['sct_row']], 'Original candidate SCT differs')
        server = args.server.read_bytes()
        require(sha(server) == archive['source_sha256']['server'], 'Original ELF differs')
        require(sha(args.server_asm.read_bytes()) == archive['source_sha256']['server_asm'], 'Original assembly differs')
        for anchor in archive['anchors']:
            raw = bytes.fromhex(anchor['hex'])
            require(virtual_read(server, int(anchor['address'], 16), len(raw)) == raw, 'Original machine excerpt differs')
        print('Full-source PASS: two original table SHA pins, three SCT/MYD rows, ELF/assembly and machine anchors.')
    else:
        print('Archive-only PASS: T089 21 sale rows including duplicates; three candidate row checksums/attributes; machine checksums.')
        print('Original SCT/tables/ELF/assembly NOT reauthenticated in archive-only mode.')
    print('806 candidate only: maxCnt=0 means non-stackable, one new empty pocket slot required.')
    print('No request sent; current SQL price, live catalog and purchase outcome NOT established.')


if __name__ == '__main__':
    main()

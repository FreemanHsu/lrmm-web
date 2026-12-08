#!/usr/bin/env python3
"""T846 finite read-only continuation of T683's 56 delayed candidates.

No network, account tables, process access, config, or shared cache. Stdout only.
All MYD interpretation remains fixed-hash excerpts, not a generic row decoder.
"""
import json
import re
from pathlib import Path

from research_hp_item import (RawExt, ROOT_IMAGE, TABLE_HASHES, HASHES, digest,
                              CLIENT, CLIENT_ASM, SERVER, SERVER_ASM, SCT,
                              crypt, TABLE, virtual_read, import_at)
from research_ordinary_consumables import CONFIG_FIELDS, SCT_HASH, matching_rows
from ordinary_purchase_family import CONFIGURATION_FIELDS
from research_ordinary_purchase_family import ZERO_FIELDS

ROOT = Path(__file__).resolve().parents[1]
PRIOR = 'docs/evidence/t683-original-family/ordinary-consumables-source.json'
IDS = (164, 165, 166, 167, 168, 169, 186, 187, 299, 301, 302, 303, 304,
       305, 306, 307, 308, 1191, 1192, 1196, 4272, 4273, 4336, 4337,
       4338, 4339, 4366, 4367, 4368, 4370, 4372, 4373, 4374, 4375,
       4376, 4377, 4378, 4379, 4380, 4381, 5900, 5901, 5902, 5903,
       8227, 8228, 8254, 8255, 8585, 8617, 8618, 8619, 8620, 8659,
       8660, 8661)
SPANS = {
    'client': [(0x426050, 0x426073), (0x46ce80, 0x46cfec),
               (0x4a2a90, 0x4a2ab1), (0x4a2bb0, 0x4a2ccd),
               (0x47b2f2, 0x47b303), (0x51a2a0, 0x51a2b6)],
    'server': [(0x80e0410, 0x80e04be), (0x80bd5d0, 0x80beb10),
               (0x809c720, 0x809c829), (0x80904f0, 0x809050b)],
}


def investigate():
    paths = {'client': CLIENT, 'server': SERVER,
             'client_asm': CLIENT_ASM, 'server_asm': SERVER_ASM}
    inputs = {k: p.read_bytes() for k, p in paths.items()}
    for name, value in inputs.items():
        if digest(value) != HASHES[name]:
            raise ValueError(f'{name} baseline changed')
    sct = SCT.read_bytes()
    if digest(sct) != SCT_HASH:
        raise ValueError('SCT baseline changed')
    prior_raw = (ROOT / PRIOR).read_bytes()
    prior = json.loads(prior_raw)
    if prior['source_sha256'] != {**HASHES, **TABLE_HASHES, 'item.sct': SCT_HASH}:
        raise ValueError('T683 source baseline changed')
    candidates = tuple(x['item'] for x in prior['excluded']
                       if x['reason'] == 'nonzero_original_client_delay')
    if candidates != IDS:
        raise ValueError('T683 finite delayed candidate set changed')
    catalog = {}
    for line in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines():
        row = line.split('\t')
        if row[0].isdigit() and int(row[0]) in IDS:
            if int(row[0]) in catalog:
                raise ValueError('Duplicate candidate in client catalog')
            catalog[int(row[0])] = row
    ext = RawExt(ROOT_IMAGE)
    try:
        tables = {k: ext.static_table(k) for k in TABLE_HASHES}
    finally:
        ext.f.close()
    for name, value in tables.items():
        if digest(value) != TABLE_HASHES[name]:
            raise ValueError(f'{name} baseline changed')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    fields = [x.decode() for x in fields[start:start + 50]]
    accepted = []
    for item in IDS:
        rows = matching_rows(tables['s_item.MYD'], item, 50)
        effects = matching_rows(tables['s_ItemEffectiveData.MYD'], item, 6)
        if len(rows) != 1 or len(effects) != 1:
            raise ValueError(f'{item}: item/effect set changed')
        at, values, raw = rows[0]
        eat, eff, eraw = effects[0]
        row = dict(zip(fields, values))
        config = {k: int(row[k]) for k in CONFIG_FIELDS}
        effect = [int(x) for x in eff[2:5]]
        client = catalog[item]
        if (client[9] != '2' or client[7] != '999'
                or not 0 < int(client[26]) <= 4294967295
                or effect[0] != 1 or effect[1] not in (10, 11)
                or not 1 <= effect[2] <= 65535
                or config['restrict_type'] & ((1 << 4) | (1 << 7))
                or any(config[k] != v for k, v in {
                    'type': 2, 'maxCnt': 999, 'require_level': 0,
                    'require_type': 0, 'require_value': 0,
                    'equip_type': 0, 'duration_type': 0}.items())):
            raise ValueError(f'{item}: ordinary stat boundary changed')
        purchase = {k: int(row[k]) for k in CONFIGURATION_FIELDS}
        accepted.append({'item': item, 'client_name': client[1],
                         'server_name': row['name'], 'client_delay_ms': int(client[26]),
                         'client_row': client, 'configuration': config,
                         'effect': effect, 'full_item_row': row,
                         'item_offset': at, 'item_row_hex': raw,
                         'effect_offset': eat, 'effect_row_hex': eraw,
                         'purchase_full22': purchase,
                         'purchase_nonzero_review_fields': [k for k in ZERO_FIELDS if purchase[k]],
                         'current_configuration_verified_here': False,
                         'live_use_verified_here': False})
    machine, assembly = {}, {}
    for kind, spans in SPANS.items():
        lines = inputs[kind + '_asm'].decode().splitlines()
        for lo, hi in spans:
            key = f'{kind}:{lo:08x}-{hi:08x}'
            raw = virtual_read(inputs[kind], lo, hi - lo)
            machine[key] = {'sha256': digest(raw), 'hex': raw.hex()}
            assembly[key] = [line for line in lines
                             if (m := re.match(r'\s*([0-9a-f]{7,8})[: ]', line))
                             and lo <= int(m[1], 16) < hi]
    clock = import_at(inputs['client'], 0x51b220)
    if clock != 'KERNEL32.dll/GetTickCount':
        raise ValueError('Original millisecond clock import changed')
    # Reuse a previously verified real directory, not a live availability claim.
    catalog_path = 'docs/evidence/t691-mp-actual03/report.json'
    catalog_raw = (ROOT / catalog_path).read_bytes()
    old_catalog = json.loads(catalog_raw)['actual_catalog']
    catalog_matches = [row for row in old_catalog['items'] if row['resource'] in IDS]
    inventories = []
    for name in ('t841-self-effect-actual01', 't836-stack-family-actual01'):
        path = f'docs/evidence/{name}/report.json'
        raw = (ROOT / path).read_bytes()
        report = json.loads(raw)
        pockets = []
        for step in report['steps']:
            state = step.get('state') or {}
            pocket = (state.get('world') or {}).get('inventory', {}).get('pocket')
            if pocket is not None:
                pockets.append(pocket)
        if not pockets:
            raise ValueError(f'No archived inventory at {path}')
        inventories.append({'path': path, 'sha256': digest(raw),
                            'archived_snapshot_count': len(pockets),
                            'candidate_records_in_last_archived_pocket': [r for r in pockets[-1].values() if r['item'] in IDS]})
    vectors = []
    for delay in sorted({x['client_delay_ms'] for x in accepted} | {0}):
        for elapsed in (0, max(0, delay - 1), delay, delay + 1):
            for start in (1000, 0xfffffffe):
                now = (start + elapsed) & 0xffffffff
                vectors.append({'delay': delay, 'start_u32': start, 'now_u32': now,
                                'expired_by_compare': ((now - start) & 0xffffffff) > delay})
    return {'scope': 'T683 fixed 56 delayed single HP/MP candidates only',
            'read_only': True, 'live_operations': 0,
            'source_sha256': {**HASHES, **TABLE_HASHES, 'item.sct': SCT_HASH},
            'prior_scope': {'path': PRIOR, 'sha256': digest(prior_raw)},
            'candidate_count': len(accepted), 'accepted': accepted,
            'clock_import': clock, 'machine': machine, 'assembly': assembly,
            'synthetic_compare_vectors_only': vectors,
            'historical_merchant_candidates': {'path': catalog_path,
                'sha256': digest(catalog_raw), 'resource': old_catalog['resource'],
                'tax_ratio': old_catalog['tax_ratio'], 'items': catalog_matches},
            'archived_inventory_matches': inventories,
            'limitations': ['No current SQL or loaded-memory validation',
                'No live cooldown rejection/consumption/restore validation',
                'Compare vectors do not emulate multi-entry cleanup or UI tick scheduling',
                'No inference that every nonzero-delay type2 item belongs to this family']}


if __name__ == '__main__':
    print(json.dumps(investigate(), ensure_ascii=False, indent=2))

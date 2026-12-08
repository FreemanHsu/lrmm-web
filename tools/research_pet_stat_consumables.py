#!/usr/bin/env python3
"""T743 bounded offline evidence; no network, configuration or account reads.

Reuse archived T683 ten static item/effect rows instead of scanning databases.
Hash-pin original client/server/ASM/SCT and print only named code windows/rows.
No file output. Redirect stdout when a durable report is required.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
from research_hp_item import SCT, crypt, TABLE
from research_ordinary_consumables import SCT_HASH, PINNED

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'docs/evidence/t683-original-family/ordinary-consumables-source.json'
ARCHIVE_SHA256 = '85d21452d91ac3ce6113a7f72e991fcc9ceb2c191eec9284bb7240593fe536d2'
SPANS = {
    'client': [
        (0x425d59, 0x425e5c),  # SCT columns 0..9, target column8 -> d2e6da.
        (0x433270, 0x433304),  # Selected own actor/pet identity and active slot.
        (0x46ce80, 0x46cfc6),  # Request writer, item-delay gate.
        (0x476e1c, 0x476ed3),  # Exactly one selected actor or target mode.
        (0x486e5b, 0x486ec7),  # Quickbar item -> target mode.
        (0x48ae2c, 0x48ae79),  # Pet-panel target -> same request writer.
    ],
    'server': [
        (0x80e0410, 0x80e04be),  # Current connection XHERO, 2 request bytes.
        (0x80bd5f1, 0x80bd630), (0x80bd682, 0x80bd721),
        (0x80bd77f, 0x80bd7a3),
        (0x80bd908, 0x80bda78),  # Entire own-active-pet gate and effect loop.
        (0x80bda78, 0x80bdbfa),  # Common log/consume path.
        (0x80bdc3c, 0x80bdc58),  # Empty effect cleanup path.
        (0x80904f0, 0x809050b),  # u16 saturated addition.
        (0x80931c0, 0x8093293),  # Pet clamp and BD active-slot writer.
        (0x80a7240, 0x80a7330),  # Remove item -> source refresh.
        (0x809f940, 0x809fa7a),  # Source85 occupancy/full-record update.
    ],
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def investigate():
    blobs = {name: path.read_bytes() for name, path in (
        ('client', CLIENT), ('server', SERVER),
        ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM))}
    for name, expected in HASHES.items():
        if digest(blobs[name]) != expected:
            raise ValueError(f'{name} baseline differs')
    archive = ARCHIVE.read_bytes()
    if digest(archive) != ARCHIVE_SHA256:
        raise ValueError('Archived T683 evidence differs')
    family = json.loads(archive)['accepted']
    if len(family) != 10 or {row['item'] for row in family} != set(PINNED):
        raise ValueError('Unexpected archived family')
    sct = SCT.read_bytes()
    if digest(sct) != SCT_HASH:
        raise ValueError('Client catalog baseline differs')
    catalog = {}
    for line in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines():
        row = line.split('\t')
        if row[0].isdigit() and int(row[0]) in PINNED:
            catalog[int(row[0])] = row
    if set(catalog) != set(PINNED):
        raise ValueError('Missing client item')
    accepted = []
    for row in family:
        number = row['item']
        client = catalog[number]
        config = row['configuration']
        if (client[8:10] != ['1', '2'] or client[26] != '0'
                or any(config[key] != value for key, value in {
                    'require_type': 0, 'require_level': 0, 'require_value': 0,
                    'type': 2, 'equip_type': 0, 'duration_type': 0, 'maxCnt': 999}.items())
                or config['restrict_type'] & ((1 << 4) | (1 << 7))
                or tuple([row['item_offset'], row['effect_offset'], *row['effect'][1:],
                          config['restrict_type']]) != PINNED[number]
                or row['effect'][0] != 1):
            raise ValueError(f'Pet target family differs: {number}')
        accepted.append(dict(row, client_target_column8=int(client[8]),
                             active_pet_branch_supported=True, live_pet_use_verified=False))
    machine, assembly = {}, {}
    for kind, spans in SPANS.items():
        for start, end in spans:
            raw = virtual_read(blobs[kind], start, end - start)
            machine[f'{kind}:{start:08x}-{end:08x}'] = {'hex': raw.hex(), 'sha256': digest(raw)}
        assembly[kind] = []
        for line in blobs[kind + '_asm'].decode().splitlines():
            match = re.match(r'\s*([0-9a-f]{7,8})[: ]', line)
            if match and any(a <= int(match[1], 16) < b for a, b in spans):
                assembly[kind].append(line)
    sys.path.insert(0, str(ROOT / 'gateway'))
    from pet_stat_consumables import pet_consumable_profiles, pet_stat_use_request
    profiles = pet_consumable_profiles()
    for row, profile in zip(sorted(accepted, key=lambda value: value['item']), profiles):
        if (row['configuration'] != profile['configuration']
                or row['effect'] != [profile['effect'][key] for key in
                                     ('effective_type', 'effective_sub_type', 'effective_value')]):
            raise ValueError('Pure profile differs from pinned data')
    return {
        'task': 'T743', 'scope': 'T683 ten items, own active pet slots0..2 only',
        'read_only': True, 'synthetic_only': True, 'live_operations': 0,
        'source_sha256': {**HASHES, 'item.sct': SCT_HASH, 't683_archive': ARCHIVE_SHA256},
        'accepted': accepted, 'machine': machine, 'assembly': assembly,
        'synthetic_requests_not_sent': [pet_stat_use_request(18, slot).hex() for slot in range(3)],
        'unverified': ['current runtime behavior', 'actual consumption or refusal',
                       'actual recovery and persistence', 'original Windows interaction'],
    }


if __name__ == '__main__':
    print(json.dumps(investigate(), ensure_ascii=False, indent=2))

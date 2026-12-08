#!/usr/bin/env python3
"""Read-only T690 ten-item purchase generation evidence; no live configuration.

Reuse T683's pinned ten-row scope and T091/T542 generation branches. Read only
the original server/assembly and two whitelisted static item tables. No new
catalog search, account data, network, credentials, or game operations.
"""
import argparse
import json
import re
from pathlib import Path

from research_hp_item import (RawExt, ROOT_IMAGE, TABLE_HASHES, digest,
                              SERVER, SERVER_ASM, HASHES, virtual_read)
from research_ordinary_consumables import PINNED, excerpt
from ordinary_purchase_family import CONFIGURATION_FIELDS, profiles


ZERO_FIELDS = (
    'require_level', 'require_type', 'require_value', 'equip_type',
    'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1',
    'duration', 'duration_type', 'make_synergy_type', 'make_synergy_level',
    'roll_spell_idx', 'roll_spell_level', 'rarity', 'barter_price',
)
SPANS = (
    (0x080c9afe, 0x080c9b2c, 'quantity and ordinary directory kind2'),
    (0x080c9b89, 0x080c9be3, 'ordinary BuyItem call with zero option arguments'),
    (0x080c8552, 0x080c85c9, 'zeroed structure, MakeNew, nonstack option branch'),
    (0x080c8711, 0x080c871e, 'stackable requested count; skip option branch'),
    (0x08064dd0, 0x08064eb5, 'MakeNew serial, duration and configured synergy'),
)


def current_configuration_query():
    """Return one fixed read-only query for root's existing console executor.

    NULL remains -1 for comparison; no table/ID/field is caller-controlled.
    This module never executes SQL or marks a console result authenticated.
    """
    columns = ','.join(f'COALESCE({field},-1)' for field in CONFIGURATION_FIELDS)
    ids = ','.join(str(item) for item in sorted(PINNED))
    return f'SELECT {columns} FROM S_Data.s_item WHERE idx IN ({ids}) ORDER BY idx LIMIT 11;'


def compare_current_configuration(rows):
    """Compare root-supplied numeric rows; matching alone is not live approval.

    Missing/duplicate/foreign IDs and malformed shapes raise. Numeric differences,
    including NULL's -1, are preserved for root instead of silently normalized.
    """
    candidates = profiles()
    if not isinstance(rows, (list, tuple)) or len(rows) != len(candidates):
        raise ValueError('Expected exactly ten full22 rows')
    observed, differences, rejections = {}, [], {}
    for row in rows:
        if (not isinstance(row, (list, tuple)) or len(row) != 22
                or any(type(value) is not int for value in row)):
            raise ValueError('Expected 22 strict integers per row')
        configuration = dict(zip(CONFIGURATION_FIELDS, row))
        key = str(configuration['idx'])
        if key not in candidates or key in observed:
            raise ValueError('Foreign or duplicate item identity')
        observed[key] = configuration
        rejections[key] = generation_rejections(configuration)
        differences.extend({'item': int(key), 'field': field,
                            'expected': candidates[key]['configuration'][field],
                            'observed': configuration[field]}
                           for field in CONFIGURATION_FIELDS
                           if configuration[field] != candidates[key]['configuration'][field])
    return {'matches': not differences and not any(rejections.values()),
            'configuration_by_item': observed, 'differences': differences,
            'generation_rejections_by_item': rejections}


def generation_rejections(configuration):
    """Explain departures from this finite static family, not server bans.

This offline check grants no approval. Nonzero extra fields need a different
review, even when not proven to be direct random-generation switches.
"""
    if not isinstance(configuration, dict) or set(configuration) != set(CONFIGURATION_FIELDS):
        return ['requires_exact_22_fields']
    reasons = []
    for field in CONFIGURATION_FIELDS:
        value = configuration[field]
        high = (65535 if field in ('idx', 'maxCnt') else
                255 if field in ('type', 'duration_type', 'make_synergy_type',
                                 'make_synergy_level') else 4294967295)
        if type(value) is not int or not 0 <= value <= high:
            reasons.append(f'invalid_numeric_field:{field}')
    if reasons:
        return reasons
    if configuration['idx'] not in PINNED:
        reasons.append('outside_t683_ten_item_scope')
    if configuration['type'] != 2:
        reasons.append('different_item_type_including_special_type60')
    if configuration['maxCnt'] != 999:
        reasons.append('different_stack_limit')
    reasons.extend(f'nonzero_review_field:{field}' for field in ZERO_FIELDS
                   if configuration[field] != 0)
    return reasons


def investigate(root_image=ROOT_IMAGE):
    server, assembly = SERVER.read_bytes(), SERVER_ASM.read_bytes()
    for name, data in (('server', server), ('server_asm', assembly)):
        if digest(data) != HASHES[name]:
            raise ValueError(f'{name} baseline changed')
    ext = RawExt(root_image)
    try:
        tables = {name: ext.static_table(name) for name in ('s_item.frm', 's_item.MYD')}
    finally:
        ext.f.close()
    for name, data in tables.items():
        if digest(data) != TABLE_HASHES[name]:
            raise ValueError(f'{name} baseline changed')
    schema = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = schema.index(b'idx')
    fields = [field.decode() for field in schema[start:start + 50]]
    if len(set(fields)) != 50 or not set(CONFIGURATION_FIELDS) <= set(fields):
        raise ValueError('Unexpected pinned item field schema')
    candidates, rows = profiles(), []
    if set(candidates) != {str(item) for item in PINNED}:
        raise ValueError('Candidate family differs from T683 scope')
    for item, (offset, *_) in PINNED.items():
        values, raw = excerpt(tables['s_item.MYD'], offset, 50)
        row = dict(zip(fields, values))
        configuration = {key: int(row[key]) for key in CONFIGURATION_FIELDS}
        candidate = candidates[str(item)]
        if configuration['idx'] != item or candidate['source_item_offset'] != offset:
            raise ValueError(f'Pinned row identity differs: {item}')
        reasons = generation_rejections(configuration)
        if reasons or configuration != candidate['configuration']:
            raise ValueError(f'Candidate configuration differs: {item}: {reasons}')
        rows.append({'item': item, 'server_name': row['name'],
                     'offset': offset, 'row_hex': raw,
                     'row_sha256': digest(bytes.fromhex(raw)),
                     'configuration': configuration,
                     'generation': candidate['generation'],
                     'current_server_verified_here': False})
    machine, lines = {}, []
    for lo, hi, purpose in SPANS:
        raw = virtual_read(server, lo, hi - lo)
        machine[f'{lo:08x}-{hi:08x}'] = {
            'purpose': purpose, 'hex': raw.hex(), 'sha256': digest(raw)}
    for line in assembly.decode().splitlines():
        match = re.match(r'\s*([0-9a-f]{7,8}):', line)
        if match and any(lo <= int(match[1], 16) < hi for lo, hi, _ in SPANS):
            lines.append(line)
    return {
        'scope': 'T683 ten zero-delay HP/MP items; purchase generation only',
        'read_only': True, 'live_operations': 0,
        'current_server_verified_here': False,
        'source_sha256': {name: HASHES[name] for name in ('server', 'server_asm')} |
                         {name: TABLE_HASHES[name] for name in tables},
        'configuration_fields': list(CONFIGURATION_FIELDS),
        'original_item_fields': fields, 'rows': rows,
        'server_machine': machine, 'server_assembly': lines,
        'exclusions': ['outside the pinned ten-item family',
                       'type60 or any unreviewed item type',
                       'different stack limit, requirements or equipment fields',
                       'nonzero duration/duration_type or configured synergy',
                       'nonzero roll_spell/rarity/barter fields require separate review'],
        'eligibility_boundaries': ['current full22 configuration still requires root review',
                                   'fresh directory kind2, price and tax remain authoritative',
                                   'zero price, non100 tax and multirow purchase remain unsupported'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path, default=ROOT_IMAGE)
    args = parser.parse_args()
    print(json.dumps(investigate(args.root_image), ensure_ascii=False, indent=2))

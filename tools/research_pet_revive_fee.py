#!/usr/bin/env python3
"""T258 offline arithmetic research, NOT an exact target quote or send API.

Default: authenticate repository archives and print a conditional reference model.
--full-source additionally reads only the four fixed non-secret EXE/ELF/ASM files.
No host pow/powf, native binary execution, network, game, SQL or runtime state IO.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from math import isqrt
from pathlib import Path
import struct

from research_inventory import virtual_read
from research_pet_revive_service import ARCHIVE_JSON, ARCHIVE_SHA256
from research_pet_level import verify_archive as verify_level_archive

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/t258-pet-revive-fee'
SOURCE_SHA256 = 'f787c851798b04477d56feeac2368329ba00d14aa0bf54dc5383c1654a6e3892'
U32 = 0xffffffff
ASSUMPTIONS = (
    'powf returns correctly rounded binary32 L**2.5 (not proved for target libm)',
    'client pow returns ideal real result for integer truncation (not proved)',
    'tax multiplier is binary32 round-to-nearest-even(raw/100)',
    'x87 precision is 64 significant bits, round-to-nearest-even',
    '__fixunsdfdi truncates finite nonnegative binary64 to uint64',
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, bits, name):
    require(type(value) is int and 0 <= value < 1 << bits, name + ' out of domain')
    return value


def power_two(exponent):
    return Fraction(1 << exponent) if exponent >= 0 else Fraction(1, 1 << -exponent)


def round_binary(value, precision):
    """Exact rational -> normal binary significand, nearest/even; no host FPU.

    Only nonnegative finite rationals needed in this bounded experiment.
    Exponent range/subnormal emulation is unnecessary for the model's inputs.
    """
    require(type(value) in (int, Fraction) and value >= 0, 'Expected nonnegative rational')
    require(type(precision) is int and 2 <= precision <= 64, 'Invalid precision')
    value = Fraction(value)
    if not value:
        return value
    exponent = value.numerator.bit_length() - value.denominator.bit_length()
    if value < power_two(exponent):
        exponent -= 1
    unit = power_two(exponent - precision + 1)
    scaled = value / unit
    q, r = divmod(scaled.numerator, scaled.denominator)
    twice = 2 * r
    if twice > scaled.denominator or (twice == scaled.denominator and q & 1):
        q += 1
    return q * unit


def ideal_powf_value(level):
    """Correctly rounded binary32 sqrt(L**5), an explicit reference assumption."""
    uint(level, 16, 'level')
    n = level ** 5
    if not n:
        return Fraction(0)
    exponent = (n.bit_length() - 1) // 2
    unit = power_two(exponent - 23)
    square = Fraction(n) / (unit * unit)
    q = isqrt(square.numerator // square.denominator)
    # Compare sqrt(square) with q + 1/2 without approximating the root.
    left, right = 4 * square.numerator, (2 * q + 1) ** 2 * square.denominator
    if left > right or (left == right and q & 1):
        q += 1
    return q * unit


def base_from_pow_result(result):
    """Exact known post-call x87 value -> FISTP int64 -> caller's low uint32.

    The actual powf ST(0) is NOT obtained here. Invalid/negative/int64 overflow
    are deliberately rejected by this research function, not claimed server
    checks. Every ideal u16 level result fits signed int64.
    """
    require(type(result) in (int, Fraction) and 0 <= result < 1 << 63,
            'Post-pow result outside finite nonnegative int64 research domain')
    full = int(result)
    return {'truncated_int64': full, 'base_u32': full & U32,
            'base_wrapped': full > U32}


def tax_model(base, tax_raw, precision=64):
    """Conditional x87 chain: B * binary32(t/100), +.5, store f64, trunc u64.

    precision=53/24 provides sensitivity experiments, NOT target FPU detection.
    A multiplier of exactly 1 bypasses multiplication/conversion in the ELF.
    """
    uint(base, 32, 'base')
    uint(tax_raw, 8, 'tax_raw')
    require(precision in (24, 53, 64) and type(precision) is int, 'Unsupported x87 precision')
    multiplier = round_binary(Fraction(tax_raw, 100), 24)
    if multiplier == 1:
        full = base
    else:
        product = round_binary(base * multiplier, precision)
        biased = round_binary(product + Fraction(1, 2), precision)
        stored_double = round_binary(biased, 53)
        full = int(stored_double)
    return {'tax_u64': full, 'fee_u32': full & U32,
            'tax_wrapped': full > U32,
            'multiplier_numerator': multiplier.numerator,
            'multiplier_denominator': multiplier.denominator}


def conditional_case(level, tax_raw, gold=0):
    """Return labeled synthetic arithmetic only, never an actionable quote."""
    uint(level, 16, 'level')
    uint(tax_raw, 8, 'tax_raw')
    uint(gold, 32, 'gold')
    base = base_from_pow_result(ideal_powf_value(level))
    fee = tax_model(base['base_u32'], tax_raw)
    ui_full = isqrt(level ** 5)
    ui = ui_full & U32
    return {'level': level, 'tax_raw': tax_raw, 'gold': gold,
            'exact_target_fee_verified': False, 'model': 'conditional-rn-binary32-x87p64-v1',
            'ideal_client_base_full': ui_full, 'ideal_client_base_u32': ui,
            **base, **fee,
            'fee_minus_ideal_client_base': fee['fee_u32'] - ui,
            'model_client_gold_gate': gold >= ui,
            'model_server_gold_gate': gold >= fee['fee_u32']}


def classify_raw_levels():
    """All 65536 wire values; this does not assert they are valid game levels."""
    different = wrapped = zeros = 0
    first_difference = first_wrap = None
    last = None
    for level in range(65536):
        b = base_from_pow_result(ideal_powf_value(level))
        if b['base_u32'] != (isqrt(level ** 5) & U32):
            different += 1
            if first_difference is None:
                first_difference = level
        if b['base_wrapped']:
            wrapped += 1
            if first_wrap is None:
                first_wrap = level
        zeros += b['base_u32'] == 0
        last = b['truncated_int64']
    return {'raw_levels': 65536, 'first_base_difference': first_difference,
            'base_difference_count': different, 'first_base_wrap': first_wrap,
            'base_wrap_count': wrapped, 'zero_base_count': zeros,
            'max_model_pow_truncated': last, 'valid_game_level_domain_proved': False}


def classify_sample_taxes():
    """Bounded observed/historical levels × the full tax byte domain."""
    results = []
    for level in (16, 17, 35, 38):
        cases = [conditional_case(level, tax) for tax in range(256)]
        results.append({'level': level, 'taxes': 256,
                        'zero_gold_server_gate_tax_values': [c['tax_raw'] for c in cases
                                                            if c['model_server_gold_gate']],
                        'fee_differs_from_client_count': sum(c['fee_minus_ideal_client_base'] != 0
                                                              for c in cases),
                        'min_fee': min(c['fee_u32'] for c in cases),
                        'max_fee': max(c['fee_u32'] for c in cases)})
    return results


def verify_archive(full_source=False):
    raw = (FIXTURE / 'source-windows.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA256, 'T258 archive checksum differs')
    archive = json.loads(raw)
    rows = archive['windows']
    for row in rows:
        b = bytes.fromhex(row['hex'])
        require(len(b) == row['end'] - row['start'] and
                hashlib.sha256(b).hexdigest() == row['sha256'], 'Window checksum differs')
    require(hashlib.sha256(ARCHIVE_JSON.encode()).hexdigest() == ARCHIVE_SHA256,
            'T219 archive differs')
    prior = json.loads(ARCHIVE_JSON)
    # Compare every overlapping byte, rather than just trusting two checksums.
    for a in rows:
        for b in prior:
            lo, hi = max(a['start'], b['start']), min(a['end'], b['end'])
            if a['source'] == b['source'] and lo < hi:
                require(bytes.fromhex(a['hex'])[lo-a['start']:hi-a['start']] ==
                        bytes.fromhex(b['hex'])[lo-b['start']:hi-b['start']], 'T219 overlap differs')
    _, mapping = verify_level_archive()
    def read(source, address, size):
        found = [r for r in rows if r['source'] == source and r['start'] <= address
                 and address + size <= r['end']]
        require(found, 'Archive range missing')
        values = {bytes.fromhex(r['hex'])[address-r['start']:address-r['start']+size]
                  for r in found}
        require(len(values) == 1, 'Archive overlapping bytes differ')
        return values.pop()
    anchors = (
        ('server', 0x80c9650, 'c7442404000020400fb74012'),
        ('server', 0x80c966b, 'd97dee0fb745eeb40c668945ecd96decdf7dd8d96dee8b45d8'),
        ('server', 0x80c9693, '8b4b2839c877a929c1'),
        ('server', 0x80cdbac, 'dec9d905847b1208dec1dd1c24'),
        ('server', 0x804d138, 'ff2580cb1408'),
        ('server', 0x804cd68, 'ff258cca1408'),
        ('server', 0x8048134, '2f6c69622f6c642d6c696e75782e736f2e3200'),
        ('server', 0x804a3d0, '706f776600'),
        ('server', 0x804a407, '5f5f666978756e736466646900'),
        ('server', 0x804b5d6, '0300'),
        ('server', 0x804b55e, '0e00'),
        ('client', 0x481e04, '0fb78846010000'),
        ('client', 0x4fa526, 'e915750000'),
    )
    for source, address, encoded in anchors:
        expected = bytes.fromhex(encoded)
        require(read(source, address, len(expected)) == expected, 'Semantic anchor differs at ' + hex(address))
    for source, address, opcode, target in (
        ('server', 0x80c9666, 0xe8, 0x804d138),
        ('server', 0x80c968e, 0xe8, 0x80cdb70),
        ('server', 0x80cdbb9, 0xe8, 0x804cd68),
        ('client', 0x481e19, 0xe8, 0x4fa4f0),
        ('client', 0x481e1e, 0xe9, 0x4f878c),
    ):
        b = read(source, address, 5)
        require(b[0] == opcode and address + 5 + struct.unpack('<i', b[1:])[0] == target,
                'Relative transfer differs')
    # Resolve version requirements from archived ELF structures, not ASM names.
    strings = read('server', 0x8049d58, 5850)
    def string_at(offset):
        return strings[offset:strings.index(0, offset)].decode('ascii')
    needed = []
    dynamic = read('server', 0x814c500, 248)
    for offset in range(0, len(dynamic), 8):
        tag, value = struct.unpack_from('<II', dynamic, offset)
        if tag == 1:
            needed.append(string_at(value))
    versions = {}
    verneed = read('server', 0x804b710, 400)
    offset = 0
    while True:
        _, count, library, aux, next_record = struct.unpack_from('<HHIII', verneed, offset)
        position = offset + aux
        for _ in range(count):
            _, _, index, name, next_aux = struct.unpack_from('<IHHII', verneed, position)
            versions[index] = (string_at(library), string_at(name))
            position += next_aux
        if not next_record:
            break
        offset += next_record
    dependencies = {}
    rels = read('server', 0x804bd40, 1712)
    for name, sym, va, version_va, got, expected in (
        ('powf', 210, 0x8049388, 0x804b5d6, 0x814cb80, ('libm.so.6', 'GLIBC_2.0')),
        ('__fixunsdfdi', 150, 0x8048fc8, 0x804b55e, 0x814ca8c, ('libgcc_s.so.1', 'GCC_3.0')),
    ):
        entry = struct.unpack('<IIIBBH', read('server', va, 16))
        require(string_at(entry[0]) == name and entry[-1] == 0, 'Undefined import differs')
        version, = struct.unpack('<H', read('server', version_va, 2))
        require(versions[version] == expected and expected[0] in needed, 'Import version differs')
        matches = [(address, info & 255) for address, info in struct.iter_unpack('<II', rels)
                   if info >> 8 == sym]
        require(matches == [(got, 7)], 'R_386_JUMP_SLOT differs')
        dependencies[name] = {'soname': expected[0], 'symbol_version': expected[1],
                              'resolved_runtime_path_verified': False}
    sources_checked = 0
    if full_source:
        for name, source in archive['sources'].items():
            b = Path(source['path']).read_bytes()
            require(len(b) == source['size'] and hashlib.sha256(b).hexdigest() == source['sha256'],
                    'Fixed original source differs: ' + name)
            sources_checked += 1
            for row in rows:
                if name == row['source']:
                    require(virtual_read(b, row['start'], row['end']-row['start']).hex() == row['hex'],
                            'Original window differs')
    return {'windows': len(rows), 'bytes': sum(r['end']-r['start'] for r in rows),
            'anchors': len(anchors), 'transfers': 5, 'level_record_offset': mapping['record_offset'],
            'full_sources_checked': sources_checked, 'exact_target_fee_verified': False,
            'import_requirements': dependencies}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    parser.add_argument('--classify-u16', action='store_true', help='Classify all wire levels under model assumptions')
    args = parser.parse_args(argv)
    result = {'evidence': verify_archive(args.full_source), 'assumptions': ASSUMPTIONS,
              'cases': [conditional_case(l, t) for l in (16, 17, 35, 38) for t in (0, 1, 99, 100, 101, 255)],
              'sample_tax_classification': classify_sample_taxes()}
    if args.classify_u16:
        result['raw_level_classification'] = classify_raw_levels()
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

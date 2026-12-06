#!/usr/bin/env python3
"""T223 finite level mapping; archive-only by default, never computes prices.

Only --full-source reads the four fixed EXE/ELF/ASM files from T213.
No game, network, configuration, SQL, cache or file writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from verify_starter_source_archive import load_archive, window_reader, SOURCES, require
from research_pet_revive_service import ARCHIVE_JSON, ARCHIVE_SHA256
from research_inventory import virtual_read

# Additional fixed client windows: packet reader, 67 stub, final level store.
# T213 already preserves 41d360..41d4c2 (including the record35 load).
WINDOWS = (
    (0x402ef0, 0x402f33,
     '83ec7ca13ce452008b8c248000000033c45657898424800000006a788d44240c50e84ae8040083ec788bfcb91e0000008db42480000000f3a5b970178900e82da40100',
     'c599e06bd9c6cf69ae8cf9e3164d276305f019c266c6c4694b2cf505f4a3af50'),
    (0x414984, 0x41498e, '68b05d5300e862e5feff',
     'a7e967b243838b52d621c242ef7841c5724a91e732a1300fb23dc904dace8cb4'),
    (0x41d4c2, 0x41d4cb, '6a0066899546010000',
     '617961e2d602849b3257a5c0a960219a0ea530b21757f728c42f3b9b1268efed'),
)


def verify_mapping(read):
    anchors = (
        ('client', 0x402f0a, '6a788d44240c50'),  # Read 120 bytes.
        ('client', 0x402f16, '83ec788bfcb91e0000008db42480000000f3a5'),
        ('client', 0x41d373, 'b91e0000008db424900100008d7c2410'),
        ('client', 0x41d38a, 'f3a5'),  # Copy to esp+10; record offset base.
        ('client', 0x41d49c, '668b4c2431'),  # record33 -> cx.
        ('client', 0x41d4b7, '66898d44010000'),  # cx -> object144, not level.
        ('client', 0x41d4a7, '668b542433'),  # record35 -> dx.
        ('client', 0x41d4c2, '6a0066899546010000'),  # dx -> object146.
        ('server', 0x809528b, '0fb7462e'),  # H+2e -> ax.
        ('server', 0x809529b, '66894323'),  # ax -> record35.
        ('client', 0x481e00, '8b4424040fb78846010000'),  # Price reads object146.
    )
    for source, address, encoded in anchors:
        raw = bytes.fromhex(encoded)
        require(read(source, address, len(raw)) == raw, 'Level mapping anchor differs')
    for address, target in ((0x414989, 0x402ef0), (0x402f11, 0x451760),
                            (0x402f2e, 0x41d360)):
        raw = read('client', address, 5)
        require(raw[0] == 0xe8 and address + 5 + struct.unpack('<i', raw[1:])[0] == target,
                'Level reader call differs')
    return {'record_offset': 0x33 - 0x10, 'width': 2, 'byte_order': 'little',
            'client_object_offset': 0x146, 'server_object_offset': 0x2e,
            'semantic_anchors': len(anchors), 'direct_calls': 3}


def verify_archive():
    archive, _ = load_archive()
    windows = {(r['source'], r['va'], r['end_exclusive']): bytes.fromhex(r['hex'])
               for r in archive['windows']}
    for lo, hi, encoded, digest in WINDOWS:
        raw = bytes.fromhex(encoded)
        require(len(raw) == hi - lo and hashlib.sha256(raw).hexdigest() == digest,
                'Additional level window differs')
        windows['client', lo, hi] = raw
    require(hashlib.sha256(ARCHIVE_JSON.encode()).hexdigest() == ARCHIVE_SHA256,
            'T219 archive differs')
    price = [r for r in json.loads(ARCHIVE_JSON)
             if r['source'] == 'client' and r['start'] == 0x481e00]
    require(len(price) == 1 and price[0]['end'] == 0x481e23, 'Price window differs')
    raw = bytes.fromhex(price[0]['hex'])
    require(hashlib.sha256(raw).hexdigest() ==
            'a6c1572e229a0e72815915c6862647c48c14f8c58ca7631331b75ac154a125cf',
            'Price window checksum differs')
    windows['client', 0x481e00, 0x481e23] = raw
    report = verify_mapping(window_reader(windows))
    return windows, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args(argv)
    windows, report = verify_archive()
    checked = 0
    if args.full_source:
        for name in ('client', 'client_asm', 'server', 'server_asm'):
            raw = Path(SOURCES[name]['path']).read_bytes()
            require(len(raw) == SOURCES[name]['size'] and
                    hashlib.sha256(raw).hexdigest() == SOURCES[name]['sha256'],
                    'Fixed original source differs: ' + name)
            checked += 1
            for (source, lo, hi), expected in windows.items():
                if name == source:
                    require(virtual_read(raw, lo, hi - lo) == expected,
                            'Original window differs')
    report.update(status='PASS', mode='full-source' if args.full_source else 'archive-only',
                  additional_windows=len(WINDOWS), additional_bytes=86,
                  original_sources_reauthenticated=checked,
                  price_or_level_update_or_live_verified=False)
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()

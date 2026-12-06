#!/usr/bin/env python3
"""T215 bounded 67/6E/A4 state-alias proof. Default reads only this archive.

--full-source authenticates the two exact historical client files, then compares
the bounded windows. No gateway import, network, binary execution or writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ARCHIVE = Path(__file__).resolve().parents[1] / 'tests/fixtures/pet-state-alias-evidence.json'
ARCHIVE_SHA = '7ca96f9ade1088f48b0f208075d41133f51cd5d054bb28d53abf381b2aac25f0'
MAX_BYTES = 20000
SOURCES = {
    'client': {'path': '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe',
               'sha256': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
               'size': 1306624},
    'client_asm': {'path': '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt',
                   'sha256': 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e',
                   'size': 9761426},
}
MAPPING = {'va_start': 0x401000, 'file_offset': 0x1000, 'file_size': 1155072}
WINDOWS = (
    (0x402ef0, 0x402f33, 'c599e06bd9c6cf69ae8cf9e3164d276305f019c266c6c4694b2cf505f4a3af50'),
    (0x41d360, 0x41d4c2, '918c5dc0417eac862e642e546a7e906615e1598622bbd31892a9d421b277fcf2'),
    (0x414018, 0x41403e, '17024a7e5d964bf92ea0130451f19d6555bab18091e5d0bd6d843b9a9d22beba'),
    (0x41bfb0, 0x41bfcc, '6b4030c33c7cd4479668373b292a8cac4dd061cf9d519eac323f90f6211fb463'),
    (0x41c060, 0x41c085, '969a60831f3914d3615a146f4e474e23c942e7ecf9ccbff953f7ecc28195ee73'),
    (0x42d2a0, 0x42d2b5, '0b72ed20d8d4eb505b30c3f775c46968ca1aaa8ed5d56dba695475383cadb6a1'),
    (0x42d34d, 0x42d3a6, 'edf313824286e6f5e71da5f1c9e7783f778d3201fd3e6fd2bc20ea6c186c5c00'),
    (0x42ce40, 0x42cebd, 'bd57f8ebb2594b1157c9c0ab5c9fa5bea7c854794ae390b9f577f2cfb3582c6b'),
    (0x40d1c0, 0x40d22b, 'c32b8b1372e56f4a71914fda2e0719f58d0db2a8d4303f04fc1007fc5c0c63c8'),
    (0x40db97, 0x40dbbc, '860554c0084ee1c0bebc2307cf63e97f7f009d0afd22e2f8bfe722932a8c6d69'),
    (0x40dc74, 0x40dcb5, 'fff6f69179d43af29e790218ca26f5e62d80045ffa378ee994488d691a730ee8'),
    (0x4140db, 0x4140ff, 'c134db349c724b056b7d28685e1a6d96acacdff2b8cb77808b95b2c99db8a8e1'),
    (0x413cb8, 0x413cc6, '8aa8645a9d802ff0bf41f247eee03f064233e920335a4cb64943da3257411c87'),
    (0x404200, 0x404236, '6da0608c85d040561799afd31d6b0cde4f312985d4294b0d54f6f0d81c536592'),
    (0x4149de, 0x4149ed, '40c19afabc3550557dbd7d29c5e9e324cd397f947b6f4d90cf2fb10851924557'),
    (0x415092, 0x415093, '4e07408562bedb8b60ce05c1decfe3ad16b72230967de01f640b7e4729b49fce'),
    (0x414f08, 0x414f0c, 'c0f97a366db9131504111baada76d353e339e0f4f011763fa1a79ace9d02ea87'),
)
CALLS = ((0x402f2e, 0x41d360), (0x41402a, 0x413d70),
         (0x414039, 0x41bf90), (0x41c07d, 0x42d2a0),
         (0x42d36a, 0x40d1c0), (0x42d39f, 0x42ce40),
         (0x40dc95, 0x40d1c0), (0x4149e3, 0x40db60),
         (0x4140fa, 0x413d70))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reader(rows):
    def read(address, length):
        values = [bytes.fromhex(row['hex'])[address-row['va']:address-row['va']+length]
                  for row in rows if row['va'] <= address and
                  address + length <= row['end_exclusive']]
        require(len(values) == 1, 'Missing or ambiguous byte range')
        return values[0]
    return read


def verify_semantics(read):
    for address, target in CALLS:
        raw = read(address, 5)
        require(raw[0] == 0xe8 and address + 5 + struct.unpack('<i', raw[1:])[0] == target,
                'Direct call differs')
    index = read(0x415024 + 0x6e, 1)[0]
    require(index == 51 and struct.unpack('<I', read(0x414e3c + 4*index, 4))[0] == 0x4149de,
            '6E dispatch differs')
    # These independent instruction pins cover pointer/owner/slot arguments,
    # map value storage/load and the three writes of the same state byte.
    anchors = (
        (0x402f29, 'b970178900'),  # owner base passed to record parser
        (0x41d394, '0fb644241169c0f80100008dac1868560000'),
        (0x41d3ac, '0fb64c241169c9f80100008dac19505c0000'),
        (0x41d487, '8a54242e'), (0x41d4a1, '889508010000'),
        (0x414018, '0fb674241069f6f8010000578d8ed86d8900'),
        (0x414034, 'b970178900'),
        (0x41bfb0, '8bf90fb6c38bc869c9f80100000fb794394a5700008db43968560000'),
        (0x41c071, '33c9668b0d64895400565351'),
        (0x42d2b2, '8b5d10'),
        (0x42d34d, '0fb67d0c8d3c7f8d5508c1e702528d4424188d8f9cc79e0150894c2418'),
        (0x42d392, '8d4d082401518b4c2414884359'), (0x42d3a4, '8918'),
        (0x42cea5, '8b005e83c010'), (0x42ceb2, '5e8d4210'),
        (0x40d1d5, '668b376639700c'),  # u16 owner key at tree node+c
        (0x40dba3, '8b4c240c668bc181e1ff1f000066c1e80d'),
        (0x40dc74, '3c020f87c60000000fb6c08d3c408d442418508d4c2420c1e702518d8f9cc79e01'),
        (0x40dca8, '8b56108a44240e888208010000'),
        (0x413cb8, '8a97080100008bcf889608010000'),
        (0x4140db, '8db7d86d89008bce'),
        (0x4140e8, '0fb64c241069c9f80100005681c1c0738900'),
        (0x404212, '668b8838758900668b903a758900c680c8748900006689883475890066899036758900'),
    )
    for address, encoded in anchors:
        raw = bytes.fromhex(encoded)
        require(read(address, len(raw)) == raw, f'Alias instruction differs at {address:08x}')
    require(0x891770 + 0x5668 == 0x896dd8 and
            0x891770 + 0x5c50 == 0x8973c0 and 0x8973c0 + 0x108 == 0x8974c8,
            'Owner array/state address relationship differs')
    return {'direct_calls': len(CALLS), 'instruction_anchors': len(anchors)}


def verify_contents(archive):
    require(set(archive) == {'schema', 'scope', 'sources', 'mapping', 'windows'} and
            archive['schema'] == 'lrmm-pet-state-alias-v1', 'Invalid archive schema')
    require(archive['sources'] == SOURCES and archive['mapping'] == MAPPING,
            'Source or mapping differs')
    rows = archive['windows']
    require(len(rows) == len(WINDOWS), 'Window inventory differs')
    for row, (start, end, digest) in zip(rows, WINDOWS):
        require(set(row) == {'va', 'end_exclusive', 'file_offset', 'sha256', 'hex'} and
                (row['va'], row['end_exclusive'], row['sha256']) == (start, end, digest),
                'Window pin differs')
        raw = bytes.fromhex(row['hex'])
        require(len(raw) == end-start and sha(raw) == digest, 'Window bytes differ')
        require(row['file_offset'] == start - MAPPING['va_start'] + MAPPING['file_offset'] and
                MAPPING['va_start'] <= start < end <= MAPPING['va_start'] + MAPPING['file_size'],
                'Window mapping differs')
    return {**verify_semantics(reader(rows)), 'windows': len(rows),
            'window_bytes': sum(end-start for start, end, _ in WINDOWS)}


def verify(path=ARCHIVE, full_source=False):
    require(path.stat().st_size <= MAX_BYTES, 'Archive over budget')
    raw = path.read_bytes()
    require(sha(raw) == ARCHIVE_SHA, 'Archive SHA differs')
    archive = json.loads(raw)
    result = verify_contents(archive)
    if full_source:
        originals = {}
        for name, source in SOURCES.items():
            data = Path(source['path']).read_bytes()
            require(len(data) == source['size'] and sha(data) == source['sha256'], 'Original differs')
            originals[name] = data
        binary = originals['client']
        for row in archive['windows']:
            offset = row['file_offset']
            require(binary[offset:offset + row['end_exclusive']-row['va']].hex() == row['hex'],
                    'Original window differs')
    return {**result, 'status': 'PASS', 'mode': 'full-source' if full_source else 'archive-only',
            'archive_sha256': ARCHIVE_SHA, 'original_sources_reauthenticated': 2 if full_source else 0,
            'live_or_deployment_or_persistence_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    print(json.dumps(verify(full_source=args.full_source), indent=2))


if __name__ == '__main__':
    main()

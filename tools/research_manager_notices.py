#!/usr/bin/env python3
"""T153 bounded static Manager 09 archive; no network, SQL or target execution.

Default validates embedded instruction windows without reading source artifacts.
--full-source reads exactly one fixed Ext3Snapshot member (plus its path metadata),
validates its fixed SHA and all windows; no config or other image file is opened.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from research_character_creation import Ext3Snapshot, IMAGE, MANAGER_MEMBER
from research_inventory import virtual_read

MANAGER_SHA = '74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8'
ANCHORS = {'0x805ab80': '5589e557565381ec4c1000000fb7450c8b7508668985c6efffffe8b1cd01008d85e8f7ffff890424e8331803008d85e8f7ffffc744240409000000890424e8bd0e03000fb605a1043d08894424048d85e8f7ffff890424e8a40e03008d85dcef', '0x805ac00': '8b421480b870010000018914246683dbffe8021bffff3985d0efffff89c275e06685db8b460c66899dceefffff0f848201000089c68d85', '0x805ac6e': '6681bdceefffff58020f870e0100000fb79dceefffff31c066c785ceefffff0000894424048d85dcefffff890424e8df0d03000fb7db8d85dcefffff899dc8efffff895c2404890424e8b4150300', '0x805acd2': '8b431480b8700100000074410fb74020894424048d85dcefffff890424e87c1503008b46140fb68070010000894424048d85dcefffff890424e8700d030083c70139bdc8efffff0f84', '0x805ad31': '8d85dcefffff894424040fb785c6efffff890424e8668d0200891c24e8c619ffff6683bdceefffff0089c60f85d3feffff8d85dcefffff890424e8101603008d85e8f7ffff890424e80216030081c44c10000031c05b5e5f5dc36681adceefffff58027413b801000000bb58020000e9eafeffff89f3eb8831c0bb58020000e9dafeffff', '0x805adee': '8d85dcefffffc744240400000000890424e87c0c03008d85dcefffffc744240400000000890424e8561403008d85dcefffff894424040fb785c6efffff890424e87d8c0200', '0x807be06': 'c744240402000000893424e86afc00000fb6851beeffff89342489442404e857fc0000', '0x807be69': '897424048b8d10eeffff890c24e8357c0000c70424ec845a08e80107fdff8b8510eeffffc7042404003d0889442404e8e3ecfdffc70424ec845a08e8af04fdff893424e8', '0x8082eb5': 'c744240402000000893424e8bb8b00000fb7db895c2404893424e89c93000069c3880700008934248b8064083d0889442404e864930000893424e80c4fffff', '0x8082c76': 'c744240403000000893424e8fa8d00000fb60578ad630889342489442404e8e78d0000', '0x8082d17': '0fb7c789742404890424e88a0d0000', '0x8083e46': '891424e842f0ffffe984feffff891424e8f5edffff', '0x80863f2': '8bb568ffffffbf45260c08b907000000fcf3a6753c8d841d75ffffffc744240c00000000c74424080a000000c744240400000000890424e85a5dfcffa2a1043d08', '0x80c2645': '474d535f4e554d', '0x808ba80': '5589e58b4d08538b550c0fb7010fb7d883c00188540b066689015b5dc3', '0x808c270': '5589e583ec048b45088b550c0fb708668954080666830002c9c3', '0x8083ab0': '5589e55383ec148b5d0c8b450866898308080000e89f8cfcff891c240fb6c089442404e8687f0000891c24e8b0870000c704242c845a08e89c8afcff895c2404c7042430ad6308e844bcfcffc745082c845a0883c4145b5de94b88fcff', '0x8086e20': '5589e583ec08e8250bffffeb188d7600c7042401000000e80c54fcff8d742600e8abb0ffffa12cc51c08890424e8de0ffdff84c074dac931c0', '0x8088600': 'c7442408206e0808c744240400000000c7042420845a08e8ec3ffcff', '0x8088a68': 'e8f3c1ffffe81ebeffffe849b2ffffe884bbffff8d742600e84bc2ffff'}
ARCHIVE_SHA = '0603f189edf128ec9b1dea3e6c1aac8309220c9acf4a7a2a5b607d3f9c2ba326'


def require(value):
    if not value:
        raise ValueError('T153 static evidence differs')


def read(address, size):
    for start, encoded in ANCHORS.items():
        base, data = int(start, 16), bytes.fromhex(encoded)
        if base <= address and address + size <= base + len(data):
            return data[address - base:address - base + size]
    raise ValueError('T153 address outside archive')


def target(address):
    require(read(address, 1) == b'\xe8')
    return address + 5 + struct.unpack('<i', read(address + 1, 4))[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args(argv)
    require(hashlib.sha256(json.dumps(ANCHORS, sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest() == ARCHIVE_SHA)
    require(read(0x805abb3, 8) == bytes.fromhex('c744240409000000'))
    require(read(0x805abc3, 7) == bytes.fromhex('0fb605a1043d08'))
    require(read(0x80c2645, 7) == b'GMS_NUM')
    require(read(0x808642e, 5) == bytes.fromhex('a2a1043d08'))
    require(read(0x805ac6e, 9) == bytes.fromhex('6681bdceefffff5802'))
    require(read(0x805ad96, 10) == bytes.fromhex('b801000000bb58020000'))
    require(read(0x805adf4, 8) == bytes.fromhex('c744240400000000'))
    require(read(0x805ae0a, 8) == bytes.fromhex('c744240400000000'))
    require(read(0x807be06, 8) == bytes.fromhex('c744240402000000'))
    require(target(0x807be76) == 0x8083ab0)
    require(target(0x807be98) == 0x805ab80)
    require(target(0x8083e49) == 0x8082e90)
    require(target(0x8083e56) == 0x8082c50)
    require(target(0x8082eef) == 0x8077e00)
    require(target(0x8082d21) == 0x8083ab0)
    checked = 0
    if args.full_source:
        snapshot = Ext3Snapshot(IMAGE)
        try:
            manager = snapshot.file(MANAGER_MEMBER)
        finally:
            snapshot.handle.close()
        require(hashlib.sha256(manager).hexdigest() == MANAGER_SHA)
        for address, encoded in ANCHORS.items():
            expected = bytes.fromhex(encoded)
            require(virtual_read(manager, int(address, 16), len(expected)) == expected)
            checked += 1
    print(json.dumps({'status': 'passed', 'mode': 'full-source' if args.full_source else 'archive-only',
                      'manager_sha256': MANAGER_SHA, 'archive_sha256': ARCHIVE_SHA,
                      'archive_windows': len(ANCHORS), 'source_windows_checked': checked,
                      'opcode': 9, 'generator': 'CGuildManager::GuildMark_List(unsigned short)',
                      'marker_source': 'GMS_NUM low u8', 'more_values': [0, 1],
                      'maximum_records_per_packet': 600, 'exact_body_length': '5 + 3 * count',
                      'empty_body_length': 5, 'entries': ['guild_id:u16LE', 'mark_value:u8'],
                      'generated_after_02_enqueue': True,
                      'absolute_09_before_03_order_proven': False,
                      'client_new_source_read': False, 'network_or_sql': False,
                      'target_execution': False}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

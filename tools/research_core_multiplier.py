#!/usr/bin/env python3
"""T033 finite offline audit; default archive-only. Never accesses a service.
Explicit sources must be offline local copies. No subprocess/network/file writes.
No credential output: only one CORE_RATE line and bounded machine-code literals.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

ARCHIVE = {'server_sha256': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
 'server_original': '/root/mm2/server/zs1/ZoneServer',
 'server_copy': '/private/tmp/lrmm-growth.eTFN7n/ZoneServer',
 'asm_original': '/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm',
 'asm_sha256': 'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea',
 'image_original': '/Users/jun/Documents/lrmm/server-test/run/root-read.raw',
 'config_path': '/root/mm2/server/zs1/zs.cfg',
 'config_sha256': '9727ca07569f1dc62d3c5a28aa26f55b537f417cc5990e48bfef839de7431d5c',
 'config_offset': 163,
 'config_hex': '434f52455f524154453d313030',
 'missing_event_path': '/root/mm2/server/zs1/event.cfg',
 'direct_references': {'write': ['0x0808a2b8',
                                 '0x0808a5b3',
                                 '0x0808dc65',
                                 '0x080e4382',
                                 '0x080e8984'],
                       'read': ['0x080c5292', '0x080e4310', '0x080ea388', '0x080ea3c3']},
 'anchors': [{'va': '0x0814cc30',
              'offset': 1068080,
              'hex': '0000803f',
              'note': 'CORE_DROP_RATE ELF initial float32 1.0'},
             {'va': '0x080e800c',
              'offset': 655372,
              'hex': 'c7442404acb41208c70424e3f21208e8c84af6ff',
              'note': 'LoadMyInfo fopen relative zs.cfg in rt mode'},
             {'va': '0x080e8956',
              'offset': 657750,
              'hex': 'bf02cd1208b909000000fcf3a6753d',
              'note': 'LoadMyInfo compares CORE_RATE'},
             {'va': '0x080e8965',
              'offset': 657765,
              'hex': '8d841d75ffffffc744240800000000c744240400000000890424e8c441f6ffd91d30cc1408',
              'note': 'strtod then fstp global; no percent division'},
             {'va': '0x08089044',
              'offset': 266308,
              'hex': 'c7442404acb41208c7042483cc1208e8903afcff',
              'note': 'EventLoad fopen relative event.cfg'},
             {'va': '0x08088ff7',
              'offset': 266231,
              'hex': 'c743500000803f',
              'note': 'event row0 core default 1.0'},
             {'va': '0x08089ac1',
              'offset': 268993,
              'hex': 'bf02cd1208b909000000fcf3a6757a',
              'note': 'EventLoad compares CORE_RATE'},
             {'va': '0x08089af5',
              'offset': 269045,
              'hex': '69db8c000000e84830fcffd99c2bece3ffff',
              'note': 'parse event multiplier into temporary row +0x58'},
             {'va': '0x08089343',
              'offset': 267075,
              'hex': '698570e3ffff8c0000008d9d94e3ffff8db0008d240801c3',
              'note': 'event row temporary and destination bases'},
             {'va': '0x08089175',
              'offset': 266613,
              'hex': '8b4358894658',
              'note': 'copy event row +0x58'},
             {'va': '0x0808a2a8',
              'offset': 271016,
              'hex': '690570a824088c0000008b90588d2408891530cc1408',
              'note': 'write event table core to global'},
             {'va': '0x0808a598',
              'offset': 271768,
              'hex': '69de8c0000008d8b088d24088b4150894dcc8d8b048d2408894dc4a330cc1408',
              'note': 'write selected event core to global'},
             {'va': '0x0808a4eb',
              'offset': 271595,
              'hex': 'e820eaffff84c00f8560fbffff',
              'note': 'periodic EventLoad call and success guard'},
             {'va': '0x0808a782',
              'offset': 272258,
              'hex': 'e899f8ffff',
              'note': 'GameProc calls Event_Change_Rate'},
             {'va': '0x0808dc53',
              'offset': 285779,
              'hex': 'd99d50deffffd98550deffff8d9d6cfeffffd91530cc1408',
              'note': 'GMS command writes global'},
             {'va': '0x080e4382',
              'offset': 639874,
              'hex': 'd91d30cc1408',
              'note': 'command chat writes global'},
             {'va': '0x080e4310',
              'offset': 639760,
              'hex': 'd90530cc1408dd5c2408c744240467ea1208890424e8',
              'note': 'command chat reads global for display'},
             {'va': '0x080e37c5',
              'offset': 636869,
              'hex': '80f9110fb654107877210fb6c13a902cec12087216',
              'note': 'command privilege guard'},
             {'va': '0x080c5292',
              'offset': 512658,
              'hex': 'd80d30cc1408',
              'note': 'DropCore multiplies by global'},
             {'va': '0x080ea388',
              'offset': 664456,
              'hex': 'd90530cc1408dd5c2404c7042400f91208e80a28f6ff',
              'note': 'Init prints core rate'},
             {'va': '0x080ea3c3',
              'offset': 664515,
              'hex': 'd90530cc1408dd5c240c89442404c744240800f91208c7042400b02508e84bf8f7ff',
              'note': 'Init logs core rate'},
             {'va': '0x08087f08',
              'offset': 261896,
              'hex': 'c7442404b5000000891c24e8b8480400',
              'note': 'event announcement opcode B5'},
             {'va': '0x08088237',
              'offset': 262711,
              'hex': 'd946588d9df4feffffd9bdb2beffff0fb785b2beffffb40c668985b0beffffd9adb0beffffdb5c2410',
              'note': 'event announcement truncates row core float to integer'},
             {'va': '0x0808828c',
              'offset': 262796,
              'hex': '89542404891c24e8e041fcff8d85caceffff895c2404890424e846510400',
              'note': 'announcement formats configurable text then AddString'},
             {'va': '0x080c52cc',
              'offset': 512716,
              'hex': '0fb79964af010089c66685db757b',
              'note': 'role field +1af64 zero test'},
             {'va': '0x0812f2e3',
              'offset': 946915,
              'hex': '7a732e63666700',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812cc83',
              'offset': 937091,
              'hex': '6576656e742e63666700',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812b4ac',
              'offset': 930988,
              'hex': '727400',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812cd02',
              'offset': 937218,
              'hex': '434f52455f5241544500',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812f900',
              'offset': 948480,
              'hex': '0a0a5b495d20536572766572204f5020436f6e7374203a20436f72652044726f702025662c204974656d2044726f702025662c204d6f6e65792044726f702025662c204578702044726f70202566200a0a2000',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812cbf8',
              'offset': 936952,
              'hex': '5b494e464f5d2052617465496e666f2020436f72653a252e31662c204578703a252e31662c2047503a252e31662c204974656d3a252e3166200a00',
              'note': 'referenced non-secret literal'},
             {'va': '0x0812ea67',
              'offset': 944743,
              'hex': '436f7265203a20252e316600',
              'note': 'referenced non-secret literal'}]}
ARCHIVE_SHA256 = 'a5a568bf797de8b400acde7d6c63f762cc5dfb3669e9459418784974c6d75cc7'

class Ext3Snapshot:
    """Read only raw ext3 partition, bounded direct/single-indirect files."""
    def __init__(self, path):
        self.handle = path.open('rb', buffering=0)
        sb = self.read(1024, 1024)
        check(struct.unpack_from('<H', sb, 56)[0] == 0xef53, 'not a raw ext3 partition')
        self.block_size = 1024 << struct.unpack_from('<I', sb, 24)[0]
        check(self.block_size in (1024, 2048, 4096), 'unsupported block size')
        self.group_table = (1 + struct.unpack_from('<I', sb, 20)[0]) * self.block_size
        self.inodes_per_group = struct.unpack_from('<I', sb, 40)[0]
        self.inode_size = struct.unpack_from('<H', sb, 88)[0]

    def read(self, offset, size):
        check(0 <= size <= 4 * 1024 * 1024, 'read exceeds cap')
        self.handle.seek(offset)
        result = self.handle.read(size)
        check(len(result) == size, 'short image read')
        return result

    def block(self, index):
        return self.read(index * self.block_size, self.block_size) if index else bytes(self.block_size)

    def content(self, index):
        group, at = divmod(index - 1, self.inodes_per_group)
        desc = self.read(self.group_table + group * 32, 32)
        inode = self.read(struct.unpack_from('<I', desc, 8)[0] * self.block_size + at * self.inode_size, self.inode_size)
        size = struct.unpack_from('<I', inode, 4)[0]
        check(size <= 4 * 1024 * 1024, 'file exceeds cap')
        blocks = struct.unpack_from('<15I', inode, 40)
        result = bytearray()
        for entry in range((size + self.block_size - 1) // self.block_size):
            check(entry < 12 + self.block_size // 4, 'double indirect unsupported')
            index = blocks[entry] if entry < 12 else struct.unpack_from('<I', self.block(blocks[12]), 4 * (entry - 12))[0]
            result.extend(self.block(index))
        return bytes(result[:size])

    def file(self, path):
        parent = 2
        for name in path.strip('/').encode().split(b'/'):
            data, offset = self.content(parent), 0
            while offset < len(data):
                child, size, length, _ = struct.unpack_from('<IHBB', data, offset)
                check(size >= 8 and offset + size <= len(data), 'bad directory')
                if child and data[offset + 8:offset + 8 + length] == name:
                    parent = child
                    break
                offset += size
            else:
                raise ValueError('required snapshot member missing')
        return self.content(parent)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def finite_file(path, maximum):
    check(path.is_file() and path.stat().st_size <= maximum, 'source not a bounded regular file')
    return path.read_bytes()


def verify_server(data):
    check(hashlib.sha256(data).hexdigest() == ARCHIVE['server_sha256'], 'server SHA mismatch')
    check(data[:6] == b'\x7fELF\x01\x01', 'expected ELF32 little endian')
    phoff = struct.unpack_from('<I', data, 28)[0]
    size, count = struct.unpack_from('<HH', data, 42)
    check(size == 32 and count <= 32, 'unexpected program headers')
    segments = [struct.unpack_from('<8I', data, phoff + size * i) for i in range(count)]
    for a in ARCHIVE['anchors']:
        va, raw = int(a['va'], 16), bytes.fromhex(a['hex'])
        mapped = [o + va - v for typ, o, v, _, fs, *_ in segments
                  if typ == 1 and v <= va and va + len(raw) <= v + fs]
        check(mapped == [a['offset']], 'ELF VA mapping mismatch: ' + a['va'])
        check(data[a['offset']:a['offset'] + len(raw)] == raw, 'anchor mismatch: ' + a['va'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, help='same-SHA offline ELF copy')
    parser.add_argument('--server-asm', type=Path, help='same-SHA offline disassembly; optional xref replay')
    parser.add_argument('--root-image', type=Path, help='OFFLINE raw ext3 snapshot, never a live VM disk')
    args = parser.parse_args()
    digest = hashlib.sha256(json.dumps(ARCHIVE, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    check(digest == ARCHIVE_SHA256, 'archive digest mismatch')
    check(struct.unpack('<f', bytes.fromhex(ARCHIVE['anchors'][0]['hex']))[0] == 1.0, 'ELF initial multiplier')
    check(bytes.fromhex(ARCHIVE['config_hex']) == b'CORE_RATE=100', 'archived config key')
    check(len(ARCHIVE['direct_references']['write']) == 5, 'write inventory')
    verified = []
    if args.server:
        verify_server(finite_file(args.server, 8 * 1024 * 1024))
        verified.append('server SHA + ELF VA mapping + all machine anchors')
    if args.server_asm:
        data = finite_file(args.server_asm, 32 * 1024 * 1024)
        check(hashlib.sha256(data).hexdigest() == ARCHIVE['asm_sha256'], 'asm SHA mismatch')
        refs = sorted('0x' + m.group(1).decode().zfill(8) for m in re.finditer(
            rb'^\s*([0-9a-f]+):[^\n]*\[0x814cc30\]', data, re.M))
        expected = sorted(sum(ARCHIVE['direct_references'].values(), []))
        check(refs == expected, 'direct xref inventory mismatch')
        verified.append('disassembly SHA + exact 9 direct-reference sites')
    if args.root_image:
        check(args.root_image.is_file(), 'snapshot must be a regular offline file')
        snap = Ext3Snapshot(args.root_image)
        try:
            data = snap.file(ARCHIVE['server_original'])
            verify_server(data)
            data = snap.file(ARCHIVE['config_path'])
            check(hashlib.sha256(data).hexdigest() == ARCHIVE['config_sha256'], 'config SHA mismatch')
            raw = bytes.fromhex(ARCHIVE['config_hex']); offset = ARCHIVE['config_offset']
            check(data[offset:offset + len(raw)] == raw, 'config line mismatch')
            try:
                snap.file(ARCHIVE['missing_event_path'])
            except ValueError as exc:
                check(str(exc) == 'required snapshot member missing', 'unexpected event read error')
            else:
                raise ValueError('event.cfg unexpectedly present in snapshot')
        finally:
            snap.handle.close()
        verified.append('snapshot server + config SHA/anchors; zs1 event.cfg absent')
    print(json.dumps({'status': 'PASS', 'mode': 'source-verified' if verified else 'archive-only',
                      'verified_sources': verified, 'archive_sha256': digest,
                      'anchors': len(ARCHIVE['anchors']), 'ELF_initial_multiplier': 1.0,
                      'offline_config_CORE_RATE': 100, 'live_multiplier': 'UNKNOWN',
                      'live_service_access': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""T102 pinned offline split/merge evidence. Reads named binaries/SCT only.

No config, account database, SQL, network, game request, or output-file writes.
This validates source anchors, not a live transaction or a Windows UI run.
"""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read

ANCHORS = {
    'client': {
        0x48b9d8: '6a2ab948ce9e01e87c23fcff',
        0x48ba94: '6883000000',
        0x48baed: '6883000000',
        0x48defd: '6883000000',
    },
    'server': {
        0x80a6d57: '66837dca008d7426000f8449feffff0fb75210663955ca668955cc0f8637feffff',
        0x80a6d78: '663b75ca0f8748fdffff0fb7c20fb755ca0fb7ce29ca39d00f8f34fdffff0fb74dcc8b55',
        0x80a6da3: '668942100fb741106629f06685c0668941100f85fffcffffc683bc8a010000',
        0x8064e0f: '8b4304c7460c00000000c7461000000000',
        0x80565a5: '8b430c8b53108941048b4304895108',
        0x80a6a78: '8b431c89411c8b4320894120',
    },
}
SCT_HASHES = {
    'item.sct': '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323',
    'h002.sct': '58a354a3945fa85f65d4f43583c8ec775468c4a1dc8f03c15615550165b1e8da',
    'gamemessage.sct': 'e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in [('client', CLIENT), ('server', SERVER),
                          ('client-asm', CLIENT_ASM), ('server-asm', SERVER_ASM)]:
        parser.add_argument('--' + name, type=Path, default=default)
    parser.add_argument('--script-root', type=Path, default=CLIENT.parent / 'data/script')
    parser.add_argument('--excerpts', action='store_true')
    args = parser.parse_args()
    data = {}
    for name, expected in HASHES.items():
        data[name] = getattr(args, name).read_bytes()
        digest = hashlib.sha256(data[name]).hexdigest()
        require(digest == expected, name + ' source fingerprint differs')
        print(name + ' SHA256 ' + digest)
    for kind, anchors in ANCHORS.items():
        for address, value in anchors.items():
            raw = bytes.fromhex(value)
            require(virtual_read(data[kind], address, len(raw)) == raw,
                    f'{kind} machine anchor {address:#x} differs')
    client = data['client']
    def word(address):
        return struct.unpack('<I', virtual_read(client, address, 4))[0]
    # Dialog mode 0x1a: quantity confirmation and maximum-input branches.
    require(word(0x49256c + 4 * virtual_read(client, 0x4925b0 + 0x1a, 1)[0]) == 0x48dea3,
            'Quantity confirmation dispatch differs')
    require(word(0x492510 + 4 * virtual_read(client, 0x492538 + 0x1a, 1)[0]) == 0x48d9de,
            'Maximum-input dispatch differs')
    for event, target in [(0x1f2, 0x48d8ab), (0x1f3, 0x48dcf1), (0x1f4, 0x48dc46)]:
        index = virtual_read(client, 0x492054 + event - 8, 1)[0]
        require(word(0x491c74 + 4 * index) == target, 'Dialog event dispatch differs')
    require(virtual_read(client, 0x51b789, 1) == b'\0', 'Initial quantity text differs')
    require(struct.unpack('<I', virtual_read(data['server'], 0x812cdd8 + 4 * (0x83 - 0x3f), 4))[0]
            == 0x808889d, 'Server 83 dispatch differs')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
    from protocol import crypt, TABLE
    texts = {}
    for name, expected in SCT_HASHES.items():
        raw = (args.script_root / name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, name + ' differs')
        texts[name] = crypt(raw, 123, TABLE[500]).decode('gb18030')
    row = next(line.split('\t') for line in texts['item.sct'].splitlines() if line.startswith('3704\t'))
    require(row[1] == 'HP补充药水' and row[7] == '999', '3704 original client maxCnt differs')
    require('快捷键“U”' in texts['h002.sct'] and '[道具]' in texts['h002.sct'], 'Inventory help differs')
    require('28\t已取消' in texts['gamemessage.sct'], 'Quantity error-message resource differs')
    for source, target, count, expected in [(18, 79, 1, '8300124f0100'),
                                             (79, 18, 256, '83004f120001')]:
        require(struct.pack('<BBBBH', 0x83, 0, source, target, count).hex() == expected,
                'Synthetic wire vector differs')
    if args.excerpts:
        ranges = [(0x48b9a1, 0x48bb69), (0x48dc46, 0x48dd41),
                  (0x48dea3, 0x48dfb0), (0x49100b, 0x49105e)]
        for line in data['client_asm'].decode().splitlines():
            if re.match(r'^[0-9a-f]{8} ', line) and any(lo <= int(line[:8], 16) < hi for lo, hi in ranges):
                print(line)
        for section in re.split(r'(?m)(?=^[0-9a-f]+ <)', data['server_asm'].decode()):
            if any(name in section.split('\n', 1)[0] for name in
                   ('XHERO::MoveMyPocketItem(', 'GAME_ITEM_DATA::MakeNew(', 'U_DB_ITEM::SetDBSaveData(')):
                print(section)
    print('PASS: four source fingerprints, ten machine anchors, dialog/83 dispatch, three SCTs, two unsent vectors.')
    print('No Windows UI/live split/merge/persistence validation. No request sent.')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""T147 bounded static replay; no network, game, SQL, config or output files.

Default uses the archive only. --full-source reads exactly the fixed original
EXE, known disassembly and hero.sct, plus the repository's existing cipher table.
Original scripts/executables are never executed. Run with python3 -B.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
PROJECT = Path(__file__).resolve().parents[1]
SOURCES = {
    'client': (Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'),
               '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'),
    'disassembly': (Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'),
                    'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'),
    'hero': (Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/hero.sct'),
             '9767c65690705261254d2eda9e18977bcebf63a33b5912b7c0b9157b1f4344c7'),
}

# Actual PE windows, keyed by VA (not file offset).
ANCHORS = {4347608: '6824bd51006850c05100e8fa360d00',
 4347746: '5353566a7b8d4c2428e8b0110200',
 4347872: '8bf069f6420100008d542414526a00c686c0f45e0001668986c2f45e00e8cf370d0050e84b370d008886c4f45e008d442420506a00e8b7370d0050e833370d008d4c242c516a008886c5f45e00e89f370d0083c4208d96f2f55e00eb038d49008a0840880a4284c975f68d542414526a00e87b370d008db6c6f45e0083c4088bd68a0840880a4284c975f6',
 4330413: '83f9017538803e4075338d7e01bbb04254008bcf2bdf8a1188140b4184d275f6c6060db9b04254002bf1c6070a83c6028d49008a1188140e4184d275f6',
 4798642: '0fb615455ad2008bc869d2420100008b81140100008ba90c0100008bb90801000081c2f2f55e00',
 4799141: '0fb615455ad2008b8b2871000069d2420100006a1081c2c6f45e0052',
 4795821: '8b8424f42b000083c0d283f8090f8711fdffffff2485fc2e4900',
 4795847: 'a05ccbd20084c07607fec8a25ccbd200a2455ad2000fb6c08bd069d2420100008a8ac5f45e008d1440c1e205668b8258d25200880d465ad20066a3865ad200e8b5fbffffe9c1fcffffa05ccbd2003c037307fec0a25ccbd200a2455ad2000fb6c08bc869c9420100008a91c5f45e008d0440c1e005668b8858d252008815465ad20066890d865ad200e86bfbffffe977fcffff',
 4795994: '0fb605455ad2008d1440668b045540d2520066a3865ad200e95afcffff0fb605455ad2008d0c40668b144d42d25200668915865ad200e93cfcffff0fb605455ad2008d0440668b0c4544d2520066890d865ad200',
 4796156: 'c72d4900102e4900d12a4900d12a4900d12a4900d12a4900d12a49005a2e4900772e4900952e4900',
 4794816: '0fb605455ad2006bc00d05475ad2008b08890d7b5ad2008b500489157f5ad2008b4808890d835ad2008a500c8815875ad200',
 4202198: 'be525ad200bf58d252006a0d8d46f5508bcde873f80400668b0f66890e83c76083c60d4b75e4',
 4797128: 'e8135cfcff8b4e50668b15865ad20066895140',
 5357648: '2e5c446174615c7363726970745c6865726f2e73637400',
 5427776: '7921e959a056df29825de07ff815884d404a5d02a855e05e',
 5427800: '7921',
 5427896: 'df29',
 5427992: 'f815',
 5428088: '5d02'}

# Four original resource rows; @ remains verbatim.
HERO_LINES = ['0\t0\t0\t迪特\t迪特@@他用剑作为他的武器。他是一个年轻学徒，梦想有一天可以成为合成大师。个性积极，是那种人人喜爱的男孩。工作认真，但有时缺少责任感。@',
 '1\t0\t1\t简\t简@@他的训练拳头成为他的武器。他是个冷静和敏锐，才华横溢的男孩。他喜欢独自战斗，但似乎很信任迪特以及其他夥伴。 ',
 '2\t1\t3\t芬莉\t芬莉@@她的武器是弓和箭。她喜欢高雅的东西。她有一颗典雅的心。她常常被视为拥有自然天赋的天才，但实际上对任何事都相当努力。',
 '3\t1\t2\t波伊\t波伊@@她的武器是枪。一位年轻的精灵。她看上去很年轻，但由于精灵的寿命较长，她其实与迪特同年龄。非常友好的和负责任的，但没有什麽主见。']

def require(ok, message):
    if not ok:
        raise ValueError(message)


def pe_read(data, address, size):
    require(data[:2] == b'MZ', 'Expected PE')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    require(data[pe:pe + 4] == b'PE\0\0', 'Expected PE signature')
    count = struct.unpack_from('<H', data, pe + 6)[0]
    optional = struct.unpack_from('<H', data, pe + 20)[0]
    base = struct.unpack_from('<I', data, pe + 24 + 28)[0]
    for i in range(count):
        section = pe + 24 + optional + 40 * i
        _, rva, length, raw = struct.unpack_from('<4I', data, section + 8)
        delta = address - base - rva
        if 0 <= delta and delta + size <= length:
            return data[raw + delta:raw + delta + size]
    raise ValueError(f'Unmapped PE VA: {address:#x}')


def check_archive():
    rows = [line.split('\t') for line in HERO_LINES]
    require([int(r[0]) for r in rows] == list(range(4)), 'Hero ID order differs')
    require([r[3] for r in rows] == ['迪特', '简', '芬莉', '波伊'], 'Names differ')
    heads = struct.unpack('<12H', bytes.fromhex(ANCHORS[0x52d240]))
    require(heads == (8569, 23017, 22176, 10719, 23938, 32736,
                      5624, 19848, 19008, 605, 21928, 24288), 'Heads differ')
    dispatch = struct.unpack('<10I', bytes.fromhex(ANCHORS[0x492efc]))
    require(dispatch[:2] == (0x492dc7, 0x492e10), 'Type controls differ')
    require(dispatch[7:] == (0x492e5a, 0x492e77, 0x492e95), 'Head controls differ')
    for i in range(4):
        default, = struct.unpack('<H', bytes.fromhex(ANCHORS[0x52d258 + 96*i]))
        require(default == heads[3*i], 'Template default differs')
    return [{'client_index': i, 'hero_sct_id': int(r[0]), 'name': r[3],
             'avatar_heads': list(heads[3*i:3*i+3])} for i, r in enumerate(rows)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    rows = check_archive()
    if args.full_source:
        blobs = {}
        for name, (path, expected) in SOURCES.items():
            blobs[name] = path.read_bytes()
            require(hashlib.sha256(blobs[name]).hexdigest() == expected,
                    f'Source SHA differs: {name}; do not accept another version')
        for va, encoded in ANCHORS.items():
            expected = bytes.fromhex(encoded)
            require(pe_read(blobs['client'], va, len(expected)) == expected,
                    f'EXE window differs: {va:#x}')
        sys.path.insert(0, str(PROJECT / 'gateway'))
        from protocol import crypt, TABLE
        lines = crypt(blobs['hero'], 123, TABLE[500]).decode('gb18030').splitlines()
        require(lines == HERO_LINES, 'Decrypted hero rows differ')
    print(json.dumps({'status': 'PASS', 'mode': 'full-source' if args.full_source else 'archive-only',
                      'exe_windows': len(ANCHORS), 'options': rows,
                      'scope': 'static client mapping only; live enabled types and opcode03 unverified'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""T143 static archive replay. No game connections, execution, SQL or output files.

Default checks the archived instruction windows. --full-source additionally reads
only the fixed 1707 EXE, its known disassembly, and the single Manager executable
member of the previously documented OFFLINE ext snapshot. No configuration,
interface file, account table, other image member or live process is inspected.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from research_core_save import Ext3Snapshot
from research_inventory import virtual_read

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
CLIENT_ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
MANAGER_MEMBER = '/root/mm2/server/gms/GameManagerServer'
ASM_SHA = 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'

ARCHIVE = {'client': {'sha256': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
            'anchors': [[4280356, '00790102030405'],
                        [4279868,
                         'ee4641001b4741002a474100394741004847410057474100664741000c474100fd464100764641008546410094464100'],
                        [4803368,
                         '381d55e5d2000f84540100000fbfc18d1440c1e204389a7ce4d2000f853f010000a00ce5d20068385ad200b9b0ff5e00a2445ad200e8ce8bfbff8b0d90329f01c681b053000001'],
                        [4796565, '68202a4900683ccf5100e82c04fbff'],
                        [5361468, '6e65776368722e61636500'],
                        [4796777,
                         '8d4c2410e8bee3fbff6a038d4c2414c784240816000001000000e838e4fbff8d54241052e84e10f8ff889e2471'],
                        [4202182,
                         '8bcde8f3f704000fb6d885db7e2a5657be525ad200bf58d252006a0d8d46f5508bcde873f80400668b0f66890e83c76083c60d4b75e45f'],
                        [4795563, '83fe02888c34d42b00007d066a006a12ebbb83fe0c7e066a006a13ebb0'],
                        [4795600,
                         '8a8c14d42b000080f9200fbec1744b83f880722283f8a6741d83f8a10fbe8c14d52b0000720583f8ac762f83f881750583f940742542423bd67cc5'],
                        [4795659,
                         '8d8c24d42b00006a0051e826f6f8ff83c4083c0175126a006a16e94effffff6a006a14e945ffffff'],
                        [4795699,
                         '8d4c2404e8f4e7fbff6a058d4c2408c78424f42b000001000000e86ee8fbff6a0d687b5ad2008d4c240ce80ee9fbff33d28a15445ad2008d4c240452e84ce8fbff6a0c8d8424d82b0000508d4c240ce8e9e8fbff8d4c240451e84f14f8ff'],
                        [4795360,
                         '8b0d90329f01c681b0530000008d8c24ec150000e837e9fbff6870e4d200b9b0ff5e00c78424f42b000000000000e81dabfbff6a028d8c24f0150000e89fe9fbff8d9424ec15000052e8b215f8ff'],
                        [4795920,
                         'a05ccbd2003c037307fec0a25ccbd200a2455ad2000fb6c08bc869c9420100008a91c5f45e008d0440c1e005668b8858d252008815465ad20066890d865ad200e86bfbffff'],
                        [4795994,
                         '0fb605455ad2008d1440668b045540d2520066a3865ad200e95afcffff0fb605455ad2008d0c40668b144d42d25200668915865ad200e93cfcffff0fb605455ad2008d0440668b0c4544d2520066890d865ad200'],
                        [4202708,
                         'e8e7f5040084c0755aa190329f016870e4d200b9b0ff5e00c680b053000000e838b604008d0c24e830f404006a028d4c2404c78424f815000000000000e8aaf404008d0c2451e8c120010083c4048d0c24c78424f4150000ffffffffe8dbf70400eb283c0175066a006a04eb083c02751a6a006a056a00e840d002008b0db0329f0183c40850e8f1f003008b8c'],
                        [4202244,
                         'a1475ad2008b0d4b5ad2008815465ad2008b154f5ad200a37b5ad200a0535ad2005dc605455ad20000890d7f5ad2008915835ad200a2875ad2005b']]},
 'manager': {'sha256': '74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8',
             'anchors': [[135013472, '463e0808533e0808653e08087a3e08088f3e0808'],
                         [134757958,
                          '891424e842f0ffffe984feffff891424e8f5edffff908d742600e972feffffc7442404e0f73c08891424e8cbf3ffffe95dfeffffc7442404e0f73c08891424e8c6f1ffff'],
                         [134753398,
                          'c744240403000000893424e8fa8d00000fb60578ad630889342489442404e8e78d0000'],
                         [134753440,
                          '83c37081fb00070000746c80bb80ad63080074ec0fb68381ad6308c74424080d0000008934248845e70fb7839aad6308668945e80fb7839cad6308668945ea0fb7839ead6308668945ec0fb783a0ad6308668945ee0fb783d0ad6308668945f08d45e789442404e8a494000083c37081fb0007000075940fb7c7897424'],
                         [134754423,
                          '8d45dac74424080d00000089442404891c24e882900000891c24e80a8a00008885c3f7ffff8d45e7c74424080d00000089442404891c24e85d90000080bdc3f7'],
                         [134754496,
                          '0fb645da3c0f0f87240100000fb6c06bd07080ba80ad6308000f84110100000fb74ddb663b8a9aad63080f82000100000fb745dd663b829cad63080f82ef0000000fb745df663b829ead63080f82de0000000fb75de1663b9aa0ad63080f82cd0000000fb655da6bd270662b8a9aad6308662b829ead6308662b8a9cad630866034ddd662b9aa0ad630801c88d0403663b82d0ad6308668945e30f8590000000'],
                         [134754761, '8d45e7c74424080d00000089442404893c24e8d08f0000893c24e8184cffff'],
                         [134754800, '0fb7c669d0880700008904248b9264083d0889542404e8350a0000'],
                         [134745970,
                          'c74424080d00000089742404891c24e88ab10000891c24e812ab000089c6c74424080c000000897c2404891c24e86cb100008d45ef8d5de489442408897c2404891c24e87eb4fcff8d45e0895c2404890424e8'],
                         [134746198, 'e8556fffff85c00f84c2080000890424e8fdb1fcffc685afe0ffff01'],
                         [134748453,
                          '89f20fb6c28944240c8b85a8e0ffff8d95dcf8ffffc7442404cc140c0889142489442408e86aa5fcff8d85dcf8ffffc744240400000000890424e84c66ffff85c0c685afe0ffff000f84fff6ffff890424e8eda8fcffc685afe0ffff02e9ebf6ffff'],
                         [134746632,
                          '8b85a8e0ffff89f20fb6d28995a0e0ffff8954240c8d95dcf8ffff89442408c744240408150c08891424e881acfcff8d85dcf8ffffc744240400000000890424e8636dffff8b95a0e0ffff8b85a8e0ffffc744240444150c088954240c8d95dcf8ffff89442408891424e841acfcff8d85dcf8ffffc744240400000000890424e8236dffff8b95a0e0ffff8b85a8e0ffffc74424047c150c0889542410bacdcccccc8944240cf7e28b85a8e0ffffc1ea038d149201d229d08d95dcf8ffff89442408891424e8e6abfcff8d85dcf8ffffc744240400000000890424e8c86cffff8b95a0e0ffff8b85a8e0ffffc7442404b8150c088954240c8d95dcf8ffff89442408891424e8a6abfcff8d85dcf8ffffc744240400000000890424e8886cffff'],
                         [134746935,
                          '0580ad63088985b0e0ffff0fb64010c70424e89f8a0889442404e83a29ffff8995e4fcffff8b'],
                         [134747395,
                          'c7442404f4150c08894424240fb645d3895424148b95a8e0ffff8944241c8b85e0fcffff89542408894424108b85a0e0ffff8944240c8d85dcf8ffff890424e871a9fcff8d95dcf8ffffc744240400000000891424e8536affff'],
                         [134748147,
                          '8d85d0f0ffff890424e84fa200008d95d0f0ffffc744240405000000891424e869a200000fb685afe0ffff894424048d85d0f0ffff890424e850a20000c70424d484'],
                         [134748321,
                          '85c074b280bdafe0ffff0075458082e50f3d080180bdf0fcffff0074350fb685eafcffff3c02772a0fb6c069c070020000c7442408700200008d841094083d088d95dcfcffff89542404890424e805abfcff8d95d0f0ffff89542404891c24e8ab2100'],
                         [134791440,
                          '5589e583ec18895df88b5d088975fc0fb775100fb783040800000fb7d6895424088d440306894424048b450c890424e8b402fcff6601b3040800008b5df88b75fc89ec5dc3'],
                         [134709463,
                          'e8647dffff8b450c85c074098b550cc702ffffffffc70424a4845a08e86042fdffc745e4000000008b'],
                         [134709712,
                          '8b7508bf80d70b08b906000000fcf3a674168b7508bfc51a0c08b906000000fcf3a60f85f4feffffc7042480d71c08e8dcd703008945e8890424e811de03008b7d0c85ff89c38945e074058b450c89188b55e8891424e825ee010084c074078b75e085f675108b45e8890424e85fac0300e9a6feffff']]}}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def archived_read(kind, address, size):
    for start, encoded in ARCHIVE[kind]['anchors']:
        data = bytes.fromhex(encoded)
        if start <= address and address + size <= start + len(data):
            return data[address-start:address-start+size]
    raise ValueError('Address outside bounded archive')


def check_sources(sources):
    count = 0
    for kind, data in sources.items():
        require(hashlib.sha256(data).hexdigest() == ARCHIVE[kind]['sha256'],
                'Source SHA differs: ' + kind)
        for address, encoded in ARCHIVE[kind]['anchors']:
            anchor = bytes.fromhex(encoded)
            require(virtual_read(data, address, len(anchor)) == anchor,
                    'Static anchor differs: ' + kind)
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    for opcode, client_target, manager_target in [
            (2, 0x41471b, 0x8083e46), (3, 0x41472a, 0x8083e53),
            (5, 0x414748, 0x8083e7a)]:
        index = archived_read('client', 0x415024 + opcode, 1)[0]
        target, = struct.unpack('<I', archived_read('client', 0x414e3c + 4*index, 4))
        require(target == client_target, 'Client dispatch differs')
        target, = struct.unpack('<I', archived_read('manager', 0x80c2458 + 4*opcode, 4))
        require(target == manager_target, 'Manager dispatch differs')
    # Preserve the actual mismatch: do not silently turn a 12-byte native
    # field into a guessed 13-byte encoder. These are instruction immediates.
    require(archived_read('client', 0x492d74, 2) == b'\x6a\x0c', 'Native name width differs')
    require(archived_read('manager', 0x808309f, 8) == bytes.fromhex('c74424080d000000'),
            'Manager ingress name width differs')
    require(archived_read('manager', 0x8080f90, 8) == bytes.fromhex('c74424080c000000'),
            'DB queue name width differs')
    count = 0
    if args.full_source:
        snapshot = Ext3Snapshot(IMAGE)
        try:
            manager = snapshot.file(MANAGER_MEMBER)
        finally:
            snapshot.handle.close()
        count = check_sources({'client': CLIENT.read_bytes(), 'manager': manager})
        require(hashlib.sha256(CLIENT_ASM.read_bytes()).hexdigest() == ASM_SHA,
                'Client disassembly SHA differs')
    print(json.dumps({
        'status': 'passed', 'mode': 'full-source' if args.full_source else 'archive-only',
        'archive_windows': sum(len(v['anchors']) for v in ARCHIVE.values()),
        'source_windows_checked': count,
        'source_sha256': {k:v['sha256'] for k,v in ARCHIVE.items()},
        'client_asm_sha256': ASM_SHA, 'dispatch_pairs_checked': 3,
        'native_create_body_bytes': 27, 'manager_ingress_body_bytes_consumed': 28,
        'compatibility_difference_preserved': True,
        'game_or_database_connection': False,
        'runtime_creation_or_persistence_verified': False,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

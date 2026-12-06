#!/usr/bin/env python3
"""T076 offline static checks. No network, config, account tables or auth captures.

Only two explicit executable members may be read from the offline ext snapshot.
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

IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
MESSAGE_SHA = 'c49c612159e0048749fbdf67bd9c5cbad88bc107177b68af648a386185cf220d'
RESULT2_MESSAGE = '@ 断开连接'
MEMBERS = {'manager': '/root/mm2/server/gms/GameManagerServer',
           'login': '/root/mm2/server/lgs/LoginServer'}


def executables(path=IMAGE):
    snapshot = Ext3Snapshot(path)
    try:
        return {key: snapshot.file(member) for key, member in MEMBERS.items()}
    finally:
        snapshot.handle.close()


def symbols(data):
    offset = struct.unpack_from('<I', data, 32)[0]
    stride, count = struct.unpack_from('<HH', data, 46)
    sections = [struct.unpack_from('<10I', data, offset + i * stride) for i in range(count)]
    result = {}
    for section in sections:
        if section[1] != 2:
            continue
        linked = sections[section[6]]
        names = data[linked[4]:linked[4] + linked[5]]
        for at in range(section[4], section[4] + section[5], section[9]):
            name, va, size, info, _, _ = struct.unpack_from('<IIIBBH', data, at)
            if va and name:
                end = names.find(b'\0', name)
                result[names[name:end].decode('ascii', errors='replace')] = (va, size, info & 15)
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def result_projection(body):
    """Research-only minimum public diagnostic. Never retain/return packet bytes."""
    if len(body) != 2 or body[0] != 0:
        return {'shape': 'invalid', 'result': None}
    code = body[1]
    return {'shape': 'valid', 'result': code if code in {0, 1, 2, 3, 4, *range(101, 112)} else 'unknown'}


def archived_read(kind, address, size):
    for start, encoded in ARCHIVE[kind]['anchors']:
        data = bytes.fromhex(encoded)
        if start <= address and address + size <= start + len(data):
            return data[address - start:address - start + size]
    raise ValueError('Address outside bounded archive')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    parser.add_argument('--root-image', type=Path, default=IMAGE)
    parser.add_argument('--client', type=Path, default=CLIENT)
    args = parser.parse_args()
    for opcode, expected in [(0, 0x4146ee), (28, 0x4146d0)]:
        index = archived_read('client', 0x415024 + opcode, 1)[0]
        target, = struct.unpack('<I', archived_read('client', 0x414e3c + 4 * index, 4))
        if target != expected:
            raise ValueError('Client opcode dispatch differs')
    if struct.unpack('<I', archived_read('manager', 0x80c2460, 4))[0] != 0x8083e46:
        raise ValueError('Manager character request dispatch differs')
    if struct.unpack('<I', archived_read('client', 0x42f4bc, 4))[0] != 0x42f1a8:
        raise ValueError('Original message category dispatch differs')
    targets = {}
    for code, expected in [(0, 0x407781), (1, 0x4077a3), (2, 0x4077e5),
                           (3, 0x407842), (4, 0x407854), (105, 0x4078f6), (109, 0x407922)]:
        index = archived_read('client', 0x4079c0 + code, 1)[0]
        target, = struct.unpack('<I', archived_read('client', 0x40797c + 4 * index, 4))
        if target != expected:
            raise ValueError('Client result switch differs')
        targets[code] = hex(target)
    for code in range(256):
        result = result_projection(bytes([0, code]))
        if result['shape'] != 'valid' or result['result'] != (code if code in {0,1,2,3,4,*range(101,112)} else 'unknown'):
            raise ValueError('Unsafe result projection')
    for invalid in [b'', b'\0', b'\0\2\xff', b'\1\2']:
        if result_projection(invalid) != {'shape':'invalid','result':None}:
            raise ValueError('Invalid response leaked result')
    checked = 0
    if args.full_source:
        sources = executables(args.root_image)
        sources['client'] = args.client.read_bytes()
        for kind, data in sources.items():
            if digest(data) != ARCHIVE[kind]['sha256']:
                raise ValueError('Executable SHA differs: ' + kind)
            for address, encoded in ARCHIVE[kind]['anchors']:
                anchor = bytes.fromhex(encoded)
                if virtual_read(data, address, len(anchor)) != anchor:
                    raise ValueError('Static anchor differs: ' + kind)
                checked += 1
        raw = (args.client.parent / 'data/script/systemmessage.sct').read_bytes()
        if digest(raw) != MESSAGE_SHA:
            raise ValueError('Original static message resource SHA differs')
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
        from protocol import crypt, TABLE
        rows = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()
        if [row.split('\t', 1)[1] for row in rows if row.startswith('2\t')] != [RESULT2_MESSAGE]:
            raise ValueError('Original result2 message differs')
    print(json.dumps({'status':'passed','mode':'full-source' if args.full_source else 'archive-only',
                      'source_sha256':{k:v['sha256'] for k,v in ARCHIVE.items()},
                      'source_anchors_checked':checked,'client_result_targets':targets,
                      'synthetic_projection_cases':260,'runtime_auth_data_read':False,
                      'original_result2_message':RESULT2_MESSAGE,'message_sha256':MESSAGE_SHA}, indent=2))


ARCHIVE = {'client': {'sha256': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
            'anchors': [[4277998, '68b05d5300e82830ffff'],
                        [4277968, '68b05d5300e8c62fffff'],
                        [4224931,
                         '8d0c24e8859d04006a028d4c2404c78424e02b000000000000e8ff9d04008d0c2451e816ca000083c4048d0c24'],
                        [4224997,
                         '8b0db0329f01e8b09b03006a006a026a00e8957902008b0db0329f0183c40850e8469a03008d0c24e81e9d04006a028d4c2404c78424e02b000001000000e8989d04008d142452e8afc9000083c4046a0ab998'],
                        [4225108,
                         '8b0db0329f01e8419b03006a006a026a00e8267902008b0db0329f0183c40850e8d79903008d8c24e8150000e8ab9c04006a028d8c24ec150000c78424e02b000002000000e8229d04008d8424e815000050e835c90000'],
                        [4225472,
                         '000102030410101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101010101005060708090a0b0c0d0e0f'],
                        [4225404,
                         '81774000a3774000e57740004278400054784000ca784000d5784000e0784000eb784000f6784000017940000c79400017794000227940002d7940003879400057794000'],
                        [4224700,
                         '8b0c248b542404890db80f5500b920cb88008915bc0f5500e897c304000fb705a83e54006a015068c40f5500e8737f020083c40c85c0750ab9b0ff5e00e832610400e8adcb0100'],
                        [4536944, '568bf18b460485c074108b460c50e845220a00c74604000000005ec3'],
                        [5201096, 'ff25a4b35100'],
                        [4342497,
                         'c704245c8f0240e843d202006a008d4c2408c784241c16000000000000e8bdd202006a048d4424'],
                        [4280356, '00'],
                        [4279868, 'ee464100'],
                        [4280384, '0f'],
                        [4279928, 'd0464100'],
                        [4388028, 'a8f14200'],
                        [4387240, '8d442434508d4c243451b9e0c79e01e8f48fffff'],
                        [4382740, '6824bd510068bcc25100e8bead0c00'],
                        [5358268, '2e5c446174615c7363726970745c73797374656d6d6573736167652e7363740066'],
                        [4383034, '8d54241052b9e0c79e0189742414e893f7ffff']]},
 'manager': {'sha256': '74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8',
             'anchors': [[134755545, 'c744240403000000891c24e827060000'],
                         [134755729, '8b85bcf7ffff893c2489442404e8ad5b000084c07547'],
                         [134755780, 'c744240400000000891c24e83c050000'],
                         [134779275,
                          '8b04d540a08a0885c074ea39c375e6393cd544a08a0875ddbe01000000c704d540a08a0800000000'],
                         [134757189,
                          'c744240400000000c70424c0ef3c08e8277f00000fb6c389442404c70424c0ef3c08e8147f0000'],
                         [134782834,
                          '3c360f84a60000003c380f84140100003c3475a2893c24e8d221000089c6893c24e8c821000089c3c70424bc845a08e8e225fcff0fb70520a08a08c70424bc845a08891cc544a08a088934c540a08a08e891'],
                         [134783057, '8d46ff3c010f8696000000'],
                         [134783732, '85d20f8459ffffff89f2c68061083d08010fb6c289442404890c24e8fc97ffff'],
                         [134535556, 'c74424046d000000891c24e87c610300'],
                         [134535882, 'c7442404690000000fb74302890424e832600300'],
                         [134993740, '0000656667686900006a6b00000000006c6c00'],
                         [134757793, '69c28807000080b861083d0800746680fb20770b0fb6c3ff248558240c08'],
                         [134757910, '84db7516c7442404e0f73c08891424e8c6f5ffffe9a8feffff'],
                         [135013472, '463e0808'],
                         [134759772,
                          '8d85e8f7ffffc744240437000000890424e80e7500008d95e8f7ffffc744240410000000891424e8f87400008b85c8efffff8d95e8f7ffff89142489442404e8d07c00008b8364083d08894424048d85e8f7ffff890424e8987c00008d95e8f7ffffc744240407000000891424e8b27400008d85e8f7ffff890424e8544e0000']]},
 'login': {'sha256': '63f2af2bc55b668408007d712dae226a2c05fdfec704984a1db0cc2190bc2149',
           'anchors': [[134538078, 'c680993e8b0801'],
                       [134538337, '0fb605349741080fb6c0c744240400874108890424e817370000c70424'],
                       [134538375, 'c74424041c000000c7042400874108'],
                       [134538437, '0fb745e8c744240400874108890424e8fdf9ffff'],
                       [134530961, 'c645f702eb1b8b'],
                       [134530990, 'c645f701'],
                       [134553170, '0fb60530108b083c020f85ac0000000f'],
                       [134553238, 'c744240438000000c70424c0108b08'],
                       [134553369,
                        'c744240436000000c70424c0108b08e8d74200000fb60530108b080fb6c089442404c70424c0108b08e8bd420000'],
                       [134539140, '0fb680993e8b0883f00184c074660fb755fc89d001c0']]}}

if __name__ == '__main__':
    main()

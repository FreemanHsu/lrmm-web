#!/usr/bin/env python3
"""T217 fixed static evidence, default archive-only; never imports gateway.

No network/SQL/Lua/config/runtime IO. Optional --full-source authenticates exactly
four already-reviewed binaries/disassemblies. Only this file and T213 fixtures
are needed by default. Embedded windows are original bytes, not generated code.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from verify_starter_source_archive import load_archive, SOURCES, ADDRESS_MAPPING, require

# Fixed source/start/end/file-offset/hash/hex. End addresses are exclusive.
WINDOWS = (('server',
  134861536,
  134861676,
  348896,
  '4a96faf529c997c1e274937957b4ca37c7e35c17ba65500154d7f24f815f4246',
  '5589e557565383ec1c8b75088b7d0c8d9ed801000081c6dc010000893c24e88df40200c744240443000000893c24e8bdf402000fb74314893c2489442404e83d0103008b5b0c39f3743a8db6000000000fb74314668945f10fb64316c744240803000000893c248845f38d45f189442404e85a000300891c24e86afbfaff39c689c375cc83c41c5b5e5f5dc3'),
 ('server',
  134955561,
  134955572,
  442921,
  'b4dbcd40f36f4c54cf283f9329c9974ecbe0d10f43156dc3f44efeedc32b09b0',
  '0fb78380d7010066894668'),
 ('server',
  134955616,
  134955726,
  442976,
  'd5d3c068dd346357b5dfe0a3d8535035e510d26e7aedcaabdc8601f84fdc7bbb',
  '895c2404893424e8a4feffff8b550c891424e8198501008b450cc744240466000000890424e846850100a1f40510098b550c89442404891424e8a29101008b86d0ae01000fb74002894424048b450c890424e8a99101008b550cc74424086a000000895c2404891424e8e2900100'),
 ('server',
  134956048,
  134956178,
  443408,
  '95a76fd1d62dcc45fb203d6e03593a6ad86cbc8c71a84cf2a789d95dbb11805d',
  '5589e557565381ec3c1000008d85deefffff890424e8b69201008b55088d85deefffff8944240483c26c8995ccefffff891424e8f8fdffff8d95deefffff895424048b55080fb74202890424e85f0303008b95ccefffff8d85deefffff89442404891424e8678efeff8b55088d85deefffff894424040fb74202890424e82e030300'),
 ('server',
  134856896,
  134857214,
  344256,
  '4fbde7d0de32839cd4aa6abdfe831da46bf8c8c5c452029bc2e8fe15116295c7',
  '5589e5565383ec108b5d080fb7750cc70424c0092508e8b5060300c744240444000000c70424c0092508e8e1060300c74424040a000000c70424c0092508e8cd0603000fb783a68a0100c70424c009250889442404e8461303000fb783a88a0100c70424c009250889442404e82f1303000fb783aa8a0100c70424c009250889442404e8181303000fb783ac8a0100c70424c009250889442404e8011303000fb783ae8a0100c70424c009250889442404e8ea1203000fb783b08a0100c70424c009250889442404e8d31203000fb783b28a0100c70424c009250889442404e8bc1203000fb783b48a0100c70424c009250889442404e8a51203000fb783b68a0100c70424c009250889442404e88e1203000fb783b88a0100c70424c009250889442404e877120300c7450cc009250889750883c4105b5e5de9c2850400'),
 ('server',
  134956627,
  134956677,
  443987,
  '5b51e84850a3d5705c0f7849c01d8e03b0d114bfaf14afea2a5a5c21363e41a7',
  '8b55080fb74202894424048b85ccefffff890424e8547afeff8b55080fb74202894424048b85ccefffff890424e89b8bfeff'),
 ('client',
  4203664,
  4203900,
  9360,
  '3592c5c1fde9c5456132e0d871d9e8e1982531b022c649fc566b1a67edbcc6ac',
  '515533ed5633c066392dea125500577624b90f145500eb088da4240000000090c601000fb715ea1255004081c10c0100003bc27ceb33c066392dec125500761ab97f1f5700c601000fb715ec1255004081c10c0100003bc27ceb8b7424148bcee8ebf1040066a3e81255000fb7c06633c93bc566890dea12550066892dec12550066892dee12550066892df01255000f8e360100008bf8536a038d442414508bcee82af20400668b54241033c0b990759f01663911741481c10c0100004081f90081a1017cece9f10000008a4c241269c00c0100008a9892759f0184db888893769f01668b8890759f017569'),
 ('client',
  4204108,
  4204123,
  9804,
  'ec807a0c76a1ab91b41e32a611c0f487e5ef8832332c09aa8f354b69c29b6cc8',
  '4f0f85d5feffff668b0dea1255005b'),
 ('client',
  4227072,
  4227206,
  32768,
  '8b215fa0fe987dc1291cd0b3cab691432e0b789eb0200a46485e4f45fd54e88c',
  '558bec83e4f881ec14010000a13ce452008b4d08535633c5578984241c0100006a038d4424145033f6e832970400b9a8125500e8285906008a4c241280f9020f857a010000668b5424100fb7c269c00c0100008a9886749f0184db897424140f85ad000000663935ee1255000f86d9020000bbef2a5900663993fdfeffff756f85f6880b7569'),
 ('client',
  4227519,
  4227556,
  33215,
  'f40fed1ca5095dad065db2823ad5eddb6206db572b5f326228a9ba2f2e579cfc',
  '0fb744241069c00c010000888887759f018a9886749f0184db8db087749f010f85b1000000'),
 ('client',
  4209760,
  4209776,
  15456,
  '332e8403f906f16c30bbc1a998335c1a3fc9de0e2003122f29df6c4cd311f955',
  '8b4c2404e877da040066a3c0188900c3'),
 ('client',
  4244351,
  4244365,
  50047,
  '6fb02e7f888e8238918e61679c0b442a50d6dfa5d2045b3b8d9e92622ce11648',
  '6a6a8d44243c508bcbe8d3530400'),
 ('client',
  4244450,
  4244481,
  50146,
  'f441d4ec36b572fdeafde90c18e92719dca1444d0af09a76c827cfb41074b8d8',
  '83ec6c8bfcb91a0000008db424a4000000f3a5b97017890066a5e8eff30000'),
 ('client',
  4306942,
  4306976,
  112638,
  '7398e23ca49ec0929be030ef94bcabfce76645ee34e437577c73c327b4f1716d',
  '8be9b91a0000008db424840000008d7c2410f3a58944247c8b450033db538bcd66a5'),
 ('client',
  4307249,
  4307318,
  112945,
  '6b1085a976e79f298bc7b104046587065ffefdffcaf5292437f60f90bab4d1cb',
  '8b4c24735f668942108a542473668b442474898dd80000008b4c24785e899d8c020000889de1020000889d52010000889d58010000885d148895dc00000066898550010000'),
 ('client',
  4280422,
  4280423,
  86118,
  '8f11b05da785e43e713d03774c6bd3405d99cd3024af334ffd68db663aa37034',
  '17'),
 ('client',
  4279960,
  4279964,
  85656,
  '6b3b76e75c2dee54457b46555820564f8c81037f5ca1b2f465c1cf2f37f8f093',
  '3a484100'),
 ('client',
  4278330,
  4278345,
  84026,
  'bf4965c905b76f78288618e942a18d041e19b63ec1ef1d7c5dd3cad0ec8ea2c3',
  '68b05d5300e8bc37ffffe9a5050000'),
 ('client',
  4280423,
  4280424,
  86119,
  '452ba1ddef80246c48be7690193c76c1d61185906be9401014fe14f1be64b74f',
  '18'),
 ('client',
  4279964,
  4279968,
  85660,
  '712c701dc9dc7d497a2a6a96833ae00e7be8531c5a9a804f3d7d3bcddba3c212',
  '2b484100'),
 ('client',
  4278315,
  4278330,
  84011,
  '15f928be844f778eb09aa0cdb3d29823067c4a17ab2a4e0477855097d9cecb80',
  '68b05d5300e85bdcfeffe9b4050000'),
 ('client',
  4280424,
  4280425,
  86120,
  '68aa2e2ee5dff96e3355e6c7ee373e3d6a4e17f75f9518d843709c0c9bc3e3d4',
  '19'),
 ('client',
  4279968,
  4279972,
  85664,
  '2cd763ade0b669cca3e5efb9fdccc230949247ae43d0b054f9ce0ae8cbef1851',
  '49484100'),
 ('client',
  4278345,
  4278360,
  84041,
  'd2be6e147967a075ea87d3896319851112c372ef4478f99a012b05925e339809',
  '68b05d5300e8fddefeffe996050000'),
 ('client',
  4280443,
  4280444,
  86139,
  '951dcee3a7a4f3aac67ec76a2ce4469cc76df650f134bf2572bf60a65c982338',
  '26'),
 ('client',
  4280020,
  4280024,
  85716,
  '4e648826308c5586954d19b13ba3db6c87344a6944168369f1bf2c0659851165',
  '1b494100'),
 ('client',
  4278555,
  4278570,
  84251,
  '247a2e0166c75c102756e9c85072fdff25c0fcdf42721fd29e80072e21d481a4',
  '68b05d5300e83bf3feffe9c4040000'),
 ('client',
  4280458,
  4280459,
  86154,
  'd03502c43d74a30b936740a9517dc4ea2b2ad7168caa0a774cefe793ce0b33e7',
  '2c'),
 ('client',
  4280044,
  4280048,
  85740,
  '259fc390cd66626a5376cd325f6bc052c5bea7a205b0806d796102dec971a553',
  '75494100'),
 ('client',
  4278645,
  4278660,
  84341,
  '7f1747d33bca702d2d66ec079225091e5d711f229f814d3b4f43bd3e6c2e59ab',
  '68b05d5300e87179ffffe96a040000'),
 ('server',
  134687856,
  134688255,
  175216,
  '1044edc183f27928cebae4ea8f3fffe0eef8557efba8184bff0f240fde88e3d5',
  '5589e557565383ec5c8b7d080fb745100fb7750c81c794000000817f14c8000000668945b60f84330100008b4d088b470881c19800000089ca8db4260000000085c0740f663b7010776889c28b400885c075f139ca75608d470439c1746831c08079160174448d5914c6430201c7042400000000e8bf9ffdff8943040fb745b6895c24040fb7de894424088b4508890424e81af3ffff895c24048b4508890424e81bfdffffb8010000008d65f45b5e5f5dc38b400ceb89663b7210729a89d18d470439c17598c745e400000000c745e80000000066c745ec0000c645ee00668975e0c645e201c7042400000000e8469ffdff8945e40fb745b6894424088d45e0894424048b4508890424e8a1f2ffff0fb645ee0fb7de8d55b866895dcc8845de0fb745ec668945dc8b45e88945d88b45e48945d40fb645e28845d20fb745e0668945d08d45cc89442408897c2404891424e8ea09000083ec04e938ffffffe835a3fdffc74424080cb11208c7042400b0250889442404e8456effff8d65f431c05b5e5f5dc3890424e85ba2fdffebf6'),
 ('server',
  134688256,
  134688482,
  175616,
  '84900a5fbb77a2fadbf7ffad38fa385214be2a5027268ed64556025d1c45f442',
  '5589e557565383ec4c8b45088d90940000008b4a088d98980000008955c489da85c974228b550c89c80fb70a89daeb0989c28b400885c0740d6639481073f18b400c85c075f339da740c8b4d0c0fb701663b421072168b45c431c983c00439c274188d65f489c85b5e5f5dc38b45c489da31c983c00439c275e88b450c8b550c0fb6400e0fb74a0c0fb67a028b5a088845ee0fb7028b72048d55c866894dec89f9895de8668945dc668945e08d45dc8975e4884de2894424088b45c489142489442404e8e808000083ec04b9010000008d65f489c85b5e5f5dc3890424e876a1fdff'))


def verify_windows(rows=WINDOWS):
    require(len(rows) == len(WINDOWS), 'Window inventory differs')
    spans = {}
    for row, expected in zip(rows, WINDOWS):
        source, lo, hi, offset, digest, encoded = row
        require(row[:5] == expected[:5], 'Fixed window manifest differs')
        raw = bytes.fromhex(encoded)
        require(len(raw) == hi - lo and hashlib.sha256(raw).hexdigest() == digest,
                'Window bytes differ')
        mapping = ADDRESS_MAPPING[source]
        require(offset == lo - mapping['va_start'] + mapping['file_offset'],
                'Address mapping differs')
        spans[source, lo, hi] = raw
    def read(source, address, size):
        for (kind, lo, hi), raw in spans.items():
            if kind == source and lo <= address and address + size <= hi:
                return raw[address-lo:address-lo+size]
        raise ValueError('Outside fixed evidence')
    for op, stub, target in ((0x42,0x41483a,0x408000), (0x43,0x41482b,0x402490),
                             (0x44,0x414849,0x402750), (0x57,0x41491b,0x403c60),
                             (0x66,0x414975,0x40c2f0)):
        idx = read('client',0x415024+op,1)[0]
        require(int.from_bytes(read('client',0x414e3c+4*idx,4),'little') == stub,
                'Opcode dispatch differs')
        raw = read('client',stub+5,5)
        require(raw[0] == 0xe8 and stub+10+struct.unpack('<i',raw[1:])[0] == target,
                'Handler call differs')
    for source, address, encoded in (
        ('server',0x809d303,'c744240443000000'),
        ('server',0x809d33c,'c744240803000000'),
        ('server',0x80b4229,'0fb78380d7010066894668'),
        ('server',0x809c0db,'c744240444000000'),
        ('server',0x809c0ef,'c74424040a000000'),
        ('client',0x403c69,'66a3c0188900'),
        ('client',0x41b96f,'66898550010000'),
    ):
        raw = bytes.fromhex(encoded)
        require(read(source,address,len(raw)) == raw,'Semantic anchor differs')
    for address,target in ((0x80b4443,0x80b4240),(0x80b4474,0x809d2e0),
                           (0x80b4667,0x809c0c0)):
        raw=read('server',address,5)
        require(raw[0]==0xe8 and address+5+struct.unpack('<i',raw[1:])[0]==target,
                'Entry call differs')
    return {'new_windows':len(spans),'new_window_bytes':sum(map(len,spans.values())),
            'new_dispatches':5,'entry_calls':3,'new_semantic_anchors':7}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--full-source',action='store_true')
    args=parser.parse_args(argv)
    archive, inherited=load_archive()
    report=verify_windows()
    broken=list(copy.deepcopy(WINDOWS))
    row=list(broken[0]); raw=bytearray.fromhex(row[5]);raw[0]^=1;row[5]=raw.hex();broken[0]=tuple(row)
    try:verify_windows(broken)
    except ValueError:pass
    else:raise ValueError('Corruption was not rejected')
    checked=0
    if args.full_source:
        for name in ('client','server','client_asm','server_asm'):
            pin=SOURCES[name];data=Path(pin['path']).read_bytes()
            require(len(data)==pin['size'] and hashlib.sha256(data).hexdigest()==pin['sha256'],
                    'Fixed original source differs: '+name)
            checked+=1
            for source,lo,hi,offset,digest,encoded in WINDOWS:
                if source==name:
                    require(data[offset:offset+hi-lo]==bytes.fromhex(encoded),
                            'Original bytes differ')
    report.update(status='PASS',mode='full-source' if args.full_source else 'archive-only',
                  t213_windows=inherited['windows'],t213_choice2_calls=inherited['lua_choice2_calls'],
                  original_sources_reauthenticated=checked,corruption_rejected=True,
                  live_or_persistence_verified=False)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

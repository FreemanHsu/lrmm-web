#!/usr/bin/env python3
"""T225 historical loader evidence: default archive-only, no SQL/network/writes.
--full-source reads only the exact ELF/assembly paths; no random or Lua execution.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
SERVER = Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer')
ASM = Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm')
SERVER_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
ASM_SHA = 'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea'
ITEM_FRM_SHA = '33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b'
ITEM_COLUMNS_SHA = '4ecf6f41abdebda76c62049fe2f8b7e697714ef61777132d2fddf2727fcb378e'
MONSTER_FRM = {'anchors': [[13657, '74797065ff6e616d65ff72616365ff73746172745f626173655f6c6576656cff7072696365ff736578726174696fff73706565645f6d6f7665ff73706565645f61747461636bff68656e63685f73706565645f61747461636bff73706565645f736b696c6cff68656e63685f73706565645f736b696c6cff636f72655f72617465ff737461745f72617465ff48656e63685374617452617465ff6c6f6f745f74797065ff68705f72617465ff68656e63685f68705f72617465ff6578705f72617465ff61747461636b5f72616e6765ff68656e63685f61747461636b5f72616e6765ff72657374726963745f74797065ff7370ff736b696c6cff61747461636b5f72616e67655f7831ff61747461636b5f72616e67655f7832ff61747461636b5f72616e67655f7931ff61747461636b5f72616e67655f7932ff7573655f6974656d5f74797065ff6d69785f7265737472696374ff6475726174696f6eff6475726174696f6e5f74797065ff00']], 'sha256': 'f260585d30d2ddaaf92c3bb94a01938cc3a7468cd61f76d5a9ad979e69391bbc'}
WINDOWS_SHA = 'dbfbf3c5134712824177d931f7d1ed5561ddb5887a263801fcf6de77453444e1'
WINDOWS = [[134633072, 134633095, '196776a612089247160c18bde52d2c8126a6143650cc684144a3eff7d663fa26', '55b90800000089e557565383ec0c8b4508fc89c7c60000'], [134745968, 134745999, '5fb60e0b3bf13c2617b34edf3dc9c835e8a0f78e731c13d7f66da49996aeb800', '8d8380cf3c08890424e8f246feff83c60181c3b800000081fe204e000075e1'], [134746034, 134746291, '11fb616d51438363057fde64bf74cdb17809b08f0c020d53b073bcd7af4ffeb2', '8d55e48d85e4fbffffc785e4fbffff73656c65c785e8fbffff6374202ac785ecfbffff2066726fc785f0fbffff6d20735fc785f4fbffff6974656dc785f8fbffff204f5244c785fcfbffff45522042c78500fcffff59202769c78504fcffff64782720c78508fcffff415343008954240c89442408c744240401000000c7042400071009e83599fdff31db83f8008985d8fbffff0f8c940500000f84c50300000f8ebf0300006631f6908d7426008d55e4c74424080000000089742404891424e88997fdff69d8b80000008985d4fbffff8dbb80cf3c08893c24e8df45feff8b85d4fbffff8d55e4c68380cf3c0801c74424080100000089742404898384cf3c08'], [134746404, 134746463, 'cf400a4aceb8e951c16689a2bdbf4405d2e03730045d90b2497a73450ddf6f6b', 'c74424080500000089742404891424e8c896fdff8883b1cf3c088d45e4c74424080600000089742404890424e8ab96fdff8d55e4668983b2cf3c08'], [134746900, 134746933, '1aa9b12a0a672869bc454ed2df480e63f5812dc537339915d710271e47ff7e3b', '8d45e4c74424082b00000089742404890424e8d594fdff8d55e466898300d03c08'], [134747008, 134747056, 'efce5a3bc68d3c2edb1296ad4b7515fefba7da66b09e4296e4062f8be30cd9f5', 'c74424082e000000897424048d14928d14908b85d4fbffff890495e0adf1088d55e4891424e85694fdff888302d03c08'], [134748272, 134748503, 'ca72a4b0e0a391fc0543360776fe57ca01bb5efdfc2b6be4d00cbb0ed9299bd3', '5531d289e5575631f65381ec4c0400008d9a80cf2508b901000000c68280cf250800c682cccf250800c782b8cf25080000803fc782bccf25080000803fc782c0cf25080000803fc782c4cf25080000803f66c782c8cf2508010066c782cacf2508010066c782facf25080000c682fccf250800c68204d0250800c68203d0250800c782fdcf25080000000066c78201d0250800000fb6838300000080838300000001884c187d83c10180f9057713b83e000000d3f8a80175db83c10180f90576ed83c60181c29800000081fe00080000c6839100000000c783880000000000803f0f8529ffffff'], [134748538, 134749003, 'db42f7334f429490089b267a7619194f2356802e01772aef09a41e6a47946cab', '8d45e4c785e4fbffff73656c65c785e8fbffff6374202ac785ecfbffff2066726fc785f0fbffff6d20735fc785f4fbffff6d6f6e73c785f8fbffff74657220c785fcfbffff4f524445c78500fcffff52204259c78504fcffff20277479c78508fcffff70652720c7850cfcffff41534300890424e87d8afdff8d55e48d8de4fbffff8954240c894c2408c744240401000000c7042400071009e8588ffdff83f8008985d8fbffff0f8c280f00000f84030500008d76000f8efa0400006631f68db426000000008d45e4c74424080000000089742404890424e8a98dfdff0fb7d069da980000008d4de48995d4fbffffc744240801000000c68380cf25080166898382cf250889742404890c24e8358afdff894424048d8380cf25088985ccfbffff83c004890424e8d2b0fcff8d55e4c74424080200000089742404891424e8438dfdffbf90cf250888443b0d8d4de4c74424080300000089742404890c24e8238dfdff89c283c2696689443b0e6681fac8008d4019668983a0cf2508668993facf2508760966c783facf2508c8008d45e4c74424080400000089742404890424e8e18cfdff8d9384cf25088942208d4de48995c8fbffffc74424080500000089742404890c24e8bb8cfdff8883a8cf2508'], [134749461, 134749713, '90362562dae75f19489efdf7235782b66bad92f74f8957d940ffc63367be6f35', '8d4de4c74424081400000089742404890c24e8d48afdffa8108883fccf2508740e0fb7839ecf2508668983a0cf25088d45e4c74424081500000089742404890424e8a58afdff8b95ccfbffffc6828300000000c7427d0000000066c7828100000000000fb6d0f6c20274198b8dccfbffff0fb6818300000080818300000001c644087d01f6c20474198b8dccfbffff0fb6818300000080818300000001c644087d02f6c20874198b8dccfbffff0fb6818300000080818300000001c644087d03f6c21074198b8dccfbffff0fb6818300000080818300000001c644087d0483e22074198b95ccfbffff0fb6828300000080828300000001c644107d05'], [134749926, 134750000, 'c6dca946809528815c79b2014547bc878b8cdbd0365916ab214c46b2d1ce8c15', '8d45e4c74424081d00000089742404890424e80389fdff8d55e466898314d02508c74424081e00000089742404891424e8e588fdff83c6013bb5d8fbffff888312d025080f8510fbffff'], [134849090, 134849174, 'b4e1911152319527a2abaf86d39fa398486fa124476b8e37422eea3a5da7f9de', '0fb7db0fb6c069d39800000089442424c7442420000000008974240c0fb782a0cf2508897c2410895c24048944241c0fb7829ecf2508894424180fb6c1894424140fb645f3894424088b4508890424e8cafaffff'], [134848000, 134848087, '939f023932555da18478d778f30f8255ff09e0b7dee4925544cb7efae6683b5a', '893c24e8a8acffff0fb645c8c607016689773088472a0fb755d0807dcd006689572e0f85ef020000807de3050f871e0300000fb655e366c7472c00008897a80000008b55e8807dd7010fb742026689470e0f86e9020000'], [134969219, 134969297, '69b9e7e5fe343f9a3f88650befafd6421a627623cafaabb5596bd5750ae75b84', '8db880cf25080fb68783000000890424e86885fcffc744241801000000c744241402000000895c240c897424100fb644387d894424088b8d50f6ffff8d8558f6ffff890424894c2404e80f2afeff']]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def bounded(path, cap):
    require(not path.is_symlink(), 'Symbolic source rejected')
    with path.open('rb') as handle:
        raw = handle.read(cap + 1)
    require(len(raw) <= cap, 'Source exceeds limit')
    return raw


def verify():
    require(digest(WINDOWS) == WINDOWS_SHA, 'Window inventory changed')
    for lo, hi, pin, encoded in WINDOWS:
        raw = bytes.fromhex(encoded)
        require(len(raw) == hi - lo and sha(raw) == pin, 'Window changed')
    report = bounded(ROOT / 'docs/research/shop66-purchase-candidate.md', 100_000).decode()
    item = json.loads(report.split('<!-- T091-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    require(item['source_sha256']['s_item.frm'] == ITEM_FRM_SHA, 'Item schema origin changed')
    require(digest(item['fields']) == ITEM_COLUMNS_SHA and len(item['fields']) == 50,
            'Item columns changed')
    tree = ast.parse(bounded(ROOT / 'tools/research_core_save.py', 100_000).decode())
    source = next(ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SOURCES'
                                                      for t in n.targets))
    frm = source['/var/lib/mysql/S_Data/s_monster.frm']
    require(frm == MONSTER_FRM, 'Monster schema archive changed')
    columns = [c.decode('ascii') for c in bytes.fromhex(frm['anchors'][0][1]).rstrip(b'\x00\xff').split(b'\xff')]
    require(len(columns) == 31, 'Monster column count changed')
    require([item['fields'][i] for i in (0,5,6,43,46)] ==
            ['idx','type','maxCnt','duration','duration_type'], 'Item field mapping changed')
    require([columns[i] for i in (0,3,5,20,21,29,30)] ==
            ['type','start_base_level','sexratio','restrict_type','sp','duration','duration_type'],
            'Monster field mapping changed')
    return {'status': 'PASS', 'mode': 'archive-only', 'windows': len(WINDOWS),
            'window_bytes': sum(hi-lo for lo,hi,_,_ in WINDOWS),
            'item_schema_columns': 50, 'monster_schema_columns': 31,
            'current_target_rows_read': 0, 'live_or_memory_verified': False,
            'random_functions_executed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    result = verify()
    if args.full_source:
        server = bounded(SERVER, 3_000_000)
        assembly = bounded(ASM, 12_000_000)
        require(sha(server) == SERVER_SHA and sha(assembly) == ASM_SHA, 'Original source changed')
        require(server[:6] == b'\x7fELF\x01\x01', 'Not ELF32 LE')
        offset = struct.unpack_from('<I', server, 28)[0]
        stride, count = struct.unpack_from('<HH', server, 42)
        maps = [struct.unpack_from('<8I', server, offset + stride*i) for i in range(count)]
        for lo, hi, pin, encoded in WINDOWS:
            candidates = [m for m in maps if m[0] == 1 and m[2] <= lo < hi <= m[2]+m[4]]
            require(len(candidates) == 1, 'Window mapping differs')
            mapping = candidates[0]
            at = mapping[1] + lo - mapping[2]
            require(server[at:at+hi-lo] == bytes.fromhex(encoded), 'Original window differs')
        result.update(mode='full-source', original_sources_reauthenticated=2)
    else:
        result['original_sources_reauthenticated'] = 0
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

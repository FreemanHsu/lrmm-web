"""T029 finite static audit. No network, subprocess, game access, DB or file writes.
Default: archived excerpts only; --root-image and --server: exact local source replay.
The image must be an OFFLINE ext3 partition snapshot, never a running VM disk.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

SOURCES = {'/root/mm2/server/zs1/ZoneServer': {'anchors': [[110150,
                                                  'c7442404fc9b12088954240cbacdcccccc894424108b450cf7e28d85d2fbffff890424c1ea038d149201d229550c8b550c89542408'],
                                                 [60883, 'c64104000fb6856cffffff8d59048843018b4604'],
                                                 [61692, 'c64104010fb645ac8d5904884301'],
                                                 [140871, '0fb64101894424200fb6018944241c'],
                                                 [241350, 'e86574feff'],
                                                 [257874, 'e869beffff'],
                                                 [647680, 'e84b10faff'],
                                                 [236515,
                                                  'c74424080b00000089742404890c24e8098cfdff8b95c8fbffff8d4de4894230'],
                                                 [238193, '69c0980000008b80b4cf2508894220'],
                                                 [503868, '8b42208986b8040000'],
                                                 [512620, '8b450c8b0885c90f8e8c010000'],
                                                 [512730,
                                                  '0fb7918e0000008b4d080fb7411269c0980000000fb7809ecf25086639c2772ac7'],
                                                 [512762,
                                                  'c744240480969800c7042401000000e832c3fcff31d283e80139c67779'],
                                                 [512804,
                                                  '6629c26683fa0976cd6683fa130f86dd0000006683fa1d0f87340200008d04b6b91f85eb51c1e004f7e189d6c1ee05eba5'],
                                                 [512853,
                                                  '31d25250df2c2483c40853df042483c404d835c07b1208dec9d9ad5ce6ffffdfbd'],
                                                 [513044, '6bce5ab81f85eb51f7e189d6c1ee05e9d2feffff'],
                                                 [513397,
                                                  '6683fa27761b6683fa319077286bce3cb81f85eb51f7e189d6c1ee05e964fdffff6bce46b81f85eb51f7e189d6c1ee05e950fdffff6bce32b81f85eb51f7e189d6c1ee05e93cfdffff'],
                                                 [916416, '0000c842'],
                                                 [924668,
                                                  '73656c6563742069645f6964782c206865726f5f6f726465722c2073657269616c2c20706f736974696f6e2c2068656e63685f6f726465722c206d6f6e737465725f747970652c206e616d652c207365782c2073746174652c206d69786e756d2c20626173656c6576656c2c206d61785f626173656c6576656c2c206578702c2073706565645f6d6f76652c2073706565645f61747461636b2c2073706565645f736b696c6c2c207374722c206465782c2061696d2c206c75636b2c2061702c2064702c2068632c2068642c2068702c206d702c206d617868702c206d61786d702c206974656d302c206974656d312c206974656d322c2067726f777468747970652c20726163655f76616c2c2069676e5f6174745f636e742c206164645f646566656e73655f636e742c20656e6368616e745f67726164652c206974656d5f736c6f745f746f74616c2c206974656d5f6964785f302c206974656d5f73657269616c5f302c206974656d5f6475726174696f6e5f302c206974656d5f6964785f312c206974656d5f73657269616c5f312c206974656d5f6475726174696f6e5f312c206974656d5f6964785f322c206974656d5f73657269616c5f322c206974656d5f6475726174696f6e5f322c206475726174696f6e2c20554e49585f54494d455354414d50286c6173745f636865636b5f74696d65292066726f6d20755f68656e63685f25642077686572652069645f6964783d257520414e44206865726f5f6f726465723d256420414e4420706f736974696f6e20213d20256420257300'],
                                                 [928260,
                                                  '696e7365727420696e746f202573202869645f6964782c206865726f5f6f726465722c2073657269616c2c20706f736974696f6e2c2068656e63685f6f726465722c206d6f6e737465725f747970652c206e616d652c207365782c2073746174652c206d69786e756d2c20626173656c6576656c2c206d61785f626173656c6576656c2c206578702c207374722c206465782c2061696d2c206c75636b2c2068702c206d702c2067726f777468747970652c20726163655f76616c2c20656e6368616e745f67726164652c206974656d5f736c6f745f746f74616c2c206974656d5f6964785f302c206974656d5f73657269616c5f302c206974656d5f6475726174696f6e5f302c206974656d5f6964785f312c206974656d5f73657269616c5f312c206974656d5f6475726174696f6e5f312c206974656d5f6964785f322c206974656d5f73657269616c5f322c206974656d5f6475726174696f6e5f322c206475726174696f6e2c206c6173745f636865636b5f74696d65292076616c7565732825752c25642c256c6c752c25642c25642c25642c272573272c25642c25642c25642c25642c25642c256c6c752c25642c25642c25642c25642c25642c25642c25642c25642c25642c2025642c25642c256c6c752c25752c25642c256c6c752c25752c25642c256c6c752c25752c2025752c46524f4d5f554e495854494d45282575292900'],
                                                 [929281, '755f68656e63685f256400']],
                                     'sha256': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'},
 '/root/mm2/server/zs1/myzone.cfg': {'anchors': [[303, '3131320d0a']],
                                     'sha256': '62f2926fe8a3a991b434c7173eb03810a876ac35471887e873e4164383107101'},
 '/var/lib/mysql/S_Data/s_mob.MYD': {'anchors': [[53455,
                                                  '0333313603313132013001300130013001300132013001300130013001300130033337340ab3acbcb6d1bdd1bdc4f101310135033331320232350130013001300130013001300130013001300130013002313001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130'],
                                                 [53607,
                                                  '03333334033131320130013001300130013001310130013001300130013001300334313906d1a9b5d8caa801310135033333300232350130013001300130013001300130013001300130013002313001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130'],
                                                 [53756,
                                                  '03333339033131320130013001300130013001310130013001300130013001300333373308b3acbcb6bfe1c2ea01310135033333350232350130013001300130013001300130013001300130013002313001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130'],
                                                 [54060,
                                                  '033336360331313203313132013001300130013001310132013001300130013001300333373204c0b6c1fa013101350333363202313002313001300130013001300130013001300130013001300231300231300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130']],
                                     'sha256': 'ad698a37ce0339d7a8b9fd0d493803702d91f958c3ca5881f7e90362c34d4e33'},
 '/var/lib/mysql/S_Data/s_mob.frm': {'anchors': [[23051,
                                                  '696478ff7a6f6e655f69647830ff7a6f6e655f69647831ff7a6f6e655f69647832ff7a6f6e655f69647833ff7a6f6e655f69647834ff7a6f6e655f69647835ff62697274685f7a6f6e655f6c617965726e756d30ff62697274685f7a6f6e655f6c617965726e756d31ff62697274685f7a6f6e655f6c617965726e756d32ff62697274685f7a6f6e655f6c617965726e756d33ff62697274685f7a6f6e655f6c617965726e756d34ff62697274685f7a6f6e655f6c617965726e756d35ff6d6f76655f74797065ff6d6f6e737465725f74797065ff6e616d65ff616772657373697665ff73696768745f72616e6765ff6d6f626974656d5f696478ff6170706561725f7261746530ff6170706561725f7261746531ff6170706561725f7261746532ff6170706561725f7261746533ff6170706561725f7261746534ff6170706561725f7261746535ff776169745f74696d6530ff776169745f74696d6531ff776169745f74696d6532ff776169745f74696d6533ff776169745f74696d6534ff776169745f74696d6535ff696e74657276616c5f74696d6530ff696e74657276616c5f74696d6531ff696e74657276616c5f74696d6532ff696e74657276616c5f74696d6533ff696e74657276616c5f74696d6534ff696e74657276616c5f74696d6535ff6c6966655f74696d6530ff6c6966655f74696d6531ff6c6966655f74696d6532ff6c6966655f74696d6533ff6c6966655f74696d6534ff6c6966655f74696d6535ff756e61626c655f61747461636b5f6c6179657230ff756e61626c655f61747461636b5f6c6179657231ff756e61626c655f61747461636b5f6c6179657232ff756e61626c655f61747461636b5f6c6179657233ff756e61626c655f61747461636b5f6c6179657234ff756e61626c655f61747461636b5f6c6179657235ff626c6f636b696e675f6c6179657230ff626c6f636b696e675f6c6179657231ff626c6f636b696e675f6c6179657232ff626c6f636b696e675f6c6179657233ff626c6f636b696e675f6c6179657234ff626c6f636b696e675f6c6179657235ff626c6f636b696e675f76616c756530ff626c6f636b696e675f76616c756531ff626c6f636b696e675f76616c756532ff626c6f636b696e675f76616c756533ff626c6f636b696e675f76616c756534ff626c6f636b696e675f76616c756535ff00']],
                                     'sha256': '82b7d9c5f14d851803d69edb9e6b2bc5e4a0cab1451344929146fe1cdeb8809f'},
 '/var/lib/mysql/S_Data/s_monster.MYD': {'anchors': [[29204,
                                                      '0333373204c0b6c1fa01300331323006333531303030023530013304313130300431313030043530303004353030300130'],
                                                     [29304,
                                                      '0333373308b3acbcb6bfe2c2ea01360331303706323733303030023530013304313130300431313030043530303004353030300130'],
                                                     [29411,
                                                      '033337340ab3acbcb6d1bdd1bdc4f101370331303106323337303030023530013304313130300431313030043530303004353030300130'],
                                                     [34132,
                                                      '0334313906d1a9b5d8caa8013203313036063236373030300235300133043131303004313130300435303030043530303003333234']],
                                         'sha256': 'd278d11239c06fafddeb10469b41beb048de5d30be156f0d24272d91e8a7477e'},
 '/var/lib/mysql/S_Data/s_monster.frm': {'anchors': [[13657,
                                                      '74797065ff6e616d65ff72616365ff73746172745f626173655f6c6576656cff7072696365ff736578726174696fff73706565645f6d6f7665ff73706565645f61747461636bff68656e63685f73706565645f61747461636bff73706565645f736b696c6cff68656e63685f73706565645f736b696c6cff636f72655f72617465ff737461745f72617465ff48656e63685374617452617465ff6c6f6f745f74797065ff68705f72617465ff68656e63685f68705f72617465ff6578705f72617465ff61747461636b5f72616e6765ff68656e63685f61747461636b5f72616e6765ff72657374726963745f74797065ff7370ff736b696c6cff61747461636b5f72616e67655f7831ff61747461636b5f72616e67655f7832ff61747461636b5f72616e67655f7931ff61747461636b5f72616e67655f7932ff7573655f6974656d5f74797065ff6d69785f7265737472696374ff6475726174696f6eff6475726174696f6e5f74797065ff00']],
                                         'sha256': 'f260585d30d2ddaaf92c3bb94a01938cc3a7468cd61f76d5a9ad979e69391bbc'},
 '/var/lib/mysql/S_Data/s_zone.MYD': {'anchors': [[5390,
                                                   '033131320ce8b1a1e78999e6b5b7e5b2b8013103323534013001300331303003313430013201310431303030013001300130013001300131013001300130']],
                                      'sha256': 'f592e11c8f340ad2f2cc6f4d27117d884dba7344c7b80d055d6832ba3b639bb0'},
 '/var/lib/mysql/S_Data/s_zone.frm': {'anchors': [[13302,
                                                   '696478ff6e616d65ff6d6f625f61626c65ff7265766976655f7a6f6e655f6c617965726e756dff6e6f6e506b5a6f6e654c617965726e756dff6475616c5f7a6f6e655f6c617965726e756dff6d696e5f6d6f62ff6d61785f6d6f62ff6d6f625f70657275736572ff6d696e5f6c6576656cff6d61785f6c6576656cff7265737472696374696f6eff6974656d5f696478ff436f6c6c6973696f6e4c61796572ff526f6f745a6f6e65ff4162696c697479ff6d6f625f64616d6167655f72617465ff506b5a6f6e65466c6167ff64726f706974656d696478ff64726f704974656d436f6e64ff00']],
                                      'sha256': '717849678b3ef89e02b3de7c8885110faf3394aebc905a25aab755b6da1de1bd'},
 '/var/lib/mysql/gamedata/u_hench_1.frm': {'anchors': [[10021,
                                                        '69645f696478ff6865726f5f6f72646572ff73657269616cff706f736974696f6eff68656e63685f6f72646572ff6d6f6e737465725f74797065ff6e616d65ff736578ff7374617465ff6d69786e756dff626173656c6576656cff6d61785f626173656c6576656cff657870ff73706565645f6d6f7665ff73706565645f61747461636bff73706565645f736b696c6cff737472ff646578ff61696dff6c75636bff6170ff6470ff6863ff6864ff6870ff6d70ff6d61786870ff6d61786d70ff6974656d30ff6974656d31ff6974656d32ff67726f77746874797065ff726163655f76616cff69676e5f6174745f636e74ff6164645f646566656e73655f636e74ff656e6368616e745f6772616465ff6974656d5f736c6f745f746f74616cff6974656d5f6964785f30ff6974656d5f73657269616c5f30ff6974656d5f6475726174696f6e5f30ff6974656d5f6964785f31ff6974656d5f73657269616c5f31ff6974656d5f6475726174696f6e5f31ff6974656d5f6964785f32ff6974656d5f73657269616c5f32ff6974656d5f6475726174696f6e5f32ff6475726174696f6eff6c6173745f636865636b5f74696d65ff00']],
                                           'sha256': '5e95f8176efac5087757f5a0b1a63be7de0c9896e00cbef5d369e3459f7f997b'}}
ARCHIVE_SHA256 = '749e4677de1aac60b0160246eb8da97b7c91f6532518ed10e4efcf2f2e690b7b'


def check(ok, label):
    if not ok:
        raise ValueError(label)


def columns(table):
    key = '/var/lib/mysql/' + ('gamedata/' if table == 'u_hench_1' else 'S_Data/') + table + '.frm'
    raw = bytes.fromhex(SOURCES[key]['anchors'][0][1])
    return raw.rstrip(b'\x00\xff').split(b'\xff')


def values(raw):
    result = []
    offset = 0
    while offset < len(raw):
        size = raw[offset]
        offset += 1
        check(0 < size <= 80 and offset + size <= len(raw), 'bad archived field')
        result.append(raw[offset:offset + size])
        offset += size
    return result


def rows(table):
    names = [x.decode('ascii') for x in columns(table)]
    return [dict(zip(names, values(bytes.fromhex(h)))) for _, h in
            SOURCES['/var/lib/mysql/S_Data/' + table + '.MYD']['anchors']]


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


def level_percent(hero_level, base_level):
    difference = max(0, hero_level - base_level)
    return (100, 90, 80, 70, 60, 50)[min(difference // 10, 5)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path)
    parser.add_argument('--server', type=Path)
    args = parser.parse_args()
    check(bool(args.root_image) == bool(args.server), 'full-source requires both paths')
    encoded = json.dumps(SOURCES, sort_keys=True, separators=(',', ':')).encode()
    check(hashlib.sha256(encoded).hexdigest() == ARCHIVE_SHA256, 'archive checksum differs')
    check([len(columns(t)) for t in ('u_hench_1', 's_monster', 's_mob', 's_zone')] == [48, 31, 61, 20], 'column counts')
    required = b'id_idx hero_order serial position hench_order monster_type name'.split()
    check(columns('u_hench_1')[:7] == required, 'pet identity schema')
    monsters = rows('s_monster')
    expected = [(372, 120, 0), (373, 107, 0), (374, 101, 0), (419, 106, 324)]
    check([(int(r['type']), int(r['start_base_level']), int(r['core_rate'])) for r in monsters] == expected, 'monster prefixes')
    mobs = rows('s_mob')
    check([(int(r['idx']), int(r['monster_type'])) for r in mobs] == [(316, 374), (334, 419), (339, 373), (366, 372)], 'spawn identity')
    check(all(r['zone_idx0'] == b'112' for r in mobs), 'map112 spawn')
    zone = rows('s_zone')[0]
    check(zone['idx'] == b'112' and zone['mob_able'] == b'1', 'map112 enabled locally')
    for difference, expected_percent in [(0,100),(9,100),(10,90),(19,90),(20,80),(29,80),(30,70),(39,70),(40,60),(49,60),(50,50),(199,50)]:
        check(level_percent(200, 200-difference) == expected_percent, 'level boundary model')
    count = 0
    if args.root_image:
        source = Ext3Snapshot(args.root_image)
        try:
            for path, spec in SOURCES.items():
                data = source.file(path)
                check(hashlib.sha256(data).hexdigest() == spec['sha256'], 'source SHA differs: ' + path)
                for offset, h in spec['anchors']:
                    anchor = bytes.fromhex(h)
                    check(data[offset:offset+len(anchor)] == anchor, 'source anchor differs: ' + path)
                count += 1
            server = args.server.read_bytes()
            check(hashlib.sha256(server).hexdigest() == SOURCES['/root/mm2/server/zs1/ZoneServer']['sha256'], 'server copy SHA differs')
        finally:
            source.handle.close()
    print(json.dumps({'status':'passed', 'mode':'full-source' if args.root_image else 'archive-only',
                      'source_files_checked':count, 'archived_anchors':sum(len(s['anchors']) for s in SOURCES.values()),
                      'pet_table':'gamedata.u_hench_1', 'monsters':expected,
                      'level200_percent':[level_percent(200, x[1]) for x in expected],
                      'live_sql_executed':False, 'new_random_core_observed':False}, ensure_ascii=False))


if __name__ == '__main__':
    main()

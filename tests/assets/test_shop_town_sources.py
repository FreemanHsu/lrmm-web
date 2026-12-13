"""Recheck the town supplies against the player's offline 1707 static files."""
import _paths
import re
import struct
import unittest

from research_basic_shop import static_member
from research_ordinary_consumables import matching_rows
from research_quest_entry import DATA, IMAGE, TABLE, RawExt, crypt, digest, member, row
from shop_towns import TOWNS, town_purchase_profile
from stat_item_session import capabilities


class TownSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fs = RawExt(IMAGE)
        try:
            cls.npc = member(fs, 's_npc.MYD')
            cls.sale = static_member(fs, 's_npc_sale.MYD')
            cls.items = member(fs, 's_item.MYD')
            schema = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', member(fs, 's_item.frm'))
            start = schema.index(b'idx')
            cls.fields = [k.decode() for k in schema[start:start+50]]
        finally:
            fs.f.close()

    def test_menus_and_locations(self):
        self.assertEqual(digest(self.npc), '8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed')
        services = [(n, 2, z, title, offset) for n, (z, title, offset, _) in TOWNS.items()]
        services.extend([(86, 3, '060', '仓库管理员', 4090), (88, 3, '067', '仓库管理员', 4185),
                         (19, 4, '060', '合成助手', 877), (21, 4, '067', '合成助手', 974)])
        for n, kind, zone, title, offset in services:
            with self.subTest(resource=n):
                fields = row(self.npc, offset, 10, n)['fields']
                self.assertEqual(fields[2:4], [str(kind), str(int(zone))])
                code = (DATA/f'script/N{n:04}.sct').read_bytes()
                lines = crypt(code, 123, TABLE[500]).decode('gb18030').splitlines()
                header = lines[0].split('\t')
                self.assertEqual((header[0], header[1], header[5]), (str(n), title, str(kind)))
                if kind == 2:
                    self.assertEqual(fields[7:9], ['2', '50'])
                    self.assertEqual(lines[-1].strip(), '买@卖')
                if kind == 3:
                    self.assertIn('开启仓库', lines[-1])
                if kind == 4:
                    self.assertIn('恢复宠物@合成@确认合成技巧', lines[-1])

    def test_growth_supplies_and_non_sale_targets(self):
        sale = [(n, item, kind, ratio) for mark, n, kind, item, ratio in struct.iter_unpack('<BHBIH', self.sale)
                if mark == 255]
        potions = {p['item'] for p in capabilities()['profiles']}
        for n, expected in ((58, (299, 4366, 4367, 4368, 4374, 4375, 4376)),
                            (60, (4366, 4367, 4368, 4370, 4374, 4375, 4376, 4377, 4378)),
                            (90, (3704, 3705, 4368, 4370, 4376, 4379, 4381, 8617, 8618, 8620))):
            self.assertEqual({item for merchant, item, k, r in sale if merchant == n
                              and (k, r) == (2, 50) and item in potions}, set(expected))
        self.assertTrue({4410, 4411, 4419, 4420, 4421, 4422, 4423, 4435, 4436, 5914, 5925}
                        .isdisjoint(item for _, item, _, _ in sale))

    def test_catalog_and_generation(self):
        self.assertEqual(digest(self.sale), '21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc')
        self.assertEqual(digest(self.items), '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348')
        offers = {(n, item) for mark, n, kind, item, ratio in struct.iter_unpack('<BHBIH', self.sale)
                  if mark == 255 and kind == 2 and ratio == 50}
        for n, (_, _, _, items) in TOWNS.items():
            for item in items:
                with self.subTest(resource=n, item=item):
                    self.assertIn((n, item), offers)
                    profile = town_purchase_profile(n, item)
                    self.assertIsNotNone(profile)
                    if profile['type'] != 1:
                        continue
                    matches = [(offset, dict(zip(self.fields, values)))
                               for offset, values, _ in matching_rows(self.items, item, 50)
                               if all(v.isdecimal() for i, v in enumerate(values) if i != 1)]
                    self.assertEqual(len(matches), 1)
                    offset, values = matches[0]
                    self.assertEqual(profile['source_item_offset'], offset)
                    self.assertEqual(len(profile['configuration']), 22)
                    self.assertEqual(profile['configuration'],
                                     {k: int(values[k]) for k in profile['configuration']})

"""Uses only the local web cache and published aggregates, never a live session."""
from collections import Counter
import unittest
from unittest.mock import patch

import _paths
import review_world_delivery as delivery


class WorldDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = delivery.read_rows(delivery.REPORT)
        cls.rows = delivery.unique(rows, lambda r: r['地图'])
        cls.online = {z: int(r['百轮在线代数']) for z, r in cls.rows.items() if r['百轮在线代数'] != '0'}

    def test_public_reproduction_and_counts(self):
        self.assertEqual(delivery.generate(self.online), delivery.REPORT.read_bytes())
        self.assertEqual(len(self.rows), 201)
        self.assertEqual(len(self.online), 30)
        self.assertEqual(sum(self.online.values()), 780)
        self.assertEqual(sum(r['本地资源'] == '已核' for r in self.rows.values()), 40)
        self.assertEqual(Counter(r['九阶段网页实玩'] for r in self.rows.values()),
                         {'未计': 174, '途经': 2, '受阻': 1, '新增': 7, '复验': 17})

    def test_arrival_resources_and_completed_visit_are_separate(self):
        for z in ('023', '130', '160'):
            self.assertEqual(self.rows[z]['原服到达'], '已见')
            self.assertEqual(self.rows[z]['九阶段网页实玩'], '未计')
        self.assertEqual(self.rows['131']['九阶段网页实玩'], '受阻')
        self.assertEqual(self.rows['111']['九阶段网页实玩'], '复验')
        self.assertIn('500 GP', self.rows['111']['具体玩法或受阻原因'])
        self.assertIn('11格', self.rows['038']['版本差异'])
        self.assertEqual(self.rows['184']['本地资源'], '已核')
        self.assertEqual(self.rows['184']['原服到达'], '未见')
        self.assertEqual(self.rows['184']['小图提示数'], '0')
        self.assertEqual(self.rows['009']['本地资源'], '未登记')
        self.assertEqual(self.rows['009']['物品号'], '941')
        self.assertIn('排除', self.rows['255']['风险与复验条件'])

    def test_no_transfer_of_another_maps_audit_count(self):
        wrong = self.online.copy()
        wrong['184'] = wrong.pop('111')
        with patch.object(delivery, 'resources', side_effect=lambda registry: registry):
            with self.assertRaisesRegex(ValueError, '独立到达依据'):
                delivery.generate(wrong)

    def test_wrong_map_and_unpinned_file_fail(self):
        with self.assertRaisesRegex(ValueError, '地图脚本绑定'):
            delivery.decode_script(b'world["003"] = {};', 'world["002"] = ', ';')
        with self.assertRaisesRegex(ValueError, '缓存与资源清单'):
            delivery.checked('minimap/maps.js', {})

    def test_duplicate_minimap_slice_fails_even_with_all_map_ids(self):
        read = delivery.checked
        def swap(name, files):
            raw = read(name, files)
            if name == 'minimap/maps.js':
                return raw.replace(b'"y":140,', b'"y":0,', 1)
            return raw
        with patch.object(delivery, 'checked', side_effect=swap):
            with self.assertRaisesRegex(ValueError, '小图切片'):
                delivery.resources(delivery.world.registries())

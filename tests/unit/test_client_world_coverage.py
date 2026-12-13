"""Only checked-in configuration projections and synthetic visit rows."""
import csv
import io
import re
import unittest
from unittest.mock import patch

import _paths
import client_world_coverage as coverage


class ClientWorldCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = coverage.generate()
        cls.report = cls.output['coverage.md']
        cls.rows = {r[0][:3]: r for line in cls.report.splitlines()
                    if re.match(r'^\|[0-9]{3} ', line) for r in [line.strip('|').split('|')]}
        cls.gates = list(csv.DictReader(io.StringIO(cls.output['coverage-gates.tsv']), delimiter='\t'))
        cls.sources = {int(r['id'].split(':')[1]): r
                       for r in coverage.read_rows(coverage.S0 / 'c/gates.csv')}

    def test_reproducible_and_current(self):
        self.assertEqual(coverage.generate(), self.output)
        for name, content in self.output.items():
            self.assertEqual((coverage.OUT / name).read_bytes(), content.encode('utf-8'))

    def test_real_noncontiguous_configuration_ids_and_historical_evidence(self):
        configured = {r['id'] for r in coverage.read_rows(coverage.S0 / 'c/maps.csv')
                      if r['configured'] == '1'}
        self.assertEqual(len(self.rows), 201)
        self.assertEqual(configured, set(self.rows))
        self.assertIn('255', self.rows)
        self.assertEqual({z for z, row in self.rows.items() if row[8] == '实玩·六'}, coverage.SIX)
        self.assertEqual(sum(r[2] in ('早期', '六期') for r in self.rows.values()), 37)
        self.assertEqual(sum(r[4].split('/')[0] == '057' for r in self.rows.values()), 32)
        self.assertEqual(sum(r[4].split('/')[0] == '111' for r in self.rows.values()), 4)
        self.assertEqual(self.rows['130'][4], '无门/0')
        self.assertEqual(self.rows['031'][8], '探路·六')
        self.assertEqual(self.rows['038'][8], '静态·六')
        self.assertIn('对象', self.rows['031'][10])
        self.assertIn('格11', self.rows['038'][10])
        self.assertEqual(self.rows['183'][5], '5/19')
        self.assertEqual(self.rows['114'][8], '有限往返·114')

    def test_directions_preserve_multiple_exits_and_anomalies(self):
        self.assertEqual(len(self.gates), 140)
        self.assertEqual({int(g['s_gate偏移']) for g in self.gates}, set(range(0, 1260, 9)))
        self.assertEqual(sum(g['六期步行表'] == '1' for g in self.gates), 80)
        self.assertEqual(sum(g['静态异常'] != '-' for g in self.gates), 26)
        self.assertEqual(sum(g['精确反向偏移'] == '-' for g in self.gates), 18)
        self.assertEqual({(g['源图'], g['目标图']) for g in self.gates if g['地图级反向'] == '0'},
                         {('095', '094'), ('099', '098')})
        self.assertEqual({(g['源属性'], g['目标层'], g['六期步行表']) for g in self.gates
                          if g['源图'] == '036' and g['目标图'] == '038'},
                         {('101', '102', '0'), ('102', '101', '1')})
        self.assertEqual({g['目标图'] for g in self.gates if '源属性多义' in g['静态异常']},
                         {'181', '182'})

    def test_rejects_wrong_bounds_duplicate_and_invented_reverse(self):
        def parse(body):
            return coverage.read_routes('const rows={\n' + body + '\n};', self.sources)
        good = "'002:063':[101,[233,238,84,104],104,[43,45,188,195],[233,89]]"
        self.assertEqual(parse(good), {0})
        for bad in [good.replace('104,[43', '104,[48'), good + ',\n' + good,
                    good.replace('002:063', '094:095'), good.replace('233,89', '0,0')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad)

    def test_increment_does_not_promote_passage_or_count_repeat_visits(self):
        def row(z, result, gates):
            return dict(zip(coverage.CHANGE_FIELDS,
                            [z, result, '入口', '移动', '交互', '离图', '未触发', '无', gates, 'trip.md']))
        rows = [row('038', '实玩', '333,378'), row('038', '实玩', '378'),
                row('031', '途经', '261'), row('057', '实玩', '432'), row('085', '受阻', '-')]
        with patch.object(coverage, 'evidence', return_value='038 031 057 085'), \
                patch.object(coverage, 'read_changes', return_value=rows):
            out = coverage.generate()
        self.assertIn('本期新增实玩 1 图，复验 1 图', out['coverage.md'])
        self.assertNotIn('待实玩', next(l for l in out['coverage.md'].splitlines() if l.startswith('|038 ')))
        self.assertEqual(out['coverage-gates.tsv'].count('trip.md'), 4)

    def test_incomplete_rows_or_unrelated_gates_cannot_grant_credit(self):
        row = dict(zip(coverage.CHANGE_FIELDS, ['038', '实玩', '入口', '移动', '战斗', '离图',
                                                 '未触发', '无', '333', 'trip.md']))
        with patch.object(coverage, 'evidence', return_value='038 115'):
            for change in ({'合法进入': '-'}, {'离开落点': ''}, {'资源缺口': '-'},
                           {'地图': '115'}, {'步行门偏移': '432'}, {'步行门偏移': '333,333'},
                           {'结论': '受阻'}, {'地图': '057'}, {'地图': '999'}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    coverage.additions([dict(row, **change)], self.rows, coverage.BASE | coverage.STATIC,
                                       self.sources)
        with self.assertRaises(ValueError):
            coverage.evidence('../secret.md')

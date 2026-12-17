"""Read only public checked-in sources. Never touch any run or private sample."""
import copy
import json
import unittest
from unittest.mock import patch

import review as r


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = r.m.catalog()
        cls.rows = r.build(cls.data)
        cls.index = {item['id']:item for item in cls.rows}

    def test_complete(self):
        self.assertEqual(352,len(self.index))
        self.assertEqual({row['id'] for row in self.data['items']},set(self.index))
        self.assertEqual((r.HERE/'review.tsv').read_bytes(),r.render(self.rows).encode())
        self.assertTrue(all('result' not in row and 'actual' not in row for row in self.rows))
        self.assertEqual(sum('不执行旧动作' in row['real_action'] for row in self.rows),75)

    def test_anchors(self):
        for spec in ('world@not_here_223344','guild@function members','c:../../private.json@id'):
            with self.subTest(spec=spec),self.assertRaises(ValueError):
                r.locate(spec,False)
        first = (r.HERE/'scope.txt').read_text().splitlines()[1]
        with self.assertRaises(ValueError):
            r.groups([first,first])
        with self.assertRaises(ValueError):
            list(r.expand('I73-68'))

    def test_no_same_name_equivalence(self):
        self.assertIn('weaken',self.index['B68']['publication'])
        self.assertIn('毒伤',self.index['B68']['expected'])
        self.assertIn('354',self.index['W45']['publication'])
        self.assertIn('357',self.index['W48']['publication'])
        self.assertIn('本人',self.index['W07']['static_scope'])
        self.assertIn('队伍',self.index['W08']['static_scope'])
        self.assertNotEqual(self.index['W07']['code'],self.index['W08']['code'])

    def setUp(self):
        self.record = dict(result='待验',run='-',observations='-')
        row = dict(dict.fromkeys(r.m.ROW,'范围外，未核'),id='K30',action='取消报价',
                   actual='取消后余额不变',gap='重登未核',result='待验')
        self.payload = dict(date='2026-12-17',worktree='codex/client-11',commit=r.m.BASE,
                            binary='a'*64,package='b'*64,content=r.PIN,schema='15',
                            system='离线样例',browser='离线样例',sample='单元测试',channel='合成',
                            evidence='docs/evidence/client-phase-11/test.md',reviewer='单元测试',rows=[row])
        self.report = '合成 '+'b'*64+'\nK30 取消报价 取消后余额不变 重登未核'

    def prepare(self,payload=None,record=None,report=None,target=None):
        with patch.object(r,'report_path',return_value=self.report if report is None else report):
            return r.prepare('K30',payload or self.payload,record or self.record,target or {})

    def test_single_partial(self):
        before = copy.deepcopy(self.payload)
        self.assertEqual(self.prepare(),before)
        self.assertEqual(self.payload,before)
        self.assertEqual(r.gap(self.record),'无矩阵记录')
        self.assertEqual(r.gap(dict(self.record,run='a',observations='a')),'有待验样本')

    def test_no_signing_or_batch(self):
        row, = self.payload['rows']
        for rows in ([],[row,row],[dict(row,id='K29')],[dict(row,gap='无')],[dict(row,supersedes='abc')],
                     *[[dict(row,result=status)] for status in ('通过','不适用','失败')]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                self.prepare(dict(self.payload,rows=rows))

    def test_no_overwrite_or_cross_version(self):
        for change in (dict(result='通过'),dict(run='a'),dict(observations='a/合成/待验')):
            with self.assertRaises(ValueError):
                self.prepare(record=dict(self.record,**change))
        with self.assertRaises(ValueError):
            self.prepare(target={'AC':'c'*64})
        with self.assertRaises(ValueError):
            self.prepare(dict(self.payload,package=next(iter(r.m.HISTORICAL))))

    def test_report_scope(self):
        for report in ('',self.report.replace('K30','K301'),self.report.replace('取消报价','成交'),
                       self.report.replace('重登未核',''),self.report.replace('合成','自研网页')):
            with self.assertRaises(ValueError):
                self.prepare(report=report)

    def test_no_private_paths(self):
        with patch.object(r,'public',side_effect=AssertionError('unexpected file access')):
            for name in ('/private/data.json','docs/evidence/client-phase-11/../a.md',
                         'docs/evidence/client-phase-11/review/review.tsv',
                         'docs/evidence/client-phase-11/matrix/items.tsv','var/log.json'):
                with self.assertRaises(ValueError):
                    r.report_path(name)
        for sample in ('token=x','/Users/example/data','cookie','密码'):
            with self.assertRaises(ValueError):
                self.prepare(dict(self.payload,sample=sample))
        with self.assertRaises(ValueError):
            json.loads('{"rows":[],"rows":[]}',object_pairs_hook=r.m.unique)


if __name__=='__main__':
    unittest.main()

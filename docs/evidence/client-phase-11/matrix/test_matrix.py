"""Offline counterexamples. All samples stay in memory."""
import copy
from collections import Counter
import json
import unittest

import matrix as m


class MatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = m.catalog()

    def setUp(self):
        self.data = copy.deepcopy(self.catalog)
        self.target = {'AC': 'a' * 64}
        self.row = dict.fromkeys(m.ROW, '模拟测试')
        self.row.update(id='K30', result='通过', gap='无')
        self.run = dict(package=self.target['AC'], channel='自研网页', reviewer='测试',
                        rows=[self.row], sample='示例甲')

    def evaluate(self, *runs):
        return m.evaluate(self.data, list(runs) or [('test', self.run)], self.target)

    def test_baseline(self):
        records = m.evaluate(self.data, [], {})
        self.assertEqual(len(records), 398)
        self.assertEqual({r['result'] for r in records.values()}, {'待验'})
        self.assertEqual(Counter(x['finding'] for x in self.data['items']),
                         dict(局部=74, 待适配=46, 沿用=93, 变更=40, 重做=24, 延期=72, 取消=3))
        self.assertEqual(sum(r['items'] == '-' for r in self.data['web']), 8)
        self.assertIn('A2', records['I09']['batch'])
        self.assertIn('1330', records['B103']['expected'])
        self.assertIn('只读', records['I26']['expected'])
        self.assertIn('A6', records['W51']['batch'])
        self.assertIn('7200', records['11B03']['expected'])

    def test_signatures_do_not_propagate(self):
        self.run['rows'].append({**self.row, 'id': '11D01'})
        results = self.evaluate()
        self.assertEqual(results['K30']['result'], '通过')
        for key in ('11A15', 'F15', '11D01'):
            self.assertEqual(results[key]['result'], '待验')

    def test_unsigned_after_repack(self):
        self.target['AC'] = 'b' * 64
        self.assertEqual(self.evaluate()['K30']['result'], '待验')

    def test_wrong_channel(self):
        for channel in ('合成', '原服离线', '自研接口', '管理页'):
            self.run['channel'] = channel
            with self.assertRaises(ValueError):
                self.evaluate()

    def test_old_package(self):
        for sha in m.HISTORICAL:
            self.run['package'] = sha
            with self.assertRaises(ValueError):
                self.evaluate()

    def test_invalid(self):
        for field, bad in [('id', 'WEB:A01'), ('result', '部分'), ('write', ''), ('gap', '未决')]:
            with self.assertRaises(ValueError):
                self.evaluate(('bad', {**self.run, 'rows': [{**self.row, field: bad}]}))
        with self.assertRaises(ValueError):
            json.loads('{"id":"F01","id":"F02"}', object_pairs_hook=m.unique)
        self.run['rows'].append(self.row)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_negative_boundary(self):
        self.row.update(result='不适用', reason='K30 无证据')
        with self.assertRaises(ValueError):
            self.evaluate()
        self.row['id'] = 'I89'
        with self.assertRaises(ValueError):
            self.evaluate()
        self.row['reason'] = 'I89 公会资产按既定边界延期'
        self.assertEqual(self.evaluate()['I89']['result'], '不适用')

    def test_retest_after_failure(self):
        failed = ('failure', {**self.run, 'rows': [{**self.row, 'result': '失败', 'gap': '差额'}]})
        with self.assertRaises(ValueError):
            self.evaluate(failed, ('retry', self.run))
        self.row['supersedes'] = 'failure'
        self.assertEqual(self.evaluate(failed, ('retry', self.run))['K30']['run'], 'retry')

    def test_play_and_restart_separate(self):
        self.row.update(id='11B03', active_seconds=7199.9, lv50_run='growth')
        route = ('growth', {**self.run, 'sample': '示例乙', 'rows': [
            {**self.row, 'result': '待验', 'actual': '新号自然 Lv50'}]})
        with self.assertRaises(ValueError):
            self.evaluate(route, ('restored', self.run))
        self.row['active_seconds'] = 7200
        self.assertEqual(self.evaluate(route, ('restored', self.run))['11B03']['result'], '通过')
        self.run['sample'] = '示例乙'
        with self.assertRaises(ValueError):
            self.evaluate(route, ('restored', self.run))


if __name__ == '__main__':
    unittest.main()

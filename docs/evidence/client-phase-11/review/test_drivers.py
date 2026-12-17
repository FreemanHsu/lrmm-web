"""Check only public mappings. No application imports, signing or fixture access."""
from unittest import TestCase, main
from unittest.mock import patch
import drivers as d


class DriverScope(TestCase):
    def test_regeneration(self):
        rows,refs,counts=d.build()
        self.assertEqual(sum(counts.values()),352)
        self.assertEqual(counts['边界'],75)
        self.assertEqual(rows,(d.HERE/'drivers.tsv').read_text())
        self.assertEqual(refs,(d.HERE/'driver-points.tsv').read_text())
        self.assertTrue(set(d.HEAD).isdisjoint({'actual','run','reviewer','result','observations'}))

    def test_no_private_sources(self):
        for key in ('Z0','/tmp/private','../x','X1/2','a1','E01'):
            with self.assertRaises(ValueError):
                d.anchor(key)
        for row in d.read('driver-points.tsv'):
            path=d.ROOT/row['path']
            self.assertIn(d.CODE,path.parents)
            self.assertTrue(path.suffix in ('.in','.py','.js'))
            self.assertNotIn('/var/',row['path'])

    def test_specific_gaps(self):
        rows={r['id']:r for r in d.read('drivers.tsv')}
        for key,word in [('I56','删除'),('I85','取消'),('W07','实机'),('K24','多货位'),
                         ('B60','人物技能'),('K30','PG'),('B112','失败'),('W48','扣除')]:
            self.assertIn(word,rows[key]['gap'])
        self.assertEqual(rows['B112']['kind'],'条件')
        self.assertIn('controls/main.py',rows['B53']['source_lines'])
        self.assertIn('ledger.py',rows['K30']['source_lines'])
        self.assertIn('calendarcheck/observe.py',rows['W47']['source_lines'])

    def test_duplicate_and_no_claim(self):
        row='B01|网页|C68|卡片|未核其他|补核'
        for raw in (row+'\n'+row,row.replace('网页','已通过')):
            with patch.object(d.Path,'read_text',return_value=raw),self.assertRaises(ValueError):
                d.points()


if __name__=='__main__':
    main()

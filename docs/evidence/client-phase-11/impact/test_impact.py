import unittest
from unittest.mock import patch
import impact as i


class TestQueue(unittest.TestCase):
    def test_queue(self):
        runs = dict(i.history(dict(i.m.read_runs(i.m.HERE))))
        with patch.object(i.m, 'read_runs', return_value=runs.items()):
            rows = {r['id']:r for r in i.queue()}
        self.assertEqual(len(rows),396)
        self.assertFalse(any(k.startswith('11D') for k in rows))
        self.assertEqual({r['matrix_status'] for r in rows.values()}, {'待验'})
        self.assertEqual(sum(r['rc6_status']=='不适用' for r in rows.values()),75)
        self.assertIn('002-fault=party/main.py',rows['11A15']['trace'])
        self.assertEqual(rows['11B02']['rc6_runs'],'')
        self.assertIn('087-reference',rows['11B02']['references'])
        self.assertIn('recovery.py',rows['11B03']['scripts'])

    def test_relabel(self):
        row = dict.fromkeys(i.m.ROW,'旧')
        old = [('before',dict(sample='甲',rows=[row]))]
        for sample, actual in [('乙','旧'),('甲','新')]:
            with self.assertRaises(ValueError):
                i.guard(old,[('after',dict(sample=sample,rows=[dict(row,actual=actual)]))])
        i.guard(old,[('after',dict(sample='乙',rows=[dict(row,actual='新')]))])


if __name__=='__main__':
    unittest.main()

"""Interrupted ordinary craft, no external connections."""
from copy import deepcopy
import unittest

from .checkpoint import parse


class Checkpoint(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(event='entered',cid='1',epoch=1,player='A'),
                   dict(event='mined',ore=84,kills=1),
                   dict(event='lost-response',request_id='0',version=5)]
        for n in range(11):
            self.rows.append(dict(event='enhance' if n else 'craft',
                                  receipt=dict(request_id=str(n),version=n+5,
                                               result='强化成功' if n else '制作成功',replayed=not n),
                                  offer={'next':n}))

    def test_original(self):
        self.assertEqual(parse(self.rows)[3:6],(10,0,1))

    def test_reject(self):
        for field,value in [('version',20),('request_id','0'),('result','失败'),('replayed',True)]:
            rows=deepcopy(self.rows)
            rows[-1]['receipt'][field]=value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                parse(rows)
        for extra in [dict(event='mix'),dict(event='lost-response')]:
            with self.assertRaises(AssertionError):
                parse([*self.rows,extra])

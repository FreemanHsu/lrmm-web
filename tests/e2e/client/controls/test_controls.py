"""Offline card projection and manifest checks only."""
import csv
from copy import deepcopy
from pathlib import Path
import unittest

from .main import REVIEW, expected, compare, portrait


class Cards(unittest.TestCase):
    def setUp(self):
        self.pet = dict(id='p',kind=2,slot=1,place='team',effective_level=5,effective_hp=70,
                        effective_max_hp=78,effective_mp=15,effective_max_mp=26,
                        level=20,xp=279,next_xp=430)
        self.w = dict(player=dict(level=3,stats=dict(hp=90,mp=40),experience='65'),
                      game=dict(max_hp=110,max_mp=50,next_xp=99,pets=dict(list=[self.pet])))
        self.seen = [dict(name='行者 Lv.3',key='',hp='HP 90 / 110',mp='MP 40 / 50',
                          xp='累计经验 65 / 99',hover=True,hit=True),None,
                     dict(name='宠2 初宠 Lv.5',key='p',hp='HP 70 / 78',mp='MP 15 / 26',
                          xp='实际 Lv.20 279 / 430',hover=True,hit=True),None]

    def test_effective_and_actual(self):
        compare(expected(self.w),self.seen)
        for field,value in [('name','宠2 初宠 Lv.20'),('hp','HP 70 / 100'),('mp','MP 0 / 26'),
                            ('xp','实际 Lv.5 279 / 430'),('hover',False),('hit',False),('key','stale')]:
            got = deepcopy(self.seen)
            got[2][field] = value
            with self.subTest(field=field),self.assertRaises(AssertionError):
                compare(expected(self.w),got)

    def test_slot_conflict_and_retirement(self):
        rows = self.w['game']['pets']['list']
        rows.append(dict(self.pet,id='q'))
        with self.assertRaises(AssertionError):
            expected(self.w)
        for row in rows:
            row['place']='pocket'
        with self.assertRaises(AssertionError):
            compare(expected(self.w),self.seen)
        self.seen[2]=None
        compare(expected(self.w),self.seen)

    def test_portrait(self):
        image = dict(actor='p',kind='2',size=[32,32],opaque=455,colors=67,digest='e'*64,hit=True)
        title = '宠2 初宠 Lv.5\n实际 Lv.20 · 有效 Lv.5\nHP 70 / 78\nMP 15 / 26\n经验 279 / 430'
        row = dict(self.seen[2],portrait=image,title=title)
        want = expected(self.w)[2]
        self.assertEqual(portrait(self.w,2,row,want),('2','e'*64))
        for change in [dict(actor='old'),dict(kind='4'),dict(size=[32,16]),dict(hit=False),
                       dict(colors=1),dict(opaque=0),dict(digest='')]:
            with self.assertRaises(AssertionError):
                portrait(self.w,2,dict(row,portrait=dict(image,**change)),want)
        with self.assertRaises(AssertionError):
            portrait(self.w,2,dict(row,title=title.replace('Lv.20','Lv.5')),want)

    def test_matrix(self):
        wanted = {f'B{i:02}' for i in [*range(1,14),*range(38,43)]}|{f'W{i:02}' for i in range(1,7)}
        with REVIEW.open() as source:
            found = {r['id'] for r in csv.DictReader(source,delimiter='\t')}
        self.assertTrue(wanted<=found)
        lines = Path(__file__).with_name('README.md').read_text().splitlines()
        self.assertEqual([s.split('|')[1] for s in lines if s.startswith(('|B','|W'))],sorted(wanted))

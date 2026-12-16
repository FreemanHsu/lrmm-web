"""Original 1707 tree task checks. Only read verified Lua text, never run it."""
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/s0/d'))
from scan import DIR, IMG, debug

# S0-D unit, speaker, row of EndQuest, optional disabled award row and expression.
STAGES={
    3: ('D116',262,66,64,'AddHeroFreePoint(cnum,5)'),
    4: ('D118',266,36,35,'AddMoney(cnum,3000)'),
    5: ('D119',270,33,31,'AddHeroFreePoint(cnum,5)'),
    6: ('D115',259,92,86,'AddMoney(cnum,5000)'),
    7: ('D125',319,41,None,None),
    8: ('D108',202,32,None,None),
    9: ('D108',202,113,None,None),
    10: ('D113',224,63,None,None),
    11: ('D120',286,61,59,'AddMoney(cnum,10000)'),
    12: ('D123',314,47,45,'AddHeroFreePoint(cnum,5)'),
}


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
class TreeSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT/'research/s0/d/scripts.tsv').open(encoding='utf8') as stream:
            registry={r['id']:r for r in csv.DictReader(stream,delimiter='\t')}
        cls.rows={}
        for ident,rid,*_ in STAGES.values():
            if ident in cls.rows:
                continue
            path=f'{DIR}/任务quest_{rid}.lua'
            row=registry[ident]
            if (row['source'],row['status'],row['format'])!=('SNAP:'+path,'verified','source'):
                raise ValueError(ident)
            raw=debug('cat '+path)
            if sha256(raw).hexdigest()!=row['sha256'] or len(raw)!=int(row['bytes']):
                raise ValueError(ident)
            cls.rows[ident]=['']+[re.sub(r'\s+','',x) for x in raw.decode('gb18030').splitlines()]

    def test_sheet_awards_and_end_rows(self):
        for quest,(ident,_,end,line,award) in STAGES.items():
            with self.subTest(quest=quest):
                lines=self.rows[ident]
                self.assertEqual(lines[end].split('--')[0],f'EndQuest(cnum,{quest})')
                if line:
                    self.assertEqual(lines[line].split('--')[:2],['',award])
                    self.assertFalse(any(award in v.split('--')[0] for v in lines))

    def test_costs_follow_the_local_ids_in_each_function(self):
        for ident,first,start,cost,items in [
            ('D115',4,68,88,[361,363,365]),('D125',4,28,39,[367]),
            ('D108',4,35,42,[368]),('D108',54,89,108,[338,369,366]),
            ('D120',4,39,56,[376,377])]:
            lines=self.rows[ident]
            for n,item in enumerate(items):
                i=n+1
                self.assertEqual(lines[first+n].split('--')[0],f'id{i}={item}')
                self.assertEqual(lines[start+n].split('--')[0],f'count{i}=GetItemCount(cnum,id{i},0)')
                self.assertEqual(lines[cost+n].split('--')[0],f'AddItemCount(cnum,id{i},-count{i})')
        for line,item in enumerate([358,359,360],61):
            self.assertEqual(self.rows['D116'][line],f'AddItemCount(cnum,{item},-1)')
        self.assertEqual(self.rows['D118'][32].split('--')[0],'AddItemCount(cnum,362,-1)')
        for ident,line,item in [('D119',28,363),('D108',28,368),('D123',39,378)]:
            self.assertIn(f'GetItemCount(cnum,{item},0)==0',self.rows[ident][line])
        self.assertEqual(self.rows['D113'][4].split('--')[0],'id1=372')
        for line,item in zip([48,52,56,60],[302,303,304,373]):
            self.assertEqual(self.rows['D113'][line].split('--')[0],f'AddItemCount(cnum,{item},1)')
            self.assertEqual(self.rows['D113'][line+1].split('--')[0],'AddItemCount(cnum,id1,-1)')

"""Festival scripts are not proof of live service. Read only, never execute Lua."""
import csv
import os
import unittest

from _paths import ROOT
from npc_policy import capabilities
from test_expedition_sources import read_script
from test_stone_sources import literal, word
from scan import IMG


def table(name, field):
    with (ROOT/'research/s0'/name).open(encoding='utf8') as stream:
        return {r[field]:r for r in csv.DictReader(stream, delimiter='\t' if name.endswith('.tsv') else ',')}


SCRIPTS = {'D054':[343], 'D055':list(range(344,350)), 'D079':[1049],
           'D082':list(range(1057,1063)), 'D101':[1595]}


class Seasonal(unittest.TestCase):
    def test_unplaced_without_capabilities(self):
        rows = table('d/npcs.tsv','id')
        birth = table('c/npc.csv','idx')
        for script, speakers in SCRIPTS.items():
            for i, speaker in enumerate(speakers, 1):
                key = str(speaker)
                row = rows[key]
                self.assertEqual(row['functions'], f'{script}.0.{i}')
                self.assertEqual((row['status'],row['offset'],row['zone']), ('partial','',''))
                self.assertNotIn(key,birth)
                self.assertNotIn(key,capabilities())

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires the S0-D image')
    def test_menu_consequences(self):
        index = table('d/scripts.tsv','id')
        by_id = {}
        for script, speakers in SCRIPTS.items():
            r = index[script]
            name = r['source'].rsplit('/',1)[1].removesuffix('.lua')
            self.assertRegex(name, r'^quest[0-9]+$')
            children = read_script(name,r['sha256'])
            self.assertEqual(len(children),len(speakers))
            by_id.update(zip(speakers,children))

        def call(speaker, pc, api, *args):
            f = by_id[speaker]
            start = pc-2-len(args)
            op, reg, value = literal(f,start)
            self.assertEqual((op,value),(5,api))
            self.assertEqual(word(f,start+1),(0,reg+1,0,0))
            for i,v in enumerate(args):
                self.assertEqual(literal(f,start+2+i),(1,reg+2+i,v))
            self.assertEqual(word(f,pc),(28,reg,2+len(args),1))

        call(343,113,'AddHenchAndState',562,0)
        for i,pc in enumerate([157,237,311,385,459]):
            call(343,pc,'AddHench',562+i,-1)
            call(343,pc+5,'AddHenchAndState',563+i,0)
        for i in range(344,349):
            call(i,19,'MoveZone',111,254)
        for i,zone in enumerate([57,59,60,63,67]):
            call(349,29+i*9,'MoveZone',zone,254)
        call(1049,112,'SetReturnTimer',30,237)
        call(1049,122,'MoveZone',237,254)
        call(1057,99,'AddItemCount',8600,1)
        call(1060,202,'AddItemCount',8600,1)
        call(1062,133,'AddItemCount',8595,-100)
        call(1058,122,'AddHench',938,1)
        call(1059,74,'AddItemCount',8600,-1)
        for i,pc in enumerate([42,77,137,222,312]):
            call(1061,pc,'AddMoney',-10**(3+i))
        call(1061,218,'AddNPCSwitchCount',590,1)
        call(1061,357,'AddNPCSwitchCount',585,1)
        call(1595,51,'SetSwitchCurTime',721)
        call(1595,665,'EndQuest',222)
        call(1595,755,'StartQuest',223)
        call(1595,841,'EndQuest',223)
        call(1595,890,'StartQuest',222)

        # Local elapsed time condition, not evidence of a calendar start/end or a grant.
        tree = by_id[1595]
        self.assertEqual(literal(tree,2),(1,2,3600))
        self.assertEqual(literal(tree,3),(7,2,'CriTime'))
        for pc,r in [(242,2),(456,3)]:
            self.assertEqual(literal(tree,pc),(5,r,'GetCurrentTime'))
            self.assertEqual(word(tree,pc+1),(28,r,1,2))
            self.assertEqual(literal(tree,pc+2),(5,r+1,'GetSwitchTime'))
            self.assertEqual(word(tree,pc+3),(0,r+2,0,0))
            self.assertEqual(literal(tree,pc+4),(1,r+3,721))
            self.assertEqual(word(tree,pc+5),(28,r+1,3,2))
            self.assertEqual(word(tree,pc+6),(13,r,r,r+1))
        self.assertEqual(literal(tree,249),(5,3,'CriTime'))
        self.assertEqual(word(tree,250),(24,0,3,2))
        self.assertEqual(word(tree,251),(22,0,256,202))  # jump to 455
        self.assertEqual(literal(tree,252),(5,2,'SetRandom'))
        self.assertEqual(literal(tree,455),(5,2,'CriTime'))
        self.assertEqual(word(tree,463),(13,2,2,3))
        self.assertEqual(literal(tree,464),(7,2,'RemainTime'))

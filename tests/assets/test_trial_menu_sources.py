"""Pinned local D020 prototype comparison. No script execution or game service."""
import _paths
import csv
from hashlib import sha256
import os
import sys
import unittest

from npc_policy import TRIAL_MENU, TRIAL_READS
from research_npc_dialog import Lua51Reader
sys.path.insert(0,str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
class TrialMenuSources(unittest.TestCase):
    def test_all_five_first_pages_and_category_boundaries(self):
        filename=DIR+'/quest36_体验道具.lua'
        with (_paths.ROOT/'research/s0/d/scripts.tsv').open(encoding='utf8') as f:
            row,=[r for r in csv.DictReader(f,delimiter='\t') if r['id']=='D020']
        self.assertEqual((row['source'],row['format'],row['status']),('SNAP:'+filename,'lua51','verified'))
        raw=debug('cat '+filename)
        digest='24f2441877be348d53ace95bc9dde6d61702144a46cc848a7181c3b21f8bf8de'
        self.assertEqual((len(raw),sha256(raw).hexdigest(),row['sha256']),(12531,digest,digest))
        reader=Lua51Reader(raw)
        top=reader.prototype()
        self.assertEqual(reader.pos,len(raw))
        self.assertEqual(len(top['children']),5)
        self.assertEqual(set(TRIAL_READS),set(range(290,295)))
        first=top['children'][0]
        for i,child in enumerate(top['children']):
            # CLOSURE, local binding and SETGLOBAL. Check the assignment, not just function order.
            make,bind,store=top['code'][81+3*i:84+3*i]
            self.assertEqual((make&63,make>>14,bind&63,store&63),(36,i,0,7))
            self.assertEqual((make>>6)&255,(store>>6)&255)
            self.assertEqual(top['constants'][store>>14],f'NPC_QUEST_{290+i}')
            for key in ('code','constants','attrs','upvalues'):
                self.assertEqual(child[key],first[key])
        code,values=first['code'],first['constants']
        self.assertEqual(tuple(values[i] for i in (3,5,7,8)),TRIAL_MENU)
        self.assertEqual([n for n,w in enumerate(code[:74],1) if w&63==30],[13,36,55,74])
        self.assertEqual([n for n,w in enumerate(code,1) if w&63 in (28,29)],[86,96,109,114])
        self.assertEqual([values[w>>14] for w in code if w&63==5],
                         ['CheckItemPocket','GetSwitchCount','AddItemCount','AddSwitchCount'])
        self.assertEqual(values[11:27:2]+values[28:52:2],list(range(12,32)))

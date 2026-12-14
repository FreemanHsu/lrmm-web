"""Check both city travel directions against a private, read-only D025 copy."""
import base64
import csv
from hashlib import sha256
import json
import os
import sys
import unittest

import _paths
from research_npc_dialog import Lua51Reader, QUEST281_SHA
sys.path.insert(0,str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug


def fields(word):
    return word&63,(word>>6)&255,word>>23,(word>>14)&511


class TownFareSources(unittest.TestCase):
    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
    def test_choice_five_has_distinct_forward_and_return_menus(self):
        raw=debug('cat '+DIR+'/quest41_传送猪和GP场传送.lua')
        self.assertEqual((len(raw),sha256(raw).hexdigest()),(16593,QUEST281_SHA))
        reader=Lua51Reader(raw)
        top=reader.prototype()
        self.assertEqual(reader.pos,len(raw))
        main,constants=top['code'],top['constants']
        self.assertEqual([fields(w) for w in main[:12]],[(1,i,0,i) for i in range(12)])
        self.assertEqual(constants[0],500)
        self.assertEqual([fields(w) for w in main[12:17]],
                         [(0,12,0,0),(1,13,0,12),(21,11,11,13),(36,12,0,0),(0,0,0,0)])
        helper=top['children'][0]
        self.assertEqual(helper['upvalues'],['needGP'])
        code=helper['code']
        self.assertEqual([w>>14 for w in code if w&63==5],[0,4,10,11])
        self.assertEqual([helper['constants'][i] for i in (0,1,2,4,10,11,12)],
                         ['GetItemCount',170,0,'GetMoney','AddMoney','MoveZone',253])
        self.assertEqual([pc for pc,w in enumerate(code,1) if w&63 in (28,29)],[5,11,40,45])
        self.assertEqual([fields(w) for w in code[35:45]],[
            (5,5,0,10),(0,6,0,0),(4,7,0,0),(18,7,7,0),(28,5,3,1),
            (5,5,0,11),(0,6,0,0),(0,7,1,0),(1,8,0,12),(28,5,4,1)])
        for child,rid,dest,labels,digest in (
            (1,229,67,[1,2,3,4,5,6],'4fbf50b2246f77c5f869fd37d60a40f136077b581b87beb73a1644ccab0e6b0e'),
            (5,233,57,[1,2,3,8,5,10],'ef003c5fdb3bd6dad2252329f911aeeaf5f99e76ae709327f64c264046a3c7a6')):
            block=main[17+10*(child-1):17+10*child]
            self.assertEqual(fields(block[0]),(36,13,0,child))
            self.assertEqual([fields(w) for w in block[1:-1]],[(0,0,i,0) for i in [11,*labels,12]])
            self.assertEqual(fields(block[-1])[:2],(7,13))
            self.assertEqual(constants[block[-1]>>14],'NPC_QUEST_'+str(rid))
            f=top['children'][child]
            code=f['code']
            self.assertEqual(code,top['children'][1]['code'])
            self.assertEqual([f['constants'][k] for k in (3,5,8,13,14,15)],
                             ['GetHeroName','传送至 ',5,dest,'MoveZone',70])
            self.assertEqual([pc for pc,w in enumerate(code[:36],1) if w&63 in (28,29)],[9])
            self.assertEqual([fields(w) for w in code[49:53]],
                             [(23,0,2,264),(22,0,256,1),(1,3,0,13),(22,0,256,17)])
            self.assertEqual([fields(w) for w in code[71:75]],
                             [(4,5,7,0),(0,6,0,0),(0,7,3,0),(28,5,3,2)])
            text=constants[11][1:]+str(int(constants[0]))+constants[12]
            page=((0,text),)+tuple((n,f['constants'][5]+constants[i]) for n,i in enumerate(labels,2))
            self.assertEqual(sha256(repr(page).encode()).hexdigest(),digest)

    def test_each_destination_layer_and_speaker(self):
        with (_paths.ROOT/'research/s0/d/npcs.tsv').open(encoding='utf8') as stream:
            rows=list(csv.DictReader(stream,delimiter='\t'))
        for zone,rid,point,script,bounds in (
                ('057',229,(162,96),'D025.0.2',(155,158,99,104)),
                ('067',233,(93,169),'D025.0.6',(88,95,178,185))):
            row,=[r for r in rows if r['id']==str(rid)]
            self.assertEqual((row['status'],row['zone'].zfill(3),int(row['x']),int(row['y']),row['functions']),
                             ('verified',zone,*point,script))
            folder=_paths.ROOT/'web'
            if zone!='057':
                folder=folder/'maps'/zone
            data=json.loads((folder/'world.json').read_text())
            self.assertEqual(data['map'],zone)
            layer,=[r for r in data['region_metadata']['ordered_regions'] if r['label']==253]
            self.assertEqual(tuple(layer[k] for k in ('xmin','xmax','ymin','ymax')),bounds)
            flags=base64.b64decode(data['flags_b64'],validate=True)
            meta=base64.b64decode(data['metadata_b64'],validate=True)
            x0,x1,y0,y1=bounds
            for x in range(x0,x1+1):
                for y in range(y0,y1+1):
                    cell=x*256+y
                    self.assertEqual((flags[cell],meta[2*cell:2*cell+2]),(0,bytes(2)))

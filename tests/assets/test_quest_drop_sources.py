"""Read-only S0-C joins for the journal and S0-B quest event sources."""
from collections import defaultdict
import csv
import json
import os
import re
import subprocess
import unittest

import _paths
from original_program import IMAGE, code


# Item -> quest, player type, quantity. These requirements are independent
# of the mob loot tables and the ownership of any field drop.
REQUIRED = {
    354:(1,0,1), 355:(1,0,1), 356:(1,0,1), 357:(2,0,1),
    178:(104,0,1), 179:(105,0,1), 180:(106,0,1),
    4410:(132,3,6), 4411:(133,3,2), 4418:(139,0,10), 4436:(144,0,1),
    4432:(121,1,10), 4444:(127,2,5),
    358:(3,0,1), 359:(3,0,1), 360:(3,0,1), 362:(4,0,1), 363:(5,0,1),
    365:(6,0,1), 367:(7,0,1), 368:(8,0,1), 369:(9,0,1), 372:(10,0,1),
    376:(11,0,1), 377:(11,0,1), 378:(12,0,1),
    4433:(123,1,1), 4434:(125,1,1), 4445:(128,2,20), 4447:(130,2,1), 4448:(131,2,1),
    4412:(134,3,1), 4414:(135,3,1), 4415:(135,3,2), 105:(136,3,10), 106:(136,3,10), 107:(137,3,1),
}


def table(name):
    with (_paths.ROOT/'research/s0/c'/(name+'.csv')).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream))


class JournalSources(unittest.TestCase):
    def test_moving_monster_can_be_visible_beyond_the_skill_target_range(self):
        from entry import entity_entry
        import struct
        entities = {}
        for opcode, identity in [(0x6a, 1023), (0x6b, 0), (0x6c, 1024), (0x6c, 8191)]:
            moving = opcode == 0x6c
            body = bytearray(26 if moving else 20)
            packed = 4 << 13 | (identity if moving else identity << 3)
            struct.pack_into('<BHH', body, 0, opcode, packed, 41 << 5)
            struct.pack_into('<HH', body, 21 if moving else 15, 431, 431)
            row = entity_entry(bytes(body))
            self.assertEqual((row['id'], row['hp'], row['max_hp']), (identity, 431, 431))
            entities[row['key']] = dict(row, entry_generation=len(entities)+1)
        script = """
const {caption}=require('./web/quest-journal.js'),assert=require('node:assert/strict');
const entities=JSON.parse(require('fs').readFileSync(0,'utf8'));
const w={map:'050',quests_snapshot_complete:true,quests:{120:2,121:1},player:{type:1,level:31},
 inventory:{pocket:{}},entities};
const read=()=>caption('121',1,w);
assert.ok(read().includes('人龙可见 4 只'));
entities['4:8191'].hp++;
assert.ok(read().includes('人龙可见 3 只'));
assert.ok(read().includes('4432）0 / 10'));
"""
        subprocess.run(['node','--no-sparkplug','-e',script],cwd=_paths.ROOT,check=True,
                       input=json.dumps(entities).encode())

    def test_zone_monster_item_and_current_counts(self):
        loot = defaultdict(set)
        for row in table('mobitem'):
            for _,item,rate,n in json.loads(row['drops']):
                if item in REQUIRED and rate>0 and n>0:
                    loot[row['idx']].add(item)
        cases = []
        items = {int(r['idx']):r['name'] for r in table('item')}
        monsters = {int(r['type']):r['name'] for r in table('monster')}
        zones = {int(r['idx']):r['name'] for r in table('zone')}
        for row in table('mob'):
            resource = int(row['monster_type'])
            for item in loot.get(row['mobitem_idx'],()):
                quest,role,need = REQUIRED[item]
                for _,zone,layer,rate,*_ in json.loads(row['spawns']):
                    if zone and layer and rate>0:
                        cases.append([str(quest),role,need,item,items[item],f'{zone:03}',zones[zone],
                                      resource,monsters[resource]])
        self.assertEqual({r[3] for r in cases}, set(REQUIRED))
        # 112 has two spawn entries for the same blue dragon. Show one clue per source.
        self.assertEqual(len(cases),45)
        cases = sorted(set(map(tuple,cases)))
        self.assertEqual(len(cases),44)
        # Execute the real caption function with synthetic state. The expected
        # names, area and resource above come entirely from the source tables.
        script = """
const {caption}=require('./web/quest-journal.js'),assert=require('node:assert/strict');
for(const [q,type,n,item,label,map,place,resource,name] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
 const w={map,quests_snapshot_complete:true,quests:{120:2,126:2,132:2,138:2,[q]:1},player:{type,level:32},
  inventory:{pocket:{}},entities:{'4:1':{id:1,kind:4,key:'4:1',resource,hp:1,max_hp:1,status:0,entry_generation:8}},
  drops:{5:{kind:0,item,id:5,count:n,generation:4}}};
 const itemName=label.replace('(水果)','');
 const show=()=>caption(q,1,w).split('\\n').filter(line=>line.startsWith(itemName+' · ')||line.startsWith(itemName+'掉落线索'));
 const ordinary={item,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 if(n>1)w.inventory.pocket[0]={...ordinary,slot:0,count:n-1};
 if(['132','133','139'].includes(q)){
  const stack=w.inventory.pocket[0];
  for(const field of ['option','option_level','duration','synergy','synergy_level']){
   delete stack[field];
   assert.deepEqual(show(),[],label+' incomplete '+field);
   assert.ok(caption(q,1,w).includes('核对'));
   stack[field]=1;
   assert.deepEqual(show(),[],label+' non-ordinary '+field);
   stack[field]=0;
  }
  if(q!=='132'){
   const prior=Number(q)-1;
   delete w.quests[prior];
   assert.deepEqual(show(),[],label+' missing predecessor');
   w.quests[prior]=2;
  }
 }
 const lines=show();
 assert.equal(lines.length,1,label);
 const area='掉落线索 · '+place+'（'+map+'）';
 assert.ok(caption(q,1,w).includes(area),area);
 for(const token of [name+'可见 1 只','地面可见 1 堆'])assert.ok(lines[0].includes(token),token);
 w.inventory.pocket[79]={...ordinary,slot:79,count:1};
 assert.deepEqual(show(),[]);
 delete w.inventory.pocket[79];w.quests_snapshot_complete=false;
 assert.deepEqual(show(),[]);
 w.quests_snapshot_complete=true;
 assert.ok(!caption(q,2,w).includes('掉落线索'));
 if(Number(q)>=123&&Number(q)<=137){w.player.type=(type+1)%4;assert.deepEqual(show(),[])}
}
"""
        subprocess.run(['node','--no-sparkplug','-e',script],cwd=_paths.ROOT,check=True,
                       input=json.dumps(cases).encode())


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==str(IMAGE),'Requires pinned S0-B image')
class QuestSignals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')
        cls.direct = defaultdict(set)
        for pc,instruction in cls.zone.items():
            match = re.match(r'(?:calll?|jmp)\s+(0x[0-9a-f]+)\b',instruction)
            if match:
                cls.direct[int(match[1],16)].add(pc)

    def test_log_rows_are_three_bytes(self):
        for pc,text in [
            (0x807204e,'$0x42,'),(0x8072061,'$0x3,'),(0x8072070,'XPACKET::AddStruct'),
            (0x809d303,'$0x43,'),(0x809d31e,'XPACKET::AddWord'),
            (0x809d330,'movzwl 0x14(%ebx)'),(0x809d338,'movzbl 0x16(%ebx)'),
            (0x809d33c,'$0x3,'),(0x809d351,'XPACKET::AddStruct'),
            (0x8072c13,'movb $0x2, 0x2(%esi)'),(0x8072cd9,'movb $0x1, 0x2(%ebx)'),
            (0x8072d52,'movb $0x1, -0x1e(%ebp)')]:
            self.assertIn(text,self.zone[pc])

    def test_direct_log_switch_and_script_callers(self):
        # Only named direct destinations in this reference build. An indirect
        # path or another deployment is outside this assertion.
        for entry,callers in [
            (0x8072020,{0x8072c46,0x8072d01,0x8072d7a}),  # log refresh
            (0x809d2e0,{0x80b4474}),                      # initial log
            (0x8072ba0,{0x809ca08}), (0x8072c70,{0x809ca48}),
            (0x809c9e0,{0x80755b0}), (0x809ca20,{0x8075670}),
            (0x8072730,{0x807766c,0x807775e}),            # add switch
            (0x8073030,{0x807746c,0x807755e}),            # set switch
            (0x80787d0,{0x80722a0}), (0x80721c0,{0x80a0b63}),
            (0x80a0a80,{0x80dcbc7,0x80dccf3})]:           # basket and NPC
            self.assertEqual(self.direct[entry],callers,hex(entry))

    def test_death_event_separates_awards_from_quest_refresh(self):
        for pc,method in [(0x80c6a88,'EventDropItem'),(0x80c6aa1,'GiveExp'),
                          (0x80c6aba,'GiveGold'),(0x80c6ad3,'DropCore'),
                          (0x80c6bc3,'LootItem'),(0x80c6be3,'DropItem')]:
            self.assertIn('XMOB::'+method+'(',self.zone[pc])

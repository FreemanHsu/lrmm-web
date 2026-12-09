"""T935 source-bound NPC256 candidate; synthetic/offline only, no permission."""
from dataclasses import FrozenInstanceError
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'gateway'), str(ROOT/'tools')]
from advanced_skill_learning_family import (original_profile, classify_configuration,
    classify_prerequisites, matching_paths, profile_for_path, service, prerequisite_ready)
from skill_learning_family import original_profile as ordinary_profile
from research_npc_dialog import Lua51Reader
from research_owner_poison import decoder


class AdvancedLearningFamilyTests(unittest.TestCase):
    def test_exact_three_step_path_cannot_enter_ordinary_or_paid_path(self):
        p = original_profile(9)
        self.assertEqual((p.name,p.npc_resource,p.path,p.confirm_choice,p.cancel_choice),
                         ('虚弱术',256,(1,3,22),202,203))
        for length in range(3):
            self.assertEqual(matching_paths(p.path[:length]),(p,original_profile(10)))
            self.assertIsNone(profile_for_path(p.path[:length]))
        self.assertEqual(profile_for_path(p.path),p)
        for path in ((1,3,24),(3,22),(1,22),(1,3,22,202),(1,3,22,203),
                     (1,3,22,3),(1,53,74,90,121),(1,53,73,90,121),
                     [1,3,22],(True,3,22),(1,3.0,22),None,'1'):
            self.assertEqual(matching_paths(path),())
            self.assertIsNone(profile_for_path(path))
        for skill in (True,False,'9',9.0,None,1,11,23):
            self.assertIsNone(original_profile(skill))
        self.assertIsNone(ordinary_profile(9))
        expected_service=dict(resource=256,map='057',path=(1,3,22),confirm_choice=202,cancel_choice=203)
        self.assertEqual(service(9),expected_service)
        service(9)['resource']=267
        self.assertEqual(service(9),expected_service)
        for skill in (True,9.0,'9',11,None):self.assertIsNone(service(skill))

    def test_configuration_is_exact_and_never_downgrades_group_two(self):
        p=original_profile(9);row=p.configuration()
        self.assertEqual(row,dict(skillIndex=9,rquireUpdateType=2,learningGold=70000,learningSP=0))
        self.assertEqual(classify_configuration(row,row_count=1),p)
        for key in row:
            for bad in (None,True,False,str(row[key]),float(row[key]),row[key]+2,-1):
                self.assertIsNone(classify_configuration(dict(row,**{key:bad}),row_count=1))
            missing=dict(row);del missing[key]
            self.assertIsNone(classify_configuration(missing,row_count=1))
        for count in (0,2,True,1.0,'1',None):
            self.assertIsNone(classify_configuration(row,row_count=count))
        self.assertIsNone(classify_configuration(dict(row,extra=1),row_count=1))
        self.assertIsNone(classify_configuration(dict(row,rquireUpdateType=0),row_count=1))
        with self.assertRaises(FrozenInstanceError):p.prerequisite_group=0
        p.configuration()['learningGold']=0
        p.session_parameters()['prerequisite_group']=0
        self.assertEqual(p.learning_gold,70000)
        self.assertEqual(p.prerequisite_group,2)

    def test_prerequisite_configuration_requires_unique_full_named_rows(self):
        p=original_profile(9);rows=list(p.prerequisite_configuration())
        self.assertEqual(classify_prerequisites(rows[::-1],row_count=6),p)
        for i,row in enumerate(rows):
            for key in row:
                for bad in (True,str(row[key]),float(row[key]),-1,row[key]+1):
                    changed=deepcopy(rows);changed[i][key]=bad
                    self.assertIsNone(classify_prerequisites(changed,row_count=6))
                changed=deepcopy(rows);del changed[i][key]
                self.assertIsNone(classify_prerequisites(changed,row_count=6))
            changed=deepcopy(rows);changed[i]['extra']=0
            self.assertIsNone(classify_prerequisites(changed,row_count=6))
        for invalid in (rows[:5],rows+[rows[0]],[rows[0]]*6,None,tuple(rows)):
            self.assertIsNone(classify_prerequisites(invalid,row_count=6))
        for count in (5,7,True,6.0,'6',None):
            self.assertIsNone(classify_prerequisites(rows,row_count=count))
        rows[0]['maxLevel']=0
        self.assertEqual(p.prerequisite_configuration()[0]['maxLevel'],7)

    def test_any_full_level_prerequisite_requires_complete_unlearned_snapshot(self):
        p=original_profile(9)
        row=lambda skill,level:dict(skill=skill,level=level,allocated_sp=0)
        for skill,level in p.prerequisite_levels:
            self.assertEqual(p.matching_prerequisites([row(skill,level)],snapshot_complete=True),(skill,))
            for wrong in (0,level-1,level+1):
                self.assertEqual(p.matching_prerequisites([row(skill,wrong)],snapshot_complete=True),())
        low=row(1,6);high=row(7,5)
        self.assertIs(prerequisite_ready([high],complete=True),True)
        self.assertIs(prerequisite_ready([low],complete=True),False)
        self.assertIs(prerequisite_ready([high],complete=1),False)
        with self.assertRaises(TypeError):prerequisite_ready([high])
        self.assertEqual(p.matching_prerequisites([low,high],snapshot_complete=True),(7,))
        for complete in (False,None,1,'true'):
            self.assertEqual(p.matching_prerequisites([high],snapshot_complete=complete),())
        for invalid in ([],[row(3,4)],[high,high],[high,row(9,0)],
                        [dict(high,level=True)],[dict(high,allocated_sp=-1)],
                        [dict(high,extra=1)],[dict(skill=7,level=5)],
                        [dict(high,skill=7.0)],None,(high,)):
            self.assertEqual(p.matching_prerequisites(invalid,snapshot_complete=True),())
        # Three historical complete owner lists; not current login permission.
        prior=json.loads((ROOT/'tests/fixtures/owner_poison_contract.json').read_text())
        for history in prior['history']:
            self.assertEqual(p.matching_prerequisites(history['skills'],
                snapshot_complete=history['complete']),(1,2,3,5,7,27))

    def test_pinned_original_advanced_menu_and_property_rows(self):
        a=json.loads((ROOT/'tests/fixtures/advanced_skill_learning_family.json').read_text())
        sha=lambda raw:hashlib.sha256(raw).hexdigest()
        for ref in a['references']:
            self.assertEqual(sha((ROOT/ref['path']).read_bytes()),ref['sha256'])
        raw=(ROOT/'docs/evidence/t756-learning-source/quest33.luac').read_bytes()
        reader=Lua51Reader(raw);top=reader.prototype();self.assertEqual(reader.pos,len(raw))
        script=a['advanced_script'];self.assertEqual(top['code'],script['top_code'])
        self.assertEqual(top['constants'],['NPC_QUEST_267','NPC_QUEST_256'])
        # top PC5 creates child1; PC7 assigns that closure to NPC_QUEST_256.
        self.assertEqual((top['code'][4]&63,top['code'][4]>>14),(36,1))
        self.assertEqual((top['code'][6]&63,top['code'][6]>>14),(7,1))
        f=top['children'][1];words=f['code'];constants=f['constants']
        self.assertEqual((f['offset'],len(words)),(5809,248))
        self.assertEqual(sha(struct.pack('<248I',*words)),script['code_sha256'])
        def ins(pc):
            w=words[pc-1];return w&63,(w>>6)&255,w>>23,(w>>14)&511
        for pc,key,value in ((3,'name','虚弱术'),(4,'id',9),(5,'price',70000),
                            (6,'need','回避术或者强击术或者抢夺术或者遮蔽术')):
            op,reg,b,c=ins(pc);self.assertEqual((op,reg),(9,3))
            self.assertEqual((constants[b-256],constants[c-256]),(key,value))
        self.assertEqual(ins(8),(9,2,256,3));self.assertEqual(constants[0],22)
        for pc,value in ((60,3),(84,22),(140,202),(142,203)):
            self.assertEqual(ins(pc)[0],1);self.assertEqual(constants[words[pc-1]>>14],value)
        self.assertEqual(ins(129),(8,3,0,0))  # selected choice retained as upvalue
        self.assertEqual(ins(151)[0],5);self.assertEqual(constants[words[150]>>14],'LearnSkill')
        self.assertEqual([ins(pc) for pc in range(152,157)],
                         [(0,4,0,0),(4,5,0,0),(6,5,2,5),(6,5,5,259),(28,3,3,2)])
        p=original_profile(9);parse=decoder();decoded={}
        for row in a['properties']:
            b=bytes.fromhex(row['hex']);self.assertEqual(sha(b),row['sha256'])
            self.assertEqual(parse(b),row['decoded']);decoded[row['skill']]=parse(b)
        self.assertEqual({k:decoded[9][k] for k in p.configuration()},p.configuration())
        full=json.loads((ROOT/'docs/evidence/t949-owner-bind/source.json').read_text())['prerequisite_group']
        for row in full['rows']:
            raw=bytes.fromhex(row['hex']);self.assertEqual(sha(raw),row['sha256'])
            decoded[row['data']['skillIndex']]=parse(raw)
        self.assertEqual(tuple({k:decoded[row['skillIndex']][k] for k in row}
                              for row in p.prerequisite_configuration()),p.prerequisite_configuration())
        ordinary=top['children'][0];ids=[]
        for w in ordinary['code']:
            op,reg,b,c=w&63,(w>>6)&255,w>>23,(w>>14)&511
            if op==9 and reg==3 and b>=256 and c>=256 and ordinary['constants'][b-256]=='id':
                ids.append(int(ordinary['constants'][c-256]))
        self.assertEqual(ids,[1,2,3,4,5,6,7,8,23,24,25,26,27,28,29])
        self.assertEqual(a['npc']['values'][0:1]+a['npc']['values'][2:6],['256','51','57','85','118'])
        self.assertEqual(sha(bytes.fromhex(a['npc']['hex'])),a['npc']['sha256'])
        self.assertFalse(a['current_configuration_verified']);self.assertFalse(a['live_verified'])


if __name__ == '__main__':
    unittest.main()

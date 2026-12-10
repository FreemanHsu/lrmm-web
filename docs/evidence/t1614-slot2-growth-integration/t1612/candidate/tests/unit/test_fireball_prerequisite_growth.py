"""T1612 synthetic transitions from historical877, never an actual-growth claim."""
from copy import deepcopy
from pathlib import Path
import ast
import json
import struct
import unittest
import fireball_prerequisite_growth as g
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from player_growth import player_growth_notice

ROOT=Path.cwd()


def historical():
    r=json.loads((ROOT/'var/t1444-completed01/report.json').read_text())
    return deepcopy(next(x['state'] for x in r['steps'] if x['step']=='completed_before_close'))


def fixture(*,level=20,upgrade=True):
    # Original six120B are decoded, then ONLY synthetic 8F/BC/B8/46/B6 are made.
    s=historical(); life=PetLifecycle(877)
    for i,pet in enumerate(s['world']['pets'].values(),1):
        life.apply(b'\x67'+bytes.fromhex(pet['record_hex']),877,i)
    life.apply(b'\x8f\x01\x00',877,7)
    pet=_rows(life.snapshot()['records'])['0:0']
    life.apply(b'\xbc\x00'+struct.pack('<14H',*pet['stats'])+b'\x00',877,8)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=8
    s.update(bridge_ms=1000,last_event_id=10,packet_counts={'zone:send:122':0})
    s['world']['map']='003'; p=s['world']['player']
    if level==21:
        p.update(level=21,experience='82000',base_experience='81751',next_experience='102368',free_points=79)
        s['world']['skill_points']=4
    entity=dict(key='4:22',kind=4,id=22,resource=1,level=1,entry_generation=7,hp=100,max_hp=100,status=0,cell=[25,184])
    s['world']['entities']={'4:22':entity}; binding=g.current_target(s,'4:22')
    after=deepcopy(s);after.update(bridge_ms=1100,last_event_id=17)
    after['packet_counts']['zone:send:122']=1
    after['world']['entities']['4:22'].update(hp=0,status=1)
    events=[];raw=[]
    def event(kind,t,**fields):
        value=dict(type=kind,id=len(events)+11,epoch=877,bridge_ms=t,**fields);events.append(value);return value
    def packet(t,b,dual=False):
        r=dict(epoch=877,received_ms=t,data=b.hex())
        if dual:raw.append(dict(r,redactions=[]))
        raw.append(r)
    event('attack_requested',1010,actor=0,target='4:22')
    event('entity_state',1020,key='4:22',status=1,cell=[25,184])
    packet(1020,b'\x6e'+struct.pack('<H',4<<13|22)+bytes((1,25,184))+bytes(5))
    event('combat',1021,source='0:22',target='4:22',damage=100,flags=1,extra=0,opcode=0x7b)
    packet(1021,b'\x7b'+struct.pack('<HBHH',4<<10|22,1,100,0))
    q=after['world']['player']; new_xp=int(p['experience'])+300
    if upgrade:
        next_xp=102368 if level==20 else 130000 # latter SYNTHETIC, not a source threshold claim
        b8=b'\xb8\x03'+struct.pack('<HHQQ14H',level+1,p['free_points']+5,int(p['next_experience']),next_xp,*p['stats'])
        v=player_growth_notice(b8);q.update(v);packet(1022,b8)
        event('player_growth',1022,received_ms=1022,actor_kind=3,**v)
        sp=level-16;after['world']['skill_points']=sp
        packet(1023,b'\x46'+struct.pack('<H',sp),dual=True)
        event('skills_state',1023,complete=True,skills=deepcopy(after['world']['skills']),skill_points=sp)
        new_xp=int(p['next_experience'])+100
    q['experience']=str(new_xp); packet(1024,b'\xb6\x03'+struct.pack('<Q',new_xp))
    event('player_growth',1024,received_ms=1024,actor_kind=3,experience=str(new_xp))
    pet_xp=int(s['world']['pets']['0:0']['experience'])+300
    pb=b'\xb6\x00'+struct.pack('<Q',pet_xp);life.apply(pb,877,9)
    after['world']['pets']=_rows(life.snapshot()['records']);after['world']['pet_roster_revision']=9
    packet(1025,pb);event('owner_pets',1025,received_ms=1025,opcode=0xb6,sequence=9,revision=9,pets=deepcopy(after['world']['pets']))
    after['last_event_id']=events[-1]['id']
    return s,after,binding,raw,events


class Tests(unittest.TestCase):
    def test_historical_current_source_is_alive_and_not_old_dead278(self):
        s=historical();p=s['world']['pets']['1:1'];dead_old=s['world']['pets']['1:5']
        self.assertEqual((p['resource'],p['level'],p['variant'],p['hp'],p['max_hp'],p['stats'][11:14:2]),(208,20,0,182,182,[58,58]))
        self.assertEqual((dead_old['resource'],dead_old['variant'],dead_old['hp']),(278,0,610))
        self.assertEqual((s['world']['player']['level'],s['world']['skill_points']),(20,3))

    def test_real_decoder_synthetic21_and22_and_no_level(self):
        for level,upgrade,reached in ((20,True,False),(21,True,True),(20,False,False)):
            a,b,binding,raw,events=fixture(level=level,upgrade=upgrade)
            result=g.threshold_proof(a,b,raw)
            self.assertEqual(result['reached'],reached);self.assertFalse(result['full_assets_verified'])
            self.assertTrue(g.settlement_batch(b,events,binding=binding,floor=10,initial_gold=a['world']['player']['gold'],initial_sp=a['world']['skill_points'])['complete'])

    def test_wrong21_threshold_and_sp_or_skill_rejected(self):
        a,b,binding,raw,events=fixture()
        wrong=deepcopy(raw);row=next(r for r in wrong if r['data'].startswith('b803'))
        data=bytearray.fromhex(row['data']);struct.pack_into('<Q',data,14,102369);row['data']=data.hex()
        b['world']['player']['next_experience']='102369'
        with self.assertRaisesRegex(AssertionError,'102368'):g.threshold_proof(a,b,wrong)
        a,b,_,raw,_=fixture()
        for field,value in (('skill_points',5),('skill_points',True),('skills',[])):
            changed=deepcopy(b);changed['world'][field]=value
            with self.assertRaises(AssertionError):g.threshold_proof(a,changed,raw)

    def test_46_capture_pair_is_exact_not_generic_dedup(self):
        a,b,_,raw,_=fixture()
        self.assertEqual(len(g.threshold_proof(a,b,raw)['skill_points']),1)
        changed=deepcopy(raw);next(r for r in changed if r['data'].startswith('46') and 'redactions' not in r)['data']='460500'
        with self.assertRaises(AssertionError):g.threshold_proof(a,b,changed)
        with self.assertRaises(AssertionError):g.threshold_proof(a,b,[r for r in raw if not r['data'].startswith('46')])

    def test_competitor_reentry_missing_hit_and_late_reward_rejected(self):
        a,b,binding,raw,events=fixture()
        def check(es,state=b):return g.settlement_batch(state,es,binding=binding,floor=10,initial_gold=a['world']['player']['gold'],initial_sp=3)
        changed=deepcopy(events);changed[2]['source']='3:99'
        with self.assertRaises(AssertionError):check(changed)
        changed=deepcopy(b);changed['world']['entities']['4:22']['entry_generation']=8
        with self.assertRaises(AssertionError):check(events,changed)
        changed=deepcopy(b);changed['bridge_ms']=4000
        with self.assertRaises(AssertionError):check([e for e in events if e['type']!='combat'],changed)
        changed=deepcopy(events);changed[-1]['bridge_ms']=4000
        with self.assertRaises(AssertionError):check(changed)

    def test_mandatory_callback_failure_poison_no_next_attack(self):
        a,b,binding,raw,events=fixture();budget=g.GrowthBudget(900);budget.reserve_attack(a,binding,1000)
        called=[]
        def fail(*args):called.append(args);raise AssertionError('full asset HPMP mismatch')
        with self.assertRaisesRegex(AssertionError,'HPMP'):budget.accept_settlement(b,raw,events,now_ms=1100,full_assets_check=fail)
        self.assertEqual(len(called),1);self.assertEqual(budget.settled,0);self.assertIsNotNone(budget.pending)
        with self.assertRaises(AssertionError):budget.reserve_attack(a,binding,1101)

    def test_pending_target_and_counts_then_three_attack_limit(self):
        budget=g.GrowthBudget(900)
        for n in range(3):
            a,b,binding,raw,events=fixture(upgrade=False)
            a['world']['entities']['4:22']['entry_generation']=n+7;b['world']['entities']['4:22']['entry_generation']=n+7
            binding=g.current_target(a,'4:22');budget.reserve_attack(a,binding,1000+n*200)
            result=budget.accept_settlement(b,raw,events,now_ms=1100+n*200,
                full_assets_check=lambda *args:{'synthetic_callback_test_only':True})
            self.assertEqual(result['settled'],n+1)
        with self.assertRaises(AssertionError):budget.reserve_attack(a,binding,1800)
        a,b,binding,raw,events=fixture();budget=g.GrowthBudget(900);budget.reserve_attack(a,binding,1000)
        with self.assertRaises(AssertionError):budget.reserve_attack(a,binding,1001)

    def test_move_time_and_reached_stop(self):
        budget=g.GrowthBudget(0)
        for i in range(32):budget.reserve_move(i)
        with self.assertRaises(AssertionError):budget.reserve_move(32)
        for when in (600000,True,float('nan')):
            with self.assertRaises(AssertionError):g.GrowthBudget(0).reserve_move(when)
        a,b,binding,raw,events=fixture(level=21);budget=g.GrowthBudget(900);budget.reserve_attack(a,binding,1000)
        budget.accept_settlement(b,raw,events,now_ms=1100,full_assets_check=lambda *args:{'synthetic_callback_test_only':True})
        with self.assertRaises(AssertionError):budget.reserve_move(1101)

    def test_legacy_batch_is_exact_pure_port_and_old_driver_unchanged(self):
        src=(ROOT/'tests/browser/test_pet_leaf_collection_live.py').read_text()
        fn=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='settlement_batch')
        expected=ast.get_source_segment(src,fn).replace('q.current_events(s,events)','current_events(s,events)').replace('q.target(s,key,(),binding,alive=False)','current_target(s,key,binding,alive=False)')
        own=Path(g.__file__).read_text();node=next(n for n in ast.parse(own).body if isinstance(n,ast.FunctionDef) and n.name=='settlement_batch')
        self.assertEqual(ast.dump(ast.parse(expected)),ast.dump(ast.Module(body=[node],type_ignores=[])))
        self.assertFalse(g.ROOT_REVIEWED);self.assertNotIn('def main(',own)


if __name__=='__main__':unittest.main()

"""T1357 synthetic single3 receipts with real codecs/model and archived785 entry.
No browser, sockets, credentials or actual learning. Historical785 is not fresh.
"""
from copy import deepcopy
import gzip
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as a
from skill_packet_capture import skill_capture
from skill_learning import SkillLearningIntent
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows

BASE=ROOT/'docs/evidence/t1114-bulk-actual03/actual'


def historical():
    report=json.loads(gzip.decompress((BASE/'report.json.gz').read_bytes()))
    s=deepcopy(next(r['state'] for r in report['steps'] if r['step']=='bulk_before_close'))
    rows=[json.loads(line)for line in gzip.decompress((BASE/'packets.ndjson.gz').read_bytes()).splitlines()]
    return s,a.prefix(s,rows)


def append(s,rows,body):
    s['bridge_ms']+=10
    row=dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=body.hex())
    safe=skill_capture(body)
    if safe is not None: rows.append(dict(row,**safe))
    if body[0] not in (0x49,0x4a): rows.append(row)
    key='zone:receive:'+str(body[0]);s['packet_counts'][key]=s['packet_counts'].get(key,0)+1
    s['bridge_ms']+=1


def prepare():
    s,rows=historical();s['bridge_ms']+=100
    c=dict(epoch=s['epoch'],npc_key='5:2',expected_resource=267,revision=5,skill=3,
           expected=dict(gold=s['world']['player']['gold'],skill_points=s['world']['skill_points'],skills=deepcopy(s['world']['skills'])),
           cost=dict(gold=4000,skill_points=0))
    s['skill_learning']=dict(candidate=c,operation=None)
    s['npc_session']=dict(dialog=dict(npc=2,resource=267,revision=5,request_id='menu-5',options=[dict(id=201)]),pending=None,uncertain=False)
    return s,rows


def learned(before,rows):
    s=deepcopy(before);rows=deepcopy(rows)
    body={k:deepcopy(v)for k,v in before['skill_learning']['candidate'].items()if k!='cost'};body['request_id']='synthetic-three'
    model=SkillLearningIntent(body['request_id'],3,body['expected'],a.profile(3),sequence=0)
    packets=[b'\x46'+struct.pack('<H',s['world']['skill_points']),b'\xbe'+struct.pack('<I',s['world']['player']['gold']-4000),
             b'\x49\x03\x00\x00\x00'+bytes(4),b'\xa7\x02\x00\x01\x00\x00learned\x00']
    for seq,b in enumerate(packets,1):append(s,rows,b);model.observe(b,sequence=seq)
    s['world']['player']['gold']-=4000;s['world']['skills'].append(deepcopy(a.NEW_SKILL))
    op=dict(model.public(),epoch=s['epoch'],npc_key=body['npc_key'],revision=body['revision'])
    s['skill_learning']=dict(candidate=None,operation=op)
    raw=a.npc_dialog(packets[-1]);s['npc_session']['dialog']=dict(raw,resource=267,revision=6,request_id=body['request_id'])
    s['packet_counts']['zone:send:166']=s['packet_counts'].get('zone:send:166',0)+1
    return s,body,rows


def recovered(after,rows,*,entity=23,wire_time=True):
    """Explicit synthetic new entry, source record fields rewritten as fixture only."""
    s=deepcopy(after);s['epoch']+=1;s['bridge_ms']+=100;s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    p=s['world']['player'];p['entity_id']=entity;p['cell']=deepcopy(s['latest'][0]['target'])
    s['world']['skill_effects'].update(epoch=s['epoch'],entity=entity,known_absent=[])
    s['skill_learning']['operation']['prior_session']=True;s['npc_session']['dialog']=None
    originals=a.prefix(after,rows);bs={op:next(bytes.fromhex(r['data'])for r in originals if bytes.fromhex(r['data'])[0]==op)for op in (0x66,0x68,0x43,0x44)}
    b=bytearray(bs[0x66]);struct.pack_into('<H',b,5,entity);b[23:25]=bytes(p['cell']);struct.pack_into('<I',b,27,p['gold']);struct.pack_into('<14H',b,58,*p['stats']);bs[0x66]=bytes(b)
    pet_packets=[];life=PetLifecycle(s['epoch'])
    for seq,pet in enumerate(s['world']['pets'].values(),1):
        b=bytearray.fromhex(pet['record_hex'])
        if wire_time:b[96:100]=b'\x01\x02\x03\x04'
        packet=b'\x67'+b;pet_packets.append(packet);life.apply(packet,s['epoch'],seq)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    skillrows=s['world']['skills'];b4a=b'\x4a'+bytes([len(skillrows)])+b''.join(struct.pack('<BBH',r['skill'],r['level'],r['allocated_sp'])+bytes(4)for r in skillrows)
    packets=[bs[0x66],bs[0x43],*pet_packets,bs[0x68],b4a,b'\x46'+struct.pack('<H',s['world']['skill_points']),bs[0x44]]
    allrows=deepcopy(rows)
    for b in packets:append(s,allrows,b)
    m=s['latest'][0];m.update(cell=deepcopy(p['cell']),target=deepcopy(p['cell']),deadline=int.from_bytes(bs[0x66][1:5],'little'),received_ms=s['bridge_ms'],generation=0)
    return s,allrows


class CounterAssetsTests(unittest.TestCase):
    def test_archived785_complete_six_raw_and_double46(self):
        s,rows=historical();guard=a.CounterLearningAssets(s,rows);proof=guard.observe(s,rows)
        self.assertEqual(proof['raw_count'],len(rows));self.assertEqual(len(proof['roster']),6)
        self.assertEqual(s['world']['inventory']['pocket']['0']['duration'],10800)

    def test_real_model_three_complete_reload_and_recovery(self):
        before,rows=prepare();guard=a.CounterLearningAssets(before,rows)
        after,body,rows=learned(before,rows);guard.receipt=a.learning_proof(before,after,body,rows)
        guard.observe(after,rows);guard.observe(deepcopy(after),rows)
        new,rows=recovered(after,rows);guard.observe(new,rows)
        self.assertEqual(new['world']['skill_points'],8)
        self.assertEqual(new['world']['skills'][-1],a.NEW_SKILL)
        self.assertEqual(new['world']['player']['gold'],before['world']['player']['gold']-4000)

    def test_missing_wrong_duplicate_and_partial_evidence_never_confirm(self):
        before,rows=prepare();after,body,full=learned(before,rows)
        for op in (0x46,0xbe,0x49,0xa7):
            bad=[r for r in full if not(r['received_ms']>before['bridge_ms'] and bytes.fromhex(r['data'])[0]==op)]
            with self.subTest(op=op),self.assertRaises((AssertionError,ValueError)):a.learning_proof(before,after,body,bad)
        bad=deepcopy(full);next(r for r in bad if r['data'].startswith('4903'))['data']='490700000000000000'
        with self.assertRaises(AssertionError):a.learning_proof(before,after,body,bad)
        for key,value in (('skill',7),('revision',True)):
            request=deepcopy(body);request[key]=value
            with self.assertRaises(AssertionError):a.learning_proof(before,after,request,full)
        broken=deepcopy(full);index=next(i for i,r in enumerate(broken)if r['data'].startswith('46'));broken.insert(index,deepcopy(broken[index]))
        with self.assertRaises(AssertionError):a.entry(after,broken,learned=True)

    def test_raw_pets_unknown_fields_and_inventory_duration_fail_closed(self):
        before,rows=prepare();guard=a.CounterLearningAssets(before,rows)
        for mutate in (lambda s:s['world']['pets']['1:0']['stats'].__setitem__(10,1),
                       lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),
                       lambda s:s['world']['player'].update(budget=5),
                       lambda s:s['world']['player']['stats'].__setitem__(11,14)):
            bad=deepcopy(before);mutate(bad)
            with self.assertRaises(AssertionError):guard.observe(bad,rows)
        after,body,rows=learned(before,rows);guard.receipt=a.learning_proof(before,after,body,rows);guard.observe(after,rows)
        new,rows=recovered(after,rows)
        key=next(iter(new['world']['pets']));packet=bytearray.fromhex(new['world']['pets'][key]['record_hex']);packet[92]^=1
        bad=deepcopy(new);row=next(r for r in rows if r['epoch']==new['epoch'] and r['data'].startswith('67'+packet[:2].hex()));row['data']='67'+packet.hex()
        with self.assertRaises(AssertionError):guard.observe(bad,rows)

    def test_natural_bd_exact_replay_and_recovery_rollback_not_hidden(self):
        before,rows=prepare()
        # Explicit synthetic lower initial MP, both actual66 and snapshot changed.
        first=next(r for r in rows if r['data'].startswith('66'));b=bytearray.fromhex(first['data']);struct.pack_into('<H',b,80,10);first['data']=b.hex();before['world']['player']['stats'][11]=10
        guard=a.CounterLearningAssets(before,rows);now=deepcopy(before);append(now,rows,b'\xbd\x03\x0b\x0b\x00');now['world']['player']['stats'][11]=11;guard.observe(now,rows)
        after,body,rows=learned(now,rows);guard.receipt=a.learning_proof(now,after,body,rows);guard.observe(after,rows)
        new,raw=recovered(after,rows);guard.observe(new,raw)
        guard=a.CounterLearningAssets(before,a.prefix(before,rows));guard.receipt=a.learning_proof(now,after,body,rows);guard.observe(after,rows)
        bad,raw=recovered(after,rows);q=next(r for r in raw if r['epoch']==bad['epoch'] and r['data'].startswith('66'));b=bytearray.fromhex(q['data']);struct.pack_into('<H',b,80,10);q['data']=b.hex()
        append(bad,raw,b'\xbd\x03\x0b\x0c\x00');bad['world']['player']['stats'][11]=12
        with self.assertRaisesRegex(AssertionError,'Recovery66'):guard.observe(bad,raw)

    def test_fresh_incomplete_existing_three_and_unapproved_bd_stop(self):
        s,rows=prepare()
        for mutate in (lambda s:s.update(ready=False),lambda s:s['world'].update(skills_snapshot_complete=False),
                       lambda s:s['world']['skills'].append(a.NEW_SKILL),lambda s:s['latest'][0].update(position_valid=False)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):a.CounterLearningAssets(bad,rows)
        guard=a.CounterLearningAssets(s,rows);bad=deepcopy(s);append(bad,rows,b'\xbd\x00\x0b\x0f\x00')
        with self.assertRaises(AssertionError):guard.observe(bad,rows)

    def test_move_target_and_original75_required_without_claiming_arrival(self):
        s,rows=prepare();guard=a.CounterLearningAssets(s,rows);now=deepcopy(s)
        b=b'\x75'+bytes([105,106,104,107])+struct.pack('<I',123);append(now,rows,b)
        now['latest'][0].update(cell=[105,106],target=[104,107],deadline=123)
        request=dict(path='/api/move',body=dict(epoch=s['epoch'],actors=[dict(slot=0,target=[104,107],generation=0)]))
        guard.observe(now,rows,[request])
        with self.assertRaises(AssertionError):guard.observe(now,rows,[])
        bad=deepcopy(now);bad['latest'][0]['cell']=[104,107]
        with self.assertRaises(AssertionError):guard.observe(bad,rows,[request])


if __name__=='__main__':unittest.main()

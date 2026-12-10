"""Actual872 historical entry + clearly synthetic allocation/cast/recovery."""
from copy import deepcopy
from pathlib import Path
import gzip,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import single7_assets as a
import test_counter_learning_assets as old
from skill_allocation import SkillAllocationIntent
from skill_allocation_profiles import profile
from self_evasion_intent import SelfEffect
from skill_effects import SelfSkillEffects,skill_effects,reduce_skill_effects
from skill_cast import skill_alarm
from skill_packet_capture import skill_capture

def append(s,rows,body):
    # Production skill_capture is sole capture for45/47/99;46 has exactly two.
    s['bridge_ms']+=10
    row=dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=body.hex())
    safe=skill_capture(body)
    if safe is not None:rows.append(dict(row,**safe))
    if safe is None or body[0]==0x46:rows.append(row)
    key='zone:receive:'+str(body[0]);s['packet_counts'][key]=s['packet_counts'].get(key,0)+1
    s['bridge_ms']+=1

def historical():
    r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1422-single7-actual01/report.json.gz').read_bytes()))
    s=deepcopy(next(v['state']for v in r['steps']if v['step']=='recovered'))
    rows=[json.loads(v)for v in(ROOT/'docs/evidence/t1422-single7-actual01/packets.ndjson').read_text().splitlines()]
    return s,a.c.prefix(s,rows)

def allocated(before,rows):
    s=deepcopy(before);rows=deepcopy(rows);s['bridge_ms']+=10
    body=dict(epoch=s['epoch'],request_id='synthetic-allocate7',skill=7,points=5,expected=dict(level=0,allocated_sp=0,skill_points=8))
    model=SkillAllocationIntent(body['request_id'],7,5,body['expected'],profile(7),sequence=0)
    for seq,b in enumerate((bytes.fromhex('460300'),bytes.fromhex('470001070105000000000000')),1):append(s,rows,b);model.observe(b,sequence=seq)
    s['world']['skill_points']=3;s['world']['skills']=[deepcopy(a.AFTER)if r['skill']==7 else r for r in s['world']['skills']]
    s['skill_allocation_operation']=dict(model.public(),epoch=s['epoch']);s['packet_counts']['zone:send:72']=1
    return s,body,rows

def casted(before,rows):
    s=deepcopy(before);rows=deepcopy(rows);p=s['world']['player'];started=s['bridge_ms']+1
    body=dict(epoch=s['epoch'],request_id='synthetic-cast7',expected=dict(skill=7,level=1,mp=p['stats'][11]))
    model=SelfEffect(body['request_id'],p['entity_id'],0,mp=p['stats'][11],max_mp=p['stats'][13],cost=10,effect=5,skill=7,level=1)
    packets=[b'\xbd\x03\x0b'+struct.pack('<H',p['stats'][11]-10), b'\x99'+struct.pack('<HBH',(3<<13)|(3<<10)|p['entity_id'],1,7)+bytes(2),b'\x45\x03'+struct.pack('<H',p['entity_id'])+b'\x00\x01\x07\x05']
    fx=SelfSkillEffects(s['epoch'],p['entity_id'],complete=True)
    for seq,b in enumerate(packets,1):
        append(s,rows,b)
        if b[0]==0xbd:p['stats'][11]=int.from_bytes(b[3:],'little');model.observe_stats({11:p['stats'][11]},seq)
        elif b[0]==0x99:model.observe_alarm(skill_alarm(b),seq)
        else:fx=reduce_skill_effects(fx,skill_effects(b),epoch=s['epoch']);model.observe_effect(skill_effects(b),seq)
    p['effects']=[dict(kind=7,slot=5)];s['world']['skill_effects']=fx.public()
    s['world']['skill_operation']=dict(model.public(),epoch=s['epoch'],started_ms=started);s['packet_counts']['zone:send:152']=1
    return s,body,rows

def ended(before,rows):
    s=deepcopy(before);rows=deepcopy(rows);s['bridge_ms']+=3400
    b=b'\x45\x03'+struct.pack('<H',s['world']['player']['entity_id'])+b'\x01\x01\x07\x05';append(s,rows,b)
    fx=SelfSkillEffects(s['epoch'],s['world']['player']['entity_id'],active=((5,7),),complete=True)
    s['world']['skill_effects']=reduce_skill_effects(fx,skill_effects(b),epoch=s['epoch']).public();s['world']['player']['effects']=[]
    return s,rows

def recovered(before,rows):
    s,rows=old.recovered(before,rows)
    s['skill_allocation_operation']['prior_session']=True;s['world']['skill_operation']['prior_session']=True
    return s,rows

def chain():
    s,r=historical();g=a.SingleSevenAssets(s,r)
    t,b,r=allocated(s,r);g.allocation=a.allocation_proof(s,t,b,r);g.observe(t,r)
    u,b,r=casted(t,r);g.cast=a.cast_proof(t,u,b,r);g.observe(u,r)
    v,r=ended(u,r);g.observe(v,r)
    return g,v,r

class SingleSevenTests(unittest.TestCase):
    def test_actual872_complete_entry(self):
        s,r=historical();g=a.SingleSevenAssets(s,r);self.assertTrue(g.observe(s,r)['full_assets'])
        self.assertEqual(s['world']['inventory']['pocket']['0']['duration'],10800)
    def test_models_complete_chain_and_recovery(self):
        g,s,r=chain();new,r=recovered(s,r);p=g.observe(new,r)
        self.assertTrue(p['effect_ended'] and p['recovered']);self.assertFalse(p['persistence_observed'])
        self.assertEqual(new['world']['player']['stats'][11],5)
    def test_missing_evidence_and_unknown_receipts(self):
        s,r=historical();t,b,r=allocated(s,r)
        for op in('46','47'):
            bad=[v for v in r if not(v['received_ms']>s['bridge_ms'] and v['data'].startswith(op))]
            with self.subTest(op=op),self.assertRaises(AssertionError):a.allocation_proof(s,t,b,bad)
        for key,val in(('skill',True),('points',4),('epoch',True)):
            q=deepcopy(b);q[key]=val
            with self.assertRaises((AssertionError,ValueError)):a.allocation_proof(s,t,q,r)
        u,cb,r=casted(t,r)
        for op in('bd','99','45'):
            bad=[v for v in r if not(v['received_ms']>t['bridge_ms'] and v['data'].startswith(op))]
            with self.subTest(op=op),self.assertRaises(AssertionError):a.cast_proof(t,u,cb,bad)
        u['world']['skill_operation']['status']='unconfirmed'
        with self.assertRaises(AssertionError):a.cast_proof(t,u,cb,r)
    def test_full_protected_assets(self):
        s,r=historical();g=a.SingleSevenAssets(s,r)
        changes=[lambda x:x['world']['inventory']['pocket']['0'].update(duration=10799),lambda x:x['world']['player'].update(gold=1),lambda x:x['world']['player'].update(budget=3),lambda x:x['world']['skills'][0].update(level=9),lambda x:x['world']['pets']['1:0']['stats'].__setitem__(10,1),lambda x:x['world']['initial_sections']['0x44'].update(payload_hex='00'),lambda x:x['latest'][0].update(target=[1,1])]
        for f in changes:
            bad=deepcopy(s);f(bad)
            with self.assertRaises(AssertionError):g.observe(bad,r)
    def test_no_end_no_recovery_or_clock_synthesis(self):
        s,r=historical();g=a.SingleSevenAssets(s,r);t,b,r=allocated(s,r);g.allocation=a.allocation_proof(s,t,b,r)
        u,b,r=casted(t,r);g.cast=a.cast_proof(t,u,b,r);g.observe(u,r)
        bad=deepcopy(u);bad['bridge_ms']+=10000;bad['world']['player']['effects']=[];bad['world']['skill_effects']['effects']=[]
        with self.assertRaises(AssertionError):g.observe(bad,r)
        u['world']['player']['effects']=[];u['world']['skill_effects']['effects']=[]
        new,r=recovered(u,r)
        with self.assertRaises(AssertionError):g.observe(new,r)
    def test_tail_natural_bd_and_no_recovery_rollback(self):
        g,s,r=chain();append(s,r,b'\xbd\x03\x0b\x06\x00');s['world']['player']['stats'][11]=6
        new,raw=recovered(s,r);self.assertTrue(g.observe(new,raw)['recovered'])
        g,s,r=chain();append(s,r,b'\xbd\x03\x0b\x06\x00');s['world']['player']['stats'][11]=6
        new,raw=recovered(s,r);row=next(v for v in raw if v['epoch']==new['epoch'] and v['data'].startswith('66'));b=bytearray.fromhex(row['data']);struct.pack_into('<H',b,80,5);row['data']=b.hex()
        append(new,raw,b'\xbd\x03\x0b\x06\x00')
        with self.assertRaisesRegex(AssertionError,'Recovery66'):g.observe(new,raw)
    def test_heartbeat_writes_and_bound(self):
        s,r=historical();g=a.SingleSevenAssets(s,r);x=deepcopy(s);x['bridge_ms']+=31000;x['packet_counts']['zone:send:None']=1;g.observe(x,r)
        for key,val in(('zone:send:None',9),('zone:send:132',1),('zone:send:152',1)):
            q=deepcopy(x);q['packet_counts'][key]=val
            with self.assertRaises(AssertionError):g.observe(q,r)
        q=deepcopy(x);q['bridge_ms']=s['bridge_ms']+180001
        with self.assertRaises(AssertionError):g.observe(q,r)
    def test_unknown_or_duplicate_raw_and_wrong_epoch(self):
        s,r=historical();g=a.SingleSevenAssets(s,r)
        for b in(bytes.fromhex('850000000000000000000000000000'),b'\xbd\x03\x00\x01\x00',b'\x49\x07'+bytes(7)):
            x=deepcopy(s);rr=deepcopy(r);append(x,rr,b)
            with self.assertRaises(AssertionError):g.observe(x,rr)
        rr=deepcopy(r);rr.insert(0,deepcopy(rr[0]))
        with self.assertRaises(AssertionError):g.observe(s,rr)
    def test_request_prefix_and_cancel_replay_rejected(self):
        s,r=historical();g=a.SingleSevenAssets(s,r)
        req=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body={})];g.observe(s,r,req)
        with self.assertRaises(AssertionError):g.observe(s,r,[])
        with self.assertRaises(AssertionError):g.observe(s,r,req+[dict(path='/api/skills/allocate',body={})])
    def test_raw_mp_wrong_debit_and_foreign_effect_stop(self):
        s,r=historical();t,b,r=allocated(s,r);u,b,r=casted(t,r)
        for op,data in [('bd','bd030b0600'),('45','4503170000010705'),('99','99166c0007000000')]:
            rr=deepcopy(r);next(v for v in rr if v['received_ms']>t['bridge_ms'] and v['data'].startswith(op))['data']=data
            with self.assertRaises(AssertionError):a.cast_proof(t,u,b,rr)
    def test_generation_and_current_receipt_binding(self):
        g,s,r=chain()
        for change in (lambda x:x.update(entry_generation=True),lambda x:x['latest'][0].update(generation=99),lambda x:x['world']['skill_operation'].update(request_id='other')):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):g.observe(bad,r)
    def test_full_http_sequence_and_double_99(self):
        s,r=historical();g=a.SingleSevenAssets(s,r);req=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body={})];g.observe(s,r,req)
        t,b,r=allocated(s,r);g.allocation=a.allocation_proof(s,t,b,r);req.append(dict(path='/api/skills/allocate',body=b));g.observe(t,r,req)
        u,b,r=casted(t,r);g.cast=a.cast_proof(t,u,b,r);req.append(dict(path='/api/skill/self-effect',body=b));g.observe(u,r,req)
        v,rr=ended(u,r);g.observe(v,rr,req);n,rr=recovered(v,rr);req.append(dict(path='/api/resync',body=dict(epoch=v['epoch'])));g.observe(n,rr,req)
        rr=deepcopy(r);v=deepcopy(u);packet=bytes.fromhex(next(x['data']for x in rr if x['data'].startswith('99')));append(v,rr,packet)
        with self.assertRaises(AssertionError):a.cast_proof(t,v,b,rr)
    def test_inputs_unchanged(self):
        s,r=historical();original=deepcopy((s,r));a.SingleSevenAssets(s,r).observe(s,r);self.assertEqual((s,r),original)

if __name__=='__main__':unittest.main()

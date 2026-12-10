"""Pure actual874 replay + narrowly synthetic BC mutations; no live main."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,struct,sys,tarfile,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1442';ACT=ROOT/'var/t1433-single7-02'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
original=load('t1442_original',OUT/'single7_assets_before.py')
a=load('t1442_candidate',OUT/'single7_assets.py')
r=json.loads((ACT/'report.json').read_text());rows=[json.loads(l)for l in(ACT/'packets.ndjson').read_text().splitlines()]
def state(label):return deepcopy(next(x['state']for x in r['steps']if x['step']==label))
fresh=state('fresh_entry');last=state('root_failed_current')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert r['status']=='failed' and r['ended_offline']is True and r['normal_close_verified']is True
assert sha(ACT/'packets.ndjson')==r['raw_sha256']
with tarfile.open(ACT/'execution-sources.tar.gz','r:gz')as tar:
    selected={}
    for name in ('tests/browser/single7_assets.py','tests/browser/test_self_effect_family_live.py','gateway/standalone.py'):
        member=next(v for v in tar.getmembers()if v.name==name or v.name.endswith('/'+name));data=tar.extractfile(member).read();h=hashlib.sha256(data).hexdigest()
        assert h==r['source_sha256'][name];selected[name]=h
    assert selected['tests/browser/single7_assets.py']==sha(OUT/'single7_assets_before.py')
try:original._replay(last,rows)
except AssertionError as e:
    assert str(e)=='Unknown/forbidden transaction or movement RX';(OUT/'original-failure.log').write_text(str(e)+'\n')
else:raise AssertionError('Original executed helper must reproduce original stop')

def full_guard(last_state=last,raw=rows):
    g=a.SingleSevenAssets(fresh,raw);g.allocation=deepcopy(r['root_allocation_receipt']);g.cast=deepcopy(r['root_cast_receipt'])
    return g.observe(last_state,raw,requests=r['requests'][:4])

class OwnerBC(unittest.TestCase):
    def test_actual874_complete_observation_and_proofs(self):
        p=full_guard();self.assertTrue(p['effect_ended']);self.assertFalse(p['recovered'])
        self.assertEqual(p['entry']['owner_end_bc'][0]['stats'],last['world']['player']['stats'])
        for label,fn in(('allocation',a.allocation_proof),('cast',a.cast_proof)):
            for prefix in('root_','single7_'):
                old=r[prefix+label+'_receipt'];new=fn(old['before'],old['after'],old['body'],rows)
                self.assertTrue(a.c.raw_equal(old,new))
        (OUT/'actual874-observation.json').write_text(json.dumps(p,indent=2)+'\n')
    def test_actual_all_recorded_online_snapshots(self):
        g=a.SingleSevenAssets(fresh,rows);count=2;proofs=[]
        for step in r['steps']:
            s=step['state'];label=step['step']
            if s['epoch']!=fresh['epoch']or s['bridge_ms']<fresh['bridge_ms']:continue
            if label.startswith('single7_allocation_result'):g.allocation=deepcopy(r['root_allocation_receipt']);count=3
            if label.startswith('single7_cast_result'):g.cast=deepcopy(r['root_cast_receipt']);count=4
            proofs.append(dict(step=label,result=g.observe(s,rows,requests=r['requests'][:count])))
        self.assertGreaterEqual(len(proofs),10);(OUT/'actual874-snapshots.json').write_text(json.dumps(proofs,indent=2)+'\n')
    def test_nonvital_and_vital_without_prior_bd_rejected(self):
        for index in range(14):
            raw=deepcopy(rows);bc=next(x for x in raw if x['data'].startswith('bc'));b=bytearray.fromhex(bc['data']);v=int.from_bytes(b[2+2*index:4+2*index],'little');struct.pack_into('<H',b,2+2*index,v+1);bc['data']=b.hex()
            with self.subTest(index=index),self.assertRaises(AssertionError):full_guard(raw=raw)
    def test_free_points_budget_actor_and_length_rejected(self):
        base=bytes.fromhex(next(x['data']for x in rows if x['data'].startswith('bc')))
        bad=[]
        for offset in(1,30,31,32):
            b=bytearray(base);b[offset]^=1;bad.append(bytes(b))
        bad.extend((base[:-1],base+b'\x00',b'\xbc\x00'+base[2:31],b'\xbc\x0a'+base[2:31]))
        for b in bad:
            raw=deepcopy(rows);next(x for x in raw if x['data'].startswith('bc'))['data']=b.hex()
            with self.subTest(hex=b.hex()),self.assertRaises(AssertionError):full_guard(raw=raw)
    def test_bc_cannot_supply_missing_prior_bd(self):
        raw=[deepcopy(x)for x in rows if x['data']!='bd030b0600'];s=deepcopy(last);s['packet_counts']['zone:receive:189']-=1
        with self.assertRaisesRegex(AssertionError,'exactly repeat'):full_guard(s,raw)
    def test_no_end_duplicate_or_wrong_order_rejected(self):
        for variant in('missing_end','before_end','duplicate'):
            raw=deepcopy(rows);s=deepcopy(last);bc=next(x for x in raw if x['data'].startswith('bc'));end=next(x for x in raw if x['data'].startswith('4503160001'))
            if variant=='missing_end':raw.remove(end);s['packet_counts']['zone:receive:69']-=1
            elif variant=='before_end':bc['received_ms'],end['received_ms']=end['received_ms'],bc['received_ms'];raw.sort(key=lambda x:x['received_ms'])
            else:
                more=deepcopy(bc);more['received_ms']+=0.1;raw.append(more);raw.sort(key=lambda x:x['received_ms']);s['packet_counts']['zone:receive:188']+=1
            with self.subTest(variant=variant),self.assertRaises(AssertionError):full_guard(s,raw)
    def test_pets_inventory_and_gp_remain_protected(self):
        for fn in(lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),lambda s:s['world']['pets']['1:0']['stats'].__setitem__(10,1),lambda s:s['world']['player'].update(gold=1)):
            s=deepcopy(last);fn(s)
            with self.assertRaises(AssertionError):full_guard(s)
    def test_synthetic_recovery_tail_accepts_repeat_not_new_vitals(self):
        import test_single7_assets as f
        g=a.SingleSevenAssets(fresh,rows);g.allocation=deepcopy(r['root_allocation_receipt']);g.cast=deepcopy(r['root_cast_receipt']);g.observe(last,rows,requests=r['requests'][:4])
        new,raw=f.recovered(last,rows)
        result=g.observe(new,raw,requests=r['requests'][:4]+[dict(path='/api/resync',body=dict(epoch=last['epoch']))])
        self.assertTrue(result['recovered']);self.assertEqual(new['world']['player']['stats'][11],6)
    def test_inputs_unchanged(self):
        saved=deepcopy((r,rows,last));full_guard();self.assertEqual(saved,(r,rows,last))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(OwnerBC);result=unittest.TextTestRunner(verbosity=2).run(suite)
    pins={str(p.relative_to(ROOT)):sha(p)for p in (ACT/'report.json',ACT/'packets.ndjson',ACT/'execution-sources.tar.gz',ACT/'execution-source-members.json',OUT/'single7_assets.py',OUT/'single7_assets_before.py',ROOT/'gateway/standalone.py',ROOT/'tests/browser/test_self_effect_family_live.py')}
    (OUT/'checks.json').write_text(json.dumps(dict(status='bounded_candidate_verified'if result.wasSuccessful()else'failed',tests=result.testsRun,actual_original_status=r['status'],actual_recovered=False,original_source_members=selected,source_sha256=pins),indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful()else 1)

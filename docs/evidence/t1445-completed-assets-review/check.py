"""T1445 pure dependency overlay; hypothetical entries, never new actual."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,struct,sys,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1445'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
assert hashlib.sha256((ROOT/'var/t1442/single7_assets.py').read_bytes()).hexdigest()=='caac386352d43735413a54222d3bca89e93024765ad48716dda4b132e5d5a4cc'
a=load('single7_assets',ROOT/'var/t1442/single7_assets.py')
b=load('t1445_adapter',ROOT/'var/t1444_completed_assets.py')
import test_single7_assets as fixture
r=json.loads((ROOT/'var/t1433-single7-02/report.json').read_text());prior=next(x['state']for x in r['steps']if x['step']=='root_failed_current')
raw=[json.loads(x)for x in(ROOT/'var/t1433-single7-02/packets.ndjson').read_text().splitlines()]

def fresh():
    s,rows=fixture.recovered(prior,raw)
    old=s['epoch'];s['epoch']=prior['epoch']+2;s['entry_generation']=prior['entry_generation']+1
    s['world']['skill_effects']['epoch']=s['epoch']
    for row in rows:
        if row['epoch']==old:row['epoch']=s['epoch']
    return s,rows

def guard():
    s,rows=fresh();return b.CompletedSevenAssets(prior,raw,s,rows),s,rows

def bd(s,rows,mp):
    fixture.append(s,rows,b'\xbd\x03\x0b'+struct.pack('<H',mp));s['world']['player']['stats'][11]=mp

def rewritten66(s,rows,mp):
    s=deepcopy(s);rows=deepcopy(rows);row=next(v for v in rows if v['epoch']==s['epoch']and v['data'].startswith('66'))
    packet=bytearray.fromhex(row['data']);struct.pack_into('<H',packet,80,mp);row['data']=packet.hex();s['world']['player']['stats'][11]=mp
    return s,rows

class Completed(unittest.TestCase):
    def test_actual_old_and_synthetic_complete_two_entries(self):
        g,s,rows=guard();req=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body={})]
        g.observe(s,rows,req);bd(s,rows,7);g.observe(s,rows,req)
        # Original old-entry tail may contain a natural BD not yet snapshotted.
        tail=deepcopy(s);bd(tail,rows,8)
        new,rows=fixture.recovered(tail,rows);new['entry_generation']+=1
        req.append(dict(path='/api/resync',body=dict(epoch=s['epoch'])))
        p=g.observe(new,rows,req);self.assertTrue(p['recovered']);self.assertEqual(p['owner']['stats'][11],8)
        bd(new,rows,9);g.observe(new,rows,req)
    def test_fresh_rollforward_and_rollback_without_raw(self):
        for mp in(5,7,15):
            s,rows=fresh();s,rows=rewritten66(s,rows,mp)
            with self.subTest(mp=mp),self.assertRaisesRegex(AssertionError,'Reentry owner66'):b.CompletedSevenAssets(prior,raw,s,rows)
    def test_new_bd_allowed_only_after_exact_initial66(self):
        s,rows=fresh();bd(s,rows,7);b.CompletedSevenAssets(prior,raw,s,rows)
        s,rows=fresh();s,rows=rewritten66(s,rows,5);bd(s,rows,6)
        with self.assertRaisesRegex(AssertionError,'Reentry owner66'):b.CompletedSevenAssets(prior,raw,s,rows)
    def test_recovery_rollback_not_hidden_by_new_bd(self):
        g,s,rows=guard();g.observe(s,rows);tail=deepcopy(s);bd(tail,rows,7)
        new,rows=fixture.recovered(tail,rows);new,rows=rewritten66(new,rows,6);bd(new,rows,7)
        with self.assertRaisesRegex(AssertionError,'Reentry owner66'):g.observe(new,rows,[dict(path='/api/resync',body=dict(epoch=s['epoch']))])
    def test_full_asset_and_forbidden_actions(self):
        changes=[lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),lambda s:s['world']['player'].update(budget=3),lambda s:s['world']['player'].update(gold=1),lambda s:s['world']['pets']['1:0']['stats'].__setitem__(10,1),lambda s:s['world']['skills'][0].update(level=9),lambda s:s['world'].update(skill_points=8)]
        for change in changes:
            g,s,rows=guard();change(s)
            with self.assertRaises(AssertionError):g.observe(s,rows)
        for op in(72,152,132):
            g,s,rows=guard();s['packet_counts']['zone:send:'+str(op)]=1
            with self.assertRaises(AssertionError):g.observe(s,rows)
        g,s,rows=guard()
        with self.assertRaises(AssertionError):g.observe(s,rows,[dict(path='/api/skills/allocate',body={})])
    def test_extra_old_tail_missing_raw_and_time_limit(self):
        s,rows=fresh();old=deepcopy(raw);q=deepcopy(raw[-1]);q['received_ms']=prior['bridge_ms']+1;old.append(q)
        with self.assertRaises(AssertionError):b.CompletedSevenAssets(prior,old,s,rows)
        for op in('66','67','68','44'):
            s,rows=fresh();rr=[v for v in rows if not(v['epoch']==s['epoch']and v['data'].startswith(op))]
            with self.subTest(op=op),self.assertRaises(AssertionError):b.CompletedSevenAssets(prior,raw,s,rr)
        g,s,rows=guard();s['bridge_ms']+=180001
        with self.assertRaises(AssertionError):g.observe(s,rows)
    def test_unknown_bc_and_pet_bd_not_allowed(self):
        for body in(b'\xbc\x03'+bytes(31),b'\xbd\x00\x0b\x06\x00'):
            g,s,rows=guard();fixture.append(s,rows,body)
            with self.assertRaises(AssertionError):g.observe(s,rows)
    def test_second_recovery_not_allowed(self):
        g,s,rows=guard();one,rows=fixture.recovered(s,rows);g.observe(one,rows)
        two,rows=fixture.recovered(one,rows)
        with self.assertRaises(AssertionError):g.observe(two,rows)
    def test_inputs_unchanged(self):
        s,rows=fresh();saved=deepcopy((prior,raw,s,rows));g=b.CompletedSevenAssets(prior,raw,s,rows);g.observe(s,rows);self.assertEqual(saved,(prior,raw,s,rows))

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Completed))
    out=dict(status='passed'if result.wasSuccessful()else'failed',tests=result.testsRun,synthetic_new_entries=True,actual_original_status=r['status'],adapter_sha256=hashlib.sha256((ROOT/'var/t1444_completed_assets.py').read_bytes()).hexdigest())
    (OUT/'checks.json').write_text(json.dumps(out,indent=2)+'\n');raise SystemExit(0 if result.wasSuccessful()else 1)

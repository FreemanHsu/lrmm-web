"""Replay only the isolated new motion condition using frozen sources; no live main."""
import gzip,json,sys,importlib.util,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1379'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tools')]
from live_owned_session import npc
r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1068-route02/report.json.gz').read_bytes()))
s=next(x['state'] for x in r['steps'] if x['step']=='npc300_before_read_283_1');original=json.dumps(s,sort_keys=True);results={}
for mode,method in [('before','stationary'),('after','idle')]:
 p=OUT/('flow-'+mode+'.py');sp=importlib.util.spec_from_file_location('frozen_'+mode,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 f=object.__new__(m._Dye807Flow);f.check=lambda state:state
 try:getattr(f,method)(s);results[mode]={'accepted':True}
 except AssertionError as e:results[mode]={'accepted':False,'error':str(e)}
 results[mode]['source_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
assert results['before']['accepted'] is False and results['after']['accepted'] is True
assert npc(s,283,near=True)['resource']==283 and json.dumps(s,sort_keys=True)==original
results['scope']='isolated motion gate with asset check bypassed; no slot0 asset qualification claim'
(OUT/'replay-gates.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))

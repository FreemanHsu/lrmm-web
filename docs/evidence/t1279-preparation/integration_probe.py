"""Pure integration of frozen root scope with real flow/model helpers; no transport."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import importlib.util,json,sys,tempfile,hashlib
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('root1279',ROOT/'var/t1279_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
import test_refined_strength_live as t
f=t.d
assert m.SELF=='var/t1279_root_runner.py' and m.PROFILE==f.STRENGTH_PROFILE['profile_id']
extra,sources=m.sources('acquire');assert m.SELF in sources and all(sources[n]==h for n,h in m.PINS.items())
r,a,pins=m.reviewed_predecessor();assert pins==m.PINS
last=next(x['state']for x in r['steps']if x['step']=='root_failed_current');fresh=deepcopy(last);fresh['world']['player']['stats'][10]=38397
assert m.tail_floor(r,a,ROOT/'var/t1255-actual01/packets.ndjson',last,fresh)==dict(hp=38397,mp=915)
proofs=[]
with tempfile.TemporaryDirectory() as tmp:
 raw=Path(tmp)/'raw';raw.write_text('');x=t.Owned(t.fresh(),raw)
 with t.StrengthLiveTests().stack(x):f.run_refined_acquisition(x,raw,0,profile_id=m.PROFILE)
 rows=[json.loads(line)for line in raw.read_text().splitlines()]
 for record in x.report['refined_attack_receipts']:
  before,after,op=(record[k]for k in ('before','after','receipt'))
  checker=object.__new__(f.RefinedFlow);checker.evasion=True;checker.profile=deepcopy(f.STRENGTH_PROFILE);checker.sources=deepcopy(f.STRENGTH_SOURCES)
  checker.last_result=(before,after,op);checker.rows=lambda offset:rows;checker.x=SimpleNamespace(report={},save=lambda:None)
  quote,row=f.RefinedFlow.purchase_quote(checker,before['shop_session']['catalog'],op['item'])
  assert quote['resource']==op['item'] and quote['quantity']==1
  f.one_command(before,after,157)
  f.RefinedFlow.prove(checker,'root_purchase',0,gold=after['world']['player']['gold'],slots={op['slot']:after['world']['inventory']['pocket'][str(op['slot'])]})
  proofs.append(checker.x.report['raw_proofs']['root_purchase'])
assert len(proofs)==2
result=dict(status='pure_root_dependency_integration_passed',actual_game_server=False,network=False,source_count=len(sources),root_wrapper_sha256=hashlib.sha256((ROOT/m.SELF).read_bytes()).hexdigest(),raw_purchase_proofs=proofs,limitations=['Fake Owned only for obtaining synthetic real-model transactions; no real entry/auth/SQL or deployment attestation.','Root uses real final quote/prove and whole asset helper; original report unchanged.'])
p=ROOT/'var/t1279/integration-probe01.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ('status','actual_game_server','source_count','root_wrapper_sha256')}))

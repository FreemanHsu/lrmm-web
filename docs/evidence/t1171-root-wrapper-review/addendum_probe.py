"""Prepared fresh reference and real historical asset fixture, no browser/main/network."""
import ast,sys,json,hashlib,importlib.util
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('t1171_existing_fixture',ROOT/'tests/unit/test_refined_attack_assets.py');fx=importlib.util.module_from_spec(spec);spec.loader.exec_module(fx)
from tree_handoff_flow import asset_observation,EXISTING_TIMERS
from pet_view import PetView

def require(ok,msg):
 if not ok:raise AssertionError(msg)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
path=ROOT/'var/t1170_root_runner01.py';frozen=sha(path);tree=ast.parse(path.read_text())
# No wrapper/module execution: isolate the actual class and JSON comparator.
class Base:
 def npc300_boundary(self,stage,before,after):self.adopted=True
ns={'Base':Base,'require':require,'deepcopy':deepcopy,'json':json,'cfg':SimpleNamespace(mode='prepared'),'sha':sha,'read':lambda p:json.loads(p.read_text())}
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='json_equal');exec(compile(ast.Module(body=[node],type_ignores=[]),'json_equal','exec'),ns)
cls=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name=='RefinedOwned');exec(compile(ast.Module(body=[cls],type_ignores=[]),'RefinedOwned','exec'),ns);Ref=ns['RefinedOwned']
initial=fx.fixture();landing,scroll=fx.returned(initial);prior,trade=fx.purchased(fx.purchase_before(landing))
original=deepcopy(prior);fresh=deepcopy(prior);fresh['epoch']+=2;fresh['entry_generation']+=1;fresh['bridge_ms']+=2000;fresh['packet_counts']={};fresh['world']['shop_operation']=None
count=0
for group,rows in fresh['world']['inventory'].items():
 for row in rows.values():
  if (group,row['item']) in EXISTING_TIMERS:row['duration']-=1;count+=1
assert count==9

def pet_change(s,offset):
 p=s['world']['pets']['1:0'];raw=bytearray.fromhex(p['record_hex']);raw[offset]^=1
 parsed=PetView.from_packet(b'\x67'+bytes(raw)).public()
 s['world']['pets']['1:0']=dict(parsed['view'],generation=p['generation']+1,origin=parsed['origin'],projection_revision=parsed['revision'],provenance=parsed['provenance'],stats_current=parsed['stats_current'],record_hex=bytes(raw).hex(),raw_hash=parsed['origin']['raw_hash'])
pet_change(fresh,96)
e=asset_observation(prior,prior,fresh);assert len(e['timers'])==9 and e['pet_wire_changes'];assert prior==original
work=OUT/'addendum-fixture';work.mkdir(exist_ok=True)
report={'steps':[{'step':'refined_before_close','state':prior}]};rp=work/'report.json';ap=work/'root-audit.json';rp.write_text(json.dumps(report));ap.write_text(json.dumps({'status':'root_acquisition_verified'}))
ref={'report_path':'var/t1170-acquire01/report.json','report_sha256':sha(rp),'audit_sha256':sha(ap)}
ns.update(runtime={'acquisition_reference':ref},config=lambda mode:SimpleNamespace(out=work))
checks=[]
def run(s,expect=True):
 x=object.__new__(Ref);x.initial=None;x.previous=None;x.receipts=[];x.report={};x.adopted=False;x.exact=lambda s:None;x.asset_gate=lambda s,label:None;x.anchor=lambda s:None
 try:x.refined_attack_boundary('fresh',None,s)
 except AssertionError as error:
  if expect:raise
  assert x.adopted and x.initial is None # ownership retained for own cleanup, baseline not admitted
  return str(error)
 assert expect and x.initial==s and x.report['acquisition_fresh_mapping']['reference']==ref
 return 'accepted'
checks.append({'case':'real793 + actual pure return/purchase -> new entry counter reset/timers/96', 'result':run(fresh)})
for kind in ('gold','other_item','skill_points','pet_stats','raw92','raw_address','timer_rebound','timer_excess'):
 s=deepcopy(fresh)
 if kind=='gold':s['world']['player']['gold']-=1
 elif kind=='other_item':s['world']['inventory']['pocket']['2']['count']-=1
 elif kind=='skill_points':s['world']['skill_points']+=1
 elif kind=='pet_stats':s['world']['pets']['1:1']['stats'][0]+=1
 elif kind=='raw92':pet_change(s,92)
 elif kind=='raw_address':pet_change(s,1)
 else:
  row=next(r for g,rs in s['world']['inventory'].items() for r in rs.values() if (g,r['item']) in EXISTING_TIMERS)
  row['duration']+=2 if kind=='timer_rebound' else -100
 checks.append({'case':kind,'rejected':run(s,False)})
s=deepcopy(fresh);s['epoch']=prior['epoch']
checks.append({'case':'sameentry96 remains forbidden','rejected':run(s,False)})
for kind in ('report_sha256','audit_sha256'):
 saved=ref[kind];ref[kind]='0'*64
 checks.append({'case':'wrong '+kind,'rejected':run(fresh,False)});ref[kind]=saved
rp.write_text(json.dumps({'steps':report['steps']*2}));ref['report_sha256']=sha(rp)
checks.append({'case':'duplicate refined_before_close','rejected':run(fresh,False)})
rp.write_text(json.dumps(report));ref['report_sha256']=sha(rp)
assert sha(path)==frozen and prior==original
result=dict(status='passed',wrapper_sha256=frozen,checks=checks,input_report_sha256=sha(ROOT/'docs/evidence/t1149-unequip-actual01/actual/report.json.gz'),bounds=['Real historical793 source; return/purchase and new entry mutations synthetic via real models/PetView','Isolated actual fresh branch; ownership auth and asset_gate continuation mocked because reviewed separately','No preparedmain, service, network or public-source writes'])
(OUT/'addendum-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

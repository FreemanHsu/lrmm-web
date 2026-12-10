from pathlib import Path
import sys,json,hashlib
R=Path('/Users/jun/Repos/lrmm-web');O=Path(__file__).parent;sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/unit'),str(R/'gateway')]
from test_pet_revive_all_intent import PetReviveAllIntentTests,be
files=['gateway/pet_revive_all_intent.py','gateway/pet_lifecycle.py','gateway/pet_revive_price.py','tests/unit/test_pet_revive_all_intent.py','tests/unit/test_pet_revive_intent.py','web/pet-revive-all-ui.js']
sha={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in files};(O/'input-sha256.json').write_text(json.dumps(sha,indent=2)+'\n');(O/'pet-revive-all-ui.js').write_bytes((R/'web/pet-revive-all-ui.js').read_bytes())
cases=[]
def case(name,actions,zero=False):
 t=PetReviveAllIntentTests();t.setUp()
 if zero:t.service['tax_ratio_raw']=0;t.intent=t.prepare()
 states=[dict(step='initial',receipt=t.intent.public())]
 for label,fn in actions:fn(t);states.append(dict(step=label,receipt=t.intent.public()))
 cases.append(dict(name=name,states=states))
def gold(n):return lambda t:t.observe(be(n))
def a4(n,dup=False):return lambda t:t.observe(bytes((0xa4,n)),duplicate=dup)
finish=lambda t:t.intent.finish_unconfirmed()
case('normal-full',[('BE1',gold(8976)),('A4-0',a4(0)),('BE2',gold(7952)),('A4-19',a4(19)),('finish-frozen',finish),('late-frozen',lambda t:t.intent.observe(None,None,None,None,None,gold_before=None,gold_after=None))])
case('BE-only-timeout',[('BE',gold(8976)),('timeout',finish)])
case('nonprefix-timeout',[('BE',gold(8976)),('A4-19',a4(19)),('timeout',finish),('late-BE',gold(7952)),('late-A4',a4(0))])
case('zero-fee',[('BE1',gold(10000)),('duplicate-BE',gold(10000)),('A4-0',a4(0)),('BE2',gold(10000)),('A4-19',a4(19))],True)
case('zero-missing-second-BE',[('BE1',gold(10000)),('A4-0',a4(0)),('A4-19',a4(19))],True)
for debit in [1023,1025,2048,2612]:case('debit-'+str(debit),[('BE',gold(10000-debit)),('A4',a4(0))])
case('A4-no-BE',[('A4',a4(0))])
for slot in [1,2]:case('noncandidate-'+str(slot),[('A4',a4(slot,True))])
case('balance-increase',[('BE',gold(10001))])
case('excess-total',[('BE',gold(4777))])
case('second-different-BE',[('BE1',gold(8976)),('BE2',gold(7952))])
case('gold-gap',[('BE',lambda t:t.observe(be(8976),gold_before=9999))])
case('duplicate-A4',[('BE',gold(8976)),('A4',a4(0)),('duplicate-A4',a4(0,True))])
case('descending-A4',[('BE1',gold(8976)),('A4-19',a4(19)),('BE2',gold(7952)),('A4-0',a4(0))])
case('silence',[('timeout',finish)])
(O/'model-receipts.json').write_text(json.dumps(cases,indent=2)+'\n');print(len(cases),'actual model sequences',sum(len(c['states']) for c in cases),'snapshots')

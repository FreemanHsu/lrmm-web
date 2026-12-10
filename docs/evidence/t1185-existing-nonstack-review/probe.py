"""201-only original native windows and current in-memory purchase path."""
import sys,json,hashlib,asyncio,struct,re
from copy import deepcopy
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
from research_hp_item import virtual_read
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from test_nonstack_purchase import NonstackSession
sha=lambda b:hashlib.sha256(b).hexdigest()
e=json.loads((ROOT/'docs/evidence/t798-enchant-shop-generation.json').read_text());binary=(ROOT/'var/research-sources/ZoneServer').read_bytes();asm=(ROOT/'var/research-sources/ZoneServer.asm').read_bytes()
assert sha(binary)==e['source_sha256']['server'] and sha(asm)==e['source_sha256']['server_asm']
windows=[]
for w in e['windows']:
 lo,hi=int(w['start'],16),int(w['end_exclusive'],16);raw=virtual_read(binary,lo,hi-lo)
 assert raw.hex()==w['raw_hex'] and sha(raw)==w['bytes_sha256']
 excerpt=[s for s in asm.decode().splitlines() if (m:=re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',s)) and lo<=int(m[1],16)<hi]
 assert excerpt==w['assembly'];windows.append(w)
(OUT/'native-windows.json').write_text(json.dumps(dict(server_sha256=sha(binary),asm_sha256=sha(asm),windows=windows,item201=next(r for r in e['item_rows'] if r['fields']['idx']=='201')),indent=2)+'\n')
profile=ordinary_purchase_profile(201);assert profile['raw_max_count']==0 and profile['max_count']==1 and profile['expected_new_fields']==dict(option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
r=json.loads((ROOT/'var/t1176-prepared02/report.json').read_text());state=next(q['state'] for q in r['steps'] if q['step']=='root_failed_current');before=deepcopy(state['world']['inventory']['pocket']);gold=state['world']['player']['gold'];first=next(i for i in range(80) if str(i) not in before)
assert before['19']==dict(slot=19,item=201,count=1,option=2,option_level=1,duration=0,synergy=0,synergy_level=0)
new=dict(slot=first,item=201,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0);after=deepcopy(before);after[str(first)]=new;checks=[]
def make():return OrdinaryPurchase('t1185-synthetic',before,gold,10,profile=profile,quantity=1,unit_price=2500)
for order in ('85_BE','BE_85'):
 m=make()
 for stage in order.split('_'):
  if stage=='85':m.observe_inventory(after,first,11)
  else:m.observe_gold(gold-2500,12)
  if stage==order.split('_')[0]:assert m.public()['status']=='pending'
 assert m.public()['status']=='confirmed' and m.public()['slot']==first;checks.append('real804 bag retained enhanced201 model '+order)
for name in ('old_option','old_count','old_duration','new_option','new_duration','wrong_slot','extra_item'):
 m=make();bad=deepcopy(after)
 if name.startswith('old_'):bad['19'][name[4:]]+=1
 elif name.startswith('new_'):bad[str(first)][name[4:]]+=1
 elif name=='wrong_slot':bad[str(first+1)]=dict(bad.pop(str(first)),slot=first+1)
 else:bad[str(first+1)]=dict(new,slot=first+1,item=201)
 assert m.observe_inventory(bad,first,11)=='conflict';checks.append('rejected '+name)
async def session(order):
 t=NonstackSession('test_85_then_be_and_duplicate_never_resends');await t.asyncSetUp()
 try:
  t.b.world['inventory']['pocket']=deepcopy(before);t.b.world['player']['gold']=gold
  t.b.shop_session.catalog['items'][0]['base_price']=2500;t.obj['expected'].update(base_price=2500,total=2500)
  t.obj['request_id']='t1185-'+order
  initial=await t.buy();assert initial['status']=='pending'
  calls={'85':bytes([0x85,first,1])+struct.pack('<HHBBIBB',201,1,0,0,0,0,0),'BE':struct.pack('<BI',0xbe,gold-2500)}
  for i,kind in enumerate(order.split('_')):
   await t.b.on_packet(calls[kind],200+i)
   assert t.b.world['shop_operation']['status']==('pending' if i==0 else 'confirmed')
  result=await t.buy();assert result['status']=='confirmed' and t.b.world['inventory']['pocket']==after and len(t.sent)==1 and t.sent[0]==bytes.fromhex('9d076401000100')
  return dict(order=order,receipt=result,synthetic_wire=t.sent[0].hex(),old_record=t.b.world['inventory']['pocket']['19'])
 finally:await t.asyncTearDown()
sessions=[asyncio.run(session(order)) for order in ('85_BE','BE_85')]
# Existing refined helper rejects this historical bag before any business; record rather than alter it.
sys.path.insert(0,str(ROOT/'tests/browser'))
from refined_attack_assets import asset_observation
try:asset_observation(state,state,state,[])
except AssertionError as error:assert str(error)=='Prepared requires one ordinary201 baseline';restriction=str(error)
else:raise AssertionError('Expected finite driver restriction absent')
result=dict(status='already_supported_by_current_product',native_window_count=len(windows),profile=profile,source_report_sha256=sha((ROOT/'var/t1176-prepared02/report.json').read_bytes()),historical_epoch=804,existing201=before['19'],synthetic_first_empty=first,synthetic_new201=new,checks=checks,synthetic_real_session=sessions,refined_helper_restriction=restriction,bounds=['Only201 considered; historical804 bag not a current action target','Fake transport/no socket actualsession fixture; receipts generated from synthetic85/BE not live proof','Native6 bounded generation/add/purchase/wire windows rechecked exact source SHA','No product code changes, no877 rule expansion'])
(OUT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','native_window_count','existing201','synthetic_first_empty','checks','refined_helper_restriction')},ensure_ascii=False,indent=2))

"""Real transaction models/proofs at the AST-extracted root callback; fake packet reader only."""
import contextlib,io,runpy,sys,json,struct,uuid
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web')
with contextlib.redirect_stdout(io.StringIO()):g=runpy.run_path(str(ROOT/'var/t1202/probe.py'))
C,scope,flow=g['C'],g['scope'],g['flow']
sys.path.insert(0,str(ROOT/'tests/unit'))
import test_refined_evasion_assets as fixtures
from test_refined_evasion_live import fresh,transact,encode
from types import SimpleNamespace
checks=[]

def rawcase(kind,variant):
 if kind=='purchase':
  base=fixtures.initial();after,r=fixtures.purchase(base,201);before=r['before'];op=r['receipt']
  op['request_id']=str(uuid.uuid4());after['world']['shop_operation']=deepcopy(op)
  after['packet_counts']['zone:send:157']=before['packet_counts'].get('zone:send:157',0)+1
  c=before['shop_session']['catalog'];quote,row=flow.RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),c,201)
  body=dict(epoch=before['epoch'],npc_key=f"5:{c['npc']}",expected_resource=33,revision=c['revision'],slot=row['slot'],expected=quote,request_id=op['request_id'])
  packets=[encode(after['world']['inventory']['pocket'][str(op['slot'])]), b'\xbe'+struct.pack('<I',after['world']['player']['gold'])]
  rows=[dict(epoch=before['epoch'],received_ms=before['bridge_ms']+(i+1)*100,data=b.hex()) for i,b in enumerate(packets)]
 else:
  before=fresh(prepared=True);after,body,rows=transact(before);body['request_id']=str(uuid.uuid4())
  after['world']['inventory_operation']['request_id']=body['request_id'];op=deepcopy(after['world']['inventory_operation'])
 if variant=='missing':rows=rows[:-1]
 elif variant=='duplicate':rows=rows+[deepcopy(rows[-1])]
 elif variant=='wrong_body':body['expected_resource']=57 if kind=='purchase' else None
 elif variant=='wrong_uuid':body['request_id']=str(uuid.uuid4())
 elif variant=='old_epoch':rows=[dict(v,epoch=before['epoch']-1) for v in rows]
 elif variant=='wrong_order':
  payload=[v['data'] for v in rows][::-1];rows=[dict(v,data=b) for v,b in zip(rows,payload)]
 r=dict(kind=kind,before=deepcopy(before),after=deepcopy(after),receipt=deepcopy(op))
 x=g['obj']('acquire' if kind=='purchase' else 'prepared',before);x.raw_offset=0;x.anchor=lambda s:None
 x.report['refined_attack_receipts']=[r]
 x.report['requests']=[dict(path='/api/shop/buy' if kind=='purchase' else '/api/inventory/enchant',body=body)]
 x.asset_calls=[];x.asset_gate=lambda s,stage:x.asset_calls.append(stage)
 scope['packet_rows']=lambda *args:deepcopy(rows);scope['m']=SimpleNamespace(complete_offset=lambda p:0)
 scope['json_equal']=lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
 accepted=False;error=None
 try:C.refined_attack_boundary(x,kind+'_confirmed',before,after);accepted=True
 except (AssertionError,ValueError) as e:error=str(e)
 expected=variant=='valid'
 checks.append(dict(kind=kind,variant=variant,accepted=accepted,expected=expected,passed=accepted==expected,
                    asset_called=bool(x.asset_calls),error=error))
 if not accepted:assert not x.asset_calls and not x.receipts
for kind in ('purchase','enchant'):
 for variant in ('valid','missing','duplicate','wrong_body','wrong_uuid','old_epoch'):
  rawcase(kind,variant)
rawcase('enchant','wrong_order')
print(json.dumps(dict(wrapper_sha256=g['out']['wrapper_sha256'],policy_checks=g['out']['checks'],policy_failures=g['out']['failures'],checks=checks,failures=[c for c in checks if not c['passed']],
 scope='real model receipt and original proof functions; synthetic RX reader, root asset/ownership stand-ins; no live bytes'),indent=2))

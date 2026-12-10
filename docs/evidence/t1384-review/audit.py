"""T1384 finite offline partial audit. Never constructs an actual after snapshot."""
import sys,json,hashlib,importlib.util
from pathlib import Path
from copy import deepcopy
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1384';ACT=ROOT/'var/t1377-dye807-actual01'
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((ACT/'report.json').read_text());rawbytes=(ACT/'packets.ndjson').read_bytes();rows=[json.loads(l)for l in rawbytes.splitlines()]
assert sha(ACT/'report.json')=='abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517'
assert sha(ACT/'packets.ndjson')==r['raw_sha256']=='ee6fc18d53655eae7acfdb09eb373ebd12b91fb5ecd500c202724a4ea475dae4'
sourcefiles=['gateway/client.py','gateway/standalone.py','gateway/shop_purchase.py','gateway/shop_purchase_profile.py','gateway/gameplay.py','gateway/shop.py','tests/browser/dye807_assets.py','tests/browser/test_dye_item_live.py','tests/browser/test_pet_heal_live.py','tests/browser/test_equipment_enchant_live.py','tests/unit/test_dye807_assets.py','var/t1377_dye807_root.py']
sources={k:sha(ROOT/k)for k in sourcefiles}
for k,v in sources.items():assert r['source_sha256'][k]==v,(k,'execution source differs')
from gameplay import inventory_delta
from shop import gold_update,shop_catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from test_pet_heal_live import writes
import dye807_assets as a
before=r['steps'][-1]['state'];terminal=r['terminal_state'];buy=[q for q in r['requests']if q['path']=='/api/shop/buy'];assert len(buy)==1 and buy[0]['http_status']==200
assert r['steps'][-1]['step']=='dye807_before_buy' and before['epoch']==853
body=buy[0]['body'];tail=[x for x in rows if x['received_ms']>before['bridge_ms']]
assert [x['data']for x in tail]==['850d01270301000000000000000000','be84ce7900']
assert all(x['epoch']==853 for x in tail)
catalogs=[shop_catalog(bytes.fromhex(x['data']))for x in rows if x['epoch']==853 and x['data'].startswith('9c')]
assert len(catalogs)==1;c=before['shop_session']['catalog'];assert all(c[k]==v for k,v in catalogs[0].items())
assert c['items'][body['slot']]['resource']==807 and body['expected']['total']==100 and c['tax_ratio']==100
pocket=deepcopy(before['world']['inventory']['pocket']);slot,item=inventory_delta(bytes.fromhex(tail[0]['data']));gold=gold_update(bytes.fromhex(tail[1]['data']))
assert slot==next(i for i in range(80)if str(i)not in pocket)==13
model=OrdinaryPurchase(body['request_id'],pocket,before['world']['player']['gold'],0,profile=ordinary_purchase_profile(807),quantity=1,unit_price=100)
pocket[str(slot)]=item;model.observe_inventory(pocket,slot,1);model.observe_gold(gold,2);derived=model.public();assert derived['status']=='confirmed'
assert before['world']['player']['gold']-gold==100 and item==dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert terminal['world'] is None and terminal['phase']=='offline' and terminal['epoch']==854
assert terminal['transport']['last_close']==dict(epoch=852,complete=True,roles=['login','manager','zone'])
delta={k:terminal['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)for k in set(terminal['packet_counts'])|set(before['packet_counts']) if k.startswith('zone:send:') and terminal['packet_counts'].get(k,0)!=before['packet_counts'].get(k,0)}
assert delta=={'zone:send:157':1,'zone:send:None':1}
expected=writes(before);expected['zone:send:157']=expected.get('zone:send:157',0)+1;assert writes(terminal)==expected
assert not any(q['path']in('/api/inventory/use-dye','/api/resync') for q in r['requests'])
assert r['status']=='failed' and r['failure']['message']=='Exactly one transaction write required'
assert not any(k in r for k in ('root_purchase_proof','dye807_purchase','root_dye_proof','dye807_dye'))
# Only existing synthetic fixture states are modified below; NEVER actual state.
spec=importlib.util.spec_from_file_location('t1384_fixture',ROOT/'tests/unit/test_dye807_assets.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
g,s,rr,req=f.chain();proof=g.purchase
probes=[]
def reject(name,fn,message):
 try:fn()
 except AssertionError as e:
  assert str(e)==message;probes.append(dict(name=name,result='expected_rejection',message=str(e)))
 else:raise AssertionError(name+' did not reject')
# Proof raw is transaction-only; use full fixture rows for the raw9C prefix.
a.purchase_proof(proof['before'],proof['after'],proof['body'],rr)
changed=deepcopy(proof['after']);changed['packet_counts']['zone:send:None']=changed['packet_counts'].get('zone:send:None',0)+1
reject('synthetic purchase + empty heartbeat',lambda:a.purchase_proof(proof['before'],changed,proof['body'],rr),'Exactly one transaction write required')
expected=writes(proof['before']);expected['zone:send:157']=expected.get('zone:send:157',0)+1;assert writes(changed)==expected
changed=deepcopy(s);changed['packet_counts']['zone:send:None']=changed['packet_counts'].get('zone:send:None',0)+1
reject('synthetic already proved assets + empty heartbeat',lambda:g.observe(changed,rr,req),'Unexpected send/retry or missing mapped write')
unknown=deepcopy(changed);unknown['packet_counts']['zone:send:222']=1;assert writes(unknown)!=writes(s)
probes.append(dict(name='existing writes still retains extra real opcode222',result='retained'))
summary=dict(scope='partial actual raw replay plus explicit synthetic counter probes; no actual after snapshot fabricated',report_sha256=sha(ACT/'report.json'),raw_sha256=sha(ACT/'packets.ndjson'),original_status=r['status'],original_failure=r['failure'],source_commit=r['source_commit'],source_count=len(r['source_sha256']),selected_execution_sources_verified=sources,requests=dict(Counter(q['path']for q in r['requests'])),all_http_200=all(q['http_status']==200 for q in r['requests']),captured_rows=len(rows),before=dict(epoch=853,bridge_ms=before['bridge_ms'],gold=before['world']['player']['gold'],color=before['world']['player']['color']),actual_tail=tail,actual_purchased_record=item,actual_gold_after=gold,derived_model_public=derived,derived_model_public_is_archived_public_after=False,model_observation_ordinals='local 1/2; not captured server sequence',send_delta=delta,heartbeat=dict(count=1,opcode=None,body_length=0,basis='Connection.send payload[0] if payload else None; Standalone.trace counter',precise_time_not_recorded=True,protocol_log_omits_zone_none=True),missing=['public post-purchase full snapshot','archived public shop receipt','post-purchase screenshot','shop close/dye/refresh/recovery stages'],normal_close=dict(offline_epoch=854,last_close=terminal['transport']['last_close'],normal_close_verified=r['normal_close_verified'],source_stable_report=r['source_hashes_stable']),synthetic_probes=probes)
(OUT/'evidence.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
assert sha(ACT/'report.json')==summary['report_sha256'];assert sha(ACT/'packets.ndjson')==summary['raw_sha256']
print(json.dumps(dict(original_status=r['status'],raw_purchase_confirmed=True,public_after_available=False,counter_probes=probes,inputs_unchanged=True),ensure_ascii=False))

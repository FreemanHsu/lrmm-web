"""Root one-time read-only audit of completed normal201 purchase."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
from gameplay import inventory_delta
from shop import shop_catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
P=ROOT/'var/t1176-acquire01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
r=read(P/'report.json');rows=[json.loads(x) for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_refined_acquire_requires_root_review' and r['mode']=='acquire'
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
paths=['/api/login','/api/characters/select','/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close','/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert sha(P/'packets.ndjson')==r['raw_sha256']
for n,h in r['source_sha256'].items():assert sha(ROOT/n)==h,n
states={q['step']:q['state'] for q in r['steps']};assert len(states)==len(r['steps'])
initial,last=states['refined_fresh'],states['refined_before_close']
assert len(r['refined_attack_receipts'])==1;e=r['refined_attack_receipts'][0]
assert e['kind']=='purchase';before,after,op=e['before'],e['after'],e['receipt']
entry=f.refined_entry_proof(rows,initial)
catalogs=[v for v in rows if v['epoch']==initial['epoch'] and bytes.fromhex(v['data'])[0]==0x9c]
assert len(catalogs)==2
for packet,label in zip(catalogs,('initial_quote_201','purchase_catalog_201')):
 c=states[label]['shop_session']['catalog']
 assert shop_catalog(bytes.fromhex(packet['data']))=={k:c[k] for k in ('npc','mode','tax_ratio','items')}
 assert packet['received_ms']<=states[label]['bridge_ms'] and c['resource']==33
quote,row=f.reviewed_quote(before['shop_session']['catalog'],201)
assert f.reviewed_quote(states['initial_quote_201']['shop_session']['catalog'],201)==(quote,row)
intent=next(q['body'] for q in r['requests'] if q['path']=='/api/shop/buy')
c=before['shop_session']['catalog']
assert intent==dict(epoch=before['epoch'],npc_key='5:'+str(c['npc']),expected_resource=33,revision=c['revision'],slot=row['slot'],expected=quote,request_id=op['request_id'])
economic=[v for v in f.refined_interval(rows,before,after) if bytes.fromhex(v['data'])[0] in (0x85,0xbe,0xc4)]
assert [bytes.fromhex(v['data'])[0] for v in economic]==[0x85,0xbe]
pocket=deepcopy(before['world']['inventory']['pocket'])
model=OrdinaryPurchase(op['request_id'],pocket,before['world']['player']['gold'],0,profile=ordinary_purchase_profile(201),quantity=1,unit_price=quote['total'])
for seq,v in enumerate(economic,1):
 b=bytes.fromhex(v['data'])
 if b[0]==0x85:
  slot,item=inventory_delta(b);assert slot==next(i for i in range(80) if str(i) not in pocket)
  assert item==f.ordinary(slot,201);pocket[str(slot)]=item;model.observe_inventory(pocket,slot,seq)
 else:model.observe_gold(int.from_bytes(b[1:],'little'),seq)
expected=dict(model.public(),epoch=before['epoch'],npc_key='5:'+str(c['npc']),npc_resource=33,catalog_revision=c['revision'],catalog_slot=row['slot'])
assert expected==op and model.public()['status']=='confirmed' and pocket==after['world']['inventory']['pocket']
f.one_command(before,after,157)
evidence=[]
for q in r['steps']:
 s=q['state']
 if s.get('world') and s['ready']:
  receipts=[e] if s['bridge_ms']>=after['bridge_ms'] else []
  evidence.append(dict(label=q['step'],proof=asset_observation(initial,initial,s,receipts)))
for q in r['root_write_preimages']:
 s=q['state'];receipts=[e] if s['bridge_ms']>=after['bridge_ms'] else []
 evidence.append(dict(label=q['stage'],proof=asset_observation(initial,initial,s,receipts)))
prior=read(ROOT/'var/t1170-acquire01/report.json');returned=next(q['state'] for q in prior['steps'] if q['step']=='root_failed_current')
cross=protected_assets(returned,returned,initial)
assert f.writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':2,'zone:send:157':1}
assert last['shop_session']['catalog'] is None and last['world']['player']['gold']==4169082335
assert last['world']['inventory']['pocket']['1']['count']==93 and last['world']['inventory']['pocket']['15']['count']==10
spec=importlib.util.spec_from_file_location('t1176_audit_envelope',ROOT/'var/t1176_root_runner01.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==800 and s['transport']['last_close']==dict(epoch=799,complete=True,roles=['login','manager','zone'])
late=[v for v in rows if v['received_ms']>last['bridge_ms'] and bytes.fromhex(v['data'])[0] in (0x85,0xbe,0xc4)]
assert not late
result=dict(status='root_acquisition_verified',report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entry=entry,
 actual_catalogs=catalogs,purchase_raw=economic,purchase_model=expected,asset_observations=evidence,return_to_fresh_mapping=cross,
 normal_close_verified=True,no_scroll=True,no_moves=True,no_enchant=True,late_economic_rows=late,selected_sql_verified=False)
put(P/'root-audit.json',result);put(ROOT/'var/t1176-acquire01-offline-after.json',s)
lease=read(ROOT/'var/t1176-acquire01-lease-active.json');lease.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=result['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc'])
put(ROOT/'var/t1176-acquire01-lease.json',lease)
print(json.dumps({k:result[k] for k in ('status','source_count','raw_rows','normal_close_verified','no_scroll','no_moves','no_enchant')}))

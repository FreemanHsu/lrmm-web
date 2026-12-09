"""T1107 finite offline replay; never import/execute a live main or HTTP."""
from pathlib import Path
from copy import deepcopy
import json,sys,hashlib,collections,importlib.util,datetime as dt
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent;SRC=OUT/'source';sys.dont_write_bytecode=True
sys.path[:0]=[str(SRC/'tests/browser'),str(SRC/'gateway')]
from entry import map_entry
from gameplay import inventory_entry,inventory_delta
from shop import shop_catalog,gold_update
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
import test_pet_target_live as d
import quickbar_member_item_flow as f
import test_quest2_return_submit_live as recovery
from test_map113_live import assets
from test_fireball_live import differences
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=ROOT/'var/t1103-actual01';r=read(p/'report.json');rows=[json.loads(z) for z in (p/'packets.ndjson').read_text().splitlines()]
runtime=read(ROOT/'var/t1103-runtime01.json');lease=read(ROOT/'var/t1103-lease01-active.json');released=read(ROOT/'var/t1103-lease01.json');offline=read(ROOT/'var/t1103-offline-after01.json');deploy=read(ROOT/'var/t1103-deployment01.json')
assert r['status']=='observed_delayed_F_item_recovery_requires_root_review' and r['errors']==[] and not r.get('failure') and not r.get('cleanup_error')
assert r['raw_sha256']==sha(p/'packets.ndjson') and len(r['source_sha256'])==537 and r['source_sha256']==runtime['driver_source_sha256']
assert r['source_commit']==runtime['execution_source_commit']==lease['source_commit']=='b51ce52e7655168b9c79600f0336f777f1d0307c'
assert r['root_runtime_sha256']==lease['runtime_sha256']==sha(ROOT/'var/t1103-runtime01.json')
assert r['root_lease_sha256']==sha(ROOT/'var/t1103-lease01-active.json')
assert r['root_script_sha256']==lease['wrapper_sha256']==sha(SRC/'var/t1103_root_runner.py')=='f29eb6309155d9b09423895a3f77b6b3519f903835ab95793c712aef61895175'
assert lease['script_sha256']==sha(SRC/'var/t1060_root_runner_before_t1068.py')
assert runtime['deployment_sha256']==sha(ROOT/'var/t1103-deployment01.json')
assert all(runtime[k]==deploy[k] for k in ('source_commit','source_sha256','assets','manifest_sha256','static_source_commit','gateway_pid'))
assert released['status']=='released' and released['report_sha256']==sha(p/'report.json') and released['packets_sha256']==sha(p/'packets.ndjson') and released['source_files_verified']==537
assert all(released[k]==v for k,v in lease.items() if k!='status')
assert dt.datetime.fromisoformat(lease['expires_at_utc'])-dt.datetime.fromisoformat(lease['issued_at_utc'])==dt.timedelta(seconds=600)
assert dt.datetime.fromisoformat(lease['issued_at_utc'])<=dt.datetime.fromisoformat(r['observed_start_utc'])<dt.datetime.fromisoformat(r['observed_end_utc'])<dt.datetime.fromisoformat(lease['expires_at_utc'])
steps={q['step']:q['state'] for q in r['steps']};online=[q for q in r['steps'] if q['state']['phase']=='online'];fresh=steps['quick_item_fresh'];last=steps['quick_item_before_close']
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/shop/open','/api/shop/buy','/api/shop/close',f.PATH,'/api/resync','/api/logout']
assert all(q['http_status']==200 for q in r['requests'])
# Full raw reducers replay each exact snapshot, not the report's verdict booleans.
checks=[]
for q in online:
 s=q['state'];prefix=d.snapshot_rx_prefix(s,rows);world=s['world'];packets=[bytes.fromhex(z['data']) for z in prefix]
 e=next(z for z in prefix if z['data'].startswith('66'));entry=map_entry(bytes.fromhex(e['data']),e['received_ms']);player=deepcopy(entry['player'])
 inv=inventory_entry(next(z for z in packets if z[0]==0x68))
 for z in packets:
  if z[0]==0x85:
   slot,item=inventory_delta(z)
   if item is None:inv['pocket'].pop(str(slot),None)
   else:inv['pocket'][str(slot)]=item
  elif z[0]==0xbe:player['gold']=gold_update(z)
  elif z[:2]==b'\xbd\x03':player['stats'][z[2]]=int.from_bytes(z[3:5],'little')
 assert entry['map']==world['map']=='057'
 assert all(world['player'][k]==v for k,v in player.items()),(q['step'],'player')
 assert inv==world['inventory'],(q['step'],'inventory')
 for opcode,decoder,key in [(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points'),(0x43,parse_quest_snapshot,'quests'),(0x44,parse_synthesis_techniques,'synthesis_techniques')]:
  assert decoder([z for z in packets if z[0]==opcode][-1])==world[key],(q['step'],key)
 life=d.preparation_lifecycle(s,rows)
 assert len(world['pets'])==6 and all(v['storage']==1 for v in world['pets'].values())
 checks.append(dict(step=q['step'],epoch=s['epoch'],bridge_ms=s['bridge_ms'],raw_count=len(prefix),pet_revision=life.snapshot()['revision'],gold=player['gold'],owner_vitals=player['stats'][10:14],pocket_items=len(inv['pocket'])))
print('PASS complete raw66/6x67/68/43/44/4A/46 plus85/BE/BD replay',len(checks))
# Independently compare the last reviewed772 predecessor, including all raw bytes.
prior_path=ROOT/'var/t1090-pet18-other-actual02/report.json'
assert sha(prior_path)=='582ce126a017a4f24ce7565adfa316032cfe427204b1a9eac409543e273b6954'
prior_report=read(prior_path);prior=next(z['state'] for z in prior_report['steps'] if z['step']=='final_assets')
assert prior['epoch']==772 and prior_report['normal_close_verified'] and prior_report['ended_offline']
assert assets(prior['world'])==assets(fresh['world'])
assert prior['world']['pets'].keys()==fresh['world']['pets'].keys()
assert all(pet['record_hex']==fresh['world']['pets'][k]['record_hex'] and pet['raw_hash']==fresh['world']['pets'][k]['raw_hash'] for k,pet in prior['world']['pets'].items())
# Strict full assets: there were no timer changes within this actual run.
item=r['requests'][5]['body']['expected'];assert item==dict(slot=13,item=4376,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
base=assets(fresh['world']);pet_changes=[]
for q in online:
 s=q['state'];expected=deepcopy(base)
 if q['step'] not in ('quick_item_fresh','quick_item_approach_0','quick_item_before_open','quick_item_catalog','quick_item_before_buy'):expected['player']['gold']-=50
 if q['step'] in ('quick_item_purchase_result','quick_item_purchased_assets','quick_item_shop_closed','quick_item_selected_assets','quick_item_before_use'):expected['inventory']['pocket']['13']=item
 assert not differences(expected,assets(s['world'])),(q['step'],differences(expected,assets(s['world'])))
 for key,old in fresh['world']['pets'].items():
  now=s['world']['pets'][key];a=bytes.fromhex(old['record_hex']);b=bytes.fromhex(now['record_hex']);delta=[i for i,(u,v) in enumerate(zip(a,b)) if u!=v]
  assert len(a)==len(b)==120 and hashlib.sha256(b).hexdigest()==now['raw_hash'] and now['origin']['record_hex']==now['record_hex'] and now['origin']['raw_hash']==now['raw_hash']
  assert (not delta if s['epoch']==fresh['epoch'] else set(delta)<=set(range(96,100)))
  if delta:pet_changes.append(dict(step=q['step'],key=key,offsets=delta,before=old['raw_hash'],after=now['raw_hash']))
assert f.entry_proof(rows,fresh,mode=f.DELAYED_MODE)==r['fresh_raw']
assert f.entry_proof(rows,steps['quick_item_recovered'],mode=f.DELAYED_MODE)==r['recovery_raw']
# Exact new9C compared to fresh catalog, then unique purchase/use original windows.
cat=shop_catalog(bytes.fromhex(next(x['data'] for x in rows if x['data'].startswith('9c'))));view=steps['quick_item_catalog']['shop_session']['catalog']
assert all(view[k]==v for k,v in cat.items()) and cat['items'][10]==dict(slot=10,kind=2,resource=4376,base_price=50)
purchase=f.purchase_proof(steps['quick_item_before_buy'],steps['quick_item_purchase_result'],r['requests'][3]['body'],rows,item);assert purchase==r['purchase_proof']
use=f.receipt_proof(steps['quick_item_before_use'],steps['quick_item_result'],r['requests'][5]['body'],rows,mode=f.DELAYED_MODE);assert use==r['quick_item_proof']
assert [x['data'] for x in rows if x['data'].startswith('85')]==['850d01181101000000000000000000','850d00']
assert [x['data'] for x in rows if x['data'].startswith('be')]==['be12247a00']
assert [x['data'] for x in rows if x['data'].startswith('bd')]==['bd030b0f00']
assert not any(x['data'].startswith(('84','9d')) for x in rows)
assert f.owner_vital_window(rows,fresh,last)['decreases']==[]
assert d.writes(steps['quick_item_before_resync'])=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':1,'zone:send:157':1,'zone:send:132':1}
assert d.writes(last)=={'zone:send:100':1,'zone:send:105':1}
assert steps['quick_item_hard_reload']['epoch']==774 and d.writes(steps['quick_item_hard_reload'])==d.writes(steps['quick_item_result'])
assert steps['quick_item_hard_reload']['world']['inventory_operation']==steps['quick_item_result']['world']['inventory_operation']
assert r['hard_reload_zero_POST'] and r['purchase_cancel_zero_POST'] and r['pointer_cancel_zero_POST']
print('PASS unique purchase50GP/new1/use delete/MP15, no other assets or within-run timers, six exact pocket raw')
# Metadata whitelist only; no credential or arbitrary protocol payload export.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];size=journal.stat().st_size;assert 0<=size-offset<=16*1024*1024
with journal.open('rb') as fp:fp.seek(offset);data=fp.read(size-offset)
metadata=[];delays=[];closes=[]
allowed=('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes','selection')
for line in data[:data.rfind(b'\n')+1].splitlines():
 z=json.loads(line)
 if z['id']>r['terminal_state']['last_event_id']:break
 if z['type'] in ('phase','protocol','login_status','character_selection'):
  safe={k:z[k] for k in allowed if k in z}
  if z['type']=='character_selection' and isinstance(z.get('selection'),dict):safe['selection']={k:z['selection'][k] for k in ('epoch','selection_id','status')}
  metadata.append(safe)
 if z['type']=='consumable_delay_state' and z['id'] in [v['id'] for v in r['delay_events']]:delays.append({k:z[k] for k in ('id','type','epoch','bridge_ms','state')})
zone_sends=collections.Counter((z['epoch'],z['opcode']) for z in metadata if z.get('type')=='protocol' and z.get('role')=='zone' and z.get('direction')=='send')
assert dict(zone_sends)=={(774,100):1,(774,105):1,(775,100):1,(775,105):1}
assert delays==r['delay_events'] and len(delays)==2
assert all(z['epoch']==774 and z['state']['remaining_ms']=={'4376':232} and z['state']['blocked_ms']==z['state']['capacity_remaining_ms']==0 for z in delays)
cap=[x for x in steps['quick_item_before_use']['world']['consumable_capabilities']['profiles'] if x['item']==4376];assert len(cap)==1 and all(cap[0][k]==v for k,v in f.mode_profile(f.DELAYED_MODE).items())
spec=importlib.util.spec_from_file_location('original_auth',SRC/'docs/evidence/t1033-subset-actual03/execution-script.py');auth=importlib.util.module_from_spec(spec);spec.loader.exec_module(auth)
a=steps['login_roster'];initial=auth.auth_boundary(runtime['offline_state'],a,[r['requests'][0]],[z for z in metadata if z['id']<=a['last_event_id']]);assert initial['context']==r['authentication_boundaries'][0]['context'] and initial['selection_id']==5 and not initial['cleanup_only']
s=steps['quick_item_recovered'];origin=dict(epoch=774,complete=True,roles=['login','manager','zone'])
rec=recovery.auth_progress(s,[z for z in metadata if steps['quick_item_before_resync']['last_event_id']<z['id']<=s['last_event_id']],{},start_epoch=775,start_retry=2,origin_close=origin,expected_map='057',expected_character='1707120702')
assert rec==r['root_boundaries'][0]['proof'] and rec['accepted'] and not rec['extra_used']
for s in (r['terminal_state'],offline):
 assert s['epoch']==776 and s['phase']=='offline' and s['world'] is None and s['pending'] is None and s['latest']==[] and not s['connected'] and not s['ready']
 assert s['transport']['last_close']==dict(epoch=775,complete=True,roles=['login','manager','zone']) and s['transport']['zone_connections']==0 and s['transport']['handoffs']==[]
assert r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
print('PASS original auth774, full close774 -> recovery775, unique logout776; actual232 rounded delay events/profile231')
# Capture tail completeness against the local RX journal within observed epochs/terminal clock.
with (ROOT/'var/transition-packets.ndjson').open() as fp:
 tail=[json.loads(line) for line in fp if line.strip()]
selected=[z for z in tail if z.get('epoch') in (774,775) and z.get('received_ms',float('inf'))<=r['terminal_state']['bridge_ms']]
assert selected==rows,('RX archive differs',len(selected),len(rows))
assert max(z['received_ms'] for z in rows)<=last['bridge_ms']
counts=collections.Counter((z['epoch'],z['data'][:2]) for z in rows)
duplicates=collections.Counter((z['epoch'],z['received_ms'],z['data']) for z in rows)
duplicate_rows=[dict(epoch=e,received_ms=t,data=v,count=n) for (e,t,v),n in duplicates.items() if n>1]
assert len(duplicates)==53 and len(duplicate_rows)==2 and all(z['data']=='460800' and z['count']==2 for z in duplicate_rows)
result=dict(authentication_zone_send_metadata={f'{e}:{op}':n for (e,op),n in zone_sends.items()},unique_rx_tuples=len(duplicates),duplicate_capture_rows=duplicate_rows,prior772_to_fresh774_complete_assets_and_120B_equal=True,status='verified_finite_delayed_F_purchase_use_recovery_close',original_status=r['status'],source_audit=read(OUT/'source-audit.json'),snapshot_checks=checks,packet_count=len(rows),packet_counts={f'{a}:{b}':n for (a,b),n in counts.items()},purchase=purchase,use=use,capability=cap[0],delay_events=delays,pet_raw_changes=pet_changes,within_run_inventory_timers_changed=False,initial_auth=initial,recovery_auth=rec,normal_close=offline['transport']['last_close'],lease_status=released['status'],tail=dict(archive_equals_local_rx_through_terminal=True,last_rx_ms=max(z['received_ms'] for z in rows),last_snapshot_ms=last['bridge_ms'],terminal_ms=r['terminal_state']['bridge_ms']),limits=['MP remained full15; not evidence of actual +20 recovery.','RX contains no outbound84/9D; exact requests and send counters prove unique sends.','No SQL/global save/general vitality persistence claim.','Pointer cancel and hard reload zeroPOST supported by guarded request list, counters and stored observations; no independent browser rerun.'])
result['source_audit'].pop('checks');(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(OUT/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
inputs=[p/'report.json',p/'packets.ndjson',ROOT/'var/t1103-runtime01.json',ROOT/'var/t1103-lease01-active.json',ROOT/'var/t1103-lease01.json',ROOT/'var/t1103-deployment01.json',ROOT/'var/t1103-offline-after01.json',prior_path]
(OUT/'input-sha256.json').write_text(json.dumps({str(x.relative_to(ROOT)):sha(x) for x in inputs},indent=2)+'\n')
print('PASS tail complete',len(rows),'RX; released; report saved')

import sys,json,hashlib,datetime as dt,collections
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from tree_handoff_flow import asset_observation,receipt_proof,historical_receipt
from entry import map_entry,pet_entry
from gameplay import inventory_entry
p=R/'var/t1045-actual01/report.json';v=json.loads(p.read_text());raw=[json.loads(q) for q in (p.parent/'packets.ndjson').read_text().splitlines()]
assert v['status']=='observed_handoff_public_recovery' and v['normal_close_verified'] and v['source_hashes_stable'] and not v['errors'] and not v['root_action_required']
steps=v['steps'];one=lambda label:next(q['state'] for q in steps if q['step']==label)
initial=one('handoff_fresh');previous=initial
for q in v['handoff_asset_observations']:
 assert asset_observation(initial,previous,q['state'])==q['classified'];previous=q['state']
chosen=[q for q in steps if q['step'] in ('handoff_fresh','gate_terminal_before_assertions','after_pre_resync_before_assertions','after_post_resync_before_assertions')]
proofs=[]
for q in chosen:
 s=q['state'];rows=[r for r in raw if r['epoch']==s['epoch'] and r['received_ms']<=s['bridge_ms']];pack=lambda op:[r for r in rows if r['data'].startswith(op)]
 assert len(pack('66'))==1 and len(pack('67'))==6 and len(pack('68'))==1
 m=pack('66')[0];entry=map_entry(bytes.fromhex(m['data']),m['received_ms']);assert entry['map']==s['world']['map']
 for k,val in entry['player'].items():assert s['world']['player'][k]==val,(s['epoch'],k)
 for r in pack('67'):
  pet=pet_entry(bytes.fromhex(r['data']));key=f"{pet['storage']}:{pet['slot']}"
  assert all(s['world']['pets'][key][k]==val for k,val in pet.items())
 assert inventory_entry(bytes.fromhex(pack('68')[0]['data']))==s['world']['inventory']
 proofs.append(dict(epoch=s['epoch'],map=entry['map'],owner66=True,pets67=6,inventory68=True))
assert len(proofs)==5
request=[q for q in v['requests'] if q['path']=='/api/quests/tree-handoff'];assert len(request)==1 and request[0]['http_status']==200
assert receipt_proof(one('final_frozen_preview'),one('handoff_terminal_before_assertions'),request[0]['body'],v['handoff_reply_raw'])==v['handoff_receipt']
historical_receipt(v['handoff_receipt'],one('after_post_resync_before_assertions'))
assert v['handoff_refresh_zero_POST'] and v['handoff_moves']==50
# UTC/bridge relationship is constrained by actual local HTTP snapshot query windows.
windows=[q for q in v['snapshot_utc'] if not q['supplied_state']]
def sec(t):return dt.datetime.fromisoformat(t).timestamp()
lower=max(sec(q['started_utc'])-q['bridge_ms']/1000 for q in windows)
upper=min(sec(q['ended_utc'])-q['bridge_ms']/1000 for q in windows)
assert lower<=upper and upper-lower<1,(lower,upper)
metadata=[]
f=R/'var/standalone-events.ndjson'
with f.open('rb') as stream:
 stream.seek(v['authentication_journal_offset'])
 for line in stream:
  q=json.loads(line)
  if q.get('type')=='protocol' and q.get('epoch')==request[0]['body']['epoch'] and q.get('role')=='zone' and q.get('direction')=='send' and q.get('opcode')==166:
   metadata.append({k:q[k] for k in ('id','type','epoch','bridge_ms','direction','role','opcode','bytes')})
assert len(metadata)==1
packets=[q for q in v['handoff_reply_raw'] if q['data'].startswith('a7')];assert len(packets)==1
w=metadata[0]['bridge_ms']/1000;r=packets[0]['received_ms']/1000;assert w<r
window=next(q for q in v['http_dispatch_windows'] if q['path']=='/api/quests/tree-handoff')
assert sec(window['started_utc'])<=w+lower and w+upper<=sec(v['snapshot_utc'][next(i for i,q in enumerate(v['snapshot_utc']) if q['label']=='handoff_terminal_before_assertions')]['ended_utc'])
fmt=lambda t:dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat()
time_source=dict(method='Intersection of actual unsupplied snapshot UTC query windows minus same-snapshot bridge monotonic time; bounded UTC estimates, not an ACK',snapshot_windows=windows,utc_minus_bridge_seconds_interval=[lower,upper],maximum_uncertainty_seconds=upper-lower,write_protocol_event=metadata[0],raw_reply=packets[0],write_utc_interval=[fmt(w+lower),fmt(w+upper)],result_utc_interval=[fmt(r+lower),fmt(r+upper)],write_observed_utc=fmt(w+(lower+upper)/2),result_observed_utc=fmt(r+(lower+upper)/2),execution_report_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bridge_source_sha256=hashlib.sha256((R/'gateway/bridge.py').read_bytes()).hexdigest())
(p.parent/'time-source.json').write_text(json.dumps(time_source,ensure_ascii=False,indent=2)+'\n')
a=dict(status='root_audit_passed',original_report_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((p.parent/'packets.ndjson').read_bytes()).hexdigest(),entry_proofs=proofs,asset_observations_recomputed=len(v['handoff_asset_observations']),requests=dict(collections.Counter(q['path'] for q in v['requests'])),receipt=v['handoff_receipt'],normal_close=v['terminal_state']['transport'],offline_epoch=v['terminal_state']['epoch'],original_text_refresh_and_history_visually_checked=True,hidden_write_verified=False,persistence_verified=False)
(p.parent/'root-audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(status=a['status'],entry_proofs=len(proofs),full_raw_pets=30,asset_observations=a['asset_observations_recomputed'],utc_mapping_width_seconds=upper-lower)))

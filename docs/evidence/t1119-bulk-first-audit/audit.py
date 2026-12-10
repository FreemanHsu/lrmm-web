import sys,json,hashlib,datetime as dt,collections,copy
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1119-bulk-first-audit')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_revive_all_flow as f
from pet_summon_session import strict_equal
from entry import pet_entry
from skills import skill_list,skill_points
r=json.loads((ROOT/'var/t1114-actual01/report.json').read_text());runtime=json.loads((ROOT/'var/t1114-runtime01.json').read_text());lease=json.loads((ROOT/'var/t1114-lease01-active.json').read_text())
raw=(ROOT/'var/t1114-actual01/packets.ndjson').read_bytes();rows=[json.loads(l)for l in raw.splitlines()]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert sha(ROOT/'var/t1114-runtime01.json')==r['root_runtime_sha256']==lease['runtime_sha256']
assert sha(ROOT/'var/t1114-lease01-active.json')==r['root_lease_sha256']
assert r['source_commit']==runtime['execution_source_commit']==lease['source_commit']=='09e566751def98117d0e1690c81e0b32807e06af'
assert runtime['source_commit']=='90abddd8249d2f2eb57bc1cc2134661f5d466ea4'
assert r['source_sha256']==runtime['driver_source_sha256']
source_check={p:sha(ROOT/p)==h for p,h in r['source_sha256'].items()}
loaded_check={p:sha(ROOT/p)==h for p,h in runtime['source_sha256'].items()}
assert r['status']=='failed' and r['failure']['message']=='One actual current9C required'
assert r['requests']==[dict(path=q['path'],body=q['body'],http_status=200)for q in r['requests']]
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/move']*3+[f.OPEN,'/api/logout']
assert r['requests'][1]['body']==dict(epoch=779,selection_id=3,slot=2,name='1707120702')
assert [q['body']['actors'][0]['target']for q in r['requests']if q['path']=='/api/move']==[[100,109],[104,106],[105,106]]
worlds=[q for q in r['steps'] if q['state'].get('world') is not None];fresh=worlds[0]['state'];last=worlds[-1]['state'];terminal=r['terminal_state']
assert fresh['epoch']==last['epoch']==779 and fresh['retry']==last['retry']==1
assert all(q['state']['world']['player']['gold']==8004626 for q in worlds)
assert all(q['state']['world']['player']['stats']==[0,17,5,15,5,3,3,1,5,0,73,15,73,15] for q in worlds)
assert terminal['packet_counts']==last['packet_counts']
assert {k:v for k,v in terminal['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:114':3,'zone:send:155':1}
assert not any(bytes.fromhex(q['data'])[0] in (0xbe,0xa4,0x85,0xbc,0xbd,0xb6,0xb8,0x6e) for q in rows)
assert all(q['state']['pet_revive_all_operation'] is None and q['state']['pet_revive_operation'] is None and q['state']['pet_revive_scroll_operation'] is None for q in worlds)
entry=f.entry_proof(rows,fresh);previous=fresh;asset_evidence=[]
for q in worlds:
 s=q['state'];assert s['epoch']==fresh['epoch'] and s['entry_generation']==fresh['entry_generation'] and s['transport']==fresh['transport']
 evidence=f.asset_observation(fresh,previous,s);asset_evidence.append({'step':q['step'],'evidence':evidence});previous=s
 assert s['world']['pets']==fresh['world']['pets']
# Reparse every actual entry67; full immutable origins remain exact throughout.
petrows=[q for q in rows if q['data'].startswith('67')]
assert len(petrows)==6
pet_evidence=[]
for q in petrows:
 p=pet_entry(bytes.fromhex(q['data']));key=f"{p['storage']}:{p['slot']}";view=last['world']['pets'][key]
 assert p['record_hex']==view['record_hex'] and p['raw_hash']==view['raw_hash']
 assert all(strict_equal(v,view[k])for k,v in p.items())
 pet_evidence.append({k:view[k]for k in ('slot','resource','level','variant','raw_hash','generation','stats')})
service=[q for q in rows if q['data'].startswith('9c')]
assert len(service)==2 and service[0]==service[1] and service[0]['data']=='9c060064'
assert last['packet_counts']['zone:receive:156']==1
assert last['pet_revive_service']['service']==dict(service='pet_revive',npc=6,mode=0,tax_ratio_raw=100,resource=28,request_id=r['requests'][-2]['body']['request_id'],revision=1)
assert r['normal_close_verified'] is True and r['ended_offline'] is True and r['root_action_required'] is False and not r['errors']
assert terminal['phase']=='offline' and terminal['epoch']==780 and terminal['retry']==1 and terminal['world'] is None and terminal['latest']==[] and terminal['pending'] is None and not terminal['ready'] and not terminal['connected']
assert terminal['transport']['last_close']==dict(epoch=779,complete=True,roles=['login','manager','zone']) and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]
# Bounded metadata only, no credential-bearing protocol payloads exported.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];assert 0<=journal.stat().st_size-offset<=16*1024*1024
metadata=[]
with journal.open('rb')as fh:
 fh.seek(offset)
 for line in fh:
  q=json.loads(line)
  if q['id']>terminal['last_event_id']:break
  if q['type'] in ('protocol','phase','login_status','transport_closed','transport_close'):
   metadata.append({k:v for k,v in q.items()if k in ('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes','complete','roles')})
zone_protocol=[q for q in metadata if q['type']=='protocol' and q.get('role')=='zone']
assert collections.Counter(q['opcode']for q in zone_protocol if q['direction']=='send')=={100:1,105:1}
assert not [q for q in zone_protocol if q['direction']=='receive' and q['opcode']==156]  # source intentionally journals selected protocol events only
assert all(q['opcode'] not in (199,159,195) for q in zone_protocol if q['direction']=='send')
auth=r['authentication_boundaries'][0];assert auth['manager_rejections']==1 and auth['context']==dict(epoch=779,retry=1,last_close=dict(epoch=778,complete=True,roles=['login','manager']))
assert all(e in metadata or e['type']=='character_selection'for e in auth['events'])
start,end=map(dt.datetime.fromisoformat,(r['observed_start_utc'],r['observed_end_utc']));issued,expires=map(dt.datetime.fromisoformat,(lease['issued_at_utc'],lease['expires_at_utc']))
assert issued<=start<end<expires and (expires-issued).total_seconds()==600
out=dict(status='audited_failed_before_payment',failure=r['failure'],source_commit=r['source_commit'],loaded_commit=runtime['source_commit'],source_count=len(source_check),source_current_mismatches=[p for p,v in source_check.items()if not v],loaded_source_count=len(loaded_check),loaded_current_mismatches=[p for p,v in loaded_check.items()if not v],raw_rows=len(rows),raw_opcode_counts=dict(collections.Counter(q['data'][:2]for q in rows)),duplicate9c=service,protocol_9c=[q for q in zone_protocol if q.get('opcode')==156],zone_send_protocol=[q for q in zone_protocol if q['direction']=='send'],protocol_metadata_scope='only selected opcodes; full zone counts come from final packet_counts, outbound game bytes not captured',requests=r['requests'],fresh_epoch=fresh['epoch'],final_epoch=terminal['epoch'],gold=last['world']['player']['gold'],pets=pet_evidence,asset_steps=asset_evidence,entry_proof=entry,normal_close=terminal['transport']['last_close'],duration_seconds=(end-start).total_seconds(),lease_seconds=600,metadata=metadata)
(OUT/'evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ('status','source_count','source_current_mismatches','loaded_source_count','loaded_current_mismatches','raw_rows','gold','normal_close','duration_seconds')},ensure_ascii=False,indent=2))

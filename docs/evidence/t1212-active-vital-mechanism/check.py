"""T1212 fixed evidence + finite original-code windows; no client/server execution."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import gzip,hashlib,json,struct
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import CLIENT,SERVER,HASHES,virtual_read
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={}
def load(path):
 p=ROOT/path;b=p.read_bytes();pins[path]=sha(b)
 return gzip.decompress(b) if p.suffix=='.gz' else b
results=[];tails={}
for name in ('t1068-preparation01','t1068-preparation02','t1068-preparation03','t1007-cleanse-actual01'):
 prefix='docs/evidence/'+name+'/';r=json.loads(load(prefix+'report.json.gz'))
 rp=prefix+('packets.ndjson.gz' if (ROOT/(prefix+'packets.ndjson.gz')).exists() else 'packets.ndjson')
 raw=load(rp);assert sha(raw)==r['raw_sha256'];rows=[json.loads(x) for x in raw.splitlines()]
 assert r['ended_offline'] is True and r['normal_close_verified'] is True
 events=[];current={};first={};bcs={1:[],2:[]};bd={1:[],2:[]}
 for n,q in enumerate(rows,1):
  b=bytes.fromhex(q['data']);event=None
  if len(b)==31 and b[0]==0xbc and b[1] in (1,2):
   slot=b[1];stats=list(struct.unpack_from('<14H',b,2));bcs[slot].append(dict(line=n,stats=stats));current[slot]=list(stats);event=dict(kind='BC',slot=slot,stats=stats)
  elif len(b)==121 and b[0]==0x67 and b[1]==0 and b[2] in (1,2):
   slot=b[2];stats=list(struct.unpack_from('<14H',b,63));resource=int.from_bytes(b[3:5],'little');assert resource=={1:2035,2:2034}[slot]
   first.setdefault(slot,dict(line=n,stats=stats,resource=resource));current[slot]=list(stats);event=dict(kind='67',slot=slot,stats=stats,resource=resource)
  elif len(b)==5 and b[0]==0xbd and b[1] in (1,2):
   slot=b[1];index=b[2];assert index<14;value=int.from_bytes(b[3:5],'little')
   if slot in current:current[slot][index]=value
   if index==11:bd[slot].append(dict(line=n,mp=value))
   event=dict(kind='BD',slot=slot,index=index,value=value)
  if event:events.append(dict(line=n,epoch=q['epoch'],received_ms=q['received_ms'],raw=q['data'],**event))
 for slot in (1,2):
  # Prior to any business/recall: eleven basic caps then final synergy cap.
  leading=[q for q in bcs[slot] if q['line']<first[slot]['line']]
  assert len(leading)==12 and all(q['stats'][11]==712 and q['stats'][13]==712 for q in leading[:11])
  assert leading[-1]['stats'][11:14:2]==[712,1083] and first[slot]['stats'][11:14:2]==[712,1083]
  assert bd[slot][0]['mp']==731
 # Reconstruct each actual fresh fully, before any recall modifies address.
 fresh=next(q['state'] for q in r['steps'] if q['step'] in ('recall_preparation_fresh','fresh_cleanse_entry'))
 for slot in (1,2):
  latest=None
  for e in events:
   if e['slot']!=slot or e['received_ms']>fresh['bridge_ms']:continue
   if e['kind'] in ('BC','67'):latest=list(e['stats'])
   elif latest is not None:latest[e['index']]=e['value']
  assert latest==fresh['world']['pets'][f'0:{slot}']['stats']
 summary=dict(name=name,raw_sha256=sha(raw),rows=len(rows),requests=[q['path'] for q in r['requests']],initial_epoch=fresh['epoch'],terminal_epoch=r['terminal_state']['epoch'],last_close=r['terminal_state']['transport']['last_close'],first67=first,leading_bc_count=12,mp_BD=bd,events=events)
 results.append(summary);tails[name]={slot:bd[slot][-1]['mp'] for slot in (1,2)}
assert tails['t1068-preparation01']=={1:750,2:750}
assert tails['t1068-preparation02']=={1:731,2:731}
assert results[1]['requests']==['/api/login','/api/characters/select','/api/logout']
pre=json.loads(load('docs/evidence/t1007-root/active-pet-prelogin/selected-save.json'))
assert pre['complete'] is pre['console_logged_out'] is pre['source_hashes_stable'] is True
assert pre['expected_epoch']==646 and [q['mp'] for q in pre['selected'] if q['slot'] in (1,2)]==[731,731]
# Reauthenticate only two original binaries and already-selected windows.
server,client=SERVER.read_bytes(),CLIENT.read_bytes();assert sha(server)==HASHES['server'] and sha(client)==HASHES['client']
windows=[]
for file,labels in [
 ('docs/evidence/t870-hp-recovery-source/replay.json',{'state 1 calls unregister before snapshot','active pet HP MP copy','queue snapshots then enqueues','separate hero and hench SQL calls'}),
 ('docs/evidence/t874-pet-load-cap/replay.json',{'loaded HP MP assignment','end load before init packets','equipment loop before pet membership and final refresh','BC clamps current HP MP and sends','67 copies same stats'})]:
 archive=json.loads(load(file))
 for row in archive['anchors']:
  if row['label'] not in labels:continue
  b=bytes.fromhex(row['hex']);assert sha(b)==row['sha256'];assert virtual_read(server,int(row['va'],16),len(b))==b
  windows.append(row)
assert len(windows)==9
client_anchors=[(0x41d45b,'8dbd60010000b9070000008d'),(0x4031ab,'6a1c8d8e6001000051eb553c'),(0x40320b,'8bcfe84ee504008bcfe8a7e4')]
for addr,h in client_anchors:assert virtual_read(client,addr,len(bytes.fromhex(h))).hex()==h
# These constants only demonstrate the already verified conditional instruction;
# they are not a traced runtime input or server fix.
assert min(750,712)==712 and min(731,712)==712
out=dict(status='bounded_original_evidence_verified',recent_two=['t1068-preparation02','t1068-preparation03'],sessions=results,prelogin_SQL=dict(epoch=646,observed_at_utc=pre['observed_at_utc'],selected=pre['selected'],same_runtime_load_input_proven=False),native_original_sha256=dict(client=sha(client),server=sha(server)),server_windows=windows,client_receive_anchors=[dict(va=hex(a),hex=h) for a,h in client_anchors],input_sha256=pins,not_a_runtime_trace=True,missing_normal_windows_logout_send_path=True,vital_rollback_resolved=False)
(ROOT/'var/t1212/check-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=out['status'],sessions=4,recent_complete_entries=2,native_server_windows=9,client_receive_anchors=3)))

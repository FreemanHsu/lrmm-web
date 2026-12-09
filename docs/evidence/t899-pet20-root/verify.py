"""Offline root audit of exactly one real pet20 random failure and recovery."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from entry import pet_entry
from pet_control import parse_pet_control
from skill_cast import skill_alarm
from test_dye_item_live import assets

def sha(data):return hashlib.sha256(data).hexdigest()
def load(name):return json.loads((HERE/name).read_text())
def states(r):return {x['step']:x['state'] for x in r['steps']}
def sends(s):return {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:')}
def sources(r):
 for name,digest in r['source_sha256'].items():
  old=subprocess.run(['git','show',r['source_commit']+':'+name],cwd=ROOT,capture_output=True)
  assert sha(old.stdout if old.returncode==0 else (ROOT/name).read_bytes())==digest,name
 return len(r['source_sha256'])
def raw(name,r):
 data=(HERE/name/'packets.ndjson').read_bytes();assert sha(data)==r['raw_sha256']
 return [json.loads(line) for line in data.splitlines() if line.strip()]

a=load('actual01/report.json');r=load('actual02/report.json');s=states(r)
for report in (a,r):
 assert report['actual_game_server'] and not report['synthetic_events']
 assert report['ended_offline'] and report['normal_close_verified'] and not report['errors']
 assert report['terminal_state']['phase']=='offline' and report['terminal_state']['world'] is None
 assert report['terminal_state']['transport']['last_close']['complete']
counts=[sources(x) for x in (a,r)];ra=raw('actual01',a);rows=raw('actual02',r)
assert a['status']=='failed' and a['failure']['message']=='Fresh stationary actor required'
assert all(q['path'] in ('/api/login','/api/characters/select','/api/move','/api/logout') for q in a['requests'])
assert sum(q['path']=='/api/move' for q in a['requests'])==14
aa=states(a);expected=assets(aa['fresh_entry']['world']);last=assets(aa['failed_current']['world'])
# map is the only stable field changed by the first run's normal movement.
expected['map']=last['map'];assert expected==last
assert a['terminal_state']['epoch']==502

assert r['status']=='observed_failed_requires_root_review' and r['actual_outcome']=='failed'
assert len(r['requests'])==10 and r['cancel_zero_POST'] is True
casts=[q['body'] for q in r['requests'] if q['path']=='/api/skill/pet-target'];assert len(casts)==1
body=casts[0];op=r['cast_receipt'];before=s['before_cast'];after=s['cast_result']
assert body['expected']=={'skill':20,'level':2,'mp_cost':10}
assert op['request_id']==body['request_id'] and op['caster']==body['caster'] and op['target']==body['target']
assert op['epoch']==before['epoch']==after['epoch']==503
assert op['status']=='failed' and op['raw_result']==0 and op['result_observed'] and not op['mp_observed']
assert op['expected']=={'mp':50,'cost':10} and op['cooldown_until']-op['started_ms']==5000
wanted=sends(before);wanted['zone:send:152']=1;assert sends(after)==wanted
assert r['cast_send_delta']=={'zone:send:152':1}
received=[(n,x,bytes.fromhex(x['data'])) for n,x in enumerate(rows) if x['epoch']==503]
alarms=[skill_alarm(b) for n,x,b in received if b[0]==0x99]
assert alarms==[{'caster_kind':0,'target_kind':4,'target_id':1,'raw_result':0,'skill':20}]
assert not [b for n,x,b in received if b[0] in (0x7b,0x7c,0x9a)]
pet_mp=[]
for n,x,b in received:
 if b[0] in (0xbc,0xbd) and b[1]==0:
  p=parse_pet_control(b)
  if p['kind']=='active_stats':pet_mp.append(p['stats'][11])
  elif p['index']==11:pet_mp.append(p['value'])
assert pet_mp and set(pet_mp)=={50}
summons=[(n,parse_pet_control(b)) for n,x,b in received if b[0]==0x8f]
recalls=[(n,parse_pet_control(b)) for n,x,b in received if b[0]==0x8e]
assert len(summons)==len(recalls)==1
assert (summons[0][1]['pocket_slot'],summons[0][1]['active_slot'])==(6,0)
assert (recalls[0][1]['active_slot'],recalls[0][1]['pocket_slot'])==(0,1)
entries=[(n,pet_entry(b)) for n,x,b in received if b[0]==0x67]
assert any(n>recalls[0][0] and (p['storage'],p['slot'],p['resource'],p['level'])==(1,1,208,16) for n,p in entries)
expected=assets(s['fresh_entry']['world']);moved=expected['pets'].pop('1:6');moved['slot']=1;expected['pets']['1:1']=moved
for label in ('recall_result','recovered','relogged','final_assets'):
 w=s[label]['world'];assert assets(w)==expected,label
 assert w['map']=='003' and w['player']['cell']==[35,189]
 for key,p in s['fresh_entry']['world']['pets'].items():
  to='1:1' if key=='1:6' else key;raw_before=bytearray.fromhex(p['record_hex'])
  if key=='1:6':raw_before[1]=1
  assert bytes(raw_before).hex()==w['pets'][to]['record_hex'],(label,key)
for label in ('recovered','relogged'):
 assert sends(s[label])=={'zone:send:100':1,'zone:send:105':1}
 assert s[label]['pet_target_operation']['prior_session'] is True
assert r['terminal_state']['epoch']==507
save=load('selected-save-01.json')
assert all(save[k] is True for k in ('complete','console_logged_out','source_hashes_stable','report_stable'))
assert save['report_sha256']==sha((HERE/'actual02/report.json').read_bytes())
assert save['rows']==[[1,2,0,771112,1,6,0,1,208,16,0,0,131,50,0,0]]
result=dict(status='finite_pet20_random_failure_recall_recovery_selected_save_accepted',source_counts=counts,raw_counts=[len(ra),len(rows)],actual_casts=1,raw_result=0,pet_mp=[50,50],cooldown_ms=5000,pocket_move=[6,1],full_non_target_assets_and_six_records_match=True,cancel_zero_POST=True,recovery_epoch=504,relogin_epoch=506,offline_epoch=507,character='1707120702',map='003',cell=[35,189],gold=771112,original_failure_preserved=True,limits=['One actual random failure only; success/resistance/actual debit/unknown interruption remain unverified.','Selected SQL is not full database or permanent serial proof.','76 stationary fix is synthetic dispatcher-tested; no actual pet76 in this cast.','Normal movement can leave segment coordinates; conservative cast gate requires current entry or explicit sync.','Original visuals/Windows and other pet skill families remain pending.'])
(HERE/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))

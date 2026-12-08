"""Offline T759 root raw-byte/full-state/source audit and immutable archive."""
from copy import deepcopy
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];source=ROOT/'var/t759-learning-actual01';dest=ROOT/'docs/evidence/t759-learning-actual01'
sha=lambda b:hashlib.sha256(b).hexdigest()
r=json.loads((source/'report.json').read_text());assert r['status']=='passed' and r['actual_game_server'] and not r['synthetic_events'] and not r['errors']
assert r['source_commit']=='1b85086a660f0be2dd251ed0fa31f1883558c764' and r['source_hashes_stable'] and r['ended_offline'] and r['normal_close_verified']
assert r['terminal_state']['epoch']==380 and r['terminal_state']['transport']['last_close']['complete']
for name,h in r['source_sha256'].items():
 p=subprocess.run(['git','show',r['source_commit']+':'+name],cwd=ROOT,capture_output=True)
 raw=p.stdout if p.returncode==0 else (ROOT/name).read_bytes();assert sha(raw)==h,name
steps={s['step']:s['state'] for s in r['steps']};before=steps['fresh_entry'];assert before['epoch']==378
pet_fields=('storage','slot','resource','name','level','sex','variant','record91','experience','base_experience','next_experience','synergy','equipment_slots','equipment_items','equipment_durations','stats')
def assets(s):
 w=s['world'];player=deepcopy(w['player']);player['stats'][11]=None
 for key in ('cell','entity_id','budget'):player.pop(key,None)
 return {'map':w['map'],'player':player,'inventory':w['inventory'],'skills':sorted(w['skills'],key=lambda x:x['skill']),'sp':w['skill_points'],'quests':w['quests'],'pets':{k:{f:v[f] for f in pet_fields} for k,v in w['pets'].items()},'full44':w['initial_sections']['0x44'],'techniques':w['synthesis_techniques'],'techniques_complete':w['synthesis_techniques_complete']}
base=assets(before);assert base['player']['name']=='1707120702' and base['player']['gold']==2810212 and base['sp']==3
for label,learned in [('learning_result_4',[4]),('learning_result_8',[4,8]),('recovered',[4,8])]:
 want=deepcopy(base);want['player']['gold']-=sum({4:30000,8:6000}[s] for s in learned)
 want['skills']+= [dict(skill=s,level=0,allocated_sp=0) for s in learned]
 assert assets(steps[label])==want,label
 assert all(steps[label]['world'][k] is True for k in ('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete'))
assert steps['recovered']['epoch']==379 and r['actual_moves']==0
writes=[x for x in r['requests'] if x['path']=='/api/skills/learn'];assert [x['body']['skill'] for x in writes]==[4,8] and len({x['body']['request_id'] for x in writes})==2
assert len(r['requests'])==18 and all(x['http_status']==200 for x in r['requests'])
for path in ('/api/skills/allocate','/api/skill/fireball','/api/skill/monster-stun','/api/inventory/use-pet-stat'):assert not any(x['path']==path for x in r['requests'])
assert [x['path'] for x in r['requests'][-2:]]==['/api/resync','/api/logout']
counts=steps['before_recovery']['packet_counts'];pre=before['packet_counts']
zone=lambda c:{k:v for k,v in c.items() if k.startswith('zone:send:') and k!='zone:send:None' and v}
expected=zone(pre);expected['zone:send:166']=expected.get('zone:send:166',0)+12;assert zone(counts)==expected
assert zone(steps['recovered']['packet_counts'])=={'zone:send:100':1,'zone:send:105':1}
raw=(source/'packets.ndjson').read_bytes();assert sha(raw)==r['raw_sha256'];rows=[json.loads(line) for line in raw.splitlines()];packets=[bytes.fromhex(q['data'])for q in rows if q['epoch']==378]
assert len(rows)==75
assert [(b[1],b[2],int.from_bytes(b[3:5],'little'))for b in packets if b[0]==0x49]==[(4,0,0),(8,0,0)]
assert [int.from_bytes(b[1:5],'little')for b in packets if b[0]==0xbe]==[2780212,2774212]
assert all(b==b'\x46\x03\x00' for b in packets if b[0]==0x46) and sum(b[0]==0xa7 for b in packets)==12
assert all(bytes.fromhex(q['data'])[0] not in (0x49,0xbe) for q in rows if q['epoch']==379)
assert not dest.exists();dest.mkdir()
files=['report.json','packets.ndjson',*r['screenshots']];hashes={}
for name in files:
 assert Path(name).name==name
 data=(source/name).read_bytes();(dest/name).write_bytes(data);assert (dest/name).read_bytes()==data;hashes[name]=sha(data)
out={'status':'accepted_finite_learning_and_completed_recovery','source_commit':r['source_commit'],'sources_verified':len(r['source_sha256']),'raw_rows':75,'raw_learning_rows':[[4,0,0],[8,0,0]],'gold_sequence':[2810212,2780212,2774212],'skill_points':3,'non_target_inventory_equipment_pets_quests_full44_unchanged':True,'normal_offline_epoch':380,'recovery_entry':379,'recovery_no_business_replay':True,'requests':18,'all_http_200':True,'artifact_sha256':hashes,'limits':['No upgrade or target cast.','No rejection/partial cut or original Windows parity.','Selected SQL save is a separate report.']}
(ROOT/'docs/evidence/t759-root-verification-01.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:out[k] for k in ('status','sources_verified','raw_rows','gold_sequence','normal_offline_epoch')},ensure_ascii=False))

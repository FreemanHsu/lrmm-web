"""Read-only audit of actual preparation; zero skill casts. Preserve failed report."""
import hashlib,json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_target_live as d
here=Path(__file__).parent;r=json.loads((here/'report.json').read_text());data=(here/'packets.ndjson').read_bytes();rows=[json.loads(l)for l in data.splitlines()]
assert hashlib.sha256(data).hexdigest()==r['raw_sha256']
assert r['status']=='failed' and r['actual_outcome']=='not_attempted' and r['pet19_preparation_complete']
assert r['ended_offline'] and r['normal_close_verified'] and not r['errors'] and not r.get('cleanup_error')
assert r['terminal_state']['epoch']==533 and r['terminal_state']['world']is None
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/pets/summon','/api/move','/api/resync','/api/logout']
assert all(q['http_status']==200 for q in r['requests'])
tracked=cached=0
for path,want in r['source_sha256'].items():
 p=subprocess.run(['git','show',r['source_commit']+':'+path],cwd=ROOT,capture_output=True)
 if p.returncode==0:actual=p.stdout;tracked+=1
 else:actual=(ROOT/path).read_bytes();cached+=1
 assert hashlib.sha256(actual).hexdigest()==want,path
s={v['step']:v['state']for v in r['steps']}
for name in ('recall','summon'):
 before=s['preparation_before_'+name];after=s['preparation_'+name+'_result']
 prior=[v for v in rows if v['received_ms']<=before['bridge_ms']]
 life=d.preparation_lifecycle(before,prior)
 req=next(q['body']for q in r['requests']if q['path']=='/api/pets/'+name);body={k:v for k,v in req.items()if k!='request_id'}
 proof=d.preparation_proof(before,after,body,req['request_id'],life,r['preparation_proofs'][name]['raw'],summon=name=='summon')
 assert proof==r['preparation_proofs'][name]
 assert all(row in rows for row in proof['raw'])
 for key in ('preparation_'+('summoned'if name=='summon'else'recalled'),):assert not r['active_asset_observations'][key]['protected_differences']
obs=r['active_asset_observations']['precast_selection'];assert len(obs['protected_differences'])==1
v=obs['protected_differences'][0];assert v['path']=='/pet_origin_identity/1:5'
a=bytes.fromhex(v['before']);b=bytes.fromhex(v['after'])
assert a[:96]==b[:96] and a[100:]==b[100:] and a[92:96]==b'\0'*4 and b[96:100]==b'\0'*4
assert [(q['actor'],q['slot'],q['item'],q['before'],q['after'])for q in obs['pet_equipment_timers']]==[('0:0',i,3709,35823,35820)for i in range(3)]
assert d.writes(s['stationary_hunting_entry'])=={'zone:send:100':1,'zone:send:105':1}
assert {k:p['resource']for k,p in s['failed_current']['world']['pets'].items()}==d.PET19_ROSTER
assert not any(bytes.fromhex(q['data'])[0] in (0x99,0x7b,0x7c)for q in rows)
print(json.dumps(dict(preparation_verified=True,casts=0,tracked_sources=tracked,cached_sources=cached,raw_count=len(rows),clock_only_offsets=[96,97,98,99],offline=533)))

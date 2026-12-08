"""Read-only finite C0/B0/66 and saved-entry evidence review; no live access."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,message):
 if not ok:raise ValueError(message)
def assets(w):
 p=w['player'];out={k:deepcopy(w[k]) for k in ('inventory','skill_points','quests','synthesis_techniques')}
 out['skills']=sorted(deepcopy(w['skills']),key=lambda r:r['skill'])
 out['player']={k:p[k] for k in ('name','type','level','gold','free_points','color','appearance','nickname','experience','base_experience','next_experience')}
 out['stats']=[v for i,v in enumerate(p['stats'])if i not in (10,11)]
 fields=('storage','slot','resource','name','level','sex','variant','record91','experience','base_experience','next_experience','synergy','equipment_slots','equipment_items','equipment_durations','stats')
 out['pets']={k:{f:deepcopy(v[f])for f in fields}for k,v in w['pets'].items()};out['section44']=deepcopy(w['initial_sections']['0x44']);return out

def review(folder):
 r=json.loads((folder/'report.json').read_text());raw=(folder/'packets.ndjson').read_bytes()
 require(r['status']=='passed' and r['ended_offline'] and r['normal_close_verified'] and not r['errors'] and not r.get('cleanup_error'),'Unsuccessful or unclosed run')
 require(hashlib.sha256(raw).hexdigest()==r['raw_sha256'] and r['source_hashes_stable'],'Raw/source proof differs')
 snapshots={q['step']:q['state']for q in r['steps']};before,death,revived,moved,saved=[snapshots[k]for k in ('fresh_entry','actual_death','revived','post_revival_move','relogin_entry')]
 require(before['epoch']==death['epoch']<revived['epoch']==moved['epoch']<saved['epoch']<r['terminal_state']['epoch'],'Wrong epoch lineage')
 for s in (death,revived,moved,saved):require(assets(s['world'])==assets(before['world']),'Protected decoded assets differ')
 require(before['world']['player']['level']==15 and death['world']['player']['status']==1 and death['world']['player']['hp']==death['world']['player']['stats'][10]==death['world']['player']['stats'][11]==0,'Missing own actual death')
 posts=r['requests'];revive_posts=[q for q in posts if q['path']=='/api/player/revive'];require(len(revive_posts)==1 and all(q['http_status']==200 for q in posts),'Unexpected duplicate or failed HTTP')
 require({q['path'] for q in posts}<= {'/api/login','/api/characters/select','/api/move','/api/attack','/api/stop','/api/player/revive','/api/logout'},'Unexpected business operation')
 op=revived['hero_revival']['operation'];require(op==r['revival_receipt'] and op['request_id']==revive_posts[0]['body']['request_id'] and op['epoch']==death['epoch'] and op['status']=='confirmed' and not op.get('prior_session'),'Receipt mismatch')
 require(revived['packet_counts'].get('zone:send:192',0)==death['packet_counts'].get('zone:send:192',0)+1 and saved['packet_counts'].get('zone:send:192',0)==0,'C0 replay or missing write')
 for s in (revived,saved):
  p=s['world']['player'];require(p['hp']==p['stats'][10]==p['stats'][12]>0 and p['stats'][11]==p['stats'][13],'Incomplete living entry')
 require(saved['world']['map']==r['expected_saved_location']['map'] and saved['world']['player']['cell']==r['expected_saved_location']['cell'],'Saved position differs')
 rows=[json.loads(line)for line in raw.splitlines()];packets=[(q,bytes.fromhex(q.get('data','')))for q in rows];identity=(3<<13)|death['world']['player']['entity_id']
 death_index=next(i for i,(q,b)in enumerate(packets)if q['epoch']==death['epoch'] and len(b)==11 and b[0]==0x6e and int.from_bytes(b[1:3],'little')==identity and b[3]==1)
 leave_index=next(i for i,(q,b)in enumerate(packets)if i>death_index and q['epoch']==death['epoch'] and b==b'\xb0')
 entry_indices=[]
 for s in (revived,saved):
  i,q,b=next((i,q,b)for i,(q,b)in enumerate(packets)if i>leave_index and q['epoch']==s['epoch'] and b[:1]==b'\x66')
  rec=b[7:113];p=s['world']['player'];require(len(rec)==106 and f'{int.from_bytes(rec[14:16],"little"):03d}'==s['world']['map'] and list(rec[16:18])==p['cell'],'Raw66 map/cell differs')
  require(int.from_bytes(rec[20:24],'little')==p['gold'] and str(int.from_bytes(rec[26:34],'little'))==p['experience'],'Raw66 GP/experience differs')
  require([int.from_bytes(rec[51+2*n:53+2*n],'little')for n in (10,11,12,13)]==[p['stats'][n]for n in (10,11,12,13)],'Raw66 HPMP differs');entry_indices.append(i)
 verified=0
 for name,digest in r['source_sha256'].items():
  check=subprocess.run(['git','show',r['source_commit']+':'+name],cwd=ROOT,capture_output=True)
  data=check.stdout if check.returncode==0 else (ROOT/name).read_bytes()
  require(hashlib.sha256(data).hexdigest()==digest,'Frozen source differs: '+name);verified+=1
 return dict(scope='ordinary Lv15 C0 return and normal relogin, not all revival modes',passed=True,source_commit=r['source_commit'],source_hashes_verified=verified,report_sha256=sha(folder/'report.json'),raw_sha256=sha(folder/'packets.ndjson'),raw_rows=len(rows),http_count=len(posts),death_index=death_index,b0_index=leave_index,entry_indices=entry_indices,final_epoch=r['terminal_state']['epoch'],final_character=saved['world']['player']['name'],final_map=saved['world']['map'],final_cell=saved['world']['player']['cell'],gold=saved['world']['player']['gold'],experience=saved['world']['player']['experience'],protected_assets_equal=True,no_c0_replay=True,limits=['No injected pending failure, high-level death penalty, special map, original Windows comparison or SQL durability proof'])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args();print(json.dumps(review(a.folder.resolve()),ensure_ascii=False,indent=2))

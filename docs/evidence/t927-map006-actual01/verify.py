"""Read-only root audit of T927 ordinary-map observations. No live actions."""
import hashlib,json,subprocess,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_map113_live import assets
from test_pet_heal_live import writes
from entry import map_entry
here=Path(__file__).parent
r=json.loads((here/'report.json').read_text());raw=(here/'packets.ndjson').read_bytes()
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert r['status']=='observed_map006_roundtrip_requires_asset_review'
assert r['actual_game_server'] and not r['synthetic_events']
assert r['ended_offline'] and r['normal_close_verified'] and not r['errors'] and not r.get('failure') and not r.get('cleanup_error')
assert r['terminal_state']['phase']=='offline' and r['terminal_state']['epoch']==530 and r['terminal_state']['world'] is None
tracked=cached=0
for path,want in r['source_sha256'].items():
 p=subprocess.run(['git','show',r['source_commit']+':'+path],cwd=ROOT,capture_output=True)
 if p.returncode==0:data=p.stdout;tracked+=1
 else:data=(ROOT/path).read_bytes();cached+=1
 assert hashlib.sha256(data).hexdigest()==want,path
s={x['step']:x['state']for x in r['steps']}
a,b,c,e=[s[k]for k in ('fresh_assets','before_refresh','recovered_assets','final_assets')]
assert assets(a['world'])==assets(e['world'])
assert assets(b['world'])==assets(c['world'])
assert not r['asset_differences'] and not r['recovery_asset_differences']
assert len(a['world']['pets'])==6 and all(p['storage']==1 for p in a['world']['pets'].values())
assert len(a['world']['inventory']['pocket'])==18
assert a['world']['player']['stats'][10:14]==e['world']['player']['stats'][10:14]==[59,15,59,15]
assert e['world']['player']['cell']==[76,35]
f=s['after_refresh']; assert writes(b)==writes(f) and b['epoch']==f['epoch']==527 and b['transport']==f['transport']
assert writes(c)=={'zone:send:100':1,'zone:send:105':1} and c['epoch']==528 and c['transport']['last_close']['complete']
assert r['refresh_zero_POST'] and r['recovery_no_replay']
counts=Counter(x['path']for x in r['requests'])
assert counts=={'/api/login':1,'/api/characters/select':1,'/api/move':30,'/api/resync':1,'/api/logout':1}
assert all(x['http_status']==200 for x in r['requests'])
rows=[json.loads(l)for l in raw.splitlines()];opcodes=Counter(x['data'][:2]for x in rows)
assert opcodes['75']==30 and opcodes['b0']==2 and opcodes['66']==4
assert not set(opcodes)&{'7b','7c','85','8e','8f','99','bd'}
entries=[(x['epoch'],map_entry(bytes.fromhex(x['data']),x['received_ms']))for x in rows if x['data'].startswith('66')]
assert [(epoch,v['map'],v['player']['cell'])for epoch,v in entries]==[(526,'003',[35,189]),(527,'006',[61,219]),(528,'006',[61,213]),(529,'003',[76,35])]
for m in r['moves']:
 assert m['proof'] and all(p in rows for p in m['proof'])
for t in r['transitions']:
 assert all(p in rows for p in t['proof'])
assert [(t['before_epoch'],t['after_epoch'],t['gate'])for t in r['transitions']]==[(526,527,102),(528,529,103)]
print(json.dumps(dict(verified=True,tracked_sources=tracked,cached_sources=cached,raw_count=len(rows),moves=30,asset_differences=[],recovery_asset_differences=[],offline_epoch=530),ensure_ascii=False))

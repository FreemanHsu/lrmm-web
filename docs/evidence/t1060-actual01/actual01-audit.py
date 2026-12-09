import sys,json,hashlib,collections,copy
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from entry import map_entry,entity_entry
from gameplay import inventory_entry,attack_event
from quest_state import parse_quest_snapshot
from player_growth import player_growth_notice
from test_map113_live import assets
from test_fireball_live import differences
p=ROOT/'var/t1060-actual01';r=json.loads((p/'report.json').read_bytes());raw=(p/'packets.ndjson').read_bytes();rows=[json.loads(x) for x in raw.splitlines()]
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
first=next(x['state'] for x in r['steps'] if x['step']=='npc300_fresh');last=r['steps'][-1]['state'];term=r['terminal_state']
entries=[]; groups=collections.defaultdict(list)
for i,row in enumerate(rows):
 b=bytes.fromhex(row['data']);groups[row['epoch']].append((i,row,b))
 if b[0]==0x66:
  w=map_entry(b,row['received_ms']);entries.append(dict(line=i+1,epoch=row['epoch'],map=w['map'],player=w['player']))
images=[]
for e in entries:
 g=groups[e['epoch']]; ps=[b[1:].hex() for _,_,b in g if b[0]==0x67];iv=[inventory_entry(b)for _,_,b in g if b[0]==0x68];qs=[parse_quest_snapshot(b)for _,_,b in g if b[0]==0x43]
 assert len(ps)==6 and len(iv)==len(qs)==1
 assert sorted(ps)==sorted(p['record_hex'] for p in first['world']['pets'].values())
 assert iv[0]==first['world']['inventory']==last['world']['inventory']
 assert qs[0]==first['world']['quests']==last['world']['quests']
 images.append(dict(epoch=e['epoch'],map=e['map'],gold=e['player']['gold'],experience=e['player']['experience'],free_points=e['player']['free_points'],hp_mp=e['player']['stats'][10:12],pets67_exact=True,inventory68_exact=True,quests43=qs[0]))
assert sorted(p['record_hex']for p in last['world']['pets'].values())==sorted(p['record_hex']for p in first['world']['pets'].values())
combat=[];growth=[];npc300=[]
for i,row in enumerate(rows):
 b=bytes.fromhex(row['data'])
 if b[0]in(0x7b,0x7c):combat.append(dict(line=i+1,epoch=row['epoch'],received_ms=row['received_ms'],raw=b.hex(),decoded=attack_event(b,22)))
 if b[0]in(0xb6,0xb8):growth.append(dict(line=i+1,received_ms=row['received_ms'],raw=b.hex(),decoded=player_growth_notice(b)))
 if b[0]in(0x6a,0x6b,0x6c):
  n=entity_entry(b)
  if n['kind']==5 and n['resource']==300:npc300.append(dict(line=i+1,epoch=row['epoch'],entity=n))
# Exact protected projection differences, including raw pet-derived fields.
diff=differences(assets(first['world']),assets(last['world']))
nonempty=[];unresolved=[]
for label,s in [('last_online',last),('terminal',term)]:
 def visit(v,path):
  if isinstance(v,dict):
   if v.get('status') in ('pending','unconfirmed','conflict','unexpected_reply'):unresolved.append(dict(snapshot=label,path=path,status=v['status'],prior_session=v.get('prior_session')))
   for k,x in v.items():
    if (k.endswith('_operation') or k=='operation') and x is not None:nonempty.append(dict(snapshot=label,path=path+'.'+k,value=x))
    if k not in ('characters','capabilities'):visit(x,path+'.'+k)
  elif isinstance(v,list):
   for i,x in enumerate(v):visit(x,path+f'[{i}]')
 visit(s,'state')
source_bad=[]
for name,h in r['source_sha256'].items():
 q=ROOT/name
 if not q.is_file() or hashlib.sha256(q.read_bytes()).hexdigest()!=h:source_bad.append(name)
assert not source_bad
assert hashlib.sha256((ROOT/'var/t1060_root_runner.py').read_bytes()).hexdigest()==r['root_script_sha256']
assert term['epoch']==last['epoch']+1==741 and term['retry']==last['retry']==0
assert term['world']is None and term['latest']==[] and not term['ready'] and not term['connected'] and term['pending']is None
assert term['transport']==dict(last_close=dict(epoch=736,complete=True,roles=['login','manager','zone','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
requests=collections.Counter(q['path']for q in r['requests'])
assert requests['/api/move']==66 and requests['/api/logout']==1 and not requests['/api/quests/npc300-guidance']
assert not any(q['body'].get('expected_resource')==300 for q in r['requests'])
result=dict(status=r['status'],report_sha256=hashlib.sha256((p/'report.json').read_bytes()).hexdigest(),raw_sha256=r['raw_sha256'],packet_rows=len(rows),entries=images,
 combat=combat,growth=growth,protected_differences=diff,requests=requests,unresolved_statuses=unresolved,nonempty_operation_views=nonempty,
 npc300_visible_packets=npc300,source_files_verified=len(r['source_sha256']),source_bad=source_bad,root_script_sha256=r['root_script_sha256'],
 close=dict(public_before=last['epoch'],public_after=term['epoch'],attempt=736,roles=term['transport']['last_close']['roles'],normal=True),
 gold_delta=last['world']['player']['gold']-first['world']['player']['gold'],experience_delta=int(last['world']['player']['experience'])-int(first['world']['player']['experience']),
 observation=dict(start_moves=r['npc300_observations'][0]['start_moves'],moves=r['npc300_observations'][0]['moves'],goal=r['npc300_observations'][0]['goal']))
(TMP:=Path('/private/tmp/t1060-review/actual01-audit.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))

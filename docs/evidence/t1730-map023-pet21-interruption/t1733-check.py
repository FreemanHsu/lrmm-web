"""T1733 bounded original bytes and actual948 RX/reducer review; no live entry."""
import ast,hashlib,json,re,struct,sys
from copy import deepcopy
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
sys.path[:0]=[str(R/'gateway'),str(R/'tests/browser')]
from pet_growth import parse_pet_growth
from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from test_pet_target_live import preparation_lifecycle,preparation_frames,snapshot_rx_prefix
sha=lambda b:hashlib.sha256(b).hexdigest()
paths=['var/research-sources/ZoneServer','var/research-sources/ZoneServer.asm','tools/research_inventory.py',
 'var/t1730-growth01/report.json','var/t1730-growth01/packets.ndjson','var/t1730-growth01/growth-safe-events.json',
 'var/t1730/post-failure-review/growth-safe-events.json','var/t1730/post-failure-review/collection.json',
 'gateway/pet_growth.py','gateway/pet_control.py','gateway/pet_lifecycle.py','gateway/pet_view.py','gateway/pet_recall.py',
 'tests/browser/test_pet_target_live.py','tests/browser/fireball_prerequisite_growth.py',
 'docs/evidence/t619-pet-growth-source.json','docs/evidence/t1212-active-vital-mechanism/REVIEW.md','var/t1596/evidence.json']
pins={p:sha((R/p).read_bytes())for p in paths}
assert pins[paths[0]]=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
assert pins[paths[1]]=='dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea'
t=ast.parse((R/'tools/research_inventory.py').read_text());n=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='virtual_read');ns={'struct':struct};exec(compile(ast.Module(body=[n],type_ignores=[]),'pure_virtual_read','exec'),ns)
bin=(R/paths[0]).read_bytes();asm=(R/paths[1]).read_text().splitlines()
ranges=[('DivideExp_owner_and_active0',0x80b4bb0,0x80b4c4a),('AddExp_level_refresh_full_vitals_B8',0x8099b80,0x8099c01),('AddExp_B6',0x8099cf0,0x8099d08),('HenchLevelUp_changed_level_gate',0x80ac220,0x80ac250),('HenchLevelUp_branch_to_join',0x80ac320,0x80ac345),('HenchLevelUp_owner_max_copy_pet_current',0x80ac415,0x80ac45b),('HenchLevelUp_same_synergy_join',0x80ac460,0x80ac527),('SendRefreshSTS_clamp_and_direct_BC',0x8092b90,0x8092c81),('GiveExp_direct_hero_award',0x80c1ea4,0x80c1ee0),('GiveTeamMobExp_to_DivideExp',0x80b4f56,0x80b4f71),('death_reward_order_direct_5F',0x80c6a74,0x80c6b4e),('death_state_subzone_and_ProcDeath',0x80c6d79,0x80c6e1a)]
windows=[]
for label,a,z in ranges:
 raw=ns['virtual_read'](bin,a,z-a);lines=[]
 for number,line in enumerate(asm,1):
  m=re.match(r'^\s*([0-9a-f]+):',line)
  if m and a<=int(m[1],16)<z:lines.append(dict(line=number,text=line))
 windows.append(dict(label=label,start=hex(a),end_exclusive=hex(z),hex=raw.hex(),sha256=sha(raw),assembly=lines))
report=json.loads((R/paths[3]).read_text()); rows=[json.loads(x)for x in (R/paths[4]).read_text().splitlines()if x.strip()]
old=json.loads((R/paths[5]).read_text());events=json.loads((R/paths[6]).read_text())
assert events[:len(old)]==old and len(old)==138 and len(events)==149
assert report['status']=='failed' and report['failure']['message']=='Current monster identity required'
s=next(x['state']for x in report['steps']if x['step']=='root_failed_current_candidate_unvalidated')
life=preparation_lifecycle(s,rows);final=life.snapshot()['records']['0:0']['projection']['view']
assert (final['level'],final['experience'],final['stats'][10:14])==(21,'82869',[75,17,196,60])
assert s['world']['player']['stats'][10:14]==[73,15,73,15]
# Independently retain exact public projection after each actual owner-pet packet.
l=PetLifecycle(s['epoch']);trace=[]
frames=preparation_frames(snapshot_rx_prefix(s,rows),s['epoch'],s['world']['player']['entity_id'])
for seq,row in enumerate(frames,1):
 b=bytes.fromhex(row['data']);l.apply(b,s['epoch'],seq)
 if row['received_ms']>=2378489559 and b[0] in (0xb8,0xb6,0xbc,0xbd):
  v=l.snapshot()['records']['0:0']['projection']['view'];trace.append(dict(row=rows.index(row)+1,raw=deepcopy(row),decoded=parse_pet_growth(b)if b[0]in(0xb6,0xb8)else parse_pet_control(b),current=dict(level=v['level'],experience=v['experience'],stats=v['stats'])))
assert [x['current']['stats'][10:14]for x in trace]==[[196,60,196,60],[196,60,196,60],[73,15,196,60],[75,15,196,60],[75,17,196,60]]
assert l.snapshot()==life.snapshot()
removal=rows[120];assert removal['data']=='6d1085'
request=next(e for e in events if e['type']=='attack_requested'and e.get('target')=='4:162')
removed=next(e for e in events if e['type']=='entity_removed'and e.get('key')=='4:162')
assert request['id']==5694 and removed['id']==5710 and request['bridge_ms']<removal['received_ms']<=removed['bridge_ms']<rows[127]['received_ms']
interval=[r for r in rows if r['received_ms']>=request['bridge_ms']]
assert not any(bytes.fromhex(r['data'])[0]==0x6e for r in interval)
tail=[r for r in rows if r['received_ms']>s['bridge_ms']];assert [r['data'][:2]for r in tail]==['78','78','6a','78']
assert rows[135]['data']=='bd000b1100' and rows[135]['received_ms']<s['bridge_ms']
assert old[-1]['id']==5717 and old[-1]['bridge_ms']<rows[127]['received_ms']
assert events[-1]['id']==s['last_event_id']==5728
selected=[dict(row=i+1,**r)for i,r in enumerate(rows)if i+1 in [107,121,123,124,*range(128,137)]]
result=dict(scope='local actual948 raw + production lifecycle + original static bytes; no future/save/live causality claim',checks_passed=['fixed original ELF/ASM SHA','exact B8/B6/BC/BD lifecycle agrees with original complete candidate','original safe SSE prefix preserved and supplemented real11 events separately','6D precedes original rewards, no invented6E','MP17 is before last complete snapshot, remote-only true4rowtail'],failure_preserved=report['failure'],status_preserved=report['status'],raw_rows=len(rows),snapshot_bridge_ms=s['bridge_ms'],snapshot_last_event_id=s['last_event_id'],second_request=request,actual_removed=removed,raw_timeline=selected,pet_reducer_trace=trace,true_tail=tail,supplemental_sse=events[len(old):],source_windows=windows,source_sha256=pins)
(O/'evidence.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
(O/'source-sha256.json').write_text(json.dumps(pins,indent=2)+'\n')
(O/'windows.txt').write_text('\n\n'.join(f"{w['label']} {w['start']}..{w['end_exclusive']} exclusive SHA256 {w['sha256']}\n"+'\n'.join(f"{q['line']}: {q['text']}"for q in w['assembly'])for w in windows)+'\n')
print('PASS 5 bounded checks; 142 original RX; actual production lifecycle B8 full196/60 -> BC73/15 -> BD75/17; 12 original byte windows; no live/SQL execution')

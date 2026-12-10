"""Bounded local evidence projection; no transport, query, live driver or source writes."""
from pathlib import Path
import hashlib,json,struct,sys
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry,pet_entry
from fireball_profiles import profile as fireball_profile,CONFIGURATION_SHA256
from skill_allocation_profiles import profile as allocation_profile
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def archive(path,tag):
 return json.loads((ROOT/path).read_text().split('<!-- '+tag+'-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
report_path=ROOT/'var/t1444-completed01/report.json';raw_path=ROOT/'var/t1444-completed01/packets.ndjson'
r=json.loads(report_path.read_text());s=next(x['state'] for x in r['steps'] if x['step']=='completed_before_close');assert s['epoch']==877
rows=[json.loads(l) for l in raw_path.read_text().splitlines() if l];rows=[x for x in rows if x['epoch']==877]
capture_count=len(rows)
unique={}
for x in rows:unique.setdefault((x['epoch'],x['received_ms'],x['data']),x)
rows=list(unique.values())
by={op:[x for x in rows if bytes.fromhex(x['data'])[0]==op]for op in (0x66,0x67,0x46,0x4a)}
assert len(by[0x66])==1 and len(by[0x67])==6 and len(by[0x46])==1
entry=map_entry(bytes.fromhex(by[0x66][0]['data']),by[0x66][0]['received_ms'])
p=entry['player'];w=s['world']
fields=('name','type','level','experience','base_experience','next_experience','free_points','gold','cell','budget','color')
assert all(p[k]==w['player'][k] for k in fields)
assert [p[k]for k in ('level','experience','base_experience','next_experience')]==[20,'65639','65136','81751']
assert p['stats'][11:14:2]==[8,15] and w['player']['stats'][11:14:2]==[9,15]
mp_rows=[x for x in rows if x['data'].startswith('bd030b')]
assert [x['data'] for x in mp_rows]==['bd030b0900']
assert by[0x46][0]['data']=='460300' and w['skill_points']==3
assert w['skills']==[dict(skill=k,level=l,allocated_sp=a)for k,l,a in ((1,2,8),(2,1,3),(3,0,0),(4,0,0),(7,1,5),(8,0,0))]
b=bytes.fromhex(by[0x4a][0]['data']);assert b[:2]==bytes([0x4a,6]) and len(b)==50
assert [(b[i],b[i+1],int.from_bytes(b[i+2:i+4],'little'))for i in range(2,50,8)]==[(x['skill'],x['level'],x['allocated_sp'])for x in w['skills']]
pets=[pet_entry(bytes.fromhex(x['data']))for x in by[0x67]];assert all(x['storage']==1 for x in pets)
cfg=ROOT/'docs/evidence/t752-target-skill-family-config-01.json'
assert sha(cfg)==CONFIGURATION_SHA256
config=json.loads(cfg.read_text());row=next(x for x in config['rows'] if x[:2]==[8,1]);assert row[:8]==[8,1,15,8,0,5,0,5500]
fp=fireball_profile(1);ap=allocation_profile(8)
assert fp['mp_cost']==15 and fp['max_distance']==8 and fp['cooldown_ms']==5500
assert ap['thresholds'][0]==5
growth=json.loads((ROOT/'var/t1017/source.json').read_text());window=next(x for x in growth['windows']if x['start']=='0x80b47c0')
assert hashlib.sha256(bytes.fromhex(window['hex'])).hexdigest()==window['sha256']
# Original x86 add word [ebx+0x18a9c],1, and same SP offset used by46.
assert bytes.fromhex(window['hex'])[0x80b4854-0x80b47c0:0x80b485c-0x80b47c0]==bytes.fromhex('6683839c8a010001')
sp=next(x for x in archive('docs/research/skill-basics.md','T045')['anchors']if x['label']=='46 skill points')
assert hashlib.sha256(bytes.fromhex(sp['hex'])).hexdigest()==sp['sha256']
assert bytes.fromhex('0fb7839c8a0100') in bytes.fromhex(sp['hex'])
table={x['Lv']:int(x['LvUpExp'])for x in growth['table']['rows']}
assert (table[19],table[20],table[21])==(65136,81751,102368)
assert 81751-65639==16112 and 102368-65639==36729
out=dict(status='bounded_local_preconditions_verified',actual_new_gameplay=False,epoch=877,capture_rows=capture_count,unique_clock_body_rows=len(rows),player={k:p[k]for k in fields},raw66_stats=p['stats'],last_snapshot_stats=w['player']['stats'],mp_rows=mp_rows,skill_points=w['skill_points'],skills=w['skills'],pocket_count=len(pets),pet_summaries=[{k:x.get(k) for k in ('storage','slot','resource','level','variant')}for x in pets],fireball_profile=fp,allocation_profile=ap,configuration_row=row,original_growth=dict(sp_per_level=1,free_points_per_level=5,source_window=window,skill_point_wire_anchor=sp,original_table=[x for x in growth['table']['rows']if x['Lv']in (19,20,21)]),conditional_plan=dict(minimum_levels=2,level=22,sp_before_allocation=5,sp_after_allocation=0,xp_to_next_current877=16112,xp_to_level22_original_table=36729,kill_count=None,current_second_threshold_verified=False),raw_references={hex(op):[dict(received_ms=x['received_ms'],data=x['data'])for x in a]for op,a in by.items() if op!=0x67},limits=['Historical877 and historical current-config evidence, not fresh runtime.','Original per-level SP/table do not prove future loaded values or actual kill XP.','No SP refund, skill relearning, cast, growth, configuration query or save executed.'])
(ROOT/'var/t1614/t1609-root-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
paths=['var/t1444-completed01/report.json','var/t1444-completed01/packets.ndjson','docs/CURRENT.md','docs/FEATURES.md','docs/CONTRACTS.md','docs/tasks/T756-target-skill-learning-entry.md','docs/research/t749-target-skill-level-family.md','docs/evidence/t752-target-skill-family-config-01.json','docs/research/skill-basics.md','docs/tasks/T409-skill-allocation-rules.md','docs/tasks/T404-growth-level-notices.md','docs/tasks/T1017-pet18-growth-prerequisite.md','docs/tasks/T1019-slot2-growth-mode.md','var/t1017/source.json','gateway/entry.py','gateway/player_growth.py','gateway/skill_allocation.py','gateway/skill_allocation_profiles.py','gateway/fireball_profiles.py','gateway/fireball_session.py','gateway/fireball_intent.py','tests/browser/test_fireball_live.py','tests/browser/test_pet_leaf_collection_live.py','tests/browser/test_self_effect_family_live.py','tests/browser/test_target_skill_family_offline.py']
(ROOT/'var/t1614/t1609-root-sources.json').write_text(json.dumps({x:sha(ROOT/x)for x in paths},indent=2)+'\n')
print('PASS: original877 66/46/4A + six67; fixed8/1 current-config row; original SP offset+increment; original20-22 table; exact XP arithmetic. No live actions.')

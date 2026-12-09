#!/usr/bin/env python3
"""Finite independent T1000 assertions; reads originals, writes only sibling outputs."""
import hashlib, json, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path('/Users/jun/Repos/lrmm-web')
HERE = Path('/private/tmp/t1000-exclusive')
SRC = Path('/private/tmp/t999-exclusive')
sys.path[:0] = [str(ROOT/'gateway'), str(ROOT/'tools')]
from research_inventory import virtual_read
from skill_effects import reset_skill_effect_state, apply_skill_effect_snapshot, reduce_skill_effects, skill_effects
from skill_effect_session import SkillEffectSession
from self_evasion_intent import SelfEffect

sha = lambda b: hashlib.sha256(b).hexdigest()
s = json.loads((SRC/'source.json').read_text())
checks = []
def check(name, condition):
    assert condition, name
    checks.append(name)

blobs = {k:Path(p).read_bytes() for k,p in s['source_paths'].items()}
check('four original file hashes', {k:sha(v) for k,v in blobs.items()} == s['source_sha256'])
for w in s['windows']:
    raw = virtual_read(blobs[w['source']], int(w['va'],16), int(w['end_exclusive'],16)-int(w['va'],16))
    assert raw.hex() == w['hex'] and sha(raw) == w['sha256'], w['label']
    lines = blobs[w['source']+'_asm'].decode().splitlines()
    assert all(lines[r['line']-1] == r['text'] for r in w['lines']), w['label']
check('47 windows original bytes and archived assembly line identity', len(s['windows']) == 47)
by = {w['label']:w for w in s['windows']}
def code(label): return '\n'.join(r['text'] for r in by[label]['lines'])
check('owner cleanse addresses are only poison8/15 expiry', all(x in code('owner target effect10 expires slots8 and15') for x in ('0x18a4c','0x18abc')) and '0x18a5c' not in code('owner target effect10 expires slots8 and15'))
check('pet cleanse addresses are only poison8/15 expiry', all(x in code('pet target effect10 expires slots8 and15') for x in ('0x538','0x5a8')) and '0x548' not in code('pet target effect10 expires slots8 and15'))
check('owner effect8 branch expires10 and returns false', all(x in code('owner effect10 existing8 expires8 and10 returns0') for x in ('0x18a48','0x18a6c','xor\teax, eax')))
check('both apply calls remain explicit', code('single target effect applies twice').count('call\t0x807acb0') == 2)
check('owner and pet expiry writers use stored skill plus scanned index', all(all(x in code(label) for x in xs) for label,xs in [('owner effect expiry and45 end writer',('0x1895d','[esp + 0x4], esi','[esp + 0x4], 0x1')),('pet effect expiry and45 end writer',('0x235','[esp + 0x4], esi','[esp + 0x4], 0x1'))]))
check('name disambiguation and levels', s['property']['property']['skillIndex']==25 and s['property']['property']['name']=='解毒术' and [x['data']['consumedMp'] for x in s['data']]==[40,50,60] and any(x['skill']==17 and x['name']=='治愈术' for x in s['disambiguation_and_effect_mapping']))

def event(kind=3, entity=22, action=1, rows=((23,8),)):
    return skill_effects(struct.pack('<BBHBB',0x45,kind,entity,action,len(rows))+bytes(v for row in rows for v in row))
base=apply_skill_effect_snapshot(reset_skill_effect_state(7,22),bytes([4,23,8,24,9,31,15,2,2]),epoch=7,entity=22)
end8=reduce_skill_effects(base,event(),epoch=7)
check('end8 preserves9/15/unrelated and completeness', dict(end8.active)=={2:2,9:24,15:31} and end8.complete)
check('mismatched carried skill still removes slot8', dict(reduce_skill_effects(base,event(rows=((25,8),)),epoch=7).active)==dict(end8.active))
check('25:10 end alone cannot prove poison cleared', reduce_skill_effects(base,event(rows=((25,10),)),epoch=7).active==base.active)
check('all poison ends preserve fire9', dict(reduce_skill_effects(base,event(rows=((23,8),(31,15),(25,10))),epoch=7).active)=={2:2,9:24})
check('repeated end is idempotent', reduce_skill_effects(end8,event(),epoch=7)==end8)
check('pet kinds do not mutate owner state', all(reduce_skill_effects(base,event(kind=k),epoch=7)==base for k in range(3)))
check('wrong entity and stale epoch do not mutate', reduce_skill_effects(base,event(entity=23),epoch=7)==base and reduce_skill_effects(base,event(),epoch=6)==base)
unknown=reset_skill_effect_state(7,22)
unknown=reduce_skill_effects(unknown,event(rows=((23,8),(31,15))),epoch=7)
check('all known poison ends never imply complete', not unknown.complete and unknown.known_absent==(8,15))
check('zero-count delta never implies complete', not reduce_skill_effects(unknown,event(rows=()),epoch=7).complete)
started=reduce_skill_effects(base,event(action=0,rows=((25,10),)),epoch=7)
check('ephemeral25:10 cycle leaves poison unchanged without poison ends', reduce_skill_effects(started,event(rows=((25,10),)),epoch=7).active==base.active)
class Harness(SkillEffectSession):
    def emit(self,*args,**kw): self.events.append((args,kw))
h=Harness();h.epoch=7;h.client=type('Client',(),{'zone':object()})();h.events=[]
h.world={'player':{'entity_id':22,'effects':[{'kind':23,'slot':8}]}}
h.init_skill_effects();h.reset_skill_effect_entry()
wire=struct.pack('<BBHBB',0x45,0,22,1,1)+bytes((23,8))
check('session pet45 returns None and only diagnoses other', h.observe_skill_effect_state(wire) is None and h.events[-1][0]==('skill_effects_other',) and h.world['skill_effects']['effects']==[{'skill':23,'effect':8}])
try:
    SelfEffect('t1000',22,0,mp=100,cost=40,effect=10,max_mp=100,skill=25,level=1)
except ValueError:
    check('current timed self-effect family rejects25',True)
else:
    raise AssertionError('25 unexpectedly accepted by existing timed family')
query=json.loads((SRC/'deployment-query.json').read_text())
check('query archived equals source and is unexecuted', query==s['deployment_query'] and query['executed'] is False and len(query['expected'])==3 and all(len(r)==25 for r in query['expected']))

paths=[SRC/n for n in ('report.md','source.json','probe.py','deployment-query.json','manifest.json','verification.json','verification-recheck.json')]
paths += [ROOT/n for n in ('docs/CONTRACTS.md','docs/CURRENT.md','docs/tasks/T995-owner-snatcher-integration.md','gateway/skill_effects.py','gateway/skill_effect_session.py','gateway/self_evasion_intent.py','gateway/self_effect_candidates.py','gateway/pet_target_session.py','gateway/client.py','gateway/standalone.py')]
manifest={'original_sources':s['source_sha256'],'original_source_paths':s['source_paths'],'table_sha256_rechecked_by_t999_probe':s['table_sha256'],'inputs':[{'path':str(p),'sha256':sha(p.read_bytes())} for p in paths]}
(HERE/'source-hashes.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
result={'task':'T1000','baseline':'9f48d4ee1294702019ff1ac70130b78ff53c921c','passed':True,'checks':checks,'count':len(checks),'network':False,'sql_executed':False,'native_executed':False,'live_verified':False,'configuration_verified':False,'fresh_learned_level_verified':False}
(HERE/'review-probe-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))

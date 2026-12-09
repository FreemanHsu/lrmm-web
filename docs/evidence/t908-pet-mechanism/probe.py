#!/usr/bin/env python3
"""T908 bounded offline source/contract probe. No config, network or live IO.

Default verifies committed evidence plus synthetic protocol examples.
--sources re-reads pinned originals and emits the reproducible source.json.
Neither mode writes files; callers may redirect stdout inside this task scope.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('t894_probe', ROOT/'docs/evidence/t894-pet-skill-source/probe.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
from skill_cast import skill_alarm
from skill_effects import skill_effects
sha = lambda b: hashlib.sha256(b).hexdigest()
DATA_FIELDS = ['skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime']
SCOPE = [(327,38,7,15,636,44,1136,3000,4,0,0,'昏迷术','t0000001','t0001111'),
         (278,35,5,18,768,44,1472,6000,5,1,0,'遮蔽术','t1111110','t1111111'),
         (341,38,6,21,900,48,1808,0,7,0,10,'大地之力','t0000001','t0001111')]
WINDOWS = [
 ('relation self owner sibling pet monster',0x8079d90,0x8079e02),
 ('PK mask relation and target guards',0x807c02d,0x807c182),
 ('normal mask selected outside PK',0x807cff5,0x807d01d),
 ('single target selection and duration',0x807c3eb,0x807c41b),
 ('positive and negative block gate',0x807ca81,0x807cb68),
 ('positive branch also joins skill block',0x807cec9,0x807cf0f),
 ('only hero target gets start45',0x807c88a,0x807c8d5),
 ('start45 exact fields',0x8079c40,0x8079d06),
 ('pet or hero target identity validity',0x8094190,0x8094294),
 ('monster authoritative effect expiry45',0x80c2da0,0x80c2f40),
 ('default instant damage and healing absent',0x804e830,0x804e850),
]
REUSED_LABELS = [
 'race field numbered2 loader','race and level skill derivation','race jump table',
 'pocket load uses race current level override0','new core derives skill','pet growth recalculates skill',
 'pet skill level selected by skill index','pet use skill call and failure99',
 'pet preconditions MP and own cooldown','pet shared cooldown before formula',
 'pet MP decrement and async stat11','pet BD setter and cap',
 'single target zero duration still writes effect6',
 'effect storage including expiry at current tick','single success99 and9A',
 'named pet20 formula dispatch','98 dispatch including target identity',
 'common formula random result and u16 output',
]
REFS = ['docs/evidence/t894-pet-skill-source/source.json',
        'docs/evidence/t894-pet-skill-source/probe.py',
        'docs/research/skill-basics.md','docs/tasks/T692-skill-family.md',
        'gateway/pet_target_skill.py','gateway/pet_target_session.py',
        'gateway/monster_skill_observations.py','gateway/skill_effects.py']

def expected(row):
    resource,pet_level,race,skill,off,size,doff,duration,effect,positive,stat,name,target,pk=row
    return dict(resource=resource,pet_level=pet_level,variant=1,race=race,
        property=dict(skillIndex=skill,name=name,targetClass=target,pkTargetClass=pk,
            targetRangeClass=0,positiveEffect=positive,effectIndex=effect,effectingStat=stat,
            maxLevel=7,upgradeType=1,rquireUpdateType=0,learningGold=10,learningSP=0),
        data=dict(zip(DATA_FIELDS,[skill,3,16,8,0,16,duration,5000])))

def build():
    old=json.loads((ROOT/REFS[0]).read_bytes())
    paths={'server':prior.SERVER,'server_asm':prior.SERVER_ASM,'client':prior.CLIENT,'client_asm':prior.CLIENT_ASM}
    blobs={k:p.read_bytes() for k,p in paths.items()}
    for k,b in blobs.items(): assert sha(b)==prior.HASHES[k],k
    asm=blobs['server_asm'].decode().splitlines()
    windows=[]
    for label,start,end in WINDOWS:
        raw=prior.virtual_read(blobs['server'],start,end-start)
        lines=[]
        for line in asm:
            match=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
            if match and start<=int(match[1],16)<end:lines.append(line)
        windows.append(dict(label=label,va=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),disassembly=lines))
    reused=[]
    for label in REUSED_LABELS:
        w=next(w for w in old['windows'] if w['label']==label)
        raw=prior.virtual_read(blobs[w['source']],int(w['va'],16),len(bytes.fromhex(w['hex'])))
        assert raw.hex()==w['hex'] and sha(raw)==w['sha256']
        reused.append(dict(label=label,source=w['source'],va=w['va'],sha256=w['sha256']))
    tables=prior.static_files(prior.ROOT_IMAGE)
    for n,b in tables.items():assert sha(b)==old['table_sha256'][n]
    configs=[]
    for row in SCOPE:
        entry=expected(row)
        prop=tables['s_SkillProperty.MYD'][row[4]:row[4]+row[5]]
        data=tables['s_SkillData.MYD'][row[6]:row[6]+16]
        assert prior.property_row(prop)==entry['property']
        assert list(struct.unpack('<6BHII',data))==[255]+list(entry['data'].values())
        entry['property_source']=dict(offset=row[4],hex=prop.hex(),sha256=sha(prop))
        entry['data_source']=dict(offset=row[6],hex=data.hex(),sha256=sha(data))
        configs.append(entry)
    return dict(task='T908',offline_only=True,live_verified=False,current_configuration_verified=False,
        sources={k:dict(path=str(paths[k]),sha256=sha(b)) for k,b in blobs.items()},
        references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],
        table_sha256={n:sha(b) for n,b in tables.items()},configurations=configs,
        reused_windows=reused,windows=windows)

def check(a):
    assert a['live_verified'] is False and a['current_configuration_verified'] is False
    old=json.loads((ROOT/REFS[0]).read_bytes())
    for ref in a['references']:assert sha((ROOT/ref['path']).read_bytes())==ref['sha256']
    for w in a['windows']:
        raw=bytes.fromhex(w['hex']);assert sha(raw)==w['sha256']
        assert int(w['end_exclusive'],16)-int(w['va'],16)==len(raw)
    for ref in a['reused_windows']:
        w=next(w for w in old['windows'] if w['label']==ref['label'])
        assert all(w[k]==v for k,v in ref.items())
        assert sha(bytes.fromhex(w['hex']))==ref['sha256']
    malformed=0
    for row,entry in zip(SCOPE,a['configurations'],strict=True):
        assert {k:entry[k] for k in ('resource','pet_level','variant','race','property','data')}==expected(row)
        for key in ('property_source','data_source'):
            raw=bytes.fromhex(entry[key]['hex']);assert sha(raw)==entry[key]['sha256']
        prop=bytes.fromhex(entry['property_source']['hex']);data=bytes.fromhex(entry['data_source']['hex'])
        assert prior.property_row(prop)==entry['property']
        assert list(struct.unpack('<6BHII',data))==[255]+list(entry['data'].values())
        hist=old['historical_pets']['records']
        assert any(p['resource']==row[0] and p['level']==row[1] and p['variant']==1 for p in hist.values())
        monster=next(m for m in old['monster_prefixes'] if m['resource']==row[0])
        assert int(monster['values'][2])==row[2]
        assert (19,20,14,17,16,18,21,15)[row[2]]==row[3] and row[1]//15+1==3
        for bad in [prop[:i] for i in range(len(prop))]+[prop+b'\0',prop[:4]+b'\xff\xff'+prop[6:]]:
            try:prior.property_row(bad)
            except (ValueError,UnicodeError):malformed+=1
            else:raise AssertionError('Accepted malformed property')
    # Bounded dispatch audit only: reuse the already archived constructor, do
    # not recalculate probabilities/damage or enumerate unrelated skills.
    constructor=next(w for w in old['windows'] if w['label']=='named pet20 formula dispatch')
    writes={}
    for line in constructor['disassembly']:
        match=re.search(r'mov\s+dword ptr \[ecx \+ (0x[0-9a-f]+)\], (0x[0-9a-f]+)',line)
        if match:writes[int(match[1],16)]=int(match[2],16)
    dispatch=[]
    for skill,success,damage,effect in ((15,0x804daa0,0x804e830,0x804e850),
                                       (18,0x804daf0,0x804e830,0x804dde0),
                                       (21,0x804d9f0,0x804dbf0,0x804ddf0)):
        actual=[writes.get(8*skill,0x804e820),writes.get(0x100+8*skill,0x804e830),
                writes.get(0x200+8*skill,0x804e840),writes.get(0x300+8*skill,0x804e850)]
        assert actual==[success,damage,0x804e840,effect]
        dispatch.append(dict(skill=skill,success=hex(success),damage=hex(damage),
                             healing=hex(0x804e840),effect=hex(effect)))
    vectors=[]
    for skill in (15,18,21):
        for caster in range(3):
            kind=3 if skill==18 else 4
            # Fictitious identity 0x11223344/slot2 only for positive owner target;
            # never a recorded credential or actual request.
            tail=(0x11223344,2) if kind==3 else (0,0)
            req=struct.pack('<BBBBHIB',0x98,caster,skill,kind,37,*tail)
            alarm=struct.pack('<BHBHH',0x99,(caster<<13)|(kind<<10)|37,1,skill,0xabba)
            decoded=skill_alarm(alarm)
            assert decoded==dict(caster_kind=caster,target_kind=kind,target_id=37,skill=skill,raw_result=1)
            assert len(req)==11 and 'value' not in decoded
            broadcast=struct.pack('<BHHBHHB',0x9a,(caster<<13)|91,(kind<<13)|37,1,skill,0,3)
            assert len(broadcast)==11 and struct.unpack_from('<H',broadcast,1)[0]&8191==91
            vectors.append(dict(skill=skill,caster=caster,request=req.hex(),alarm=alarm.hex(),parsed_alarm=decoded,broadcast=broadcast.hex(),synthetic_only=True))
    ends=[]
    for skill,effect in ((15,4),(21,7)):
        raw=struct.pack('<BBHBBBB',0x45,4,37,1,1,skill,effect)
        parsed=skill_effects(raw)
        assert parsed==dict(kind=4,entity=37,action=1,effects=[dict(skill=skill,effect=effect)])
        ends.append(dict(hex=raw.hex(),parsed=parsed,synthetic_only=True))
    start=bytes.fromhex('4503250000011205')
    assert skill_effects(start)==dict(kind=3,entity=37,action=0,effects=[dict(skill=18,effect=5)])
    return dict(status='PASS',configurations=[expected(r) for r in SCOPE],
        malformed_property_rejections=malformed,formula_dispatch_only=dispatch,synthetic_vectors=vectors,synthetic_ends=ends,
        synthetic_owner18_start=start.hex(),selected_next='341Lv38 -> skill21lv3 -> monster',
        skill15_same_batch='same pet-target transport; separate partial monster observation keyed by skill15',
        live_verified=False,current_configuration_verified=False)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--sources',action='store_true');args=ap.parse_args()
    a=build() if args.sources else json.loads((HERE/'source.json').read_bytes())
    result=check(a)
    print(json.dumps(a if args.sources else result,ensure_ascii=False,indent=2))

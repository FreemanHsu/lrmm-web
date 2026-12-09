#!/usr/bin/env python3
"""T1011 finite, offline original-source audit. No game/network/SQL/process access.
--build writes source/query; every run writes sibling verification only. Originals are read-only.
"""
import hashlib, importlib.util, json, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIGINAL = Path('/Users/jun/Repos/lrmm-web/var/research-sources')
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from protocol import crypt, TABLE
from skill_cast import skill_alarm
from skill_effects import skill_effects
from monster_skill_observations import MonsterSkillObservations
sha = lambda b: hashlib.sha256(b).hexdigest()
FIELDS = ('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS = [(23,1,60,8,0,20,9000,6000),(23,2,70,8,0,45,10500,7000),(23,3,80,8,0,75,12000,8000),(24,1,60,8,0,20,7500,6000),(24,2,70,8,0,45,9000,7000),(24,3,80,8,0,75,10500,8000)]
old = json.loads((ROOT/'docs/evidence/t999-owner-cleanse-contract/source.json').read_bytes())
poison = json.loads((ROOT/'tests/fixtures/owner_poison_contract.json').read_bytes())
SPECS = [(w['source'],w['label'],int(w['va'],16),int(w['end_exclusive'],16)) for w in poison['windows'] if w['label'] != 'pet dot absolute HP and1500ms scheduling']
SPECS += [('server',label,a,b) for label,a,b in [
 ('blockbreak math for23 and24',0x804e520,0x804e575),
 ('blockbreak dispatch random',0x804e580,0x804e64c),
 ('blockbreak percent piecewise',0x8090460,0x80904f0),
 ('random100 scaling',0x807fd00,0x807fd44),
 ('random scale constant',0x812bda8,0x812bdac),
 ('hundred constant',0x8127bc0,0x8127bc4),
 ('owner precondition learned MP shared CD',0x80a37a0,0x80a3840),
 ('distance and shared CD before random',0x807c27e,0x807c317),
 ('formula result and no immediate damage initialization',0x807c317,0x807c41b),
 ('single negative target duration block damage',0x807ca81,0x807cd02),
 ('effect value dispatch',0x804d8e0,0x804d950),
 ('monster full normal Com no Dot dispatch',0x80c7100,0x80c75ca),
 ('monster full expiry and45 end broadcast',0x80c2da0,0x80c2f91),
 ('monster absolute stats BD4 writer',0x80c1280,0x80c13cd),
 ('monster base identity and target precondition',0x80c1040,0x80c1100),
 ('owner outer failure99',0x80b3a78,0x80b3ae8),
 ('99 exact writer',0x80ce400,0x80ce48b),
 ('25 owner expiry8 and15 only',0x807cf19,0x807cf74),
 ('25 pet expiry8 and15 only',0x807cde9,0x807ce58),
 ('owner absolute HP MP BD',0x809c720,0x809c829),
 ('monster generic ApplyDamage dispatch',0x807a400,0x807a458),
 ('monster Damage list HP and death guard',0x80c6c00,0x80c6cb9),
 ('property integer loader4to12',0x8083e74,0x8083f7f),
 ('Data all8 field integer loader',0x8080b20,0x8080ce3),
 ('Data runtime field copy',0x8079b20,0x8079bac),
 ('monster attack target branch and this identity',0x80c3fe9,0x80c4072),
 ('monster attack interval consumes slots7 and8',0x80c420b,0x80c4339),
 ('PE time guard and stored skill dispatch',0x807ab00,0x807ab67),
 ('PE formula dispatch',0x804d880,0x804d8e0),
 ('PE default multiplies input by stored ratio',0x804e380,0x804e3b1),
]]
REFS = ['docs/CURRENT.md','docs/CONTRACTS.md','docs/FEATURES.md','docs/evidence/t999-owner-cleanse-contract/report.md','docs/evidence/t999-owner-cleanse-contract/probe.py','docs/evidence/t999-owner-cleanse-contract/source.json','docs/evidence/t991-owner-snatcher-contract/report.md','docs/research/t933-owner-poison-contract.md','tools/research_skill_basics.py','tools/research_inventory.py','tools/research_hp_item.py','docs/evidence/t894-pet-skill-source/probe.py','gateway/monster_stun_profiles.py','gateway/monster_stun_intent.py','gateway/monster_stun_session.py','gateway/monster_skill_observations.py','gateway/skill_effects.py']
def compact(a):
    # Arrays and large raw-byte strings remain on a single row per top-level value.
    return '{\n'+',\n'.join('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False,separators=(',',':')) for k,v in a.items())+'\n}\n'
def build():
    paths = dict(client=CLIENT,client_asm=CLIENT_ASM,server=ORIGINAL/'ZoneServer',server_asm=ORIGINAL/'ZoneServer.asm')
    blobs = {k:p.read_bytes() for k,p in paths.items()}
    assert {k:sha(b) for k,b in blobs.items()} == HASHES
    image = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
    tables = static_files(image)
    assert {k:sha(b) for k,b in tables.items()} == old['table_sha256']
    spec = importlib.util.spec_from_file_location('property_decoder',ROOT/'docs/evidence/t894-pet-skill-source/probe.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    properties=[];at=0;raw=tables['s_SkillProperty.MYD']
    while at<len(raw):
        size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3];b=raw[at:at+size];p=m.property_row(b)
        if p['skillIndex'] in (23,24):properties.append(dict(property=p,offset=at,hex=b.hex(),sha256=sha(b)))
        at+=size
    data=[];raw=tables['s_SkillData.MYD']
    for at in range(0,len(raw),16):
        b=raw[at:at+16];r=struct.unpack('<6BHII',b)
        if r[1] in (23,24):data.append(dict(data=dict(zip(FIELDS,r[1:])),offset=at,hex=b.hex(),sha256=sha(b)))
    assert [r['data'] for r in data]==[dict(zip(FIELDS,r)) for r in ROWS]
    for row in properties:
        p=row['property'];s=p['skillIndex']
        assert p==dict(skillIndex=s,name={23:'施毒术',24:'火毒术'}[s],targetClass='t0000000',pkTargetClass='t0001110',targetRangeClass=0,positiveEffect=0,effectIndex=s-15,effectingStat=0,maxLevel=3,upgradeType={23:9,24:3}[s],rquireUpdateType=0,learningGold=20000,learningSP=0)
    asms={}
    for src in ('server','client'):
        asms[src]=[]
        for n,l in enumerate(blobs[src+'_asm'].decode().splitlines(),1):
            mt=re.match(r'\s*([0-9a-f]{6,8})(?::| )',l)
            if mt:asms[src].append((int(mt[1],16),n,l))
    windows=[]
    assert len(SPECS)<=60
    for src,label,a,b in SPECS:
        raw=virtual_read(blobs[src],a,b-a)
        ls=[[n,l] for va,n,l in asms[src] if a<=va<b]
        windows.append(dict(source=src,label=label,va=hex(a),end_exclusive=hex(b),hex=raw.hex(),sha256=sha(raw),asm_lines=ls))
    scripts=[]
    for name in ('skillinfo.sct','spl242.sct','spl252.sct'):
        path=CLIENT.parent/'data/script'/name;raw=path.read_bytes();ls=crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
        if name=='skillinfo.sct':ls=[l for l in ls if l.split() and l.split()[0] in ('23','24')]
        else:ls=[ls[i] for i in (0,11,12)]
        scripts.append(dict(path=str(path),sha256=sha(raw),selected_lines=ls))
    queries=[]
    for skill in (23,24):
        q=old['deployment_query']['sql'].replace('=25','='+str(skill)).replace('t1111110','t0000000',1).replace('t1111110','t0001110',1)
        expected=[list(r)+[skill,0,0,skill-15,0,3,8,1,8,1,1,1,0,20000,0,{23:9,24:3}[skill],3] for r in ROWS if r[0]==skill]
        queries.append(dict(skill=skill,sql=q,expected=expected))
    nq='SELECT COALESCE(skillIndex,-1),HEX(name),HEX(targetClass),HEX(pkTargetClass),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=p.skillIndex) FROM S_Data.s_SkillProperty p WHERE skillIndex IN (23,24) ORDER BY skillIndex LIMIT 3;'
    query=dict(executed=False,integer_queries=queries,name_query=nq,name_expected=[[s,n.encode().hex().upper(),'t0000000'.encode().hex().upper(),'t0001110'.encode().hex().upper(),1] for s,n in ((23,'施毒术'),(24,'火毒术'))],acceptance='Each integer query exactly3 ordered rows x25; sentinel LIMIT4, rowCOUNT1/propertyCOUNT1/total3. Name query exactly2 rows LIMIT3. Reject null/duplicate/missing/extra/drift. Matching original means monster target remains forbidden; never enables kind4.')
    return dict(task='T1011',baseline='7f57b142',offline_only=True,current_configuration_verified=False,live_verified=False,kind4_legal=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,static_image=str(image),table_sha256={k:sha(b) for k,b in tables.items()},properties=properties,data=data,windows=windows,scripts=scripts,deployment_query=query,references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS])
def verify(a):
    by={w['label']:w for w in a['windows']}
    def rawat(address,n):
        for w in a['windows']:
            start=int(w['va'],16);end=int(w['end_exclusive'],16)
            if w['source']=='server' and start<=address and address+n<=end:return bytes.fromhex(w['hex'])[address-start:address-start+n]
        raise AssertionError(hex(address))
    machine=[]
    # Independently decode finite x86 rel32 branches/calls from original bytes.
    for va,opcode,target in [(0x807c103,b'\x0f\x84',0x807cf0f),(0x807ae63,b'\xe9',0x807ad26),(0x80c7416,b'\xe8',0x80c2da0),(0x80ad28d,b'\xe8',0x80acca0),(0x80ad2e5,b'\xe8',0x809c720)]:
        b=rawat(va,len(opcode)+4);assert b.startswith(opcode)
        actual=va+len(b)+struct.unpack('<i',b[len(opcode):])[0];assert actual==target
        machine.append(dict(va=hex(va),hex=b.hex(),target=hex(actual)))
    # 23/24 slots select their own base100 and mathematical block function.
    init=bytes.fromhex(by['formula table including exact23/24 dispatch']['hex'])
    for offset,target in [(0xb8,0x804df80),(0xc0,0x804df90),(0x3b8,0x804e290),(0x3c0,0x804e2b0),(0x5b8,0x804e520),(0x5c0,0x804e520)]:
        assert b'\xc7\x81'+struct.pack('<II',offset,target) in init
    ratios=struct.unpack('<4f',bytes.fromhex(by['ratio constants']['hex']))
    assert ratios==(0.009999999776482582,0.03999999910593033,0.004999999888241291,0.02500000037252903)
    assert all(len(row)==25 for q in a['deployment_query']['integer_queries'] for row in q['expected'])
    # Finite masks use textual order after t, not reversed integer bits.
    masks={s:{mode:[i for i,c in enumerate(p['property'][mode][1:]) if c=='1'] for mode in ('targetClass','pkTargetClass')} for s,p in zip((23,24),a['properties'])}
    assert all(v=={'targetClass':[],'pkTargetClass':[3,4,5]} for v in masks.values())
    # Existing decoder discards tail. Pure synthetic values are never sent.
    for s in (23,24):
        for code in range(256):
            r=skill_alarm(struct.pack('<BHBHH',0x99,0x7007,code,s,0xbeef))
            assert r==dict(caster_kind=3,target_kind=4,target_id=7,raw_result=code,skill=s)
    end=skill_effects(bytes.fromhex('45040700010217081809'))
    assert end['kind']==4 and end['action']==1
    obs=MonsterSkillObservations(1,dict(key='4:7',resource=1,entry_generation=1))
    obs.observe_end(end,1)
    assert obs.public()['complete'] is False and obs.public()['ended_skills']==[]
    for s in (23,24):
        try:obs.observe_success(3,2,skill=s)
        except ValueError:pass
        else:raise AssertionError('Existing observation accidentally accepts poison')
    com=by['monster full normal Com no Dot dispatch']['asm_lines']
    calls=sorted(set(re.findall(r'<([^>]+)>','\n'.join(l for _,l in com if '\tcall\t' in l))))
    assert not any('DotEffect' in c for c in calls)
    assert 'XMOB::ComSkillEffectTime()' in calls
    # Storage refresh transcription only; does not simulate native runtime/HP.
    def apply(slots,e,s,now,duration):
        if slots.get(e,(-1,-1))[1]>now+duration:return False
        slots[e]=(s,now+duration);return True
    slots={};assert apply(slots,8,23,100,12000);assert apply(slots,9,24,100,10500)
    assert not apply(slots,8,23,200,9000);assert apply(slots,8,23,200,12000)
    assert slots=={8:(23,12200),9:(24,10600)}
    return dict(task='T1011',source_hashes_verified=True,table_hashes_verified=True,finite_windows=len(SPECS),levels=6,properties=2,machine_rel32_checks=machine,dispatch_checks=6,ratio_constants=list(ratios),mask_relationships=masks,kind4_legal=False,monster_direct_Com_calls=calls,monster_Com_has_Dot_dispatch=False,monster_slot8_attack_interval_read=True,monster_slot9_periodic_consumer_established=False,monster_expiry45_present=True,synthetic99_cases=512,existing_observer_rejects_poison_success=True,existing_observer_ignores_poison_end=True,storage_model_cases=4,native_executed=False,SQL_executed=False,live_verified=False)
if __name__=='__main__':
    a=build();r=verify(a)
    if '--build' in sys.argv:
        (HERE/'source.json').write_text(compact(a))
        (HERE/'deployment-query.json').write_text(compact(a['deployment_query']))
    else:
        previous=json.loads((HERE/'source.json').read_bytes())
        assert {k:v for k,v in a.items() if k!='references'}=={k:v for k,v in previous.items() if k!='references'}
        r['reference_drift']=[x['path'] for x,y in zip(previous['references'],a['references']) if x!=y]
    (HERE/'verification.json').write_text(compact(r))
    print(json.dumps(r,ensure_ascii=False,indent=2))

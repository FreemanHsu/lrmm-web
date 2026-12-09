#!/usr/bin/env python3
"""T923 finite archive / synthetic codec checks; no network or live operation.

--sources reads only pinned original skill tables and existing code windows.
It prints the archive; caller chooses an output inside this task directory.
Default validates committed references and generic codecs, not a new session.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('t894', ROOT/'docs/evidence/t894-pet-skill-source/probe.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
from skill_cast import skill_alarm
from skill_effects import (skill_effects, reset_skill_effect_state,
                          apply_skill_effect_snapshot, reduce_skill_effects)
sha = lambda b: hashlib.sha256(b).hexdigest()
FIELDS = ['skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime']
REFS = ['docs/evidence/t894-pet-skill-source/source.json',
        'docs/evidence/t908-pet-mechanism/source.json',
        'docs/evidence/t918-current-active-family/source.json',
        'docs/evidence/t919-pet15-actual01/report.json',
        'docs/evidence/t912-pet21-prerequisite-failure/report.json',
        'docs/evidence/t912-pet21-prerequisite-failure/summon-level-source.json',
        'docs/evidence/t412-skill-allocation-configuration-01.json',
        'docs/research/core-icons.md']
RACES = {1318:1,2035:7,2034:6,543:0,419:2,269:1,208:1,341:6,327:7,278:5}
MAP = [19,20,14,17,16,18,21,15]
WINDOWS = {
 'docs/evidence/t894-pet-skill-source/source.json': [
  'race and level skill derivation','race jump table','named pet20 formula dispatch',
  'pet preconditions MP and own cooldown','pet shared cooldown before formula',
  'pet MP decrement and async stat11','single success99 and9A',
  'effect storage including expiry at current tick','98 dispatch including target identity'],
 'docs/evidence/t908-pet-mechanism/source.json': [
  'relation self owner sibling pet monster','normal mask selected outside PK',
  'single target selection and duration','only hero target gets start45',
  'start45 exact fields','pet or hero target identity validity']}

def read(rel):
    return json.loads((ROOT/rel).read_bytes())

def build():
    a894, a908 = read(REFS[0]), read(REFS[1])
    tables = prior.static_files(prior.ROOT_IMAGE)
    for n,b in tables.items():
        assert sha(b) == a894['table_sha256'][n], n
    prop = tables['s_SkillProperty.MYD'][812:856]
    data = tables['s_SkillData.MYD'][1648:1664]
    server = prior.SERVER.read_bytes()
    assert sha(server) == prior.HASHES['server']
    windows = []
    for path, labels in WINDOWS.items():
        source = read(path)
        for label in labels:
            w = next(w for w in source['windows'] if w['label'] == label)
            assert prior.virtual_read(server,int(w['va'],16),len(bytes.fromhex(w['hex']))).hex() == w['hex']
            windows.append(dict(path=path,label=label,va=w['va'],sha256=w['sha256']))
    pet_sets = []
    for path in REFS[3:5]:
        assets = read(path)['initial_assets']
        pets = []
        for key,p in assets['pets'].items():
            race = RACES[p['resource']]
            pets.append(dict(key=key,resource=p['resource'],level=p['level'],variant=p['variant'],
                             race=race,derived_skill=MAP[race],derived_level=min(p['level']//15+1,7)))
        pet_sets.append(dict(path=path,pets=pets))
    return dict(task='T923',baseline='3e03446a',offline_only=True,live_verified=False,
                current_configuration_verified=False,
                original_server=dict(path=str(prior.SERVER),sha256=sha(server)),
                original_tables={n:sha(b) for n,b in tables.items()},
                references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],
                pet_sets=pet_sets,
                pet18=next(c for c in a908['configurations'] if c['resource']==278),
                pet19=dict(resource=543,pet_level=200,accepted_variant=0,race=0,
                    property=prior.property_row(prop),data=dict(zip(FIELDS,struct.unpack('<6BHII',data)[1:])),
                    property_source=dict(offset=812,hex=prop.hex(),sha256=sha(prop)),
                    data_source=dict(offset=1648,hex=data.hex(),sha256=sha(data))),
                windows=windows,
                limitations=['Historical snapshots are not fresh caster permission.',
                    '18 variant1 is dormant; accepted active variant must be0.',
                    '19 is negative monster-target fireball, not a positive18 substitute.',
                    'No new skill session or live operation was executed.'])

def check(a):
    assert a['offline_only'] and not a['live_verified'] and not a['current_configuration_verified']
    for r in a['references']: assert sha((ROOT/r['path']).read_bytes()) == r['sha256'], r['path']
    for ref in a['windows']:
        w = next(w for w in read(ref['path'])['windows'] if w['label']==ref['label'])
        assert w['va']==ref['va'] and sha(bytes.fromhex(w['hex']))==w['sha256']==ref['sha256']
    for name in ('pet18','pet19'):
        row=a[name]
        for k in ('property_source','data_source'):
            assert sha(bytes.fromhex(row[k]['hex']))==row[k]['sha256']
        assert prior.property_row(bytes.fromhex(row['property_source']['hex']))==row['property']
        assert dict(zip(FIELDS,struct.unpack('<6BHII',bytes.fromhex(row['data_source']['hex']))[1:]))==row['data']
    assert a['pet18']['data']==dict(zip(FIELDS,[18,3,16,8,0,16,6000,5000]))
    assert a['pet18']['property']['targetClass']=='t1111110'
    assert a['pet18']['property']['effectIndex']==5
    assert a['pet19']['data']==dict(zip(FIELDS,[19,7,50,8,0,24,0,5000]))
    assert a['pet19']['property']==dict(skillIndex=19,name='火球术',targetClass='t0000001',
        pkTargetClass='t0001111',targetRangeClass=0,positiveEffect=0,effectIndex=0,
        effectingStat=10,maxLevel=7,upgradeType=1,rquireUpdateType=0,learningGold=10,learningSP=0)
    for group in a['pet_sets']:
        old=read(group['path'])['initial_assets']['pets']
        for row in group['pets']:
            p=old[row['key']]
            assert all(row[k]==p[k] for k in ('resource','level','variant'))
            assert row['derived_skill']==MAP[RACES[p['resource']]]
            assert row['derived_level']==min(p['level']//15+1,7)
    # Synthetic identity is deliberately fabricated; no encoder/send API is invoked.
    synthetic_tail=bytes.fromhex('0403020102')
    request18=struct.pack('<BBBBH',0x98,0,18,3,22)+synthetic_tail
    request19=struct.pack('<BBBBH',0x98,1,19,4,37)+bytes(5)
    assert request18.hex()=='9800120316000403020102'
    assert request19.hex()=='9801130425000000000000'
    for slot,skill,kind,entity in [(0,18,3,22),(1,19,4,37)]:
        for result in (0,1,2,4,6,9,14,255):
            raw=struct.pack('<BH B H H',0x99,(slot<<13)|(kind<<10)|entity,result,skill,0xbeef)
            assert skill_alarm(raw)==dict(caster_kind=slot,target_kind=kind,target_id=entity,raw_result=result,skill=skill)
    empty=apply_skill_effect_snapshot(reset_skill_effect_state(1,22),b'\0',epoch=1,entity=22)
    start=skill_effects(bytes.fromhex('4503160000011205'))
    active=reduce_skill_effects(empty,start,epoch=1)
    assert active.public()['effects']==[dict(skill=18,effect=5)] and active.complete
    end=skill_effects(bytes.fromhex('4503160001011205'))
    assert reduce_skill_effects(active,end,epoch=1).public()['effects']==[]
    # Owner reducer ends by effect slot, including another skill in the same slot.
    cross=skill_effects(bytes.fromhex('4503160001010705'))
    assert reduce_skill_effects(active,cross,epoch=1).public()['effects']==[]
    assert reduce_skill_effects(active,end,epoch=2)==active
    assert reduce_skill_effects(empty,skill_effects(bytes.fromhex('4502160000011205')),epoch=1)==empty
    return dict(status='PASS',references=len(a['references']),source_windows=len(a['windows']),
        configuration_rows=2,historical_pets=sum(len(x['pets']) for x in a['pet_sets']),
        synthetic_99_vectors=16,synthetic_98_layouts=2,owner_effect_checks=5,
        original_source_reread=False,live_verified=False,production_18_19_support_tested=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sources',action='store_true');args=p.parse_args()
    archive=build() if args.sources else read('docs/evidence/t923-positive-pet-contract/source.json')
    result=check(archive)
    print(json.dumps(archive if args.sources else result,ensure_ascii=False,indent=2))

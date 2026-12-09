#!/usr/bin/env python3
"""T918 finite original-source check. Read-only, no network/current DB/live claim.

--sources re-reads pinned originals; default checks the committed source.json.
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
spec = importlib.util.spec_from_file_location('t894_probe', ROOT/'docs/evidence/t894-pet-skill-source/probe.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
sha = lambda b: hashlib.sha256(b).hexdigest()
SCOPE = [(2035,7,15,1200,636,44,5000,5500), (2034,6,21,1872,900,48,0,5000)]
FIELDS = ['skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime']

def build():
    oldpath=ROOT/'docs/evidence/t894-pet-skill-source/source.json'
    old=json.loads(oldpath.read_bytes())
    tables=prior.static_files(prior.ROOT_IMAGE)
    fs=prior.RawExt(prior.ROOT_IMAGE)
    try: tables['s_monster.MYD']=prior.static_member(fs,'s_monster.MYD')
    finally: fs.f.close()
    for name,raw in tables.items(): assert sha(raw)==old['table_sha256'][name],name
    script=prior.CLIENT.parent/'data/script/monster.sct'
    raw=script.read_bytes(); assert sha(raw)==old['scripts']['monster']['sha256']
    lines=prior.crypt(raw,123,prior.TABLE[500]).decode('gb18030').splitlines()
    configs=[]
    for resource,race,skill,doff,poff,psize,duration,cooldown in SCOPE:
        matches=[line for line in lines if line.split() and line.split()[0]==str(resource)]
        assert len(matches)==1 and int(matches[0].split()[4])==race
        blob=tables['s_monster.MYD'];needle=b'\x04'+str(resource).encode();offsets=[];start=0
        while (start:=blob.find(needle,start))>=0:
            offsets.append(start);start+=len(needle)
        assert len(offsets)==1
        offset=at=offsets[0];values=[]
        for _ in range(12):
            length=blob[at];assert 0<length<=80
            values.append(blob[at+1:at+1+length].decode('gb18030'));at+=1+length
        assert int(values[0])==resource and int(values[2])==race
        prefix=blob[offset:at];data=tables['s_SkillData.MYD'][doff:doff+16]
        prop=tables['s_SkillProperty.MYD'][poff:poff+psize]
        configs.append(dict(resource=resource,current_pet_level=200,accepted_variant=0,race=race,
            monster_script_line=matches[0],monster_prefix=dict(offset=offset,hex=prefix.hex(),sha256=sha(prefix),values=values),
            data=dict(offset=doff,hex=data.hex(),sha256=sha(data),values=list(struct.unpack('<6BHII',data)),decoded=dict(zip(FIELDS,struct.unpack('<6BHII',data)[1:]))),
            property=dict(offset=poff,hex=prop.hex(),sha256=sha(prop),decoded=prior.property_row(prop))))
    windows=[];sources={}
    for label in ('race field numbered2 loader','race and level skill derivation','race jump table','pet target selection skill and level'):
        w=next(w for w in old['windows'] if w['label']==label)
        path=prior.SERVER if w['source']=='server' else prior.CLIENT
        binary=path.read_bytes();assert sha(binary)==prior.HASHES[w['source']]
        assert prior.virtual_read(binary,int(w['va'],16),len(bytes.fromhex(w['hex']))).hex()==w['hex']
        sources[w['source']]=dict(path=str(path),sha256=sha(binary));windows.append(w)
    return dict(task='T918',offline_only=True,live_verified=False,current_configuration_verified=False,
        reference=dict(path=str(oldpath.relative_to(ROOT)),sha256=sha(oldpath.read_bytes())),
        sources=sources,root_image=str(prior.ROOT_IMAGE),table_sha256={n:sha(b) for n,b in tables.items()},
        monster_script=dict(path=str(script),sha256=sha(raw)),configurations=configs,reused_windows=windows)

def check(a):
    assert a['live_verified'] is False and a['current_configuration_verified'] is False
    for row,scope in zip(a['configurations'],SCOPE,strict=True):
        resource,race,skill,doff,poff,psize,duration,cooldown=scope
        assert (row['resource'],row['current_pet_level'],row['accepted_variant'],row['race'])==(resource,200,0,race)
        assert (19,20,14,17,16,18,21,15)[race]==skill and min(200//15+1,7)==7
        assert int(row['monster_script_line'].split()[0])==resource and int(row['monster_script_line'].split()[4])==race
        for key in ('monster_prefix','data','property'):
            assert sha(bytes.fromhex(row[key]['hex']))==row[key]['sha256']
        assert int(row['monster_prefix']['values'][0])==resource and int(row['monster_prefix']['values'][2])==race
        assert row['data']['offset']==doff and row['property']['offset']==poff
        values=list(struct.unpack('<6BHII',bytes.fromhex(row['data']['hex'])))
        assert values==row['data']['values']==[255,skill,7,50,8,0,24,duration,cooldown]
        assert dict(zip(FIELDS,values[1:]))==row['data']['decoded']
        prop=prior.property_row(bytes.fromhex(row['property']['hex']))
        assert prop==row['property']['decoded'] and prop['skillIndex']==skill and prop['maxLevel']==7
    for w in a['reused_windows']: assert sha(bytes.fromhex(w['hex']))==w['sha256']
    return dict(status='PASS',profiles=[dict(resource=r[0],pet_level=200,variant=0,skill=r[2],level=7,mp_cost=50,max_distance=8,cooldown_ms=r[7]) for r in SCOPE],
        live_verified=False,current_configuration_verified=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sources',action='store_true');args=parser.parse_args()
    archive=build() if args.sources else json.loads((HERE/'source.json').read_bytes())
    result=check(archive)
    print(json.dumps(archive if args.sources else result,ensure_ascii=False,indent=2))

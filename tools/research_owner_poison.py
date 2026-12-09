#!/usr/bin/env python3
"""T933 offline contract verifier; no network, SQL, game or configuration IO."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from protocol import crypt, TABLE

ARCHIVE = ROOT/'tests/fixtures/owner_poison_contract.json'
HISTORY = 'docs/evidence/t928-pet19-actual02/report.json'
DECODER = 'docs/evidence/t894-pet-skill-source/probe.py'
FIELDS = ('skill_index','level','consumedMp','maxTargetDistance','targetRange',
          'requireSP','continuityTime','coolTime')
DATA = {9:(784,[9,3,60,8,0,25,6500,7000]),
        10:(864,[10,3,60,8,0,25,6500,7000]),
        23:(1936,[23,3,80,8,0,75,12000,8000]),
        24:(1984,[24,3,80,8,0,75,10500,8000])}
PROPERTIES = {9:352,10:396,23:996,24:1040}
WINDOWS = (
 ('server','formula table including exact23/24 dispatch',0x804d280,0x804d854),
 ('server','23/24 base success100',0x804df80,0x804df9a),
 ('server','23/24 stored effect ratios',0x804e290,0x804e2cd),
 ('server','ratio constants',0x8127ba4,0x8127bb4),
 ('server','shared random formula and immediate defaults',0x804e650,0x804e850),
 ('server','relation indices self pets monster',0x8079d90,0x8079efb),
 ('server','normal mask loader',0x8083b45,0x8083bb5),
 ('server','PK mask loader',0x8083cf3,0x8083d4b),
 ('server','PK mask selection and relation guard',0x807c02d,0x807c17c),
 ('server','alternate mask and area-only map71 override',0x807cfd1,0x807d01d),
 ('server','shared cooldown and mask rejection5',0x807cee7,0x807cf19),
 ('server','effect storage and refresh bool',0x807acb0,0x807ae68),
 ('server','duration application and resisted14',0x807cd02,0x807cde9),
 ('server','MP99 and9A then target-only45 guard',0x807c65e,0x807c8d5),
 ('server','owner MP stat11',0x807ca02,0x807ca31),
 ('server','target-only45 start writer',0x8079c40,0x8079d06),
 ('server','owner expiry45 and broadcast',0x80b2ca0,0x80b2e98),
 ('server','owner dot absolute HP and1500ms scheduling',0x80ad130,0x80ad310),
 ('server','expiry processed before dot',0x80b839e,0x80b83b5),
 ('server','pet dot absolute HP and1500ms scheduling',0x8096510,0x8096744),
 ('server','98 target identity guard',0x80dfee0,0x80e00b5),
 ('client','normal entity target98 sender',0x41cbc0,0x41cd35),
 ('client','skill level presentation lookup',0x41aab7,0x41aafa),
 ('client','presentation selector and pointer table',0x41affc,0x41b044),
 ('client','shared presentation and resist overlay',0x41aed8,0x41af1a),
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decoder():
    spec = importlib.util.spec_from_file_location('t933_prior',ROOT/DECODER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.property_row


def history_projection():
    data = json.loads((ROOT/HISTORY).read_bytes())
    result = []
    for index in (2,11,12):
        step = data['steps'][index]
        state = step['state']; world = state['world']
        result.append(dict(json_path=f'steps[{index}].state.world.skills',
            step=step['step'],epoch=state['epoch'],complete=world['skills_snapshot_complete'],
            skills=world['skills']))
    return result


def build(source_dir,root_image,client=CLIENT,client_asm=CLIENT_ASM):
    paths = dict(client=client,client_asm=client_asm,
                 server=source_dir/'ZoneServer',server_asm=source_dir/'ZoneServer.asm')
    blobs = {k:p.read_bytes() for k,p in paths.items()}
    for key,blob in blobs.items():
        require(sha(blob)==HASHES[key],key+' source pin')
    tables = static_files(root_image)
    pins = json.loads((ROOT/'docs/evidence/t894-pet-skill-source/source.json').read_bytes())['table_sha256']
    pins = {k:pins[k] for k in tables}
    require({k:sha(v) for k,v in tables.items()}==pins,'Original table pins')
    parse = decoder(); rows = []
    for skill,(offset,values) in DATA.items():
        raw = tables['s_SkillData.MYD'][offset:offset+16]
        at = PROPERTIES[skill]; prop = tables['s_SkillProperty.MYD'][at:at+44]
        require(list(struct.unpack('<6BHII',raw))==[255,*values],'Original data')
        rows.append(dict(skill=skill,data=dict(zip(FIELDS,values)),property=parse(prop),
            data_source=dict(offset=offset,hex=raw.hex(),sha256=sha(raw)),
            property_source=dict(offset=at,hex=prop.hex(),sha256=sha(prop))))
    scripts = []
    for name in ('skillinfo.sct','spl242.sct','spl252.sct'):
        raw = (client.parent/'data/script'/name).read_bytes()
        lines = crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
        if name=='skillinfo.sct':
            lines = [l for l in lines if l.split() and l.split()[0] in ('9','10','23','24')]
        scripts.append(dict(name=name,sha256=sha(raw),lines=lines))
    asms = {}
    for source in ('client','server'):
        asms[source] = []
        for line in blobs[source+'_asm'].decode().splitlines():
            match = re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
            if match: asms[source].append((int(match[1],16),line))
    windows = []
    for source,label,start,end in WINDOWS:
        raw = virtual_read(blobs[source],start,end-start)
        windows.append(dict(source=source,label=label,va=hex(start),end_exclusive=hex(end),
            hex=raw.hex(),sha256=sha(raw),
            disassembly=[line for va,line in asms[source] if start<=va<end]))
    return dict(task='T933',baseline='f90394d7',offline_only=True,live_verified=False,
        current_configuration_verified=False,source_sha256={k:sha(b) for k,b in blobs.items()},
        table_sha256=pins,references=[dict(path=p,sha256=sha((ROOT/p).read_bytes()))
        for p in (HISTORY,DECODER)],history=history_projection(),rows=rows,scripts=scripts,windows=windows)


def check(a):
    require(a['offline_only'] is True and a['live_verified'] is False
            and a['current_configuration_verified'] is False,'Evidence scope')
    require(a['source_sha256']==HASHES,'Source fingerprints')
    for ref in a['references']:
        require(sha((ROOT/ref['path']).read_bytes())==ref['sha256'],'Reference drift')
    require(a['history']==history_projection(),'Historical projection drift')
    for row in a['history']:
        require(row['complete'] is True and len(row['skills'])==18,'Complete learned list')
        skills = {s['skill']:s['level'] for s in row['skills']}
        require(9 not in skills and 10 not in skills and skills[23]==skills[24]==3,
                'Learned IDs are23/24, not9/10')
    parse = decoder()
    require([r['skill'] for r in a['rows']]==list(DATA),'Exact row scope')
    for row in a['rows']:
        skill = row['skill']
        for key in ('data_source','property_source'):
            require(sha(bytes.fromhex(row[key]['hex']))==row[key]['sha256'],'Row byte integrity')
        require(row['data_source']['offset']==DATA[skill][0]
                and row['property_source']['offset']==PROPERTIES[skill],'Exact row offset')
        require(list(struct.unpack('<6BHII',bytes.fromhex(row['data_source']['hex'])))
                ==[255,*DATA[skill][1]],'Exact data values')
        require(row['data']==dict(zip(FIELDS,DATA[skill][1])),'Data projection drift')
        require(row['property']==parse(bytes.fromhex(row['property_source']['hex'])),
                'Property projection drift')
    by_skill = {r['skill']:r for r in a['rows']}
    for skill,name,effect in ((23,'施毒术',8),(24,'火毒术',9)):
        prop = by_skill[skill]['property']
        require((prop['name'],prop['targetClass'],prop['pkTargetClass'],
            prop['targetRangeClass'],prop['positiveEffect'],prop['effectIndex'],
            prop['effectingStat'],prop['maxLevel'])==
            (name,'t0000000','t0001110',0,0,effect,0,3),'Poison target scope')
    require(len(a['windows'])==len(WINDOWS),'Finite windows')
    for w,(source,label,start,end) in zip(a['windows'],WINDOWS):
        raw = bytes.fromhex(w['hex'])
        require((w['source'],w['label'],w['va'],w['end_exclusive'])==
                (source,label,hex(start),hex(end)),'Window identity')
        require(len(raw)==end-start and sha(raw)==w['sha256'],'Window integrity')
    raw = bytes.fromhex(next(w for w in a['windows'] if w['label']=='ratio constants')['hex'])
    require(struct.unpack('<4f',raw)==(0.009999999776482582,0.03999999910593033,
            0.004999999888241291,0.02500000037252903),'Ratio constants')
    require([s['name'] for s in a['scripts']]==['skillinfo.sct','spl242.sct','spl252.sct'],'Script scope')
    require(a['scripts'][0]['sha256']=='ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899','Catalog pin')
    require([l.split()[1] for l in a['scripts'][0]['lines']]==['虚弱术','束缚术','施毒术','火毒术'],'Skill names')
    return dict(task='T933',archived_windows=len(WINDOWS),historical_lists=3,
        original_sources_verified=False,current_configuration_verified=False,live_verified=False,
        skill=23,level=3,monster_target_allowed=False,
        implementation_gate='Second owned eligible PK target and private identity required')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',action='store_true')
    parser.add_argument('--source-dir',type=Path,default=ROOT/'var/research-sources')
    parser.add_argument('--root-image',type=Path,default=Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
    parser.add_argument('--client',type=Path,default=CLIENT)
    parser.add_argument('--client-asm',type=Path,default=CLIENT_ASM)
    args = parser.parse_args()
    if args.sources:
        a = build(args.source_dir,args.root_image,args.client,args.client_asm)
        check(a)
        print(json.dumps(a,ensure_ascii=False,indent=2))
    else:
        print(json.dumps(check(json.loads(ARCHIVE.read_bytes())),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()

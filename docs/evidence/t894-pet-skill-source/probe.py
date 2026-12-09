#!/usr/bin/env python3
"""T894 bounded offline originals/archive verifier. Never SQL/network/game IO.

--sources reproduces source.json on stdout using exactly pinned originals.
Default checks archived windows, scoped property decoding and synthetic codecs.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, SERVER, SERVER_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from research_hp_item import RawExt, ROOT_IMAGE
from research_core_save import SOURCES as CORE_SOURCES
from protocol import crypt, TABLE
from skill_cast import skill_alarm
sha = lambda b: hashlib.sha256(b).hexdigest()
HERE = Path(__file__).resolve().parent
FIELDS = [('skillIndex',1),('name',0),('targetClass',0),('pkTargetClass',0),
          ('targetRangeClass',1),('positiveEffect',1),('effectIndex',1),
          ('effectingStat',1),('maxLevel',1),('upgradeType',1),
          ('rquireUpdateType',1),('learningGold',4),('learningSP',2)]
EXPECTED = dict(skillIndex=20,name='虚弱术',targetClass='t0000001',pkTargetClass='t0001111',
                targetRangeClass=0,positiveEffect=0,effectIndex=6,effectingStat=10,
                maxLevel=7,upgradeType=1,rquireUpdateType=0,learningGold=10,learningSP=0)
# Only fixed header-3 blocks and this exact original schema; not a MyISAM recovery utility.
def property_row(raw):
    if len(raw)<7 or raw[0]!=3: raise ValueError('Scoped block header')
    size=int.from_bytes(raw[1:3],'big'); spare=raw[3]
    if 4+size+spare!=len(raw) or any(raw[4+size:]): raise ValueError('Scoped block length/padding')
    mask=int.from_bytes(raw[4:6],'little')
    if mask>>10: raise ValueError('Unknown integer zero mask')
    at=6; bit=0; out={}
    for name,width in FIELDS:
        if width:
            if mask & (1<<bit): out[name]=0
            else:
                if at+width>4+size: raise ValueError('Truncated integer')
                out[name]=int.from_bytes(raw[at:at+width],'little');at+=width
            bit+=1
        else:
            if at>=4+size: raise ValueError('Truncated string')
            length=raw[at];at+=1
            if not 0<length<=20 or at+length>4+size: raise ValueError('String bounds')
            out[name]=raw[at:at+length].decode('utf8');at+=length
    if at!=4+size: raise ValueError('Unused data')
    return out

def static_member(fs,name):
    assert name in ('s_monster.MYD','s_monster.frm')
    inode=2
    for part in ('var','lib','mysql','S_Data',name):
        b=fs.content(inode);at=0
        while at<len(b):
            child,size,length,_=struct.unpack_from('<IHBB',b,at)
            assert size>=8 and at+size<=len(b)
            if child and b[at+8:at+8+length]==part.encode(): inode=child;break
            at+=size
        else: raise ValueError('Missing static member')
    return fs.content(inode)

SPECS=[
 ('server','race field numbered2 loader',0x8081aa6,0x8081ac6),
 ('server','pocket load uses race current level override0',0x806198c,0x80619cd),
 ('server','new core derives skill',0x809a02f,0x809a070),
 ('server','pet growth recalculates skill',0x8099bbb,0x8099c09),
 ('server','race and level skill derivation',0x807ab70,0x807acb0),
 ('server','race jump table',0x812b98c,0x812b9ac),
 ('server','first available auto skill index',0x8091e50,0x8091e94),
 ('server','pet skill level selected by skill index',0x807a697,0x807a6c5),
 ('server','pet use skill call and failure99',0x8094040,0x809418b),
 ('server','pet use monster validity',0x8094294,0x80942dd),
 ('server','auto separate driver entry',0x8092538,0x8092594),
 ('server','auto random entry separate from98',0x80942e0,0x809438d),
 ('server','pet preconditions MP and own cooldown',0x80944d0,0x8094563),
 ('server','pet shared cooldown before formula',0x807c2c0,0x807c397),
 ('server','pet MP decrement and async stat11',0x807c677,0x807c72e),
 ('server','pet BD setter and cap',0x80931c0,0x8093296),
 ('server','single target zero duration still writes effect6',0x807cbfd,0x807cde9),
 ('server','effect storage including expiry at current tick',0x807acb0,0x807ae68),
 ('server','single success99 and9A',0x807c741,0x807c885),
 ('server','named pet20 formula dispatch',0x804d280,0x804d854),
 ('server','numbered property fields4to12',0x8083e74,0x8083f7f),
 ('server','98 dispatch including target identity',0x80dfee0,0x80e00b5),
 ('client','manual pet98 encoder',0x41b6e1,0x41b7a4),
 ('client','pet target selection skill and level',0x4333cb,0x433438),
 ('client','pet99 level calculation and cooldown',0x4040de,0x404177),
]

def build():
    paths={'client':CLIENT,'server':SERVER,'client_asm':CLIENT_ASM,'server_asm':SERVER_ASM}
    blobs={k:p.read_bytes() for k,p in paths.items()}
    for k,b in blobs.items(): assert sha(b)==HASHES[k],k
    windows=[]
    for kind,label,start,end in SPECS:
        raw=virtual_read(blobs[kind],start,end-start);lines=[]
        for line in blobs[kind+'_asm'].decode().splitlines():
            m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
            if m and start<=int(m[1],16)<end: lines.append(line)
        windows.append(dict(source=kind,label=label,va=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),disassembly=lines))
    # Reuse exactly the already interpreted common distance/random/99/9A bytes.
    refs=[]
    for rel in ['docs/research/skill-basics.md','docs/evidence/t875-area-damage-source/source.json']:
        p=ROOT/rel;refs.append(dict(path=rel,sha256=sha(p.read_bytes())))
    old=json.loads((ROOT/'docs/research/skill-basics.md').read_text().split('<!-- T045-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    for a in old['anchors']:
        assert virtual_read(blobs[a['source']],int(a['va'],16),len(bytes.fromhex(a['hex']))).hex()==a['hex']
    reused=json.loads((ROOT/'docs/evidence/t875-area-damage-source/source.json').read_bytes())
    for w in reused['windows']:
        if w['label'] not in ('common formula random result and u16 output','kind4 damage return is supplied amount','mob HP subtraction and death before return'): continue
        raw=virtual_read(blobs[w['source']],int(w['va'],16),len(bytes.fromhex(w['hex'])))
        assert raw.hex()==w['hex'] and sha(raw)==w['sha256']
        windows.append(w)
    tables=static_files(ROOT_IMAGE)
    for n,b in tables.items(): assert sha(b)==old['table_sha256'][n]
    fs=RawExt(ROOT_IMAGE)
    try:
        for n in ('s_monster.MYD','s_monster.frm'):
            tables[n]=static_member(fs,n)
            assert sha(tables[n])==CORE_SOURCES['/var/lib/mysql/S_Data/'+n]['sha256']
    finally: fs.f.close()
    rows=[]
    for resource,offset in [(269,18340),(208,11891),(341,25991),(327,24487),(278,19288)]:
        b=tables['s_monster.MYD'];at=offset;v=[]
        for _ in range(12):
            length=b[at];assert 0<length<=80
            v.append(b[at+1:at+1+length].decode('gb18030'));at+=1+length
        assert int(v[0])==resource
        raw=b[offset:at];rows.append(dict(resource=resource,offset=offset,hex=raw.hex(),sha256=sha(raw),values=v))
    blocks=[]
    for offset,size in [(492,52),(544,48),(856,44)]:
        raw=tables['s_SkillProperty.MYD'][offset:offset+size]
        blocks.append(dict(offset=offset,hex=raw.hex(),sha256=sha(raw),decoded=property_row(raw)))
    assert blocks[-1]['decoded']==EXPECTED
    for b,task in zip(blocks[:2],('t859-area-heal-source','t875-area-damage-source')):
        a=json.loads((ROOT/'docs/evidence'/task/'source.json').read_bytes())
        assert all(b['decoded'][k]==v for k,v in a['property_candidate'].items())
    frm=tables['s_SkillProperty.frm'];at=frm.rfind(b'\xffskillIndex\xff')
    schema=frm[at-13*17:]
    names=schema[13*17:].rstrip(b'\x00').split(b'\xff')[1:-1]
    assert names==[n.encode() for n,_ in FIELDS]
    assert [schema[i*17+13] for i,(_,w) in enumerate(FIELDS) if w]==[1]*8+[3,2]
    data=tables['s_SkillData.MYD'][1680:1696]
    assert list(struct.unpack('<6BHII',data))==[255,20,2,10,8,0,14,0,5000]
    scripts={}
    for n in ('skillinfo','monster','h003','h008'):
        p=CLIENT.parent/'data/script'/f'{n}.sct';raw=p.read_bytes()
        lines=crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
        if n=='skillinfo':lines=[l for l in lines if l.split() and l.split()[0] in ('15','18','20','21')]
        elif n=='monster':lines=[l for l in lines if l.split() and l.split()[0] in ('208','269','278','327','341')]
        scripts[n]=dict(sha256=sha(raw),lines=lines)
    p=ROOT/'docs/evidence/t891-equipment-root/finish/report.json';report=json.loads(p.read_bytes())
    pets=report['initial_assets']['pets']; assert len(pets)==6
    return dict(task='T894',offline_only=True,live_verified=False,current_configuration_verified=False,
        sources={k:dict(path=str(paths[k]),sha256=sha(b)) for k,b in blobs.items()},reused_evidence=refs,
        table_sha256={k:sha(b) for k,b in tables.items()},monster_prefixes=rows,
        property_blocks=blocks,property_schema=dict(offset=at-13*17,hex=schema.hex(),sha256=sha(schema)),
        data_row=dict(offset=1680,hex=data.hex(),sha256=sha(data),values=list(struct.unpack('<6BHII',data))),
        scripts=scripts,historical_pets=dict(path=str(p.relative_to(ROOT)),sha256=sha(p.read_bytes()),records=pets),windows=windows)

def check(a):
    for w in a['windows']:
        assert sha(bytes.fromhex(w['hex']))==w['sha256']
    for key in ('property_schema','data_row'):
        assert sha(bytes.fromhex(a[key]['hex']))==a[key]['sha256']
    for row in a['monster_prefixes']:
        assert sha(bytes.fromhex(row['hex']))==row['sha256']
    for row in a['property_blocks']:
        raw=bytes.fromhex(row['hex']);assert sha(raw)==row['sha256'];assert property_row(raw)==row['decoded']
    assert a['property_blocks'][-1]['decoded']==EXPECTED
    assert list(struct.unpack('<6BHII',bytes.fromhex(a['data_row']['hex'])))==[255,20,2,10,8,0,14,0,5000]
    race_skill=(19,20,14,17,16,18,21,15)
    races={r['resource']:int(r['values'][2]) for r in a['monster_prefixes']}
    candidates=[]
    for key,p in a['historical_pets']['records'].items():
        skill=race_skill[races[p['resource']]];level=min(p['level']//15+1,7)
        candidates.append(dict(pocket=key,resource=p['resource'],pet_level=p['level'],skill=skill,level=level))
    assert [(p['skill'],p['level']) for p in candidates]==[(20,2),(20,2),(21,3),(15,3),(18,3),(20,2)]
    # Exact machine arithmetic for the only supported local pet-level domain.
    assert all((((v*0x8889)>>16)>>3)==v//15 for v in range(201))
    malformed=0;good=bytes.fromhex(a['property_blocks'][-1]['hex'])
    for b in [good[:i] for i in range(len(good))]+[good+b'\0',good[:4]+b'\xff\xff'+good[6:]]:
        try: property_row(b)
        except (ValueError,UnicodeError): malformed+=1
        else: raise AssertionError('Accepted malformed scoped block')
    vectors=[]
    for caster in range(3):
        # Synthetic owner is zero, only monster target4; never sent.
        request=struct.pack('<BBBBHIB',0x98,caster,20,4,37,0,0)
        assert len(request)==11 and request[1]==caster
        alarm=struct.pack('<BHBHH',0x99,(caster<<13)|(4<<10)|37,1,20,123)
        decoded=skill_alarm(alarm)
        assert decoded==dict(caster_kind=caster,target_kind=4,target_id=37,raw_result=1,skill=20)
        vectors.append(dict(request=request.hex(),alarm=alarm.hex(),decoded=decoded))
    return dict(status='PASS',source_mode='archive-only',candidates=candidates,property20=EXPECTED,
                malformed_property_rejections=malformed,synthetic_only=vectors,
                live_verified=False,current_configuration_verified=False)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--sources',action='store_true');args=ap.parse_args()
    if args.sources:
        a=build();check(a);print(json.dumps(a,ensure_ascii=False,indent=2))
    else:
        print(json.dumps(check(json.loads((HERE/'source.json').read_bytes())),ensure_ascii=False,indent=2))

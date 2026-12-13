"""Rebuild the original-feature join and inspect static 1707 ELF calls, never executing them."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'b'))
from schema import read,tab

def rows(file):
    with file.open() as handle:
        return list(csv.DictReader(handle,delimiter='\t'))

def ids(spec):
    if spec=='-':
        return
    for token in spec.split(','):
        lo,*hi=token[1:].split('-')
        for i in range(int(lo),int(hi[0] if hi else lo)+1):
            yield f'{token[0]}{i:02}'

# Only claims with a directly traceable, bounded observation are counted here.
VERIFIED={
'B13':'主人普通攻击有历史击杀样本，WEB:C05',
'B14':'单宠独战有实际成长及召回记录，WEB:C05',
'B32':'角色收到累计经验与升级，WEB:C01',
'B46':'自用回避有扣魔与效果起止，WEB:C06',
'B56':'群体昏迷一级实测单目标，WEB:C04b',
'B57':'群疗二级实测四行，恢复回退另列，WEB:C04c',
'B58':'爆裂火焰二级实测一行，WEB:C04d',
'B78':'自然核心转入口袋并恢复，WEB:D01',
'B81':'口袋整只移空槽，WEB:D03',
'B82':'口袋整只交换，WEB:D03',
'B96':'普通宠入库所选序号连续，WEB:E10-P',
'B97':'普通宠取回所选序号连续，WEB:E10-P',
'B103':'3709穿入空槽，WEB:D11',
'B104':'3709脱下回包，WEB:D11',
'B111':'一次成功产物269，WEB:D08',
'B112':'有随机失败及独立重登样本，WEB:D08',
'K03':'整堆移动到空槽，WEB:E03',
'K04':'不同普通单件交换，WEB:E03',
'K05':'普通319拆量有双槽记录，WEB:E04',
'K06':'普通319合量有双槽记录，WEB:E04',
'K08':'三种珠子新增槽，WEB:E02',
'K09':'3704满值仍消耗，WEB:E05',
'K15':'806同色仍消耗，WEB:E05a',
'K25':'5904普通出售，WEB:E09',
'K27':'5904普通存取，WEB:E10',
'K28':'普通宠存取，WEB:E10-P',
'W45':'任务1实际领取，WEB:F02',
'W46':'三种珠子自然取得，WEB:E02',
'W47':'任务1完成时金币及三珠不变，WEB:F04',
'W48':'任务2领取扣三珠，WEB:F04-2',
'W49':'恢复之叶实得，WEB:F04-2',
'W50':'任务2交付扣叶，WEB:F04-2',
}
UNKNOWN=set(ids('V14-16,I15,I45,I49,I96,I107-112,K07,K31-32,K34-36,K38,B92,B99-102,B114,B116,W38'))
def build():
    catalog={}
    sources=[]
    for path in sorted((ROOT/'docs/original-client/systems').glob('*.tsv')):
        entries=rows(path)
        src='REPO:'+str(path.relative_to(ROOT))
        sources.append(dict(source=src,rows=len(entries),sha256=sha256(path.read_bytes()).hexdigest()))
        for i,r in enumerate(entries,2):
            assert r['id'] not in catalog
            catalog[r['id']]=(src+'#L'+str(i),r)
    assert len(catalog)==352 and (UNKNOWN|set(VERIFIED))<=catalog.keys()
    features=(ROOT/'docs/FEATURES.md').read_text()
    anchors={'Z':set(),'M':set()}
    seen=set()
    joined=[]
    rules=rows(HERE/'mechanisms.tsv')
    assert len(set(r['id'] for r in rules))==len(rules)
    for rule in rules:
        assert all(rule.values())
        for ref in rule['evidence'].split(';'):
            kind,sep,keys=ref.partition(':')
            if not sep:
                assert (ROOT/ref).is_file(),ref
            elif kind=='WEB':
                for k in keys.split(','):
                    assert '|'+k+' ' in features,k
            else:
                anchors[kind].update(keys.split(','))
        for k in ids(rule['features']):
            assert k not in seen,k
            seen.add(k)
            src,row=catalog[k]
            client=rule['owner']=='web'
            status='excluded' if client else 'verified' if k in VERIFIED else 'unknown' if k in UNKNOWN else 'partial'
            claim=VERIFIED.get(k,'仅呈现或本地操作' if client else '未证服务端具体行为' if k in UNKNOWN else '关联依据及边界见机制行与原目录')
            if k in VERIFIED:
                assert '|'+claim.split('WEB:')[1]+' ' in features
            joined.append(dict(id=k,source=src,status=status,mechanism=rule['id'],owner=rule['owner'],
                               name=row['name'],claim=claim,limit=row['gap'],check=row['check']))
    assert seen==catalog.keys(),catalog.keys()-seen
    print(len(rules),'mechanisms',len(joined),'features',dict(Counter(r['status'] for r in joined)))
    return sorted(joined,key=lambda r:(r['id'][0],int(r['id'][1:]))),sources,anchors

def trace(anchors):
    programs={r['id']:r for r in rows(HERE.parent/'b/programs.tsv')}
    calls=[]
    for kind,p in [('Z','zs1'),('M','gms')]:
        program=programs[p]
        raw=read('cat '+program['source'].split(':',1)[1])
        assert sha256(raw).hexdigest()==program['sha256']
        asm=subprocess.check_output(['/usr/bin/objdump','-d','-C','--no-show-raw-insn','-'],input=raw).decode('ascii','replace')
        functions={m[1]:(m[2].split('(')[0],m[3]) for m in re.finditer(r'^([a-f0-9]+) <(.+?)>:\n((?:[ ].*\n)+)',asm,re.M)}
        if kind=='Z':
            assert struct.unpack_from('<f',raw,0xe3da8)[0]==2**-31
            for address,token in [('807fd28','0x812bda8'),('8090746','0x66666667'),('8090764','0xffff'),
                                  ('8091695','negl'),('80aa53f','ja'),('80aa72d','ja'),('80ba795','ja'),
                                  ('80c47ab','-0x8'),('80c47c6','-0x8'),('80c47e0','jg'),
                                  ('80613ce','0xcccccccd'),('806a0c9','0xcccccccd'),
                                  ('8078460','Q_GetItemCount'),('80a57b3','0xc80'),
                                  ('80a57bb','0x18abc'),('80a57ce','0x18ad0'),
                                  ('8091c72','0x428'),('80c9500','0x1f4')]:
                assert re.search('^ '+address+':.*'+token,asm,re.M)
            anchors[kind].update(('08090680','08090a90','08091640','0807fd00'))
        for address in sorted(anchors[kind]):
            name,body=functions[address]
            offsets=[]
            for m in re.finditer(r'^ +(\w+):\s+(calll|jmp)\s+0x(\w+) <([^\n(>]+)',body,re.M):
                target=m[4]
                if '@plt' in target and not target.startswith(('rand','time','localtime')):
                    continue
                if target.startswith(('XPACKET::','noop','_Z','std::','CLogManager::')) or target==name or '+' in target:
                    continue
                offsets.append(f'{m[1]}={target}')
            calls.append(dict(id=kind+':'+address,source=program['source'],status='verified',
                              function=name,calls=','.join(offsets)))
    print(len(calls),'entry points')
    return calls

def damage(a,b,roll,dice):
    """GetDamage only, using u16 array indices. Caller supplies deterministic rolls."""
    d=a[4]-b[4]
    n=next(n for top,n in [(-10,-4),(-8,-3),(-6,-2),(-4,-1),(2,0),(4,1),(65535,2)] if d<=top)
    assert 0<=roll<=a[8] and len(dice)==abs(n) and all(x in (1,2) for x in dice)
    value=a[7]+roll+int((a[1]*2+a[3]//2-b[3])/5)+sum(dice)*(-1 if n<0 else 1)
    return max(1,min(65535,value))

def check_math():
    for d,n in [(-10,-4),(-9,-3),(-8,-3),(-7,-2),(-6,-2),(-5,-1),(-4,-1),(-3,0),(2,0),(3,1),(4,1),(5,2)]:
        assert damage([0,5,0,5,10+d,0,0,50,3],[0,0,0,16,10],2,[2]*abs(n))==52+n*2
    assert damage([0]*9,[0,0,0,65535,0],0,[])==1
    assert damage([65535]*9,[65535]*5,65535,[])==65535

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--offline',action='store_true',help='skip image and objdump')
    args=parser.parse_args()
    check_math()
    joined,sources,anchors=build()
    output={'features':joined,'sources':sources}
    if not args.offline:
        output['calls']=trace(anchors)
    else:
        archived={r['id'] for r in rows(HERE/'calls.tsv')}
        assert all(k+':'+addr in archived for k in anchors for addr in anchors[k])
    for stem,data in output.items():
        path=HERE/(stem+'.tsv')
        if args.write:
            path.write_text(tab(data))
        else:
            assert path.read_text()==tab(data),stem

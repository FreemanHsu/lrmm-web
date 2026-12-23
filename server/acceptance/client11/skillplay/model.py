"""Offline v0.10 expectations. No candidate or mutable state access."""
from pathlib import Path
import csv
import re

ROOT=Path(__file__).resolve().parents[4]
ASSIGN=[
    ('B',1,180,'094','heal focus bite weaken purge cleave twin_slash whirlwind'),
    ('C',1,200,'245','chorus pet_mend sanctuary stun fireball siphon palm_strike'),
    ('C',0,180,'094','pet_shell guard snare rupture nova pierce frost_arrow countershot'),
    ('A',1,180,'094','renewal barrier rally silence pet_flame tide comet'),
]
CAREERS=['cleave','siphon','pierce','renewal']
ULTIMATE=['whirlwind','sanctuary','countershot','comet']


def catalog():
    with (ROOT/'server/world/v010/skills/skills.tsv').open() as f:
        extra={r['key']:r for r in csv.DictReader(f,delimiter='\t')}
    assert len(extra)==18
    rows={}
    for file in ('skills.go','advanced_data.go'):
        text=(ROOT/'server/internal/combat'/file).read_text()
        for key,name,mp,reach,cd,enemy,pet in re.findall(
            r'\{"(\w+)", "([^"]+)", "[^"]+", (\d+), (\d+), (\d+), (true|false), (true|false)\}',text):
            template,levels,fees=-1,[1,2,3],[10,20,30]
            if key in CAREERS:
                template,levels,fees=CAREERS.index(key),[21,60,120],[200,600,1200]
            if key in extra:
                row=extra[key]
                template=int(row['template'])
                levels=list(map(int,row['levels'].split(',')))
                fees=[i*int(row['base_gp']) for i in (1,2,3)]
                assert [name,mp,reach,cd]==[row[k] for k in ('name','mp','reach','cooldown_ms')]
                assert (pet=='true')==('pet' in row['target']) and (enemy=='true')==('enemy' in row['target'])
            rows[key]=dict(key=key,name=name,mp=int(mp),range=int(reach),cooldown_ms=int(cd),
                           enemy=enemy=='true',pet=pet=='true',template=template,levels=levels,fees=fees)
    keys=[key for *_,group in ASSIGN for key in group.split()]
    assert len(keys)==len(rows)==30 and set(keys)==rows.keys()
    for i,(_,_,lv,_,group) in enumerate(ASSIGN):
        assert all(rows[key]['template'] in (-1,i) and rows[key]['levels'][0]<=lv for key in group.split())
        assert sum(sum(rows[key]['fees']) for key in group.split())<25000
    return rows


def references():
    with (ROOT/'server/acceptance/client11/fixtures/review/review.tsv').open() as f:
        return {r['id']:dict(name=r['name'],expected=r['expected'],check=r['check'],
                            publication=r['publication'],scope=r['static_scope'])
                for r in csv.DictReader(f,delimiter='\t')
                if r['id'].startswith('B') and 33<=int(r['id'][1:])<=85}


def validate_menu(rows,template,expect):
    actual={r['key']:r for r in rows}
    assert len(rows)==len(actual) and actual.keys()=={k for k,r in expect.items() if r['template'] in (-1,template)}
    for k,r in actual.items():
        e=expect[k]
        assert all(r[f]==e[f] for f in ('name','mp','range','cooldown_ms','enemy','pet')),k
        rank=r['level']
        assert 0<=rank<=3 and r['max_level']==3
        assert r['required_level']==(e['levels']+[0])[rank]
        assert r['cost']==(e['fees']+[0])[rank]
    return actual


def debit(before,after,payer,amount):
    want=dict(before)
    want[payer]-=amount
    assert want==after,(before,after,payer,amount)


def classify(row,text):
    if '中断' in text:
        return 'interrupted'
    if row['key']=='weaken' and '陷入虚弱' in text:
        return 'reported'
    if row['name'] not in text or '正在施放' in text:
        return 'unresolved'
    if '落空' in text:
        return 'miss'
    if '抵挡了'+row['name'] in text:
        return 'resisted'
    if not row['enemy'] and '+0 HP' in text and not re.search(r'\+[1-9]\d* HP',text):
        return 'zero-heal'
    return 'reported'

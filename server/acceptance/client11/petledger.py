"""Reconcile the sealed natural Lv50 team's growth against the later withdrawal dump.

No database connection. pg_restore only emits one COPY table to a private pipe.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

from .lab import LAB, ROOT, PINS, digest, owned, restricted_env
from .restart import checks, linked, verify as restart
from server.acceptance.v010.web_audit.web_audit import curve

DUMP='535cdb5cf0dd3476c8b99f00d8bc6656f37d5292366529d7c5a8b0e3bf087132'
SEAL='804ca5caf206d354f584f6ba6f92d8f73bb4bd2e66a6bf066d3a5b1d91b56bd1'


def audit():
    if not __debug__:
        raise RuntimeError('run with assertions')
    sample=ROOT/'var/client11/progression-df0_wnlp'
    seal=owned(sample/'seal.json',private=True)
    final=owned(sample/'final.json',private=True)
    assert digest(seal)==SEAL and digest(final)==json.loads(seal.read_bytes())['final.json']
    assets=json.loads(final.read_bytes())['assets']
    assert assets['hero']['level']==50 and assets['version']==93769
    dump=owned(LAB/'restore2/var/s1/candidate/backups/b-20261218T103210Z-0b098593ed057ce0/database.dump',private=True)
    assert digest(dump)==DUMP
    display(reconcile(assets, extract(dump)))


def extract(dump):
    return subprocess.check_output(['/opt/homebrew/opt/postgresql@17/bin/pg_restore','--data-only',
        '--table=pet_ledger','-f','-',dump],env=restricted_env(),timeout=90).decode()


def reconcile(assets, raw, strict=False):
    team=[p for p in assets['pets'] if p['place']=='team']
    pets={p['id']:p for p in team}
    assert len(team)==len(pets)==len({p['slot'] for p in team})==3
    if strict:
        assert {p['slot'] for p in team}=={0,1,2} and all(p['hp']>0 for p in team)
        assert type(assets['version']) is int and assets['version']>0
    thresholds=curve(ROOT/'server/internal/combat/catalog.go')
    head='COPY public.pet_ledger (character_id, version, pet_id, prior, current_state) FROM stdin;\n'
    assert raw.count(head)==1
    data,stop,_=raw.split(head)[1].partition('\n\\.\n')
    assert stop
    grouped=defaultdict(list)
    for line in data.splitlines():
        cid,version,uid,prior,now=line.split('\t')
        if cid!=str(assets['hero']['id']) or uid not in pets or int(version)>assets['version']:
            continue
        assert '\\' not in now and (prior==r'\N' or '\\' not in prior)
        grouped[uid].append((int(version),None if prior==r'\N' else json.loads(prior),json.loads(now)))
    assert set(grouped)==set(pets)
    for uid,pet in sorted(pets.items(),key=lambda e:e[1]['slot']):
        last=None
        levels=[]
        v=0
        grouped[uid].sort(key=lambda r:r[0])
        for version,before,after in grouped[uid]:
            assert v<version and last==before
            assert all(after[k]==pet[k] for k in ('id','kind','bonus'))
            if strict:
                assert after.get('iv',0)==pet.get('iv',0)
                level,xp=after['level'],after['xp']
                assert type(level) is type(xp) is int and 1<=level<=200
                if level==200:
                    assert xp==0
                else:
                    cost=max(10*level,(thresholds[level]-thresholds[level-1]+7)//8)
                    assert 0<=xp<cost
                slots={'pocket':20,'team':3,'vault':80}
                assert after['place'] in slots and 0<=after['slot']<slots[after['place']]
                assert 0<=after['hp']<=after['max_hp'] and after['max_hp']>0
                assert 0<=after['mp']<=after['max_mp']
            else:
                assert after['iv']==pet['iv']
            if last:
                assert (after['level'],after['xp'])>=(last['level'],last['xp'])
            if not last or last['level']!=after['level']:
                levels.append(after['level'])
            v,last=version,after
        assert len(levels)>1 and levels==list(range(levels[0],pet['level']+1))
        assert all(pet[k]==value for k,value in last.items())
        assert pet['effective_level']==min(assets['hero']['level']+2,pet['level'])
    return pets,grouped


def display(history):
    pets,grouped=history
    for uid,pet in sorted(pets.items(),key=lambda e:e[1]['slot']):
        first=grouped[uid][0][2]['level']
        print({k:pet.get(k,0) for k in ('slot','kind','iv','level','effective_level','xp','max_hp','max_mp')},
              dict(first=first,levels=pet['level']-first+1,changes=len(grouped[uid])))


def backup(folder, source, target, system_id, rules):
    checks.directory(folder,LAB,'rehearsal')
    report=checks.read(folder,'result')
    assert (report['source'],report['target'])==(source,target)
    marker=checks.read(LAB,target+'-source')
    assert marker=={k:report[k] for k in ('source','archive','sha256','system_id','package')}
    stages={k:restart.load(folder,k) for k in ('before','drained','closed','adopted','fallback')}
    meta=dict(installation=str(LAB/source),system_id=system_id,package=PINS['rc7'])
    match=restart.match_backup if source=='rc7' else restart.match_withdraw
    match(meta,report,stages['before'],stages)
    assert report['totals']['rules_digest']==rules
    linked.archive(marker,rules,report['totals'])
    dump=LAB/source/'var/s1/candidate/backups'/marker['archive']/'database.dump'
    return dump,marker


def audit_rc7(sample, restore, withdrawal, seal):
    if not __debug__:
        raise RuntimeError('run with assertions')
    checks.directory(sample,ROOT/'var/client11','progression')
    assert digest(owned(sample/'seal.json',private=True))==seal
    run=checks.read(sample,'run')
    assert run['installation']==str(LAB/'rc7') and run['mode']=='lv50' and run['package']==PINS['rc7']
    result=checks.verify(sample)
    assets=checks.read(sample,'final')['assets']
    assert assets['hero']['level']==result['level']==50 and assets['hero']['id']==result['cid']
    assert assets['version']==result['version']>0
    first,a=backup(restore,'rc7','restore3',run['system_id'],run['rules_digest'])
    second,b=backup(withdrawal,'restore3','withdraw3',a['system_id'],run['rules_digest'])
    assert b['system_id']!=run['system_id'] and a['sha256']!=b['sha256']
    history=reconcile(assets,extract(first),strict=True)
    assert history==reconcile(assets,extract(second),strict=True)
    print(dict(version=result['version'],seal=seal,restore=a['sha256'],withdrawal=b['sha256']))
    display(history)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='candidate')
    commands.add_parser('rc6')
    rc7=commands.add_parser('rc7')
    for name in ('sample','restore','withdrawal'):
        rc7.add_argument('--'+name,type=Path,required=True)
    rc7.add_argument('--seal',required=True)
    args=parser.parse_args()
    if args.candidate=='rc7':
        audit_rc7(args.sample,args.restore,args.withdrawal,args.seal)
    else:
        audit()


if __name__=='__main__':
    main()

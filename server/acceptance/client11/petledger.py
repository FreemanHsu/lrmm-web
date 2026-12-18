"""Reconcile the sealed natural Lv50 team's growth against the later withdrawal dump.

No database connection. pg_restore only emits one COPY table to a private pipe.
"""
from collections import defaultdict
import json
from pathlib import Path
import subprocess

from .lab import LAB, ROOT, digest, owned, restricted_env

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
    pets={p['id']:p for p in assets['pets'] if p['place']=='team'}
    assert len(pets)==3
    dump=owned(LAB/'restore2/var/s1/candidate/backups/b-20261218T103210Z-0b098593ed057ce0/database.dump',private=True)
    assert digest(dump)==DUMP
    raw=subprocess.check_output(['/opt/homebrew/opt/postgresql@17/bin/pg_restore','--data-only',
        '--table=pet_ledger','-f','-',dump],env=restricted_env(),timeout=90).decode()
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
        for version,before,after in sorted(grouped[uid],key=lambda r:r[0]):
            assert v<version and last==before
            assert all(after[k]==pet[k] for k in ('id','kind','iv','bonus'))
            if last:
                assert (after['level'],after['xp'])>=(last['level'],last['xp'])
            if not last or last['level']!=after['level']:
                levels.append(after['level'])
            v,last=version,after
        assert len(levels)>1 and levels==list(range(levels[0],pet['level']+1))
        assert all(pet[k]==value for k,value in last.items())
        assert pet['effective_level']==min(assets['hero']['level']+2,pet['level'])
        print({k:pet[k] for k in ('slot','kind','iv','level','effective_level','xp','max_hp','max_mp')},
              dict(first=levels[0],levels=len(levels),changes=len(grouped[uid])))


if __name__=='__main__':
    audit()

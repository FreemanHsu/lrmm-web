"""Reconcile the first isolated candidate login with two idle aggregate audits.

The candidate has only this character at the two checkpoints. Later roles,
additional sign-ins and the separately measured chapter trial are excluded.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from server.acceptance.v010.audit import audit
from server.acceptance.v010.play.verify import read, rows, verify


def evidence(folder, before, after):
    result = verify(folder)
    assert result['candidate'] and result['runs']==1 and result['level']>=50
    journal = audit.read(before)
    assert journal==audit.read(after)
    assert not audit.verify(journal, ['kills','grants','core_pickups'], True)
    stats = journal['stats']
    end = read(folder,'final')
    assert stats['characters']==1 and stats['operations']==end['version']
    assert stats['party']==stats['trade']==0
    assert stats['gp_in']-stats['gp_out']==end['gp']
    assert stats['kills']==result['kills']
    xp, sales = 0, 0
    mobs,paid,money,casts = Counter(),Counter(),Counter(),Counter()
    for r in rows(folder/'events.jsonl'):
        event = r['event']
        if event=='progress':
            assert r['logins']==1 and r['streams']==1 and '队伍 ' not in r['party']
        if event=='sale':
            sales+=r['income']
        if event=='command' and not r['code']:
            casts[r['control']]+=1
        if event not in ('kill','quest'):
            continue
        xp+=r['reward']
        assert xp==r['xp']
        if event=='kill':
            mobs[r['zone']]+=1
            for k in ('gross_gp','pet_xp','revive_fee','reward'):
                money[k]+=r[k]
        elif r['state']==2:
            paid[r['quest']]+=1
    assert all(v==1 for v in paid.values()) and sum(mobs.values())==stats['kills']
    assert xp==end['xp'] and money['reward']==stats['hero_xp']
    assert money['gross_gp']==stats['combat_gp'] and money['pet_xp']==stats['pet_xp']
    assert money['revive_fee']==stats['revival_gp']==0
    assert casts['grant-gold']==1 and sales+1000+stats['combat_gp']==stats['gp_in']
    d = read(folder,'duration')
    network = list(rows(folder/'network.jsonl'))
    live = [r for r in network if r['epoch_seconds']<=d['end_epoch_seconds']]
    assert [(r['path'],r['status']) for r in live]==[
        ('/api/login',200),('/api/events',200),('/api/characters/select',202)]
    credits = [0]+[r['active'] for r in rows(folder/'activity.jsonl')]
    assert credits[-1]==result['current_login_active']
    timeline = {}
    for row in rows(folder/'levels.jsonl'):
        assert row['active']==credits[row['samples']]
        if row['level'] in (10,20,30,40,50):
            timeline[row['level']]={k:row[k] for k in ('active','wall','kills','gp','xp')}
    assert len(timeline)==5 and timeline[50]['active']>=14400
    names=['activity.jsonl','events.jsonl','levels.jsonl','network.jsonl','result.json']
    return dict(package=read(folder,'run')['package'],times=timeline,by_map=dict(mobs),
                fight_xp=stats['hero_xp'],quest_xp=xp-stats['hero_xp'],sales=sales,
                casts=casts['quick-cleave'],potions=casts['item-use'],net=end['gp'],
                audit_tables=len(audit.TABLES),check_count=len(journal['checks']),
                digests={n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in names})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','before','after'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    print(json.dumps(evidence(args.folder,args.before,args.after),sort_keys=True))

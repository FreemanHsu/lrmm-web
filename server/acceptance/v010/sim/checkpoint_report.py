"""Reconcile exact milestones with the frozen run, retaining the HP-policy sensitivity."""
import argparse
import json
from collections import Counter
from pathlib import Path

from checkpoints import REFERENCE

WINDOWS = {10:(1200,2400),20:(3600,7200),50:(21600,36000),100:(90000,126000),
           150:(180000,252000),200:(288000,432000)}
KEYS = ('Battle','Move','Supply','Equip','Quest','Party','Idle')


def trace(path, policy, meta, original):
    results={}
    stages=set()
    with path.open() as stream:
        header=json.loads(next(stream))
        assert header['policy']==policy
        assert all(header[k]==meta[k] for k in ('seeds','rates','preset','source_sha256','params'))
        elapsed=Counter()
        for line in stream:
            r=json.loads(line)
            key=(r['Seed'],r['Class'])
            if key not in results:
                elapsed.clear()
                results[key]={}
            totals=elapsed.copy()
            totals.update(r['Time'])
            totals.update({'Kills':r['Kills'],'Pots':sum(r['Used']),'Deaths':r.get('Deaths',0)})
            if 'Milestone' not in r:
                assert r['Mode']=='solo' and (key,r['Stage']) not in stages
                stages.add((key,r['Stage']))
                if policy=='standard':
                    assert r==original[key][r['Stage']],key
                elapsed=totals
                continue
            lv = r['Milestone']
            assert lv not in results[key] and r['Active']==sum(totals[k] for k in KEYS if k!='Idle')
            if policy=='standard':
                stage=20 if lv==10 else lv
                assert r['Active']==original[key][stage]['Reached'][str(lv)]
            times={k:totals[k]/1000 for k in KEYS}
            results[key][lv]=dict(times,Active=r['Active']/1000,Other=sum(times[k] for k in KEYS[2:-1]),
                                  GP=int(r['GP']),**{k:totals[k] for k in ('Pots','Deaths','Kills')})
    assert len(results)==80 and results.keys()==original.keys() and all(r.keys()==WINDOWS.keys() for r in results.values())
    assert stages=={(s,n) for s in original for n in (20,50,100,150,200)}
    return results


def q(values,percent=50):
    seq=sorted(values)
    return seq[(len(seq)*percent-1)//100]


def report(args):
    original={}
    with args.base.open() as f:
        meta=json.loads(next(f))
        assert meta['source_sha256']==REFERENCE and meta['preset']=='standard'
        for line in f:
            row=json.loads(line)
            if row['Mode']=='solo':
                original.setdefault((row['Seed'],row['Class']),{})[row['Stage']]=row
    base=trace(args.standard,'standard',meta,original)
    diff=trace(args.hp,'hp',meta,original)
    for label,data in (('standard',base),('hp',diff)):
        for lv,(lo,hi) in WINDOWS.items():
            pool=[r[lv]['Active'] for r in data.values()]
            match=sum(lo<=v<=hi for v in pool)
            print(label,lv,match,'p50/p95 seconds',q(pool),q(pool,95),
                  'class p50',[q(r[lv]['Active'] for (_,k),r in data.items() if k==c) for c in range(4)])
            if label=='standard':
                assert match==80
        for lv in (10,20,50):
            sample=[r[lv] for (_,k),r in data.items() if k==0]
            print(label,'career0',lv,{k:q(r[k] for r in sample)
                  for k in ('Active','Battle','Move','Other','Idle','Kills','Pots','GP')})
        print(label,'Lv200 GP min',min(r[200]['GP'] for r in data.values()),
              'deaths all',sum(r[200]['Deaths'] for r in data.values()))
        print('deaths to milestone',[(lv,sum(r[lv]['Deaths'] for r in data.values())) for lv in WINDOWS])
        print('max deaths',max(r[200]['Deaths'] for r in data.values()))
        for c in range(4):
            rows=[r[200] for (_,k),r in data.items() if k==c]
            print('Lv200',c,'deaths',sum(r['Deaths'] for r in rows),'hours',
                  [round(q((r['Active']/3600 for r in rows),p),2) for p in (50,95)])
    for lv in WINDOWS:
        print('difference',lv,'hp minus standard, p50',
              {k:round(q(diff[s][lv][k]-base[s][lv][k] for s in base if s[1]==0),3)
               for k in ('Active','Battle','Move','Other','Idle','Kills','Pots','GP')})


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('base','standard','hp'):
        ap.add_argument(k,type=Path)
    report(ap.parse_args())

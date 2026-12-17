"""Supplement sim/report.py. Read only simulated JSONL and optional anonymous numeric milestones."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

INCOME = ('Kill','Quest','Sale','OtherSale')
COST = ('Potions','Gear','Revive','PetRevive','Skills','Travel','Mix','Enhance','Craft')
TRANSFER = ('TransferIn','TransferOut')
MODES = ('solo','party','restock','workshop')
TARGETS = {10:(1200,2400),20:(3600,7200),50:(21600,36000),100:(90000,126000),
           150:(180000,252000),200:(288000,432000)}
STANDARD = dict(experience=2,gold=2,drop_percent=100,respawn_seconds=5,
                market_percent=100,mix_percent=100,skill_percent=100,
                quest_percent=100,revive_gp=30,core_percent=100,fusion_percent=100)
mean = statistics.mean


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def quantile(xs, p):
    return sorted(xs)[math.ceil(len(xs)*p/100)-1]


def summarize(key, observations, unit):
    return dict(metric=key, unit=unit, n=len(observations),
                nonzero=sum(x != 0 for x in observations),
                **{f'p{p}':round(quantile(observations,p),6) for p in (5,50,95)})


def check_rates(a,b):
    # v0.9 did not expose separate core and fusion multipliers.
    rates = a['rates'].copy()
    if a.get('archived'):
        for k in ('core_percent','fusion_percent'):
            rates.setdefault(k,100)
    require(rates==b['rates'], 'rate mismatch or absent multipliers')
    for k in ('params','classes','seeds'):
        require(a[k]==b[k], 'unpaired '+k)
    require(a['archived'] and not b['archived'], 'expected v0.9 then candidate')


def row_metrics(r):
    g=r['GP']
    elapsed=sum(r['Time'].values())/3600000
    active=elapsed-r['Time']['Idle']/3600000
    require(0 < active <= elapsed, 'clock')
    totals={k:g[k] for k in INCOME+COST+TRANSFER}
    income=sum(g[k] for k in INCOME)
    spend=sum(g[k] for k in COST)
    totals.update(income=income, spend=spend, net=income-spend)
    require(g['Close']-g['Open']==income-spend+g['TransferIn']-g['TransferOut'],'cash')
    if 'CostUsed' in r:
        totals.update(used_value=r['CostUsed'],restock_subset=r['Restock'],
                      net_at_used=income-spend+g['Potions']-r['CostUsed'])
    out={('active','hours'):active,('elapsed','hours'):elapsed,
         ('close','GP'):g['Close'],('free','GP'):g['Close']-g['Bound'],
         ('opening','GP'):g['Open'],('kills','count'):r['Kills']}
    workshop=r['Mode']=='workshop'
    if workshop:
        for name in ('MixAttempts','EnhanceAttempts','Upgrade','TrainKills','MixProduct'):
            if name in r:
                out[name,'kind' if name=='MixProduct' else 'count']=r[name]
        if 'ParentKills' in r:
            out['source_kills','count']=sum(r['ParentKills'])
    elif r['Kills']:
        out['eligible','fraction']=r['Eligible']/r['Kills']
        out['XP','XP/elapsed_h']=r['XP']/elapsed
    for name,amount in totals.items():
        out[name,'GP/run']=amount
        if not workshop:
            out[name,'GP/elapsed_h']=amount/elapsed
            out[name,'GP/active_h']=amount/active
    for name,v in r['Time'].items():
        out['time_'+name,'hours']=v/3600000
    return out


def groups(meta, rows):
    grouped=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r['Mode'] not in MODES:
            continue
        ident=(r['Mode'],r['Class'],r['Stage'],r['Size'],r['Target'],r['Zone'])
        grouped[ident][r['Seed']].append(r)
    for ident,seeds in sorted(grouped.items()):
        label=dict(zip(('mode','career','end_level','size','target','zone'),ident))
        require(set(seeds)==set(meta['seeds']), 'unequal per-target seed count')
        obs=defaultdict(list)
        for team in seeds.values():
            require(set(r['Seat'] for r in team)==set(range(label['size'])), 'missing seat')
            require(len(set(sum(r['Time'].values()) for r in team))==1,'unsynced team')
            metrics=[row_metrics(r) for r in team]
            for k in metrics[0]:
                obs[k].append(mean(m[k] for m in metrics))
        for (name,unit),values in obs.items():
            yield label|summarize(name,values,unit)


def milestones(rows, career):
    times=defaultdict(list)
    for r in rows:
        if r['Mode']=='solo' and r['Class']==career:
            for level,t in r['Reached'].items():
                times[int(level)].append(t/1000)
    return times


def crosscheck(rows):
    by=defaultdict(list)
    for r in rows:
        by[r['Class'],r['Seed']].append(r)
    counts=defaultdict(int)
    for run in by.values():
        solo=[r for r in run if r['Mode']=='solo']
        ids=[n for r in solo for n in r.get('Chapters',[])]
        if ids:
            require(ids.count(201)==ids.count(202)==1 and ids.index(201)<ids.index(202),'red quests')
            counts['chapter_201_202']+=1
        red=sum(r['Materials'].get('8624',0) for r in solo)
        require(red==8,'red crystals')
        counts['picked_eight']+=1
        trace=[(k,v) for r in solo for k,v in r.get('RedSpent',{}).items()]
        if trace:
            require([k for k,_ in trace]==['201','202'] and [a-b for k,(a,b) in trace]==[3,5],'red hand-in')
            counts['red_3_plus_5_observed']+=1
        if any('ObserverKills' in r for r in solo):
            require(sum(r.get('ObserverKills',0) for r in solo)==10 and sum(r.get('ActiveRed',0) for r in solo)>0,'idle test')
            counts['idle_control_passed']+=1
        for r in run:
            if r['Mode']=='workshop' and r['Stage']==200 and r.get('MixProduct'):
                require(r['MixProduct']==1268 and r['ParentLevels'][0]>=186 and r['ParentLevels'][1]>=178
                        and 1<=r['MixAttempts']<=3 and r['GP']['Mix']>0, 'high mix')
                counts['high_mix_observed']+=1
    return {'runs':len(by),**counts}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('--sim',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--before',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--career',type=int)
    parser.add_argument('--expect-probes',action='store_true')
    parser.add_argument('--browser-seconds',nargs='+',help='anonymized cumulative active seconds, e.g. 10=VALUE 20=VALUE')
    args=parser.parse_args()
    sys.path.insert(0,str(args.sim.resolve()))
    from report import read
    meta,rows=read(args.file)
    require(meta.get('expanded') and meta.get('audit'), 'need --expanded with benchmarks')
    require(all(len(v)==len(set(v)) for v in (meta['classes'],meta['seeds'])), 'duplicate metadata')
    controls=crosscheck(rows)
    if args.expect_probes:
        for key in ('idle_control_passed','high_mix_observed','red_3_plus_5_observed'):
            require(controls.get(key)==controls['runs'], 'missing '+key)
    standard=meta['rates']==STANDARD
    print('rates',json.dumps(meta['rates'],sort_keys=True))
    print('params',json.dumps(meta['params'],sort_keys=True))
    print('source_sha256',meta['source_sha256'])
    print('raw_sha256',hashlib.sha256(args.file.read_bytes()).hexdigest())
    print('controls',json.dumps(controls,sort_keys=True))
    if args.before:
        old,_=read(args.before)
        check_rates(old,meta)
        print('paired_rates_and_inputs_ok')
    if len(meta['seeds'])<20:
        print('Caution: p95 is the maximum. At n=1, all quantiles are identical.')
    for c in meta['classes']:
        for level,times in sorted(milestones(rows,c).items()):
            low,high=TARGETS[level]
            print('milestone',c,level,'n',len(times),'p50_s',round(quantile(times,50),2),
                  'p95_s',round(quantile(times,95),2),'in_window',sum(low<=x<=high for x in times) if standard else 'nonstandard')
    if args.browser_seconds:
        require(standard,'compare real milestones only to a standard world')
        require(args.career in meta['classes'],'provide the matching career')
        times=milestones(rows,args.career)
        previous=prior=0
        for token in args.browser_seconds:
            level,val=token.split('=')
            level=int(level);val=float(val)
            require(level in times and level>previous and math.isfinite(val) and val>=prior and val>0,'invalid milestone')
            sim=quantile(times[level],50)
            print('browser_comparison',level,'browser_s',val,'sim_p50_s',round(sim,3),
                  'delta_s',round(val-sim,3),'browser_over_sim',round(val/sim,4))
            previous,prior=level,val
    output=list(groups(meta,rows))
    with args.out.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=output[0])
        writer.writeheader();writer.writerows(output)


if __name__=='__main__':
    main()

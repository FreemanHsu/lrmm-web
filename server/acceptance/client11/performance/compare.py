"""Compare two complete sets of private 11B02 foreground round folders."""
from argparse import ArgumentParser
import json
from pathlib import Path

from server.acceptance.client11.lab import binary_for, CONTENT, PINS, BASE, LAB
from server.acceptance.client11.performance import console
from server.acceptance.client11.performance.report import stats, summary, assess


CANDIDATES = ('rc6perf','rc7perf')
INSTALLATIONS = ('base2', *CANDIDATES)
DEFAULT = ['--no-proxy-server','--enable-features=ThrottleMainFrameTo60Hz']
FIXED = DEFAULT + ['--window-position=100,100']
SEPARATE = {'document.hidden not observed','focus loss not observed'}


def check_launch(meta, folder, label):
    assert meta['installation'] == str(LAB/label)
    assert meta['chrome_args'] in (DEFAULT, FIXED)
    if meta['chrome_args'] == FIXED:
        assert console.verified(folder), 'console interrupted or unavailable'


def formal(left,right):
    assert left['identity']==right['identity']
    assert left['identity']['chrome_args']==FIXED
    return compare(left,right), [item for r in (left,right) for item in r['issues']
                                 if item[2] not in SEPARATE]


def compare(left, right):
    issues = []
    if right['usable']['p95'] > 1.2*left['usable']['p95']:
        issues.append('transition p95 exceeds 120%')
    if left['position_rate']==0:
        if right['position_rate']>0:
            issues.append('new position checks need individual review')
    elif right['position_rate'] > 1.2*left['position_rate']:
        issues.append('position check rate exceeds 120%')
    return issues


def collect(dirs, label):
    identity = None
    rounds = {}
    issues = []
    read = lambda path:json.loads(path.read_text())
    for folder in dirs:
        meta = read(folder/'meta.json')
        assert not meta['smoke'] and meta['headed']
        check_launch(meta,folder,label)
        assert meta['package']==PINS[label] and meta['origin']==BASE
        assert meta['binary']==binary_for(PINS[label]) and meta['catalog']==CONTENT and meta['schema']==15
        same = {k:meta[k] for k in ('chrome','chrome_args','platform','viewport','screen','scripts')}
        identity = identity or same
        assert same==identity
        key = meta['mode'],meta['trial']
        assert key not in rounds
        assert read(folder/'closed.json')['clean']
        saved = read(folder/'run.json')
        result = summary(folder)
        assert all(saved[k]==v for k,v in result.items())
        for issue in sorted(set(saved['issues']) | set(assess(result,key[0],False))):
            issues.append([*key, issue])
        rounds[key] = saved
    order = [(mode,n) for mode in ('solo','pair') for n in (1,2,3)]
    assert set(rounds)==set(order)
    usable = [t for row in rounds.values() for t in row['usable_ms']]
    restores = [t for row in rounds.values() for t in row['reconnect_ms']]
    assert len(usable)>=30 and len(restores)>=10
    checks = sum(row['position_checks'] for row in rounds.values())
    moves = sum(row['approach_count'] for row in rounds.values())
    return dict(identity=identity, package=PINS[label], issues=issues, usable=stats(usable),
                reconnect=stats(restores), position_rate=checks/moves, position_checks=checks,
                approaches=moves, rounds=[dict(mode=m, trial=n, **rounds[m,n]) for m,n in order])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    parser = ArgumentParser()
    parser.add_argument('candidate',choices=CANDIDATES)
    parser.add_argument('--baseline',nargs=6,type=Path,required=True)
    parser.add_argument('--current',nargs=6,type=Path,required=True)
    args = parser.parse_args()
    baseline = collect(args.baseline,'base2')
    current = collect(args.current,args.candidate)
    relative, alerts = formal(baseline,current)
    print(json.dumps(dict(baseline=baseline,current=current,relative_issues=relative),
                     ensure_ascii=False,indent=2))
    if relative or alerts:
        raise SystemExit(2)

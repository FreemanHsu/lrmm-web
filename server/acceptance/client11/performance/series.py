"""Run each missing 050 trial once, with no changes to the pinned sampler."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from .. import lab
from . import compare, run, positioned, console

ORDER = [(mode,n) for mode in ('solo','pair') for n in range(1,4)]
SEPARATE = {'document.hidden not observed','focus loss not observed'}


def include(result):
    issues = set(result['issues'])-SEPARATE
    if not issues:
        return True
    if issues=={'continuous foreground window'} and result['interruptions'] and all(
            e['kind'] in ('unfocused','hidden') for e in result['interruptions']):
        return False
    raise ValueError('Review before continuing: '+str(sorted(issues)))


def select(parent, name, *, fixed=False):
    accepted = {}
    for mode,n in ORDER:
        for path in sorted(parent.glob(f'perf-{name}-{mode}-{n}-*')):
            lab.owned(path,directory=True,private=True)
            def read(file):
                return json.loads(lab.owned(path/file,private=True).read_bytes())
            meta = read('meta.json')
            if meta['smoke']:
                continue
            assert meta['package']==lab.PINS[name] and meta['binary']==lab.binary_for(meta['package'])
            assert meta['scripts']=={k:lab.digest(run.HERE/k) for k in ('run.py','report.py','observe.js')}
            assert (meta['mode'],meta['trial'])==(mode,n) and read('closed.json')['clean']
            result = read('run.json')
            measured = compare.summary(path)
            assert all(result[k]==v for k,v in measured.items())
            assert set(compare.assess(measured,mode,False))<=set(result['issues'])
            if not positioned.matching(meta['chrome_args'],fixed):
                print('Separate launch configuration',path.name,result['issues'],flush=True)
                continue
            if fixed and not console.verified(path):
                print('Console interrupted, review before rerun',path.name,result['issues'],flush=True)
                continue
            if include(result):
                assert (mode,n) not in accepted, 'multiple qualifying trials'
                accepted[mode,n]=path
            else:
                print('Interrupted',path.name,flush=True)
    return accepted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=tuple(lab.PINS))
    parser.add_argument('--run-missing',action='store_true')
    parser.add_argument('--fixed-window',action='store_true',
                        help='Separate set of trials with Chrome at (100,100)')
    args = parser.parse_args()
    assert __debug__ and Path.cwd()==lab.ROOT
    name = args.installation
    parent = lab.ROOT/'var/client11'
    assert parent.resolve()==parent
    accepted = select(parent,name,fixed=args.fixed_window)
    missing = [key for key in ORDER if key not in accepted]
    print('Missing',missing,flush=True)
    if args.run_missing and missing:
        site=lab.Installation(name)
        players=site.players('perf')
        assert set(players)=={'A','B'}
        env=os.environ.copy()
        for k,(user,pw) in players.items():
            env['S1_USER_'+k]=user
            env['S1_PASS_'+k]=pw
        launcher=positioned if args.fixed_window else run
        for mode,n in missing:
            assert site.check()['active']==0
            command = [sys.executable,'-B','-m',launcher.__name__,name,mode,str(n)]
            if args.fixed_window:
                console.launch(command,env,parent,f'perf-{name}-{mode}-{n}-')
            else:
                subprocess.run(command,env=env,check=True)
            assert site.check()['active']==0
            accepted=select(parent,name,fixed=args.fixed_window)
    if len(accepted)==len(ORDER):
        paths=list(accepted.values())
        result=compare.collect(paths,name)
        print(' '.join(str(p.relative_to(lab.ROOT)) for p in paths))
        print({k:result[k] for k in ('usable','reconnect','position_rate','issues')})
    elif args.run_missing:
        raise SystemExit('interrupted sample, review before retry')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    main()

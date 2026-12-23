"""Supplement the frozen sampler with offline-only evidence checks."""
import argparse
import json
from pathlib import Path

from tests.e2e.client import lab
from .. import compare, report
from .checks import audit

ROOT=lab.ROOT/'var/client11'
SCRIPTS=('run.py','observe.js','report.py')
SEPARATE={'document.hidden not observed','focus loss not observed'}


def inspect(folder,installation):
    root=folder.absolute()
    assert root.parent==ROOT
    lab.owned(root,directory=True,private=True)

    def read(name):
        return lab.owned(root/name,private=True).read_text()

    meta=json.loads(read('meta.json'))
    saved=json.loads(read('run.json'))
    assert json.loads(read('closed.json'))['clean']
    mode,n=meta['mode'],meta['trial']
    assert mode in ('solo','pair') and n in (1,2,3)
    assert root.name.startswith(f'perf-{installation}-{mode}-{n}-')
    compare.check_launch(meta,root,installation)
    assert meta['package']==lab.PINS[installation] and meta['binary']==lab.binary_for(meta['package'])
    assert meta['catalog']==lab.CONTENT and meta['origin']==lab.BASE and meta['schema']==15
    assert meta['scripts']=={name:lab.digest(Path(__file__).resolve().parents[1]/name) for name in SCRIPTS}
    assert meta['headed'] and not meta['smoke'] and meta['peer_headless']==(mode=='pair')
    assert meta['viewport']==dict(width=1366,height=768)
    data={k:[] for k in ('frames','inputs','events','metrics')}
    for line in read('samples.jsonl').splitlines():
        batch=json.loads(line)
        for k in data:
            data[k].extend(batch[k])
    log=[json.loads(line) for line in read('network.jsonl').splitlines()]
    result=audit(data,log,mode)
    measured=report.summary(root)
    assert all(saved[k]==v for k,v in measured.items())
    assert saved['reconnect_ms']==[r['check_ms'] for r in result['network']['recovery']]
    assert saved['travel_ms']==[r['click_window_ms'] for r in log if r['kind']=='travel']
    assert saved['chase']['moves']==result['chase']['orders']
    issues=set(saved['issues'])|set(report.assess(measured,mode,False))
    result.update(folder=root.name,mode=mode,trial=n,
                  separate=sorted(issues&SEPARATE),formal_issues=sorted(issues-SEPARATE),
                  ready=measured['ready'],second_frame=measured['second_frame'],
                  gaps=measured['gaps'],position_rate=measured['position_rate'])
    identity={k:meta[k] for k in ('platform','chrome','chrome_args','viewport','screen','scripts')}
    return result,identity


def group(paths,installation):
    rows=[]
    identity=None
    seen=set()
    for p in paths:
        row,same=inspect(p,installation)
        if identity is None:
            identity=same
        assert identity==same
        key=row['mode'],row['trial']
        assert key not in seen
        seen.add(key)
        rows.append(row)
    result=dict(installation=installation,identity=identity,rounds=rows,complete_set=len(rows)==6)
    if len(rows)==6:
        original=compare.collect(paths,installation)
        result.update({k:original[k] for k in ('usable','position_rate','reconnect','approaches')})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=compare.INSTALLATIONS)
    parser.add_argument('folders',type=Path,nargs='+')
    parser.add_argument('--current',type=Path,nargs=6)
    parser.add_argument('--candidate',choices=compare.CANDIDATES,
                        help='Installation for --current. Defaults to rc6perf for archived comparisons.')
    args=parser.parse_args()
    if args.candidate and not args.current:
        parser.error('--candidate requires --current')
    if not __debug__ or Path.cwd()!=lab.ROOT:
        parser.error('run from client-11 worktree with assertions enabled')
    if args.current and (args.installation!='base2' or len(args.folders)!=6):
        parser.error('--current requires base2 and six baseline folders')
    left=group(args.folders,args.installation)
    output={'sets':[left]}
    if args.current:
        right=group(args.current,args.candidate or 'rc6perf')
        assert left['identity']==right['identity'] and left['identity']['chrome_args']==compare.FIXED
        output['sets'].append(right)
        output['relative_issues']=compare.compare(left,right)
    print(json.dumps(output,ensure_ascii=False,indent=2))
    if output.get('relative_issues') or any(r['review'] or r['formal_issues']
                                             for g in output['sets'] for r in g['rounds']):
        raise SystemExit(2)


if __name__=='__main__':
    main()

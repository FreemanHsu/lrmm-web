"""8AU. Read-only review of two city sessions and the preceding five-seat checkpoint."""
from copy import deepcopy
import subprocess
import sys

from review_client_saves import Mismatch, check, snapshot
from review_guild_sessions import one
from review_owner_shield_pair import packets, session, verify
from review_trade_history import TAILS
from review_tree_survey import review


def controls(rows):
    for field in ('seen','sounds','remote','ticks','steps','poses','replay','duplicate'):
        changed = deepcopy(rows)
        remote = [r for r in changed if r['seat']=='D']
        for tag in ('finished','late','relog'):
            casts = one(remote,'cast_samples',tag=tag)['rows']
            sample = casts[0]
            if field in ('seen','sounds'):
                sample[field] = 1
            elif field=='remote':
                sample[field] = False
            elif field in ('ticks','steps','poses'):
                sample[field] = sample[field][:8]
            elif field=='replay' and tag=='relog' or field=='duplicate':
                casts.append(deepcopy(sample))
        try:
            session(changed,'D',242,'7aj-01/D-final',counter=True)
        except Mismatch:
            continue
        check(False,'missed observer discrepancy')


def audit():
    rows = verify(counter=True)
    for who in 'AD':
        seat = [r for r in rows if r['seat']==who]
        saved = snapshot('8au-01/'+who+'-final')
        check(saved['world']['player']['cell']==[117,99],'position')
        initial = snapshot('8au-01/'+who+'-initial')
        recovered = snapshot('8au-01/'+who+'-recovered')
        packets(initial,recovered,(1,1,0,2,6) if who=='A' else (0,0,1,1,0))
        check(not any(saved['packet_counts'].get('zone:'+key,0)
                      for key in ('send:152','receive:153','receive:154','receive:69')),'relog')
        # Keep the frame bucket containing submission separate from entry and exit.
        submit = one(rows,'request',path='api/skill/self-effect')['mono']
        frame, = [r for r in seat if r['kind']=='sample' and r.get('frames') and
                  r['mono']-r['elapsed']/1000<=submit<=r['mono']]
        check(frame['visible'] and frame['ready'] and frame['stream']==1,'visibility')
        print(who,frame['frames'],'frames, p50/p95/max ms',
              *(round(frame[k],1) for k in ('p50','p95','max')),
              'heap MiB',round(frame['heap']/1048576,1),'DOM',frame['dom'],'queue',frame['queue'])
    controls(rows)
    print('8au-01 confirmed once, one observer. Two relogs. Eight discrepancies caught. No combat.')


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit()
        if sys.argv[1:]:
            review(True,tails=dict(TAILS,A=2016,D=246,E=145))
    except Mismatch as exc:
        sys.exit(f'Counter evidence mismatch: {exc}')
    except (KeyError,IndexError,TypeError,OSError,ValueError,subprocess.SubprocessError):
        sys.exit('Missing or invalid local counter evidence')

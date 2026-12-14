"""Validate this trial's six-hour log, offsite chain and stopped source aggregate."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'audit'))
import audit
import backup_cycle as cycle

SOFTWARE = '4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d'
PACKAGE = '1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3'
INTERVAL = 21600
DAY = 86400
DELAY = 1500
check = cycle.check


def schedule(events, now, final):
    check(bool(events), 'missing log')
    first = events[0]
    check(first['event']=='start' and first['software']==SOFTWARE and
          first['interval']==INTERVAL and first['cycles']==12, 'schedule')
    start = first['ts']
    items = []
    seen = set()
    plan = None
    done = False
    alerts = []
    prior = start
    for row in events[1:]:
        kind = row['event']
        check(prior<=row['ts']<=now+10 and not done, 'clock or trailing data')
        prior = row['ts']
        if kind=='rotation':
            check(plan is None and len(items)==13, 'early rotation')
            plan = cycle.rotation([dict(at=e['at'],name=e['archive']) for e in items], prior)
            check(all(row[k]==plan[k] for k in plan), 'retention')
        elif kind=='complete':
            check(plan is not None, 'incomplete rotation')
            done = True
        elif kind=='alert':
            check(row['cycle']==len(items), 'alert sequence')
            alerts.append((row['cycle'],row['attempt'],row['error']))
        else:
            n = len(items)
            check(n<=12 and row['cycle']==n and kind==('initial' if n==0 else 'scheduled'), 'schedule gap')
            check(row['archive'] not in seen and cycle.NAME.fullmatch(row['archive']), 'duplicate or invalid archive')
            seen.add(row['archive'])
            check(re.fullmatch('[a-f0-9]{64}',row['sha256']) and row['size']>0, 'archive metadata')
            due = n*INTERVAL
            check(0<=row['delay']<=DELAY and abs(row['elapsed']-row['delay']-due)<0.1, 'monotonic delay')
            check(start+due-10<=row['at']/1000<=row['completed_at']/1000<=prior<=start+due+DELAY, 'wall delay')
            items.append(row)
    if final:
        check(done, 'incomplete scheduler run')
    if not done:
        check(now<start+min(12,len(items))*INTERVAL+DELAY, 'backup overdue')
    return items, done, alerts


def copies(folders, items, now, final):
    restored = []
    first = None
    for folder in folders:
        folder = folder.absolute()
        obj = json.loads((folder/'report.json').read_bytes())
        check(obj['source']=='mini' and obj['package']==PACKAGE and cycle.NAME.fullmatch(obj['archive']), 'source')
        m = cycle.verify(folder/obj['archive'], SOFTWARE)
        check(obj['sha256']==m['sha256'] and obj['snapshot_ms']==m['at'] and
              m['completed_at']<=obj['copied_ms']<=now*1000+10000,'offsite manifest')
        check(obj['restore_seconds']>0 and obj['install_restore_audit_seconds']>=obj['restore_seconds'], 'restore time')
        p = folder/'ledger.json'
        check(obj['ledger_sha256']==cycle.digest(p), 'ledger digest')
        data = audit.read(p)
        check(data['stats']==obj['stats'] and not audit.verify(data,['trade','kills','revival'],True), 'ledger checks')
        # Pin the pre-soak fixture. The movement clients never collect ground drops.
        baseline = dict(characters=1010,operations=10264,kills=430,trade=289,revival=22,
                        pickups=0,combat_gp=11566,gp_in=113144,gp_out=1238)
        check(all(data['stats'][k]==v for k,v in baseline.items()), 'unexpected fixture totals')
        if first is None:
            first = data
        for k in ('stats','checks','hashes'):
            changed = {key for key in first[k] if data[k][key]!=first[k][key]}
            check(not changed or k=='hashes' and changed=={'positions'}, 'non-movement change')
        restored.append((obj, data))
    restored.sort(key=lambda pair: pair[0]['copied_ms'])
    indexed = {e['archive']:e for e in items}
    prev_copy = prev_at = items[0]['at']
    history = []
    for idx,(obj,data) in enumerate(restored):
        name = obj['archive']
        point, copied = obj['snapshot_ms'], obj['copied_ms']
        if name in indexed:
            e = indexed[name]
            check(point==e['at'] and e['sha256']==obj['sha256'], 'schedule mismatch')
            n = e['cycle']
        else:
            check(final and idx==len(restored)-1 and point>items[-1]['completed_at'], 'unexpected backup')
            n = 'idle'
        check(point>=prev_at and (idx==0 or point>prev_at), 'snapshot order')
        history.append(dict(cycle=n,at=point,copy=copied,age=(copied-point)/1000,
                            gap=(copied-prev_copy)/1000,window=(copied-prev_at)/1000,
                            transfer=obj['transfer_seconds'],restore=obj['restore_seconds'],
                            total=obj['install_restore_audit_seconds'],sha256=obj['sha256']))
        prev_copy, prev_at = copied, point
    check(all(r['gap']<=DAY for r in history), 'offsite gap')
    if final:
        check(history and history[-1]['cycle']=='idle', 'missing stopped source backup')
    else:
        check(now-prev_copy/1000<=DAY, 'daily copy overdue')
    return history, (restored[-1][1] if restored else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('log', type=Path)
    ap.add_argument('folders', type=Path, nargs='+')
    ap.add_argument('--final',type=Path,nargs=2,metavar=('IDLE','RESTART'))
    args = ap.parse_args()
    now = time.time()
    events = [json.loads(line) for line in args.log.read_text().splitlines()]
    items, done, alerts = schedule(events,now,bool(args.final))
    check(items,'no snapshot yet')
    history,last = copies(args.folders,items,now,bool(args.final))
    if args.final:
        check(last==audit.read(args.final[0])==audit.read(args.final[1]), 'stopped replica mismatch')
    print(json.dumps(dict(complete=done,final=bool(args.final),alerts=alerts,
        snapshots=len(items),max_delay_s=max(e['delay'] for e in items),
        intervals_s=[(b['at']-a['at'])/1000 for a,b in zip(items,items[1:])],
        copies=history),sort_keys=True))


if __name__=='__main__':
    main()

"""Offline checks for the user-requested early close. Preserve both incomplete raw verdicts."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

import backups as b
import report
import watch


def load(path, sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(path.name)
    return [json.loads(line) for line in data.splitlines()]


def duration(case):
    d = case['data']
    assert case['name']=='load-50-spread-fgj2vzv4'
    assert case['sha256']=='dd4a6a847100f8eb3492a5bbaa452b3145b00a2a0cc513c1ac21d62ce2c455d3'
    assert d['identity']['release']==b.PACKAGE and d['identity']['server']==b.SOFTWARE
    assert d['ok'] is False and d['exit']==130 and d['stopped']=='manual' and d['stop']=='signal'
    assert d['requested_ms']==433*600000 and d['layout']=='spread' and d['simulated']==50
    assert d['browsers']==0 and d['pets_per_player']==3 and d['duration_seconds']==300
    assert d['thresholds']==report.LIMITS and d['audit_ok'] and not d['coverage']['issues']
    assert not d['coverage']['missing_phases']
    assert d['observed']['pets']==150 and d['observed']['ready']==50
    assert sum(d['observed']['map_counts'].values())==50 and len(d['observed']['map_counts'])==7
    assert d['cleanup']['actions']==dict(logout=50) and d['cleanup']['success']==50 and d['cleanup']['fail']==0
    s = d['sustained']
    assert 86400000<=s['ms']<d['requested_ms'] and 1000*s['ticks']/s['ms']>=19.95
    a = d['resource']
    assert a['online']==50 and not a['truncated'] and not a['overflow'] and a['steps']['p95']<50000
    assert a['disk_min']>=20*2**30 and a['host_free_min']>=3*2**30
    assert a['age']['p100']<=1500 and a['rss']['p100']<=2*2**20
    ps = d['phases']
    assert len(ps)==802 and watch.activity(ps[:800],400,50)
    assert watch.accounting(d['delta'],50,'spread',400)
    prev = None
    for i,p in enumerate(ps):
        start,end = [dt.datetime.fromisoformat(p[k+'_utc']) for k in ('started','finished')]
        assert start<end and (prev is None or prev[0]<start<=prev[1]<end)
        prev = start,end
        assert p['phase']==('move' if i%2 else 'baseline')
        assert (p['seconds']>=300 if i<801 else 0<p['seconds']<300)
        assert p['requests']==p['success']>0 and not p['fail'] and not p['errors']
        assert not any(p['counts'].get(k) for k in report.BAD)
        assert p['service']['steps']['n'] and p['service']['cpu']['n']
        assert p['latency_ms']['p95']<=2000 and p['frame_age_ms']['p95']<=3000
        if i%2:
            assert p['counts']['move_accepted']>0 and p['frame_age_ms']['n']>0
    return dict(complete_phases=len(ps)-1,tail_s=ps[-1]['seconds'],continuous=s,
                last=end.timestamp(),requests=sum(p['requests'] for p in ps),
                frames=sum(p['frames'] for p in ps),steps_us=a['steps'])


def scheduled(records, last):
    stop = records[-1]
    assert stop['event']=='stopped' and 0<=stop['ts']-last<35
    items,done,alerts = b.schedule(records[:-1],stop['ts'],False)
    assert not done and not alerts and len(items)==12 and items[-1]['cycle']==11
    assert items[-1]['ts']<=stop['ts']<records[0]['ts']+12*b.INTERVAL
    return items,stop['ts']


def main():
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    root = Path(__file__).resolve().parents[4]/'var/v010'
    folder = root/'s86'
    (case,) = load(folder/'long.jsonl','a300c1a5ebe5ff2d4cb0222c26ee15d1378eef52c3c765d275f9b5d06883a15d')
    stats = duration(case)
    items,stop = scheduled(load(folder/'backup-final.jsonl',
        '6040996503ec7440afd3e260bdc1a8afd34c031ec9b8403751f3de32e3f5d430'),stats['last'])
    roots = [root/('offsite-'+s) for s in
             ('51ayxba4','4o9os1r7','cm9iez_6','ef29xaxj','d2gha3ek','5npztt3q')]
    history,final = b.copies(roots,items,dt.datetime.now().timestamp(),True)
    assert [h['cycle'] for h in history]==[0,1,4,7,10,'idle']
    assert history[-1]['at']>stop*1000
    assert final==b.audit.read(folder/'mini-before.json')==b.audit.read(folder/'mini-after.json')
    idle = b.cycle.verify(roots[-1]/'b-20261217T055621Z-dd5929a1fd540249',b.SOFTWARE)
    assert history[-1]['sha256']==idle['sha256']
    entries = [dict(at=e['at'],name=e['archive']) for e in items]+[idle]
    plan = b.cycle.rotation(entries,history[-1]['copy']/1000)
    assert len(plan['retain'])==13 and not plan['review']
    print(json.dumps(dict(stats=stats,scheduled=len(items)-1,retained=len(plan['retain']),
                          max_gap=max(h['gap'] for h in history),max_loss_window=max(h['window'] for h in history)),
                     sort_keys=True),file=sys.stderr)
    copies = {h['sha256']:h for h in history}
    print('cycle','snapshot_utc','bytes','sha256','transfer_s','restore_s','setup_restore_audit_s',sep='\t')
    for e in items+[idle]:
        h = copies.get(e['sha256'],{})
        timestamp = dt.datetime.fromtimestamp(e['at']/1000,dt.timezone.utc)
        print(e.get('cycle','idle'),timestamp.isoformat(timespec='milliseconds'),e.get('size',e.get('bytes')),
              e['sha256'],*(h.get(k,'—') for k in ('transfer','restore','total')),sep='\t')


if __name__=='__main__':
    main()

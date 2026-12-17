"""Verify aggregate mini reports offline and publish fixed columns only."""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path
import re

from watch import CASES, accounting, activity

SAME = ['baseline','move','chat','trade','slow','reconnect','combat']
SPREAD = ['baseline','move','combat']
LIMITS = dict(max_error_fraction=0.05,max_lag_ms=3000,max_p95_ms=2000)
BAD = ('stream_dropped','stream_gap','invalid_frame','unexpected_peer','lost_at_probe',
       'probe_failed','inactive_player','resync_failed','trade_failed')


def verify(data, long_run):
    n = data['simulated']
    layout = data['layout']
    ready = data['observed']
    phases = data['phases']
    assert data['browsers']==0 and data['pets_per_player']==3
    assert data['thresholds']==LIMITS
    assert data['duration_seconds']==(300 if long_run else 20)
    if not data['ok']:
        return
    assert ready['ready']==n and ready['pets']==3*n and sum(ready['map_counts'].values())==n
    assert (len(ready['map_counts'])==1)==(layout=='same')
    assert data['exit']==0 and not data.get('stop') and not data['stopped']
    assert data['audit_ok'] and not data['coverage']['issues']
    a = data['resource']
    assert a['online']==n and a['steps']['p95']<50000 and a['truncated']==0
    assert a['disk_min']>=20*2**30 and a['host_free_min']>=3*2**30
    assert a['age']['p100']<=1500 and a['rss']['p100']<=2*2**20
    assert data['cleanup']['fail']==0 and data['cleanup']['actions']['logout']==n
    assert accounting(data['delta'],n,layout,len(phases)//2 if long_run else 1)
    prev = None
    for p in phases:
        begin,end = (dt.datetime.fromisoformat(p[key+'_utc']) for key in ('started','finished'))
        # meter.rotate starts the next bucket just before it stamps the
        # preceding result. Use service windows, never sum phase durations.
        assert begin<end and (prev is None or prev[0]<begin<=prev[1]<end)
        prev = begin,end
        counts = p['counts']
        assert p['service']['steps']['n'] and p['service']['cpu']['n']
        assert 0<=p['fail']<=p['requests']*.05 and p['requests']>0
        assert p['latency_ms']['p95']<=2000 and p['frame_age_ms']['p95']<=3000
        assert not any(counts.get(k) for k in BAD)
        if p['phase']=='trade':
            assert counts['trades_verified']==n//2
        if p['phase']=='reconnect':
            assert counts['resynced']==n
        if p['phase'] in ('move','slow','reconnect'):
            assert counts['move_accepted']>0 and p['frame_age_ms']['n']>0
        if p['phase']=='slow':
            assert p['slow_age_ms']['n']>0
        if p['phase']=='chat':
            assert counts['chat_sent']>0
        if p['phase']=='combat':
            assert counts['attack_started']>0
    if long_run:
        assert n==50 and layout=='spread'
        assert activity(phases,len(phases)//2,n) and not a['overflow']
        span = data['sustained']
        assert span['ms']>=data['requested_ms']==300000*len(phases)>=86400000
        assert 1000*span['ticks']/span['ms']>=19.95
    else:
        assert [p['phase'] for p in phases]==(SAME if layout=='same' else SPREAD)


def row(data, phase, number):
    s = phase['service']
    base = dict(n=data['simulated'],layout=data['layout'],passed=int(data['ok']),index=number)
    for k in ('phase','started_utc','finished_utc','requests','fail','frames','frame_payload_bytes',
              'max_snapshot_gap','slow_snapshot_gap'):
        base[k] = phase[k]
    for k in ('latency_ms','frame_age_ms','slow_age_ms'):
        for p in (50,95,99):
            base[k+'_p'+str(p)] = phase[k].get('p'+str(p),'') if phase[k]['n'] else ''
    for k in ('steps','commits','checkpoints','cpu','rss','age','locks','active'):
        for label in ('n','p50','p95','p99','p100'):
            base[k+'_'+label] = s[k].get(label,'')
    for k in ('pending_max','channel_max','online','overflow','overruns','truncated','disk_min','host_free_min'):
        base[k] = s[k]
    for k in ('counts','errors'):
        assert all(re.fullmatch(r'[a-zA-Z0-9_./-]+',key) and type(v) is int for key,v in phase[k].items())
        base[k] = json.dumps(phase[k],sort_keys=True,separators=(',',':'))
    return base


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    parser.add_argument('release')
    parser.add_argument('--long',action='store_true')
    parser.add_argument('--tsv',type=Path)
    args = parser.parse_args()
    assert __debug__ and re.fullmatch('[a-f0-9]{64}',args.release)
    cases = [json.loads(line) for line in args.file.read_text().splitlines()]
    assert cases and (not args.long or len(cases)==1)
    identity = cases[0]['data']['identity']
    assert identity['release']==args.release
    rows = []
    for i,case in enumerate(cases):
        d = case['data']
        pair = (d['simulated'],d['layout'])
        assert pair==((50,'spread') if args.long else CASES[i])
        assert d['identity']==identity and re.fullmatch('[a-f0-9]{64}',case['sha256'])
        assert d['ok'] or i==len(cases)-1
        verify(d,args.long)
        sample = d['resource']
        print(*pair,d['ok'],d.get('stop') or d['stopped'],sample['steps'],
              'errors',sum(p['fail'] for p in d['phases']),'audit',d['audit_ok'])
        rows.extend(row(d,p,k+1) for k,p in enumerate(d['phases']))
    if args.tsv:
        with args.tsv.open('w',newline='') as f:
            out = csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
            out.writeheader()
            out.writerows(rows)


if __name__=='__main__':
    main()

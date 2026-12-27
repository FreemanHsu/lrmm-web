"""Mini-only supervisor. No service-control, remote host or account arguments."""
import argparse
from bisect import bisect_right
from collections import Counter, deque
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import subprocess
import tempfile
import time

ROOT = Path('/Users/jun/lrmm-v010')
V = ROOT/'var/s7'
PROFILE = ROOT/'var/s1/candidate'
LOG = PROFILE/'service.log'
ENV = {'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LC_ALL':'C','HOME':'/Users/jun'}
GIB = 1 << 30
LEVELS = (10,25,50,100,150,200,300)
CASES = [(n,layout) for n in LEVELS for layout in ('same','spread')]


def digest(path):
    assert path.resolve()==path and path.is_file()
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def shell(*args):
    return subprocess.check_output(args,env=ENV,timeout=6,text=True).strip()


def query(sql):
    pg = Path((PROFILE/'pgbin').read_text().strip())/'psql'
    assert pg.is_absolute() and pg.resolve().name=='psql'
    return shell(pg,'-XAtqw','-v','ON_ERROR_STOP=1','-h',PROFILE/'socket','-p','55437',
                 '-U','lrmm_s1','-d','lrmm_s1_candidate','-c','BEGIN READ ONLY; '+sql+'; COMMIT')


def identity():
    assert __debug__ and os.getuid()!=0 and ROOT==Path.cwd()==ROOT.resolve()
    assert shell('sysctl','-n','hw.model')=='Mac16,10'
    for path in (PROFILE,V):
        assert path.resolve()==path and path.stat().st_uid==os.getuid() and path.stat().st_mode&0o777==0o700
    stamp = query("""select system_identifier from pg_control_system()
        where inet_client_addr() is null and current_user='lrmm_s1' and current_schema()='public'
        and current_setting('listen_addresses')='' and current_setting('data_directory')='"""+str(PROFILE)+"/data'")
    assert stamp.isdecimal()
    for f in (PROFILE/'cluster.id',V/'fixture.id'):
        assert f.resolve()==f and f.read_text().strip()==str(ROOT)+' '+stamp
    return dict(server=digest(ROOT/'lrmm'),release=digest(ROOT/'SHA256SUMS'),
                load=digest(V/'load'),fixture=digest(V/'loadfixture'),cluster=stamp,
                supervisor=digest(Path(__file__).resolve()),audit=digest(V/'audit.py'),
                template=digest(V/'audit.sql'),sql=digest(V/'check.sql'),
                revision=query("select version,digest from rule_revisions order by version desc limit 1"))


def idle(pid):
    assert not os.path.lexists(PROFILE/'network.json')
    assert shell(ROOT/'control','status')==f'healthy pid={pid} game=[::1]:18974 admin=127.0.0.1:18975'
    listeners = shell('lsof','-nP','-a','-p',pid,'-iTCP','-sTCP:LISTEN','-Fn').splitlines()
    assert sorted(s[1:] for s in listeners if s.startswith('n'))==['127.0.0.1:18975','[::1]:18974']
    assert query('select count(*) from login_leases where expires_at>now()')=='0'


def ledger(folder, before=False):
    pg = Path((PROFILE/'pgbin').read_text().strip())/'psql'
    path = folder/('before.json' if before else 'ledger.json')
    with path.open('x') as out:
        subprocess.run([pg,'-XAtqw','-v','ON_ERROR_STOP=1','-h',PROFILE/'socket','-p','55437',
                        '-U','lrmm_s1','-d','lrmm_s1_candidate','-f',V/'check.sql'],
                       env=dict(ENV,PGOPTIONS='-c default_transaction_read_only=on'),
                       stdout=out,check=True,timeout=720)
    verification = subprocess.run([sys.executable,'-B',V/'audit.py','verify',path,'--fresh'],
                                  env=ENV,capture_output=True,text=True,timeout=30)
    result = json.loads(verification.stdout)
    if not before:
        (folder/'audit.json').write_text(verification.stdout)
    if before and not any(result['stats'].values()):
        return sorted(result['failures'])==['missing.characters','missing.operations']
    return verification.returncode==0 and result['pass']


def accounting(change, n, layout, cycles):
    # Each synthetic player enters with exactly 100 free GP. Only combat,
    # revival and zero-sum peer transfers can subsequently change balances.
    if cycles>1:
        # Movement checkpoints do not issue game receipts. Only the opening
        # fixture can create GP, collection rows or any game operation.
        expected = dict(characters=n,collection=n,operations=n,gp_in=100*n)
        return layout=='spread' and {k:v for k,v in change.items() if v}==expected
    trades = n//2 if layout=='same' else 0
    # A same-tick revival nets against combat income in one GP row.
    offset = 100*n+2*trades+change['combat_gp']-change['gp_in']
    return (change['characters']==n and change['trade']==trades and change['forfeit_gp']==0
            and offset==2*trades+change['revival_gp']-change['gp_out']
            and 0<=offset<=min(change['combat_gp'],change['revival_gp'])
            and (offset==0 or change.get('simultaneous',0)>0))


def sample(pid):
    cpu,rss,owner,cmd = shell('ps','-ww','-p',pid,'-o','%cpu=,rss=,uid=,command=').split(maxsplit=3)
    assert cmd==str(ROOT/'lrmm')+' serve candidate' and int(owner)==os.getuid()
    vm = shell('vm_stat')
    unit = int(re.search(r'page size of (\d+)',vm)[1])
    free = sum(int(re.search(r'Pages '+k+r':\s+(\d+)',vm)[1]) for k in ('free','inactive','speculative'))*unit
    locks,active,age = map(int,query("""select count(*) filter(where wait_event_type='Lock'),
        count(*) filter(where state='active'),coalesce(max(extract(epoch from clock_timestamp()-query_start)*1000)
        filter(where wait_event_type='Lock'),0)::int from pg_stat_activity
        where datname=current_database() and pid<>pg_backend_pid()""").split('|'))
    return dict(t=time.time_ns()//1000000,cpu=float(cpu),rss=int(rss),free=free,
                locks=locks,active=active,age=age,disk=shutil.disk_usage(V).free)


def q(values):
    v = sorted(values)
    if not v:
        return {'n':0}
    return dict(n=len(v),**{'p'+str(p):v[math.ceil(len(v)*p/100)-1] for p in (50,95,99,100)})


def world_guard(windows):
    if len(windows)>=3 and all(q(x['steps'] or []).get('p95',0)>100000 for x in windows[-3:]):
        return 'world_step'
    if windows and windows[-1]['truncated']:
        return 'truncated'
    return None


def guard(samples,windows,first=None):
    s = samples[-1]
    if s['disk']<20*GIB:
        return 'disk'
    if s['free']<3*GIB or s['rss']>2*1024**2 or s['age']>1500:
        return 'memory_or_lock'
    if len(samples)>=5 and min(x['cpu'] for x in samples[-5:])>500:
        return 'cpu'
    reason = world_guard(windows)
    if reason:
        return reason
    if len(samples)>1 and not 0<samples[-1]['t']-samples[-2]['t']<6000:
        return 'sampler_gap'
    if windows and s['t']-windows[-1]['end_ms']>7000:
        return 'world_gap'
    if not windows and s['t']-(samples[0]['t'] if first is None else first)>45000:
        return 'missing_world'
    return None


class Aggregate:
    """Exact quantiles without keeping or re-scanning raw telemetry."""
    host = ('cpu','rss','locks','age','active')
    world = ('steps','commits','checkpoints')

    def __init__(self):
        self.hist = {k:Counter() for k in self.host+self.world}
        self.summary = dict(pending_max=0,channel_max=0,online=0,overflow=0,
                            overruns=0,truncated=0,disk_min=None,host_free_min=None)

    def add(self,row):
        out = self.summary
        if 'cpu' in row:
            for k in self.host:
                self.hist[k][row[k]] += 1
            for key,src in [('disk_min','disk'),('host_free_min','free')]:
                if out[key] is None or row[src]<out[key]:
                    out[key] = row[src]
        else:
            for k in self.world:
                self.hist[k].update(row[k] or ())
            for k in ('pending_max','channel_max','online'):
                out[k] = max(out[k],row[k])
            for k in ('overflow','overruns','truncated'):
                out[k] += row[k]

    def result(self):
        out = self.summary.copy()
        for key,h in self.hist.items():
            n = sum(h.values())
            out[key] = dict(n=n)
            running = 0
            cut = iter((50,95,99,100))
            p = next(cut)
            for value,freq in sorted(h.items()):
                running += freq
                while p and 100*running>=p*n:
                    out[key]['p'+str(p)] = value
                    p = next(cut,None)
        return out


class Coverage:
    """Require both streams throughout client phases, excluding setup/cleanup."""
    def __init__(self,starts,ends):
        self.begin,self.end = starts[0],ends[-1]
        self.last = {'host':self.begin,'world':self.begin}
        self.seen = set()
        self.gaps = {'host':0,'world':0}
        self.issues = set()

    def add(self,row):
        host = 'cpu' in row
        key = 'host' if host else 'world'
        t = row['t' if host else 'end_ms']
        if not self.begin<=t<=self.end:
            return
        if key in self.seen and t<=self.last[key]:
            self.issues.add(key+'_order')
        if not host and not row['steps']:
            self.issues.add('empty_steps')
        self.seen.add(key)
        self.gaps[key] = max(self.gaps[key],t-self.last[key])
        self.last[key] = t

    def result(self,phases):
        for key,limit in [('host',6000),('world',3500)]:
            self.gaps[key] = max(self.gaps[key],self.end-self.last[key])
            if key not in self.seen or self.gaps[key]>=limit:
                self.issues.add(key+'_gap')
        missing = [i for i,p in enumerate(phases)
                   if not p['service']['cpu']['n'] or not p['service']['steps']['n']]
        if missing:
            self.issues.add('missing_phase')
        return dict(issues=sorted(self.issues),max_gap_ms=self.gaps,missing_phases=missing)


def measure(folder,phases,n,coverage=None):
    # Host and world rows can interleave out of time order. Each source
    # advances separately, so finalize only once both crossed a boundary.
    def stamp(p,k):
        return dt.datetime.fromisoformat(p[k+'_utc']).timestamp()*1000
    starts = [stamp(p,'started') for p in phases]
    ends = [stamp(p,'finished') for p in phases]
    if starts!=sorted(starts) or ends!=sorted(ends) or any(a>b for a,b in zip(starts,ends)):
        raise ValueError('phase timeline')
    check = Coverage(starts,ends) if phases else None
    total = Aggregate()
    active = {}
    frontier = [0,0]

    def rows():
        with (folder/'measure.jsonl').open() as f:
            for line in f:
                row = json.loads(line)
                total.add(row)
                if check is not None:
                    check.add(row)
                host = 'cpu' in row
                t = row['t' if host else 'end_ms']
                idx = bisect_right(starts,t)-1
                if idx>=0 and t<=ends[idx]:
                    if idx not in active:
                        active[idx] = Aggregate()
                    active[idx].add(row)
                frontier[int(host)] = idx
                for j in list(active):
                    if j<min(frontier):
                        phases[j]['service'] = active.pop(j).result()
                if not host:
                    yield row
    span = sustained(rows(),n)
    for j,p in enumerate(phases):
        if 'service' not in p:
            p['service'] = active[j].result() if j in active else Aggregate().result()
    if coverage is not None:
        coverage.update(check.result(phases) if check else dict(issues=['no_phases']))
    return total.result(),span


def sustained(windows,n):
    start = last = best = ticks = total = 0
    for w in windows:
        t = w['end_ms']
        if not last or w['online']!=n or not 0<t-last<3500 or not w['steps'] or w['truncated']:
            start = t
            total = 0
            last = t if w['online']==n and w['steps'] and not w['truncated'] else 0
            continue
        elif t-start>best:
            best,ticks = t-start,total+len(w['steps'])
        total += len(w['steps'] or [])
        last = t if w['online']==n and w['steps'] and not w['truncated'] else 0
    return dict(ms=best,ticks=ticks,hz=(1000*ticks/best if best else 0))


def activity(phases,cycles,n):
    return len(phases)==2*cycles and all(
        p['phase']==('move' if i%2 else 'baseline') and
        (i%2==0 or p['counts'].get('active_players')==n) and
        not p['counts'].get('stream_dropped') for i,p in enumerate(phases))


def report(folder,code,n,cycles,stopped,meta):
    data = json.loads((folder/'client.json').read_text())
    phases = data.get('phases') or []
    coverage = {}
    stats,span = measure(folder,phases,n,coverage)
    data['coverage'] = coverage
    requested = 600000*cycles if cycles>1 else 0
    audit_ok = ledger(folder)
    a,b = [json.loads((folder/file).read_text())['stats'] for file in ('before.json','ledger.json')]
    diff = {k:b[k]-v for k,v in a.items()}
    data['delta'] = diff
    audit_ok = audit_ok and accounting(diff,n,data['layout'],cycles)
    ok = (audit_ok and not coverage['issues'] and not code and not stopped and not data.get('stop') and stats['online']==n
          and not stats['truncated'] and stats['steps'].get('p95',50000)<50000 and identity()==meta)
    if cycles>1:
        ok = (ok and activity(phases,cycles,n) and span['ms']>=requested and span['hz']>=19.95
              and not stats['overflow'])
    data.update(audit_ok=audit_ok,requested_ms=requested,resource=stats,stopped=stopped,sustained=span,ok=ok,identity=meta)
    (folder/'report.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(dict(ok=ok,folder=folder.name,stop=stopped or data.get('stop'),span=span,stats=stats)),flush=True)
    return ok


stop_requested = False


def request_stop(*_):
    global stop_requested
    stop_requested = True


def monitor(folder,cmd,pid):
    samples,windows = deque(maxlen=5),deque(maxlen=3)
    first = None
    stopped = None
    with LOG.open('rb') as log,(folder/'measure.jsonl').open('x',buffering=1) as rec, \
            (folder/'client.json').open('x') as out,(folder/'phases.jsonl').open('x') as phases:
        log.seek(0,2)
        def drain():
            nonlocal stopped
            while True:
                pos = log.tell()
                line = log.readline()
                if not line.endswith(b'\n'):
                    log.seek(pos)
                    return
                if b'lrmm_sample ' in line:
                    row = json.loads(line.split(b'lrmm_sample ',1)[1])
                    windows.append(row)
                    # Latch every crossing, including buffered and final windows.
                    reason = world_guard(list(windows))
                    if reason and not stopped:
                        stopped = reason
                    print(json.dumps(row,separators=(',',':')),file=rec)
        proc = subprocess.Popen(cmd,env=ENV,stdin=subprocess.DEVNULL,stdout=out,stderr=phases)
        try:
            (folder/'worker.pid').write_text(str(proc.pid))
            while proc.poll() is None:
                start = time.monotonic()
                s = sample(pid)
                if first is None:
                    first = s['t']
                samples.append(s)
                print(json.dumps(s),file=rec)
                drain()
                if not stopped:
                    stopped = 'manual' if stop_requested or (folder/'STOP').exists() else guard(list(samples),list(windows),first)
                if stopped:
                    break
                time.sleep(max(0,1-(time.monotonic()-start)))
        except Exception as exc:
            stopped = 'monitor_'+type(exc).__name__
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    # Only the Popen child, never the service or a PID read from disk.
                    stopped = 'cleanup_timeout'
                    proc.kill()
                    proc.wait(timeout=5)
        time.sleep(2.2)
        drain()
    return proc.returncode,stopped


def run(n,layout,cycles):
    meta = identity()
    if cycles==1 and CASES.index((n,layout))>0:
        prior = json.loads((V/'last-probe.json').read_text())
        assert prior['identity']==meta and prior['ok']
        assert (prior['simulated'],prior['layout'])==CASES[CASES.index((n,layout))-1]
    if cycles>1:
        assert (n,layout)==(50,'spread') and 145<=cycles<=900
        passed = json.loads((V/'passed-50.json').read_text())
        assert passed['ok'] and passed['identity']==meta
    pid = (PROFILE/'server.pid').read_text().strip()
    assert pid.isdecimal() and int(pid)>1 and not guard([sample(pid)],[])
    idle(pid)
    folder = Path(tempfile.mkdtemp(prefix=f'load-{n}-{layout}-',dir=V))
    print(folder.name,flush=True)
    assert ledger(folder,before=True)
    creds = folder/'accounts.json'
    flags = ['-n',str(n),'-layout',layout,'-pets','3']
    subprocess.run([V/'loadfixture',*flags,'-out',creds],check=True,env=ENV,timeout=300)
    phases = 'baseline,move,chat,trade,slow,reconnect,combat' if layout=='same' else 'baseline,move'
    if cycles==1 and layout=='spread':
        phases += ',combat'
    cmd = [V/'load','-accounts',creds,*flags,'-duration','5m' if cycles>1 else '20s',
           '-phases',phases,'-cycles',str(cycles)]
    (folder/'meta.json').write_text(json.dumps(dict(pid=pid,supervisor=os.getpid(),cycles=cycles,identity=meta)))
    stopped = None
    try:
        if stop_requested or (folder/'STOP').exists():
            stopped = 'manual'
            raise InterruptedError
        code,stopped = monitor(folder,cmd,pid)
        idle(pid)
        ok = report(folder,code,n,cycles,stopped,meta)
    except Exception as exc:
        # Preserve partial evidence. A failed run cannot authorize a higher tier.
        ok = False
        reason = stopped or 'report_'+type(exc).__name__
        failure = dict(ok=False,simulated=n,layout=layout,identity=meta,stopped=reason)
        (folder/'report.json').write_text(json.dumps(failure)+'\n')
        print(json.dumps(dict(ok=False,folder=folder.name,stop=reason)),flush=True)
    if cycles==1:
        for name in ['last-probe']+(['passed-50'] if n==50 and layout=='spread' else []):
            tmp = V/(name+'.tmp')
            tmp.write_bytes((folder/'report.json').read_bytes())
            tmp.replace(V/(name+'.json'))
    return ok


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('n',type=int,choices=LEVELS)
    parser.add_argument('layout',choices=('same','spread'))
    parser.add_argument('--cycles',type=int,default=1)
    args = parser.parse_args()
    assert args.cycles>=1 and V==V.resolve() and Path.cwd()==ROOT
    with (V/'watch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        signal.signal(signal.SIGTERM,request_stop)
        signal.signal(signal.SIGINT,request_stop)
        raise SystemExit(0 if run(args.n,args.layout,args.cycles) else 4)

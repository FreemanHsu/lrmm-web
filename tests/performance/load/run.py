"""Run from the independent worktree. No alternative target or credential reuse."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import math
import tempfile

ROOT=Path(__file__).resolve().parents[3]
V=ROOT/'var/s7'
PROFILE=ROOT/'var/s1/e2e'
SERVICE=PROFILE/'service.log'
BIN=ROOT/'var/s1/lrmm'
PG=Path('/opt/homebrew/opt/postgresql@17/bin/psql')
ENV={k:v for k,v in os.environ.items() if not k.startswith('PG')}

def shell(*args):
    return subprocess.check_output(args,env=ENV,timeout=5,text=True).strip()

def sql():
    return list(map(int,shell(PG,'-XAt','-w','-F',',','-h',PROFILE/'socket','-p','55437','-U','lrmm_s1',
        '-d','lrmm_s1_e2e','-c',"""select count(*) filter(where wait_event_type='Lock'),
        count(*) filter(where state='active'), coalesce(max(extract(epoch from clock_timestamp()-query_start)*1000)
        filter(where wait_event_type='Lock'),0)::int from pg_stat_activity
        where datname=current_database() and pid<>pg_backend_pid()""").split(',')))

def sample(pid,worker):
    cpu,rss,cmd=shell('ps','-p',pid,'-o','%cpu=,rss=,comm=').split(maxsplit=2)
    assert Path(cmd).resolve()==BIN.resolve()
    vm=shell('vm_stat')
    page=int(re.search(r'page size of (\d+)',vm)[1])
    available=sum(int(re.search(r'Pages '+k+r':\s+(\d+)',vm)[1]) for k in ['free','inactive','speculative'])*page
    locks,active,age=sql()
    return dict(t=int(time.time()*1000),cpu=float(cpu),rss=int(rss),free=available,locks=locks,active=active,age=age)

def q(values):
    if not values:return {'n':0}
    v=sorted(values)
    return dict(n=len(v),**{'p'+str(p):v[math.ceil(len(v)*p/100)-1] for p in [50,95,99,100]})

def summarize(samples,windows):
    return dict(**{k:q([s[k] for s in samples]) for k in ['cpu','rss','locks','age','active']},
        **{k:q([us for w in windows for us in (w[k] or [])]) for k in ['steps','commits','checkpoints']},
        **{k:max([w[k] for w in windows] or [0]) for k in ['pending_max','channel_max','online']},
        **{k:sum(w[k] for w in windows) for k in ['overflow','overruns','truncated']})

def run(n,layout,pets,duration,phases):
    if not __debug__: raise SystemExit('enabled assertions required')
    assert n in [10,25,50,100,150,200,300] and layout in ['same','spread'] and pets in [0,3] and 5<=duration<=300
    assert Path.cwd().resolve()==ROOT and ROOT==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')
    assert shutil.disk_usage(V).free>20*1024**3
    pid=(PROFILE/'server.pid').read_text().strip()
    assert pid.isdecimal() and sample(pid,None)['free']>3*1024**3
    folder=Path(tempfile.mkdtemp(prefix=f'load-{n}-{layout}-{pets}-',dir=V))
    print(folder.name,flush=True)
    creds=folder/'accounts.json'
    flags=['-n',str(n),'-layout',layout,'-pets',str(pets)]
    subprocess.run([V/'loadfixture',*flags,'-out',creds],check=True,env=ENV)
    samples=[]
    windows=[]
    stopped=None
    with SERVICE.open() as log,(folder/'client.json').open('x') as out:
        log.seek(0,2)
        with subprocess.Popen([V/'load','-accounts',creds,*flags,'-duration',str(duration)+'s','-phases',phases],
                env=ENV,stdout=out) as client:
            try:
                while client.poll() is None:
                    s=sample(pid,client)
                    samples.append(s)
                    for line in log:
                        if 'lrmm_sample ' in line:
                            windows.append(json.loads(line.split('lrmm_sample ')[1]))
                    if shutil.disk_usage(V).free<20*1024**3:
                        stopped='disk pressure'
                    if s['free']<3*1024**3 or s['rss']>2*1024**2 or s['age']>1500:
                        stopped='memory or lock pressure'
                    if len(samples)>=5 and min(r['cpu'] for r in samples[-5:])>500:
                        stopped='sustained CPU'
                    if len(windows)>=3 and all(q(w['steps'] or []).get('p95',0)>100000 for w in windows[-3:]):
                        stopped='world p95 over 100ms for 3 windows'
                    if stopped:
                        client.send_signal(signal.SIGINT)
                        break
                    time.sleep(1)
                client.wait(timeout=35)
            finally:
                if client.poll() is None:
                    client.send_signal(signal.SIGINT)
                    client.wait(timeout=40)
        time.sleep(2.2)
        for line in log:
            if 'lrmm_sample ' in line:
                windows.append(json.loads(line.split('lrmm_sample ')[1]))
    data=json.loads((folder/'client.json').read_text())
    (folder/'resource.json').write_text(json.dumps(dict(samples=samples,windows=windows)))
    summary=summarize(samples,windows)
    print(data.get('stop'),stopped,summary,flush=True)
    for phase in data.get('phases') or []:
        a,b=[dt.datetime.fromisoformat(phase[key+'_utc'].replace('Z','+00:00')).timestamp()*1000 for key in ['started','finished']]
        phase['service']=summarize([s for s in samples if a<=s['t']<=b],[w for w in windows if a<=w['end_ms']<=b])
        print(phase['phase'],phase['success'],phase['fail'],phase['errors'],phase['counts'],flush=True)
    data.update(resource=summary,stopped=stopped)
    (folder/'report.json').write_text(json.dumps(data,indent=2))
    if client.returncode or stopped or not windows or summary['online']!=n or summary['truncated'] or summary['steps'].get('p95',50000)>=50000:
        raise SystemExit(client.returncode or 4)

if __name__=='__main__':
    _,n,layout,pets,duration,phases=sys.argv
    run(int(n),layout,int(pets),int(duration),phases)

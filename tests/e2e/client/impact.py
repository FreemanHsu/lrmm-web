"""11B04: a single ten-player service replay on a dedicated empty local world."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile

from . import lab, recovery
from .compat.window import listen
from server.acceptance.v010.soak import watch

SOURCES = {
    's7f/client.go':'b8c24a247d6b567683e1d70ea02fdc5e69992e79c02762671550c6afcef6c97e',
    's7f/mini.go':'90d2ea454e1cfb456b2076cba5c20d6ee173d5859df5d5bb81cf73695d69bd26',
    'loadfixture/main.go':'2ee06ee4d2b191d6fe9783e49e47cd77b5b24216ca5b46d0ef75dcb4ab148ec1',
    'loadfixture/mini.go':'a25756a9276ad368fc74e78b4e657b2702e3d710732f45d49214e608ec959347',
    'v010/soak/watch.py':'9d731cce86a2c6ff4d70b694d4f32fbf2448fc7d21749e1dc710c5853a557ae8',
}
PHASES = 'baseline,move,chat,trade,slow,reconnect,combat'
N = 10


def build(out,root):
    src = lab.ROOT/'server/acceptance'
    assert root.parent==lab.LAB and re.fullmatch(r'rc[1-9][0-9]*load',root.name)
    for file,sha in SOURCES.items():
        assert lab.digest(lab.owned(src/file))==sha
    template = src/'loadfixture/mini.go'
    text = template.read_text()
    assert text.count('"/Users/jun/lrmm-v010"')==1
    # Keep both candidate cluster guards, source pins and the original output boundary.
    (out/'fixture.go').write_text(text.replace('"/Users/jun/lrmm-v010"',json.dumps(str(root))))
    overlay = out/'overlay.json'
    lab.save(overlay,dict(Replace={str(template):str(out/'fixture.go')}))
    env = dict(lab.restricted_env(), GOPATH=str(lab.ROOT/'var/s1/go'), GOCACHE=str(lab.ROOT/'var/s1/buildcache'),
               GOENV='off', GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local')
    for srcname,name in [('loadfixture','fixture'),('s7f','load')]:
        subprocess.run(['/opt/homebrew/bin/go','build','-overlay',overlay,'-mod=readonly','-tags','v010mini',
                        '-trimpath','-buildvcs=false','-o',out/name,'./acceptance/'+srcname],
                       cwd=src.parent,check=True,env=env)
    return {k:lab.digest(out/k) for k in ('fixture.go','fixture','load')}


def validate(data):
    assert not data.get('stop') and data['exit']==0 and data['simulated']==N and data['browsers']==0
    assert data['duration_seconds']==20 and data['layout']=='same' and data['pets_per_player']==3
    obs=data['observed']
    assert (obs['ready'],obs['pets'],list(obs['map_counts'].values()))==(N,3*N,[N])
    assert data['cleanup']['fail']==0 and data['cleanup']['actions']['logout']==N
    assert [p['phase'] for p in data['phases']]==PHASES.split(',')
    for p in data['phases']:
        c=p['counts']
        assert 0<=p['fail']<=p['requests']*.05 and p['requests']>0
        assert p['latency_ms']['p95']<=2000 and p['frame_age_ms']['p95']<=3000
        assert not any(c.get(k) for k in ('stream_dropped','stream_gap','invalid_frame','unexpected_peer',
            'lost_at_probe','probe_failed','inactive_player','resync_failed','trade_failed'))
        if p['phase']=='trade':
            assert c['trades_verified']==N//2
        if p['phase']=='reconnect':
            assert c['resynced']==N
        if p['phase'] in ('move','slow','reconnect'):
            assert c['move_accepted']>0 and p['frame_age_ms']['n']>0
        if p['phase']=='slow':
            assert p['slow_age_ms']['n']>0
        if p['phase']=='chat':
            assert c['chat_sent']>0
        if p['phase']=='combat':
            assert c['attack_started']>0


def replay(name):
    assert re.fullmatch(r'rc[1-9][0-9]*load',name)
    site=lab.Installation(name)
    assert all(site.check()[k]==0 for k in ('active','characters','accounts'))
    assert listen(site)==['127.0.0.1:18975','[::1]:18974']
    out=site.root/'var/s7'
    out.mkdir(mode=0o700)
    print(out,flush=True)
    tools=build(out,site.root)
    pid=str(site.pids[0])
    # Bind the existing sampler to this process only. Never use its mini launcher.
    watch.ROOT,watch.PROFILE,watch.V=site.root,site.profile,out
    watch.LOG=lab.owned(site.profile/'service.log',private=True)
    assert Path(lab.owned(site.profile/'pgbin').read_text().strip()).resolve()==site.bin
    def metrics(sql):
        row,=site.query("select row_to_json(s) from ("+sql+") as s(locks,busy,age)")
        assert set(row)=={'locks','busy','age'}
        return '|'.join(str(row[k]) for k in ('locks','busy','age'))
    watch.query=metrics
    assert not watch.guard([watch.sample(pid)],[])
    first,=site.query(recovery.audit_sql())
    assert not any(first['stats'].values())
    lab.save(out/'before.json',first)
    lab.save(out/'identity.json',dict(site.proof,cluster=site.system_id,tools=tools,pid=pid))
    assert site.check()==site.baseline
    with (out/'fixture.id').open('x') as f:
        f.write(str(site.root)+' '+site.system_id+'\n')
    flags=['-n',str(N),'-layout','same','-pets','3']
    creds=out/'accounts.json'
    subprocess.run([out/'fixture',*flags,'-out',creds],cwd=site.root,check=True,env=lab.restricted_env(),timeout=120)
    assert site.check()==dict(site.baseline,accounts=N,characters=N,gold=100*N)
    cmd=[out/'load','-accounts',lab.owned(creds,private=True),*flags,'-duration','20s','-phases',PHASES]
    signals=(signal.SIGINT,signal.SIGTERM,signal.SIGHUP)
    previous={s:signal.getsignal(s) for s in signals}
    try:
        for s in signals:
            signal.signal(s,watch.request_stop)
        status,stopped=watch.monitor(out,cmd,pid)
    finally:
        for s,handler in previous.items():
            signal.signal(s,handler)
    lab.save(out/'exit.json',dict(code=status,stop=stopped))
    assert site.check()['active']==0
    totals,last,_=recovery.snapshot(site,out/'closed')
    delta={k:last['stats'][k]-v for k,v in first['stats'].items()}
    lab.save(out/'delta.json',delta)
    assert not status and not stopped and watch.accounting(delta,N,'same',1)
    assert all(delta[k]>0 for k in ('kills','hero_xp','combat_gp'))
    data=json.loads((out/'client.json').read_bytes())
    finish(site,out,totals,data,delta,last)


def verify_streams(data, stats):
    """S7F slow readers may detach. Require full recovery and exact accounting."""
    slow, = [p for p in data['phases'] if p['phase']=='slow']
    for phase in data['phases']:
        if phase is not slow:
            assert phase['service']['overflow']==0
            assert not phase['counts'].get('slow_detached')
    count=slow['counts'].get('slow_detached',0)
    assert stats['overflow']==slow['service']['overflow']==count==slow['fail']
    assert slow['errors']==({'social/view/INVALID_PHASE':count} if count else {})
    assert slow['counts']['resynced']==slow['counts']['disconnect']==count+N//10


def finish(site,out,totals,data,delta,last):
    validate(data)
    coverage={}
    stats,_=watch.measure(out,data['phases'],N,coverage)
    assert not coverage['issues'] and stats['online']==N and not stats['truncated']
    verify_streams(data,stats)
    assert stats['steps']['p95']<50000 and site.check()==totals
    lab.save(out/'result.json',dict(data,resource=stats,coverage=coverage,delta=delta,checks=len(last['checks'])))
    print('audited',len(last['checks']),'online',stats['online'],'steps',stats['steps'],flush=True)


if __name__=='__main__':
    if not __debug__ or Path.cwd()!=lab.ROOT:
        raise SystemExit('expected client-11 root and assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=[k for k in lab.PINS if k.endswith('load')])
    parser.add_argument('--build-only',action='store_true')
    args=parser.parse_args()
    if args.build_only:
        os.umask(0o077)
        print(build(Path(tempfile.mkdtemp(dir=lab.ROOT/'var/client11',prefix='impact-')),lab.LAB/args.name))
    else:
        replay(args.name)

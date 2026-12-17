"""11B02 independent GC diagnostic; never use these frames as foreground evidence.

Run serially from the client-11 worktree with an idle, verified installation and perf A:
  .venv/bin/python -B -m server.acceptance.client11.performance.retention base
  .venv/bin/python -B -m server.acceptance.client11.performance.retention rc3
  .venv/bin/python -B -m server.acceptance.client11.performance.retention --compare LEFT RIGHT

The first paired crossing/reconnect warms both maps and the reconnection path. Repeated
checkpoints are at the same stopped position and player population. Raw DOM counters
include uncollected nodes. Connected elements count only nodes in the live document.
A review flag is a signal for investigation, not a leak verdict or acceptance waiver.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile
import time
from statistics import median

from server.acceptance.client11 import lab
from server.acceptance.client11.performance import run
from server.acceptance.s1 import browser as ui

ROUNDS = 4
INTERVAL = 650
WINDOW = 3
METRICS = ('Nodes','JSEventListeners','JSHeapUsedSize','Documents','Frames',
           'domNodes','domListeners','domDocuments','connected','streams','pending')
STABLE = run.MAP+'[data-cell="215,30"][data-moving=false][data-pets="3"][data-peers="0"]'
LIVE = """() => {
 const c=document.getElementById('world'), m=document.querySelector('main');
 return {clock:performance.now(),connected:document.getElementsByTagName('*').length,
         foreground:document.hasFocus()&&!document.hidden, ready:!m.inert&&m.dataset.sync==='ready'&&!c.hidden,
         zone:c.dataset.map,entry:Number(c.dataset.entry),cell:c.dataset.cell,moving:c.dataset.moving,
         pets:c.dataset.pets,peers:c.dataset.peers};
}"""


def metrics(m):
    view = m.p.evaluate(LIVE)
    values = m.session.send('Performance.getMetrics')['metrics']
    counts = m.session.send('Memory.getDOMCounters')
    row = {v['name']:v['value'] for v in values if v['name'] in METRICS}
    row.update(view, domNodes=counts['nodes'], domListeners=counts['jsEventListeners'],
               domDocuments=counts['documents'], streams=len(m.streams), pending=len(m.pending))
    assert all(k in row for k in METRICS)
    return row


def collect(m):
    # Two collections separated by a task turn allow weak callbacks and finalizers to run.
    m.session.send('HeapProfiler.collectGarbage')
    m.p.wait_for_timeout(120)
    m.session.send('HeapProfiler.collectGarbage')


def checkpoint(m, stage, cycle, output):
    m.p.locator(STABLE).wait_for()
    m.p.wait_for_timeout(1700)
    # Bound observer allocations just as in the original run. The original monitor and
    # observe.js are imported as-is, in a new process and with a new output directory.
    m.flush()
    window = dict(stage=stage, cycle=cycle)
    for key in ('before','after'):
        if key == 'after':
            collect(m)
            window['collected'] = metrics(m)
        samples = []
        for _ in range(WINDOW):
            m.p.wait_for_timeout(INTERVAL)
            samples.append(metrics(m))
        window[key] = samples
    with (output/'windows.jsonl').open('a') as stream:
        print(json.dumps(window), file=stream)
    print(stage, cycle, {k:window['collected'][k] for k in ('connected','Nodes','JSEventListeners',
          'JSHeapUsedSize','streams','pending')}, flush=True)
    assert not m.errors, m.errors
    return window


def reconnect(m, package):
    p = m.p
    initial = m.paths['/api/events']
    try:
        p.context.set_offline(True)
        p.locator('main[data-sync=waiting]').wait_for()
        p.wait_for_timeout(1500)
        hidden=p.locator('#world').is_hidden()
        locked=p.locator('main').evaluate('e=>e.inert')
        m.mark('detached', streams=len(m.streams), pending=len(m.pending), hidden=hidden, locked=locked)
        # The baseline keeps an inert stale scene. The candidate must retire it.
        assert locked and hidden==(package!=lab.PINS['base'])
    finally:
        start = time.monotonic()
        p.context.set_offline(False)
    ui.phase(p,'online')
    p.locator(STABLE).wait_for()
    assert m.paths['/api/events'] > initial and m.paths['/api/login'] == 1
    m.mark('restored', streams=len(m.streams), elapsed_ms=(time.monotonic()-start)*1000)


def trip(m):
    for dest in ('066','050'):
        m.p.locator('#walk-destination').select_option(dest)
        req = run.click_move(m.p, '#walk-start')
        assert req['action']=='navigate' and req['destination']==dest
        m.p.locator(f'#world[data-map="{dest}"][data-moving=false]').wait_for(timeout=90000)
        m.mark('arrived', destination=dest)


def series(values):
    changes = [b-a for a,b in zip(values,values[1:])]
    return dict(values=values, delta=values[-1]-values[0], low=min(values), high=max(values),
                steps=changes, rising=bool(changes) and all(d>0 for d in changes))


def measurements(windows):
    result = {}
    for key in METRICS:
        before = [median(s[key] for s in w['before']) for w in windows]
        gc = [w['collected'][key] for w in windows]
        after = [median(s[key] for s in w['after']) for w in windows]
        result[key] = dict(before=series(before), collected=series(gc), after=series(after),
                           released=[a-b for a,b in zip(before,gc)])
    return result


def summarize(windows):
    expected = [('initial',0)]+[(stage,n) for n in range(1,ROUNDS+1)
                                 for stage in ('travel','reconnect')]+[('idle',ROUNDS)]
    assert [(w['stage'],w['cycle']) for w in windows] == expected
    first = windows[0]['collected']['entry']
    issues = []
    for w in windows:
        assert len(w['before']) == len(w['after']) == WINDOW
        samples = w['before'] + [w['collected']] + w['after']
        for s in samples:
            assert s['entry']==first+2*w['cycle'] and s['zone']=='050' and s['cell']=='215,30'
            assert s['pets']=='3' and s['peers']=='0' and s['moving']=='false'
            if not s['foreground'] or not s['ready']:
                issues.append('unstable foreground')
            if s['streams'] != 1:
                issues.append('subscription count')
        if all(s['pending'] for s in samples):
            issues.append('persistent pending requests')
    result = {}
    for stage in ('travel','reconnect'):
        rows = [w for w in windows if w['stage']==stage]
        result[stage] = measurements(rows)
        for k,v in result[stage].items():
            if v['collected']['rising'] or v['after']['rising']:
                issues.append(stage+' rising '+k)
    result['warm_to_idle'] = measurements([windows[2],windows[-1]])
    result['last_to_idle'] = measurements(windows[-2:])
    result['all'] = measurements(windows)
    result['review'] = sorted(set(issues))
    return result


def compared(left, right):
    keys = ('platform','chrome','viewport','screen','scripts','args','headed','origin','schema','catalog')
    def read(path):
        assert json.loads((path/'closed.json').read_text())['clean']
        meta = json.loads((path/'meta.json').read_text())
        windows = [json.loads(line) for line in (path/'windows.jsonl').read_text().splitlines()]
        report = summarize(windows)
        assert report == json.loads((path/'retention.json').read_text())
        return meta, report
    a,x = read(left)
    b,y = read(right)
    assert a['package']==lab.PINS['base'] and b['package'] in set(lab.PINS.values())-{a['package']}
    assert all(a[k]==b[k] for k in keys)
    assert b['binary']==lab.binary_for(b['package'])
    assert a['origin']==lab.BASE and a['binary']==lab.BINARY and a['catalog']==lab.CONTENT
    def extract(r):
        return {stage:{k:dict(collected=v['collected']['values'],after=v['after']['values'],
                              released=v['released']) for k,v in r[stage].items()}
                for stage in ('travel','reconnect','warm_to_idle')}
    return dict(baseline=extract(x), candidate=extract(y), baselineReview=x['review'], candidateReview=y['review'])


def diagnostic(site, out):
    windows = []
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=False,
                                     args=run.CHROME_ARGS, ignore_default_args=run.NORMAL_BACKGROUND)
        p = monitor = None
        try:
            p, monitor = run.login(browser,'A',out)
            p.bring_to_front()
            p.wait_for_function('!document.hidden && document.hasFocus()')
            run.population(p,False)
            meta = dict(site.proof, chrome=browser.version, platform=platform.platform(), headed=True,
                        viewport=run.VIEW, args=run.CHROME_ARGS, rounds=ROUNDS,
                        scripts={k:lab.digest(run.HERE/k) for k in ('run.py','observe.js','retention.py')},
                        screen=p.evaluate('({width:screen.width,height:screen.height,dpr:devicePixelRatio})'))
            lab.save(out/'meta.json', meta)
            start = monitor.paths['/api/move']
            windows.append(checkpoint(monitor,'initial',0,out))
            for n in range(1,ROUNDS+1):
                trip(monitor)
                windows.append(checkpoint(monitor,'travel',n,out))
                reconnect(monitor,site.proof['package'])
                windows.append(checkpoint(monitor,'reconnect',n,out))
            p.wait_for_timeout(6000)
            windows.append(checkpoint(monitor,'idle',ROUNDS,out))
            assert monitor.paths['/api/move'] == start+2*ROUNDS and not monitor.paths['/api/game']
            assert monitor.paths['/api/login'] == 1
            result = summarize(windows)
            lab.save(out/'retention.json',result)
            print('review',result['review'],flush=True)
        finally:
            try:
                if p:
                    ui.logout(p)
                    p.context.close()
            finally:
                browser.close()
                if monitor:
                    monitor.trace.close()
                    monitor.samples.close()
    after = site.check()
    for k in ('active','accounts','characters','gold','bank'):
        assert after[k] == site.baseline[k]
    lab.save(out/'closed.json',dict(clean=True))


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',nargs='?',choices=tuple(lab.PINS))
    parser.add_argument('--compare',nargs=2,type=Path)
    args = parser.parse_args()
    if args.compare and not args.package:
        print(json.dumps(compared(*args.compare),indent=2))
        return
    if args.compare or not args.package:
        parser.error('choose one package or --compare BASELINE CANDIDATE')
    site = lab.Installation(args.package)
    assert site.baseline['active'] == 0
    ui.BASE, ui.URL = lab.BASE, lab.BASE+'/?mode=remake'
    ui.credentials = {'A':site.players('perf')['A']}
    for key in list(os.environ):
        if key.startswith(('S1_', 'PG', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[key]
    parent = lab.ROOT/'var/client11'
    assert parent.resolve()==parent
    parent.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix='retention-'+args.package+'-', dir=parent))
    print(out,flush=True)
    diagnostic(site,out)


if __name__=='__main__':
    main()

"""11B02. Chrome foreground chase and separate resource/transition probes."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from server.acceptance.client11.lab import Installation, BASE, ROOT, PINS, save, digest
from server.acceptance.client11.performance.report import summary, assess
from server.acceptance.s1 import browser as ui

HERE = Path(__file__).resolve().parent
VIEW = {'width': 1366, 'height': 768}
CHROME_ARGS = ['--no-proxy-server','--enable-features=ThrottleMainFrameTo60Hz']
NORMAL_BACKGROUND = ['--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding',
                     '--disable-background-timer-throttling']
MAP = '#world[data-map="050"]'
TARGETS = {41: '人龙', 77: '恶灵'}


class Monitor:
    def __init__(self, page, out):
        self.p, self.out = page, out
        self.session = page.context.new_cdp_session(page)
        self.session.send('Performance.enable')
        self.errors, self.pending, self.streams = [], set(), set()
        self.paths = Counter()
        self.peak = 0
        self.trace = (out/'network.jsonl').open('x', buffering=1)
        self.samples = (out/'samples.jsonl').open('x', buffering=1)
        page.on('request', self.request)
        page.on('requestfinished', lambda r:self.done(r, 'end'))
        page.on('requestfailed', lambda r:self.done(r, 'failed'))
        page.on('response', self.response)
        page.on('pageerror', lambda e:self.errors.append(type(e).__name__))

    def mark(self, kind, **data):
        self.trace.write(json.dumps(dict(at=time.time(), kind=kind, **data))+'\n')

    def request(self, r):
        if not r.url.startswith(BASE+'/'):
            self.errors.append('unexpected origin')
            return
        path = urlsplit(r.url).path
        self.paths[path] += 1
        if path == '/api/events':
            self.streams.add(r)
        if path.startswith('/api/'):
            if path != '/api/events':
                self.pending.add(r)
                self.peak = max(self.peak, len(self.pending))
            self.mark('request', path=path, pending=len(self.pending), streams=len(self.streams))

    def done(self, r, kind):
        self.streams.discard(r)
        self.pending.discard(r)
        path = urlsplit(r.url).path
        if path.startswith('/api/'):
            self.mark(kind, path=path, pending=len(self.pending), streams=len(self.streams))

    def response(self, r):
        path = urlsplit(r.url).path
        if path.startswith('/api/'):
            self.mark('response', path=path, status=r.status)
        elif r.status >= 400 and path != '/favicon.ico':
            self.errors.append((path, r.status))

    def flush(self):
        batch = self.p.evaluate('c11Perf.drain()')
        values = self.session.send('Performance.getMetrics')['metrics']
        metrics = {r['name']:r['value'] for r in values if r['name'] in
                   ('JSHeapUsedSize','Nodes','Documents','JSEventListeners','Frames')}
        assert 'JSHeapUsedSize' in metrics and 'JSEventListeners' in metrics
        batch['metrics'] = [dict(metrics, http=len(self.pending), streams=len(self.streams),
                                 at=batch.pop('clock'),phase=batch.pop('phase'))]
        self.samples.write(json.dumps(batch, separators=(',', ':'))+'\n')


def phase(page, name):
    return page.evaluate('name=>c11Perf.phase(name)', name)


def login(browser, key, folder=None):
    # Playwright route() disables the HTTP cache. The verified package already
    # enforces a same-origin CSP. Observe requests without interception.
    ctx = browser.new_context(viewport=VIEW, service_workers='block')
    p = ctx.new_page()
    p.set_default_timeout(15000)
    monitor = Monitor(p, folder) if folder else None
    p.goto(ui.URL)
    ui.phase(p, 'offline')
    if monitor:
        monitor.session.send('Emulation.setFocusEmulationEnabled', {'enabled':False})
        p.evaluate((HERE/'observe.js').read_text())
    role, = ui.login(p, key)
    assert (role['type'], role['level'], role['map']) == (0, 40, '050')
    p.locator('#character-selection label').filter(has_text=role['name']).click()
    with p.expect_response(BASE+'/api/characters/select') as answer:
        ui.click(p, '进入游戏')
    assert answer.value.status==202
    ui.phase(p, 'online')
    p.locator(MAP+f'[data-player="{role["id"]}"][data-pets="3"]').wait_for()
    if role['cell'] != [215,30]:
        position(p)
        if monitor:
            monitor.mark('setup-position')
    return p, monitor


def click_move(p, selector):
    with p.expect_response(BASE+'/api/move') as response:
        p.locator(selector).click()
    assert response.value.status==200, (selector,response.value.status)
    return response.value.request.post_data_json


def position(p):
    for field, val in [('x','215'),('y','30')]:
        p.locator('#path-'+field).fill(val)
    click_move(p,'#path-go')
    p.locator(MAP+'[data-cell="215,30"][data-moving=false]').wait_for(timeout=90000)


def population(p, pair):
    n = int(pair)
    p.locator(MAP+f'[data-pets="3"][data-peers="{n}"][data-peer-pets="{3*n}"]').wait_for()
    for kind, label in TARGETS.items():
        row = p.locator(f'#monster-list option[data-kind="{kind}"]')
        row.wait_for(state='attached')
        assert label in row.text_content()


def follow(p, kind):
    choice = p.locator(f'#monster-list option[data-kind="{kind}"]').get_attribute('value')
    p.locator('#monster-list').select_option(choice)
    body = click_move(p,'#battle-approach')
    assert body['action']=='move'
    return [body['x'], body['y']]


def chase(monitor, peer, smoke):
    p = monitor.p
    p.bring_to_front()
    p.wait_for_function('!document.hidden && document.hasFocus()')
    population(p, peer is not None)
    if peer:
        population(peer, True)
    p.wait_for_timeout(1500)
    monitor.flush()
    start = phase(p,'chase')
    deadline = time.monotonic() + (12 if smoke else 603)
    i = 0
    while time.monotonic()<deadline:
        then = time.monotonic()
        kind = (41,77)[i%2]
        goal = follow(p,kind)
        if peer:
            follow(peer, (77,41)[i%2])
        monitor.mark('approach', species=kind, goal=goal)
        i += 1
        if i%10==0:
            monitor.flush()
            assert not monitor.errors
        if i%60==0:
            print('approach',i,flush=True)
        p.wait_for_timeout(max(0, 1000*(then+1-time.monotonic())))
    elapsed = phase(p,'warmup')-start
    monitor.flush()
    return dict(ms=elapsed, moves=i, action='alternate battle-approach, no attack')


def travel(monitor):
    p = monitor.p
    times = []
    for dest in ['066','050']*3:
        p.locator('#walk-destination').select_option(dest)
        start = p.evaluate('performance.now()')
        click_move(p,'#walk-start')
        p.locator(f'#world[data-map="{dest}"][data-moving=false]').wait_for(timeout=90000)
        finish = p.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>resolve(performance.now())))')
        monitor.mark('travel', destination=dest, click_window_ms=finish-start)
        times.append(finish-start)
    return times


def faults(monitor):
    p = monitor.p
    times = []
    for _ in range(2):
        logins, streams = monitor.paths['/api/login'],monitor.paths['/api/events']
        p.context.set_offline(True)
        try:
            p.locator('main[data-sync="waiting"]').wait_for()
            p.wait_for_timeout(1500)
        finally:
            start = time.monotonic()
            p.context.set_offline(False)
        ui.phase(p,'online')
        p.locator(MAP).wait_for()
        p.wait_for_timeout(200)
        times.append((time.monotonic()-start)*1000)
        monitor.mark('recovered', ms=times[-1], streams=len(monitor.streams))
        assert monitor.paths['/api/login']==logins and monitor.paths['/api/events']>streams
    return times


def probes(monitor):
    p = monitor.p
    phase(p,'scale')
    factors = []
    try:
        for scale in (1.25,1.5):
            monitor.session.send('Emulation.setPageScaleFactor', {'pageScaleFactor':scale})
            p.wait_for_timeout(1000)
            factors.append(p.evaluate('visualViewport.scale'))
    finally:
        monitor.session.send('Emulation.setPageScaleFactor', {'pageScaleFactor':1})
    phase(p,'background')
    monitor.session.send('Emulation.setFocusEmulationEnabled', {'enabled':False})
    window = monitor.session.send('Browser.getWindowForTarget')['windowId']
    other = p.context.new_page()
    try:
        second = p.context.new_cdp_session(other)
        second.send('Emulation.setFocusEmulationEnabled', {'enabled':False})
        assert second.send('Browser.getWindowForTarget')['windowId']==window
        other.bring_to_front()
        other.wait_for_function('document.hasFocus()')
        other.wait_for_timeout(2200)
        monitor.session.send('Emulation.setFocusEmulationEnabled', {'enabled':False})
        hidden = p.evaluate('document.hidden')
        unfocused = p.evaluate('!document.hasFocus()')
    finally:
        other.close()
        p.bring_to_front()
    monitor.session.send('Emulation.setFocusEmulationEnabled', {'enabled':False})
    p.wait_for_function('!document.hidden && document.hasFocus()')
    p.wait_for_timeout(1000)
    phase(p,'travel')
    travels = travel(monitor)
    phase(p,'offline')
    reconnects = faults(monitor)
    return dict(visual_viewport=factors,hidden=hidden,unfocused=unfocused,travel_ms=travels,reconnect_ms=reconnects)


def run(args, site, out):
    pair = args.mode=='pair'
    with ui.sync_playwright() as pw:
        def launch(headless):
            return pw.chromium.launch(executable_path=ui.CHROME,headless=headless,args=CHROME_ARGS,
                                      ignore_default_args=NORMAL_BACKGROUND)
        peer_browser = launch(True) if pair else None
        browser = launch(False)
        pages, monitor = [], None
        try:
            peer = None
            if pair:
                peer, _ = login(peer_browser,'B')
                pages.append(peer)
            p, monitor = login(browser,'A',out)
            pages.append(p)
            meta = dict(site.proof, chrome=browser.version, platform=platform.platform(), mode=args.mode,
                        trial=args.trial, smoke=args.smoke, viewport=VIEW, chrome_args=CHROME_ARGS, headed=True, peer_headless=pair,
                        scripts={n:digest(HERE/n) for n in ('run.py','observe.js','report.py')},
                        commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                        screen=p.evaluate('({width:screen.width,height:screen.height,dpr:devicePixelRatio})'))
            save(out/'meta.json',meta)
            effort = chase(monitor,peer,args.smoke)
            if peer:
                position(peer)
            extra = probes(monitor)
            monitor.flush()
            result = summary(out)
            issues = assess(result,args.mode,args.smoke)
            if not extra['hidden']:
                issues.append('document.hidden not observed')
            if not extra['unfocused']:
                issues.append('focus loss not observed')
            if extra['visual_viewport'] != [1.25,1.5]:
                issues.append('visual viewport scale not observed')
            if monitor.errors or monitor.pending or len(monitor.streams)!=1 or monitor.paths['/api/login']!=1:
                issues.append('request, script or subscription anomaly')
            if monitor.paths['/api/move'] != effort['moves']+6+int(bool(result['setup_moves'])):
                issues.append('unexpected movement count')
            result.update(extra, chase=effort, issues=issues, errors=monitor.errors,
                          http_peak=monitor.peak, requests=dict(monitor.paths))
            save(out/'run.json',result)
            print(result['ready'],result['second_frame'],issues,flush=True)
        finally:
            try:
                for page in reversed(pages):
                    ui.logout(page)
                    page.context.close()
            finally:
                browser.close()
                if peer_browser:
                    peer_browser.close()
                if monitor:
                    monitor.trace.close()
                    monitor.samples.close()
    assert site.check()['active']==0
    save(out/'closed.json',dict(clean=True))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('package', choices=tuple(PINS))
    parser.add_argument('mode', choices=('solo','pair'))
    parser.add_argument('trial', type=int, choices=(1,2,3))
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    site = Installation(args.package)
    assert site.baseline['active']==0
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.credentials = {k:(os.environ.pop('S1_USER_'+k),os.environ.pop('S1_PASS_'+k))
                      for k in ('AB' if args.mode=='pair' else 'A')}
    assert len({u for u,_ in ui.credentials.values()})==len(ui.credentials)
    for key in list(os.environ):
        if key.startswith(('S1_','PG','LRMM_','PWDEBUG','DEBUG')):
            del os.environ[key]
    parent = ROOT/'var/client11'
    assert parent.resolve()==parent
    parent.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f'perf-{args.package}-{args.mode}-{args.trial}-',dir=parent))
    print(out,flush=True)
    run(args,site,out)


if __name__=='__main__':
    main()

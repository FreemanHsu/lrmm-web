"""11B02 side probe, kept separate from the three frozen sampling files."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback
from urllib.parse import urlsplit

from tests.e2e.client import lab
from .. import run
from .checks import analyze, same_machine

HERE=Path(__file__).resolve().parent
PARENT=lab.ROOT/'var/client11'
NAMES=('base2','rc6perf')
ui=run.ui


def scripts():
    own={n:lab.digest(HERE/n) for n in ('main.py','checks.py','observe.js')}
    formal={'formal-'+n:lab.digest(run.HERE/n) for n in ('run.py','report.py','observe.js')}
    return {**own,**formal}


def inspect_page(p,phase,out,elapsed):
    ui.phase(p,'online')
    p.wait_for_function('()=>!!window.c11Cache?.marks.usable')
    observed=elapsed()
    run.population(p,False)
    p.locator('#center').click()
    p.wait_for_timeout(450)
    shot=p.evaluate('c11Cache.snapshot()')
    lab.save(out/(phase+'.json'),shot)
    p.locator('#world').screenshot(path=out/(phase+'.png'))
    return shot,observed


def probe(browser,site,out,elapsed,launch):
    ctx=browser.new_context(viewport=run.VIEW,service_workers='block')
    ctx.add_init_script(path=HERE/'observe.js')
    p=ctx.new_page()
    p.set_default_timeout(20000)
    cdp=ctx.new_cdp_session(p)
    cdp.send('Emulation.setFocusEmulationEnabled',{'enabled':False})
    p.bring_to_front()
    counts=Counter()
    streams=Counter()
    errors=[]
    calls=[]
    stage='cold'

    def request(req):
        if not req.url.startswith(lab.BASE+'/'):
            errors.append('unexpected origin')
            return
        path=urlsplit(req.url).path
        if path.startswith('/api/'):
            counts[path]+=1
            if path=='/api/events':
                streams[stage]+=1
            # Preserve no query, body, operation identifier, header or cookie.
            calls.append(dict(stage=stage,at=elapsed(),path='/'.join(path.split('/')[:3]),method=req.method))

    def response(r):
        path=urlsplit(r.url).path
        if r.status>=400 and not path.startswith('/api/') and path!='/favicon.ico':
            errors.append('asset '+str(r.status))
    p.on('request',request)
    p.on('response',response)
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.on('websocket',lambda _:errors.append('websocket'))
    try:
        start=elapsed()
        assert p.goto(ui.URL).status==200
        p.wait_for_function('()=>!!window.c11Cache?.marks.lobby')
        role,=ui.login(p,'A')
        assert (role['type'],role['level'],role['map'],role['cell'])==(0,40,'050',[215,30])
        p.locator('#character-selection label').filter(has_text=role['name']).click()
        with p.expect_response(lab.BASE+'/api/characters/select') as selected:
            ui.click(p,'进入游戏')
        assert selected.value.status==202
        cold,observed=inspect_page(p,'cold',out,elapsed)
        screen="""()=>({width:screen.width,height:screen.height,dpr:devicePixelRatio,
            scale:visualViewport.scale,w:innerWidth,h:innerHeight})"""
        display=p.evaluate(screen)
        assert (display['w'],display['h'],display['scale'])==(1366,768,1)
        assert cold['world']['player']==role['id']
        lab.save(out/'meta.json',dict(site.proof,system_id=site.system_id,chrome=browser.version,
            host=hashlib.sha256(platform.node().encode()).hexdigest(),platform=platform.platform(),
            screen=display,viewport=run.VIEW,args=run.CHROME_ARGS,scripts=scripts(),
            rules=site.baseline['rules_digest'],head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
        stage='hot'
        with p.expect_response(lab.BASE+'/api/state') as state:
            assert p.reload().status==200
        assert state.value.status==200
        restored=state.value.json()
        assert restored['ready'] and restored['world']['player']['id']==role['id']
        hot,_=inspect_page(p,'hot',out,elapsed)
        assert p.evaluate(screen)==display and hot['world']['player']==role['id']
        assert hot['world']['entry']==str(restored['entry_generation'])
        stage='logout'
        ui.logout(p)
        assert p.locator('#world').is_hidden() and not p.locator('#world[data-player],#world[data-map]').count()
        assert not p.locator('#character-selection label').count()
        assert not counts['/api/move'] and not counts['/api/game']
        return dict(process_ms=dict(launch=launch,before_navigation=start,observed_usable=observed),
                    login=counts['/api/login'],select=counts['/api/characters/select'],logout=counts['/api/logout'],
                    restored=True,streams=dict(streams),errors=errors)
    finally:
        try:
            if not p.is_closed():
                if p.locator('main[data-phase=online]').count() and not counts['/api/logout']:
                    ui.logout(p)
                elif p.locator('main[data-phase=selecting]').count():
                    ui.click(p,'取消选角')
                    ui.phase(p,'offline')
        finally:
            lab.save(out/'calls.json',calls)
            ctx.close()


def collect(name):
    site=lab.Installation(name)
    assert site.baseline['active']==0
    ui.BASE,ui.URL=lab.BASE,lab.BASE+'/?mode=remake'
    ui.credentials={'A':site.players('perf')['A']}
    assert PARENT.resolve()==PARENT
    PARENT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=PARENT,prefix='cachecheck-'+name+'-'))
    print(out,flush=True)
    with ui.sync_playwright() as pw:
        start=time.monotonic()
        def elapsed():
            return (time.monotonic()-start)*1000
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=False,args=run.CHROME_ARGS,
                                   ignore_default_args=run.NORMAL_BACKGROUND)
        try:
            details=probe(browser,site,out,elapsed,elapsed())
        finally:
            browser.close()
    final=site.check()
    for k in ('active','accounts','characters','gold','bank'):
        assert final[k]==site.baseline[k]
    lab.save(out/'closed.json',dict(details,clean=True))
    data=dict(details,clean=True)
    for phase in ('cold','hot'):
        data[phase]=json.loads((out/(phase+'.json')).read_text())
    result=analyze(data)
    lab.save(out/'result.json',result)
    print(json.dumps(result,indent=2))


def replay(path,name):
    path=path.absolute()
    assert path.parent==PARENT and path.name.startswith('cachecheck-'+name+'-')
    lab.owned(path,directory=True,private=True)
    def load(k):
        return json.loads(lab.owned(path/(k+'.json'),private=True).read_bytes())
    meta=load('meta')
    assert meta['installation']==str(lab.LAB/name) and meta['package']==lab.PINS[name]
    assert meta['binary']==lab.binary_for(meta['package']) and meta['origin']==lab.BASE
    assert meta['scripts']==scripts() and meta['viewport']==run.VIEW and meta['args']==run.CHROME_ARGS
    details=load('closed')
    calls=load('calls')
    assert Counter(v['stage'] for v in calls if v['path']=='/api/events')==details['streams']
    assert [v['path'] for v in calls if v['method']=='POST' and v['path'] in
            ('/api/login','/api/characters','/api/logout','/api/move','/api/game')]==[
            '/api/login','/api/characters','/api/logout']
    result=analyze(dict(details,cold=load('cold'),hot=load('hot')))
    assert result==load('result')
    return meta,result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('name',choices=NAMES,nargs='?')
    parser.add_argument('--compare',nargs=2,type=Path)
    args=parser.parse_args()
    assert Path.cwd()==lab.ROOT and bool(args.name)!=bool(args.compare)
    for k in list(os.environ):
        if k.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[k]
    if args.name:
        collect(args.name)
    else:
        a,x=replay(args.compare[0],NAMES[0])
        b,y=replay(args.compare[1],NAMES[1])
        same_machine(a,b)
        assert a['system_id']!=b['system_id']
        print(json.dumps(dict(chrome=a['chrome'],baseline=x,candidate=y),indent=2))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(lab.ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None

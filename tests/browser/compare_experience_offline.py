"""Compare two committed web trees against the same isolated Chrome fixture.
Only static files from git or their hash-pinned private cache are served.
"""
from argparse import ArgumentParser
import hashlib
import json
import mimetypes
from pathlib import Path
import subprocess

from playwright.sync_api import sync_playwright

from offline_page import ROOT, CHROME, GUARD, request_kind, static_files
from test_world_shell_offline import ORIGIN, VIEWPORTS

BASE = 'a8b3efca8627d4a148be7282798a7813dda9fa30'
HISTORY = ROOT/'docs/evidence/t716-pet-heal-actual02/report.json'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def resources(ref, previous):
    files = {p.relative_to(ROOT/'web').as_posix(): p for p in static_files()}
    manifest = json.loads(git('show', ref+':assets-manifest.json'))['files']
    for name, record in manifest.items():
        path = files[name]
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
            if ref != BASE or name not in ('map-bgm/manifest.json', 'map-bgm/map-bgm-assets.js'):
                raise ValueError('resource mismatch: '+name)
            path = previous/name
            if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
                raise ValueError('missing baseline BGM cache')
        files[name] = path
    result = {'/'+name: files[name] for name in manifest}
    for name in git('ls-tree', '-r', '--name-only', ref, 'web').decode().splitlines():
        if name.endswith(('.js', '.css', '.html')):
            result[name[3:]] = git('show', ref+':'+name)
    return result


def fixture():
    source = json.loads(HISTORY.read_text())
    original = next(s['state'] for s in source['steps'] if s['step']=='recovered')
    state = {k:original[k] for k in ('world','latest','map','epoch','phase','ready','bridge_ms','delay_ms')}
    world = state['world']
    state.update(entry_generation=world['map_collision']['entry_generation'], last_event_id=0,
                 metrics=[], synthetic=True, offline=True)
    world['player']['name']='离线测试'
    for pet in world['pets'].values():
        pet['name']=''
    x,y = state['latest'][0]['cell']
    target = dict(key='4:23',kind=4,id=23,resource=197,level=19,entry_generation=900001,
                  cell=[x+2,y],hp=90,max_hp=120,status=0,direction=0,budget=0)
    world.update(entities={'4:23':target}, drops={}, inventory_operation=None,
                 skill_operation=None, combat=dict(target=None,events=[]))
    return state


def measure(browser, resources, current, size, out):
    label='after' if current else 'before'
    width,height=size
    evidence=out/f'{label}-{width}'
    evidence.mkdir()
    errors=[]
    loaded=set()
    def route(r):
        req=r.request
        if request_kind(req.method,req.url,ORIGIN,resources)!='static':
            errors.append(req.resource_type)
            r.abort()
            return
        key=req.url[len(ORIGIN):]
        loaded.add(key)
        value=resources[key]
        if isinstance(value,bytes):
            r.fulfill(body=value,content_type=mimetypes.guess_type(key)[0])
        else:
            r.fulfill(path=value)

    viewport=dict(width=width,height=height)
    video=dict(record_video_dir=evidence,record_video_size=viewport) if width==1280 else {}
    context=browser.new_context(service_workers='block',viewport=viewport,**video)
    context.route('**/*',route)
    context.route_web_socket('**/*',lambda ws:(errors.append('socket'),ws.close()))
    context.add_init_script(GUARD)
    page=context.new_page()
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    page.set_default_timeout(12000)
    try:
        page.goto(ORIGIN+'/index.html',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        page.evaluate("""async s=>{
          const v=worldPreview,l=v.live,t=performance.now();
          window.probe={inputs:[],requests:[]};
          l.post=(path,b)=>{
            probe.requests.push([path,b.actor,b.expected_target?.entry_generation,performance.now()]);
            return new Promise(()=>{});
          };
          s.world.clock.received_ms=t;
          s.world.entities['4:23'].received_ms=t;
          for(const m of s.latest)m.received_ms=t;
          await l.sync(s,l.generation);
          v.setPaused(true);
          v.render();
          for(const name of ['pointerdown','keydown'])document.addEventListener(name,e=>{
            if(e.isTrusted&&!e.repeat)probe.inputs.push([name,performance.now()]);
          },true);
        }""",fixture())
        page.wait_for_load_state('networkidle')
        canvas=page.locator('#world')
        canvas.focus()
        page.keyboard.press('4')
        assert page.evaluate('memberSelectionUI.snapshot().actors.map(x=>x.slot)')==[3]
        assert page.locator('#direct-scene').is_checked()==current
        report=page.evaluate("""async()=>{
          const canvas=document.getElementById('world'),r=canvas.getBoundingClientRect();
          const v=worldPreview,p=gameplay.pos('4:23');
          const frames=[];
          let last=null;
          for(let i=0;i<=90;i++){
            const t=await new Promise(requestAnimationFrame);
            if(last!==null)frames.push(t-last);
            last=t;
          }
          return {frames_ms:frames.map(t=>Math.round(t*100)/100),
            display:[r.width,r.height],logical:[canvas.width,canvas.height],
            point:{x:(p.x-v.camera.x)*r.width/canvas.width,y:(p.y-v.camera.y-22)*r.height/canvas.height},
            dom:document.getElementsByTagName('*').length,heap:performance.memory?.usedJSHeapSize};
        }""")
        page.screenshot(path=evidence/'selected.png')
        if current:
            canvas.click(position=report['point'])
        else:
            canvas.dblclick(position=report['point'])
        page.wait_for_function('probe.requests.length>0',timeout=2800)
        page.wait_for_timeout(250)
        page.screenshot(path=evidence/'attack-request.png')
        data=page.evaluate('probe')
        assert [r[:3] for r in data['requests']]==[['/api/attack',2,900001]],data
        assert [r[0] for r in data['inputs']]==['keydown']+['pointerdown']*(1 if current else 2),data
        assert not errors and not page.evaluate('__offlineForbidden'),errors
        report.update(key_downs=1,pointer_downs=len(data['inputs'])-1,
                      first_press_to_mock_ms=round(data['requests'][0][3]-data['inputs'][1][1],2),
                      mock_requests=1,static_files=len(loaded))
        return report
    finally:
        movie=page.video
        context.close()
        if movie:
            movie.path().rename(evidence/'synthetic.webm')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    parser.add_argument('--baseline-cache',type=Path,default=ROOT/'var/world-loop/music/stage/web')
    args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    assert out.parent==ROOT/'var' and out.name.startswith('t1801-paired-')
    out.mkdir(mode=0o700)
    refs=[BASE,git('rev-parse','HEAD').decode().strip()]
    result=dict(source=refs,fixture=hashlib.sha256(HISTORY.read_bytes()).hexdigest(),
                live=False,scope='Paused synthetic scene. Frame intervals include rendering. No gateway, ACKs, gameplay or damage.',screens={})
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,
            args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        try:
            result['browser']=browser.version
            sources=[resources(ref,args.baseline_cache) for ref in refs]
            for i,size in enumerate(VIEWPORTS):
                pair=result['screens'][str(size[0])]={}
                for n in [i%2,1-i%2]:
                    name=['before','after'][n]
                    row=pair[name]=measure(browser,sources[n],bool(n),size,out)
                    print(size,name,row['display'],row['pointer_downs'],row['first_press_to_mock_ms'],flush=True)
        finally:
            browser.close()
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()

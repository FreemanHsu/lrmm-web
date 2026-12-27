"""Drive the current remake client. Only login setup and failure probes use HTTP helpers."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.windows import canvas_point, dismiss, expose, panels

spec=importlib.util.spec_from_file_location('s1',ROOT/'tests/e2e/login/browser.py')
ui=importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui)
ART=ROOT/'var/s2/browser'
ui.ART=ART
ART.mkdir(exist_ok=True,parents=True)
events=[]
start=time.monotonic()
def record(action,**values):
    row=dict(t=round(time.monotonic()-start,3),action=action,**values)
    events.append(row)
    print(row,flush=True)

def screen(p):
    return p.locator('#world')

def state(p):
    return screen(p).evaluate('c=>({...c.dataset})')

def wait(p,**expected):
    sel='#world'+''.join(f'[data-{k}="{v}"]' for k,v in expected.items())
    p.locator(sel).wait_for(timeout=50000)
    row=state(p)
    assert row['map'] in p.locator('#position').inner_text()
    return row

def enter(p,name,cid,zone='057'):
    p.locator('#character-selection label').filter(has_text=name).click()
    with p.expect_response(ui.BASE+'/api/characters/select') as response:
        ui.click(p,'进入游戏')
    assert response.value.status==202
    ui.phase(p,'online')
    row=wait(p,player=cid,map=zone)
    assert name in p.locator('#position').inner_text()
    assert screen(p).evaluate("""c=>new Set(new Uint32Array(c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer)).size>500 &&
        !Object.keys(localStorage).some(k=>k.startsWith('lrmm.')) &&
        Object.keys(sessionStorage).every(k=>k.startsWith('lrmm.remake.'))""")
    return row

def page(browser):
    p=ui.open_page(browser)
    p.on('pageerror',lambda exc: print('JS error',str(exc)[:220],flush=True))
    p.on('response',lambda r: print('asset failed',r.status,r.url,flush=True) if r.status>=400 and '/api/' not in r.url else None)
    return p

def upgrade(browser):
    path=ROOT/'var/s2/upgrade.json'
    if not path.exists():return
    user,password,rows=json.loads(path.read_text())
    ui.credentials['upgrade']=(user,password)
    p=page(browser)
    assert ui.login(p,'upgrade')==[dict(c,entry_layer=254,content_version=2) for c in rows]
    enter(p,rows[0]['name'],rows[0]['id'])
    ui.shot(p,'upgrade')
    ui.logout(p)
    p.context.close()
    record('S1 upgrade')

def nav(p,zone):
    p.locator('#walk-destination').select_option(zone)
    with p.expect_response(ui.BASE+'/api/move') as r:
        p.locator('#walk-start').click()
    assert r.value.status==200,r.value.json()
    return r.value.request.post_data_json

def cell(p,x,y,status=200,*,offset=(0,0)):
    # Convert the displayed isometric offset to CSS pixels, without reading
    # the client's path, collision map, transport or camera implementation.
    point=canvas_point(p,(x,y),offset)
    with p.expect_response(ui.BASE+'/api/move') as r:
        screen(p).click(position=point)
    body=r.value.request.post_data_json
    assert [body['x'],body['y']]==[x,y],body
    assert r.value.status==status,r.value.json()
    return r.value.json()

def reset(p):
    before=ui.paths['/api/login']
    with p.expect_response(ui.BASE+'/api/state') as r:
        p.reload()
    ui.phase(p,'online')
    assert before==ui.paths['/api/login']
    snapshot=r.value.json()
    wait(p,player=snapshot['world']['player']['id'])
    return snapshot

def check_public(snapshot,cid):
    peers=snapshot['world']['entities']
    assert list(peers)==[cid]
    assert set(peers[cid])=={'id','name','head','type','level','direction','moving','cell','preview','hp','max_hp','target_id','weapon','armor','pets'}
    own={c['id'] for c in snapshot['characters']}
    assert cid not in own and all(not r['character_id'] or r['character_id'] in own for r in snapshot['receipts'])

def offline(p,delay):
    before=ui.paths.copy()
    p.context.set_offline(True)
    p.locator('main[data-sync="waiting"]').wait_for()
    p.wait_for_timeout(delay)
    with p.expect_response(ui.BASE+'/api/state') as recovered:
        p.context.set_offline(False)
    assert recovered.value.status==200 and ui.paths['/api/events']>before['/api/events']
    assert ui.paths['/api/login']==before['/api/login']
    ui.phase(p,'online')
    return recovered.value.json()

def old_input(p,body):
    api=p.context.request
    headers={'Origin':ui.BASE,'X-CSRF-Token':api.get(ui.BASE+'/api/config').json()['csrf']}
    r=api.post(ui.BASE+'/api/move',data=body,headers=headers)
    assert r.status==409 and r.json()['code']=='STALE_ENTRY'

def pan_to(p,x,y):
    # Drag by screenfuls, just as a player looking beyond the current viewport.
    p.wait_for_timeout(200)
    here=state(p)
    a,b=map(int,here['cell'].split(','))
    dx,dy=x-a,y-b
    box=screen(p).bounding_box()
    w,h=box['width'],box['height']
    cx,cy=box['x']+w/2,box['y']+h/2
    rx,ry=32*(dx+dy)*w/1280,16*(dy-dx)*h/820
    while abs(rx)>w*.29 or abs(ry)>h*.29:
        sx,sy=round(max(-w*.28,min(w*.28,rx))),round(max(-h*.28,min(h*.28,ry)))
        p.mouse.move(cx,cy)
        p.mouse.down()
        p.mouse.move(cx-sx,cy-sy,steps=3)
        p.mouse.up()
        rx-=sx
        ry-=sy
    with p.expect_response(ui.BASE+'/api/move') as r:
        p.mouse.click(cx+rx,cy+ry)
    cmd=r.value.request.post_data_json
    assert [cmd['x'],cmd['y']]==[x,y] and r.value.status==200,(cmd,r.value.json())
    wait(p,cell=f'{x},{y}',moving='false')
    p.wait_for_timeout(200)

def pair(pages,zone,layer,gen):
    for p in pages:
        pos=wait(p,map=zone,moving='false',entry=gen,layer=layer,peers=1)
        assert p.locator('#nearby-players [data-peer]').count()==1
        record('arrive',map=zone,layer=layer,cell=pos['cell'],entry=gen)
    ui.shot(pages[0],f'pair-{gen}-{zone}')

def run(browser):
    upgrade(browser)
    a,b=pages=[page(browser),page(browser)]
    ui.login(a,'A',401)
    assert ui.login(a,'A')==[]
    ui.login(b,'A',409)
    assert ui.login(b,'B')==[]
    ids=[ui.create(pages[i//2],i) for i in range(4)]
    names=ui.NAMES
    assert len(set(ids))==4
    avatars=[]
    for i in [1,3,0,2]:
        p=pages[i//2]
        row=enter(p,names[i],ids[i])
        assert row['cell']=='91,110' and row['layer']=='254'
        ui.shot(p,f'template-{i}')
        avatars.append(screen(p).evaluate("""c=>new Uint32Array(c.getContext('2d').getImageData(
           c.width/2-35,c.height/2-90,70,90).data.buffer).reduce((s,n)=>Math.imul(s^n,16777619),2166136261)"""))
        if i%2:
            ui.logout(p)
            roster=ui.login(p,'AB'[i//2])
            for j,c in enumerate(roster,i-1):
                assert c['content_version']==2 and c['entry_layer']==254
                ui.check_character(dict(c,content_version=1),j,ids[j])
    assert len(set(avatars))==4
    pair(pages,'057',254,1)
    check_public(reset(a),ids[2])
    check_public(reset(b),ids[0])
    # Opening a child window must reveal its parent without affecting the peer.
    expose(a, '#gear-list')
    assert a.locator('#window-bag').is_visible() and a.locator('#gear-list').is_visible()
    assert b.locator('#window-bag').is_hidden() and b.locator('#window-equipment').is_hidden()
    panels(a, 'pets')
    assert a.locator('#pet-list').is_visible() and a.locator('#window-bag').is_hidden()
    panels(a)
    box=screen(b).bounding_box()
    screen(b).click(button='right',position=dict(x=box['width']/2,y=box['height']/2-20))
    assert names[0] in b.locator('#player-menu').inner_text()
    # N0057 stands in front of the middle of this diamond. Click its exposed left half.
    assert cell(a,98,103,422,offset=(-14,0))['code']=='BLOCKED'
    assert state(a)['cell']=='91,110'
    cell(a,97,110)
    wait(a,moving='true')
    with a.expect_response(ui.BASE+'/api/move') as redirect:
        screen(a).click(position={'x':box['width']/2-135,'y':box['height']/2+30})
    assert redirect.value.status==200
    a.locator('#walk-stop').click()
    stop=wait(a,moving='false')['cell']
    a.wait_for_timeout(300)
    assert state(a)['cell']==stop and stop!='97,110'
    record('blocked, retarget, stop',cell=stop)
    a.locator('#minimap-toggle').click()
    a.locator('#minimap-canvas').wait_for()
    ui.shot(a,'mini')
    if a.locator('#window-minimap').count():
        dismiss(a,only=('minimap',))
    else:
        a.locator('#minimap-toggle').click()
    a.locator('#minimap-canvas').wait_for(state='hidden')
    a.evaluate("""()=>{window.framesMs=[];let t; requestAnimationFrame(function f(n){
        if(t)framesMs.push(n-t);t=n;if(framesMs.length<750)requestAnimationFrame(f)})}""")
    t=time.monotonic()
    old=nav(a,'003')
    wait(b,peers=0)
    assert b.locator('#player-menu').is_hidden()
    nav(b,'003')
    a.wait_for_function("()=>+document.querySelector('#world').dataset.cell.split(',')[0]>=170")
    # Deliberately break the first tab's transport as the player nears the gate.
    recovered=offline(a,1800)
    assert recovered['world']['map']=='003' and recovered['entry_generation']==2
    old_input(a,old)
    pair(pages,'003',103,2)
    frames=sorted(a.evaluate('framesMs'))
    assert frames
    record('first leg with interruption',elapsed=round(time.monotonic()-t,2),n=len(frames),
           p50=round(frames[len(frames)//2],2),p95=round(frames[int(.95*len(frames))],2),max=round(max(frames),2))
    nav(b,'006')
    wait(a,peers=0)
    pan_to(a,116,142)
    assert cell(a,115,142,422)['code']=='BLOCKED'
    cell(a,116,135)
    wait(a,cell='116,135',moving='false')
    ui.shot(a,'bridge')
    record('bridge')
    nav(a,'006')
    pair(pages,'006',103,3)
    for p in pages:nav(p,'023')
    pair(pages,'023',104,4)
    saved=reset(a)['characters']
    check_public(reset(b),ids[0])
    ui.logout(a)
    wait(b,peers=0)
    assert ui.login(a,'A')==saved
    enter(a,names[0],ids[0],'023')
    wait(b,peers=1)
    for p in pages:nav(p,'057')
    for n,(zone,layer) in enumerate([('006',101),('003',102),('057',101)]):
        for i,p in enumerate(pages):
            pos=wait(p,map=zone,layer=layer,entry=(2 if i==0 else 5)+n)
            record('return',map=zone,layer=layer,cell=pos['cell'])
        ui.shot(b,'return-'+zone)
    for p in pages:wait(p,peers=1,moving='false')
    saved=[reset(p)['characters'] for p in pages]
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:p.reload()
        assert expired.value.status==401
        ui.phase(p,'offline')
        assert not any(n in p.content() for n in names)
        assert ui.login(p,'AB'[i])==saved[i]
        enter(p,names[2*i],ids[2*i])
        wait(p,layer=101,cell='175,85')
    pair(pages,'057',101,1)
    for p in pages:ui.logout(p)
    assert not ui.errors and not ui.paths['/live-connection.js'],ui.errors
    record('restart and logout')
    summary=dict(browser=browser.version,events=events,api={k:v for k,v in ui.paths.items() if k.startswith('/api/')},
       screenshots={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ART.glob('*.png')})
    (ART/'report.json').write_text(json.dumps(summary,indent=2)+'\n')

def main(test=run):
    ui.credentials={k:(os.environ.pop('S1_USER_'+k),os.environ.pop('S1_PASS_'+k)) for k in 'ABCDEFG' if 'S1_USER_'+k in os.environ}
    with sync_playwright() as pw:
        chrome=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:test(chrome)
        except Exception:
            for i,ctx in enumerate(chrome.contexts):
                for p in ctx.pages:
                    if screen(p).is_visible():
                        print(state(p),p.locator('#status').inner_text(),flush=True)
                        ui.shot(p,f'failure-{i}')
            raise
        finally:chrome.close()

if __name__=='__main__':main()

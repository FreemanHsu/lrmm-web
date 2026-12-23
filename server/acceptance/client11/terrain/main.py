"""Ordinary rc6high/rc7high client. Observe scene presentation without changing the application."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import traceback

from ..lab import Installation, BASE, ROOT
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import Workshop, projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from ..walking.main import goal, here
from .checks import group_name, zone, markers, objects


def point(p,x,y):
    a,b=here(p)
    return p.locator('#world').evaluate("""(c,[i,j])=>{
      const r=c.getBoundingClientRect();
      const x=r.x+r.width*(.5+32*(i+j)/c.width),y=r.y+r.height*(.5+16*(j-i)/c.height);
      if(document.elementFromPoint(x,y)!==c)throw Error('obscured');
      return [x,y];
    }""",[x-a,y-b])


def hover(p,cell,terrain):
    x,y=cell
    kind='ground' if cell in terrain[0] else 'portal' if cell in terrain[1] else 'blocked'
    p.wait_for_timeout(240)
    p.evaluate('()=>{terrainTrace.hover=null}')
    p.mouse.move(*point(p,x,y))
    observed=[x,y,'#ffa082' if kind=='blocked' else '#fff9']
    p.wait_for_function('v=>JSON.stringify(terrainTrace.hover)===JSON.stringify(v)',arg=observed)
    return dict(kind=kind,diamond=observed)


def large(p):
    def visible():
        return {name:dict(count=p.locator('#world-map-'+name).count(),
                          shown=p.locator('#world-map-'+name).is_visible())
                for name in ('toggle','panel','image','marker')}
    p.locator('#center').click()
    before=visible()
    p.keyboard.press('m')
    p.wait_for_timeout(300)
    after=visible()
    if after['panel']['shown']:
        p.keyboard.press('Escape')
    return dict(before=before,after_m=after)


class Terrain(Workshop):
    def drag(self,p):
        at=here(p)
        old=p.evaluate('terrainTrace.camera')
        counts=lambda: [self.r.ui.paths['/api/'+k] for k in ('move','game')]
        prior=counts()
        x,y=point(p,96,110)
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x-72,y+54,steps=9)
        p.mouse.up()
        p.wait_for_timeout(400)
        new=p.evaluate('terrainTrace.camera')
        assert new[0]>old[0]+30 and new[1]<old[1]-20
        assert counts()==prior and here(p)==at
        self.note('left-drag',before=old,after=new,counts=prior)
        p.locator('#center').click()
        p.wait_for_function('old=>terrainTrace.camera.every((v,i)=>v===old[i])',arg=old)

    def track(self,p):
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-legend').filter(has_text='■ 自己').wait_for()
        p.evaluate('()=>{terrainTrace.capture=true}')
        first=goal(p,115,110)
        p.wait_for_function('()=>+document.querySelector("#world").dataset.cell.split(",")[0]>=105')
        reverse=goal(p,85,110)
        p.wait_for_function('s=>terrainTrace.frames.some(f=>f.moving&&f.seq===s&&f.cell[0]<=101)',
                            arg=reverse['input_seq'])
        stop,ack=d.press(p,'#walk-stop','move')
        assert stop['action']=='stop' and ack['input_seq']==stop['input_seq']
        d.arrive(p,'057')
        p.wait_for_timeout(350)
        rows=p.evaluate('()=>{terrainTrace.capture=false;return terrainTrace.frames}')
        save(self.out/'marker.json',rows)
        result=markers(rows,first['input_seq'],reverse['input_seq'],stop['input_seq'],here(p))
        self.note('marker',**result)
        self.r.ui.shot(p,'corrected')
        p.locator('#minimap-toggle').click()
        return result

    def visit(self,p,key,x,terrain):
        from server.acceptance.s8b.levels import snapshot
        service=lambda:snapshot(p)['world']['game']['economy'][key]
        before=service()
        assert not before['near'] and before['cell']==[x,110]
        probe=hover(p,(x,110),terrain)
        assert p.locator('#economy-panel').is_hidden()
        with p.expect_response(BASE+'/api/move') as event:
            p.mouse.click(*point(p,x,110))
        req=event.value.request.post_data_json
        assert event.value.status==200 and req['action']=='move' and [req['x'],req['y']]==before['cell']
        assert event.value.json()['input_seq']==req['input_seq']
        d.arrive(p,'057',f'{x},110')
        p.locator('#economy-'+key).wait_for()
        assert p.locator('#'+key+'-approach').is_disabled() and service()['near']
        self.note('service-click',key=key,probe=probe,arrival=here(p),near=True)
        self.r.ui.shot(p,key)
        self.r.market.panel(p,False)

    def scene(self,p,name):
        p.wait_for_function('name=>terrainTrace.visits.at(-1)?.map===name&&terrainTrace.visits.at(-1).samples.length===16',
                            arg=name)
        p.locator('#bgm-status').filter(has_text='正在播放').wait_for()
        row=dict(map=name,cell=here(p),layer=p.locator('#world').get_attribute('data-layer'),
                 music=p.locator('#bgm-status').inner_text(),
                 options=p.locator('#walk-destination option').evaluate_all('os=>os.map(o=>o.value)'))
        assert name not in row['options'] and ('003' if name=='057' else '057') in row['options']
        self.note('scene',**row)
        return row

    def run(self,site):
        from server.acceptance.s8b.levels import snapshot
        terrain=zone('057')
        p=self.enter('A',0)
        d.arrive(p,'057','91,110')
        p.evaluate(Path(__file__).with_name('observe.js').read_text())
        entry=large(p)
        self.note('large-map',**entry)
        p.locator('#bgm-enabled').check()
        scenes=[self.scene(p,'057')]
        self.drag(p)
        self.note('blocked',**hover(p,(98,103),terrain))
        assert self.r.world.cell(p,98,103,422)==dict(code='BLOCKED',committed=False)
        assert here(p)==(91,110)
        self.note('ground',**hover(p,(96,110),terrain))
        self.r.world.cell(p,96,110)
        d.arrive(p,'057','96,110')
        self.visit(p,'shop',89,terrain)
        self.visit(p,'storage',93,terrain)
        marker=self.track(p)
        d.move(p,'057',178,84)
        self.note('edge',**hover(p,(177,84),terrain))
        self.note('trigger',**hover(p,(179,84),terrain))
        self.r.ui.shot(p,'portal')
        self.r.world.cell(p,179,84)
        d.arrive(p,'003','24,182')
        scenes.append(self.scene(p,'003'))
        assert scenes[-1]['layer']=='103'
        d.walk(p,'057')
        scenes.append(self.scene(p,'057'))
        visits=p.evaluate('terrainTrace.visits')
        save(self.out/'objects.json',visits)
        layers=objects(visits)
        self.note('objects',visits=layers)
        d.move(p,'057',91,110)
        end=snapshot(p)
        self.logout(p)
        saved=verify_save(site,end)
        p=self.enter('A',0,projected(end))
        again=snapshot(p)
        assert here(p)==(91,110) and again['epoch']>end['epoch']
        self.logout(p)
        assert verify_save(site,again)==saved
        return dict(mode='terrain',marker=marker,large_map=entry,scenes=scenes,objects=layers,saved=saved)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',type=group_name)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[key]
    site = Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    players = site.players(args.group)
    assert set(players)=={'A'}
    account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='terrain-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    ui.NAMES[0]='青岩'+hashlib.sha256(args.group.encode()).hexdigest()[:6]
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Terrain(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py','observe.js')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified terrain',flush=True)
        finally:
            w.log.close()
            network.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None

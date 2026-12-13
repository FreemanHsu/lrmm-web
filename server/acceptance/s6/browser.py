"""v0.3 normal rules, local Chrome, two fresh accounts. No backstage actions."""
import json
import sys
import time
from pathlib import Path
from importlib import import_module, reload
from playwright.sync_api import TimeoutError as UITimeout

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.acceptance.s5 import browser as pets
from server.acceptance.s6.activity import Activity
from server.acceptance.s6.maps import ROUTES,ZONES

world,ui,battle,market=pets.world,pets.ui,pets.battle,pets.market
ART=ROOT/'var/s6/browser'
ART.mkdir(exist_ok=True,parents=True)
ui.ART=ART


class Play:
    def __init__(self,browser):
        self.clock=Activity(ART)
        self.events=(ART/'events.jsonl').open('w',buffering=1)
        self.pages=[world.page(browser),world.page(browser)]
        self.a,self.b=self.pages
        self.ids=[]
        self.visited=set()
        self.counts={}
        self.legs=set()
        self.failures=[]
        self.epoch=[]
        for i,p in enumerate(self.pages):
            self.clock.listen(p,i)
            assert ui.login(p,'AB'[i])==[]
            self.ids.append(ui.create(p,i))
            world.enter(p,ui.NAMES[i],self.ids[i])
        for p in self.pages:world.wait(p,peers=1)
        self.logins=ui.paths['/api/login']
        self.clock.begin(self.ids)
        for i,p in enumerate(self.pages):
            snap=world.reset(p)
            self.epoch.append(snap['epoch'])
            world.check_public(snap,self.ids[1-i])
            assert snap['world']['game']['version']==0
        self.mark('fresh pair',ids=self.ids,epochs=self.epoch,chrome=browser.version)

    def mark(self,event,**data):
        row=dict(event=event,**self.clock.stats(),**data)
        print(row,flush=True)
        self.events.write(json.dumps(row,ensure_ascii=False)+'\n')

    def cmd(self,control,p=None,status=200):
        p=p or self.a
        for _ in range(6):
            val=battle.command(p,control,None)
            if val.get('code')=='STALE_ASSETS':
                p.wait_for_timeout(300)
                continue
            if status is not None:assert bool(val.get('code'))==(status!=200),(control,val)
            return val
        raise RuntimeError('stale operation '+control)

    def walk(self,zone,p=None):
        p=p or self.a
        src=world.state(p)['map']
        if src==zone:return
        world.nav(p,zone)
        self.arrive(p,zone)
        if p==self.a:self.legs.add((src,zone))

    def arrive(self,p,zone,cell=None):
        selector=f'#world[data-map="{zone}"][data-moving="false"]'
        if cell:selector+=f'[data-cell="{cell[0]},{cell[1]}"]'
        p.locator(selector).wait_for(timeout=300000)
        row=world.state(p)
        assert zone in p.locator('#position').inner_text()
        if p==self.a and zone not in self.visited:
            assert p.locator('#world').evaluate("""c=>new Set(new Uint32Array(c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer)).size>500""")
            self.visited.add(zone)
            ui.shot(p,'map-'+zone)
            self.mark('new map',zone=zone,cell=row['cell'],layer=row['layer'],entry=row['entry'])
        return row

    def move(self,x,y,p=None,blocked=False):
        p=p or self.a
        pos=world.state(p)
        if pos['cell']==f'{x},{y}':return
        market.fill(p,'path-x',x)
        market.fill(p,'path-y',y)
        with p.expect_response(ui.BASE+'/api/move') as r:
            p.locator('#path-go').click()
        if blocked:
            assert r.value.status==422 and r.value.json()['code']=='BLOCKED'
            return
        assert r.value.status==200,(pos,x,y,r.value.json())
        self.arrive(p,pos['map'],(x,y))

    def travel(self,zone,p=None):
        p=p or self.a
        src=world.state(p)['map']
        self.move(*ZONES[src]['stop']['cell'],p)
        before=market.gold(p)
        p.locator('#travel-list').select_option(zone)
        self.cmd('travel-submit',p)
        self.arrive(p,zone,ZONES[zone]['stop']['cell'])
        assert market.gold(p)==before-(40 if src=='057' else 0)

    def snapshot(self,p=None):
        p=p or self.a
        snap=world.reset(p)
        assert snap['epoch']==self.epoch[self.pages.index(p)] and ui.paths['/api/login']==self.logins
        return snap

    def stage(self,name):
        # The browser stays online on an assertion failure so evidence can be
        # inspected and the same visible operation resumed. Never count repair.
        while True:
            try:
                module=import_module('server.acceptance.s6.'+name)
                self.clock.pause=name=='reconcile'
                module.run(self)
                self.mark('stage passed',stage=name)
                break
            except Exception as exc:
                import traceback
                self.clock.pause=True
                self.clock.prev=None
                traceback.print_exc()
                self.mark('stage paused',stage=name,error=str(exc)[:400])
                self.failures.append(name)
                ui.shot(self.a,'paused-'+str(len(self.failures)))
                if len(self.failures)>15:raise
                signal=ART/('resume-'+name)
                self.mark('waiting for diagnosis',file=signal.name)
                while not signal.is_file():self.a.wait_for_timeout(1000)
                signal.rename(ART/('handled-'+name+'-'+str(time.time_ns())))
                if 'module' in locals():reload(module)

def run(browser):
    play=Play(browser)
    for stage in ('campaign','adventure','explore','practice'):
        play.stage(stage)
    duration=play.clock.end(ART)
    assert ui.paths['/api/login']==play.logins and not ui.errors and not ui.paths['/live-connection.js']
    play.mark('net time complete',duration=duration)
    play.stage('reconcile')


if __name__=='__main__':world.main(run)

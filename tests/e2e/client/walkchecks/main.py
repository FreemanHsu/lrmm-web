"""Ordinary winpc2/3/4 loopback client. Observe scene presentation without changing the application."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import Installation, BASE, ROOT
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import Workshop, projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from ..walking.main import here
from ..terrain.main import point
from ..petchecks.main import game,snap
from .checks import group_name,animation,movement,trend,visits


class WalkChecks(Workshop):
    def sample(self,p,index):
        name=('057','003')[index%2]
        d.arrive(p,name)
        p.wait_for_timeout(450)
        p.evaluate('()=>{walkProbe.rows=[];walkProbe.record=true}')
        p.wait_for_function('()=>walkProbe.rows.at(-1)?.at-walkProbe.rows[0]?.at>=12000',timeout=30000)
        rows=p.evaluate('()=>{walkProbe.record=false;return walkProbe.rows}')
        save(self.out/f'objects-{index}.json',rows)
        result=animation(rows,name)
        self.note('object-window',index=index,cell=here(p),**result)
        self.r.ui.shot(p,'scene-'+str(index))
        return result

    def arm(self,p):
        p.locator('#pet-list').select_option(self.uid)
        p.locator('#pet-move').click()
        assert p.locator('#world').get_attribute('data-pet-move')==self.uid

    def arrived(self,p,cell):
        p.wait_for_function("""([id,cell])=>Array.from(document.querySelectorAll('#pet-list option'))
            .some(o=>o.value===id&&o.dataset.cell===cell)""",arg=[self.uid,'%d,%d'%tuple(cell)])
        p.wait_for_timeout(170)
        s=snap(p)['world']
        actor,=[a for a in s['pets'] if a['id']==self.uid]
        assert actor['cell']==list(cell) and not actor['moving']
        self.note('arrived',hero=s['player']['cell'],pet=actor['cell'],id=self.uid)

    def issue(self,p,cell,blocked=False):
        hero=here(p)
        self.arm(p)
        mark=len(self.commands)
        n=p.evaluate('walkProbe.hits.length')
        with p.expect_response(BASE+'/api/move') as event:
            p.mouse.click(*point(p,*cell))
        req=event.value.request.post_data_json
        ack=event.value.json()
        hits=p.evaluate('n=>walkProbe.hits.slice(n)',n)
        self.note('point',hero=hero,pet=self.uid,cell=cell,status=event.value.status,
                  seq=req['input_seq'],hits=hits,requests=self.commands[mark:])
        assert event.value.status==(422 if blocked else 200)
        movement(req,ack,self.uid,cell,event.value.status)
        assert self.commands[mark:]==['pet_move'] and here(p)==hero
        assert not p.locator('#world[data-pet-move]').count()
        return req['input_seq'],hits

    def town(self,p):
        self.arm(p)
        mark=len(self.commands)
        p.mouse.move(*point(p,96,110))
        p.mouse.down()
        try:
            p.locator('#pet-list').select_option(label='请选择宠物')
        finally:
            p.mouse.up()
        p.wait_for_timeout(350)
        assert not self.commands[mark:] and here(p)==(91,110)
        assert not p.locator('#world[data-pet-move]').count()
        clicks=p.evaluate('walkProbe.clicks.slice(-2)')
        assert [(e['key'],e['mode']) for e in clicks]==[('pointerdown',self.uid),('pointerup','')]
        self.note('invalidated-before-release',clicks=clicks)
        seq=[]
        for cell in [(86,107),(95,114),(86,107),(86,107)]:
            seq.append(self.issue(p,cell)[0])
        self.arrived(p,(86,107))
        self.issue(p,(98,103),blocked=True)
        self.arrived(p,(86,107))
        assert seq==sorted(set(seq))
        self.note('retarget',sequences=seq,final=[86,107])
        self.arm(p)
        mark=len(self.commands)
        p.keyboard.press('Escape')
        assert not p.locator('#world[data-pet-move]').count()
        self.r.world.cell(p,96,110)
        d.arrive(p,'057','96,110')
        assert self.commands[mark:]==['move']
        p.wait_for_timeout(400)
        _,hits=self.issue(p,(89,110))
        assert any(h['action']=='npc' and h['id']=='shop' for h in hits)
        self.arrived(p,(89,110))
        assert p.locator('#economy-panel').is_hidden() and here(p)==(96,110)
        self.r.ui.shot(p,'pet-at-shop')
        self.arm(p)
        mark=len(self.commands)
        p.locator('#pet-move').click()
        assert not p.locator('#world[data-pet-move]').count()
        with p.expect_response(BASE+'/api/move'):
            p.mouse.click(*point(p,89,110))
        d.arrive(p,'057','89,110')
        p.locator('#economy-shop').wait_for()
        assert self.commands[mark:]==['move']
        self.note('cancel-then-npc',hero=here(p),shop_open=True)
        self.r.market.panel(p,False)
        self.r.pets.pet(p,self.uid,'follow')
        self.arm(p)
        mark=len(self.commands)
        d.walk(p,'003')
        assert self.commands[mark:]==['navigate'] and not p.locator('#world[data-pet-move]').count()
        self.note('gate-cleared',cell=here(p))

    def monster(self,p):
        target=self.r.battle.choose(p,2)
        results=[]
        for _ in range(4):
            option=p.locator(f'#monster-list option[value="{target}"]')
            cell=tuple(map(int,option.get_attribute('data-cell').split(',')))
            _,hits=self.issue(p,cell)
            self.arrived(p,cell)
            results.extend(hits)
            if any(h['action']=='attack' and h['id']==target for h in hits):
                break
        overlap=any(h['action']=='attack' and h['id']==target for h in results)
        assert not game(p)['target']
        self.note('enemy-overlap',observed=overlap,hero=here(p),hits=results,target=target)
        self.r.ui.shot(p,'enemy-point')
        self.r.pets.pet(p,self.uid,'follow')
        p.wait_for_timeout(700)
        return overlap

    def window(self,p,phase,label):
        p.locator('#pet-list').select_option(self.uid)
        mark=len(self.commands)
        rows=[]
        started=time.monotonic()
        for i in range(7):
            if i:
                p.wait_for_timeout(5050)
            w=snap(p)['world']
            g=w['game']
            if not rows:
                bag=g['bag']
            assert bag==g['bag'] and len(self.commands)==mark
            pet,=[v for v in g['pets']['list'] if v['id']==self.uid]
            text=p.locator('#pet-vitals').inner_text()
            for key in ['hp','mp']:
                assert f"{key.upper()} {pet[key]}/{pet['max_'+key]}" in text
            rows.append(dict(t=time.monotonic()-started,uid=self.uid,version=g['version'],
                 rest=g['rest'],target=g['target'],hero=w['player']['stats'],display=text,
                 **{k:pet[k] for k in ('place','level','hp','max_hp','mp','max_mp','xp',
                                        'effective_hp','effective_max_hp','effective_mp','effective_max_mp')}))
        save(self.out/f'{label}-{phase}.json',dict(rows=rows,bag=bag))
        info=trend(rows,phase)
        self.note('recovery-window',label=label,phase=phase,elapsed=rows[-1]['t'],**info)
        self.r.ui.shot(p,label+'-'+phase)
        return info

    def three(self,p,label):
        result=dict(idle=self.window(p,'idle',label))
        self.r.battle.command(p,'game-rest')
        result['rest']=self.window(p,'rest',label)
        self.r.battle.command(p,'game-rest')
        self.r.pets.pet(p,self.uid,'pocket',0)
        result['pocket']=self.window(p,'pocket',label)
        self.r.pets.pet(p,self.uid,'team',0)
        return result

    def injury(self,p):
        r=self.r
        result={}
        for _ in range(3):
            r.battle.victory(p,r.pets.solo(p,self.uid,2))
            row=r.pets.byid(p,self.uid)
            if not int(row['hp']):
                self.note('pet-fallen')
                return result
            r.pets.pet(p,self.uid,'follow')
            if int(row['hp'])<int(row['maxHp']):
                result['wound']=self.three(p,'wound')
                break
        p.locator('#pet-list').select_option(self.uid)
        p.locator('#skill-list').select_option('bite')
        for _ in range(4):
            r.battle.choose(p,2)
            ack=r.battle.command(p,'skill-cast',None)
            self.note('bite',receipt=ack)
            if not ack.get('code'):
                p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=5000)
                p.wait_for_timeout(1100)
                break
            if ack['code']!='INVALID_TARGET':
                break
            d.press(p,'#battle-approach','move')
            p.wait_for_timeout(300)
            d.arrive(p,'003')
        r.pets.home(p)
        p.wait_for_timeout(500)
        row=r.pets.byid(p,self.uid)
        if 0<int(row['hp']) and int(row['mp'])<int(row['maxMp']):
            result['depleted']=self.three(p,'depleted')
        else:
            self.note('missing-mp',hp=row['hp'],mp=row['mp'],cap=row['maxMp'])
        return result

    def run(self,site):
        r=self.r
        p=self.enter('A',0)
        r.market.starter(p,0)
        r.battle.command(p,'pet-grant-2')
        self.uid=r.pets.roster(p)[0]['id']
        r.pets.pet(p,self.uid,'team',0)
        p.locator('#skill-list').select_option('bite')
        r.battle.command(p,'skill-learn')
        self.commands=[]
        def record(req):
            if req.url in (BASE+'/api/move',BASE+'/api/game'):
                self.commands.append(req.post_data_json['action'])
        p.on('request',record)
        p.evaluate(Path(__file__).with_name('observe.js').read_text())
        scenes=[self.sample(p,0)]
        self.town(p)
        scenes.append(self.sample(p,1))
        overlap=self.monster(p)
        for index,dest in enumerate(['057','003','057'],2):
            d.walk(p,dest)
            scenes.append(self.sample(p,index))
        probe=p.evaluate('()=>({visits:walkProbe.visits,hits:walkProbe.hits,clicks:walkProbe.clicks})')
        save(self.out/'walk.json',dict(probe,commands=self.commands))
        visits(probe['visits'])
        d.walk(p,'003')
        recovery=self.injury(p)
        if p.locator('#world').get_attribute('data-map')!='057':
            d.walk(p,'057')
        d.move(p,'057',91,110)
        end=snap(p)
        self.logout(p)
        saved=verify_save(site,end)
        p=self.enter('A',0,projected(end))
        again=snap(p)
        assert again['epoch']>end['epoch'] and here(p)==(91,110)
        self.logout(p)
        assert verify_save(site,again)==saved
        return dict(scenes=scenes,enemy_overlap=overlap,recovery=recovery,saved=saved,
                    depleted={k:any(all(state[k]['depleted'] for state in windows.values())
                                    for windows in recovery.values()) for k in ('hp','mp')},
                    observed_cycles=any(r['repeated'] for r in scenes))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['winpc2','winpc3','winpc4'])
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
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='walkchecks-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    ui.NAMES[0]='流沙'+hashlib.sha256(args.group.encode()).hexdigest()[:6]
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = WalkChecks(browser,route,out,network)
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
            print('verified walkchecks',flush=True)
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

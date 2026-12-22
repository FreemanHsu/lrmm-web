"""11A04 ordinary Chrome actors, two views of the same spawn, no fixtures."""
import argparse
import json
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
from ..workshop.main import projected, save, digest
from ..storage.main import verify_save, web_audit
from ..desktop import run as d
from ..combatcheck.main import Combat, learn, ready, ended
from ..bands.main import verify_requests
from . import checks as c


def current(s,uid):
    w=s['world']
    g=w['game']
    pet,=[v for v in g['pets']['list'] if v['id']==uid]
    bite,=[v for v in g['skills']['rows'] if v['key']=='bite']
    return dict(v=g['version'],owner=w['player']['stats']['mp'],mp=pet['mp'],place=pet['place'],
                level=pet.get('effective_level',pet['level']),remaining=bite['remaining_ms'],
                message=g['message'],casting=g['skills'].get('casting',''))


def select_enemy(p):
    option=p.locator('#monster-list option[data-kind="2"]')
    option.wait_for(state='attached',timeout=12000)
    uid=option.get_attribute('value')
    p.locator('#monster-list').select_option(uid)
    return uid


def hp(p,enemy):
    option=p.locator(f'#monster-list option[value="{enemy}"]')
    return option.evaluate_all('xs=>Number(xs[0]?.dataset.hp||0)')


class Changes(Combat):
    def watch(self,key):
        def receive(event):
            try:
                s=json.loads(event['data'])['state']
                if s['ready']:
                    row=c.view(s,self.cid)
                    if row and (not self.views[key] or row!=self.views[key][-1]):
                        self.views[key].append(row)
            except Exception as exc:
                self.bad.append(type(exc).__name__)
        return receive

    def both(self,enemy='',solo=False):
        for _ in range(40):
            a,b=[c.view(self.snap(p),self.cid) for p in (self.a,self.b)]
            try:
                c.orders(a,b,self.uid,enemy,solo)
                assert all(rows and rows[-1]==a for rows in self.views.values())
                break
            except AssertionError:
                self.a.wait_for_timeout(50)
        else:
            raise AssertionError('missing dual state')
        self.note('projection',solo=solo,state=a)
        return a

    def second(self):
        p=self.a
        self.r.pets.pet(p,self.uid,'team',1)
        p.locator('#pet-slot').fill('')
        self.b.locator('#world[data-peer-pets="1"]').wait_for()
        self.both()

    def recall(self,enemy):
        p=self.a
        self.second()
        ready(p,'bite')
        assert select_enemy(p)==enemy
        old=current(self.snap(p),self.uid)
        body,cast=d.press(p,'#skill-cast','game')
        req,ack=d.press(p,'#pet-pocket','game')
        assert req['target']==self.uid and ack['version']==cast['version']+1
        ended(p)
        self.b.locator('#world[data-peer-pets="0"]').wait_for()
        new=current(self.snap(p),self.uid)
        c.recalled(old,new,body,cast,self.uid,enemy)
        assert all(hp(page,enemy)==54 for page in (p,self.b))
        self.note('recalled',old=old,new=new,actor=self.uid,cast=cast,recall=ack)
        ready(p,'bite')
        mark=len(self.actions)
        assert p.locator('#pet-list').input_value()==self.uid
        p.locator('#skill-cast').click()
        p.locator('#battle-status').filter(has_text='请先在宠物面板选择').wait_for()
        p.wait_for_timeout(350)
        assert len(self.actions)==mark and current(self.snap(p),self.uid)['v']==new['v']
        assert p.locator('#pet-attack').is_disabled()
        # Named pet potion button is distinct from ordinary bag use.
        use,answer=d.press(p,'#pet-mp','game')
        restored=current(self.snap(p),self.uid)
        assert use['target']==self.uid and use['action']=='pet_mp' and '恢复 4 MP' in answer['result']
        assert restored['owner']==old['owner'] and restored['mp']==old['mp']
        self.note('pocket-refused',writes=0,pet_mp=answer)
        self.second()

    def team(self,enemy):
        p=self.a
        p.locator('#pet-list').select_option(self.uid)
        assert select_enemy(p)==enemy
        first=self.cmd('pet-attack')
        solo=self.both(enemy,True)
        low=solo['pet'][self.uid][1]
        deadline=time.monotonic()+6
        while time.monotonic()<deadline:
            row=c.view(self.snap(p),self.cid)
            if row['pet'][self.uid][1]<low or hp(p,enemy)<=23:
                break
            p.wait_for_timeout(65)
        hurt=self.both(enemy,True)
        assert hurt['hp']==solo['hp']
        if hurt['pet'][self.uid][1]>=low:
            self.partial.append('solo-damage-received')
        self.r.ui.shot(self.b,'solo')
        joint=self.cmd('battle-attack')
        self.both(enemy)
        # Use a combat command to cancel an actual owner's channel during a joint order.
        ready(p,'fireball')
        before=self.read()
        cast=self.cmd('skill-cast')
        stop=self.cmd('battle-stop')
        assert '施法中断' in stop['result']
        ended(p)
        now=self.read()
        assert now['mp']==before['mp']-15 and not now['target']
        self.both()
        health=hp(p,enemy)
        p.wait_for_timeout(1350)
        assert hp(p,enemy)==health>0 and not self.read()['target']
        self.note('joint-stop',solo=first,joint=joint,cast=cast,stop=stop,hp=health)
        resume=self.cmd('battle-attack')
        self.r.battle.victory(p,enemy)
        p.wait_for_timeout(250)
        messages=lambda start,end:[r['message'] for v,r in self.frames.items() if start<v<end]
        solo_hits=c.attackers(messages(first['version'],joint['version']))
        team_hits=c.attackers(messages(joint['version'],self.read()['v']+1))
        assert not solo_hits['hero']
        if not solo_hits['pet']:
            self.partial.append('solo-pet-hit')
        if not team_hits['hero'] or not team_hits['pet']:
            self.partial.append('joint-positive-hits')
        self.note('attackers',solo=solo_hits,team=team_hits,resume=resume)
        return self.respawn(enemy)

    def respawn(self,old):
        p,b=self.a,self.b
        mark=len(self.actions)
        for page in (p,b):
            page.locator(f'#monster-list option[value="{old}"]').wait_for(state='detached')
            assert page.locator('#monster-list').input_value()!=old
        other=select_enemy(b)
        assert select_enemy(p)==other
        p.wait_for_timeout(320)
        assert len(self.actions)==mark
        for rows in self.views.values():
            c.rebirth(rows,old,other)
        assert self.both()['mobs']=={other:54}
        self.note('new-generation',prior=old,new=other,orders=0)
        return other

    def race(self,enemy):
        a,b=self.a,self.b
        for attempt in range(3):
            for page in (a,b):
                hero=self.snap(page)['world']['player']['stats']
                if hero['hp']<60:
                    d.use(page,8344)
                if hero['mp']<15:
                    d.use(page,8345)
                ready(page,'fireball')
                assert select_enemy(page)==enemy
            # B alone brings this spawn below the reliable fireball damage cap.
            self.r.battle.command(b,'battle-attack')
            until=time.monotonic()+28
            while hp(b,enemy)>14:
                assert time.monotonic()<until
                b.wait_for_timeout(50)
            if hp(b,enemy)==0:
                enemy=self.respawn(enemy)
                continue
            self.levels.cmd(b,'battle-stop')
            both=self.both()
            assert 0<both['mobs'][enemy]<=14
            self.levels.cmd(b,'skill-cast')
            b.wait_for_timeout(150)
            entry=self.read()
            body,ack=d.press(a,'#skill-cast','game')
            assert body['target']==enemy and body['key']=='fireball' and not body.get('other')
            ended(a)
            a.wait_for_timeout(170)
            event=self.frames[ack['version']+1]
            assert self.frames[ack['version']]['cast']=='fireball'
            message=event['message']
            invalid='施法中断，目标失效或超距' in message
            self.note('race',spawn=enemy,attempt=attempt,ack=ack,settlement=event,invalid=invalid)
            if invalid:
                assert not hp(a,enemy) and not hp(b,enemy) and event['mp']==entry['mp']-15
                assert a.locator('#quick-fireball').is_disabled()
                self.respawn(enemy)
                return enemy
            if hp(b,enemy)>0:
                self.levels.cmd(b,'battle-attack')
                self.r.battle.victory(b,enemy)
            enemy=self.respawn(enemy)
        self.partial.append('other-kill-before-resolution')
        return None

    def run(self,site):
        from server.acceptance.s8b import levels
        self.levels=levels
        self.snap=levels.snapshot
        a,b=self.enter('A',0),self.enter('B',1)
        self.setup(a,b)
        self.views={'A':[],'B':[]}
        self.cdp.on('Network.eventSourceMessageReceived',self.watch('A'))
        self.peer_cdp.on('Network.eventSourceMessageReceived',self.watch('B'))
        for p in (b,a):
            d.game(p,'grant-gold')
            self.r.market.panel(p)
            d.game(p,'grant-supplies')
            self.r.market.panel(p,False)
            learn(p,'fireball')
        learn(a,'bite')
        self.cmd('pet-grant-2')
        self.uid,=[r['id'] for r in d.pet_rows(a)]
        for p in (b,a):
            d.walk(p,'003')
            d.move(p,'003',27,182)
        try:
            enemy=select_enemy(a)
            assert enemy==select_enemy(b)
            self.recall(enemy)
            current_enemy=self.team(enemy)
            stale=self.race(current_enemy)
            assert not self.bad
        finally:
            save(self.out/'views.json',self.views)
            save(self.out/'frames.json',self.frames)
            save(self.out/'commands.json',self.actions)
        self.cdp.detach()
        self.peer_cdp.detach()
        ids=[self.cid,self.snap(b)['world']['player']['id']]
        from ..bands.team import deaths
        kills=deaths(ids,site)
        assert kills[enemy]['killer']==ids[0]
        if stale:
            assert kills[stale]['killer']==ids[1]
            assert [str(row['character_id']) for row in kills[stale]['shares']]==ids[1:]
        save(self.out/'kills.json',kills)
        replies={k:r.json() for k,r in self.replies.items()}
        proof=[]
        for k,p in enumerate((a,b)):
            d.walk(p,'057')
            d.move(p,'057',91,110)
            final=self.snap(p)
            save(self.out/f'pre-{k}.json',final)
            try:
                before=verify_save(site,final)
            except web_audit.Mismatch as exc:
                if str(exc)!='persisted.cell':
                    raise
                self.note('before-save',fields=str(exc),actor=k)
                before=None
            self.logout(p)
            saved=verify_save(site,final)
            assert before is None or before==saved
            fresh=self.enter('AB'[k],k,projected(final))
            check=self.snap(fresh)
            assert check['epoch']>final['epoch'] and verify_save(site,check)==saved
            assert not check['world']['game']['target'] and not check['world']['game']['skills'].get('casting')
            proof.append(saved)
            self.logout(fresh)
        after=deaths(ids,site)
        assert {k:v['shares'] for k,v in kills.items()}=={k:v['shares'] for k,v in after.items()}
        rows=site.query(f"""SELECT json_build_object('id',request_id,'v',version,'result',result)
              FROM receipts WHERE character_id={int(self.cid)} AND kind='game' ORDER BY version""")
        by_id={r['id']:r for r in rows}
        for cmd in self.actions:
            rid=cmd['request_id']
            ack=replies[rid]
            if 'code' in ack:
                assert ack['code']=='STALE_ASSETS' and not ack['committed'] and rid not in by_id
            else:
                assert by_id[rid]==dict(id=rid,v=ack['version'],result=ack['result'])
        save(self.out/'ledger.json',rows)
        return dict(mode='castchange',saved=proof,stale=stale,uncovered=self.partial+[
            'three-pet-attribution','pet-level-above-owner','old-client-equivalence'])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',type=c.group_name)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[key]
    site = Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    players = site.players(args.group)
    assert set(players)=={'A','B'} and players['A'][0]!=players['B'][0]
    account(site,players['B'][0])
    account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='castchange-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Changes(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==4
            network.file.flush()
            verify_requests(out/'network.jsonl',4)
            assert not site.check()['active']
            save(out/'result.json',result)
            print('uncovered',result['uncovered'],flush=True)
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

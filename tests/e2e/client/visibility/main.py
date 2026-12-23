"""Headed Chrome with ordinary players and trusted visibility events."""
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
from tests.performance.client import console
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from ..combatcheck.main import Combat, learn, ready
from . import checks as c


class Visibility(Combat):
    def manual(self):
        p=self.a
        self.r.market.panel(p)
        self.cmd('grant-supplies')
        self.r.market.panel(p,False)
        self.cmd('pet-grant-2')
        d.deploy(p)
        self.pet_id,=[r['id'] for r in d.pet_rows(p) if r['place']=='team']
        learn(p,'heal')
        ready(p,'heal')
        d.press(p,'#skill-cast','game')
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached')
        p.locator('#pet-list').select_option(self.pet_id)
        self.r.market.panel(p)
        item=p.locator('#game-bag li[data-kind="8345"]')
        item.locator('button').click()
        uid=item.get_attribute('data-id')
        before=c.stock(self.snap(p))
        keys=p.locator('#skill-quick button').evaluate_all('xs=>xs.map(x=>x.id)')
        assert keys and all(k.startswith('quick-') for k in keys)
        assert p.locator('#pet-list').input_value()==self.pet_id
        self.r.ui.shot(p,'manual')
        body,res=d.press(p,'#item-use','game')
        after=c.stock(self.snap(p))
        c.potion(before,after,body,res,uid)
        self.note('manual',before=before,after=after,selected_pet=self.pet_id,request=body['request_id'],keys=keys)
        self.r.market.panel(p,False)

    def both(self,label,target,selected=None):
        p=self.a
        for _ in range(30):
            a,b=(c.frame(self.snap(x),self.cid,self.ids) for x in (p,self.b))
            try:
                c.check_pair(a,b,self.pet_id,target,self.ids)
                for rows in (self.stream.values() if label!='selected' else ()):
                    assert rows and rows[-1]['target']==target and rows[-1]['pet']=={self.pet_id:target}
                break
            except AssertionError:
                p.wait_for_timeout(50)
        else:
            raise AssertionError('dual projection')
        assert p.locator('#pet-list option[data-place="team"]').get_attribute('data-target')==target
        assert (p.locator('#battle-panel').get_attribute('data-target') or '')==target
        if selected:
            assert p.locator('#monster-list').input_value()==selected
        for page in (p,self.b):
            assert page.locator('#world').get_attribute('data-peers')=='1'
            assert page.locator('#world').get_attribute('data-cell')=='27,182'
            for key in self.ids:
                assert page.locator(f'#monster-list option[value="{key}"]').count()==1
        assert self.b.locator('#world').get_attribute('data-peer-pets')=='1'
        self.note(label,actor=a,observer=b,selection=selected)
        return a

    def hide(self):
        p=self.a
        p.evaluate("""() => {
          window.visibilityEvidence=[];
          document.addEventListener('visibilitychange', e=>window.visibilityEvidence.push([
            document.visibilityState,e.isTrusted,document.querySelector('#assist-potion').checked,performance.now()]));
        }""")
        # Opening the cover earlier backgrounds the actor during the initial
        # reload, before the renderer has published the first world frame.
        assert p.evaluate('()=>document.hasFocus() && !document.hidden')
        self.cover=p.context.new_page()
        self.cover.bring_to_front()
        cover_session=p.context.new_cdp_session(self.cover)
        try:
            assert (cover_session.send('Browser.getWindowForTarget')['windowId'] ==
                    self.cdp.send('Browser.getWindowForTarget')['windowId'])
        finally:
            cover_session.detach()
        p.wait_for_function("()=>document.hidden",polling=50,timeout=3000)
        assert self.cover.evaluate('()=>!document.hidden')
        self.cover.wait_for_timeout(650)
        assert p.evaluate('()=>document.hidden')
        p.bring_to_front()
        p.wait_for_function("()=>!document.hidden")
        events=p.evaluate('()=>window.visibilityEvidence')
        assert p.evaluate('()=>document.hasFocus() && !document.hidden')
        self.note('visibility',transitions=events,same_window=True)
        c.transition(events)
        assert not p.locator('#assist-potion').is_checked()

    def battle(self):
        p=self.a
        for page in (self.b,p):
            page.bring_to_front()
            d.walk(page,'003')
            d.move(page,'003',27,182)
        for _ in range(150):
            w=self.snap(p)['world']
            self.ids=c.pair(w['player']['cell'],w['monsters'] or [])
            if self.ids:
                break
            p.wait_for_timeout(200)
        else:
            raise AssertionError('no chase pair')
        epoch=self.snap(p)['epoch']
        x,y=self.ids
        choices=p.locator('#monster-list')
        med=p.locator('#assist-potion')
        moves=self.r.ui.paths['/api/move']
        start=len(self.actions)
        choices.select_option(x)
        self.both('selected','',x)
        assert len(self.actions)==start
        self.cmd('battle-attack')
        med.check()
        assert med.is_checked()
        # Only the monster pursues. A and B stay at the same map cell.
        until=time.monotonic()+1.5
        while time.monotonic()<until:
            if any(row['mobs'].get(x,[0,''])[1]=='chase' for row in self.stream['A']):
                break
            p.wait_for_timeout(35)
        choices.select_option(y)
        assert not med.is_checked()
        self.both('selected-other',x,y)
        assert len(self.actions)==start+1
        self.r.ui.shot(p,'selection-before-order')
        self.cmd('battle-attack')
        med.check()
        assert med.is_checked()
        first=self.both('switched',y,y)
        if self.target_only:
            self.partial.append('native-visibility')
            p.wait_for_timeout(650)
        else:
            self.hide()
            self.both('returned',y,y)
        self.r.ui.shot(p,'owner')
        self.r.ui.shot(self.b,'observer')
        self.cmd('battle-stop')
        stopped=self.both('stopped','')
        assert first['mobs'][x][0]==stopped['mobs'][x][0]
        p.wait_for_timeout(1300)
        recovered=self.r.world.offline(p,1400)
        assert recovered['epoch']==epoch and not recovered['world']['game']['target']
        d.arrive(p,'003','27,182')
        p.wait_for_timeout(1600)
        end=self.both('recovered','')
        assert all(stopped['mobs'][k][0]==end['mobs'][k][0] for k in self.ids)
        assert not med.is_checked() and not p.locator('#assist-pet').is_checked()
        assert self.r.ui.paths['/api/move']==moves
        c.commands(self.actions[start:],self.ids)
        for who,rows in self.stream.items():
            if not any(r['mobs'].get(x,[0,''])[1]=='chase' and r['target']==x for r in rows):
                self.partial.append(who+'-chase')
            c.stopped(rows,y)
        self.note('no-replay',epoch=epoch,commands=self.actions[start:])

    def watch(self,who):
        def receive(event):
            if not self.ids:
                return
            try:
                s=json.loads(event['data'])['state']
                if s['ready']:
                    row=c.frame(s,self.cid,self.ids)
                    if row:
                        self.stream[who].append(dict(row,t=time.monotonic()))
            except Exception as exc:
                self.bad.append(type(exc).__name__)
        return receive

    def run(self,site):
        from tests.e2e.progression.levels import snapshot
        self.snap=snapshot
        p=self.enter('A',0)
        b=self.enter('B',1)
        self.setup(p,b)
        self.cmd('grant-gold')
        self.manual()
        self.stream={'A':[],'B':[]}
        self.ids=None
        self.cdp.on('Network.eventSourceMessageReceived',self.watch('A'))
        self.peer_cdp.on('Network.eventSourceMessageReceived',self.watch('B'))
        try:
            self.battle()
        finally:
            save(self.out/'stream.json',self.stream)
            save(self.out/'commands.json',self.actions)
        assert not self.bad
        self.ids=None
        self.peer_cdp.detach()
        self.cdp.detach()
        self.r.market.panel(p)
        self.r.market.choose(p,431)
        self.cmd('item-use')
        d.arrive(p,'057','91,110')
        before=snapshot(b)['world']
        assert before['game']['version']==0 and int(before['player']['gold'])==0
        self.logout(b)
        final=snapshot(p)
        proof=verify_save(site,final)
        rows=site.query(f"""SELECT json_build_object('id',request_id,'v',version,'result',result)
            FROM receipts WHERE character_id={int(self.cid)} AND kind='game' ORDER BY version""")
        for cmd in self.actions:
            rid=cmd['request_id']
            ack=self.replies[rid].json()
            matches=[r for r in rows if r['id']==rid]
            if 'code' in ack:
                assert ack['code']=='STALE_ASSETS' and not ack['committed'] and not matches
            else:
                assert matches==[dict(id=rid,v=ack['version'],result=ack['result'])]
        save(self.out/'ledger.json',rows)
        self.logout(p)
        p=self.enter('A',0,projected(final))
        again=snapshot(p)
        assert again['epoch']>final['epoch'] and verify_save(site,again)==proof
        assert not again['world']['game']['target'] and not p.locator('#assist-potion').is_checked()
        self.logout(p)
        return dict(mode='targets' if self.target_only else 'visibility',saved=proof,uncovered=self.partial+[
            'custom-potion-hotkey','pet-potion-target','reinforcement','individual-hit-attribution'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',type=c.group_name)
    parser.add_argument('--target-only',action='store_true',help='no tab switch, headless combat only')
    args = parser.parse_args()
    if not args.target_only and console.sample() != "open":
        parser.error("A visible, unlocked desktop is required for the tab switch.")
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
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='visibility-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=args.target_only,args=['--no-proxy-server'])
        network = Network(out)
        w = Visibility(browser,route,out,network)
        w.target_only=args.target_only
        try:
            save(out/'run.json',dict(site.proof,group=args.group,target_only=args.target_only,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==3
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

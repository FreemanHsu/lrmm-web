"""11A02–05 ordinary actor and passive same-map observer. UI commands only."""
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
from ..workshop.main import Workshop, projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from .checks import state, public, stat, check_heal, group_name, automatic, effect, hit


def ready(p,key):
    p.locator('#skill-list').select_option(key)
    p.locator('#skill-cast:enabled').wait_for(timeout=18000)


def ended(p):
    p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=4000)


def learn(p,key):
    p.locator('#skill-list').select_option(key)
    body,result=d.press(p,'#skill-learn','game')
    assert body['key']==key and '升至 1 级' in result['result']


class Combat(Workshop):
    def setup(self,p,observer):
        self.a,self.b=p,observer
        self.cid=self.snap(p)['world']['player']['id']
        self.frames={}
        self.actions=[]
        self.replies={}
        self.bad=[]
        self.partial=[]
        self.spent=[]
        self.done=set()
        self.peer=None
        def peer_event(event):
            try:
                s=json.loads(event['data'])['state']
                self.peer=public(s,self.cid) if s['ready'] else None
            except Exception as exc:
                self.bad.append(type(exc).__name__)
        def receive(event):
            try:
                s=json.loads(event['data'])['state']
                if s['ready']:
                    assert s['world']['player']['id']==self.cid
                    row=state(s)
                    self.frames.setdefault(row['v'],row)
            except Exception as exc:
                self.bad.append(type(exc).__name__)
        def request(req):
            if req.url==BASE+'/api/game':
                body=req.post_data_json
                self.actions.append({k:body[k] for k in ('request_id','action','epoch','asset_version',
                    'target','entry_generation','amount','mode','other','key') if k in body})
        def response(res):
            if res.url==BASE+'/api/game':
                self.replies[res.request.post_data_json['request_id']]=res
        self.cdp=p.context.new_cdp_session(p)
        self.cdp.send('Network.enable')
        self.cdp.on('Network.eventSourceMessageReceived',receive)
        self.peer_cdp=observer.context.new_cdp_session(observer)
        self.peer_cdp.send('Network.enable')
        self.peer_cdp.on('Network.eventSourceMessageReceived',peer_event)
        # Start fresh SSE streams after CDP subscription, keeping both actors logged in.
        for page in (observer,p):
            epoch=self.snap(page)['epoch']
            assert self.r.world.reset(page)['epoch']==epoch
            d.arrive(page,'057','91,110')
        p.on('request',request)
        p.on('response',response)
        p.bring_to_front()
        p.wait_for_function('()=>!document.hidden')

    def read(self):
        return state(self.snap(self.a))

    def see(self,own):
        limit=time.monotonic()+6
        while time.monotonic()<limit:
            seen=public(self.snap(self.b),self.cid)
            if seen and self.peer==seen and all(seen[k]==own[k] for k in seen):
                return seen
            self.a.wait_for_timeout(80)
        raise AssertionError('public mismatch')

    def cmd(self,control):
        for _ in range(6):
            answer=self.r.battle.command(self.a,control,None)
            if 'code' not in answer:
                return answer
            assert answer['code']=='STALE_ASSETS' and not answer['committed']
            self.a.wait_for_timeout(90)
        raise AssertionError('busy world')

    def refill(self,minimum=0):
        p=self.a
        a=self.read()
        if a['hp']==a['limit'] and a['mp']>=minimum:
            return
        assert self.cmd('game-rest')['result']=='开始休息'
        until=time.monotonic()+24
        while time.monotonic()<until:
            p.wait_for_timeout(250)
            b=self.read()
            assert b['rest'] and not b['target']
            if b['hp']==b['limit'] and b['mp']>=minimum:
                break
        else:
            raise AssertionError('rest stalled')
        assert self.cmd('game-rest')['result']=='结束休息' and not self.read()['rest']
        self.note('rest',before=a,after=b)

    def heal(self,key,pet=None):
        p=self.a
        ready(p,key)
        first=self.read()
        observed=self.see(first)
        body,ack=d.press(p,'#skill-cast','game')
        assert body['key']==key and not body.get('target') and not body.get('other')
        ended(p)
        last=self.read()
        observed_after=self.see(last)
        assert first['v']+1==ack['version']==last['v']-1
        owner,companion=check_heal(first,last,key,observed,observed_after,pet)
        self.note(key,actor_before=first,actor_after=last,peer_before=observed,peer_after=observed_after,
                  hero_gain=owner,pet_gain=companion,request=ack['request_id'])
        self.r.ui.shot(p,key)
        return owner,companion

    def interrupted(self):
        p=self.a
        ready(p,'heal')
        old=self.read()
        _,ack=d.press(p,'#skill-cast','game')
        stop=self.cmd('battle-stop')
        ended(p)
        s=self.snap(p)
        new=state(s)
        row,=[r for r in s['world']['game']['skills']['rows'] if r['key']=='heal']
        assert '中断' in stop['result'] and row['remaining_ms']>0
        assert new['v']==ack['version']+1==stop['version'] and old['mp']-new['mp']==6
        p.wait_for_timeout(850)
        assert self.read()==new and new['hp']==old['hp']
        self.note('heal-stop',admission=ack,stop=stop,remaining=row['remaining_ms'],mp=new['mp'])
        assert self.cmd('game-rest')['result']=='开始休息'
        p.wait_for_function("m=>+document.querySelector('#battle-hud .party-card:first-child .mp').textContent.match(/[0-9]+/)[0]>m",arg=new['mp'])
        restored=self.read()
        assert restored['rest'] and restored['mp']>new['mp']
        d.move(p,'057',92,110)
        assert not self.read()['rest']
        d.move(p,'057',91,110)
        self.note('walk-wakes',mp=restored['mp'])

    def points(self):
        for key in ['luck','str','dex','aim']:
            if key in self.done:
                continue
            old=self.snap(self.a)
            if not old['world']['game']['points']:
                break
            index=len(self.actions)
            ack=self.confirm(self.a,'stat-'+key,'stat',True)
            new=self.snap(self.a)
            cmd,=self.actions[index:]
            assert cmd['target']==key and cmd['amount']==1 and cmd['request_id']==ack['request_id']
            stat(old,new,key,ack)
            self.done.add(key)
            self.note('stat-recovered',key=key,stats=new['world']['player']['stats'],
                      points=new['world']['game']['points'],ack=ack)

    def win(self):
        p=self.a
        if self.read()['hp']<65:
            self.refill()
        self.r.battle.victory(p,self.r.battle.attack(p,2))
        p.wait_for_timeout(250)
        assert self.read()['map']=='003' and not self.read()['target']

    def level(self):
        p=self.a
        assert self.r.campaign.level(p)==1
        for _ in range(8):
            self.win()
            hurt=self.read()
            if hurt['hp']<hurt['limit']:
                assert self.heal('heal')[0]>0
                break
        else:
            raise AssertionError('no wound')
        self.refill(45)
        self.rest_under_attack()
        for _ in range(9):
            if self.r.campaign.level(p)>=2:
                break
            self.win()
        assert self.r.campaign.level(p)>=2
        self.points()
        learn(p,'bite')
        learn(p,'chorus')

    def rest_under_attack(self):
        p=self.a
        enemy=self.r.battle.attack(p,2)
        # A live target is necessary. Let one actual counterattack land.
        until=time.monotonic()+16
        while time.monotonic()<until:
            current=self.read()
            if not current['target'] or current['hp']<current['limit']:
                break
            p.wait_for_timeout(150)
        if not self.read()['target']:
            self.partial.append('no-engaged-rest')
            return
        enter=self.cmd('game-rest')
        before=self.read()
        assert before['rest'] and not before['target']
        p.wait_for_timeout(4400)
        after=self.read()
        assert after['rest'] and after['hp']<=before['hp'] and not after['target']
        ticks=[r for v,r in self.frames.items() if enter['version']<v<=after['v']]
        assert not any('休息恢复' in r['message'] for r in ticks)
        if after['hp']==before['hp']:
            self.partial.append('no-hit-during-rest')
        self.note('rest-engaged',before=before,after=after,ticks=ticks)
        self.cmd('game-rest')
        p.locator('#monster-list').select_option(enemy)
        self.cmd('battle-attack')
        self.r.battle.victory(p,enemy)

    def auto_receipts(self):
        self.a.wait_for_timeout(250)
        for cmd in self.actions:
            q=cmd['request_id']
            if cmd.get('mode')!='auto' or q in self.auto_checked:
                continue
            response=self.replies.get(q)
            if response is None:
                continue
            result=response.json()
            if response.status==200:
                old,new=cmd['asset_version'],result['version']
                if old not in self.frames or new not in self.frames:
                    continue
                item=automatic(cmd,result,self.frames[old],self.frames[new])
                self.spent.append(item)
                self.note('automatic',cmd=cmd,answer=result,before=self.frames[old],after=self.frames[new])
            else:
                assert response.status==409 and result['committed'] is False
                self.note('auto-rejected',cmd=cmd,code=result['code'])
            self.auto_checked[q]=(response.status,result.get('result'))

    def pet(self):
        p=self.a
        d.deploy(p)
        uid,=[r['id'] for r in d.pet_rows(p) if r['place']=='team']
        self.b.locator('#world[data-peer-pets="1"]').wait_for()
        healed=False
        for turn in range(5):
            p.locator('#pet-list').select_option(uid)
            p.locator('#assist-skill').select_option('bite')
            enemy=self.r.pets.solo(p,uid,2)
            p.locator('#assist-pet').check()
            self.r.battle.victory(p,enemy)
            self.auto_receipts()
            assert not p.locator('#assist-pet').is_checked()
            self.cmd('pet-follow')
            now=self.read()
            hp,cap=now['pet'][uid]
            assert hp>0
            if hp<cap and not healed:
                self.refill(10)
                healed=self.heal('chorus',uid)[1]>0
            if healed and 'bite' in self.spent:
                break
        if not healed:
            self.partial.append('no-positive-pet-heal')
        if 'bite' not in self.spent:
            self.partial.append('no-accepted-auto-bite')
        # Interrupt an armed, explicitly ordered fight. Check both current and recovered pages.
        enemy=self.r.battle.attack(p,2)
        p.locator('#assist-potion').check()
        assert p.locator('#assist-potion').is_checked()
        self.cmd('battle-stop')
        mark=len(self.actions)
        assert not p.locator('#assist-potion').is_checked() and not self.read()['target']
        epoch=self.snap(p)['epoch']
        recovered=self.r.world.offline(p,1400)
        assert recovered['epoch']==epoch and recovered['world']['map']=='003'
        d.arrive(p,'003')
        p.wait_for_timeout(1600)
        assert len(self.actions)==mark and not self.read()['target']
        assert all(not p.locator('#assist-'+key).is_checked() for key in ('pet','potion'))
        self.note('stopped-offline',enemy=enemy,no_commands=True,epoch=epoch)
        if p.locator(f'#monster-list option[value="{enemy}"]').count():
            p.locator('#monster-list').select_option(enemy)
            self.cmd('battle-attack')
            self.r.battle.victory(p,enemy)
        self.r.pets.pet(p,uid,'pocket',0)

    def fireballs(self):
        p=self.a
        samples=[]
        for _ in range(24):
            assert not (self.out/'STOP').exists() and not self.bad
            if 'hit' in samples and 'resisted' in samples and len(self.done)==4:
                break
            self.refill(20)
            ready(p,'fireball')
            def hp(page):
                monsters=self.snap(page)['world']['monsters']
                return next((v['hp'] for v in monsters if v['id']==enemy),0)
            for _ in range(5):
                enemy=self.r.battle.choose(p,2)
                old=self.read()
                initial_hp=hp(p)
                assert initial_hp==hp(self.b)>0
                ack=self.r.battle.command(p,'skill-cast',None)
                if 'code' not in ack:
                    break
                assert ack['code']=='INVALID_TARGET'
                with p.expect_response(BASE+'/api/move'):
                    p.locator('#battle-approach').click()
                p.wait_for_timeout(230)
                d.arrive(p,'003')
            else:
                raise AssertionError('no cast target')
            ended(p)
            p.wait_for_timeout(240)
            admission=self.frames[ack['version']]
            assert admission['cast']=='fireball' and admission['mp']==old['mp']-15
            events=[row for v,row in self.frames.items() if v>admission['v']]
            message=next((f['message'] for f in events if effect(f['message'])!='unknown'),'')
            remaining,observed=hp(p),hp(self.b)
            result=hit(message,initial_hp,remaining,observed)
            samples.append(result)
            self.note('fireball',target=enemy,cmd=ack,events=events,observed=result,
                      before=initial_hp,after=remaining,observer=observed)
            if p.locator(f'#monster-list option[value="{enemy}"]').count():
                p.locator('#monster-list').select_option(enemy)
                self.cmd('battle-attack')
                self.r.battle.victory(p,enemy)
                p.wait_for_timeout(210)
            self.points()
        for x in ('hit','resisted'):
            if x not in samples:
                self.partial.append('fireball-'+x)
        if len(self.done)<4:
            self.partial.append('remaining-stat')
        return samples

    def potions(self):
        p=self.a
        self.refill(20)
        d.walk(p,'006')
        for _ in range(3):
            if self.read()['map']!='006' or '8344' in self.spent:
                break
            enemy=self.r.battle.attack(p,216)
            p.locator('#assist-potion').check()
            until=time.monotonic()+100
            while time.monotonic()<until:
                self.auto_receipts()
                if '8344' in self.spent or not p.locator('#assist-potion').is_checked():
                    break
            else:
                raise AssertionError('potion deadline')
            self.note('potion-fight',enemy=enemy,used=list(self.spent),map=self.read()['map'])
            if self.read()['map']!='006' or '8344' in self.spent:
                break
            if self.read()['target']:
                break
            self.refill()
        if self.read()['map']=='006':
            # The scroll supersedes the chase. Do not leave the player under attack.
            self.r.market.panel(p)
            self.r.market.choose(p,431)
            self.cmd('item-use')
        d.arrive(p,'057','91,110')
        self.auto_receipts()
        assert not p.locator('#assist-potion').is_checked()
        mark=len(self.actions)
        p.wait_for_timeout(1600)
        assert len(self.actions)==mark
        for key in ('4338','8344'):
            if key not in self.spent:
                self.partial.append('auto-'+key)
        if '8344' in self.spent:
            assert self.spent.index('4338')<self.spent.index('8344')
        assert not self.bad

    def audit(self,site):
        cid=int(self.cid)
        rows=site.query(f"""SELECT json_build_object('id',request_id,'v',version,'result',result)
               FROM receipts WHERE character_id={cid} AND kind='game' ORDER BY version""")
        by_id={row['id']:row for row in rows}
        assert len(rows)==len(by_id)
        selected=[c for c in self.actions if c.get('mode')=='auto' or c['action']=='stat']
        assert len(selected)==len({c['request_id'] for c in selected})
        for c in selected:
            rid=c['request_id']
            if c['action']=='stat':
                assert by_id[rid]['result']=='属性提升 1 点' and by_id[rid]['v']==c['asset_version']+1
                continue
            if rid not in self.auto_checked:
                self.partial.append('missing-auto-frame')
                continue
            if self.auto_checked[rid][0]==200:
                assert by_id[rid]['v']==c['asset_version']+1
                assert by_id[rid]['result']==self.auto_checked[rid][1]
            else:
                assert rid not in by_id
        self.note('audit',checks=len(selected),successful=sum(c['request_id'] in by_id for c in selected))

    def run(self,site):
        from server.acceptance.s8b.levels import snapshot
        self.snap=snapshot
        self.auto_checked={}
        p=self.enter('A',0)
        other=self.enter('B',1)
        self.setup(p,other)
        self.cmd('grant-gold')
        self.r.market.panel(p)
        self.cmd('grant-supplies')
        p.locator('#shop-open').click()
        self.r.market.fill(p,'shop-buy input[data-kind="4338"]',1)
        self.cmd('buy-submit')
        assert self.r.market.count(p,4338)==1 and self.r.market.count(p,8344)==10
        self.r.market.panel(p,False)
        self.cmd('pet-grant-2')
        learn(p,'heal')
        learn(p,'fireball')
        self.interrupted()
        for page in (other,p):
            d.walk(page,'003')
        p.bring_to_front()
        self.level()
        self.pet()
        samples=self.fireballs()
        before=snapshot(other)
        assert before['world']['game']['version']==0 and int(before['world']['player']['gold'])==0
        self.peer_cdp.detach()
        self.logout(other)
        self.potions()
        self.audit(site)
        final=snapshot(p)
        proof=verify_save(site,final)
        self.cdp.detach()
        self.logout(p)
        save(self.out/'commands.json',self.actions)
        p=self.enter('A',0,projected(final))
        again=snapshot(p)
        assert again['epoch']>final['epoch'] and verify_save(site,again)==proof
        assert not p.locator('#assist-pet').is_checked() and not p.locator('#assist-potion').is_checked()
        self.logout(p)
        return dict(mode='combatcheck',points=sorted(self.done),saved=proof,effects=samples,
                    automatic=self.spent,uncovered=sorted(set(self.partial)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',type=group_name)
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
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='combatcheck-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Combat(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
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

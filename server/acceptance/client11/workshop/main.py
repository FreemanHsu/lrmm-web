"""11A06/08/15: ordinary shop, workshop, directed fusion and full-instance gift."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from server.acceptance.client11.lab import BASE, ROOT, Installation
from server.acceptance.client11.party.main import OUTPUT, assets, click, panel, social
from server.acceptance.client11.progression.main import Network
from server.acceptance.s8e.run import digest, owned, save


def chance(level, misses):
    base = (100, 100, 100, 85, 75, 65, 55, 40, 30, 20)
    assert 0 <= level < 10 and 0 <= misses <= 4 and (level >= 7 or misses == 0)
    return 100 if misses == 4 else base[level]+10*misses


def mix_partner(stock):
    # The quest reward can be the only 85. Both kinds of parent are legal.
    eligible = [pet for pet in stock if pet['kind'] == 85 and pet['place'] in ('team', 'pocket')]
    assert eligible, 'no accessible 85 for directed mix'
    return min(eligible, key=lambda pet: bool(pet.get('bound')))


def projected(state):
    g = state['world']['game']
    return dict(assets=assets(state), dex=g['pets']['dex'], mix_skill=g['pets']['mix_skill'],
                effective=g['economy']['effective'], vault=g['economy']['vault'])


def validate_moved(before, after, hat, wild):
    for k, sign in (('A',-1), ('B',1)):
        old, now = before[k], after[k]
        assert now['version']==old['version']+1 and now['bound']==old['bound']
        assert now['hero']==dict(old['hero'], gold=str(int(old['hero']['gold'])+3*sign))
        for field in ('gear','grants','quests','points','pity'):
            assert now[field]==old[field]
        for collection, entry in (('bag',hat),('pets',wild)):
            def others(x):
                return [v for v in x[collection] if v['id']!=entry['id']]
            assert others(old)==others(now)
            assert len(now[collection])==len(old[collection])+sign
            source, absent = (old, now) if sign<0 else (now, old)
            item, = [v for v in source[collection] if v['id']==entry['id']]
            assert absent[collection]==others(absent)
            keys = ('kind','qty','upgrade','misses','bound') if collection=='bag' else (
                'kind','place','level','xp','iv','bonus','hp','max_hp','mp','max_mp','gear','bound')
            assert all(item.get(key)==entry.get(key) for key in keys)


class Workshop:
    def __init__(self, browser, route, out, network):
        self.browser, self.r, self.out, self.net = browser, route, out, network
        self.pages = {}
        self.log = (out/'work.jsonl').open('x', buffering=1)
        self.drops = 0

    def note(self, event, **fields):
        self.log.write(json.dumps(dict(time=time.time(), event=event, **fields),ensure_ascii=False)+'\n')
        print(event,flush=True)

    def enter(self, k, template, prior=None):
        ui = self.r.ui
        p = self.pages[k] = ui.open_page(self.browser)
        self.net.listen(p,k)
        p.on('dialog', lambda d: d.accept() if d.message.startswith('最终确认本次交易？') else d.dismiss())
        chars = ui.login(p,k)
        if prior:
            role, = chars
            assert role==prior['assets']['hero']
            cid, name = role['id'], role['name']
        else:
            assert not chars
            cid, name = ui.create(p,template), ui.NAMES[template]
        self.r.world.enter(p,name,cid)
        state = self.r.world.reset(p)
        assert state['world']['player']['id']==cid
        if prior:
            assert projected(state)==prior
        else:
            assert assets(state)['version']==0 and state['world']['player']['template']==str(template)
        self.note('entered', player=k, cid=cid, epoch=state['epoch'])
        return p

    def logout(self, p):
        self.r.ui.logout(p)
        p.context.close()

    def book(self, p, n, pair):
        if not p.locator('#compendium').evaluate('node=>node.open'):
            p.locator('#compendium summary').click()
        p.locator('#dex-volumes').select_option(str(n))
        if p.locator('#dex-read').is_enabled():
            self.r.battle.command(p,'dex-read')
        p.locator('#dex-view').select_option('recipes')
        p.locator(f'#dex-records li[data-key="{pair}"]').wait_for()
        self.r.ui.shot(p, 'book-'+str(n))
        p.locator('#compendium summary').click()

    def farm(self, p):
        r = self.r

        class Journal:
            phase = None
            start = time.monotonic()
            active = 0

        class Miner(r.Game):
            def progress(self):
                assert not (self.folder/'STOP').exists() and not r.ui.errors
                assert time.monotonic()-self.last_progress < 900 and self.kills < 600
                level = r.campaign.level(self.a)
                if level!=self.level or self.kills%20==0:
                    self.level = level
                    row = dict(level=level, kills=self.kills, gp=r.market.gold(p),
                               ore=r.market.count(p,5407), zone=self.zone())
                    print(row,flush=True)
                    self.levels.write(json.dumps(row)+'\n')

        g = Miner(p,Journal(),self.out)
        try:
            g.start()
            self.book(p,0,'2+85')
            while g.state(401)!=2:
                g.progress()
                g.step()
            while not any(row['kind']=='85' for row in r.pets.roster(p)):
                g.hunt('003',27,182,85)
                g.progress()
                g.train()
            g.go('057',91,110)
            self.book(p,401,'177+125')
            g.progress()
            while g.level<5 or r.market.gold(p)<500:
                g.hunt('017',37,136,53)
                g.progress()
                g.train()
            g.go('057',91,110)
            for dest in ('130','001'):
                self.station(p, dest, guided=True)
            while r.market.count(p,5407)<84:
                g.hunt('001',59,178,21,232,177)
                g.progress()
                g.train()
                g.deploy()
            self.note('mined', kills=g.kills, ore=r.market.count(p,5407), level=g.level)
            for dest in ('130','057'):
                self.station(p,dest)
            r.move(p,91,110)
            return g.kills
        finally:
            g.events.close()
            g.levels.close()

    def station(self, p, dest, guided=False):
        r = self.r
        origin = r.world.state(p)['map']
        travel = r.world.reset(p)['world']['travel']
        r.move(p,*travel['cell'])
        before = r.market.gold(p)
        if guided:
            p.locator('#quest-list').select_option('403')
            p.locator('#quest-go').click()
            assert p.locator('#travel-list').input_value()==dest and before==r.market.gold(p)
        else:
            p.locator('#travel-list').select_option(dest)
        r.battle.command(p,'travel-submit')
        r.arrive(p,dest)
        assert before-r.market.gold(p)==travel['cost']==(40 if origin=='057' else 0)
        self.note('travel', origin=origin, destination=dest, fee=travel['cost'])

    def confirm(self, p, control, action, lose):
        if not lose:
            return self.r.battle.command(p,control)
        sent=[]
        def discard(route):
            response=route.fetch(max_redirects=0)
            sent.append((route.request.post_data_json, response.status, response.json()))
            route.abort()
        p.route(BASE+'/api/game', discard, times=1)
        with p.expect_response(lambda r:r.url.startswith(BASE+'/api/operations/')) as response:
            p.locator('#'+control).click()
        (payload,status,ack),=sent
        row=response.value.json()
        assert response.value.status==status==200 and row['replayed']
        assert payload['action']==action and payload['request_id']==row['request_id']==ack['request_id']
        assert response.value.url==BASE+'/api/operations/'+row['request_id']
        assert ack['result']==row['result'] and ack['version']==row['version']
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=row['version'])
        self.drops+=1
        self.note('lost-response', action=action, request_id=row['request_id'], version=row['version'])
        return row

    def process(self,p,action,key,level,misses,lose,attempt):
        market=self.r.market
        with p.expect_response(BASE+'/api/workshop') as result:
            p.locator('#work-refresh').click()
        q=result.value.json()
        assert result.value.status==200 and q['near']
        p.locator('#work-mode').select_option(action)
        p.locator('#work-choice').select_option(key)
        offer=q[action][key]
        assert not offer['code'] and not offer['bound'] and offer['kind']==230
        if action=='craft':
            assert offer['next']==0 and offer['fee']==51 and offer['needs']==[[5407,2]]
        else:
            assert offer['next']==level+1 and offer['misses']==misses
            assert offer['chance']==chance(level,misses) and offer['needs']==[[5407,1+level//3]]
        cost=offer['fee']
        text=p.locator('#work-preview').inner_text()
        assert f'{cost} GP' in text and f'{offer["chance"]}%' in text and '可交易' in text
        gp, ore=market.gold(p), market.count(p,5407)
        p.locator('#work-review').click()
        p.locator('#work-cancel').click()
        assert gp==market.gold(p) and ore==market.count(p,5407)
        p.locator('#work-review').click()
        self.r.ui.shot(p,'work-'+str(attempt))
        row=self.confirm(p,'work-confirm',action,lose)
        assert gp-market.gold(p)==cost and ore-market.count(p,5407)==offer['needs'][0][1]
        assert row['version']==q['version']+1 and f'-{cost} GP' in row['result']
        assert p.locator('#work-confirm').is_hidden()
        self.note(action, offer=offer, receipt=row, gp=market.gold(p), ore=market.count(p,5407))
        return '失败' not in row['result']

    def make(self,p):
        r=self.r
        r.market.panel(p)
        p.locator('#shop-open').click()
        p.locator('#workshop summary').click()
        assert self.process(p,'craft','230',0,0,True,0)
        item=r.market.items(p,230)
        uid=item.get_attribute('data-id')
        level=misses=tries=failures=0
        while level<10:
            tries+=1
            success=self.process(p,'enhance',uid,level,misses,level>=7 or tries==1,tries)
            if success:
                level+=1
                misses=0
            else:
                assert chance(level,misses)<100
                failures+=1
                if level>=7:
                    misses+=1
            assert item.get_attribute('data-id')==uid and item.get_attribute('data-upgrade')==str(level)
            assert item.get_attribute('data-misses')==str(misses)
        p.locator('#workshop summary').click()
        r.market.choose(p,230)
        r.battle.command(p,'item-equip')
        r.ui.shot(p,'helmet')
        r.market.panel(p,False)
        hat=assets(r.world.reset(p))['gear']['helmet']
        assert hat['upgrade']==10 and hat['id']==uid and not hat.get('bound')
        return dict(id=uid, tries=tries, failures=failures, level=level)

    def mix(self,p):
        r=self.r
        stock=assets(r.world.reset(p))['pets']
        base=min((x for x in stock if x['kind']==2 and x.get('bound') and x['place']=='team'),
                 key=lambda x:x['slot'])
        sub=mix_partner(stock)
        for pet in (base,sub):
            uid=pet['id']
            if pet['gear'].get('kind'):
                r.pets.pet(p,uid,'unequip')
            if pet['place']=='team':
                p.locator('#pet-slot').fill('')
                r.pets.pet(p,uid,'pocket')
            if not pet['hp']:
                r.pets.pet(p,uid,'revive')
        a,b=base['id'],sub['id']
        main,other=p.locator('#pet-main'),p.locator('#pet-sub')
        main.select_option(b)
        other.select_option(a)
        assert '此方向暂无可用配方' in p.locator('#pet-preview').inner_text()
        assert p.locator('#pet-mix').is_disabled()
        r.ui.shot(p,'reverse')
        for i in range(3):
            before=r.world.reset(p)['world']['game']['pets']
            quote,=[x for x in before['previews'] if (x['main'],x['sub'])==(a,b)]
            assert quote['misses']==i and quote['guaranteed']==(i==2)
            assert quote['kind']==53 and quote['allowed'] and quote['bound'] and quote['cost']==100
            main.select_option(a)
            other.select_option(b)
            text=p.locator('#pet-preview').inner_text()
            assert '产物绑定' in text and f"成功率 {quote['chance']}%" in text
            gp=r.market.gold(p)
            p.locator('#pet-mix').click()
            p.locator('#pet-cancel').click()
            assert r.market.gold(p)==gp
            p.locator('#pet-mix').click()
            r.ui.shot(p,'mix-'+str(i))
            result=self.confirm(p,'pet-confirm','pet_mix',not i)
            assert r.market.gold(p)==gp-100
            after=r.world.reset(p)['world']['game']['pets']
            self.note('mix', attempt=i+1, preview=quote, receipt=result)
            if '失败' in result['result']:
                assert i<2 and before['list']==after['list'] and before['mix_skill']==after['mix_skill']
                continue
            old={x['id'] for x in before['list']}
            fresh={x['id'] for x in after['list']}
            assert old-fresh=={a,b}
            child,=[x for x in after['list'] if x['id'] not in old]
            assert child['kind']==53 and child['bound'] and child['level']==quote['level']
            assert child['bonus']==quote['bonus'] and child.get('iv',0) in range(-8,9)
            assert after['mix_skill']==before['mix_skill']+1
            return dict(id=child['id'], iv=child.get('iv',0), attempts=i+1)
        raise AssertionError('guarantee not honored')

    def craft(self):
        a=self.enter('A',0)
        kills=self.farm(a)
        hat=self.make(a)
        return self.finish(a,kills,hat)

    def resume(self,site,player,prior):
        # No replay. Require the original completed enhancement series and exactly
        # one subsequent equip, with no intervening login, mix or asset change.
        from . import checkpoint
        from ..storage.main import verify_save
        start, mined, last, tries, failures, drops = checkpoint.load(site,player,prior)
        a=self.pages['A']=self.r.ui.open_page(self.browser)
        self.net.listen(a,'A')
        role,=self.r.ui.login(a,'A')
        assert role['id']==start['cid']
        self.r.world.enter(a,role['name'],role['id'])
        snap=self.r.world.reset(a)
        assert snap['epoch']==start['epoch']+1
        current=assets(snap)
        assert current['version']==last['receipt']['version']+1
        hat=current['gear']['helmet']
        assert hat['kind']==230 and hat['upgrade']==10 and not hat.get('bound')
        assert self.r.market.gold(a)==last['gp'] and self.r.market.count(a,5407)==last['ore']
        assert verify_save(site,snap)
        self.note('resumed',source=prior.name,epoch=snap['epoch'],version=current['version'])
        self.drops=drops
        return self.finish(a,mined['kills'],dict(id=hat['id'],level=10,tries=tries,failures=failures))

    def finish(self,a,kills,hat):
        product=self.mix(a)
        before=projected(self.r.world.reset(a))
        assert before['assets']['grants']['quest:401']
        assert any(x['kind']==53 for x in before['dex']['pets'])
        self.logout(a)
        a=self.enter('A',0,before)
        self.r.ui.shot(a,'returned')
        self.logout(a)
        save(self.out/'owner.json',before)
        return dict(mode='craft', kills=kills, hat=hat, product=product, recovered=self.drops)

    def transfer(self, prior):
        r=self.r
        proof=json.loads((prior/'result.json').read_bytes())
        assert proof['mode']=='craft' and proof['hat']['level']==10
        owner=json.loads((prior/'owner.json').read_bytes())
        a=self.enter('A',0,owner)
        hat=owner['assets']['gear']['helmet']
        assert hat['id']==proof['hat']['id'] and hat['upgrade']==10 and not hat.get('bound')
        product=proof['product']['id']
        stock=owner['assets']['pets']
        child,=[x for x in stock if x['id']==product]
        assert child['kind']==53 and child.get('bound')
        wild=next(x for x in stock if not x.get('bound') and x['place'] in ('team','pocket')
                  and not x['gear'].get('kind'))
        uid=wild['id']
        if wild['place']=='team':
            a.locator('#pet-slot').fill('')
            r.pets.pet(a,uid,'pocket')
        r.market.panel(a)
        r.battle.command(a,'unequip-helmet')
        a.locator('#shop-open').click()
        line=a.locator(f'#shop-sell input[data-id="{hat["id"]}"]')
        assert '+10' in line.get_attribute('aria-label')
        line.fill('1')
        gp=r.market.gold(a)
        a.locator('#sell-submit').click()
        a.locator('#sale-details').filter(has_text='+10').wait_for()
        r.ui.shot(a,'cancel-sale')
        a.locator('#sell-cancel').click()
        assert r.market.count(a,230)==1 and gp==r.market.gold(a)
        r.market.panel(a,False)
        b=self.enter('B',2)
        pages={'A':a,'B':b}
        before={k:assets(r.world.reset(p)) for k,p in pages.items()}
        wild,=[x for x in before['A']['pets'] if x['id']==uid]
        assert wild['place']=='pocket'
        save(self.out/'before.json',before)
        aid,bid=(before[k]['hero']['id'] for k in 'AB')
        for p in pages.values():
            panel(p)
        click(a,f'#trade-body [data-action=invite][data-target="{bid}"]','trade')
        key=click(b,'#trade-accept','trade')['key']
        a.locator(f'#trade-pets input[data-id="{product}"]:disabled').wait_for()
        a.locator(f'#trade-items input[data-id="{hat["id"]}"]').fill('1')
        a.locator(f'#trade-pets input[data-id="{uid}"]').check()
        side=f'#trade-body > .trade-sides [data-side="{aid}"]'
        for gp in (2,3):
            a.locator('#trade-gp').fill(str(gp))
            proposal=click(a,'#trade-offer','trade')
            assert proposal['offer']==dict(gp=gp,items=[dict(id=hat['id'],qty=1)],pets=[uid])
            for p in pages.values():
                col=p.locator(side)
                col.locator('b').filter(has_text=f'{gp} GP').wait_for()
                col.locator('small').filter(has_text='未锁定').first.wait_for()
                assert '+10' in col.inner_text() and '成长 '+str(wild.get('iv',0))+'%' in col.inner_text()
                assert p.locator('#trade-confirm').is_disabled()
                assert p.locator('#trade-body > .trade-sides [data-locked=false]').count()==2
            for p in pages.values():
                click(p,'#trade-lock','trade')
            for p in pages.values():
                p.locator('#trade-confirm:enabled').wait_for()
            r.ui.shot(b,'locked-'+str(gp))
            first=click(a,'#trade-confirm','trade')
            b.locator(side).filter(has_text='已最终确认').wait_for()
            if gp==2:
                superseded=first['request_id']
            else:
                final=click(b,'#trade-confirm','trade')
        ids={'A':first['request_id'], 'B':final['request_id']}
        self.note('final', key=key, confirmations=ids, superseded=superseded)
        after={}
        archive=None
        for k,p in pages.items():
            p.locator('#trade-toggle[data-active=false]').wait_for()
            record,=social(p)['trade']['history']
            assert record['id']==key and (archive is None or record==archive)
            archive=record
            snap=r.world.reset(p)
            after[k]=projected(snap)
            assert not any(x['request_id']==superseded for x in snap['receipts'])
            receipt,=[x for x in snap['receipts'] if x.get('result')=='交易完成 '+key]
            assert receipt['request_id']==ids[k] and receipt['version']==after[k]['assets']['version']
        validate_moved(before,{k:v['assets'] for k,v in after.items()},hat,wild)
        assert any(x['kind']==wild['kind'] for x in after['B']['dex']['pets'])
        save(self.out/'after.json', after)
        for p in pages.values():
            self.logout(p)
        for k in 'AB':
            p=self.enter(k,0 if k=='A' else 2,after[k])
            assert social(p)['trade']['history']==[archive]
            panel(p)
            p.locator('#trade-history > summary').click()
            p.locator(f'#trade-history > details[data-id="{key}"] > summary').click()
            p.locator('#trade-history .trade-sides').filter(has_text='+10').wait_for()
            r.ui.shot(p,k+'-history')
            p.locator('#trade-close').click()
            self.logout(p)
        return dict(mode='transfer', receipt=archive, actor_ids=[aid,bid], confirmations=ids,
                    hat=hat['id'], pet=uid, iv=wild.get('iv',0), superseded=superseded)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('installation')
    ap.add_argument('group')
    ap.add_argument('mode', choices=['craft','resume','transfer'])
    ap.add_argument('--prior',type=Path)
    args=ap.parse_args()
    assert bool(args.prior)==(args.mode!='craft')
    instance=Installation(args.installation)
    players=instance.players(args.group)
    assert set(players)=={'A','B'} and players['A'][0]!=players['B'][0]
    meta=dict(instance.proof, system_id=instance.system_id, rules=instance.baseline['rules_digest'],
              group=args.group)
    if args.prior:
        assert args.prior.parent==OUTPUT and args.prior.name.startswith('workshop-')
        owned(args.prior,directory=True,private=True)
        prior=json.loads(owned(args.prior/'run.json').read_bytes())
        assert prior['mode']=='craft' and all(meta[k]==prior[k] for k in meta)
    for k in list(os.environ):
        if k.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[k]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='workshop-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART, ui.BASE, ui.URL, ui.credentials=out, BASE, BASE+'/?mode=remake', players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network=Network(out)
        w=Workshop(browser,route,out,network)
        try:
            save(out/'run.json',dict(meta, mode='craft' if args.mode=='resume' else args.mode, chrome=browser.version,
                prior=args.prior.name if args.prior else None, platform=platform.platform(),
                script=digest(Path(__file__)), pid=(instance.profile/'server.pid').read_text().strip(),
                head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            if args.mode=='resume':
                result=w.resume(instance,players['A'][0],args.prior)
            else:
                result=w.transfer(args.prior) if args.prior else w.craft()
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==(4 if args.mode=='transfer' else 2)
            instance.check()
            save(out/'result.json',result)
            print('verified',args.mode,flush=True)
        except Exception:
            for k,p in w.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p,'failure-'+k)
            raise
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

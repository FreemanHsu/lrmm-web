"""A05/A10/A11. One ordinary player. Mutations only via visible game controls."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback
from types import SimpleNamespace

from ..lab import Installation, BASE, ROOT
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import Workshop, projected, save, digest
from ..storage.main import verify_save
from .checks import HP, MP, BELT, SHELF, items, game, funds, bank, buy, ready, refill, split_check, audit


def one(s, kind, bound, vault=False):
    rows = game(s)['economy']['vault'] if vault else game(s)['bag']
    x, = [r for r in rows if r['kind']==kind and bool(r.get('bound'))==bound]
    return x


def same(a, b):
    assert projected(a)==projected(b) and funds(a)==funds(b)


class Shop(Workshop):
    def command(self, control, action, deny=None, **fields):
        p, old = self.pages['A'], self.s
        with p.expect_response(BASE+'/api/game') as pending:
            p.locator('#'+control).click()
        response = pending.value
        body, reply = response.request.post_data_json, response.json()
        assert body['action']==action and body['asset_version']==game(old)['version']
        assert all(body[k]==v for k,v in fields.items())
        if action in ('buy','sell','withdraw','deposit','bank_in','bank_out'):
            npc = game(old)['economy']['shop' if action in ('buy','sell') else 'storage']
            assert npc['near'] and body['npc']==npc['npc'] and body['quote']
        event = dict(id=body['request_id'],action=action,expected=fields,before=funds(old))
        if deny:
            code, message = deny
            assert response.status==409 and reply==dict(committed=False,code=code)
            p.locator('#economy-status').filter(has_text=message).wait_for()
            same(old,self.snapshot(p))
            event.update(code=code,v=game(old)['version'])
            self.r.ui.shot(p,'denied-'+control)
        else:
            assert response.status==200 and reply['request_id']==body['request_id']
            assert reply['version']==game(old)['version']+1
            p.wait_for_function('v=>+document.querySelector("#battle-panel").dataset.version===v',
                                arg=reply['version'])
            self.s = self.snapshot(p)
            assert game(self.s)['version']==reply['version']
            event.update(result=reply['result'],v=reply['version'],after=funds(self.s))
        self.ledger.append(event)
        self.note('command',**event)
        return reply.get('result')

    def draft(self, p):
        ui = self.r.ui
        p.locator('#shop-open').click()
        before = ui.paths['/api/game']
        a,b = [p.locator(f'#shop-buy input[data-slot="{n}"]') for n in (0,1)]
        a.fill('2')
        b.fill('1')
        assert p.locator('#buy-total').inner_text()=='60 GP'
        a.fill('1')
        assert p.locator('#buy-total').inner_text()=='40 GP'
        p.locator('#shop-tier').select_option('2')
        assert a.is_visible() and b.is_visible()
        ui.shot(p,'draft')
        p.locator('#buy-clear').click()
        assert not a.input_value() and not b.input_value() and p.locator('#buy-submit').is_disabled()
        p.locator('#shop-tier').select_option('0')
        a.fill('1')
        self.r.market.panel(p,False)
        self.r.market.panel(p)
        p.locator('#shop-open').click()
        assert not a.input_value() and p.locator('#buy-submit').is_disabled()
        same(self.s,self.snapshot(p))
        assert before==ui.paths['/api/game']
        self.note('cart-cleared',prices=[60,40],requests=0)

    def purchase(self, p, order, name):
        p.locator('#shop-open').click()
        rows,total,bound,expected = buy(funds(self.s),order)
        bag = items(self.s)
        for i,n in order.items():
            field = p.locator(f'#shop-buy input[data-slot="{i}"]')
            kind,price = SHELF[i]
            assert field.get_attribute('data-kind')==str(kind)
            assert field.get_attribute('data-price')==str(price)
            field.fill(str(n))
            bag[kind,bound] += n
        label = str(total)+' GP'+(' · 用到绑定金币，整单绑定' if bound else '')
        assert p.locator('#buy-total').inner_text()==label
        self.r.ui.shot(p,name)
        result = self.command('buy-submit','buy',price=str(total),lines=rows)
        assert result==f'购买 {sum(order.values())} 件物品，-{total} GP'
        assert items(self.s)==bag and funds(self.s)==expected
        assert p.locator('#game-gold').inner_text()==str(expected[0])+' GP'
        self.note(name,total=total,bound=bound,received=sum(order.values()))

    def sell(self,p):
        p.locator('#shop-open').click()
        rows = sorted([one(self.s,MP,b) for b in (True,False)],key=lambda r:r['slot'])
        before = self.r.ui.paths['/api/game']
        fields = [p.locator(f'#shop-sell input[data-id="{r["id"]}"]') for r in rows]
        for field in fields:
            field.fill('1')
        assert p.locator('#sell-total').inner_text()=='10 GP'
        p.locator('#sell-clear').click()
        assert all(not field.input_value() for field in fields) and p.locator('#sell-submit').is_disabled()
        same(self.s,self.snapshot(p))
        assert self.r.ui.paths['/api/game']==before
        for field in fields:
            field.fill('1')
        bag = items(self.s)
        g,b,t,u = funds(self.s)
        for bound in (True,False):
            bag[MP,bound] -= 1
        lines = [dict(id=r['id'],slot=r['slot'],qty=1,price='5') for r in rows]
        self.r.ui.shot(p,'mixed-sale')
        result = self.command('sell-submit','sell',price='10',lines=lines)
        assert result=='出售 2 件物品，+10 GP'
        assert funds(self.s)==(g+10,b+5,t,u) and items(self.s)==bag
        self.note('sale-cleared-and-resubmitted',bound_proceeds=5,free_proceeds=5)

    def money(self,p,direction,qty,deny=False):
        p.locator('#storage-open').click()
        field = p.locator('#bank-amount')
        btn = 'bank-'+direction
        before = self.r.ui.paths['/api/game']
        for invalid in ('0','4294967296'):
            field.fill(invalid)
            assert p.locator('#'+btn).is_disabled()
        assert before==self.r.ui.paths['/api/game']
        old = self.s
        field.fill(str(qty))
        failure = ('INSUFFICIENT_GOLD','金币不足') if deny else None
        self.command(btn,'bank_'+direction,failure,amount=qty)
        expected = funds(old) if deny else bank(funds(old),direction,qty)
        assert funds(self.s)==expected
        assert items(old)==items(self.s) and items(old,True)==items(self.s,True)
        self.wallet(p)

    def wallet(self,p):
        g,b,t,u = funds(self.s)
        assert p.locator('#game-gold').inner_text()==f'{g} GP'
        assert p.locator('#economy-status').inner_text().startswith(f'{g} GP · 其中绑定 {b} GP · ')
        assert p.locator('#bank-balance').inner_text()==f'存款 {t} GP · 其中绑定 {u} GP，存取优先转移绑定金币'

    def choose(self,p,row,slot,n):
        p.locator(f'#game-bag [data-id="{row["id"]}"] button').click()
        p.locator('#item-slot').fill(str(slot+1))
        p.locator('#item-amount').fill(str(n))

    def split(self,p,row,n):
        old = self.s
        slot = max(set(range(80))-{r['slot'] for r in game(old)['bag']})
        self.choose(p,row,slot,n)
        self.command('item-split','split',target=row['id'],slot=slot,amount=n)
        return split_check(old,self.s,row,slot,n)

    def stacking(self,p):
        old = self.s
        bound,free = [one(old,MP,b) for b in (True,False)]
        new = self.split(p,bound,2)
        for dest in (free,bound):
            self.choose(p,new,dest['slot'],2)
            rejection = ('BOUND_MISMATCH','绑定与可交易物品不能合堆') if dest==free else None
            self.command('item-merge','merge',rejection,target=new['id'],amount=2,slot=dest['slot'])
        assert game(old)['bag']==game(self.s)['bag'] and funds(old)==funds(self.s)
        self.note('split-reject-merge',stack=bound['id'],qty=bound['qty'])

    def capacity(self,p,pet,belt):
        before = self.s
        start = len(game(before)['bag'])
        assert start<80 and not items(before,True)
        for _ in range(start,80):
            row = max((r for r in game(self.s)['bag'] if r['kind'] in (HP,MP)
                       and r.get('bound')),key=lambda r:r['qty'])
            assert row['qty']>1
            single = self.split(p,row,1)
        assert len(game(self.s)['bag'])==80 and '80 / 80' in p.locator('#game-capacity').inner_text()
        p.locator('#pet-list').select_option(pet)
        self.command('pet-unequip','pet_unequip',('FULL','背包已满'),target=pet)
        assert self.r.pets.byid(p,pet)['gearId']==belt and items(self.s)==items(before)
        p.locator('#storage-open').click()
        p.locator(f'#game-bag [data-id="{single["id"]}"] button').click()
        p.locator('#item-amount').fill('1')
        self.command('item-deposit','deposit',target=single['id'],amount=1)
        assert len(game(self.s)['bag'])==79
        placed = one(self.s,single['kind'],True,True)
        assert placed['qty']==1 and placed['id']==single['id']
        assert items(self.s)+items(self.s,True)==items(before)
        p.locator('#pet-list').select_option(pet)
        self.command('pet-unequip','pet_unequip',target=pet)
        assert not self.r.pets.byid(p,pet)['gearId'] and one(self.s,BELT,True)['id']==belt
        assert len(game(self.s)['bag'])==80
        self.command('item-sort','sort')
        assert len(game(self.s)['bag'])<80
        p.locator('#storage-open').click()
        p.locator(f'#vault-list [data-id="{placed["id"]}"] button').click()
        p.locator('#vault-amount').fill('1')
        self.command('item-withdraw','withdraw',target=placed['id'],amount=1)
        expected = items(before)
        expected[BELT,True]+=1
        assert items(self.s)==expected and not items(self.s,True)
        assert funds(self.s)==funds(before) and one(self.s,BELT,True)['id']==belt
        self.note('full-retry',counts=[80,79,80],splits=80-start,belt=belt,deposit=placed['id'])

    def prepare(self,p):
        from ..desktop import run as d
        d.arrive(p,'057','91,110')
        d.game(p,'grant-gold')
        self.r.market.panel(p)
        for key in ('grant-equipment','grant-supplies'):
            d.game(p,key)
        for kind in (5911,5905):
            self.r.market.choose(p,kind)
            d.game(p,'item-equip')
        self.s = self.snapshot(p)
        assert funds(self.s)==(1000,1000,0,0)
        self.purchase(p,{5:1},'starter-belt')
        belt = one(self.s,BELT,True)['id']
        self.r.market.panel(p,False)
        if p.locator('#game-auto').get_attribute('aria-pressed')=='false':
            d.game(p,'game-auto')
        d.game(p,'pet-grant-2')
        d.deploy(p)
        pet, = [r['id'] for r in d.pet_rows(p) if r['place']=='team']
        p.locator('#pet-list').select_option(pet)
        self.s = self.snapshot(p)
        self.command('pet-equip','pet_equip',target=pet)
        assert self.r.pets.byid(p,pet)['gearId']==belt
        clock = SimpleNamespace(phase=None,start=time.monotonic(),active=0)
        farmer = self.r.Game(p,clock,self.out)
        try:
            for _ in range(170):
                assert not (self.out/'STOP').exists() and not self.r.ui.errors
                assert time.monotonic()-farmer.last_progress<300
                if ready(self.snapshot(p)):
                    break
                farmer.hunt('003',40,187,5)
            else:
                raise AssertionError('insufficient ordinary funds')
            farmer.go('057',91,110)
            self.s = self.snapshot(p)
            assert ready(self.s) and farmer.kills>0 and self.r.campaign.level(p)>1
            self.note('ordinary-proceeds',level=self.r.campaign.level(p),kills=farmer.kills,
                      funds=funds(self.s),points=game(self.s)['points'])
        finally:
            farmer.events.close()
            farmer.levels.close()
        return pet,belt,farmer.kills

    def stats(self,p):
        for key,label in [('luck','幸运'),('str','力量'),('dex','敏捷'),('aim','准确')]:
            old = self.s
            expected = dict(old['world']['player']['stats'])
            expected[key]+=1
            result = self.command('stat-'+key,'stat',target=key,amount=1)
            assert result=='属性提升 1 点' and self.s['world']['player']['stats']==expected
            assert game(self.s)['points']==game(old)['points']-1
            assert p.locator('#stat-'+key).inner_text()==f'{label} {expected[key]} ＋'
            self.note('single-point',key=key,new=expected[key],remaining=game(self.s)['points'])
            if key=='luck':
                self.r.ui.shot(p,'luck')

    def run(self,site):
        from server.acceptance.s8b.levels import snapshot
        self.snapshot,self.ledger = snapshot,[]
        p = self.enter('A',0)
        pet,belt,kills = self.prepare(p)
        self.stats(p)
        self.r.market.panel(p)
        self.draft(p)
        self.purchase(p,{0:1,1:1,3:1},'free-cart')
        self.stacking(p)
        self.sell(p)
        g,b,t,u = funds(self.s)
        self.money(p,'in',g+1,True)
        self.money(p,'in',b+1)
        self.money(p,'out',b+2,True)
        self.money(p,'out',b-3)
        self.purchase(p,refill(self.s),'mixed-cart')
        assert funds(self.s)[1]==0
        self.money(p,'out',4)
        self.money(p,'in',4)
        self.money(p,'out',1)
        assert funds(self.s)[1:]==(1,3,2)
        self.r.ui.shot(p,'mixed-wallet')
        self.capacity(p,pet,belt)
        old = self.s
        saved = verify_save(site,old)
        self.logout(p)
        p = self.enter('A',0,projected(old))
        self.s = snapshot(p)
        same(old,self.s)
        assert self.s['epoch']>old['epoch'] and verify_save(site,self.s)==saved
        self.r.market.panel(p)
        p.locator('#storage-open').click()
        self.wallet(p)
        assert one(self.s,BELT,True)['id']==belt and not self.r.pets.byid(p,pet)['gearId']
        self.r.ui.shot(p,'returned')
        self.logout(p)
        cid = int(self.s['world']['player']['id'])
        rows = site.query(f"""SELECT json_build_object('id',r.request_id,'v',r.version,
          'result',r.result,
          'old',json_build_array(g.balance_before,g.bound_before,g.bank_before,g.bound_bank_before),
          'new',json_build_array(g.balance_after,g.bound_after,g.bank_after,g.bound_bank_after))
          FROM receipts r LEFT JOIN gp_ledger g USING(character_id,version)
          WHERE r.kind='game' AND r.character_id={cid} ORDER BY r.version""")
        audit(rows,self.ledger)
        rejected = [e['code'] for e in self.ledger if 'code' in e]
        assert rejected==['BOUND_MISMATCH','INSUFFICIENT_GOLD','INSUFFICIENT_GOLD','FULL']
        return dict(mode='shops',kills=kills,funds=funds(self.s),rejected=rejected,
                    checked_receipts=len(self.ledger)-len(rejected),saved=saved,
                    final_version=game(self.s)['version'],stats=self.s['world']['player']['stats'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6'])
    parser.add_argument('group',choices=['shops'])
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
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='shops-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Shop(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified shops',flush=True)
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

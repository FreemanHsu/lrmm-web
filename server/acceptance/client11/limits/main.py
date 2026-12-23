"""Ordinary Chrome controls, two separate runs for fresh and prepared characters."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import time
import traceback
from types import SimpleNamespace

from ..competition.main import hold, ms, response
from ..desktop import run as d
from ..fixture import high_accounts
from ..lab import BASE, ROOT, Installation
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import projected, save, digest
from ..storage.main import verify_save
from ..extension.evidence import revision
from ..petchecks.main import Session, snap, game, farm, make, command, GAME
from ..shops.checks import funds, items, buy
from .checks import group_name, elapsed, quality, shelf


class Limits(Session):
    def audit(self,site,p,row=None):
        self.r.market.panel(p,False)
        end=snap(p)
        cid=int(end['world']['player']['id'])
        self.logout(p)
        saved=verify_save(site,end)
        p=self.open_slot(row,end) if row else self.enter('A',0,projected(end))
        again=snap(p)
        assert again['epoch']>end['epoch'] and projected(again)==projected(end)
        self.r.ui.shot(p,'returned')
        self.logout(p)
        assert verify_save(site,again)==saved
        records=site.query(f"""SELECT json_build_object('id',r.request_id,'v',r.version,'result',r.result,
             'delta',g.delta) FROM receipts r LEFT JOIN gp_ledger g USING(character_id,version)
             WHERE r.character_id={cid} AND r.kind='game' ORDER BY r.version""")
        by_id={r['id']:r for r in records}
        assert len(by_id)==len(records) and all(uid not in by_id for uid in self.rejected)
        for ack,delta in self.accepted:
            assert by_id[ack['request_id']]==dict(id=ack['request_id'],v=ack['version'],result=ack['result'],delta=delta)
        save(self.out/'receipts.json',records)
        return dict(saved=saved,version=end['world']['game']['version'],funds=funds(end),
                    checked=len(self.accepted),denied=len(self.rejected))

    def rejected_order(self,p,cmd,original,code):
        assert cmd['asset_version']==original['world']['game']['version']
        message='报价已过期' if code=='STALE_QUOTE' else '金币不足'
        p.locator('#economy-status').filter(has_text=message).wait_for()
        current=snap(p)
        assert projected(original)==projected(current) and funds(original)==funds(current)
        self.rejected.append(cmd['request_id'])
        self.r.ui.shot(p,code+'-'+str(len(self.rejected)))
        self.note('denied',action=cmd['action'],code=code,request=cmd['request_id'],
                  version=cmd['asset_version'],wallet=funds(current))

    def delay(self,p,button,action,offer):
        original=snap(p)
        expiry=offer['expires']
        remaining=expiry-ms()
        assert 6000<remaining<=121000
        self.note('waiting',action=action,remaining_ms=remaining)
        p.wait_for_timeout(remaining-4500)
        route,cmd=hold(p,button,action,GAME)
        sent=ms()
        p.wait_for_timeout(max(0,expiry-sent+800))
        released=ms()
        with p.expect_response(GAME) as reply:
            route.continue_()
        response(reply.value,cmd,'STALE_QUOTE')
        timing=elapsed(expiry,sent,released,cmd,offer)
        self.rejected_order(p,cmd,original,'STALE_QUOTE')
        self.note('delayed',action=action,**timing)
        return timing

    def draft(self,p,zone,n):
        p.locator('#shop-open').click()
        p.locator('#buy-clear').click()
        data=p.locator('#shop-buy input').evaluate_all('rows=>rows.map(({dataset:d})=>[d.slot,d.kind,d.price])')
        offer=game(p)['economy']['shop']
        self.note('shelf',zone=zone,npc=offer['npc'],rows=shelf(zone,offer,data))
        p.locator('#shop-buy input[data-slot="0"]').fill(str(n))
        assert p.locator('#buy-total').inner_text().startswith(str(20*n)+' GP')
        return offer

    def purchase(self,p,zone,n,deny=False):
        offer=self.draft(p,zone,n)
        old=snap(p)
        if deny:
            assert funds(old)[0]<20*n
            with p.expect_response(GAME) as event:
                p.locator('#buy-submit').click()
            cmd=event.value.request.post_data_json
            assert cmd['action']=='buy' and cmd['npc']==offer['npc'] and cmd['price']==str(n*20)
            response(event.value,cmd,'INSUFFICIENT_GOLD')
            self.rejected_order(p,cmd,old,'INSUFFICIENT_GOLD')
            return
        lines,total,bound,wallet=buy(funds(old),{0:n})
        expected=items(old)
        expected[8344,bound]+=n
        ack=command(self,p,'buy-submit','buy',npc=offer['npc'],price=str(total),lines=lines)
        now=snap(p)
        assert funds(now)==wallet and items(now)==expected
        self.accepted.append((ack,-total))

    def fresh(self,site):
        p=self.enter('A',0)
        start=snap(p)
        assert funds(start)==(0,0,0,0) and start['world']['game']['points']==0
        requests=self.r.ui.paths['/api/game']
        for key in ('str','dex','aim','luck'):
            node=p.locator('#stat-'+key)
            assert node.is_visible() and node.is_disabled()
            node.scroll_into_view_if_needed()
            box=node.bounding_box()
            p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
        p.wait_for_timeout(400)
        assert requests==self.r.ui.paths['/api/game'] and projected(snap(p))==projected(start)
        self.note('zero-points',disabled=4,submitted=0)
        self.r.ui.shot(p,'no-points')
        m=self.r.market
        m.panel(p)
        self.purchase(p,'057',1,True)
        m.panel(p,False)
        self.r.battle.command(p,'grant-gold')
        m.panel(p)
        self.purchase(p,'057',1)
        m.panel(p,False)
        self.station(p,'111')
        d.move(p,'111',133,114)
        assert funds(snap(p))==(940,940,0,0)
        m.panel(p)
        self.purchase(p,'111',48,True)
        q=self.draft(p,'111',47)
        remaining=int(re.search(r'剩余 (\d+) 秒',p.locator('#shop-quote').inner_text())[1])
        assert abs(q['expires']-ms()-remaining*1000)<3000
        timing=self.delay(p,'#buy-submit','buy',q)
        p.locator('#shop-quote').filter(has_text='报价过期').wait_for()
        self.purchase(p,'111',47)
        assert funds(snap(p))==(0,0,0,0)
        self.purchase(p,'111',1,True)
        m.panel(p,False)
        self.station(p,'057')
        d.move(p,'057',91,110)
        assert items(snap(p))[8344,True]==48
        return dict(mode='fresh',delayed=timing,**self.audit(site,p))

    def review(self,p):
        with p.expect_response(BASE+'/api/workshop') as e:
            p.locator('#work-refresh').click()
        assert e.value.status==200
        q=e.value.json()
        p.locator('#work-mode').select_option('craft')
        p.locator('#work-choice').select_option('201')
        quality(q,p.locator('#work-choice option').evaluate_all('a=>a.map(x=>[x.value,x.textContent])'))
        offer=q['craft']['201']
        assert q['near'] and not offer['code'] and offer['fee']==102 and offer['needs']==[[5407,2],[376,1]]
        p.locator('#work-review').click()
        p.locator('#work-confirm').wait_for()
        self.note('preview',quality_count=5,choices=len(q['craft']),fee=offer['fee'],expires=q['expires'])
        return q

    def rare(self,p):
        folder=self.out/'rare'
        folder.mkdir()
        t=time.monotonic()
        g=self.r.Game(p,SimpleNamespace(phase=None,start=t,active=0),folder)
        g.level=70
        m=self.r.market
        try:
            for _ in range(80):
                assert not (self.out/'STOP').exists() and not self.r.ui.errors and time.monotonic()-t<900
                if m.count(p,5917):
                    break
                g.hunt('023',35,171,197)
            found=m.count(p,5917)
            self.note('rare-hunt',kills=g.kills,found=found)
            g.go('057',91,110)
        finally:
            g.events.close()
            g.levels.close()
        if not found:
            return None
        m.panel(p)
        p.locator('#shop-open').click()
        before=snap(p)
        glove=next(v for v in before['world']['game']['bag'] if v['kind']==5917)
        assert not glove.get('bound')
        uid=glove['id']
        field=p.locator(f'#shop-sell input[data-id="{uid}"]')
        assert field.get_attribute('data-price')=='55'
        field.fill('1')
        p.locator('#sell-submit').click()
        p.locator('#sale-details').filter(has_text='银铃手套').wait_for()
        self.r.ui.shot(p,'rare-review')
        p.locator('#sell-cancel').click()
        assert projected(before)==projected(snap(p))
        p.locator('#sell-submit').click()
        ack=command(self,p,'sell-confirm','sell',confirm=True,price='55',
                    lines=[dict(id=uid,slot=glove['slot'],price='55',qty=1)])
        self.accepted.append((ack,55))
        after=snap(p)
        assert funds(after)==(funds(before)[0]+55,*funds(before)[1:])
        assert after['world']['game']['bag']==[v for v in before['world']['game']['bag'] if v['id']!=uid]
        self.note('rare-sale',kills=g.kills,price=55,receipt=ack)
        return g.kills

    def high(self,site,row):
        p=self.open_slot(row)
        farm(self,p)
        m=self.r.market
        m.panel(p)
        p.locator('#shop-open').click()
        p.locator('#workshop summary').click()
        old=snap(p)
        q=self.review(p)
        n=self.r.ui.paths['/api/game']
        p.locator('#work-note').filter(has_text='库存或报价已变化').wait_for(timeout=130000)
        assert ms()>=q['expires'] and p.locator('#work-confirm').is_hidden()
        assert p.locator('#work-review').is_disabled() and not p.locator('#work-preview').text_content()
        assert self.r.ui.paths['/api/game']==n and projected(snap(p))==projected(old)
        self.r.ui.shot(p,'expired-review')
        self.note('expired-review',late_ms=ms()-q['expires'],submissions=0)
        timing=self.delay(p,'#work-confirm','craft',self.review(p))
        p.locator('#workshop summary').click()
        with p.expect_response(GAME) as confirmed:
            item=make(self,p)
        ack=confirmed.value.json()
        assert confirmed.value.status==200 and ack['version']==q['version']+1
        self.accepted.append((ack,-102))
        self.note('fresh-craft',item=item,receipt=ack)
        m.panel(p,False)
        rare=self.rare(p)
        return dict(mode='high',delayed=timing,rare_kills=rare,**self.audit(site,p,row))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',type=group_name)
    args=parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    site=Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    high=args.group.startswith('high')
    if high:
        row=high_accounts(site,args.group)[1]
        players={'B':(row['account'],row['password'])}
    else:
        players=site.players(args.group)
        assert set(players)=={'A'}
        account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='limits-'+args.group+'-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    ui.NAMES[0]='寒露'+hashlib.sha256(args.group.encode()).hexdigest()[:6]
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Limits(browser,route,out,Network(out))
        w.accepted,w.rejected=[],[]
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 prepared=high,seat='B0' if high else 'A0',net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.high(site,row) if high else w.fresh(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            if high and not result['rare_kills']:
                raise SystemExit('No 5917 observed, keep as partial')
            print('verified limits',flush=True)
        finally:
            w.log.close()
            w.net.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None

"""Dedicated high slots. Stale quotes, lost replies and independent relogins."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import traceback

from ..fixture import high_accounts
from ..lab import BASE, ROOT, Installation
from ..progression.main import Network
from ..storage.main import verify_save
from ..workshop.main import OUTPUT, Workshop, projected, save, digest
from ..competition.main import hold, response
from ..petchecks.main import GAME, snap, idle
from .checks import SEATS, group, offer, outcome


def preview(p,x,y,n):
    p.locator('#pet-main').select_option(x)
    p.locator('#pet-sub').select_option(y)
    before=snap(p)
    row=offer(before['world']['game'],x,y,n)
    text=p.locator('#pet-preview').inner_text()
    assert f'连续失败 {n} 次' in text and f"成功率 {row['chance']}%" in text
    assert '100 GP' in text and '产物绑定' in text and ('本次必成' in text)==(n==2)
    assert ('继承此前绑定' in text)==bool(n)
    assert p.locator('#pet-mix').is_enabled()
    return before,row


def outdated(w,p,x,y,seat):
    ui=w.r.ui
    sibling=p.context.new_page()
    sibling.on('pageerror',lambda exc:ui.errors.append(type(exc).__name__))
    sibling.on('websocket',lambda _:ui.errors.append('websocket'))
    w.net.listen(sibling,seat+'-sibling')
    sibling.goto(ui.URL)
    ui.phase(sibling,'online')
    before,_=preview(p,x,y,0)
    old=before['world']['game']['version']
    assert projected(snap(sibling))==projected(before)
    sent=[]
    def record(request):
        if request.url==GAME:
            sent.append(request.post_data_json['request_id'])
    p.on('request',record)
    # Local review invalidation. A second page toggles automatic loot in 057.
    p.locator('#pet-mix').click()
    p.locator('#pet-review').wait_for()
    w.r.battle.command(sibling,'game-auto')
    p.locator(f'#battle-panel[data-version="{old+1}"]').wait_for()
    p.locator('#pet-review').wait_for(state='hidden')
    assert not sent
    current,_=preview(p,x,y,0)
    assert current['world']['game']['auto']!=before['world']['game']['auto']
    # A second stale attempt is already in flight. Restore the original setting.
    p.locator('#pet-mix').click()
    route,body=hold(p,'#pet-confirm','pet_mix',GAME)
    assert body['asset_version']==old+1 and body['target']==x and body['other']==y
    assert body['confirm'] and body['amount']==80 and body['price']=='100'
    w.r.battle.command(sibling,'game-auto')
    updated=snap(sibling)
    assert updated['epoch']==before['epoch']
    with p.expect_response(GAME) as reply:
        route.continue_()
    response(reply.value,body,'STALE_ASSETS')
    p.locator(f'#battle-panel[data-version="{old+2}"]').wait_for()
    p.locator('#pet-status').filter(has_text='资产已变更').wait_for()
    p.locator('#pet-mix:enabled').wait_for()
    after=snap(p)
    p.remove_listener('request',record)
    assert sent==[body['request_id']] and projected(after)==projected(updated)
    assert after['world']['game']['auto']==before['world']['game']['auto']
    expected=projected(before)
    expected['assets']['version']=old+2
    assert projected(after)==expected
    assert not any(row['request_id']==sent[0] for row in after['receipts'])
    ui.shot(p,'stale-'+seat)
    sibling.close()
    w.note('stale',seat=seat,local_review_closed=True,request_id=sent[0],
           code='STALE_ASSETS',committed=False,initial=old,final=old+2)
    return sent[0]


class Session(Workshop):
    def enter_slot(self,row,seat,expected=None):
        from server.acceptance.s8b import levels
        r=self.r
        key,slot=seat[0],int(seat[1])
        p=self.pages[key]=r.ui.open_page(self.browser)
        self.net.listen(p,seat)
        chars=r.ui.login(p,key)
        assert len(chars)==2 and {v['id'] for v in chars}==set(row['ids'])
        hero,=[v for v in chars if v['slot']==slot]
        spec=levels.PLAN[slot]['ABC'.index(key)]
        assert hero['id']==row['ids'][slot] and (hero['level'],hero['type'])==spec[:2]
        r.world.enter(p,hero['name'],hero['id'],'057' if expected else spec[2])
        start=snap(p)
        assert start['world']['player']['id']==hero['id']
        if expected:
            assert projected(start)==projected(expected) and start['epoch']>expected['epoch']
        else:
            g=start['world']['game']
            assert g['version']==1 and r.market.gold(p)==g['economy']['bound_gold']==25000
            assert sorted(v['kind'] for v in g['bag'])==sorted([spec[5],spec[6],4338,4339])
            team=sorted(g['pets']['list'],key=lambda v:v['slot'])
            assert [(v['slot'],v['kind']) for v in team]==[(0,2),(1,85),(2,2)]
            assert all(v['bound'] and v['place']=='team' and v['hp']==v['max_hp']>0
                       and v['mp']==v['max_mp']>0 for v in team)
            r.market.panel(p)
            r.battle.command(p,'grant-supplies')
            r.market.panel(p,False)
            r.pets.home(p)
        self.note('login',seat=seat,cid=hero['id'],epoch=start['epoch'])
        return p

    def exercise(self,site,row,seat):
        p=self.enter_slot(row,seat)
        start=snap(p)
        team=sorted(start['world']['game']['pets']['list'],key=lambda v:v['slot'])
        x,y=team[0]['id'],team[1]['id']
        for slot,uid in enumerate((x,y)):
            self.r.pets.pet(p,uid,'pocket',slot)
        stale_id=outdated(self,p,x,y,seat)
        history=[]
        for n in range(3):
            before,q=preview(p,x,y,n)
            sent=[]
            def track(request):
                if request.url==GAME:
                    sent.append(request.post_data_json)
            p.on('request',track)
            p.locator('#pet-mix').click()
            p.locator('#pet-review').wait_for()
            tag=f'{seat}-{n}'
            self.r.ui.shot(p,'review-'+tag)
            ack=self.confirm(p,'pet-confirm','pet_mix',True)
            after=snap(p)
            p.remove_listener('request',track)
            cmd,=sent
            assert cmd['target']==x and cmd['other']==y and cmd['price']=='100' and cmd['confirm']
            assert cmd['amount']==q['chance'] and cmd['asset_version']==ack['version']-1
            assert cmd['request_id']==ack['request_id']!=stale_id
            child=outcome(before,after,ack,x,y,n)
            self.note('mix-recovery',seat=seat,attempt=n+1,offer=q,ack=ack,child=child)
            if not child:
                preview(p,x,y,n+1)
            audit=verify_save(site,after)
            self.logout(p)
            p=self.enter_slot(row,seat,after)
            reopened=snap(p)
            assert verify_save(site,reopened)==audit
            if not child:
                preview(p,x,y,n+1)
            else:
                assert any(v['kind']==53 for v in reopened['world']['game']['pets']['dex']['pets'])
            self.r.ui.shot(p,'relogin-'+tag)
            record=dict(attempt=n+1,offer=q,ack=ack,child=child,audit=audit,
                        epochs=[before['epoch'],reopened['epoch']],gold=after['world']['player']['gold'])
            save(self.out/(tag+'.json'),record)
            history.append(record)
            if child:
                self.logout(p)
                return dict(seat=seat,stale=stale_id,attempts=history,failures=n,guaranteed=n==2)
        raise AssertionError('missing guaranteed success')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=('rc6high','rc7high',))
    parser.add_argument('group',type=group)
    parser.add_argument('--seat',choices=SEATS,default='A0')
    parser.add_argument('--all',action='store_true',help='Try unused seats until the first failed roll and its follow-up success')
    args=parser.parse_args()
    site=Installation(args.installation)
    rows=high_accounts(site,args.group)
    idle(site)
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='craftcheck-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',{k:(row['account'],row['password']) for k,row in zip('ABC',rows,strict=True)}
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Session(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=True,seat=args.seat,until_failure=args.all,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            samples=[]
            for seat in SEATS[SEATS.index(args.seat):]:
                attempt=w.exercise(site,rows['ABC'.index(seat[0])],seat)
                samples.append(attempt)
                if not args.all or attempt['failures']:
                    break
            assert w.drops==sum(len(v['attempts']) for v in samples)
            result=dict(samples=samples,lost=w.drops,observed_failure=bool(samples[-1]['failures']),
                        observed_guarantee=samples[-1]['guaranteed'])
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==len(samples)+w.drops
            site.check()
            idle(site)
            save(out/'result.json',result)
            print('verified craftcheck', 'observed failure' if result['observed_failure'] else 'no failure observed',flush=True)
        except Exception:
            for k,p in w.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p,'failure-'+k)
            raise
        finally:
            w.log.close()
            w.net.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None

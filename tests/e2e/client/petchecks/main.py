"""11A3 high8 B0. Real controls, one deliberately delayed browser POST, read-only audits."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback
from types import SimpleNamespace

from ..fixture import high_accounts
from ..lab import BASE, ROOT, Installation
from ..progression.main import Network
from ..storage.main import verify_save
from ..workshop.main import OUTPUT, Workshop, projected, save, digest
from .checks import roster, transfer, vitals, materials, moved

GAME=BASE+'/api/game'


def snap(p):
    from tests.e2e.progression.levels import snapshot
    return snapshot(p)


def game(p):
    return snap(p)['world']['game']


def select(p,uid,slot):
    p.locator('#pet-list').select_option(uid)
    p.locator('#pet-slot').fill(str(slot+1))


def command(w,p,control,action,**expected):
    with p.expect_response(GAME) as reply:
        ack=w.r.battle.command(p,control)
    body=reply.value.request.post_data_json
    assert body['action']==action and ack['request_id']==body['request_id']
    assert all(body[k]==v for k,v in expected.items())
    assert ack['version']==body['asset_version']+1
    w.note(action,receipt=ack,**expected)
    return ack


def pet_move(w,p,uid,place,slot,swap=None):
    old=game(p)
    select(p,uid,slot)
    if swap:
        assert '目标已占，操作将交换' in p.locator('#pet-transfer').inner_text()
        w.r.ui.shot(p,'swap')
    ack=command(w,p,'pet-'+place,'pet_'+place,target=uid,slot=slot,asset_version=old['version'])
    new=game(p)
    assert new['version']==ack['version']
    assert transfer(old['pets']['list'],new['pets']['list'],uid,place,slot)==swap
    select(p,uid,slot)
    assert p.locator('#pet-'+place).is_disabled()


def stale(w,p,a,b):
    from ..competition.main import hold, response
    ui=w.r.ui
    sibling=p.context.new_page()
    sibling.on('pageerror',lambda exc:ui.errors.append(type(exc).__name__))
    sibling.on('websocket',lambda _:ui.errors.append('websocket'))
    w.net.listen(sibling,'sibling')
    sibling.goto(ui.URL)
    ui.phase(sibling,'online')
    start=snap(p)
    old=start['world']['game']['version']
    sent=[]
    moves=[]
    def record(req):
        if req.url==BASE+'/api/move':
            moves.append(req.post_data_json['action'])
        if req.url==GAME:
            sent.append(req.post_data_json['request_id'])
    p.on('request',record)
    select(p,a,1)
    p.locator('#pet-move').click()
    assert p.locator('#pet-move').get_attribute('aria-pressed')=='true'
    assert p.locator('#world').get_attribute('data-pet-move')==a
    select(p,b,1)
    assert not p.locator('#world[data-pet-move]').count() and not moves
    assert p.locator('#pet-move').get_attribute('aria-pressed')=='false' and not sent
    select(p,a,1)
    route,body=hold(p,'#pet-pocket','pet_pocket',GAME)
    assert body['asset_version']==old and body['target']==a and body['slot']==1
    pet_move(w,sibling,b,'pocket',0)
    current=snap(sibling)
    assert current['epoch']==start['epoch']
    with p.expect_response(GAME) as reply:
        route.continue_()
    response(reply.value,body,'STALE_ASSETS')
    p.locator(f'#battle-panel[data-version="{old+1}"]').wait_for()
    p.locator('#pet-pocket:enabled').wait_for()
    p.locator('#pet-status').filter(has_text='资产已变更').wait_for()
    w.r.ui.shot(p,'stale')
    after=snap(p)
    p.remove_listener('request',record)
    assert not moves and sent==[body['request_id']] and projected(current)==projected(after)
    assert not any(r['request_id']==body['request_id'] for r in after['receipts'])
    sibling.close()
    w.note('STALE_ASSETS',epoch=after['epoch'],old=old,version=old+1,issued=sent,
           target=a,other=b,local_move_cancelled=True)


def inspect(w,p,label):
    g=game(p)
    pets=g['pets']
    readings={}
    for uid,v in roster(pets['list']).items():
        if v['kind']!=2 or not v.get('bound'):
            continue
        card=p.locator(f'#battle-hud .party-card[data-id="{uid}"]')
        if v['place']=='team':
            card.click()
            assert p.locator('#pet-list').input_value()==uid
            lines=[card.locator(k).text_content() for k in ('strong','.hp','.mp','.xp')]
        else:
            assert not card.count()
            p.locator('#pet-list').select_option(uid)
            lines=None
        detail=p.locator('#pet-vitals').text_content()
        vitals(v,detail,lines)
        readings[uid]=dict(values=v,detail=detail,card=lines)
    assert len(readings)==2
    d=pets['dex']
    p.locator('#compendium summary').click()
    title=p.locator('#dex-progress').text_content()
    assert title==f'图鉴 · 宠物 {len(d["pets"])}/{d["total"]} · 配方 {len(d["recipes"])}/{d["recipes_total"]}'
    p.locator('#dex-view').select_option('pets')
    search=p.locator('#dex-filter')
    search.fill('黑球球')
    row=p.locator('#dex-records li[data-key="2"]')
    row.wait_for()
    text=row.text_content()
    assert '黑球球' in text and '核心 80‰，第 15 次保底' in text
    assert len([v for v in d['pets'] if v['kind']==2])==1
    w.r.ui.shot(p,'dex-'+label)
    search.fill('999999999')
    assert not p.locator('#dex-records [data-key]').count()
    assert '暂无符合' in p.locator('#dex-records').inner_text()
    p.locator('#dex-view').select_option('recipes')
    search.fill('2+85')
    recipe=p.locator('#dex-records li[data-key="2+85"]').text_content()
    assert '主 黑球球' in recipe and ' + 副 ' in recipe and ' → ' in recipe
    p.locator('#dex-volumes').select_option('0')
    assert p.locator('#dex-read').is_disabled()
    p.locator('#compendium summary').click()
    w.note('readings',stage=label,twins=readings,title=title,entry=text,recipe=recipe)
    return readings


def stacks(w,p):
    m=w.r.market
    m.panel(p)
    before=game(p)
    uid=m.choose(p,8344)
    m.fill(p,'item-amount',3)
    mid=m.choose(p,8345)
    assert p.locator('#item-amount').input_value()=='1'
    m.choose(p,8344)
    m.fill(p,'item-slot',80)
    for bad in ('','0','10'):
        p.locator('#item-amount').fill(bad)
        assert p.locator('#item-split').is_disabled()
    assert game(p)['version']==before['version']
    m.fill(p,'item-amount',3)
    command(w,p,'item-split','split',target=uid,slot=79,amount=3)
    def bag():
        rows=game(p)['bag']
        data={v['id']:v for v in rows}
        assert len(rows)==len(data)==len({v['slot'] for v in rows})
        return data
    split=bag()
    keep=split[uid]
    new,=[v for v in split.values() if v['slot']==79]
    assert keep['kind']==8344 and keep['qty']==7 and keep['bound']
    assert new==dict(keep,id=new['id'],qty=3,slot=79)
    w.r.ui.shot(p,'split')
    def pick():
        p.locator(f'#game-bag [data-id="{new["id"]}"] button').click()
    pick()
    dst=split[mid]['slot']
    m.fill(p,'item-slot',dst+1)
    command(w,p,'item-move','move',target=new['id'],slot=dst)
    split[mid]=dict(split[mid],slot=79)
    split[new['id']]=dict(new,slot=dst)
    assert bag()==split
    pick()
    m.fill(p,'item-slot',keep['slot']+1)
    m.fill(p,'item-amount',3)
    command(w,p,'item-merge','merge',target=new['id'],slot=keep['slot'],amount=3)
    del split[new['id']]
    split[uid]=dict(keep,qty=10)
    assert bag()==split
    command(w,p,'item-sort','sort')
    after=bag()
    assert sorted(v['slot'] for v in after.values())==list(range(len(after)))
    assert {k:dict(v,slot=split[k]['slot']) for k,v in after.items()}==split
    m.panel(p,False)


def farm(w,p):
    r=w.r
    if p.locator('#game-auto').get_attribute('aria-pressed')=='false':
        r.battle.command(p,'game-auto')
    clock=SimpleNamespace(start=time.monotonic(),active=0,phase=None)
    g=r.Game(p,clock,w.out)
    g.level=70
    def collect(kind,qty,*args):
        for n in range(80):
            assert not (w.out/'STOP').exists() and not r.ui.errors and time.monotonic()-clock.start<900
            if r.market.count(p,kind)>=qty:
                w.note('collected',kind=kind,count=r.market.count(p,kind),attempts=n)
                return
            g.hunt(*args)
        raise AssertionError('material cap')
    try:
        collect(376,1,'003',40,187,5)
        g.go('057',91,110)
        for dest in ('130','001'):
            w.station(p,dest)
        collect(5407,3,'001',59,178,21,232,177)
        for dest in ('130','057'):
            w.station(p,dest)
        r.move(p,91,110)
    finally:
        g.events.close()
        g.levels.close()


def change(w,p,item,control,action,src,dst):
    start=game(p)
    command(w,p,control,action,target=item['id'])
    end=game(p)
    result=moved(start,end,item,src,dst)
    before,after=(g['economy']['effective'] for g in (start,end))
    sign=int(dst=='gear')-int(src=='gear')
    assert [after[k]-before[k] for k in ('str','dex','aim','luck')]==[
        sign*(7+item.get('upgrade',0)),sign,0,0]
    w.note('item-moved',origin=src,destination=dst,item=result,effective=after)
    return result


def make(w,p,item=None):
    m=w.r.market
    p.locator('#shop-open').click()
    p.locator('#workshop summary').click()
    with p.expect_response(BASE+'/api/workshop') as reply:
        p.locator('#work-refresh').click()
    quote=reply.value.json()
    assert reply.value.status==200 and quote['near']
    mode,key=('enhance',item['id']) if item else ('craft','201')
    p.locator('#work-mode').select_option(mode)
    p.locator('#work-choice').select_option(key)
    offer=quote[mode][key]
    step=int(bool(item))
    materials(offer,step)
    assert f'{offer["fee"]} GP' in p.locator('#work-preview').inner_text()
    gp=m.gold(p)
    costs={k:m.count(p,k)-n for k,n in offer['needs']}
    p.locator('#work-review').click()
    p.locator('#work-cancel').click()
    assert game(p)['version']==quote['version']
    p.locator('#work-review').click()
    w.r.ui.shot(p,mode)
    command(w,p,'work-confirm',mode,asset_version=quote['version'])
    assert gp-m.gold(p)==offer['fee'] and all(m.count(p,k)==n for k,n in costs.items())
    p.locator('#workshop summary').click()
    result,=[v for v in game(p)['bag'] if v['kind']==201]
    assert result.get('bound',False)==offer['bound'] and result.get('upgrade',0)==step
    assert m.choose(p,201)==result['id']
    assert '狩猎拳套' in p.locator('#item-name').text_content()
    assert 'Lv.12' in p.locator('#item-description').text_content()
    if item:
        assert result['id']==item['id']
    w.note('production',offer=offer,item=result,gp=m.gold(p))
    return result


def vault(w,p,item):
    row=w.r.market.items(p,201,'vault-list')
    row.wait_for()
    assert row.get_attribute('data-id')==item['id'] and row.get_attribute('data-upgrade')=='1'
    assert not w.r.market.count(p,201)
    assert game(p)['economy']['vault']==[item]


class Session(Workshop):
    def open_slot(self,row,expected=None):
        r=self.r
        p=self.pages['B']=r.ui.open_page(self.browser)
        self.net.listen(p,'B')
        chars=r.ui.login(p,'B')
        assert len(chars)==2 and {v['id'] for v in chars}==set(row['ids'])
        hero,=[v for v in chars if v['slot']==0]
        assert hero['id']==row['ids'][0] and (hero['level'],hero['type'])==(70,1)
        r.world.enter(p,hero['name'],hero['id'],'057' if expected else '087')
        start=snap(p)
        assert start['world']['player']['id']==hero['id']
        if expected:
            assert projected(start)==projected(expected) and start['epoch']>expected['epoch']
        else:
            g=start['world']['game']
            assert g['version']==1 and r.market.gold(p)==g['economy']['bound_gold']==25000
            assert sorted(v['kind'] for v in g['bag'])==[266,4338,4339,8413]
            team=sorted(g['pets']['list'],key=lambda v:v['slot'])
            assert [(v['slot'],v['kind']) for v in team]==[(0,2),(1,85),(2,2)]
            assert all(v['bound'] and v['place']=='team' and v['hp']==v['max_hp']>0
                       and v['mp']==v['max_mp']>0 for v in team)
            select(p,team[0]['id'],0)
            assert p.locator('#pet-vault').is_disabled()
            r.market.panel(p)
            r.battle.command(p,'grant-supplies')
            r.market.panel(p,False)
            r.pets.home(p)
        self.note('login',cid=hero['id'],epoch=start['epoch'])
        return p

    def relog(self,p,site,row,tag):
        self.r.market.panel(p,False)
        before=self.r.world.reset(p)
        values=inspect(self,p,'before-'+tag)
        audit=verify_save(site,before)
        self.logout(p)
        p=self.open_slot(row,before)
        after=snap(p)
        assert verify_save(site,after)==audit
        assert inspect(self,p,'after-'+tag)==values
        save(self.out/(tag+'.json'),dict(old=before['epoch'],new=after['epoch'],
             assets=projected(after),audit=audit))
        return p

    def exercise(self,site,row):
        p=self.open_slot(row)
        self.book(p,0,'2+85')
        twins=inspect(self,p,'initial')
        a,b=sorted(twins,key=lambda uid:twins[uid]['values']['slot'])
        stale(self,p,a,b)
        pet_move(self,p,a,'pocket',1)
        pet_move(self,p,a,'pocket',0,b)
        pet_move(self,p,a,'team',0)
        pet_move(self,p,b,'team',2)
        assert inspect(self,p,'reunited')==twins
        stacks(self,p)
        farm(self,p)
        pet_move(self,p,b,'vault',3)
        m=self.r.market
        m.panel(p)
        item=make(self,p)
        item=change(self,p,item,'item-equip','equip','bag','gear')
        item=change(self,p,item,'unequip-weapon','unequip','gear','bag')
        item=make(self,p,item)
        p.locator('#storage-open').click()
        assert m.choose(p,201)==item['id']
        item=change(self,p,item,'item-deposit','deposit','bag','vault')
        vault(self,p,item)
        self.r.ui.shot(p,'stored')
        p=self.relog(p,site,row,'stored')
        m.panel(p)
        p.locator('#storage-open').click()
        vault(self,p,item)
        assert m.choose(p,201,0,'vault-list')==item['id']
        item=change(self,p,item,'item-withdraw','withdraw','vault','bag')
        assert m.choose(p,201)==item['id']
        item=change(self,p,item,'item-equip','equip','bag','gear')
        m.panel(p,False)
        pet_move(self,p,b,'pocket',5)
        pet_move(self,p,b,'team',2)
        p=self.relog(p,site,row,'equipped')
        assert game(p)['economy']['gear']['weapon']==item
        self.logout(p)
        return dict(twins=[a,b],weapon=item,stale='STALE_ASSETS',logins=3,net_time_credit=0)


def idle(site):
    assert site.query('SELECT count(*) FROM login_leases WHERE expires_at>now()')==[0]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=('rc6high','rc7high',))
    parser.add_argument('group',choices=('high8',))
    args=parser.parse_args()
    site=Installation(args.installation)
    row=high_accounts(site,args.group)[1]
    idle(site)
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='petchecks-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',{'B':(row['account'],row['password'])}
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Session(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=True,seat='B0',net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.exercise(site,row)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==3
            site.check()
            idle(site)
            save(out/'result.json',result)
            print('PASS petchecks',flush=True)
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

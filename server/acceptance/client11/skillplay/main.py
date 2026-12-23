"""Skillplay: normal Chrome controls, passive event observations and read-only reconciliation."""
import argparse
import json
from pathlib import Path
import tempfile
import traceback

from server.acceptance.client11.bands.team import ledger
from server.acceptance.client11 import lab, fixture
from server.acceptance.client11.controls.main import seat
from server.acceptance.client11.desktop import run as d
from server.acceptance.client11.drain import assert_idle
from server.acceptance.client11.party import main as flow
from server.acceptance.s1 import browser as ui
from .model import ASSIGN, ULTIMATE, catalog, references, validate_menu, debit, classify


def version(p):
    return int(p.locator('#battle-panel').get_attribute('data-version'))


def mana(p):
    return dict(hero=d.meter(p,'#battle-hud .party-card:first-child .mp'),
                **{v['id']:int(v['mp']) for v in d.pet_rows(p) if v['place']=='team'})


def balance(p):
    return [d.meter(p,'#game-gold'),int(p.locator('#skill-panel').get_attribute('data-points'))]


def select(p,key):
    p.locator('#skill-list').select_option(key)
    return p.locator('#skill-list option:checked').evaluate('o=>({...o.dataset})')


def button(p,key):
    return p.locator('#quick-'+key)


def login(browser,account,ids,slot,lv,t):
    p=ui.open_page(browser)
    heroes=ui.login(p,account)
    assert {h['id'] for h in heroes}==set(ids)
    h,=[r for r in heroes if r['slot']==slot]
    assert h['id']==ids[slot] and h['level']==lv and h['type']==t
    p.locator('#character-selection label').filter(has_text=h['name']).click()
    ui.click(p,'进入游戏')
    ui.phase(p,'online')
    d.arrive(p,h['map'])
    p.locator('#social-toggle').wait_for()
    return p,flow.refresh(p)


def close(p):
    ui.logout(p)
    p.context.close()


def submit(p,control,action,allowed=()):
    with p.expect_response(lab.BASE+'/api/game') as reply:
        p.locator('#'+control).click()
    res=reply.value
    body=res.request.post_data_json
    ans=res.json()
    assert body['action']==action and not body.get('mode')
    flow.log('submit',cmd={k:body[k] for k in ('request_id','action','key','epoch','entry_generation',
             'asset_version','target','other') if k in body},status=res.status,
             result=ans.get('result'),code=ans.get('code'),version=ans.get('version'))
    if res.status!=200:
        assert res.status==409 and ans['code'] in allowed and not ans.get('committed'),ans.get('code')
        return body,ans
    assert ans['request_id']==body['request_id']
    p.wait_for_function("v=>+document.querySelector('#battle-panel').dataset.version>=v",arg=ans['version'])
    return body,ans


def train(p,r,rank,negative=False):
    key=r['key']
    opt=select(p,key)
    assert int(opt['level'])==rank-1 and int(opt['cost'])==r['fees'][rank-1]
    detail=p.locator('#skill-detail').inner_text()
    assert 'Lv.'+str(r['levels'][rank-1]) in detail and str(r['mp'])+' MP' in detail
    gold,sp=balance(p)
    prior=version(p)
    req,ans=submit(p,'skill-learn','learn',('LEVEL_LOW',) if negative else ())
    assert req['key']==key
    actual=select(p,key)
    if negative:
        assert ans['code']=='LEVEL_LOW' and balance(p)==[gold,sp] and version(p)==prior
        assert actual['level']==opt['level']
    else:
        assert int(actual['level'])==rank and balance(p)==[gold-int(opt['cost']),sp-1]
        assert version(p)==prior+1 and r['name'] in ans['result']
        if rank==3:
            assert p.locator('#skill-learn').is_disabled()
    flow.log('training',key=key,rank=rank,negative=negative,before=[gold,sp],after=balance(p),detail=detail)


def pocket(p):
    ordered=sorted((int(x['slot']),x['id']) for x in d.pet_rows(p) if x['place']=='team')
    (_,a),(_,b),(_,c)=ordered
    for uid in (a,b,c):
        p.locator('#pet-list').select_option(uid)
        flow.log('pet-info',uid=uid,detail=p.locator('#pet-vitals').inner_text())
    def check(expect):
        actual={x['id']:(x['place'],int(x['slot'])) for x in d.pet_rows(p)}
        assert actual==dict(zip((a,b,c),expect))
        flow.log('slots',actual=actual,version=version(p))
    seat(p,a,'pocket',0)
    assert p.locator('#pet-pocket').is_disabled()
    seat(p,b,'pocket',1)
    seat(p,a,'pocket',2)
    check([('pocket',2),('pocket',1),('team',2)])
    seat(p,b,'pocket',2)
    check([('pocket',1),('pocket',2),('team',2)])
    ui.shot(p,'pocket-swap')
    seat(p,a,'team',0)
    seat(p,b,'team',1)
    check([('team',0),('team',1),('team',2)])


def target(p,r):
    for _ in range(6):
        p.locator('#monster-list option').first.wait_for(state='attached',timeout=35000)
        p.locator('#battle-nearest').click()
        option=p.locator('#monster-list option:checked')
        target=option.get_attribute('value')
        x,y=map(int,p.locator('#world').get_attribute('data-cell').split(','))
        u,v=map(int,option.get_attribute('data-cell').split(','))
        if max(abs(x-u),abs(y-v))<=min(3,r['range']):
            return target
        d.press(p,'#battle-approach','move')
        p.wait_for_timeout(250)
        d.arrive(p,'003')
        p.wait_for_timeout(300)
    raise AssertionError('no nearby target')


def options(p):
    return p.locator('#monster-list option').evaluate_all('os=>os.map(o=>({...o.dataset,id:o.value}))')


class Watch:
    def __init__(self,p,cid):
        self.key=None
        self.frames=[]
        self.cid=cid
        self.cdp=p.context.new_cdp_session(p)
        self.cdp.send('Network.enable')
        self.cdp.on('Network.eventSourceMessageReceived',self.receive)

    def receive(self,event):
        if not self.key:
            return
        s=json.loads(event['data'])['state']
        if not s['ready']:
            return
        w=s['world']
        assert w['player']['id']==self.cid
        g=w['game']
        skill=g['skills']
        r=next(row for row in skill['rows'] if row['key']==self.key)
        self.frames.append(dict(event=s['last_event_id'],epoch=s['epoch'],entry=s['entry_generation'],
            version=g['version'],message=g['message'],casting=skill.get('casting'),ms=skill['cast_ms'],
            buff=skill['buff_seconds'],remaining=r['remaining_ms'],heroMP=w['player']['stats']['mp'],
            petMP={v['id']:v['mp'] for v in g['pets']['list'] if v['place']=='team'},
            targets=[{k:m.get(k) for k in ('id','hp','stunned','weakened','cell')}
                     for m in w['monsters'] or [] if m['id']==self.target]))

    def start(self,key,enemy):
        self.target=enemy
        self.frames=[]
        self.key=key


def no_target(p,r):
    key=r['key']
    select(p,key)
    if r['pet']:
        p.locator('#pet-list').select_option('')
    before=(ui.paths['/api/game'],mana(p),version(p))
    p.locator('#skill-cast').click()
    p.wait_for_timeout(180)
    assert before==(ui.paths['/api/game'],mana(p),version(p))
    flow.log('no-target',key=key,requests=0)


def cast(p,r,watch,slot,interrupt=False):
    key=r['key']
    opt=select(p,key)
    assert int(opt['level'])>=1
    p.locator('#skill-cast:enabled').wait_for(timeout=23000)
    pet=''
    if r['pet']:
        pet=next(x['id'] for x in d.pet_rows(p) if x['place']=='team' and int(x['slot'])==slot)
        p.locator('#pet-list').select_option(pet)
    for _ in range(6):
        enemy=target(p,r) if r['enemy'] else ''
        before=mana(p)
        seen=options(p)
        watch.start(key,enemy)
        req,reply=submit(p,'skill-cast','cast',('INVALID_TARGET','STALE_ASSETS'))
        assert req['key']==key and req.get('target','')==enemy and req.get('other','')==pet
        if not reply.get('code'):
            break
        watch.key=None
        assert mana(p)==before
        p.wait_for_timeout(450)
    else:
        raise AssertionError(('repeated target rejection',key))
    assert reply['result']==f"正在施放{r['name']}，消耗 {r['mp']} MP"
    if interrupt:
        _,stop=submit(p,'battle-stop','stop')
        assert '施法中断' in stop['result']
    else:
        # Change the user's highlighted row only. The accepted caster/target remain fixed.
        if pet:
            replacement=next(x['id'] for x in d.pet_rows(p) if x['place']=='team' and x['id']!=pet)
            p.locator('#pet-list').select_option(replacement)
        if enemy:
            other=next((m['id'] for m in seen if m['id']!=enemy),None)
            if other and p.locator(f'#monster-list option[value="{other}"]').count():
                p.locator('#monster-list').select_option(other,timeout=1500)
    p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=5000)
    p.wait_for_timeout(170)
    after=mana(p)
    debit(before,after,pet or 'hero',r['mp'])
    assert p.locator('#skill-cast').is_disabled() and button(p,key).is_disabled()
    assert int(p.locator('#skill-list option:checked').get_attribute('data-remaining'))>0
    watch.key=None
    accepted=[f for f in watch.frames if f['version']==reply['version'] and f['casting']==key]
    flow.save('events-'+key+('-stop' if interrupt else ''),watch.frames)
    assert accepted and all(0<f['remaining']<=r['cooldown_ms'] and 0<f['ms']<=600 for f in accepted)
    assert any(not f['casting'] and f['remaining']>0 and f['version']>=reply['version'] for f in watch.frames)
    text=p.locator('#combat-log div').all_inner_texts()
    verdict='interrupted' if interrupt else 'unresolved'
    if not interrupt:
        for f in watch.frames:
            if f['version']>reply['version'] and not f['casting']:
                verdict=classify(r,f['message'])
                if verdict!='unresolved':
                    break
    record=dict(key=key,caster=pet or watch.cid,request=req['request_id'],target=enemy,entry=req['entry_generation'],
             casterSelection=p.locator('#pet-list').input_value(),targetSelection=p.locator('#monster-list').input_value(),
             prior=before,after=after,targetsBefore=seen,targetsAfter=options(p),frames=watch.frames,
             receipt=reply['version'],result=reply['result'],log=text,outcome=verdict,manualStop=interrupt)
    flow.log('cast',**record)
    ui.shot(p,key+('-stop' if interrupt else ''))
    print(key,verdict,flush=True)
    return record



def player(browser,site,rows,t,expect,resume):
    account,slot,lv,zone,order=ASSIGN[t]
    keys=order.split()
    ids=rows['ABC'.index(account)]['ids']
    cid=ids[slot]
    p,s=login(browser,account,ids,slot,lv,t)
    try:
        hero=s['world']['player']
        game=s['world']['game']
        skills=game['skills']
        assert hero['id']==cid
        assert not game['target'] and not game['rest']
        assert len(game['pets']['list'])==3 and all(v['hp']>0 for v in game['pets']['list'])
        menu=validate_menu(skills['rows'],t,expect)
        visible=p.locator('#skill-list option').evaluate_all('os=>os.map(o=>o.value)')
        assert list(menu)==visible
        assert p.locator('#skill-quick button').evaluate_all('xs=>xs.map(x=>x.id)')==['quick-'+k for k in visible]
        flow.save('menu-'+str(t),dict(cid=cid,level=lv,template=t,skills=skills))
        if not resume:
            assert hero['map']==zone and game['version']==1 and hero['gold']=='25000'
            assert not skills['levels'] and skills['points']==2*lv
        else:
            assert hero['map'] in (zone,'057','003') and set(skills['levels'])<=set(keys)
        if hero['map']==zone:
            p.locator('#economy-toggle').click()
            if not (game['grants'] or {}).get('supplies'):
                d.game(p,'grant-supplies')
            p.locator('#game-bag li[data-kind="431"] button').click()
            d.game(p,'item-use')
            d.arrive(p,'057','91,110')
            if p.locator('#economy-panel').is_visible():
                p.locator('#economy-toggle').click()
        elif hero['map']=='003':
            d.walk(p,'057')
        d.move(p,'057',91,110)
        if t==0 and not resume:
            pocket(p)
        for key in keys:
            opt=select(p,key)
            if not int(opt['level']):
                assert p.locator('#skill-cast').is_disabled() and button(p,key).is_disabled()
                train(p,expect[key],1)
        watch=Watch(p,cid)
        flow.refresh(p)  # start a fresh ordinary SSE stream after enabling passive observation
        d.arrive(p,'057','91,110')
        no_target(p,expect[next(k for k in keys if expect[k]['enemy'] and not expect[k]['pet'])])
        no_target(p,expect[next(k for k in keys if expect[k]['pet'])])
        stop=cast(p,expect['heal'],watch,0,True) if t==0 else None
        casts=[]
        for enemy in (False,True):
            if enemy:
                d.walk(p,'003')
                d.move(p,'003',27,182)
            for i,key in enumerate(keys):
                row=expect[key]
                if row['enemy']!=enemy:
                    continue
                result=cast(p,row,watch,i%3)
                if result['outcome']=='interrupted':
                    result=cast(p,row,watch,i%3)
                casts.append(result)
        d.walk(p,'057')
        d.move(p,'057',91,110)
        ranks={}
        for key in keys:
            row=expect[key]
            rank=int(select(p,key)['level'])
            for next_rank in range(rank+1,4):
                too_low=lv<row['levels'][next_rank-1]
                train(p,row,next_rank,too_low)
                if too_low:
                    assert key==ULTIMATE[t] and next_rank==3
                    break
                rank=next_rank
            ranks[key]=rank
        ui.shot(p,'trained-'+str(t))
        saved=flow.refresh(p)
        assert saved['world']['game']['skills']['levels']==ranks
        validate_menu(saved['world']['game']['skills']['rows'],t,expect)
        close(p)
        p,again=login(browser,account,ids,slot,lv,t)
        assert again['epoch']>saved['epoch'] and flow.assets(again)==flow.assets(saved)
        assert again['world']['game']['skills']['levels']==ranks
        verify=validate_menu(again['world']['game']['skills']['rows'],t,expect)
        assert {k:r['level'] for k,r in verify.items() if r['level']}==ranks
        assert balance(p)[1]==2*lv-sum(ranks.values())
        assert p.locator('#world').get_attribute('data-cell')=='91,110'
        after=mana(p)
        close(p)
    except Exception:
        if not p.is_closed():
            if p.locator('main[data-phase=online][data-sync=ready]').count():
                ui.shot(p,'stopped-'+str(t))
                ui.logout(p)
            p.context.close()
        raise
    db=ledger([cid],site)[cid]
    assert db['receipts']==again['world']['game']['version']
    assert db['state']['skills']==ranks and db['stats']['mp']==after['hero']
    assert db['map']=='057' and db['cell']==[91,110] and db['wallet']==again['world']['player']['gold']
    receipts=dict(db['operations'])
    for action in casts+([stop] if stop else []):
        assert receipts[action['receipt']]==action['result']
    proof=dict(template=t,cid=cid,ranks=ranks,casts=casts,manualStop=stop,epoch=[saved['epoch'],again['epoch']],
               mana=after,receipts=db['receipts'],wallet=db['wallet'],kills=db['kills'],picks=db['picks'])
    flow.save('player-'+str(t),proof)
    return proof


def uncovered(expect,observed):
    assert set(observed)<=set(expect)
    return sorted(set(expect)-set(observed))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',choices=['high9'],nargs='?',default='high9')
    parser.add_argument('--templates',type=int,nargs='+',choices=range(4),default=list(range(4)))
    parser.add_argument('--resume',action='store_true',help='re-enter a partially tested character and recast all assigned skills')
    args=parser.parse_args()
    assert len(set(args.templates))==len(args.templates)
    expect=catalog()
    site=lab.Installation(args.installation)
    assert not site.baseline['active'] and flow.ORIGIN==lab.BASE
    assert_idle(site)
    rows=fixture.high_accounts(site,args.group,skills=True)
    ui.credentials={k:(r['account'],r['password']) for k,r in zip('ABC',rows)}
    ui.BASE,ui.URL=lab.BASE,d.URL
    ui.ART=Path(tempfile.mkdtemp(prefix='skillplay-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        try:
            flow.save('run',dict(site.proof,chrome=browser.version,system=site.system_id,group=args.group,
                      syntheticLevels=True,timeCredit=0,resume=args.resume,templates=args.templates,
                      rules=site.baseline['rules_digest'],source={f.name:lab.digest(f)
                            for f in Path(__file__).parent.glob('*.py')}))
            proof=[player(browser,site,rows,t,expect,args.resume) for t in args.templates]
        finally:
            browser.close()
    assert not ui.errors and not ui.paths['/live-connection.js'] and not site.check()['active']
    observed={r['key']:r['outcome'] for item in proof for r in item['casts']}
    assert set(observed)=={k for t in args.templates for k in ASSIGN[t][4].split()}
    review=references()
    for row in review.values():
        if row['publication'].startswith('skill:'):
            key=row['publication'].split()[0][6:]
            assert key in expect
            row['observed']=observed.get(key)
    gaps={k:v for k,v in observed.items() if v not in ('reported','zero-heal','resisted','miss')}
    flow.save('rows',review)
    flow.save('result',dict(leases=assert_idle(site),observed=observed,gaps=gaps,
              uncovered=uncovered(expect,observed),limits='see README.md, no automatic verdicts'))
    print('Observed',len(observed),'skills. Unresolved',gaps,flush=True)
    assert not gaps


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            print(Path(f.filename).name,f.lineno,f.name,flush=True)
        raise SystemExit(type(exc).__name__) from None

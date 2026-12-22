"""Admission and contribution edges on the isolated rc6high/rc7high installation."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import time
import traceback

from ..lab import Installation, BASE, ROOT, digest, save
from ..extension.evidence import revision
from ..fixture import high_accounts
from ..bands.main import verify_requests
from .checks import PLAN, separation, eligibility, treatment, verify


def inspect(p,other,party):
    w=L.snapshot(p)['world']
    hero,g=w['player'],w['game']
    peer=w['entities'][other]
    assert not {'gold','stats','bag','mp','skills'} & peer.keys()
    return dict(cell=hero['cell'],peer_cell=peer['cell'],peer=peer['hp'],peer_cap=peer['max_hp'],
                hp=hero['stats']['hp'],cap=g['max_hp'],mp=hero['stats']['mp'],party=party['id'],
                pets={v['id']:[v['hp'],v['max_hp']] for v in w['pets']},target=g['target'],
                message=g['message'],v=g['version'])


def chorus(a,b,ids,party,case):
    b.locator('#skill-list').select_option('chorus')
    b.locator('#skill-cast:enabled').wait_for()
    # Sample immediately after a positive retaliatory hit, before the next two-second swing.
    victim=a if case=='full' else b
    hp=L.battle.health(victim)[0]
    until=time.monotonic()+20
    while L.battle.health(victim)[0]>=hp:
        assert time.monotonic()<until
        victim.wait_for_timeout(60)
    old=inspect(b,ids[0],party)
    assert L.battle.health(a)[0]==old['peer']
    started=time.monotonic()
    with b.expect_response(BASE+'/api/game') as response:
        L.cmd(b,'skill-cast')
    req=response.value.request.post_data_json
    assert req['action']=='cast' and req['key']=='chorus' and not req.get('target') and not req.get('other')
    b.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=4000)
    new=inspect(b,ids[0],party)
    gain=treatment(case,old,new,new['message'])
    assert new['peer']==old['peer']==L.battle.health(a)[0]
    assert new['v']==old['v']+2
    assert inspect(a,ids[1],party)['peer']==new['hp']
    return started,dict(before=old,after=new,gain=gain,request=req['request_id'])


def boss(p,enemy):
    w=L.snapshot(p)['world']
    return next((m for m in w['monsters'] if m['id']==enemy),None)


def attack(p,enemy):
    p.locator('#monster-list').select_option(enemy)
    L.cmd(p,'battle-attack')
    assert p.locator('#battle-panel').get_attribute('data-target')==enemy


def tag(b,enemy):
    before=boss(b,enemy)['hp']
    start=time.monotonic()
    attack(b,enemy)
    while boss(b,enemy)['hp']==before:
        assert time.monotonic()-start<4
        b.wait_for_timeout(60)
    L.cmd(b,'battle-stop')
    after=boss(b,enemy)['hp']
    assert 0<after<before
    return dict(start=start,stop=time.monotonic(),before=before,after=after)


def reduce(a,tank,enemy,fraction):
    attack(a,enemy)
    deadline=time.monotonic()+110
    while True:
        assert time.monotonic()<deadline
        m=boss(a,enemy)
        assert m and m['hp']>0
        if m['hp']<=T.HP*fraction:
            break
        hp,cap=L.battle.health(tank)
        if hp*2<cap:
            L.use(tank,4338)
        a.wait_for_timeout(85)
    L.cmd(a,'battle-stop')
    return boss(a,enemy)


def encounter(site,pages,ids,case,prior,base):
    a,b=pages
    for p in pages:
        L.move(p,*T.HOME)
    party=T.roster(pages,ids)
    enemy=T.ready(pages,ids)
    print(case,'ready',flush=True)
    assert enemy not in prior
    before=T.ledger(ids,site)
    start=T.balances(pages)
    data=dict(case=case,enemy=enemy,party=party['id'])
    heal=hit=distance=None
    if case in ('expired','heal'):
        hit=tag(b,enemy)
        data['boss']=reduce(a,b,enemy,0.12)
        assert time.monotonic()-hit['stop']>12
    else:
        data['boss']=reduce(a,a,enemy,0.105 if case=='offline' else 0.135)
    if case in ('full','heal'):
        heal,data['cast']=chorus(a,b,ids,party,case)
    elif case!='expired':
        hit=tag(b,enemy)
    data['hit']=hit
    if case in ('inside','outside'):
        m=boss(a,enemy)
        cell=(m['cell'][0]+(16 if case=='inside' else 17),63)
        L.move(b,*cell)
        distance=separation(cell,boss(a,enemy)['cell'])
        data.update(cell=cell,distance=distance)
    if case=='map':
        L.go(b,'093')
        assert L.snapshot(b)['world']['map']=='093'
    if case=='leave':
        T.action(b,'leave')
    epoch=L.snapshot(b)['epoch']
    if case=='offline':
        b.context.set_offline(True)
        b.locator('main[data-sync="waiting"]').wait_for(timeout=3500)
    if case in ('offline','map','leave'):
        party=T.social(a)['party']
        members={v['id']:v for v in party['members']}
        if case=='leave':
            assert set(members)=={ids[0]}
        elif case=='map':
            assert members[ids[1]]['map']=='093'
        else:
            assert not members[ids[1]]['online']
        data['roster']=party['members']
    data['last_live']=boss(a,enemy)
    assert data['last_live']['hp']>0
    attack(a,enemy)
    a.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=20000)
    end=time.monotonic()
    if case=='offline':
        with b.expect_response(BASE+'/api/state') as back:
            b.context.set_offline(False)
        assert back.value.status==200 and back.value.json()['epoch']==epoch
        T.ui.phase(b,'online')
        data['epoch']=epoch
    age=None if not hit else end-hit['stop' if case in ('expired','heal') else 'start']
    heal_age=end-heal if case=='heal' else None
    data.update(age=age,heal_age=heal_age)
    if case in ('inside','outside'):
        assert tuple(L.snapshot(b)['world']['player']['cell'])==cell
        assert separation(cell,data['last_live']['cell'])==distance
        # The five-cell pickup radius is smaller than contribution range.
        L.move(b,*T.HOME)
    deadline=time.monotonic()+12
    while True:
        current=T.deaths(ids,site)
        if enemy in current and not current[enemy]['unclaimed']:
            break
        assert time.monotonic()<deadline
        a.wait_for_timeout(200)
    assert set(current)==set(prior)|{enemy} and all(prior[k]==current[k] for k in prior)
    a.wait_for_timeout(450)
    after=T.ledger(ids,site)
    closing=T.balances(pages)
    save(T.ui.ART/(case+'-raw.json'),dict(data,death=current[enemy],start=start,closing=closing,
         operations={k:[v for v in after[k]['operations'] if v[0]>before[k]['receipts']] for k in ids}))
    eligible=eligibility(case,age,heal_age,distance)
    data['seats']=verify(current[enemy],ids,party,eligible,before,after,start,closing,base)
    bops=[text for v,text in after[ids[1]]['operations'] if v>before[ids[1]]['receipts']]
    assert sum(text=='开始普通攻击' for text in bops)==int(bool(hit))
    assert any(re.search(r'沙耶少女(?:受到暴击)? -[1-9]',text) for text in bops)==bool(hit)
    prior.update(current)
    save(T.ui.ART/(case+'.json'),data)
    for key,p in zip('AB',pages):
        T.ui.shot(p,case+'-'+key)
    print(case,data['seats'],flush=True)
    return data

def run(browser,site,accounts,net,mode):
    ids=[row['ids'][1] for row in accounts]
    assert len(set(ids))==2 and all(re.fullmatch('[1-9][0-9]{0,18}',k) for k in ids)
    assert not T.deaths(ids,site)
    for r in T.ledger(ids,site).values():
        assert r['receipts']==1 and r['level']==180 and r['map']=='094' and r['cell']==[59,53]
        assert r['wallet']=='25000' and r['state']['bound_gold']==25000
        assert [g['reason'] for g in r['gp']]==['high_fixture']
        assert not r['picks'] and not r['kills'] and not r['trades']
    pages=[T.enter(browser,row,i,net) for i,row in enumerate(accounts)]
    a,b=pages
    if mode=='healing':
        b.locator('#skill-list').select_option('chorus')
        L.cmd(b,'skill-learn')
    T.action(a,'create')
    T.action(a,'invite',ids[1])
    T.action(b,'accept')
    for p in pages:
        p.locator('#party-title').filter(has_text='2 / 6').wait_for(state='attached')
    curve=T.web_audit.curve(ROOT/'server/internal/combat/catalog.go')
    base=((curve[180]-curve[179])//108)*4
    reports=[]
    prior={}
    for case in PLAN[mode]:
        assert not (T.ui.ART/'STOP').exists()
        reports.append(encounter(site,pages,ids,case,prior,base))
    for p in reversed(pages):
        if T.social(p)['team']:
            T.action(p,'leave')
        assert not T.social(p)['team']
    from ..storage.main import verify_save
    proof=[]
    for p in pages:
        state=T.world.reset(p)
        proof.append((state['world']['map'],verify_save(site,state)))
        T.ui.logout(p)
        p.context.close()
    for i,cid in enumerate(ids):
        p=T.ui.open_page(browser)
        net.listen(p,'AB'[i])
        hero,=[v for v in T.ui.login(p,'AB'[i]) if v['id']==cid]
        zone,saved=proof[i]
        T.world.enter(p,hero['name'],cid,zone)
        assert not T.social(p)['team']
        assert verify_save(site,T.world.reset(p))==saved
        T.ui.logout(p)
        p.context.close()
    assert T.deaths(ids,site)==prior
    return dict(encounters=reports,relogin=proof,synthetic_levels=True,net_time_credit=0)


def main():
    global T,L
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('mode',choices=PLAN)
    parser.add_argument('group',choices=('high11','high12','high13'))
    args=parser.parse_args()
    for k in list(os.environ):
        if k.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[k]
    site=Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    accounts=high_accounts(site,args.group)[:2]
    folder=ROOT/'var/client11'
    assert folder.resolve()==folder
    folder.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(dir=folder,prefix='contribution-'+args.mode+'-'))
    print(out,flush=True)
    from ..bands import team as T
    from ..progression.main import Network
    L=T.levels
    ui=T.ui
    ui.ART,ui.BASE,ui.URL=out,BASE,BASE+'/?mode=remake'
    ui.credentials={k:(r['account'],r['password']) for k,r in zip('AB',accounts)}
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        net=Network(out)
        try:
            save(out/'run.json',dict(site.proof,mode=args.mode,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules_digest=site.baseline['rules_digest'],
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=run(browser,site,accounts,net,args.mode)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/characters/select']==ui.paths['/api/logout']==4
            net.file.flush()
            verify_requests(out/'network.jsonl',4)
            assert not site.check()['active']
            save(out/'result.json',result)
        finally:
            net.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None

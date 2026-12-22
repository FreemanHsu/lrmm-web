"""Two ordinary Chrome players, one genuine delayed accept. No direct API writes."""
import argparse
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import BASE, ROOT, Installation
from ..party.main import Run, OUTPUT, assets, click, digest, log, refresh, save, social, ui
from ..relations.main import act_party, checked_team, panels_off
from ..competition.main import hold
from ..progression.main import account
from ..panels.checks import category
from .checks import group, invitation, expired, outside, sequence

URL=BASE+'/api/party'


def now():
    return time.time_ns()//1000000


def wait_until(p,deadline):
    while (remaining:=deadline-now())>0:
        p.wait_for_timeout(min(1000,remaining))


def watch(p,k,rows):
    def record(response):
        if response.url!=URL:
            return
        cmd=response.request.post_data_json
        row=dict(actor=k,action=cmd['action'],key=cmd.get('key',''),request_id=cmd['request_id'],
                 status=response.status,at=now())
        rows.append(row)
        log('party-response',**row)
    p.on('response',record)


def control(action,key):
    return f'#party-body [data-action="{action}"][data-key="{key}"]'


def separate(a,b,aid,team,label):
    a.locator('#party-body [data-action=cancel]').wait_for(state='detached')
    b.locator('#party-body [data-action=accept]').wait_for(state='detached')
    v=checked_team(a,[aid],aid)
    assert v['party']['id']==team and not v['party']['outgoing']
    outside(checked_team(b,[],''))
    assert not b.locator('#party-body [data-member],#party-body [data-action=reject]').count()
    assert b.locator('#social-channel option[value=team]').is_disabled()
    assert b.locator('#party-toggle').get_attribute('data-pending')=='false'
    ui.shot(b,label)
    log('outside',label=label,version=v['party']['version'],team_disabled=True)
    return v


def invite(a,b,solo,aid,bid,previous):
    started=now()
    tick=time.monotonic_ns()
    act_party(a,'invite',bid,current=solo)
    finished=now()
    b.locator('#party-body [data-action=accept]:enabled').wait_for()
    outgoing,=social(a)['party']['outgoing']
    incoming,=social(b)['party']['incoming']
    key=invitation(outgoing,incoming,aid,bid,solo['party']['id'],previous,started,finished)
    previous.append(key)
    end=outgoing['expires']
    for p,action in [(a,'cancel'),(b,'accept'),(b,'reject')]:
        node=p.locator(control(action,key))
        assert node.is_visible() and node.is_enabled() and int(node.get_attribute('data-expires'))==end
    log('invite-visible',key=key,started=started,finished=finished,deadline=end)
    return key,end,tick


def delay(b,key,end,tick):
    # The page times out a request at 12 seconds. Let the invitation age
    # normally before opening the in-flight window, then release it once.
    ui.shot(b,'pending')
    wait_until(b,end-4700)
    route,cmd=hold(b,control('accept',key),'accept',URL)
    captured=now()
    assert cmd['key']==key and captured<end
    log('held',request_id=cmd['request_id'],before_ms=end-captured)
    wait_until(b,end+850)
    with b.expect_response(URL) as event:
        released=now()
        elapsed=(time.monotonic_ns()-tick)//1000000
        # The page route takes precedence over the context route. Apply
        # its origin check and request counter once before forwarding.
        ui.only_local(route)
    reply=event.value
    expired(key,end,captured,released,elapsed,cmd,reply.request.post_data_json,reply.status,reply.json())
    b.locator('#party-status').filter(has_text='邀请已失效').wait_for()
    ui.shot(b,'expired-reply')
    result=dict(before_ms=end-captured,after_ms=released-end,elapsed_ms=elapsed,
                held_ms=released-captured,request_id=cmd['request_id'],status=reply.status,
                code='PARTY_INVITE',committed=False)
    log('expired',**result)
    return result


def exercise(site,browser):
    run=Run(browser)
    base={}
    ids={}
    epochs={}
    rows=[]
    keys=[]

    def enter():
        pages=[]
        for k in 'AB':
            p,cid=run.open(k,expected=ids.get(k))
            watch(p,k,rows)
            snap=refresh(p)
            assert cid==ids.setdefault(k,cid)
            assert assets(snap)==base.setdefault(k,assets(snap))
            assert snap['epoch']>epochs.get(k,0)
            epochs[k]=snap['epoch']
            pages.append(p)
        for p in pages:
            p.locator('#world[data-map="057"][data-peers="1"]').wait_for()
        assert site.check()['active']==2
        return pages

    def exit_pages():
        for k in 'BA':
            p=run.pages[k]
            panels_off(p)
            assert assets(refresh(p))==base[k]
            ui.logout(p)
            p.context.close()
        assert not site.check()['active']

    a,b=enter()
    aid,bid=ids['A'],ids['B']
    outside(checked_team(a,[],''))
    outside(checked_team(b,[],''))
    act_party(a,'create')
    solo=checked_team(a,[aid],aid)
    team=solo['party']['id']
    for who,action in [(a,'cancel'),(b,'reject')]:
        key,_,_=invite(a,b,solo,aid,bid,keys)
        cmd=click(who,control(action,key),'party')
        assert cmd['key']==key and cmd['action']==action and cmd['party_version']==0
        solo=separate(a,b,aid,team,action)
    key,end,tick=invite(a,b,solo,aid,bid,keys)
    timing=delay(b,key,end,tick)
    after=separate(a,b,aid,team,'expired')
    assert after['party']['version']==solo['party']['version']
    save('expired',dict(timing,steps=rows,join=False))
    exit_pages()

    # Reconnect the leader before the 120 s seat reservation expires.
    a,b=enter()
    solo=separate(a,b,aid,team,'relogin')
    fresh,_,_=invite(a,b,solo,aid,bid,keys)
    accepted=click(b,control('accept',fresh),'party')
    assert accepted['key']==fresh and accepted['action']=='accept'
    first=checked_team(a,[aid,bid],aid,after=solo)
    second=checked_team(b,[aid,bid],aid)
    assert first['party']['id']==second['party']['id']==team
    assert not first['party']['outgoing'] and not second['party']['incoming']
    assert not b.locator('#social-channel option[value=team]').is_disabled()
    ui.shot(b,'accepted')
    for k,p in [('B',b),('A',a)]:
        current=checked_team(p,[aid,bid] if k=='B' else [aid],aid)
        run.leaving=k
        try:
            act_party(p,'leave',current=current)
        finally:
            run.leaving=None
        outside(checked_team(p,[],''))
    exit_pages()
    sequence(rows)
    assert ui.paths['/api/party']==len(rows)
    assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==4
    assert not ui.errors and not ui.paths['/live-connection.js']
    assert not any(ui.paths['/api/'+k] for k in ('social','trade','guild','game','move'))
    final=site.check()
    assert not final['active'] and final['characters']==site.baseline['characters']+2
    assert all(final[k]==site.baseline[k] for k in ('accounts','gold','bank'))
    save('result',dict(rows=rows,invites=keys,expired=timing,logins=4,expired_join=False,
                       independent_relogin=True,new_join=True,final_members=0))
    print('Verified party invitation expiry',flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['winpc2','winpc3','winpc4'])
    parser.add_argument('group',type=group)
    args=parser.parse_args()
    site=Installation(args.installation)
    assert not site.baseline['active']
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)==set('AB') and len({x[0] for x in ui.credentials.values()})==2
    for user,_ in ui.credentials.values():
        account(site,user)
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    ui.BASE,ui.URL=BASE,BASE+'/?mode=remake'
    ui.ART=Path(tempfile.mkdtemp(prefix='partyexpiry-',dir=OUTPUT))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            save('run',dict(site.proof,group=args.group,system_id=site.system_id,
                 platform=platform.platform(),chrome=browser.version,
                 scripts={f.name:digest(f) for f in [Path(__file__),Path(__file__).with_name('checks.py')]},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            exercise(site,browser)
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__+' '+category(exc)) from None

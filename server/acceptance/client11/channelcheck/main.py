"""rc6/rc7 ordinary controls. No clipboard or administrator actions."""
import argparse
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import time
import traceback

from ..lab import BASE, ROOT, Installation
from ..party.main import OUTPUT, digest, game, log, move, refresh, save, social, ui
from ..social import main as s
from ..relations.main import VIEW
from .checks import audience,channels,group_name,held_page,nav,peers,unique

ART=Path(__file__).parent.parent/'layers'/'observe.js'
TRACE="window[Symbol.for('client11.layers.trace')]"
BARE='/appearance/type1-hb100-unarmed-a0-w0-c10719-hair-layer4-v2/atlas.png'
ARMED=BARE.replace('unarmed','hw100').replace('w0-c','w5912-c')


def configure(r,primary):
    # s2 loads its own s1 module. Pages belong to the social driver; keep the
    # counter and credential source there while syncing route URLs and shots.
    assert r.ui is not primary and r.ui is r.world.ui is r.battle.ui
    assert primary.BASE==BASE and primary.URL==BASE+'/?mode=remake'
    r.ui.BASE,r.ui.URL,r.ui.ART=primary.BASE,primary.URL,primary.ART


def guard(site):
    accounts=[pair[0] for pair in ui.credentials.values()]
    assert len(set(accounts))==3 and all(re.fullmatch('c11_[a-f0-9]{16}',k) for k in accounts)
    names=','.join("'"+a+"'" for a in accounts)
    row,=site.query(f"""SELECT json_build_object('live',count(*),'ours',
        count(*) FILTER(WHERE account IN ({names}) AND expires_at>now()))
        FROM public.login_leases WHERE expires_at>now()""")
    assert row==dict(live=3,ours=3),'requires exactly the three current test players'


def frames(a,key):
    data=a.evaluate("()=>{const t="+TRACE+";if(t.errors)throw Error('trace');return t.frames.splice(0)}")
    save('frames-'+key,data)
    return data


def drawn(a,path):
    a.wait_for_function("path=>"+TRACE+".frames.slice(-2).length===2&&"+TRACE+
        ".frames.slice(-2).every(f=>f.images.some(x=>x.path===path))",arg=path)


def inventory(a,key):
    controls=a.locator('button:visible,select:visible,input:visible,textarea:visible,summary:visible').evaluate_all(
        """nodes=>nodes.map(n=>[n.id,n.tagName,n.getAttribute('aria-label')||'',n.title||'',
        n.tagName==='BUTTON'||n.tagName==='SUMMARY'?n.innerText:'',!!n.disabled])""")
    save('visible-'+key,controls)
    ui.shot(a,'visible-'+key)


def guide(a,phrase,key):
    node=a.locator('#guide-tip')
    node.filter(has_text=phrase).wait_for(state='attached')
    assert node.count()==1
    log('guide',step=key,tip=node.text_content(),visible=node.is_visible())


def introduction(a,r):
    inventory(a,'first')
    guide(a,'1000 GP','new')
    rows=[]
    for key in ('battle-hud','game-gold','pet-panel','skill-panel','quest-panel'):
        b=a.locator('#jump-'+key)
        b.scroll_into_view_if_needed()
        hit=b.evaluate("""b=>{const r=b.getBoundingClientRect();
            return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))}""")
        b.click()
        rows.append(dict(key=key,hit=hit,focus=b.evaluate("b=>b===document.activeElement"),
            target=a.locator('#'+key).evaluate("""n=>{const r=n.getBoundingClientRect();
              return [r.x,r.y,r.width,r.height,getComputedStyle(n).display]}""")))
        ui.shot(a,'jump-'+key)
    save('navigation',rows)
    nav(rows)
    card=a.locator('#battle-hud .party-card').first
    card.click()
    inventory(a,'hero')
    a.keyboard.press('Escape')
    inventory(a,'escape')
    game(a,'grant-gold')
    guide(a,'领取装备和药水','gold')
    r.market.panel(a)
    for what in ('equipment','supplies'):
        game(a,'grant-'+what)
    guide(a,'穿戴','supplies')
    for kind in (5911,5905):
        r.market.choose(a,kind)
        game(a,'item-equip')
    r.market.panel(a,False)
    guide(a,'初宠','equipped')
    game(a,'pet-grant-2')
    guide(a,'出战','pet')
    uid=r.pets.roster(a)[0]['id']
    r.pets.pet(a,uid,'team',0)
    guide(a,'前往 003','deployed')
    refresh(a)
    guide(a,'前往 003','refreshed')
    inventory(a,'refresh')


def remote(run,a,r):
    a.evaluate(ART.read_text())
    delayed=[]
    a.route(BASE+BARE,lambda route:delayed.append(route),times=1)
    b=run.enter('B')
    a.bring_to_front()
    peer=a.locator(f'#nearby-players [data-peer="{run.ids["B"]}"]')
    peer.wait_for()
    for _ in range(60):
        if delayed:
            break
        a.wait_for_timeout(50)
    req,=delayed
    old=peer.element_handle()
    peer.click()
    menu=a.locator('#player-menu')
    menu.locator('strong').filter(has_text=ui.NAMES[1]).wait_for()
    run.leave('B')
    peer.wait_for(state='detached')
    menu.wait_for(state='hidden')
    assert not old.evaluate('n=>n.isConnected') and not menu.locator('button').count()
    frames(a,'first-exit')
    with a.expect_response(BASE+BARE) as res:
        req.continue_()
    assert res.value.status==200
    res.value.finished()
    a.wait_for_timeout(650)
    samples=peers(frames(a,'late'),BARE,absent=True)
    assert not peer.count()
    log('late-atlas',frames=samples,old_detached=True)
    b=run.enter('B')
    a.bring_to_front()
    peer.wait_for()
    assert peer.count()==1 and not old.evaluate('n=>n.isConnected')
    drawn(a,BARE)
    frames(a,'rejoined')
    ui.shot(a,'overlap')
    r.market.starter(b,1)
    a.bring_to_front()
    a.locator(f'#nearby-players [data-peer="{run.ids["B"]}"][data-weapon="5912"][data-armor="5905"]').wait_for()
    drawn(a,ARMED)
    frames(a,'armed')
    move(b,96,110)
    a.wait_for_timeout(450)
    rows=frames(a,'walk')
    motion=peers(rows,ARMED)
    assert not any(v['path']==BARE for f in rows for v in f['images'])
    peer.click()
    menu.locator('span').filter(has_text='96, 110').wait_for()
    ui.shot(a,'separate')
    menu.get_by_role('button',name='关闭',exact=True).click()
    move(b,91,110)
    log('remote-motion',**motion)
    return b


def editor(a):
    s.chat(a)
    inventory(a,'chat')
    opts=a.locator('#social-channel option').evaluate_all("xs=>xs.map(x=>[x.value,x.disabled])")
    channels(opts)
    start=sum(ui.paths['/api/'+k] for k in ('social','game','move'))
    text=a.locator('#chat-text')
    text.fill('')
    text.press('1')
    assert text.input_value()=='1'
    for value,hint in [('多行\n检查','控制字符'),('控制\t符','控制字符'),('字'*201,'超过 200 字')]:
        text.fill('')
        text.focus()
        a.keyboard.insert_text(value)
        assert text.input_value()==value
        a.locator('#chat-policy').filter(has_text=hint).wait_for()
        assert a.locator('#chat-send').is_disabled()
        log('invalid-input',length=len(value),hint=hint,method='insert_text')
    text.fill('字'*200)
    assert a.locator('#chat-send').is_enabled()
    a.locator('#chat-clear').click()
    text.focus()
    text.press('Escape')
    a.locator('#chat-panel').wait_for(state='hidden')
    assert a.locator('#social-toggle:focus').count()==1
    assert start==sum(ui.paths['/api/'+k] for k in ('social','game','move'))
    save('channels',opts)
    s.chat(a,'friends')
    inventory(a,'friends')
    s.close(a)


def rows(p):
    return p.locator('#chat-messages li').evaluate_all(
        "nodes=>nodes.map(n=>[n.dataset.channel,n.querySelector('p').textContent])")


def public(site,run,a,b,c,r):
    r.go(c,'003')
    a.locator('#world[data-peers="1"]').wait_for()
    c.locator('#world[data-peers="0"]').wait_for()
    guard(site)
    token=run.token
    s.send(a,'nearby','近'+token)
    s.seen(b,'近'+token)
    s.send(a,'world','远'+token)
    samples=[]
    for p in (a,b,c):
        s.seen(p,'远'+token)
        samples.append(rows(p))
    audience(samples,token)
    s.hidden(c,['近'+token])
    save('audience',[[k for k,text in sample if text.endswith(token)] for sample in samples])
    log('public-delivery',world=3,nearby=2)
    for prefix in ('/help ','/w '+ui.NAMES[1]+' ',':) '):
        msg=prefix+token
        s.send(a,'nearby',msg)
        s.seen(b,msg)
        match=b.locator('#chat-messages li[data-channel=nearby] p').filter(has_text=msg)
        assert match.count()==1 and not match.locator('img,canvas,svg').count()
        s.hidden(c,[msg])
        log('literal',prefix=prefix,channel='nearby')
    assert b.locator('#social-channel').input_value()=='nearby'
    for p in (a,b,c):
        s.close(p)
    ui.shot(c,'elsewhere')

def stale(run,a,b):
    # The oldest A->B message must be on the second page. Keep public traffic fixed.
    old=recent=''
    for batch in range(6):
        a.wait_for_timeout(10500)
        for sender,recipient in ((a,ui.NAMES[1]),(b,ui.NAMES[0])):
            for i in range(5 if batch<5 else 1):
                text=f'回填{batch}{i}{"甲" if sender==a else "乙"}'+run.token
                s.send(sender,'private',text,recipient)
                if sender==a:
                    old=old or text
                    recent=text
    s.seen(b,recent)
    view=social(b)
    unique(view['messages'])
    assert len(view['messages'])==50 and view['more']
    first=view['messages'][0]['id']
    held=[]
    def observe(route):
        body=route.request.post_data_json
        if body.get('before'):
            assert body['before']==first and not held
            held.append(route)
        else:
            route.fallback()
    b.route(VIEW,observe)
    b.locator('#social-older').click()
    for _ in range(60):
        if held:
            break
        b.wait_for_timeout(50)
    pending,=held
    response=pending.fetch(max_redirects=0)
    assert response.status==200
    held_page(response.json(),first,old)
    s.chat(b,'friends')
    s.request(b,s.contact('friends',ui.NAMES[0])+' [data-action=block]','block')
    b.locator(s.contact('blocked',ui.NAMES[0])).wait_for()
    s.chat(b)
    assert all(value not in (old,recent) for _,value in rows(b))
    with b.expect_response(lambda res:res.url==VIEW and res.request.post_data_json.get('before')==first) as observed:
        pending.fulfill(response=response)
    assert observed.value.status==200
    b.unroute(VIEW,observe)
    s.hidden(b,[old,recent])
    assert all(value not in (old,recent) for _,value in rows(b))
    log('delayed-history',cursor=first,older=len(response.json()['messages']),suppressed=True)
    ui.shot(b,'suppressed')
    s.chat(b,'friends')
    s.request(b,s.contact('blocked',ui.NAMES[0])+' [data-action=unblock]','unblock')
    s.seen(b,recent)
    return recent


def switch(run,a,b,c,r,private):
    s.draft(b,'private','未发送'+run.token,ui.NAMES[0])
    s.close(b)
    run.leave('C')
    ui.logout(b)
    role,=ui.login(b,'C')
    assert role['id']==run.ids['C']
    r.world.enter(b,ui.NAMES[2],role['id'],'003')
    s.chat(b)
    s.hidden(b,[private,'未发送'+run.token,'近'+run.token])
    assert not b.locator('#chat-text').input_value() and not b.locator('#chat-recipient').input_value()
    assert b.locator('#social-channel').input_value()=='nearby'
    ui.shot(b,'account-switch')
    log('account-switch',old='B',new='C',draft=False,private=False)
    run.leave('B')
    run.leave('A')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',type=group_name)
    parser.add_argument('--history',action='store_true')
    args=parser.parse_args()
    from server.acceptance.v010.play import route as r
    site=Installation(args.installation)
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)==set('ABC')
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    ui.BASE,ui.URL=BASE,BASE+'/?mode=remake'
    ui.ART=Path(tempfile.mkdtemp(prefix=args.group+'-',dir=OUTPUT))
    configure(r,ui)
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        run=s.Session(browser)
        try:
            save('run',dict(site.proof,chrome=browser.version,platform=platform.platform(),
                 group=args.group,history=args.history,system_id=site.system_id,observer=digest(ART),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            a=run.enter('A')
            introduction(a,r)
            log('intro-complete')
            b=remote(run,a,r)
            c=run.enter('C')
            save('ids',run.ids)
            editor(a)
            public(site,run,a,b,c,r)
            s.friendship(a,b,'accept')
            private='密件'+run.token
            s.send(b,'private',private,ui.NAMES[0])
            s.seen(a,private)
            s.seen(b,private)
            s.hidden(c,[private])
            inventory(a,'received')
            save('core',dict(ids=run.ids,public=True,late=True))
            if args.history:
                private=stale(run,a,b)
            switch(run,a,b,c,r,private)
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==5
            assert run.frames and not run.errors and not ui.errors and not ui.paths['/live-connection.js']
            site.check()
            save('result',dict(frames=run.frames,history=args.history,logins=5,account_switch=True,
                 ime=False,clipboard=False,admin_actions=0))
            print('PASS',flush=True)
        except Exception:
            for key,p in run.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p,'failure-'+key)
            raise
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None

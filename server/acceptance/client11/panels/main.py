"""rc6/rc7, one fresh ordinary player. Synthetic composition, no host clipboard access."""
import argparse
from pathlib import Path
import platform
import secrets
import subprocess
import tempfile
import traceback

from ..lab import BASE, ROOT, Installation
from ..party.main import Run, ui, refresh, save, log, digest, OUTPUT
from ..desktop import run as d
from ..controls.main import cards
from ..feedback.main import engage
from ..progression.main import account
from ..social import main as s
from .checks import category, detail, group, service, transition

OBSERVER = Path(__file__).with_name('observe.js')


def writes():
    return {k:ui.paths['/api/'+k] for k in ('social','game','guild','party','move','trade')}


def capture(p, key):
    nodes = p.locator('button:visible,select:visible,summary:visible,input:visible,textarea:visible,dialog:visible').evaluate_all(
        """nodes=>nodes.map(n=>({id:n.id,tag:n.tagName,label:n.ariaLabel||n.title||'',
        text:n.matches('button,summary')?n.innerText:'',disabled:n.disabled,
        focus:n===document.activeElement,rect:n.getBoundingClientRect().toJSON()}))""")
    save(key,dict(controls=nodes,focus=p.evaluate("document.activeElement.id"),writes=writes()))
    ui.shot(p,key)


def shell(p, snap):
    world = snap['world']
    pixels = {}
    assert cards(p,snap,'new',pixels)==[None]*3
    p.locator('#battle-hud .party-card').first.click()
    capture(p,'hero-click')
    p.locator('#jump-game-gold').click()
    stats = {}
    for key, name in zip(('str','dex','aim','luck'), ('力量','敏捷','准确','幸运')):
        b = p.locator('#stat-'+key)
        stats[key] = b.inner_text()
        assert stats[key] == f"{name} {world['player']['stats'][key]} ＋"
        assert b.is_disabled() == (not world['game']['points'])
    assert p.locator('#game-points').inner_text() == f"属性 · 可用 {world['game']['points']} 点"
    p.locator('#game-points').scroll_into_view_if_needed()
    capture(p,'stats')
    p.locator('#jump-battle-hud').click()
    quick = p.locator('#skill-quick button').all_inner_texts()
    assert len(quick)>=9
    p.locator('#skill-quick').scroll_into_view_if_needed()
    capture(p,'quick')
    p.locator('#center').click()
    p.keyboard.press('Escape')
    p.wait_for_timeout(350)
    capture(p,'world-escape')
    log('hud', stats=stats, quick=quick)
    return pixels


def chat(p, site):
    assert site.check()['active']==1
    assert not s.social(p)['nearby']
    s.chat(p)
    baseline = writes()
    field = p.locator('#chat-text')
    field.fill('')
    assert p.locator('#chat-send').is_disabled()
    field.press('Enter')
    log('empty-enter', value=field.input_value(), focus=p.evaluate('document.activeElement.id'))
    field.fill('')
    field.press('m')
    field.press('q')
    field.press('1')
    assert field.input_value()=='mq1'
    field.fill('')
    cdp = p.context.new_cdp_session(p)
    field.focus()
    field.evaluate("""n=>{const trace=[];window[Symbol.for('client11.composition')]=trace;
        for(const event of ['compositionstart','compositionupdate','compositionend','input'])
        n.addEventListener(event,e=>trace.push([e.type,e.isComposing,n.value.length]))}""")
    cdp.send('Input.imeSetComposition',dict(text='中文候选',selectionStart=4,selectionEnd=4))
    cdp.send('Input.insertText',dict(text='中文确认'))
    events = p.evaluate("window[Symbol.for('client11.composition')]")
    assert field.input_value()=='中文确认' and any(e[0]=='compositionstart' for e in events)
    log('synthetic-ime',events=events)
    capture(p,'chat')
    field.press('Escape')
    p.locator('#chat-panel').wait_for(state='hidden')
    assert p.locator('#social-toggle:focus').count()==1 and writes()==baseline
    marker='本机合成'+secrets.token_hex(6)
    s.send(p,'nearby',marker)
    s.seen(p,marker)
    baseline = writes()
    with p.expect_event('dialog') as dialog:
        p.locator('#social-clear').click()
    assert dialog.value.type=='confirm' and '清除本人全部频道' in dialog.value.message
    s.seen(p,marker)
    assert writes()==baseline and any(m['text']==marker for m in s.social(p)['messages'])
    log('dismissed-confirm',text=dialog.value.message,focus=p.evaluate('document.activeElement.id'))
    capture(p,'cancel')
    s.close(p)


def journal(p,snap):
    rows = {q['id']:q for q in snap['world']['game']['quests']['rows']}
    assert len(rows)==80
    baseline = writes()
    p.locator('#center').click()
    p.keyboard.press('q')
    capture(p,'quest-key')
    p.locator('#jump-quest-panel').click()
    select=p.locator('#quest-list')
    assert select.locator('option').count()==80
    for key in (1,165,335,401,804):
        if key not in rows:
            log('unpublished-id',id=key)
            continue
        row=rows[key]
        select.select_option(str(key))
        p.locator('#quest-dialog').scroll_into_view_if_needed()
        view = p.locator('#quest-panel').evaluate("""panel=>{
            const result={layout:[]};
            for(const key of ['npc','dialog','objective','reward','reason']){
                const n=panel.querySelector('#quest-'+key),r=n.getBoundingClientRect();
                result[key]=n.textContent;
                if(result[key])result.layout.push({key,top:r.top,bottom:r.bottom,height:r.height,
                   overflow:n.scrollHeight>n.clientHeight+1||n.scrollWidth>n.clientWidth+1,
                   hit:n.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))});
            }
            const b=panel.querySelector('#quest-submit');
            return {...result,submit:b.textContent,disabled:b.disabled,
               pictures:panel.querySelectorAll('img,canvas,svg,picture').length,
               buttons:Array.from(panel.querySelectorAll('button'),b=>b.innerText)};
        }""")
        detail(row,view)
        log('detail',id=key,view=view)
        ui.shot(p,'quest-'+str(key))
    select.press('Escape')
    capture(p,'quest-escape')
    p.locator('#jump-battle-hud').click()
    capture(p,'quest-away')
    assert writes()==baseline


def services(p):
    d.move(p,'057',96,110)
    p.locator('#economy-toggle').click()
    count = ui.paths['/api/game']
    for key,x in [('shop',89),('storage',93)]:
        p.locator('#'+key+'-open').click()
        for near in (False,True):
            if near:
                cmd,_=d.press(p,'#'+key+'-approach','move')
                assert [cmd['x'],cmd['y']]==[x,110]
                d.arrive(p,'057',f'{x},110')
            quote=p.locator('#'+key+'-quote')
            quote.filter(has_text='报价有效' if near else '请靠近').wait_for()
            quote.scroll_into_view_if_needed()
            buttons=('buy-submit','sell-submit') if key=='shop' else ('bank-in','bank-out')
            data = dict(quote=quote.inner_text(),
                pressed=[k for k in ('shop','storage') if p.locator('#'+k+'-open').get_attribute('aria-pressed')=='true'],
                visible=[k for k in ('shop','storage') if p.locator('#economy-'+k).is_visible()],
                approach_disabled=p.locator('#'+key+'-approach').is_disabled(),
                blocked=[p.locator('#'+name).is_disabled() for name in buttons])
            service(key,data,near)
            log('service',key=key,near=near,data=data)
            capture(p,key+('-near' if near else '-far'))
    p.locator('#storage-open').press('Escape')
    capture(p,'storage-escape')
    if p.locator('#economy-panel').is_visible():
        p.locator('#economy-toggle').click()
    assert ui.paths['/api/game']==count
    d.move(p,'057',91,110)


def observe_fight(p, tones):
    # The handle binds status and teardown to the exact execution context where
    # the observer was created. Do not use wait_for_function on a global.
    log('observer-install')
    handle = p.evaluate_handle('() => (' + OBSERVER.read_text() + ')()')
    try:
        for _ in range(100):
            status = handle.evaluate('observer => observer.status()')
            if status['firstError'] or status['events']:
                break
            p.wait_for_timeout(50)
        log('observer-ready', **status)
        print('observer',status['frames'],status['events'],status['firstError'] or 'ok',flush=True)
        assert not status['firstError'] and status['frames'] and status['events']
        ui.shot(p,'level-before')
        hero=p.locator('#battle-hud .party-card').first.locator('strong')
        for i in range(24):
            if d.meter(p,'#battle-hud .party-card:first-child .hp')<55:
                d.use(p,8344)
            xp=d.meter(p,'#game-xp')
            enemy,cmd=engage(p,False)
            assert cmd['target']==enemy
            p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=50000)
            for _ in range(100):
                if d.meter(p,'#game-xp')>xp:
                    break
                p.wait_for_timeout(50)
            assert d.meter(p,'#game-xp')>xp
            p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
            p.wait_for_timeout(350)
            log('kill',number=i+1,level=hero.inner_text(),xp=d.meter(p,'#game-xp'))
            if not hero.inner_text().endswith(' Lv.1'):
                break
        p.locator('#jump-battle-hud').click()
        ui.shot(p,'level-after')
    finally:
        try:
            trace=handle.evaluate('observer => observer.finish()')
            save('feedback',dict(trace, nodes=tones))
        finally:
            handle.dispose()
    return trace


def advance(p):
    d.game(p,'grant-gold')
    p.locator('#economy-toggle').click()
    for key in ('grant-equipment','grant-supplies'):
        d.game(p,key)
    for kind in (5911,5905):
        p.locator(f'#game-bag li[data-kind="{kind}"] button').click()
        d.game(p,'item-equip')
    p.locator('#economy-toggle').click()
    if p.locator('#game-auto').get_attribute('aria-pressed')=='false':
        d.game(p,'game-auto')
    d.game(p,'pet-grant-2')
    d.deploy(p)
    d.walk(p,'003')
    d.move(p,'003',40,187)
    cdp=p.context.new_cdp_session(p)
    tones=[]
    cdp.on('WebAudio.audioNodeCreated',lambda e: tones.append(e['node']['nodeType']))
    cdp.send('WebAudio.enable')
    p.locator('#sound-enabled').check()
    p.locator('#jump-battle-hud').click()
    trace=observe_fight(p,tones)
    assert not trace['errors']
    change=transition(trace['events'])
    log('level-transition',change=change,frames=len(trace['frames']),
        numeric_frames=sum(bool(f['numeric']) for f in trace['frames']))
    d.walk(p,'057')
    d.move(p,'057',91,110)
    return change


def exercise(browser,site):
    page=ui.open_page(browser)
    assert page.url==ui.URL and '重制版' in page.title() and '1707' not in page.locator('body').inner_text()
    capture(page,'login')
    log('entry',title=page.title(),viewport=page.viewport_size)
    page.context.close()
    run=Run(browser)
    p,cid=run.open('A')
    snap=refresh(p)
    assert snap['world']['map']=='057'
    pixels=shell(p,snap)
    chat(p,site)
    journal(p,snap)
    services(p)
    assert writes()['game']==0
    save('panels-only',dict(quest_catalog=80,dialogs_dismissed=1,web_writes=writes(),synthetic_ime=True))
    change=advance(p)
    last=refresh(p)
    order=cards(p,last,'home',pixels)
    assert last['world']['player']['level']==change[1]['level']
    ui.logout(p)
    p.context.close()
    p,new_id=run.open('A',expected=cid)
    again=refresh(p)
    assert cid==new_id and again['epoch']>last['epoch']
    assert cards(p,again,'returned',pixels)==order
    for field in ('id','level','experience','gold','cell','stats'):
        assert again['world']['player'][field]==last['world']['player'][field]
    assert again['world']['game']['version']==last['world']['game']['version']
    ui.logout(p)
    p.context.close()
    assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
    assert not ui.errors and not ui.paths['/live-connection.js']
    final=site.check()
    assert not final['active'] and final['characters']==site.baseline['characters']+1
    save('result',dict(level=change,pet_slots=order,logins=2,writes=writes(),ime='synthetic',
                       clipboard=False,host_ime=False,independent_relogin=True))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7','rc6high','rc7high','winpc2','winpc3','winpc4'])
    parser.add_argument('group',type=group)
    args=parser.parse_args()
    site=Installation(args.installation)
    assert not site.baseline['active']
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)=={'A'}
    account(site,ui.credentials['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    ui.BASE,ui.URL=BASE,BASE+'/?mode=remake'
    ui.ART=Path(tempfile.mkdtemp(prefix='panels-',dir=OUTPUT))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            save('run',dict(site.proof,group=args.group,system_id=site.system_id,
                 platform=platform.platform(),chrome=browser.version,
                 scripts={f.name:digest(f) for f in [Path(__file__),OBSERVER,OBSERVER.with_name('checks.py')]},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            exercise(browser,site)
            print('Evidence recorded',flush=True)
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

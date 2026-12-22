"""I09–I12 in real Chrome. No host volume changes. See README.md."""
import argparse
import re
from pathlib import Path
import tempfile
import traceback

from server.acceptance.client11 import lab
from server.acceptance.client11.compat.peer import ledger
from server.acceptance.client11.desktop import run as desktop
from server.acceptance.client11.drain import assert_idle
from server.acceptance.client11.entry.main import media
from server.acceptance.client11.feedback import main as feedback
from server.acceptance.client11.party import main as flow
from server.acceptance.s1 import browser as ui


def check_music(rows,track,volume):
    assert 0<=volume<=130
    if track is None:
        assert rows==[[],[]]
        return
    for sample in rows:
        assert len(sample)==1
        record,=sample
        assert record['src']==f'{lab.BASE}/map-bgm/{track}.mp3'
        assert not record['paused'] and not record['muted']
        assert abs(record['volume']-volume/130)<1e-6
    assert rows[1][0]['time']>rows[0][0]['time']


def check_cues(combat,attack_nodes,picked,pick_nodes,cmd,reply,on):
    hits=[r for r in combat if r['request_id'].startswith('tick-') and feedback.DAMAGE.search(r['result'])]
    assert hits and any('击败' in r['result'] for r in combat)
    assert not any('拾取 ' in r['result'] for r in combat)
    assert attack_nodes==(len(hits) if on else 0)
    assert len(picked)==1
    row,=picked
    assert cmd['action']=='pickup' and reply['request_id']==row['request_id']==cmd['request_id']
    assert reply['result']==row['result'] and reply['version']==row['version']
    assert feedback.PICK.fullmatch(row['result']) and not feedback.DAMAGE.search(row['result'])
    assert pick_nodes==int(on)
    return len(hits)


def observed_objects(cdp,prototype,expression,by_value=True):
    """Read public platform objects via CDP without wrapping media or game methods."""
    group='sound-meters' if by_value else 'sound-identity'
    try:
        proto=cdp.send('Runtime.evaluate',dict(expression=prototype+'.prototype',objectGroup=group))
        query=cdp.send('Runtime.queryObjects',dict(prototypeObjectId=proto['result']['objectId'],
                                                  objectGroup=group))
        answer=cdp.send('Runtime.callFunctionOn',dict(objectId=query['objects']['objectId'],
            objectGroup=group,returnByValue=by_value,functionDeclaration='function(){return '+expression+'}'))
        assert 'exceptionDetails' not in answer
        return answer['result']['value' if by_value else 'objectId']
    finally:
        if by_value:
            cdp.send('Runtime.releaseObjectGroup',dict(objectGroup=group))


def playing_id(cdp):
    return observed_objects(cdp,'HTMLAudioElement',
                            'this.find(n=>n instanceof HTMLAudioElement&&!n.paused)',False)


def same_player(cdp,prior):
    current=playing_id(cdp)
    result=cdp.send('Runtime.callFunctionOn',dict(objectId=prior,
        functionDeclaration='function(other){return this===other}',arguments=[dict(objectId=current)],
        returnByValue=True))['result']['value']
    return result


def sample(p,cdp,label,track,music,enabled,effects,lobby=False):
    p.locator('#bgm-status').filter(has_text='正在播放' if track is not None else '已关闭').wait_for()
    assert p.locator('#bgm-enabled').is_checked()==(track is not None)
    assert int(p.locator('#bgm-volume').input_value())==music
    assert p.locator('#sound-enabled').is_checked()==enabled
    assert abs(float(p.locator('#sound-volume').input_value())-effects)<1e-6
    assert p.locator('#bgm-replay').is_disabled()
    rows=[media(cdp)]
    p.wait_for_timeout(250)
    rows.append(media(cdp))
    check_music(rows,track,music)
    # Short oscillator envelopes return to ~0.0001. The master gain is the
    # sole remaining non-envelope gain after this quiet window.
    gains=observed_objects(cdp,'GainNode',
        "this.filter(g=>g instanceof GainNode&&g.context.state==='running').map(g=>g.gain.value)")
    if enabled:
        assert any(abs(g-effects)<1e-6 for g in gains),gains
    else:
        assert not gains,gains
    flow.log('mix',label=label,track=track,volume=music,enabled=enabled,effects=effects,
             lobby=lobby,players=rows,gains=gains)
    return rows


def slider(p,which,target):
    node=p.locator('#'+which+'-volume')
    step=float(node.get_attribute('step'))
    value=round(float(node.input_value())/step)
    goal=round(target/step)
    end=round(float(node.get_attribute('max'))/step)
    if goal in (0,end):
        node.press('Home' if not goal else 'End')
    else:
        for _ in range(abs(goal-value)):
            node.press('ArrowRight' if goal>value else 'ArrowLeft')
    assert abs(float(node.input_value())-target)<1e-6


class Watch(feedback.Watch):
    def start(self,p):
        p.wait_for_timeout(280)
        assert p.evaluate("!document.hidden")
        return int(p.locator('#battle-panel').get_attribute('data-version')),len(self.tones)


def close_sound(p,w,enabled,menu=False):
    begin=w.start(p)
    writes=len(w.writes)
    if menu:
        p.locator('#nearby-players [data-peer]').first.click()
        p.locator('#player-menu button').filter(has_text='关闭').click()
        p.locator('#player-menu').wait_for(state='hidden')
    else:
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-panel').wait_for()
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-panel').wait_for(state='hidden')
    rows,n=w.finish(p,begin,'peer-close' if menu else 'minimap-close')
    assert not rows and n==int(enabled) and len(w.writes)==writes


def no_replay(p,w,on):
    first=w.start(p)
    p.locator('#sound-enabled').set_checked(on)
    p.wait_for_timeout(540)
    rows,count=w.finish(p,first,'enable' if on else 'disable')
    assert not rows and not count


def initial(a,w,cdp):
    sample(a,cdp,'default',None,65,False,.5)
    a.locator('#bgm-enabled').check()
    sample(a,cdp,'on',101,65,False,.5)
    owner=playing_id(cdp)
    no_replay(a,w,True)
    sample(a,cdp,'both',101,65,True,.5)
    close_sound(a,w,True,True)
    slider(a,'bgm',0)
    sample(a,cdp,'music-zero',101,0,True,.5)
    close_sound(a,w,True)
    slider(a,'bgm',130)
    sample(a,cdp,'music-full',101,130,True,.5)
    slider(a,'bgm',64)
    slider(a,'sound',0)
    sample(a,cdp,'effect-zero',101,64,True,0)
    close_sound(a,w,False,True)
    slider(a,'sound',.35)
    sample(a,cdp,'effect-restored',101,64,True,.35)
    assert same_player(cdp,owner)
    close_sound(a,w,True)
    a.locator('#bgm-enabled').uncheck()
    sample(a,cdp,'music-off',None,64,True,.35)
    close_sound(a,w,True)
    a.locator('#bgm-enabled').check()
    sample(a,cdp,'music-restored',101,64,True,.35)
    assert not same_player(cdp,owner)
    no_replay(a,w,False)
    sample(a,cdp,'effect-off',101,64,False,.35)
    assert not w.writes
    cdp.send('Runtime.releaseObjectGroup',dict(objectGroup='sound-identity'))


def approach_drop(p,key):
    item=p.locator(f'#drop-list option[value="{key}"]')
    u,v=map(int,item.get_attribute('data-cell').split(','))
    x,y=map(int,p.locator('#world').get_attribute('data-cell').split(','))
    if max(abs(u-x),abs(v-y))>5:
        desktop.press(p,'#drop-approach','move')
        p.wait_for_timeout(200)
        desktop.arrive(p,'003')


def collect(p,b,w,obs,on):
    assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
    observer=len(obs)
    for turn in range(1,21):
        if desktop.meter(p,'#battle-hud .party-card:first-child .hp')<55:
            desktop.use(p,8344)
        xp=desktop.meter(p,'#game-xp')
        start=w.start(p)
        enemy,_=feedback.engage(p,False)
        p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=50000)
        p.wait_for_function("x=>parseInt(document.querySelector('#game-xp').textContent.match(/[0-9]+/)[0])>x",arg=xp)
        combat,n=w.finish(p,start,'battle')
        assert not p.locator('#battle-panel').get_attribute('data-target')
        assert not any('拾取 ' in row['result'] for row in combat)
        if not on:
            assert n==0
        drops=p.locator('#drop-list option[data-mine=true]')
        if not drops.count():
            continue
        key=drops.first.get_attribute('value')
        p.locator('#drop-list').select_option(key)
        b.locator(f'#drop-list option[value="{key}"][data-mine=false]').wait_for(state='attached')
        approach_drop(p,key)
        begin=w.start(p)
        cmd,reply=desktop.press(p,'#drop-pickup','game')
        assert cmd['target']==key
        for page in (p,b):
            page.locator(f'#drop-list option[value="{key}"]').wait_for(state='detached')
        rows,m=w.finish(p,begin,'pickup')
        hits=check_cues(combat,n,rows,m,cmd,reply,on)
        assert len(obs)==observer
        ui.shot(p,'pickup-on' if on else 'pickup-off')
        return dict(effects=on,turns=turn,hits=hits,attackNodes=n,pickNodes=m,
                    observerNodes=len(obs)-observer,pickupVersion=reply['version'],receipt=reply['result'])
    raise AssertionError('no owned pickup')


def cross(a,cdp,w):
    original=playing_id(cdp)
    failed=[]
    def unavailable(route):
        failed.append(1)
        route.abort()
    path=re.compile('^'+re.escape(lab.BASE+'/map-bgm/4.mp3')+'$')
    a.route(path,unavailable)
    try:
        desktop.walk(a,'003')
        a.locator('#bgm-status').filter(has_text='加载失败').wait_for()
        assert failed and not media(cdp)
        assert a.locator('#bgm-replay').is_enabled()
        ui.shot(a,'controlled-load-error')
    finally:
        a.unroute(path,unavailable)
    a.locator('#bgm-replay').click()
    sample(a,cdp,'retry',4,64,False,.35)
    assert not same_player(cdp,original)
    current=playing_id(cdp)
    # Both maps publish #4. A same-track handoff keeps the actual player.
    for zone in ('006','003'):
        desktop.walk(a,zone)
        sample(a,cdp,'same-track-'+zone,4,64,False,.35)
        assert same_player(cdp,current)
    flow.log('map-continuity',blocked=len(failed),same=['003','006','003'],track=4)
    return current


def switch(a,w,cdp,bid):
    ui.logout(a)
    a.locator('#entry-music summary').click()
    sample(a,cdp,'logout',6,64,False,.35,True)
    row,=ui.login(a,'B')
    assert row['id']==bid and row['name']==ui.NAMES[1]
    sample(a,cdp,'select-other',0,64,False,.35,True)
    a.locator('#character-selection label').filter(has_text=ui.NAMES[1]).click()
    ui.click(a,'进入游戏')
    ui.phase(a,'online')
    desktop.arrive(a,'057','91,110')
    assert a.locator('#world').get_attribute('data-player')==bid
    sample(a,cdp,'other',101,64,False,.35)
    close_sound(a,w,False)
    no_replay(a,w,True)
    close_sound(a,w,True)
    ui.shot(a,'switched')
    ui.logout(a)
    a.locator('#bgm-enabled').uncheck()
    sample(a,cdp,'final-off',None,64,False,.35,True)



def observe(browser,other):
    w=Watch(browser)
    a,aid=w.open('A')
    w.cid=aid
    w.browser=other
    b,bid=w.open('B')
    assert aid!=bid
    a.bring_to_front()
    cdp=w.bind(a)
    obs=[]
    remote=b.context.new_cdp_session(b)
    remote.on('WebAudio.audioNodeCreated',
              lambda event:obs.append(1) if 'oscillator' in event['node']['nodeType'].lower() else None)
    remote.send('WebAudio.enable')
    b.locator('#sound-enabled').check()
    b.locator('#minimap-toggle').click()
    b.locator('#minimap-panel').wait_for()
    b.locator('#minimap-toggle').click()
    feedback.wait(b,lambda:len(obs)==1)
    initial(a,w,cdp)
    desktop.game(a,'grant-gold')
    a.locator('#economy-toggle').click()
    desktop.game(a,'grant-supplies')
    a.locator('#economy-toggle').click()
    desktop.game(a,'pet-grant-2')
    desktop.deploy(a)
    pet,=desktop.pet_rows(a)
    assert pet['place']=='team'
    current=cross(a,cdp,w)
    desktop.walk(b,'003')
    for p in (b,a):
        desktop.move(p,'003',40,187)
    b.locator('#world[data-peer-pets="1"]').wait_for()
    assert b.locator('#sound-enabled').is_checked() and b.evaluate('!document.hidden')
    sample(a,cdp,'pre-muted',4,64,False,.35)
    muted=collect(a,b,w,obs,False)
    sample(a,cdp,'post-muted',4,64,False,.35)
    no_replay(a,w,True)
    sample(a,cdp,'pre-audible',4,64,True,.35)
    live=collect(a,b,w,obs,True)
    sample(a,cdp,'post-audible',4,64,True,.35)
    assert same_player(cdp,current) and len(obs)==1
    flow.save('windows',dict(muted=muted,enabled=live,observerControlNodes=len(obs)))
    desktop.walk(b,'057')
    desktop.move(b,'057',91,110)
    ui.logout(b)
    remote.detach()
    b.context.close()
    a.bring_to_front()
    desktop.walk(a,'057')
    desktop.move(a,'057',91,110)
    sample(a,cdp,'home',101,64,True,.35)
    assert not same_player(cdp,current)
    close_sound(a,w,True)
    switch(a,w,cdp,bid)
    assert not any(mode=='auto' for _,mode in w.writes)
    assert not w.violations and not ui.errors
    cdp.send('Runtime.releaseObjectGroup',dict(objectGroup='sound-identity'))
    cdp.detach()
    a.context.close()
    return [aid,bid],muted,live


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',nargs='?',default='soundcheck')
    args=parser.parse_args()
    assert re.fullmatch('soundcheck(?:-[a-z0-9]+)?',args.group) and flow.ORIGIN==lab.BASE
    site=lab.Installation(args.installation)
    assert not site.baseline['active']
    assert_idle(site)
    ui.BASE,ui.URL=lab.BASE,desktop.URL
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)==set('AB')
    ui.ART=Path(tempfile.mkdtemp(prefix='soundcheck-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        chrome=pw.chromium.launch(executable_path=ui.CHROME,headless=False,args=['--no-proxy-server'])
        other=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            flow.save('run',dict(site.proof,chrome=chrome.version,cluster=site.system_id,group=args.group,
                                scripts={f.name:lab.digest(f) for f in Path(__file__).parent.glob('*.py')}))
            ids,muted,live=observe(chrome,other)
        finally:
            chrome.close()
            other.close()
    assert ui.paths['/api/login']==ui.paths['/api/logout']==3 and not ui.errors
    assert site.check()['active']==0
    own,observer=ledger(site,ids)
    assert own['kills']>=muted['turns']+live['turns'] and own['picks']==2
    assert observer['picks']==observer['kills']==observer['receipts']==0
    for row in (own,observer):
        assert row['map']=='057' and row['cell']==[91,110] and not row['trades']
    flow.save('result',dict(owner=own,observer=observer,leases=assert_idle(site),muted=muted,
             enabled=live,actualHearing=None,controlledMediaLoadFailure=True,autoplayPolicyDenial=None))
    print('Completed page playback checks. Hearing not assessed.',flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            print(Path(f.filename).name,f.lineno,f.name,flush=True)
        raise SystemExit(type(exc).__name__) from None

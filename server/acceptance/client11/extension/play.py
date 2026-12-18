"""Controls perform all gameplay. Explicit API probes only read state and reject old quotes."""
import re
import secrets
import time
from types import SimpleNamespace

from server.acceptance.client11.party import main as party
from server.acceptance.client11.lab import BASE, save
from server.acceptance.s8b.levels import snapshot, probe, move, arrive
from .deploy import OLD, NEW
from .evidence import core_state, fresh_delay, headers, quote_window, reused, training_site, transition
from server.acceptance.v010.play.route import Game, battle, campaign, market, pets, ui, world

DRAWS = """c => {
 const ctx=c.getContext('2d'),draw=ctx.drawImage;
 window.drawCount={};
 ctx.drawImage=function(image,...a){
   const result=draw.call(this,image,...a);
   const url=image.currentSrc||'';
   if(image.naturalWidth && a.length===8 && a[4]>=0 && a[5]>=0 &&
      a[4]+a[6]<=c.width && a[5]+a[7]<=c.height){
     for(const k of [5,232])if(url.endsWith('/gameplay/'+k+'.png'))
        window.drawCount[k]=(window.drawCount[k]||0)+1;
   }
   return result;
 };
}"""


def observe(p):
    p.timeline = []
    def request(r):
        if not r.url.startswith(BASE+'/'):
            ui.errors.append('unexpected destination')
            return
        path = r.url.removeprefix(BASE).split('?')[0]
        ui.paths[path] += 1
        if r.method=='POST':
            p.timeline.append(['post',path])
    def response(r):
        if r.url in (BASE+'/api/config',BASE+'/api/state'):
            p.timeline.append([r.url.split('/')[-1],r.status,r.headers.get('x-lrmm-content')])
    p.on('request',request)
    p.on('response',response)
    p.on('framenavigated',lambda f:p.timeline.append(['frame']) if f==p.main_frame else None)
    p.on('pageerror',lambda _:ui.errors.append('script error'))


def page(browser,content=NEW):
    # Using a Playwright route disables Chrome's HTTP cache. Use the verified package's
    # same-origin CSP, a local-only browser configuration and passive CDP observation.
    ctx = browser.new_context(service_workers='block',viewport={'width':1440,'height':900})
    p = ctx.new_page()
    observe(p)
    p.content_id = content
    p.on('dialog',lambda d:d.accept() if d.message.startswith('最终确认本次交易？') else d.dismiss())
    p.set_default_timeout(20000)
    p.goto(ui.URL)
    ui.phase(p,'offline')
    headers(p.timeline,content,401)
    assert ['post','/api/login'] not in p.timeline
    return p


def enter(p,key='A',expected=None,epoch=1):
    idx = 'AB'.index(key)
    start = len(p.timeline)
    roles = ui.login(p,key)
    if expected is None:
        assert not roles
        cid = ui.create(p,idx)
    else:
        role, = roles
        assert role['name']==ui.NAMES[idx] and role['id']==expected
        cid = expected
    world.enter(p,ui.NAMES[idx],cid)
    headers(p.timeline[start:],p.content_id,200)
    assert p.timeline[start:].count(['post','/api/login'])==1
    actual = snapshot(p)['epoch']
    assert actual==epoch,(key,actual,epoch)
    p.timeline.append(['epoch',actual])
    return cid


def client_assets(p):
    game = snapshot(p)['world']['game']
    return game['pets']['dex']['total'],p.locator('#quest-list option[value="901"]').count()


def book(p,kind,disabled=False):
    if not p.locator('#compendium').evaluate('e=>e.open'):
        p.locator('#compendium summary').click()
    p.locator('#dex-view').select_option('pets')
    row = p.locator(f'#dex-records li[data-key="{kind}"]')
    assert ('山参' if kind==232 else '琥珀球') in row.inner_text()
    assert ('合成取得' if disabled else '25 次保底') in row.inner_text()
    ui.shot(p,('disabled-' if disabled else 'book-')+str(kind))
    p.locator('#compendium summary').click()


def ride(g,dest):
    p = g.a
    origin = g.zone()
    cost = {('057','130'):40,('130','001'):0,('001','130'):0,('130','057'):0}[origin,dest]
    station = snapshot(p)['world']['travel']
    assert station['cost']==cost and any(d['map']==dest for d in station['destinations'])
    move(p,*station['cell'])
    prior = party.assets(snapshot(p))
    before = market.gold(p)
    select = p.locator('#travel-list')
    submit = p.locator('#travel-submit')
    select.select_option(dest)
    assert submit.inner_text()==f'出发 {dest} · {cost} GP'
    if cost:
        n = ui.paths['/api/game']
        p.locator('#travel-cancel').click()
        assert select.input_value()=='' and submit.is_disabled() and prior==party.assets(snapshot(p))
        assert ui.paths['/api/game']==n
        select.select_option(dest)
        assert submit.inner_text()==f'出发 {dest} · {cost} GP'
    with p.expect_response(BASE+'/api/game') as event:
        g.cmd('travel-submit')
    r = event.value
    cmd = r.request.post_data_json
    assert r.status==200 and (cmd['action'],cmd['target'],cmd['price'])==('travel',dest,str(cost))
    arrive(p,dest)
    now = snapshot(p)
    after = party.assets(now)
    assert after['version']==prior['version']+1 and after['bound']==max(0,prior['bound']-cost)
    assert market.gold(p)==int(after['hero']['gold'])==before-cost
    assert any(row['request_id']==cmd['request_id'] and row.get('result')==f'抵达 {dest}，旅费 {cost} GP'
               for row in now['receipts'])
    return dict(origin=origin,dest=dest,fare=cost,before=before,after=before-cost,cancel_checked=bool(cost))


def acquired(p, g, kind):
    kills = g.counts[kind]
    stage,row = core_state(snapshot(p)['world'],kind,kills)
    if stage=='miss':
        return None
    if stage=='ground':
        # Let automatic pickup finish other items from this kill first. Approach
        # only the observed coordinates, never issue a second pickup or attack.
        g.mark('core-ground',kind=kind,drop=row['id'],cell=row['cell'])
        p.wait_for_timeout(1000)
        stage,row = core_state(snapshot(p)['world'],kind,kills)
        if stage=='ground':
            move(p,*row['cell'])
            g.field = None
    option = p.locator(f'#pet-list option[data-kind="{kind}"][data-place="pocket"]')
    option.wait_for(state='attached',timeout=10000)
    state = snapshot(p)
    stage,egg = core_state(state['world'],kind,kills)
    assert stage=='pocket' and option.get_attribute('value')==egg['id']
    name = {5:'琥珀球',232:'山参'}[kind]
    matches = [r for r in state['receipts'] if r['kind']=='game' and
               r['character_id']==state['world']['player']['id'] and
               '拾取 '+name+'核心 ×1' in r.get('result','')]
    assert len(matches)==1 and matches[0]['request_id'].startswith('tick-'), 'missing unique auto-pickup receipt'
    receipt = matches[0]
    g.mark('core-picked',kind=kind,pet=egg['id'],kills=kills,receipt=receipt)
    return egg


def play(p, folder, kind):
    original = kind==5
    zone,x,y,quest,reward = ('003',40,187,401,12) if original else ('001',55,188,901,9)
    folder.mkdir()
    rides = []
    g = Game(p,SimpleNamespace(start=time.monotonic(),active=0,phase=None),folder)
    try:
        world.screen(p).evaluate(DRAWS)
        if original:
            g.start()
        else:
            # 001 is not in 057's walking group. Station transfers require explicit confirmation.
            for dest in ('130','001'):
                rides.append(ride(g,dest))
            start = time.monotonic()
            while campaign.level(p)<5:
                assert time.monotonic()-start<900 and not ui.errors
                g.hunt('001',55,183,113)
            g.field = None
        g.submit(quest)
        assert g.state(quest)==1
        assert all(int(r['kind'])!=kind for r in pets.roster(p))
        start = time.monotonic()
        egg = None
        while egg is None:
            assert time.monotonic()-start<900 and not ui.errors and g.counts[kind]<25
            prior_kills = g.counts[kind]
            g.level = campaign.level(p)
            g.hunt(zone,x,y,kind)
            if g.counts[kind]>prior_kills:
                egg = acquired(p,g,kind)
        kills = g.counts[kind]
        draws = p.evaluate('k=>window.drawCount[k]',kind)
        assert draws>0 and 1<=kills<=25
        def find():
            return next(r for r in snapshot(p)['world']['game']['pets']['list'] if r['kind']==kind)
        assert egg==find()
        p.locator('#pet-list').select_option(egg['id'])
        if not egg['hp']:
            g.cmd('pet-revive' if p.locator('#pet-revive').is_enabled() else 'pet-scroll')
        p.locator('#pet-list').select_option(egg['id'])
        p.locator('#pet-slot').fill('')
        g.cmd('pet-team')
        assert find()['place']=='team'
        # A level 5 hero gets only 3 XP from 113, leaving zero for the pets.
        for _ in range(45):
            if original:
                g.hunt('003',27,182,85,149,201,252)
            else:
                g.hunt(*training_site)
            trained = find()
            if (trained['level'],trained['xp'])>(egg['level'],egg['xp']):
                break
        else:
            raise AssertionError('no credited pet growth')
        assert trained['id']==egg['id'] and trained.get('iv',0)==egg.get('iv',0)
        before,shards = battle.xp(p),market.count(p,376)
        g.submit(quest)
        assert g.state(quest)==2 and battle.xp(p)==before+reward
        assert market.count(p,376)==shards-int(original)
        assert snapshot(p)['world']['game']['grants']['quest:'+str(quest)]
        book(p,kind)
        if not original:
            for dest in ('130','057'):
                rides.append(ride(g,dest))
        g.go('057',91,110)
        if original:
            # Ensure a single free team slot for the next release.
            assert len(g.team())==2
        proof = dict(rides=rides,quest=quest,kind=kind,zone=zone,xp=reward,kills=kills,draws=draws,
                     pet=egg['id'],before=[egg['level'],egg['xp']],after=[trained['level'],trained['xp']])
        save(folder/'result.json',proof)
        print(proof,flush=True)
        return party.assets(snapshot(p))
    finally:
        g.events.close()
        g.levels.close()


def draft(p):
    market.panel(p)
    p.locator('#shop-open').click()
    p.locator('#shop-buy input[data-slot="0"][data-kind="8344"]').fill('1')
    assert p.locator('#buy-total').inner_text().startswith('20 GP')
    s = snapshot(p)
    shop = s['world']['game']['economy']['shop']
    assert shop['near'] and shop['quote'] and shop['quote'].startswith(str(shop['expires'])+'.')
    remaining = int(re.search(r'剩余 (\d+) 秒',p.locator('#shop-quote').inner_text())[1])
    assert abs(shop['expires']-time.time()*1000-remaining*1000)<3000, 'draft crossed pricing window'
    return shop


def reject(p,shop):
    s = snapshot(p)
    cmd = {k:s[k] for k in ('epoch','version','entry_generation')}
    cmd.update(asset_version=s['world']['game']['version'],request_id=secrets.token_hex(16),action='buy',
               npc=shop['npc'],quote=shop['quote'],price='20',lines=[dict(slot=0,qty=1,price='20')])
    assert probe(p,'game',cmd,409)['code']=='STALE_QUOTE'
    assert party.assets(snapshot(p))==party.assets(s)


def frozen_dom(cdp,cid):
    # DOM-domain inspection does not evaluate application JS in the suspended page.
    doc = cdp.send('DOM.getDocument',{'depth':0})['root']['nodeId']
    def node(selector):
        n = cdp.send('DOM.querySelector',dict(nodeId=doc,selector=selector))['nodeId']
        assert n,selector
        return n
    node('main[data-phase="online"]')
    node(f'#world[data-player="{cid}"]')
    total = cdp.send('DOM.getOuterHTML',dict(nodeId=node('#buy-total')))['outerHTML']
    assert '20 GP' in total
    return cdp.send('Page.getFrameTree')['frameTree']['frame']['loaderId']


RESOURCES = """hot=>performance.getEntriesByType('resource').filter(
    r=>new URL(r.name).origin===location.origin&&(!hot||r.transferSize===0&&r.decodedBodySize>0)
    ).map(r=>new URL(r.name).pathname)"""


def millis():
    return time.time_ns()//1000000


def freeze(p,cid,folder):
    prior = snapshot(p)
    delay = fresh_delay(millis(),prior['world']['game']['economy']['shop']['expires'])
    if delay is not None:
        # Obtain a new projection in the fresh pricing bucket, before drafting.
        assert prior['world']['player']['cell']==[91,110] and prior['world']['map']=='057'
        p.wait_for_timeout(delay)
        move(p,90,110)
        move(p,91,110)
        assert party.assets(snapshot(p))==party.assets(prior)
    shop = draft(p)
    assert 105000<=shop['expires']-millis()<=120000,'quote was not refreshed'
    cdp = p.context.new_cdp_session(p)
    cdp.send('Network.enable')
    cached,modified,requests = set(),set(),{}
    def observe_request(e):
        url = e['request']['url']
        if url.startswith(BASE+'/'):
            requests[e['requestId']] = (e['loaderId'],url.removeprefix(BASE).split('?')[0])
    cdp.on('Network.requestWillBeSent',observe_request)
    cdp.on('Network.requestServedFromCache',lambda e:cached.add(e['requestId']))
    cdp.on('Network.responseReceived',lambda e:cached.add(e['requestId']) if e['response'].get('fromDiskCache') else None)
    cdp.on('Network.responseReceivedExtraInfo',lambda e:modified.add(e['requestId']) if e['statusCode']==304 else None)
    earlier = set(p.evaluate(RESOURCES,False))
    other = p.context.new_page()
    observe(other)
    other.goto(ui.URL)
    ui.phase(other,'online')
    headers(other.timeline,OLD,200)
    assert ['post','/api/login'] not in other.timeline
    other.bring_to_front()
    assert p.evaluate('document.hidden') and other.evaluate('!document.hidden')
    loader = frozen_dom(cdp,cid)
    # Read only browser lifecycle and public lock indicators. No navigation or app calls.
    markers = {'11D:freeze','11D:resume','11D:locked','11D:unlocked'}
    p.on('console',lambda msg:p.timeline.append([msg.text]) if msg.text in markers else None)
    p.evaluate("""()=>{
      for (const type of ['freeze','resume']) document.addEventListener(type,e=>{
        if(e.isTrusted) console.info('11D:'+e.type);
      },{capture:true,once:true});
      // Console events can be lost at document teardown. Persist only three
      // booleans in this disposable tab, independently of app operation keys.
      const key='client11:pagehide:lock';
      if(sessionStorage.getItem(key)!==null)throw Error('stale lifecycle observation');
      window.addEventListener('pagehide',event=>{
        const busy=document.querySelector('main[inert][data-sync="waiting"]');
        const progress=document.getElementById('login-progress');
        sessionStorage.setItem(key,JSON.stringify([event.isTrusted,!!busy,
          !!progress&&progress.textContent.includes('内容已更新')]));
      },{capture:true,once:true});
    }""")
    frozen_at = millis()
    assert 0<shop['expires']-frozen_at<=120000
    p.timeline.append(['freeze'])
    cdp.send('Page.setWebLifecycleState',{'state':'frozen'})
    for _ in range(50):
        if ['11D:freeze'] in p.timeline:
            break
        other.wait_for_timeout(50)
    assert ['11D:freeze'] in p.timeline and frozen_dom(cdp,cid)==loader
    with other.expect_response(BASE+'/api/logout') as event:
        ui.logout(other)
    assert event.value.status==200 and event.value.json()['revoked']
    p.timeline.append(['sibling_logout',200])
    save(folder/'frozen.json',dict(sibling=other.timeline,old=p.timeline,loader=loader,draft_gp=20,
        expires_ms=shop['expires'],frozen_at_ms=frozen_at,remaining_ms=shop['expires']-frozen_at))
    assert frozen_dom(cdp,cid)==loader and ['11D:freeze'] in p.timeline
    # Keep the sibling open so closing the foreground tab cannot activate the frozen tab.
    return cdp,shop,earlier,loader,cached,modified,requests,frozen_at


def resume(p,frozen,cid,expected,folder):
    cdp,shop,earlier,loader,cached,modified,requests,frozen_at = frozen
    try:
        assert frozen_dom(cdp,cid)==loader
        with p.expect_event('framenavigated',predicate=lambda f:f==p.main_frame,timeout=45000):
            p.timeline.append(['resume'])
            cdp.send('Page.setWebLifecycleState',{'state':'active'})
            p.bring_to_front()
        ui.phase(p,'offline')
        assert p.url==ui.URL and not p.locator('#world[data-player]').is_visible()
        navigation = p.evaluate("()=>performance.getEntriesByType('navigation')[0].type")
        cause = transition(p.timeline,OLD,NEW,navigation)
        assert [e[0] for e in p.timeline if e[0].startswith('11D:')]==['11D:freeze','11D:resume']
        lock=p.evaluate("""()=>{const key='client11:pagehide:lock',flags=sessionStorage.getItem(key);
            sessionStorage.removeItem(key);return JSON.parse(flags)}""")
        save(folder/'pagehide.json',dict(trusted_inert_updated=lock))
        assert lock==[True,True,True]
        current = cdp.send('Page.getFrameTree')['frameTree']['frame']['loaderId']
        assert current!=loader
        p.content_id = NEW
        enter(p,expected=cid,epoch=3)
        assert client_assets(p)==(250,1) and party.assets(snapshot(p))==expected
        assert p.locator('#shop-buy input[data-slot="0"]').input_value() in ('','0')
        assert p.timeline.count(['post','/api/login'])==2 and p.timeline.count(['frame'])==2
        before = millis()
        assert before<shop['expires'],'quote already expired before cross-release probe'
        reject(p,shop)
        window = quote_window(shop['expires'],frozen_at,before,millis())
        ttl = window['after_reject_ms']
        cache = reused(earlier,current,requests,cached,modified,p.evaluate(RESOURCES,True))
        save(folder/'hot.json',dict(navigation=navigation,trigger=cause,from_loader=loader,to_loader=current,
            quote='STALE_QUOTE',remaining_ms=ttl,quote_window=window,process_key_rotated=True,manifest_only=False,
            sibling_logout=True,locked_before_pagehide=True,old_writes=0,explicit_logins=2,pet_count=250,**cache))
        ui.logout(p)
    finally:
        save(folder/'transition.json',p.timeline)
        p.context.close()


def expired(p,admin,folder):
    from .admin import click
    shop = draft(p)
    delay = max(0,shop['expires']-int(time.time()*1000))+1500
    p.wait_for_timeout(delay)
    assert p.locator('#buy-submit').is_disabled() and '报价过期' in p.locator('#shop-quote').inner_text()
    reject(p,shop)
    assert click(admin,'#confirm','confirm',409)['code']=='PREVIEW_EXPIRED'
    admin.context.close()
    market.panel(p,False)
    save(folder/'expired.json',dict(preview='PREVIEW_EXPIRED',quote='STALE_QUOTE',wait_ms=delay))


def refresh(p):
    start = len(p.timeline)
    prior = snapshot(p)
    now = party.refresh(p)
    part = p.timeline[start:]
    headers(part,NEW,200)
    assert ['post','/api/login'] not in part and prior['epoch']==now['epoch']
    return now


def trade(browser,a):
    b = page(browser)
    bid = enter(b,'B')
    before = [refresh(p) for p in (a,b)]
    assert party.wallet(party.assets(before[0]))>=1
    for p in (a,b):
        p.locator('#world[data-peers="1"]').wait_for()
        party.panel(p)
    party.click(a,f'#trade-body [data-action=invite][data-target="{bid}"]','trade')
    key = party.click(b,'#trade-accept','trade')['key']
    a.locator('#trade-gp').fill('1')
    assert party.click(a,'#trade-offer','trade')['offer']==dict(gp=1,items=[],pets=[])
    aid = before[0]['world']['player']['id']
    b.locator(f'#trade-body [data-side="{aid}"] b').filter(has_text='1 GP').wait_for()
    for p in (a,b):
        party.click(p,'#trade-lock','trade')
    first = party.click(a,'#trade-confirm','trade')
    b.locator(f'#trade-body [data-side="{aid}"]').filter(has_text='已最终确认').wait_for()
    second = party.click(b,'#trade-confirm','trade')
    result = {}
    for p,prior,cmd,delta,k in zip((a,b),before,[first,second],[-1,1],'AB',strict=True):
        p.locator('#trade-toggle[data-active=false]').wait_for()
        now = refresh(p)
        party.check_deal(prior,now,delta,cmd['request_id'],key)
        result[k] = party.assets(now)
        ui.logout(p)
        p.context.close()
    return result

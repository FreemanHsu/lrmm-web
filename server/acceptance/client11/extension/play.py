"""Controls perform all gameplay. Explicit API probes only read state and reject old quotes."""
import secrets
import time
from types import SimpleNamespace

from server.acceptance.client11.party import main as party
from server.acceptance.client11.lab import BASE, save
from server.acceptance.s8b.levels import snapshot, probe, travel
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


def page(browser):
    # Using a Playwright route disables Chrome's HTTP cache. Use the verified package's
    # same-origin CSP, a local-only browser configuration and passive CDP observation.
    ctx = browser.new_context(service_workers='block',viewport={'width':1440,'height':900})
    p = ctx.new_page()
    p.on('request',lambda r:ui.errors.append('unexpected destination') if not r.url.startswith(BASE+'/') else None)
    p.on('pageerror',lambda _:ui.errors.append('script error'))
    p.on('dialog',lambda d:d.accept() if d.message.startswith('最终确认本次交易？') else d.dismiss())
    p.set_default_timeout(20000)
    p.goto(ui.URL)
    ui.phase(p,'offline')
    return p


def enter(p,key='A',expected=None):
    idx = 'AB'.index(key)
    roles = ui.login(p,key)
    if expected is None:
        assert not roles
        cid = ui.create(p,idx)
    else:
        role, = roles
        assert role['name']==ui.NAMES[idx] and role['id']==expected
        cid = expected
    world.enter(p,ui.NAMES[idx],cid)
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


def play(p, folder, kind):
    original = kind==5
    zone,x,y,quest,reward = ('003',40,187,401,12) if original else ('001',55,188,901,9)
    folder.mkdir()
    g = Game(p,SimpleNamespace(start=time.monotonic(),active=0,phase=None),folder)
    try:
        world.screen(p).evaluate(DRAWS)
        if original:
            g.start()
        else:
            # 001 is not in 057's walking group. Station transfers require explicit confirmation.
            for dest in ('130','001'):
                travel(p,dest)
            start = time.monotonic()
            while campaign.level(p)<5:
                assert time.monotonic()-start<900 and not ui.errors
                g.hunt('001',55,183,113)
            g.field = None
        g.submit(quest)
        assert g.state(quest)==1
        assert all(int(r['kind'])!=kind for r in pets.roster(p))
        start = time.monotonic()
        while not any(int(r['kind'])==kind for r in pets.roster(p)):
            assert time.monotonic()-start<900 and not ui.errors and g.counts[kind]<25
            g.level = campaign.level(p)
            g.hunt(zone,x,y,kind)
        kills = g.counts[kind]
        draws = p.evaluate('k=>window.drawCount[k]',kind)
        assert draws>0 and 1<=kills<=25
        def find():
            return next(r for r in snapshot(p)['world']['game']['pets']['list'] if r['kind']==kind)
        egg = find()
        assert egg['place']=='pocket' and not egg.get('bound')
        p.locator('#pet-list').select_option(egg['id'])
        if not egg['hp']:
            g.cmd('pet-revive' if p.locator('#pet-revive').is_enabled() else 'pet-scroll')
        p.locator('#pet-list').select_option(egg['id'])
        p.locator('#pet-slot').fill('')
        g.cmd('pet-team')
        assert find()['place']=='team'
        # Train against other species so a second drop cannot stand in for this pet.
        for _ in range(45):
            if original:
                g.hunt('003',27,182,85,149,201,252)
            else:
                g.hunt('001',55,183,113)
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
                travel(p,dest)
        g.go('057',91,110)
        if original:
            # Ensure a single free team slot for the next release.
            assert len(g.team())==2
        proof = dict(quest=quest,kind=kind,zone=zone,xp=reward,kills=kills,draws=draws,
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
    assert shop['near'] and shop['quote']
    return shop


def reject(p,shop):
    s = snapshot(p)
    cmd = {k:s[k] for k in ('epoch','version','entry_generation')}
    cmd.update(asset_version=s['world']['game']['version'],request_id=secrets.token_hex(16),action='buy',
               npc=shop['npc'],quote=shop['quote'],price='20',lines=[dict(slot=0,qty=1,price='20')])
    assert probe(p,'game',cmd,409)['code']=='STALE_QUOTE'
    assert party.assets(snapshot(p))==party.assets(s)


def freeze(p):
    shop = draft(p)
    cdp = p.context.new_cdp_session(p)
    cdp.send('Network.enable')
    cached,not_modified,requests = set(),set(),{}
    cdp.on('Network.requestWillBeSent',lambda e:requests.update({e['requestId']:e['request']['url']}))
    cdp.on('Network.requestServedFromCache',lambda e:cached.add(e['requestId']))
    cdp.on('Network.responseReceivedExtraInfo',lambda e:not_modified.add(e['requestId']) if e['statusCode']==304 else None)
    # A sibling logs the shared owner out. Keep the reviewed 20 GP draft in
    # the original frozen document while the service is offline.
    other = p.context.new_page()
    other.goto(ui.URL)
    ui.phase(other,'online')
    cdp.send('Page.setWebLifecycleState',{'state':'frozen'})
    ui.logout(other)
    other.close()
    return cdp,shop,cached,not_modified,requests


def resume(p,frozen,cid,expected,folder):
    cdp,shop,cached,modified,requests = frozen
    cached.clear()
    modified.clear()
    cdp.send('Page.setWebLifecycleState',{'state':'active'})
    ui.phase(p,'offline')
    assert not p.locator('#world[data-player]').is_visible()
    p.goto(ui.URL)
    enter(p,expected=cid)
    assert client_assets(p)==(250,1) and party.assets(snapshot(p))==expected
    ttl = shop['expires']-int(time.time()*1000)
    assert ttl>0,'repeat with a fresh quote, the activation exceeded its original lifetime'
    reject(p,shop)
    hot = p.evaluate("""()=>performance.getEntriesByType('resource').filter(
        r=>r.transferSize===0 && r.decodedBodySize>0 && !r.name.includes('/api/')).map(r=>new URL(r.name).pathname)""")
    paths = {requests[k].removeprefix(BASE) for k in cached|modified if k in requests}
    assets = sorted(k for k in paths|set(hot) if k.endswith(('.js','.css','.png','.webp')))
    assert assets, 'no cache reuse or revalidation observed'
    save(folder/'hot.json',dict(old_tab_invalidated=True,quote='STALE_QUOTE',remaining_ms=ttl,
                                cache_hits=len(cached),revalidated=len(modified),hot=assets,pet_count=250))
    assert p.locator('#shop-buy input[data-slot="0"]').input_value() in ('','0')
    ui.logout(p)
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


def trade(browser,a):
    b = page(browser)
    bid = enter(b,'B')
    before = [party.refresh(p) for p in (a,b)]
    assert party.wallet(party.assets(before[0]))>=1
    for p in (a,b):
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
        now = party.refresh(p)
        party.check_deal(prior,now,delta,cmd['request_id'],key)
        result[k] = party.assets(now)
        ui.logout(p)
        p.context.close()
    return result

"""Resume the workshop owner after restart, transfer the crafted item and a wild pet."""
from server.acceptance.s7d import browser as trade
from server.acceptance.v010.workshop.main import (ui, world, battle, market, pets, current,
                                                   move, json, os)

def run(browser):
    a,b=[world.page(browser) for _ in range(2)]
    for p in (a,b):
        p.on('dialog',lambda d:d.accept())
    owner,=ui.login(a,'A')
    world.enter(a,owner['name'],owner['id'])
    report=json.loads(open(os.environ.pop('S1_WORK_REPORT')).read())
    game=current(a)
    assert game['version']==report['version']
    hat=game['economy']['gear']['helmet']
    assert hat['kind']==230 and hat['upgrade']==report['upgrade'] and not hat.get('bound')
    mix,= [r for r in game['pets']['list'] if r['kind']==53]
    assert mix.get('bound') and mix.get('iv',0)==report['iv']
    wild=next(r for r in game['pets']['list'] if not r.get('bound') and not r.get('gear',{}).get('kind'))
    uid=wild['id']
    if wild['place']=='team':
        a.locator('#pet-slot').fill('')
        pets.pet(a,uid,'pocket')
    market.panel(a)
    battle.command(a,'unequip-helmet')
    a.locator('#shop-open').click()
    line=a.locator('#shop-sell input[data-id="'+hat['id']+'"]')
    upgrade='+'+str(hat['upgrade'])
    assert upgrade in line.get_attribute('aria-label')
    line.fill('1')
    a.locator('#sell-submit').click()
    a.locator('#sell-cancel').wait_for()
    assert upgrade in a.locator('#sale-details').inner_text()
    ui.shot(a,'keep')
    a.locator('#sell-cancel').click()
    assert market.count(a,230)==1
    market.panel(a,False)
    chars=ui.login(b,'B')
    if not chars:
        cid=ui.create(b,2)
        world.enter(b,ui.NAMES[2],cid)
    else:
        world.enter(b,chars[0]['name'],chars[0]['id'])
    for p in (a,b):
        move(p,91,110)
        trade.open_trade(p)
    trade.submit(a,'invite',world.state(b)['player'])
    trade.submit(b,'accept')
    initial=trade.synchronized(a,b)
    assert a.locator(f'#trade-pets input[data-id="{mix["id"]}"]').is_disabled()
    trade.quote(a,3,[(hat['id'],1)],[uid])
    trade.synchronized(a,b)
    for p in (a,b):
        text=p.locator('#trade-body > .trade-sides').inner_text()
        assert '+'+str(hat['upgrade']) in text and '成长 '+str(wild.get('iv',0))+'%' in text
        trade.submit(p,'lock')
        trade.synchronized(a,b)
    ui.shot(b,'review')
    trade.submit(a,'confirm')
    trade.synchronized(a,b)
    trade.submit(b,'confirm')
    assert trade.receipt(a,initial['id'])==trade.receipt(b,initial['id'])
    receiver=current(b)
    assert market.gold(b)==3
    assert not any(r['id']==uid for r in current(a)['pets']['list'])
    got,=[r for r in receiver['pets']['list'] if r['id']==uid]
    assert all(got.get(k)==wild.get(k) for k in ('kind','level','iv','bonus','xp'))
    item,=[r for r in receiver['bag'] if r['kind']==230]
    assert item['upgrade']==hat['upgrade'] and item['id']==hat['id']
    assert any(r['kind']==wild['kind'] for r in receiver['pets']['dex']['pets'])
    for p in (a,b):
        p.locator('#trade-close').click()
        ui.logout(p)
    assert not ui.errors
    out=dict(pass_trade=True,recipient_version=receiver['version'],kind=wild['kind'],iv=wild.get('iv',0),upgrade=hat['upgrade'])
    print(out,flush=True)
    (ui.ART/'trade.json').write_text(json.dumps(out)+'\n')

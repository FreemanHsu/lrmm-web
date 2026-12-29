"""Two real traders. Keep the timed ticket distinct from trade and storage slots."""
from tests.e2e.items import exchange
from tests.e2e.items.controls import (
    available, bag, charge, count, event, petmap, reject, rendered, select_item,
    social, stable, stack, stacks, state, ui, world,
)
from tests.e2e.trade import browser as trade
from tests.e2e.windows import dismiss, walk_to


def valid_pass(p, uid, *, stage):
    w = state(p)
    zone = {'caught':'023', 'before':'057', 'restored':'057'}[stage]
    assert w['map'] == w['player']['map'] == zone
    item = stack(w,8178,True)
    assert item['id'] == uid and item['qty'] == 1 and not stacks(w,8178,vault=True)
    assert w['game']['economy']['items']['8178']['no_trade']
    end = item['expires_at']
    assert 0 < end-w['game']['economy']['now_ms'] <= 86400000
    text = select_item(p,uid)
    assert '剩余' in text and '到期' in text and '不可出售' in text
    assert p.locator('#item-expire').is_hidden()
    reject(p,'NOT_EXPIRED',action='expire_item',target=uid,confirm=True)
    ui.shot(p,f'ticket-{zone}-{stage}')
    event('ticket inspected', stage=stage, zone=zone, uid=uid,
          expires=end, now=w['game']['economy']['now_ms'])
    dismiss(p)
    return end


def prohibited(p, current, is_owner, wild=None):
    w = state(p)
    for kind in [4368,8115,8593,3316]+([8178] if is_owner else []):
        uid = stack(w,kind,True)['id']
        entry = p.locator(f'#trade-items input[data-id="{uid}"]')
        assert entry.is_disabled()
        label = entry.locator('..').inner_text()
        assert any(word in label for word in ('已绑定','禁止交易','任务专属')), (kind,label)
        trade.denied(p,current,'offer',{'BOUND_ASSET'},
                     offer=dict(gp=0,items=[dict(id=uid,qty=1)],pets=[]))
    if wild:
        assert p.locator(f'#trade-pets input[data-id="{wild}"]').is_disabled()
        trade.denied(p,current,'offer',{'BOUND_ASSET'},offer=dict(gp=0,items=[],pets=[wild]))
    excess = available(w)+1
    p.locator('#trade-gp').fill(str(excess))
    assert p.locator('#trade-offer').is_disabled()
    trade.denied(p,current,'offer',{'INSUFFICIENT_GOLD'},offer=dict(gp=excess,items=[],pets=[]))
    p.locator('#trade-gp').fill('0')
    assert stable(w) == stable(state(p))


def no_space(a,b):
    """Y holds the same free kind below its cap; trade still requires a new slot."""
    before = [stable(state(p)) for p in (a,b)]
    full = state(b)
    assert len(bag(full)) == 80 and stack(full,4368,False)['qty'] == 1
    for p in (a,b):
        trade.open_trade(p)
    trade.submit(a,'invite',world.state(b)['player'])
    trade.submit(b,'accept')
    trade.synchronized(a,b)
    trade.quote(a,3,[(stack(state(a),4368,False)['id'],1)],[])
    trade.synchronized(a,b)
    trade.quote(b,1,[],[])
    current = trade.synchronized(a,b)
    assert b.locator('#trade-lock').is_disabled()
    assert '接收容量不足' in b.locator('#trade-panel').inner_text()
    ui.shot(b,'trade-full')
    # The sender has room. Go must still reject the recipient's overflow.
    with a.expect_response(ui.BASE+'/api/trade') as response:
        a.locator('#trade-lock').click()
    r = response.value
    body = r.request.post_data_json
    assert body['action']=='lock' and body['key']==current['id'] and body['trade_version']==current['revision']
    assert r.status == 409 and r.json() == dict(code='FULL',committed=False)
    assert trade.synchronized(a,b)['sides'] == current['sides']
    trade.submit(b,'cancel')
    for p in (a,b):
        p.locator('#trade-body > .trade-sides').wait_for(state='detached')
        assert social.view(p)['trade']['phase'] == 'idle'
        p.locator('#trade-close').click()
    assert before == [stable(state(p)) for p in (a,b)]
    event('trade overflow refused', reason='FULL', no_merge=True)


def transfer(pages, owner, natural):
    a,b = pages
    wa,wb = before = [state(p) for p in pages]
    aid,bid = [w['player']['id'] for w in before]
    send, receive = stack(wa,4368,False), stack(wb,4376,False)
    existing, bottle = stack(wb,4368,False), stack(wa,4367,False)
    assert bottle['id'] == natural[4367] and (send['qty'],receive['qty'],bottle['qty']) == (2,1,1)
    assert stack(wa,4375,False)['id'] == natural[4375]

    def inspect(stage, current):
        if stage == 'open':
            prohibited(a,current,owner is a,natural[100085])
            prohibited(b,current,owner is b)
        assert [stable(w) for w in before] == [stable(state(p)) for p in pages]
        if stage == 'locked':
            ui.shot(a,'quote-locked')

    final = []
    def outgoing(request):
        if request.url == ui.BASE+'/api/trade' and request.post_data_json['action'] == 'confirm':
            final.append(request.post_data_json)
    b.on('request',outgoing)
    try:
        receipt = trade.trade(a,b,a_items=[(send['id'],1),(bottle['id'],1)],
                              b_items=[(receive['id'],1)],inspect=inspect)
    finally:
        b.remove_listener('request',outgoing)
    assert len(final) == 1
    assert social.probe(b,'trade',final[0]) == dict(request_id=final[0]['request_id'],replayed=True)
    for p,w in zip(pages,before):
        rendered(p,w['game']['version']+1)

    aa,bb = [state(p) for p in pages]
    cand, = [r for r in stacks(bb,4368,False) if r['id'] != existing['id']]
    assert cand['id'] not in set(bag(wa)) | set(bag(wb))
    # Rebuild destinations in the same order as the signed order. Existing
    # stacks stay put: receiving a transferable bottle never merges them.
    a_items, b_items = bag(wa), bag(wb)
    a_items[send['id']] = dict(send,qty=1)
    del a_items[bottle['id']], b_items[receive['id']]
    def next_slot(rows):
        return min(set(range(80))-{r['slot'] for r in rows.values()})
    a_items[receive['id']] = dict(receive,slot=next_slot(a_items))
    sent, = [side for side in receipt['sides'] if side['character_id']==aid]
    for row in sent['items']:
        value = dict(send,id=cand['id'],qty=1) if row['id']==send['id'] else bottle
        b_items[value['id']] = dict(value,slot=next_slot(b_items))
    assert a_items == bag(aa) and b_items == bag(bb)
    assert bag(bb)[existing['id']] == existing and len(stacks(bb,4368,False)) == 2
    for old,new,delta in [(wa,aa,-2),(wb,bb,2)]:
        assert bag(old,vault=True)==bag(new,vault=True) and petmap(old)==petmap(new)
        assert old['game']['version']+1 == new['game']['version']
        charge(old,new,new['game'],delta,0)
    event('barter', receipt=receipt['id'], actors=[aid,bid],
          versions=[aa['game']['version'],bb['game']['version']], old_stack=existing['id'],
          split=[send['id'],cand['id']], forward=bottle['id'], back=receive['id'])
    return receipt


def exchange_items(pages, owner, ticket, natural):
    a,b = pages
    assert stack(state(owner),8178,True)['id'] == ticket
    exchange.refuse_sale(owner,[8178,3316,8115,8593])
    exchange.buy(a,{66:2},bound=False)
    exchange.buy(b,{66:1,71:1},bound=False)
    for p in pages:
        exchange.mismatch(p)
        walk_to(p,(91,110))
        dismiss(p)
        world.wait(p,peers=1)
    exchange.full(b)
    no_space(a,b)
    exchange.compact(b)
    return transfer(pages,owner,natural)


def park_ticket(p, ticket, expires):
    assert valid_pass(p,ticket,stage='before') == expires
    with p.expect_response(lambda r:r.url == ui.BASE+'/api/npc'
                           and r.request.post_data_json['action']=='choose') as contact:
        exchange.warehouse(p)
    revision = contact.value.json()['revision']
    assert exchange.store(p,ticket,1) == ticket
    reject(p,'NOT_EXPIRED',action='expire_item',target=ticket,confirm=True,contact_revision=revision)
    assert exchange.store(p,ticket,1,take=True) == ticket
    assert bag(state(p))[ticket]['expires_at'] == expires
    assert exchange.store(p,ticket,1) == ticket
    w = state(p)
    assert not count(w,8178) and bag(w,vault=True)[ticket]['expires_at'] == expires
    ui.shot(p,'ticket-parked')
    dismiss(p)
    reject(p,'NPC_REQUIRED',action='expire_item',target=ticket,confirm=True)
    event('parked pass', uid=ticket, expires=expires, now=w['game']['economy']['now_ms'])


def recover(pages, owner, ticket, expires, receipt):
    for p in pages:
        assert trade.receipt(p,receipt['id']) == receipt
        p.locator('#trade-close').click()
    w = state(owner)
    assert bag(w,vault=True)[ticket]['expires_at'] == expires and not count(w,8178)
    parked, = [e for e in world.events if e['action']=='parked pass']
    assert parked['now'] < w['game']['economy']['now_ms'] < expires
    exchange.warehouse(owner)
    assert exchange.store(owner,ticket,1,take=True) == ticket
    dismiss(owner)
    assert valid_pass(owner,ticket,stage='restored') == expires
    stages = [e for e in world.events if e['action']=='ticket inspected']
    assert [e['stage'] for e in stages] == ['caught','before','restored']
    assert all(e['uid']==ticket and e['expires']==expires for e in stages)
    assert stages[0]['now'] < stages[1]['now'] < parked['now'] < stages[2]['now']
    event('same pass after restart', uid=ticket, expires=expires)

"""S18D. Two fresh heroes, standard field rolls, no prepared assets or teleports."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[3]
# Map, number of homes, level, XP, paid GP, exact slots, wanted drop, search limit.
LOW = [[4367, 8], [4375, 4]]
ROUTES = {
    2: ('003', 30, 1, 1, 10, LOW, 100002, 15),
    85: ('003', 20, 3, 2, 14, LOW, 100085, 15),
    153: ('023', 12, 9, 17, 26, [[8344, 10], *LOW, [170, 5]], 170, 140),
    125: ('023', 20, 9, 17, 26, [[8344, 10], *LOW, [8178, 3]], 8178, 225),
}
# Speaker, foot, approach, destination, arrival, layer, branch, item and fee.
PASSAGES = {
    '057': (229, (162,96), (162,94), '060', (69,79), 253, 2, 170, 500),
    '060': (231, (75,74), (73,74), '057', (156,101), 253, 2, 170, 500),
    '113': (300, (63,41), (64,42), '116', (209,120), 254, 22, 8178, 0),
}


def check_menu(src, menu):
    npc, foot, approach, dest, arrival, layer, choice, kind, fee = PASSAGES[src]
    assert menu['id'] == npc and tuple(menu['foot']) == foot
    assert tuple(menu['point']) == (foot if kind == 8178 else approach)
    assert (menu['item'],menu['cost']) == (kind,fee)
    d, = [v for v in menu['choices'] if v['map'] == dest]
    assert (tuple(d['cell']),d['layer'],d['choice']) == (arrival,layer,choice)


def sources(catalog):
    for src in PASSAGES:
        check_menu(src,catalog['passages'][src])
    pets = catalog['companions']
    assert pets['mix_book'] == dict(attempt=1, item=3316, percent=130)
    assert [2,85,53,0,0,100] in pets['recipes']
    assert pets['cores']['2'] == pets['cores']['85'] == [80,15]
    sites = {}
    for kind,(zone, homes, level, xp, gp, drops, _, _) in ROUTES.items():
        cells = []
        for row in catalog['encounters']:
            if (row['Zone'],row['Kind']) != (zone,kind):
                continue
            assert (row['Level'],row['XP'],2*row['GP'],row['Drops']) == (level,xp,gp,drops)
            cells.append(tuple(row['Cell']))
        assert len(set(cells)) == len(cells) == homes
        sites[zone,kind] = cells
    return sites


def find(p, sites, seen, kind, *, free=0):
    # The town itinerary also hunts on this exact field table. Keep the
    # offline catalogue helpers importable without opening a browser.
    from tests.e2e.items import field
    from tests.e2e.items.browser import strength
    from tests.e2e.items.controls import (
        available, bag, battle, cash, event, petmap, stack, state, world,
    )
    from tests.e2e.windows import dismiss

    zone, _, _, _, gp, _, wanted, limit = ROUTES[kind]
    item = None
    for n in range(1,limit+1):
        event('attempt',zone=zone,kind=kind,n=n,budget=limit)
        strength(p)
        dismiss(p)
        hp, cap = battle.health(p)
        if hp*5 < cap*4:
            battle.rest(p)
        enemy = field.locate([p],sites,zone,kind)
        field.lock(p,kind,enemy,'all')
        old = state(p)
        cid = old['player']['id']
        assert old['map'] == zone and not old['game']['auto'] and not old['game']['rest']
        assert not any(pet['place']=='team' for pet in petmap(old).values())
        assert not {d['id'] for d in old['drops']}-seen
        order = field.attack(p,kind,enemy,'all')
        field.watch([p],kind,enemy,zone,'all',[p])
        new = state(p)
        assert new['map'] == zone and new['player']['id'] == cid
        assert cash(new) == (cash(old)[0]+gp,cash(old)[1])
        assert bag(new) == bag(old) and set(petmap(new)) == set(petmap(old))
        xp = int(new['player']['experience'])-int(old['player']['experience'])
        assert xp > 0
        ground = field.new_drops([p],{p:new},seen)
        event('journey hunt',cid=cid,zone=zone,kind=kind,n=n,kill=enemy,
              order=order,xp=xp,gp=gp,ground=ground,version=new['game']['version'])
        fight = world.events[-1]
        targets = field.by_kind(fight,wanted)
        assert len(targets) <= 1
        if targets and not item:
            item = field.collect(p,fight,targets[0],replay=True)
            if wanted > 100000:
                assert not petmap(state(p))[item].get('bound')
            else:
                assert stack(state(p),wanted,wanted==8178)['id'] == item
        if item and available(new) >= free:
            return item
    raise AssertionError(('natural drops or GP insufficient',zone,kind,wanted,limit,item,free))


def contact(p, action):
    return p.expect_response(lambda r: r.url == ui.BASE+'/api/npc'
                             and r.request.post_data_json['action'] == action)


def assistant(p):
    with contact(p,'choose') as chosen:
        walk_to(p,(119,110))
        talk(p,'assistant',(119,108),'pet')
    assert chosen.value.status == 200
    return chosen.value.json()['revision']


def wake(p, main, sub):
    assert available(state(p)) >= 210
    rev = assistant(p)
    for uid in (main,sub):
        w = state(p)
        assert petmap(w)[uid]['petrified'] and not petmap(w)[uid].get('bound')
        p.locator('#pet-list').select_option(uid)
        receipt = submit(p,'pet-revive',action='pet_revive',target=uid,price='30',
                         contact_revision=rev,replay=True)
        now = state(p)
        charge(w,now,receipt,-30,0)
        awake = petmap(now)[uid]
        assert awake['hp'] > 0 and not awake.get('petrified') and not awake.get('bound')
        assert bag(w) == bag(now)
        event('journey wake',cid=w['player']['id'],pet=uid,version=receipt['version'])
    return rev


def read_pair(p):
    # Possessing both species also reveals the pair. Read before either pickup.
    rev = assistant(p)
    assert not state(p)['game']['pets']['books'][0]['read']
    p.locator('#pet-books').click()
    p.locator('#dex-volumes').select_option('0')
    submit(p,'dex-read',action='pet_read',target='0',contact_revision=rev)
    assert state(p)['game']['pets']['books'][0]['read']
    dismiss(p)


def mix(p, main, sub):
    rev = wake(p,main,sub)
    book = stack(state(p),3316,True)['id']
    for turn in (1,2,3):
        w = state(p)
        parents = petmap(w)
        assert set(parents) == {main,sub}
        assert (parents[main]['kind'],parents[sub]['kind']) == (2,85)
        assert all(not pet.get('bound') for pet in parents.values())
        q, = [r for r in w['game']['pets']['previews'] if (r['main'],r['sub']) == (main,sub)]
        fee = 100 if turn == 1 else 25
        assert q['kind'] == 53 and q['allowed'] and q['cost'] == fee
        assert q['prior_bound'] == q['bound'] == (turn > 1)
        assert q['guaranteed'] == (turn == 3) and q['misses'] == turn-1
        p.locator('#pet-main').select_option(main)
        p.locator('#pet-sub').select_option(sub)
        request = dict(action='pet_mix',target=main,other=sub,price=str(fee),
                       confirm=True,contact_revision=rev)
        if turn == 1:
            assert (q['rate_bp'],q['book_rate_bp']) == (4000,5200)
            request.update(key=book,amount=5200)
            with preview(p,'book preview then cancel'):
                p.locator('#pet-book').select_option(book)
                p.locator('#pet-mix').click()
                text = p.locator('#pet-review-detail').inner_text()
                for phrase in ('成功率 52%', '原成功率 40%', '成功或失败均消耗书', '产物绑定'):
                    assert phrase in text, text
                ui.shot(p,'book-cancel')
                p.locator('#pet-cancel').click()
            reject(p,'STALE_QUOTE',**dict(request,amount=4000))
            p.locator('#pet-book').select_option(book)
        else:
            assert not q['book_rate_bp'] and count(w,3316) == 0
            request['amount'] = q['rate_bp']
            reject(p,'MIX_BOOK_UNAVAILABLE',**dict(request,key=book))
        p.locator('#pet-mix').click()
        assert '产物绑定' in p.locator('#pet-review-detail').inner_text()
        ui.shot(p,f'book-attempt-{turn}')
        receipt = submit(p,'pet-confirm',replay=True,lost=turn==1,**request)
        now = state(p)
        charge(w,now,receipt,-fee,0)
        expected = bag(w)
        if turn == 1:
            assert expected.pop(book)['qty'] == 1
        assert bag(now) == expected and not count(now,3316)
        current = petmap(now)
        product = set(current)-set(parents)
        event('journey fusion',cid=w['player']['id'],main=main,sub=sub,book=book,turn=turn,
              price=fee,rate=request['amount'],success=bool(product),version=receipt['version'],
              result=receipt['result'])
        if product:
            pet, = current.values()
            assert pet['bound'] and pet['kind'] == 53 and pet['place'] == 'pocket'
            assert pet['slot'] == parents[main]['slot']
            ui.shot(p,'bound-product')
            dismiss(p)
            return pet['id']
        assert current == parents and turn < 3
    raise AssertionError('guaranteed attempt failed')


def offer(p, src, uid, *, stored=False):
    npc, foot, approach, dest, _, _, _, kind, fee = PASSAGES[src]
    dismiss(p)
    walk_to(p,approach)
    dismiss(p)
    w = state(p)
    menu = w['game']['passage']
    key = f'passage:{npc}'
    assert w['map'] == src and menu['near'] and menu['target'] == key
    check_menu(src,menu)
    item = stack(w,kind,kind==8178,vault=stored)
    assert item['id'] == uid and item['qty'] == 1
    branch = 'to:'+dest
    p.wait_for_timeout(160)
    canvas = p.locator('#world')
    for offset in ((0,-30),(0,-24),(0,-36),(-5,-28),(5,-28)):
        point = canvas_point(p,foot,offset)
        canvas.hover(position=point)
        p.wait_for_timeout(100)
        if canvas.evaluate("c=>c.style.cursor==='pointer'"):
            break
    else:
        raise AssertionError(('no clickable NPC pixel',src,npc,foot))
    with contact(p,'open') as opened:
        canvas.click(position=point)
    assert opened.value.status == 200 and opened.value.json()['target'] == key
    option = p.locator(f'#window-npc button[data-target="{key}"][data-branch="{branch}"]')
    with contact(p,'choose') as chosen:
        option.click()
    row = chosen.value.json()
    assert chosen.value.status == 200 and row['target'] == key and row['branch'] == branch
    assert row['near'] and row['revision'] > opened.value.json()['revision'] > 0
    p.locator('#passage-cancel').wait_for()
    text = p.locator('#npc-text').inner_text()
    depart = p.locator('#passage-submit')
    if stored:
        assert not depart.count() and '背包里没有传送戒指' in text and '仓库中有一件，请先取出' in text
    else:
        assert depart.is_enabled() and f'({dest})' in text and f"背包第 {item['slot']+1} 格" in text
        assert ('支付 500 GP，保留戒指。' if fee else '不收费，保留通行证。') in text
    return dict(action='passage',npc=key,target=dest,key=uid,price=str(fee),
                contact_revision=row['revision'],confirm=True)


def cancel(p):
    with contact(p,'close') as closed:
        p.locator('#passage-cancel').click()
    assert closed.value.status == 200 and closed.value.json() == {'closed':True}
    p.locator('#window-npc').wait_for(state='hidden')


def stow_ring(p, uid):
    counter(p,'storage')
    assert exchange.store(p,uid,1) == uid
    dismiss(p)
    walk_to(p,PASSAGES['057'][2])
    with preview(p,'ring in warehouse'):
        request = offer(p,'057',uid,stored=True)
        ui.shot(p,'ring-in-warehouse')
        cancel(p)
    request = offer(p,'057',uid,stored=True)
    reject(p,'RING_REQUIRED',**request)
    cancel(p)
    counter(p,'storage')
    assert exchange.store(p,uid,1,take=True) == uid
    dismiss(p)


def arrival(p, dest, cell, layer):
    world.wait(p,map=dest,cell='%d,%d'%cell,layer=str(layer),moving='false')
    s = snapshot(p)
    pl = s['world']['player']
    assert (pl['map'],tuple(pl['cell']),pl['entry_layer']) == (dest,cell,layer)
    return s


def passage(p, src, uid):
    _, _, approach, dest, cell, layer, _, kind, fee = PASSAGES[src]
    dismiss(p)
    walk_to(p,approach)
    with preview(p,'cancel journey from '+src):
        old = offer(p,src,uid)
        ui.shot(p,'offer-'+src)
        cancel(p)
    reject(p,'STALE_NPC',**old)
    req = offer(p,src,uid)
    assert req['contact_revision'] > old['contact_revision']
    reject(p,'PRICE_CHANGED',**dict(req,price=str(fee+1)))
    reject(p,'CONFIRM_PASSAGE',**dict(req,confirm=False))
    before = snapshot(p)
    w = before['world']
    if kind == 8178:
        assert bag(w)[uid]['expires_at'] > w['game']['economy']['now_ms']
    rec = submit(p,'passage-submit',replay=True,lost=src=='057',**req)
    after = arrival(p,dest,cell,layer)
    assert not p.locator('#npc-text').text_content() and not p.locator('#npc-options button').count()
    assert after['entry_generation'] == before['entry_generation']+1
    now = after['world']
    charge(w,now,rec,-fee,-min(fee,cash(w)[1]) if available(w)<fee else 0)
    assert bag(now) == bag(w) and bag(now,vault=True) == bag(w,vault=True)
    assert petmap(now) == petmap(w)
    assert f'抵达 {dest} ' in rec['result'] and f'旅费 {fee} GP，保留' in rec['result']
    event('journey passage',cid=w['player']['id'],origin=src,destination=dest,item=uid,
          kind=kind,fee=fee,cell=list(cell),layer=layer,version=rec['version'],result=rec['result'])
    ui.shot(p,'arrival-'+dest)


def ruins(pages, uid):
    p = pages[1]
    ticket = stack(state(p),8178,True)
    assert ticket['id'] == uid
    g = SimpleNamespace(mark=event,pages=pages,pending_routes={})
    for ride in range(1,7):
        station(p)
        p.locator('#travel-list').select_option('111')
        w = state(p)
        assert w['map'] == '057' and stack(w,8178,True) == ticket
        receipt = submit(p,'travel-submit',action='travel',target='111',price='40')
        now = arrival(p,'111',(131,114),254)['world']
        charge(w,now,receipt,-40,-min(40,cash(w)[1]))
        event('journey station',cid=w['player']['id'],ride=ride,version=receipt['version'])
        field.travel([p],'113')
        arrival(p,'113',(123,226),151)
        try:
            safe_walk.approach(g,p,'113',PASSAGES['113'][2],landing=True)
        except AssertionError as exc:
            if exc.args != (('unexpected return','113','057',(91,110)),):
                raise
            row = explore.record_revival(g,p,'113','116')
            assert row['fee'] == 30 and row['gold'] == cash(now)[0]-30
            assert stack(state(p),8178,True) == ticket
            continue
        passage(p,'113',uid)
        assert stack(state(p),8178,True) == ticket
        medicine.home(p)
        return
    raise AssertionError('113 patrols prevented six genuine attempts to reach #300')


def verify_fights(events, deaths, ledger):
    fights = {e['kill']: e for e in events if e['action'] == 'journey hunt'}
    picks = {e['drop']: e for e in events if e['action'] == 'claimed'}
    assert len(fights) == sum(e['action']=='journey hunt' for e in events)
    assert len(fights) == len(deaths) == len({d['id'] for d in deaths})
    assert len(picks) == sum(e['action']=='claimed' for e in events) == 4
    assert {e['kind'] for e in picks.values()} == {170,8178,100002,100085}
    assert {e['kind'] for e in fights.values()} == set(ROUTES)
    seen = set()
    for d in deaths:
        f = fights[d['id']]
        cid, kind = f['cid'], f['kind']
        zone, _, _, _, paid, slots, _, _ = ROUTES[kind]
        s, = d['shares']
        assert d['killer'] == cid == str(s['character_id'])
        assert s['members'] == [cid] and s['species'] == kind and s['kill_id'] == f['kill']
        assert d['version'] == s['version'] == f['version'] >= f['order']
        assert not s['forfeit_gp'] and not s['forfeit_xp'] and not s['pet_xp']
        assert s['gp'] == s['base_gp'] == f['gp'] == paid and s['hero_xp'] == s['base_xp'] == f['xp']
        assert not s['team_id'] and not s['team_version'] and not s['share_cursor']
        drops = d['drops']
        assert len(drops) == len({r['kind'] for r in drops}) == len(f['ground'])
        assert d['picks'] == sum(bool(r['picked']) for r in drops)
        assert d['unclaimed'] == sum(r['ground'] for r in drops)
        allowed = {k for k,_ in slots} | {100000+kind}
        for r in drops:
            uid, value, at = r['drop_id'], r['kind'], s['settled_at']
            assert uid and uid not in seen and r['kill_id'] == d['id']
            seen.add(uid)
            assert r['zone'] == f['zone'] == zone and str(r['owner_id']) == cid
            assert value in allowed and r['qty'] == 1 and r['expires'] == at+120000
            assert r['protected_until'] == at+(120000 if value > 100000 else 30000)
            assert f['ground'][uid] == dict(owner=cid,kind=value,qty=1,cell=[r['x'],r['y']],
                                             protected=r['protected_until'],expires=r['expires'])
            assert bool(r['picked']) == (uid in picks)
            if uid in picks:
                assert picks[uid]['cid'] == cid
                checks.verify_pick(r,picks[uid],ledger)
            else:
                assert r['ground'] or r['expires'] <= d['read_at']
    assert set(picks) <= seen
    return {e['kind']:e['item'] for e in picks.values()}


def verify_book(row, attempts, owned):
    assert 1 <= len(attempts) <= 3 and attempts[-1]['success']
    assert not any(e['success'] for e in attempts[:-1])
    assert len(row['techniques']) == len(attempts)
    for n,e in enumerate(attempts,1):
        v = e['version']
        assert e['turn'] == n and e['price'] == (100 if n == 1 else 25)
        assert (e['main'],e['sub']) == (owned[100002],owned[100085])
        assert dict(row['operations'])[v] == e['result']
        assert ('合成成功' if e['success'] else '合成失败') in e['result']
        assert ('消耗合成之书 ×1' in e['result']) == (n == 1)
        tech = row['techniques'][n-1]
        assert tech['version'] == v
        assert sum(tech['after'].values()) == n+int(e['success'])
        items = [r for r in row['items'] if r['version']==v]
        if n == 1:
            assert e['rate'] == 5200
            book, = items
            assert book['item_id'] == e['book'] and book['current_state'] is None
            old = book['prior']
            assert old['kind'] == 3316 and old['qty'] == 1 and old['bound'] and old['place']=='bag'
        else:
            assert not items
        pets = [p for p in row['pets'] if p['version']==v]
        if not e['success']:
            assert not pets
            continue
        assert len(pets) == 3
        assert {p['pet_id'] for p in pets if p['current_state'] is None} == {e['main'],e['sub']}
        assert not any(p['prior'].get('bound') for p in pets if p['prior'])
        product, = [p['current_state'] for p in pets if not p['prior']]
        assert product['kind'] == 53 and product['bound'] and product['place'] == 'pocket'


def verify(events, ids, ledger, deaths, books):
    def select(action):
        return [e for e in events if e['action']==action]
    owned = verify_fights(events,deaths,ledger)
    a,b = ids
    passes = select('journey passage')
    assert [(e['cid'],e['origin'],e['destination'],e['item'],e['fee']) for e in passes] == [
        (a,'057','060',owned[170],500), (a,'060','057',owned[170],500),
        (b,'113','116',owned[8178],0)]
    wakes = select('journey wake')
    assert [(e['cid'],e['pet']) for e in wakes] == [(b,owned[100002]),(b,owned[100085])]
    fused = select('journey fusion')
    verify_book(ledger[b],fused,owned)
    rides = select('journey station')
    observed = select('field revival')
    assert 1 <= len(rides) == len(observed)+1 <= 6
    assert all(e['seat']==1 and e['origin']=='113' and e['dest']=='116' for e in observed)
    for i,e in enumerate(observed):
        assert rides[i]['version'] < e['version'] < rides[i+1]['version']
    assert rides[-1]['version'] < passes[-1]['version']
    for e in select('consumed'):
        checks.verify_consumed(ledger,e)
    assert [(e['cid'],e['kind']) for e in select('consumed')] == [(a,8593)]+[(b,8593)]*3
    assert [e['origin'] for e in select('return')] == ['023','003','023','116']
    for i,cid in enumerate(ids):
        row = ledger[cid]
        deaths_here = [d for d in deaths if d['killer']==cid]
        assert row['kills'] == len(deaths_here)
        assert row['picks'] == (3 if i else 1)
        assert int(row['experience']) == sum(d['shares'][0]['hero_xp'] for d in deaths_here)
        revivals.verify_revivals(row,[e for e in observed if e['seat']==i],books[cid])
        adventures = [r for r in row['adventure'] if r['reason'] in ('passage','travel')]
        expected = [('travel','057','111',131,114,e['version']) for e in rides if e['cid']==cid]
        expected.extend(('passage',e['origin'],e['destination'],*e['cell'],e['version'])
                        for e in passes if e['cid']==cid)
        assert [(r['reason'],r['origin'],r['destination'],r['cell_x'],r['cell_y'],r['version'])
                for r in adventures] == expected
        for e in passes:
            if e['cid']==cid:
                assert dict(row['operations'])[e['version']] == e['result']
                assert all(r['version']!=e['version'] for r in row['items'])
        grant, = [v for v,k in row['rewards'] if k=='gold']
        assert {k for _,k in row['rewards']} >= {'gold','supplies','equipment','expedition'}
        deltas = {grant:1000}
        for d in deaths_here:
            deltas[d['version']] = d['shares'][0]['gp']
        for e in observed:
            if e['seat']==i:
                deltas[e['version']] = -e['fee']
        gp = {r['version']:r for r in row['gp']}
        charges = [e for e in select('charge') if e['cid']==cid]
        charged = {e['version']:e['delta'] for e in charges}
        expected = {e['version']:-e['fee'] for e in passes if e['cid']==cid}
        if i:
            expected.update({e['version']:-30 for e in wakes})
            expected.update({e['version']:-e['price'] for e in fused})
            expected.update({e['version']:-40 for e in rides})
        assert len(charged)==len(charges) and charged==expected
        for e in charges:
            v = e['version']
            assert v not in deltas
            if not e['delta']:
                assert v not in gp and not e['bound_delta']
                continue
            deltas[v] = e['delta']
            assert gp[v]['bound_after']-gp[v]['bound_before'] == e['bound_delta']
            assert (gp[v]['balance_after'],gp[v]['bound_after']) == (e['wallet'],e['bound'])
        assert len(gp)==len(row['gp']) and {v:r['delta'] for v,r in gp.items()}==deltas
        assert sum(deltas.values()) == int(row['wallet'])
    return dict(kills=len(deaths),items=owned,attempts=len(fused),rides=len(rides),
                revivals=len(observed),wallets={k:r['wallet'] for k,r in ledger.items()})


def deliver(pages, ring, ticket, product):
    ids = [state(p)['player']['id'] for p in pages]
    a,b = pages
    assert stack(state(a),170,False)['id'] == ring
    assert count(state(a),8593,True) == 98 and count(state(b),8593,True) == 96
    assert count(state(a),431,True) == count(state(b),431,True) == 1
    assert count(state(a),3316,True) == 1
    assert count(state(a),8115,True) == count(state(b),8115,True) == 10
    assert tuple(state(a)['player']['cell']) == (156,101)
    assert stack(state(b),8178,True)['id'] == ticket
    assert set(petmap(state(b))) == {product}
    assert not count(state(b),3316)
    saved = [checkpoint(p) for p in pages]
    save('before.json',saved)
    ledger = reconcile(saved,'before-ledger.json')
    deaths = read_ledger.settlements(ids)
    books = revivals.read(ids)
    save('before-settlements.json',deaths)
    save('before-revivals.json',books)
    totals = verify(world.events,ids,ledger,deaths,books)
    event('before restart',**totals)
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    restored = []
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status == 401
        ui.phase(p,'offline')
        assert ui.login(p,'AB'[i])[0] == saved[i]['hero']
        world.enter(p,ui.NAMES[i],ids[i],saved[i]['hero']['map'])
        restored.append(checkpoint(p))
        ui.shot(p,f'relogin-{i}')
    save('after.json',restored)
    assert restored == saved
    for p in pages:
        ui.logout(p)
    terminal = reconcile(restored,'ledger.json')
    assert ledger == terminal
    final = read_ledger.settlements(ids)
    fees = revivals.read(ids)
    save('settlements.json',final)
    save('revivals.json',fees)
    assert fees == books
    assert totals == verify(world.events,ids,terminal,final,fees)
    assert not ui.errors, ui.errors
    event('after restart',**totals)
    save('report.json',dict(saved=restored,events=world.events,totals=totals))


def run(browser):
    ui.ART = ROOT/'var/items/s18d'
    ui.ART.mkdir(parents=True,exist_ok=True)
    (ui.ART/'progress.jsonl').touch(exist_ok=False)
    sites = sources(json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog'])
    event('sources',sites={f'{z}/{k}':len(v) for (z,k),v in sites.items()})
    seen = set()
    a = player(browser,0,rabbit=False)
    field.travel([a],'003','006','023')
    ring = find(a,sites,seen,153)
    medicine.home(a)
    stow_ring(a,ring)
    passage(a,'057',ring)
    passage(a,'060',ring)
    b = player(browser,1,rabbit=False)
    read_pair(b)
    field.travel([b],'003')
    main = find(b,sites,seen,2)
    # Pay both wakes and all three possible rolls from free GP. The book
    # must be the sole source of binding even if the first attempt misses.
    sub = find(b,sites,seen,85,free=2*30+100+2*25)
    medicine.home(b)
    product = mix(b,main,sub)
    field.travel([b],'003','006','023')
    ticket = find(b,sites,seen,125)
    medicine.home(b)
    ruins([a,b],ticket)
    deliver([a,b],ring,ticket,product)


if __name__ == '__main__':
    sys.path.insert(0,str(ROOT))
    from tests.e2e.campaign import explore, revivals, safe_walk
    from tests.e2e.items import checks, exchange, field, medicine, read_ledger
    from tests.e2e.items.browser import strength
    from tests.e2e.items.controls import (
        available, bag, battle, cash, charge, checkpoint, count, event, petmap, player,
        preview, reconcile, reject, save, snapshot, stack, state, submit, ui, world,
    )
    from tests.e2e.windows import canvas_point, counter, dismiss, station, talk, walk_to
    world.main(run)

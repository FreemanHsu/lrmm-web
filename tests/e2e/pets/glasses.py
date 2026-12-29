"""S17C. Wild glasses from a single fresh hero, ordinary controls and live rolls."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.campaign.campaign import level, mana, skill
from tests.e2e.pets import individual
from tests.e2e.windows import counter, dismiss, expose, walk_to

chain = individual.chain
pets, battle, market, world, ui = chain.pets, chain.battle, chain.market, chain.world, chain.ui
command, record = battle.command, world.record
ART = ROOT / 'var/glasses/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART
GLASSES = 3306
LIFE_MS = 54_000_000
# Patrol homes from the published 006 and 015 encounter lists. Only attack
# an enemy actually shown on the list. Two western snails patrol away from
# the sight radii of the aggressive variant rabbits and eagles.
TRAIN = [(92,213),(101,210),(104,216),(115,201),(132,197),(150,187),(147,181),
         (165,173),(155,166),(146,153),(122,167),(105,167),(86,168),(85,184),
         (89,199),(99,191),(110,185),(120,179)]
SNAILS = [(71,91),(75,101)]
ROUTE = ('003','006','002','063','015')


def snapshot(p):
    response = p.context.request.get(ui.BASE + '/api/state')
    assert response.status == 200
    return response.json()['world']


def arrive(p, *zones):
    dismiss(p)
    for zone in zones:
        before = market.gold(p)
        world.nav(p, zone)
        world.wait(p, map=zone, moving='false')
        assert market.gold(p) == before
        record('walk', zone=zone, cell=world.state(p)['cell'], hp=battle.health(p))


def buy(p, order):
    counter(p)
    before = market.gold(p)
    for slot, qty in order.items():
        market.basket(p, slot, qty)
    command(p, 'buy-submit')
    market.panel(p, False)
    fee = sum({0:20, 1:20, 2:30}[slot]*qty for slot, qty in order.items())
    assert before - market.gold(p) == fee
    record('shop', order=order, fee=fee, balance=market.gold(p))


def collect(p, kind, enemy, n):
    option = p.locator(f'#drop-list option[data-kind="{kind}"][data-mine="true"]').first
    if not option.count():
        return None
    drop = option.get_attribute('value')
    cell = tuple(map(int, re.search(r'格 \((\d+),(\d+)\)', option.text_content()).groups()))
    before = {v['id'] for v in pets.roster(p)}
    if kind == GLASSES:
        assert market.count(p, kind) == 0 and option.get_attribute('data-qty') == '1'
    assert p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
    walk_to(p, cell)
    expose(p, '#drop-list')
    p.locator('#drop-list').select_option(drop)
    ui.shot(p, f'ground-{kind}-{n}')
    def still_here():
        same = p.locator(f'#drop-list option[value="{drop}"][data-kind="{kind}"][data-mine="true"]')
        assert same.count()==1 and p.locator('#drop-list').input_value()==drop
        assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
        assert {v['id'] for v in pets.roster(p)}==before
        if kind==GLASSES:
            assert market.count(p,kind)==0 and same.get_attribute('data-qty')=='1'
        return p.locator('#drop-pickup').is_enabled()
    receipt = field_order(p,'drop-pickup',dict(action='pickup',target=drop),still_here)
    assert receipt
    assert not p.locator(f'#drop-list option[value="{drop}"]').count()
    if kind == GLASSES:
        assert market.count(p, kind) == 1
        uid = market.items(p, kind).get_attribute('data-id')
        item, = [i for i in snapshot(p)['game']['bag'] if i['id'] == uid]
        assert (item['kind'], item['qty'], item.get('worn_ms',0)) == (GLASSES,1,0)
        assert not item.get('bound')
    else:
        item, = [v for v in pets.roster(p) if v['id'] not in before]
        uid = item['id']
        assert (int(item['kind']), item['state'], item['place']) == (kind-100000, '石化', 'pocket')
    record('pick', kill=enemy, drop=drop, ground=cell, kind=kind, item=uid, kills=n,
           version=receipt['version'], zone=world.state(p)['map'])
    return uid


def hatch(p):
    command(p, 'pet-grant-85')
    rabbit, = pets.roster(p)
    assert rabbit['kind'] == '85'
    individual.depart(p)
    for n in range(1,16):
        if battle.health(p)[0] < 65:
            battle.rest(p)
        pets.find_patrol(p, 2, pets.PATROLS[2][:])
        enemy = battle.attack(p, 2)
        battle.victory(p, enemy)
        ball = collect(p, 100002, enemy, n)
        if ball:
            break
    else:
        raise AssertionError('missing credited starter core at pity')
    chain.return_to_town(p, [ball])
    child = pets.byid(p, chain.mix(p, ball, rabbit['id'], 53, 100))
    assert child['origin'] == '合成' and child['place'] == 'pocket'
    pets.pet(p, child['id'], 'team', 0)
    return child['id']


def prepare(p):
    """Spend normal level points on swing speed, then damage. No pre-levelled heroes."""
    rank = level(p)
    while p.locator('#stat-dex').is_enabled():
        key = 'dex' if battle.meter(p, '#stat-dex')[0] < 27 else 'str'
        command(p, 'stat-' + key)
    targets = [('focus',min(rank,3)), ('heal',min(rank,3)), ('stun', min(3,max(0,rank*2-6)))]
    for key, goal in targets:
        while int(skill(p,key)['level']) < goal:
            expose(p, '#skill-list')
            p.locator('#skill-list').select_option(key)
            before = market.gold(p)
            r = command(p, 'skill-learn')
            record('learn', key=key, fee=before-market.gold(p), version=r['version'])
    dismiss(p)
    record('training', level=rank, xp=battle.xp(p), balance=market.gold(p),
           allies=[v['level'] for v in pets.roster(p) if v['place']=='team'])


def field_order(p, control, expected, valid):
    # A hit can settle between rendering an enabled button and clicking
    # it. Only a definitive rejection allows a new decision on fresh data.
    zone = world.state(p)['map']
    requests, current = set(), 0
    for attempt in range(3):
        if attempt:
            assert world.state(p)['map']==zone and battle.health(p)[0]>0
            if not valid():
                record('stale cancelled',control=control,order=expected,retries=attempt-1)
                return None
        with p.expect_response(ui.BASE+'/api/game') as ack:
            result = command(p,control,None)
        reply = ack.value
        body = reply.request.post_data_json
        assert all(body.get(k)==v for k,v in expected.items())
        sent = body['asset_version']
        assert sent>=current and body['request_id'] not in requests
        requests.add(body['request_id'])
        if attempt:
            record('stale retry',control=control,order=expected,attempt=attempt,sent=sent)
        if reply.status==200:
            assert not result.get('code') and result['request_id']==body['request_id']
            return result
        assert reply.status==409 and result==dict(code='STALE_ASSETS',committed=False), result
        current = snapshot(p)['game']['version']
        assert current > sent
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",
                            arg=current,timeout=6000)
        record('stale rejected',control=control,order=expected,sent=sent,current=current,**result)
    raise AssertionError(('three consecutive stale rejections',control,expected))


def cast(p, key, enemy=None):
    row = skill(p, key)
    if int(row['remaining']) or not int(row['level']) or mana(p)[0] < int(row['mp']):
        return False
    expose(p, '#skill-list')
    p.locator('#skill-list').select_option(key)
    if p.locator('#skill-cast').is_disabled():
        return False
    expected = dict(action='cast', key=key)
    if key=='stun':
        assert enemy
        expected['target']=enemy
    def legal():
        if enemy and p.locator('#battle-panel').get_attribute('data-target')!=enemy:
            return False
        if key=='stun' and not can_stun(p,enemy):
            return False
        hp,cap = battle.health(p)
        if key=='heal' and hp>cap-60:
            return False
        fresh = skill(p,key)
        return (p.locator('#skill-list').input_value()==key and not int(fresh['remaining'])
                and int(fresh['level'])>0 and mana(p)[0]>=int(fresh['mp'])
                and p.locator('#skill-cast').is_enabled())
    if enemy and not legal():
        return False
    result = field_order(p,'skill-cast',expected,legal)
    if result is None:
        return False
    assert not result.get('code'), result
    p.wait_for_timeout(750)
    return True


def can_stun(p, enemy):
    # A kill can arrive between two DOM reads. Never transfer a stun
    # order to whichever patrol the selector offers after this enemy.
    return p.locator('#monster-list').evaluate("""(select,id)=>
        select.value===id && Number(select.selectedOptions[0]?.dataset.hp)>160""", enemy)


def recover(p):
    if all(a==b for a,b in (battle.health(p),mana(p))):
        return
    dismiss(p)
    command(p, 'game-rest')
    p.wait_for_function(r"""()=>['hp','mp'].every(k=>{
        const [v,m]=document.querySelector('#battle-hud .party-card:first-child .'+k).textContent.match(/\d+/g);
        return v===m;
    })""", timeout=50000)
    command(p, 'game-rest')


def field_training(p, child):
    # The first two ranged allies are both ordinary wild cores. From then
    # on leave additional drops in the field and train all three together.
    arrive(p, '003','006')
    cores, n, index, rank = [], 0, 0, 0
    started = time.monotonic()
    while len(cores)<2 or level(p)<9:
        assert n < 350 and time.monotonic()-started < 3600, ('training stalled',n,level(p))
        if level(p)!=rank:
            rank = level(p)
            prepare(p)
        hp, cap = battle.health(p)
        if hp < cap-48:
            recover(p)
        options = p.locator('#monster-list option[data-kind="257"]')
        for _ in range(len(TRAIN)*2):
            if options.count():
                break
            walk_to(p, TRAIN[index % len(TRAIN)])
            index += 1
        assert options.count(), ('no 257 patrol', world.state(p))
        if mana(p)[0] >= 20 and cast(p,'focus'):
            dismiss(p, only=('skills',))
        before = battle.xp(p)
        enemy = battle.attack(p, 257)
        battle.victory(p, enemy)
        assert battle.xp(p)>before and world.state(p)['map']=='006'
        n += 1
        if len(cores)<2:
            uid = collect(p, 100257, enemy, n)
            if uid:
                cores.append(uid)
                if len(cores)==2:
                    chain.return_to_town(p, cores)
                    for i, key in enumerate(cores,1):
                        pets.pet(p, key, 'team', i)
                    arrive(p,'003','006')
            assert n<50 or len(cores)==2
    prepare(p)
    assert {v['id'] for v in pets.roster(p) if v['place']=='team'} == {child,*cores}
    pets.home(p)
    buy(p,{0:30,1:20})
    recover(p)
    record('trained', count=n, seconds=round(time.monotonic()-started,2), hero=level(p),
           team=[(v['kind'],v['level'],v['effectiveLevel']) for v in pets.roster(p)])
    return n


def use(p, kind, enemy):
    before = market.count(p, kind)
    assert before > 0, ('supplies exhausted', kind)
    market.panel(p)
    uid = market.choose(p, kind)
    def needed():
        assert market.count(p,kind)==before
        if p.locator('#battle-panel').get_attribute('data-target')!=enemy:
            return False
        if (battle.health(p)[0]>=75 if kind==8344 else mana(p)[0]>=9):
            return False
        assert market.choose(p,kind)==uid
        return p.locator('#item-use').is_enabled()
    receipt = field_order(p,'item-use',dict(action='use',target=uid),needed)
    market.panel(p, False)
    if receipt is None:
        assert market.count(p, kind) == before
        return False
    assert not receipt.get('code'), receipt
    assert market.count(p, kind) == before-1
    return True


def snail(p):
    # A patrol lives within eight cells of its home. Staying in the two
    # western rectangles keeps a long fight away from proactive patrols.
    for i in range(13):
        options = p.locator('#monster-list option[data-kind="231"]').evaluate_all(
            'nodes=>nodes.map(o=>[o.value,o.textContent])')
        choices = []
        for uid, text in options:
            dist, x, y = map(int,re.search(r'(\d+) 格 \((\d+),(\d+)\)',text).groups())
            if any(max(abs(x-a),abs(y-b))<=8 for a,b in SNAILS):
                choices.append((dist,uid))
        if choices:
            return min(choices)[1]
        walk_to(p, SNAILS[i%2])
        p.wait_for_timeout(7000)
    raise AssertionError(('no western 231 patrol after respawn',world.state(p)))


def duel(p, enemy):
    # Keep the team on one ordinary attack order. Cast through the same
    # skill window as a player and stop as soon as the target disappears.
    before = battle.xp(p)
    start = time.monotonic()
    orders = Counter()
    assert battle.attack(p,231,enemy) == enemy
    target = p.locator(f'#monster-list option[value="{enemy}"]')
    while battle.xp(p) == before:
        assert time.monotonic()-start < 170, ('snail timeout',orders,battle.health(p))
        assert world.state(p)['map']=='015', ('hero returned to town',orders,battle.health(p))
        if p.locator('#battle-panel').get_attribute('data-target') != enemy:
            p.wait_for_timeout(250)
            if battle.xp(p)>before:
                break
            assert target.count(), 'lost sight before receiving credit'
            dismiss(p)
            assert battle.attack(p,231,enemy) == enemy
            orders['retarget'] += 1
            continue
        hp, cap = battle.health(p)
        mp = mana(p)[0]
        if hp < 75:
            if use(p,8344,enemy):
                orders['hp'] += 1
        elif hp <= cap-60 and cast(p,'heal',enemy):
            orders['heal'] += 1
        elif mp < 9:
            if use(p,8345,enemy):
                orders['mp'] += 1
        elif cast(p,'focus',enemy):
            orders['focus'] += 1
        elif can_stun(p,enemy) and cast(p,'stun',enemy):
            orders['stun'] += 1
        else:
            p.wait_for_timeout(280)
    battle.victory(p,enemy)
    assert world.state(p)['map']=='015'
    dismiss(p)
    record('snail', kill=enemy, orders=dict(orders), xp=battle.xp(p)-before,
           seconds=round(time.monotonic()-start,2), balance=market.gold(p))


def expedition(p):
    arrive(p,*ROUTE)
    walk_to(p,SNAILS[0])
    dismiss(p)
    for n in range(1,201):
        if p.locator('#stat-str').is_enabled():
            prepare(p)
        recover(p)
        enemy = snail(p)
        if n==1:
            ui.shot(p,'western-patrol')
        duel(p,enemy)
        uid = collect(p, GLASSES, enemy, n)
        if uid:
            pets.home(p)
            return uid
        # Normal shop restock with the same character and the same rules.
        if min(market.count(p,k) for k in (8344,8345)) < 4:
            pets.home(p)
            buy(p,{0:12,1:24,2:1})
            recover(p)
            arrive(p,*ROUTE)
            walk_to(p,SNAILS[0])
    raise AssertionError('no natural glasses in 200 credited hunts')


def live_pet(p, child):
    return next(v for v in snapshot(p)['game']['pets']['list'] if v['id']==child)


def top(p):
    if p.locator('#pet-top').is_visible():
        p.locator('#pet-top').click()


def equip(p, child, uid):
    pets.pet(p,child,'pocket',0)
    other = next(v['id'] for v in pets.roster(p) if v['kind']=='257')
    pets.pet(p,other,'pocket',1)
    p.locator('#pet-glasses-list').select_option(uid)
    assert p.locator('#pet-glasses').is_disabled()
    assert '合成宠' in p.locator('#pet-gear-note').inner_text()
    pets.pet(p,child,'protect')
    original = live_pet(p,child)
    assert original['origin']=='合成' and original['protected'] and not original['gear']['kind']
    p.locator('#pet-glasses-list').select_option(uid)
    assert p.locator('#pet-glasses').is_enabled()
    ui.shot(p,'selected-glasses')

    def replay(route):
        body = route.request.post_data_json
        assert (body['action'],body['target'],body['other']) == ('pet_glasses',child,uid)
        first, second = route.fetch(),route.fetch()
        assert first.status == second.status == 200
        assert second.json() == dict(first.json(),replayed=True)
        route.fulfill(response=second)

    p.route(ui.BASE+'/api/game',replay,times=1)
    receipt = command(p,'pet-glasses')
    assert receipt['replayed'] and not market.count(p,GLASSES)
    worn = live_pet(p,child)
    assert worn['gear']['id']==uid and worn['gear']['kind']==GLASSES and worn['gear']['slot']==-1
    assert worn['attributes'] == dict(original['attributes'], aim=original['attributes']['aim']+7)
    assert worn['hp']==original['hp'] and worn['mp']==original['mp']
    assert '15:00:00' in p.locator('#pet-gear-note').inner_text()
    assert p.locator('#pet-equip').is_disabled() and p.locator('#pet-glasses').is_disabled()
    p.set_viewport_size(dict(width=1024,height=768))
    top(p)
    assert '15:00:00' in p.locator('#profile-gear').inner_text()
    assert int(p.locator('#profile-aim').inner_text())==worn['attributes']['aim']
    ui.shot(p,'pocket-paused')
    p.wait_for_timeout(2500)
    assert live_pet(p,child)==worn
    record('equipped', version=receipt['version'], gear=uid, aim=worn['attributes']['aim'],
           base=original['attributes']['aim'], protected=worn['protected'], bound=bool(worn.get('bound')))
    pets.pet(p,child,'team',0)
    top(p)
    p.wait_for_function("""()=>!document.querySelector('#profile-gear').textContent.includes('15:00:00')""",timeout=10000)
    p.wait_for_timeout(2000)
    active = live_pet(p,child)
    assert active['place']=='team' and active['attributes']==worn['attributes']
    assert 1000<=active['gear']['worn_ms']<LIFE_MS
    assert '正在计时' in p.locator('#pet-gear-note').inner_text()
    ui.shot(p,'active-gear')
    recalled = pets.pet(p,child,'pocket',0)
    final = live_pet(p,child)
    used = final['gear']['worn_ms']
    assert final['place']=='pocket' and used>=active['gear']['worn_ms']
    p.wait_for_timeout(2100)
    assert live_pet(p,child)==final
    assert '计时暂停' in p.locator('#pet-gear-note').inner_text()
    record('recalled', version=recalled['version'], worn_ms=used, gear=uid, hp=final['hp'], mp=final['mp'])
    return original, final


def restart(p,cid,child,worn):
    # The clock is paused before both reads. Restart only this harness's
    # isolated e2e service and compare the entire private summary.
    saved = pets.summary(p)
    assert live_pet(p,child)==worn
    (ART/'wearing.json').write_text(json.dumps(saved,ensure_ascii=False,indent=2)+'\n')
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    with p.expect_response(ui.BASE+'/api/state') as expired:
        p.reload()
    assert expired.value.status==401
    ui.phase(p,'offline')
    assert ui.login(p,'A')[0]==saved['hero']
    world.enter(p,ui.NAMES[0],cid,saved['hero']['map'])
    assert pets.summary(p)==saved and live_pet(p,child)==worn
    individual.overview(p)
    individual.slot(p,child).click()
    assert '15:00:00' not in p.locator('#profile-gear').inner_text()
    assert '准 +7' in p.locator('#profile-gear').inner_text()
    ui.shot(p,'wearing-after-restart')
    record('cold restart', gear=worn['gear']['id'], worn_ms=worn['gear']['worn_ms'], version=saved['version'])


def remove(p, child, original, worn):
    bag = snapshot(p)['game']['bag']
    first = next(i for i in range(80) if all(v['slot']!=i for v in bag))
    p.locator('#profile-gear').click()
    receipt = command(p,'pet-unequip')
    fresh = live_pet(p,child)
    assert fresh==original
    saved = pets.summary(p)
    uid = worn['gear']['id']
    returned, = [i for i in saved['bag'] if i['id']==uid]
    assert returned['slot']==first and returned['qty']==1 and returned['kind']==GLASSES
    assert returned['worn_ms']==worn['gear']['worn_ms']
    assert bool(returned.get('bound'))==bool(worn['gear'].get('bound'))
    assert market.count(p,GLASSES)==1
    individual.overview(p)
    individual.slot(p,child).click()
    p.locator('#profile-gear').click()
    option=p.locator(f'#pet-glasses-list option[value="{uid}"]')
    assert int(option.get_attribute('data-remaining-ms'))==LIFE_MS-returned['worn_ms']
    ui.shot(p,'returned')
    record('unequipped', version=receipt['version'], item=uid, slot=first, worn_ms=returned['worn_ms'])
    ui.logout(p)
    pets.audit.reconcile([saved],ART/'ledger.json')
    return saved


def lens_picks(cid):
    """Read only the isolated harness database, using the audited socket."""
    assert isinstance(cid,str) and cid.isascii() and cid.isdecimal()
    sql = f"""
      SELECT json_build_object('kill',s.kill_id,'version',s.version,'drop',d.drop_id,
           'picked',p.version,'item',i.item_id,'remaining',g.id IS NOT NULL)
      FROM kill_settlements s
      JOIN settlement_drops d ON d.kill_id=s.kill_id AND d.owner_id=s.character_id
      JOIN pickups p ON p.drop_id=d.drop_id AND p.kill_id=d.kill_id AND p.picked_by=s.character_id
          AND p.picked_at<d.expires AND p.kind=d.kind AND p.qty=d.qty
      JOIN item_ledger i ON i.character_id=s.character_id AND i.version=p.version AND i.prior IS NULL
          AND (i.current_state->>'kind')::int=d.kind AND i.current_state->>'place'='bag'
      LEFT JOIN ground_drops g ON g.id=d.drop_id
      WHERE current_database()='lrmm_s1_e2e' AND s.character_id={cid} AND d.zone='015'
          AND s.species=231 AND d.kind=3306 AND d.qty=1
    """
    env = {k:v for k,v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS']='-c default_transaction_read_only=on'
    result = subprocess.run(['psql','-XAt','-v','ON_ERROR_STOP=1','-w','-h',str(pets.audit.SOCKET),
                             '-U','lrmm_s1','-p','55447','-d','lrmm_s1_e2e','-c',sql],
                            env=env, check=True, text=True, capture_output=True, timeout=15)
    return list(map(json.loads,result.stdout.splitlines()))


def reconcile(cid, child, uid, trained, saved):
    def events(action):
        return [e for e in world.events if e['action']==action]

    ledger = json.loads((ART/'ledger.json').read_text())[cid]
    rows = chain.settlements(cid,ART)
    assert len(rows)==ledger['kills']==len(events('fight'))
    assert [r['kill'] for r in rows if r['species']==231]==[v['kill'] for v in events('snail')]
    assert len([r for r in rows if r['species']==257])==trained
    assert sum(r['xp'] for r in rows)==int(ledger['experience'])
    assert ledger['picks']==len(events('pick'))==4
    assert [e['kind'] for e in events('pick')]==[100002,100257,100257,GLASSES]
    assert [r['pet'] for r in rows if r['picked']]==[e['item'] for e in events('pick')[:3]]
    pickup, = lens_picks(cid)
    ground = events('pick')[-1]
    assert (pickup['drop'],pickup['kill'],pickup['picked'])==(ground['drop'],ground['kill'],ground['version'])
    assert pickup['item']==uid and not pickup['remaining'] and pickup['picked']>pickup['version']
    history = [v for v in ledger['items'] if v['item_id']==uid]
    on, = events('equipped')
    off, = events('unequipped')
    assert [history[i]['version'] for i in (0,1,-1)]==[pickup['picked'],on['version'],off['version']]
    states = [v['current_state'] for v in history]
    assert states[0]['place']==states[-1]['place']=='bag' and states[-1]['slot']==off['slot']
    assert all(v['place']=='pet:'+child and v['slot']==-1 for v in states[1:-1])
    assert all(v['kind']==GLASSES and v['qty']==1 and not v.get('bound') for v in states)
    wear = [v.get('worn_ms',0) for v in states]
    assert wear==sorted(wear) and 0<wear[-1]==off['worn_ms']<LIFE_MS
    assert wear[-1]==events('cold restart')[0]['worn_ms']==events('recalled')[0]['worn_ms']
    assert 1<=len(events('fusion'))==len(ledger['techniques'])<=3
    revivals = [e for e in ledger['pets'] if (e['prior'] or {}).get('petrified') and
                e['current_state'] and not e['current_state'].get('petrified')]
    assert len(revivals)==3 and [e['pet_id'] for e in revivals]==[v['pet'] for v in events('revive')]
    for e, displayed in zip(revivals,events('revive')):
        entry, = [r for r in ledger['gp'] if r['version']==e['version']]
        assert entry['delta']==-30 and entry['balance_after']==displayed['gp']
    fees = dict(fusion=sum(v['before']-v['after'] for v in events('fusion')),
                revive=30*len(revivals), shop=sum(v['fee'] for v in events('shop')),
                learn=sum(v['fee'] for v in events('learn')))
    income = sum(r['gp'] for r in rows)
    assert int(ledger['wallet'])==int(saved['hero']['gold'])==1000+income-sum(fees.values())
    rejected, retried, cancelled = (len(events('stale '+n)) for n in ('rejected','retry','cancelled'))
    assert rejected == retried+cancelled
    return dict(kills=len(rows), training=trained, snails=len(events('snail')), fees=fees, income=income,
                stale_rejected=rejected, stale_retried=retried, stale_cancelled=cancelled,
                wallet=ledger['wallet'], hero_level=ledger['level'], child=child, gear=uid, pickup=pickup,
                worn_ms=wear[-1], return_slot=off['slot'], aim_before=on['base'], aim_equipped=on['aim'])


def run(browser):
    start = time.monotonic()
    p = world.page(browser)
    assert ui.login(p,'A')==[]
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    record('new hero', chrome=browser.version)
    market.starter(p,0)
    command(p,'game-auto')
    assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
    buy(p,{2:3})
    child = hatch(p)
    trained = field_training(p,child)
    uid = expedition(p)
    original,worn = equip(p,child,uid)
    restart(p,cid,child,worn)
    saved = remove(p,child,original,worn)
    result = reconcile(cid,child,uid,trained,saved)
    result['seconds']=round(time.monotonic()-start,2)
    assert not ui.errors,ui.errors
    record('glasses reconciled', **result)
    (ART/'report.json').write_text(json.dumps(dict(summary=result,events=world.events),
                                               ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    world.main(run)

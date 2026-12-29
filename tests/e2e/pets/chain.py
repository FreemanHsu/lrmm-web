"""Natural two-step breeding, using only visible controls in isolated Chrome."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import browser as pets
from tests.e2e.pets.field_order import field_attack, field_order
from tests.e2e.windows import counter, dismiss, expose, talk, walk_to

battle, market, world, ui = pets.battle, pets.market, pets.world, pets.ui
command, record = battle.command, world.record
ART = ROOT / 'var/chain/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART

# These are walking destinations. Search the live list for each new spawn.
ROUTES = {
    213: [(202,185),(216,188),(211,149),(192,206),(168,214),(194,223),(205,208)],
    194: [(79,90),(103,71),(125,79),(154,112),(160,109),(169,64),(198,114),(219,106)],
    208: [(87,50),(112,46),(137,36),(121,33),(106,36),(80,31),(64,36),(58,41)],
}


def assistant(p):
    walk_to(p, (119,110))
    talk(p, 'assistant', (119,108), 'pet')


def journal(p):
    dismiss(p)
    p.set_viewport_size(dict(width=1024,height=768))
    p.keyboard.press('t')
    p.keyboard.press('j')
    p.locator('#mix-tier-10').wait_for()
    assert p.locator('#window-pets').is_visible()
    assert p.locator('#mix-ranks button').count()==10
    assert p.locator('#mix-tier-1 span').first.inner_text()=='40%'
    p.locator('#mix-tier-2').click()
    assert '21～40' in p.locator('#mix-note').inner_text()
    ui.shot(p,'techniques')
    p.keyboard.press('j')
    p.locator('#mix-grid').wait_for()
    assert not p.locator('#mix-grid button').count()
    p.keyboard.press('j')
    p.locator('#window-collection').wait_for(state='hidden')
    p.set_viewport_size(dict(width=1360,height=920))
    dismiss(p)


def read(p):
    journal(p)
    assistant(p)
    p.locator('#pet-books').click()
    for k in ('-1','-2'):
        p.locator('#dex-volumes').select_option(k)
        command(p, 'dex-read')
    p.locator('#dex-records li[data-key="194+213"] button').click()
    assert '年兽' in p.locator('#pet-lineage').inner_text()
    ui.shot(p, 'route')
    p.locator('#dex-view').select_option('sources')
    p.locator('#dex-filter').fill('006')
    for kind in ROUTES:
        p.locator(f'#dex-records li[data-key="{kind}"] button').click()
        text = p.locator('#pet-lineage').inner_text()
        assert '40‰' in text and '006' in text and '25 次' in text
        record('source', kind=kind, text=text)
    ui.shot(p, 'sources')
    assert not pets.roster(p)
    dismiss(p)
    p.keyboard.press('j')
    p.keyboard.press('j')
    grid=p.locator('#mix-grid button')
    assert grid.count()==2
    ui.shot(p,'known')
    p.locator('#mix-race-9').click()
    assert grid.count()==0
    p.locator('#mix-race-8').click()
    p.locator('#mix-grid [data-key="194+213"]').click()
    assert '年兽' in p.locator('#pet-lineage').inner_text()
    assert p.locator('#dex-pair').is_disabled()
    dismiss(p)


def return_to_town(p, ids):
    pets.home(p)
    assistant(p)
    for uid in ids:
        assert pets.byid(p, uid)['state'] == '石化'
        p.locator('#pet-list').select_option(uid)
        before = market.gold(p)
        command(p, 'pet-revive')
        assert before - market.gold(p) == 30 and pets.byid(p, uid)['state']=='正常' and int(pets.byid(p, uid)['hp']) > 0
        record('revive', pet=uid, gp=market.gold(p))


def mix(p, main, sub, kind, price, *, replay=False):
    def choose(a, b):
        p.locator('#pet-main').select_option(a)
        p.locator('#pet-sub').select_option(b)
    choose(sub, main)
    assert p.locator('#pet-mix').is_disabled()
    choose(main, sub)
    for turn in range(1,4):
        before = pets.roster(p)
        old = {r['id'] for r in before}
        balance = market.gold(p)
        quote = p.locator('#pet-preview').inner_text()
        p.locator('#pet-mix').click()
        ui.shot(p, f'preview-{kind}-{turn}')
        if replay:
            def retry(route):
                first, again = route.fetch(), route.fetch()
                assert first.status == again.status == 200
                assert again.json() == dict(first.json(), replayed=True)
                route.fulfill(response=again)
            p.route(ui.BASE+'/api/game', retry, times=1)
        result = command(p, 'pet-confirm')
        if replay:
            assert result['replayed']
        expected=price if turn==1 else (price+3)//4
        assert market.gold(p) == balance-expected
        after = pets.roster(p)
        product = next((r for r in after if r['id'] not in old), None)
        record('fusion', quote=quote, replay=replay, main=main, sub=sub, turn=turn, result=result['result'],
               before=balance, after=market.gold(p), product=product)
        if product:
            assert '实际 Lv.'+product['level']+' ' in quote
            assert int(product['kind']) == kind and len(after) == len(before)-1
            assert {r['id'] for r in after} == (old-{main,sub}) | {product['id']}
            return product['id']
        assert after == before
    raise AssertionError('guaranteed attempt failed')


def prepare(p, kind):
    if world.state(p)['map']=='057':
        record('respawn', gp=market.gold(p))
        depart(p)
    if kind==208:
        # These patrols attack on sight. Resting at a spawn invites another hit.
        while battle.health(p)[0] < 106 and market.count(p,8344):
            before = market.count(p,8344)
            item = market.choose(p,8344)
            def needed():
                assert market.count(p,8344)==before and market.choose(p,8344)==item
                return battle.health(p)[0]<106 and p.locator('#item-use').is_enabled()
            receipt = field_order(p,'item-use',dict(action='use',target=item),needed)
            assert receipt and market.count(p,8344)==before-1
            record('potion', remaining=market.count(p,8344), hp=battle.health(p))
    elif battle.health(p)[0] < (battle.health(p)[1] if kind==219 else 105 if kind==194 else 85):
        battle.rest(p)


def hunt(p, kind, starter, train=None, *, zone="006", patrol=None):
    start = time.monotonic()
    route = patrol or ROUTES[kind]
    index = 0
    picked = None
    for n in range(1,26):
        while p.locator('#stat-str').is_enabled():
            receipt = field_order(p,'stat-str',dict(action='stat',target='str',amount=1),
                                  lambda:p.locator('#stat-str').is_enabled())
            assert receipt
        prepare(p, kind)
        while not p.locator(f'#monster-list option[data-kind="{kind}"]').count():
            assert time.monotonic()-start < 900, (kind,n,'patrol timeout')
            prepare(p, kind)
            walk_to(p, route[index % len(route)])
            index += 1
            p.wait_for_timeout(350)
        before = battle.xp(p)
        enemy = field_attack(p, kind)
        if kind == 219:
            expose(p, '#assist-potion')
            p.locator('#assist-potion').check()
        battle.victory(p, enemy)
        if kind == 219:
            # The skill palette covers the rest button in the field.
            dismiss(p, only=('skills',))
        assert battle.xp(p) > before and world.state(p)['map'] == zone
        record('hunt', kind=kind, n=n, target=enemy, xp=battle.xp(p), gp=market.gold(p),
               starter=pets.byid(p, starter)['level'])
        if picked:
            if int(pets.byid(p,train)['level']) > 20:
                return picked
            continue
        drop = p.locator(f'#drop-list option[data-kind="{100000+kind}"][data-mine="true"]').first
        if not drop.count():
            continue
        key = drop.get_attribute('value')
        cell = tuple(map(int, re.search(r'格 \((\d+),(\d+)\)',drop.text_content()).groups()))
        assert not any(int(r['kind']) == kind for r in pets.roster(p))
        record('ground', kind=kind, drop=key, cell=cell)
        ui.shot(p, f'ground-{kind}')
        walk_to(p, cell)
        expose(p,'#drop-list')
        p.locator('#drop-list').select_option(key)
        def still_here():
            candidate = p.locator(f'#drop-list option[value="{key}"][data-kind="{100000+kind}"][data-mine="true"]')
            assert not any(int(r['kind']) == kind for r in pets.roster(p))
            return candidate.count()==1 and p.locator('#drop-list').input_value()==key
        receipt = field_order(p,'drop-pickup',dict(action='pickup',target=key),still_here)
        assert receipt
        core, = [r for r in pets.roster(p) if int(r['kind']) == kind]
        assert core['place'] == 'pocket' and core['state']=='石化' and core['hp']==core['maxHp'] and core['mp']==core['maxMp']
        assert not p.locator(f'#drop-list option[value="{key}"]').count()
        record('pocket', core=core, kills=n, elapsed=round(time.monotonic()-start,2))
        picked = core['id']
        if not train or int(pets.byid(p,train)['level']) > 20:
            return picked
        record('optional training', dragon=pets.byid(p,train))
    raise AssertionError('missing core at pity')


def depart(p):
    dismiss(p)
    for zone in ('003','006'):
        world.nav(p,zone)
        world.wait(p,map=zone,moving='false')
        record('arrival', zone=zone, cell=world.state(p)['cell'])


def settlements(cid, art):
    """Link each visible drop to its settlement, pickup and immutable pet origin."""
    assert isinstance(cid, str) and cid.isascii() and cid.isdecimal()
    sql = f"""
    SELECT json_build_object('kill',s.kill_id,'version',s.version,'species',s.species,
        'xp',s.hero_xp,'at',s.settled_at,
        'pet_xp',s.pet_xp,'gp',s.gp,'drop',d.drop_id,'kind',d.kind,'zone',d.zone,
        'picked',p.version,'pet',l.pet_id,'retired',r.version,'ground',g.id IS NOT NULL)
    FROM kill_settlements s
    LEFT JOIN settlement_drops d ON d.kill_id=s.kill_id AND d.owner_id=s.character_id AND d.kind>100000
    LEFT JOIN ground_drops g ON g.id=d.drop_id
    LEFT JOIN pickups p ON p.drop_id=d.drop_id AND p.kill_id=d.kill_id AND p.picked_by=s.character_id
        AND p.kind=d.kind AND p.qty=d.qty AND p.qty=1 AND p.picked_at<d.expires
    LEFT JOIN pet_ledger l ON l.character_id=p.picked_by AND l.version=p.version AND l.prior IS NULL
        AND (l.current_state->>'kind')::int=p.kind-100000
    LEFT JOIN pet_ledger r ON r.character_id=l.character_id AND r.pet_id=l.pet_id AND r.current_state IS NULL
    WHERE current_database()='lrmm_s1_e2e' AND s.character_id={cid}
    ORDER BY s.version,s.ordinal
    """
    env = {k:v for k,v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    res = subprocess.run(['psql','-XAt','-v','ON_ERROR_STOP=1','-w','-h',str(pets.audit.SOCKET),
                          '-U','lrmm_s1','-p','55447','-d','lrmm_s1_e2e','-c',sql],
                         env=env, check=True, text=True, capture_output=True, timeout=15)
    rows = list(map(json.loads,res.stdout.splitlines()))
    (art/'settlements.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows


def audit_chain(cid, art):
    rows = settlements(cid, art)
    events = json.loads((art/'report.json').read_text())['events']
    ledger = json.loads((art/'ledger.json').read_text())[cid]
    assert len(rows) == sum(e['action']=='fight' for e in events)
    assert [r['species'] for r in rows] == [2]+[e['kind'] for e in events if e['action']=='hunt']
    assert sum(r['xp'] for r in rows) == int(ledger['experience'])
    cores = [r for r in rows if r['zone']=='006' and r['picked']]
    ground = [e for e in events if e['action']=='ground']
    pocket = [e['core'] for e in events if e['action']=='pocket']
    assert len(ground)==len(pocket)==len(cores)==3
    for row,drop,pet in zip(cores,ground,pocket):
        assert row['drop']==drop['drop'] and row['kind']==100000+int(pet['kind'])
        assert row['pet']==pet['id'] and not row['ground']
        assert row['version'] < row['picked'] < row['retired']
    for e in events:
        if e['action']!='fusion' or not e['product']:
            continue
        origin, = [r for r in ledger['pets'] if r['pet_id']==e['product']['id'] and r['prior'] is None]
        changes = [r for r in ledger['pets'] if r['version']==origin['version']]
        assert {r['pet_id'] for r in changes if r['current_state'] is None}=={e['main'],e['sub']}
        fee, = [g for g in ledger['gp'] if g['version']==origin['version']]
        assert fee['delta']==e['after']-e['before']


def run(browser):
    p = world.page(browser)
    assert ui.login(p, 'A') == []
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    record('new hero', chrome=browser.version)
    market.starter(p,0)
    command(p,'game-auto')
    counter(p)
    market.basket(p,2,1)
    command(p,'buy-submit')
    market.panel(p,False)
    read(p)
    command(p,'pet-grant-85')
    starter = pets.roster(p)[0]['id']
    pets.pet(p,starter,'team',0)
    dismiss(p)
    p.keyboard.press('5')
    p.locator('#battle-panel[data-fighter=group]').wait_for(state='attached')
    world.nav(p,'003')
    world.wait(p,map='003',moving='false')
    walk_to(p,(57,211))
    dismiss(p)
    p.keyboard.press('5')
    p.locator('#battle-panel[data-fighter=group]').wait_for(state='attached')
    before = int(pets.byid(p,starter)['effectiveMp'])
    command(p,'innate-1')
    assert int(pets.byid(p,starter)['effectiveMp']) == before-5
    ui.shot(p, 'innate')
    p.wait_for_timeout(1200)
    with p.expect_response(lambda r:r.url.endswith('/api/game') and
                           r.request.post_data_json['action']=='group_attack') as ack:
        enemy = battle.attack(p,2)
    assert ack.value.request.post_data_json['members'] == ['hero',starter]
    battle.victory(p,enemy)
    record('group attack', target=enemy)
    dismiss(p)
    p.keyboard.press('8')
    world.nav(p,'006')
    world.wait(p,map='006',moving='false')
    skin = hunt(p,213,starter)
    bean = hunt(p,194,starter)
    return_to_town(p,[bean,skin])
    dragon = mix(p,bean,skin,29,200)
    pets.pet(p,dragon,'team',1)
    counter(p)
    market.basket(p,0,12)
    command(p,'buy-submit')
    market.panel(p,False)
    battle.rest(p)
    depart(p)
    bandit = hunt(p,208,starter,dragon)
    record('trained', dragon=pets.byid(p,dragon), starter=pets.byid(p,starter))
    assert int(pets.byid(p,dragon)['level']) > 20
    return_to_town(p,[bandit])
    p.locator('#pet-slot').fill('')
    pets.pet(p,dragon,'pocket')
    child = mix(p,dragon,bandit,33,290)
    pets.pet(p,child,'team',1)
    ui.shot(p,'year-beast')
    record('complete', xp=battle.xp(p), gp=market.gold(p), pets=pets.roster(p))
    pets.restart([p],[cid],ART)
    audit_chain(cid, ART)


if __name__ == '__main__':
    world.main(run)

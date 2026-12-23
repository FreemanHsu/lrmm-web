"""Optional assistance and isolated per-kill economy checks at the level boundaries."""
import hashlib
import time

from tests.integration.coverage.evidence import verify
from .journeys import approach, battle, campaign, engage, levels, market, pets, ui, world
from .team import balances, deaths, ledger


# v010/high/assist, with an independent network journal and no historical launcher.
def assist(browser,account,net):
    p = ui.open_page(browser)
    net.listen(p)
    hero, = [c for c in ui.login(p,'C') if c['slot']==1]
    assert hero['id']==account['ids'][1] and hero['level']==200
    world.enter(p,hero['name'],hero['id'],'245')
    before = levels.snapshot(p)['world']['game']
    assert before['version']==1 and market.count(p,4338)==20
    pet, *reserve = [row for row in pets.roster(p) if row['place']=='team']
    for r in reserve:
        p.locator('#pet-slot').fill('')
        pets.pet(p,r['id'],'pocket')
    p.locator('#pet-list').select_option(pet['id'])
    p.locator('#skill-list').select_option('pet_shell')
    levels.cmd(p,'skill-learn')
    p.locator('#assist-skill').select_option('pet_shell')
    toggles = [p.locator('#assist-'+name) for name in ('pet','potion')]
    for item in toggles:
        item.click()
        assert not item.is_checked()
    events = []
    def read(r):
        if r.url!=ui.BASE+'/api/game':
            return
        req = r.request.post_data_json
        if req.get('mode')!='auto':
            return
        reply = r.json()
        row = dict(action=req['action'],status=r.status,code=reply.get('code'),
                   version=reply.get('version'),key=req.get('key'),own=req.get('other')==pet['id'],
                   large=req.get('target') in {i['id'] for i in before['bag'] if i['kind']==4338})
        events.append(row)
        print(row,flush=True)
    p.on('response',read)
    # No weapon or armour. Stay in combat until an actual low-health dose.
    for attempt in range(4):
        p.locator('#monster-list option[data-kind="2035"]').first.wait_for(state='attached',timeout=65000)
        target = approach(p,2035)
        assert engage(p,2035,'battle-attack')==target
        for item in toggles:
            item.check()
        ui.shot(p,'enabled')
        deadline = time.monotonic()+135
        while p.locator(f'#monster-list option[value="{target}"]').count():
            assert time.monotonic()<deadline and world.state(p)['map']=='245'
            if {r['action'] for r in events if r['status']==200}=={'cast','use'}:
                break
            p.wait_for_timeout(250)
        else:
            p.wait_for_timeout(400)
            assert not any(t.is_checked() for t in toggles)
            print('cleared on defeat',battle.health(p),flush=True)
            continue
        break
    else:
        raise AssertionError('no low-health interval')
    p.wait_for_timeout(300)
    ui.shot(p,'assisted')
    levels.cmd(p,'battle-stop')
    p.wait_for_timeout(450)
    assert not any(t.is_checked() for t in toggles)
    n = len(events)
    assert all(r['status']==200 and not r['code'] and (
        r['key']=='pet_shell' and r['own'] if r['action']=='cast' else r['large']) for r in events)
    assert len({r['version'] for r in events})==n
    p.wait_for_timeout(1800)
    after = levels.snapshot(p)['world']['game']
    assert len(events)==n and not after['target']
    assert market.count(p,4338)==20-sum(r['action']=='use' for r in events)
    assert ui.paths['/api/login']==1
    ui.shot(p,'disabled')
    ui.logout(p)
    p.context.close()
    return [dict(level=200,quests=[],automatic=events,stopped=True)]


def boss_quest(p,n,step):
    row=campaign.quest(p,n)
    assert int(row['state'])==step and row['map']==world.state(p)['map']
    levels.move(p,*map(int,row['cell'].split(',')))
    p.locator('#quest-list').select_option(str(n))
    p.locator(f'#quest-list option[value="{n}"][data-allowed=true]').wait_for(state='attached')
    levels.cmd(p,'quest-submit')
    assert int(campaign.quest(p,n)['state'])==step+1
    if step:
        assert p.locator('#quest-submit').is_disabled()
        ui.shot(p,f'boss-delivered-{n}')


def hunt(site,p,cid,mob,seen):
    k=mob['Kind']
    before=balances([p])
    start=time.monotonic()
    battle.rest(p)
    levels.move(p,*mob['Cell'])
    p.locator(f'#monster-list option[data-kind="{k}"]').first.wait_for(state='attached',timeout=65000)
    enemy=approach(p,k)
    assert enemy not in seen
    begin=time.monotonic()
    assert engage(p,k,'battle-attack')==enemy
    potions=0
    while p.locator(f'#monster-list option[value="{enemy}"]').count():
        assert time.monotonic()-begin<150 and world.state(p)['map']==mob['Zone']
        hp,cap=battle.health(p)
        assert hp>0
        if hp*2<cap:
            levels.use(p,4338)
            potions+=1
        p.wait_for_timeout(325)
    elapsed=time.monotonic()-begin
    battle.victory(p,enemy)
    for _ in range(40):
        rows=deaths([cid],site)
        if enemy in rows and not rows[enemy]['unclaimed']:
            break
        p.wait_for_timeout(250)
    assert set(rows)==set(seen)|{enemy}
    assert all(seen[key]==rows[key] for key in seen)
    death=rows[enemy]
    verify(death,k,[cid],before,balances([p]),{cid},'',6301 if mob['Boss'] else 0)
    share,=death['shares']
    assert share['gp']==mob['GP']*2
    seen.update(rows)
    ui.shot(p,f'income-{k}-{len(seen)}')
    return dict(kind=k,zone=mob['Zone'],boss=mob['Boss'],gp=share['gp'],xp=share['hero_xp'],
                drops=[[d['kind'],d['qty']] for d in death['drops']],potions=potions,
                combat_seconds=elapsed,setup_seconds=begin-start,
                instance=hashlib.sha256(enemy.encode()).hexdigest())


def income(browser,accounts,site,net):
    from .chapter import MOBS
    proofs=[]
    for i,n,kinds in [(0,306,(1911,1911)),(2,307,(2034,2034,2035,2035))]:
        key='ABC'[i]
        p=ui.open_page(browser)
        net.listen(p,key)
        hero,=[c for c in ui.login(p,key) if c['slot']==1]
        cid=accounts[i]['ids'][1]
        spec=levels.PLAN[1][i]
        zone=spec[2]
        assert hero['id']==cid and (hero['level'],hero['type'])==spec[:2]
        world.enter(p,hero['name'],cid,zone)
        assert not deaths([cid],site)
        assert levels.snapshot(p)['world']['game']['version']==1
        levels.equip(p,spec)
        boss_quest(p,n,0)
        before=ledger([cid],site)[cid]
        seen={}
        rows=[hunt(site,p,cid,MOBS[zone,k],seen) for k in kinds]
        after=ledger([cid],site)[cid]
        assert not after['trades'] and after['kills']==len(kinds)
        assert int(after['wallet'])-int(before['wallet'])==sum(r['gp'] for r in rows)
        assert after['state']['bound_gold']==before['state']['bound_gold']
        boss_quest(p,n,1)
        proofs.append(dict(character=cid,level=campaign.level(p),quests=[n],encounters=rows,
                      wallet_before=before['wallet'],wallet_after=after['wallet'],
                      bound=after['state']['bound_gold'],trade_count=0))
        ui.logout(p)
        p.context.close()
    return proofs

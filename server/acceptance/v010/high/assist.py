"""Opt into assistance during one fight on a separate E2E boundary fixture."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from server.acceptance.v010.high.common import (
    approach, battle, engage, launch, levels, market, pets, safe, ui, world)


def run(browser, account):
    p = ui.open_page(browser)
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
    return [dict(level=200,quests=[],automatic=events,stopped=True)]


def main():
    assert len(sys.argv)==2
    account = levels.private_accounts(Path(sys.argv[1]))[2]
    launch(lambda browser:run(browser,account),{'C':(account['account'],account['password'])},'assist')


if __name__=='__main__':
    safe(main)

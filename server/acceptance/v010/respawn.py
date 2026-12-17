"""Ordinary e2e recovery and storage. Never open a candidate or a previous account."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')
if not __debug__ or ROOT not in Path(__file__).resolve().parents:
    raise SystemExit('isolated acceptance tree and assertions required')
sys.path.insert(0, str(ROOT))
from server.acceptance.v010.high.common import battle, launch, levels, market, pets, safe, ui, world


def balances(p):
    w = levels.snapshot(p)['world']
    g, hero = w['game'], w['player']
    e = g['economy']
    assert int(hero['gold']) == market.gold(p) and int(hero['experience']) == battle.xp(p)
    return dict(gp=market.gold(p), bound=e['bound_gold'], zone=hero['map'],
                cid=hero['id'], xp=battle.xp(p), level=hero['level'],
                assets={k:g[k] for k in ('bag','weapon','armor','points','grants')},
                bank={k:e[k] for k in ('vault','bank','bound_bank','gear')},
                pets=g['pets']['list'], version=g['version'])


def deposit(p, left):
    old = balances(p)
    amount = old['gp']-left
    assert amount > 0
    market.panel(p)
    p.locator('#storage-open').click()
    market.fill(p,'bank-amount',amount)
    battle.command(p,'bank-in')
    market.panel(p,False)
    new = balances(p)
    assert new['gp']==left and new['bound']==max(0,old['bound']-amount)
    assert int(new['bank']['bank'])==int(old['bank']['bank'])+amount
    assert new['bank']['bound_bank']==old['bank']['bound_bank']+min(amount,old['bound'])


def recover(p, expected):
    before = balances(p)
    assert before['zone']=='057' and before['xp']>0 and before['assets']['bag']
    assert before['pets'] and before['bank']['vault'] and before['bank']['gear']
    levels.go(p,'006')
    battle.attack(p,216)
    p.wait_for_function("""old => document.querySelector('#world').dataset.map==='057' ||
        parseInt(document.querySelector('#game-xp').textContent.match(/[0-9]+/)[0])!==old""",
        arg=before['xp'],timeout=90000)
    assert battle.xp(p)==before['xp'], 'enemy defeated instead of respawn'
    world.wait(p,map='057',cell='91,110',layer=254)
    hp, limit = battle.health(p)
    assert hp==limit and hp>0
    after = balances(p)
    assert after['version']>before['version']
    assert after['gp']==before['gp']-expected
    assert after['bound']==max(0,before['bound']-expected)
    for key in ('zone','cid','xp','level','assets','bank','pets'):
        assert before[key]==after[key], key
    row = dict(wallet=before['gp'],fee=expected,left=after['gp'],bound=after['bound'],
               bank=after['bank']['bank'],hp=hp,level=after['level'],xp=after['xp'],version=after['version'])
    print('recovered',row,flush=True)
    ui.shot(p,'return-'+str(expected))
    return row


def run(browser):
    p = ui.open_page(browser)
    assert ui.login(p,'A')==[]
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    assert market.gold(p)==battle.xp(p)==0 and not pets.roster(p)
    market.starter(p,0)
    market.storage(p)
    pets.stock(p)
    battle.command(p,'pet-grant-2')
    uid = pets.roster(p)[0]['id']
    pets.pet(p,uid,'team',0)
    pets.pet(p,uid,'vault',4)
    assert pets.byid(p,uid)['place']=='vault'
    pets.pet(p,uid,'team',0)
    levels.go(p,'003')
    battle.victory(p,battle.attack(p,2))
    assert battle.xp(p)>0
    print('storage and combat',flush=True)
    levels.go(p,'006')
    pets.solo(p,uid,216)
    p.locator(f'#pet-list option[value="{uid}"][data-hp="0"]').wait_for(state='attached',timeout=60000)
    assert world.state(p)['map']=='006'
    scroll = market.count(p,434)
    pets.pet(p,uid,'scroll')
    assert int(pets.byid(p,uid)['hp'])>0 and market.count(p,434)==scroll-1
    pets.home(p)
    pets.pet(p,uid,'vault',4)
    assert pets.byid(p,uid)['place']=='vault'
    print('pet respawn',flush=True)
    market.panel(p)
    battle.command(p,'unequip-weapon')
    market.panel(p,False)
    assert market.count(p,5911)==1 and balances(p)['assets']['armor']==5905
    assert market.gold(p)>60
    ledger = [recover(p,30)]
    for wallet, fee in [(9,4),(0,0)]:
        deposit(p,wallet)
        ledger.append(recover(p,fee))
    pets.pet(p,uid,'team',0)
    before = balances(p)
    assert before['gp']==0 and pets.byid(p,uid)['place']=='team'
    ui.logout(p)
    p.context.close()
    p = ui.open_page(browser)
    assert ui.login(p,'A')[0]['id']==cid
    world.enter(p,ui.NAMES[0],cid)
    assert balances(p)==before and pets.byid(p,uid)['place']=='team'
    ui.shot(p,'relogin')
    ui.logout(p)
    p.context.close()
    return [dict(level=before['level'],quests=[],revivals=ledger),
            dict(level=before['level'],quests=[],version=before['version'],team=1)]


def main():
    assert hashlib.sha256((ROOT/'var/s1/lrmm').read_bytes()).hexdigest()==(
        '4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d')
    launch(run,{'A':(os.environ.pop('S1_USER_A'),os.environ.pop('S1_PASS_A'))},'respawn')


if __name__=='__main__':
    safe(main)

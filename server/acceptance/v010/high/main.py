"""Bands 3–5, pre-levelled S8-B fixtures. Never mix with ordinary progression."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from server.acceptance.v010.high.common import Check, launch, levels, market, safe, ui, world, zone
from server.acceptance.v010.high.routes import OLD, SAMPLES


def sample(browser, accounts, band):
    idx, slot = SAMPLES[band]
    spec = levels.PLAN[slot][idx]
    lv, template, start, *_ = spec
    p = ui.open_page(browser)
    chars = ui.login(p,'ABC'[idx])
    assert len(chars)==2 and {r['id'] for r in chars}==set(accounts[idx]['ids'])
    hero, = [c for c in chars if c['slot']==slot]
    assert hero['id']==accounts[idx]['ids'][slot] and hero['level']==lv and hero['type']==template
    world.enter(p,hero['name'],hero['id'],start)
    check = Check(p,band,hero['id'])
    check.mark('fixture', level=lv, template=template)
    game = levels.snapshot(p)['world']['game']
    assert not game['quests']['states'] and game['version']==1
    levels.equip(p,spec)
    # A normal starter grant supplies one scroll. A second is bought only
    # after entering the home shop. No spawn, quest or reward manipulation.
    market.panel(p)
    levels.cmd(p,'grant-supplies')
    market.panel(p,False)
    assert market.count(p,431)==1
    if band==3:
        levels.go(p,'086')
        levels.go(p,'085')
    else:
        check.home()
        market.panel(p)
        p.locator('#shop-open').click()
        market.fill(p,'shop-buy input[data-slot="2"]',1)
        levels.cmd(p,'buy-submit')
        market.panel(p,False)
        assert market.count(p,431)==1
        if band==4:
            for dest in ('017','025','021','035'):
                levels.go(p,dest)
                check.mark('walk')
        else:
            check.travel('111')
            levels.go(p,'114')
    n, boss_map, *_ = OLD[band]
    assert zone(p)==boss_map
    check.mission(n,levels.SKILLS[template])
    check.equip_loot(n)
    check.home()
    check.extension(band)
    return dict(check.finish(), fixture_level=lv, fixture_slot=slot, template=template)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('accounts',type=Path)
    parser.add_argument('--band',choices=(3,4,5),type=int)
    args = parser.parse_args()
    accounts = levels.private_accounts(args.accounts)
    credentials = {key:(r['account'],r['password']) for key,r in zip('ABC',accounts,strict=True)}
    bands = [args.band] if args.band else [3,4,5]
    def run(browser):
        return [sample(browser,accounts,band) for band in bands]
    launch(run,credentials,'high')


if __name__=='__main__':
    safe(main)

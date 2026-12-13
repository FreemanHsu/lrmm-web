"""Short acceptance on new accounts. Never included in continuous play time."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.acceptance.s5 import browser as pets
world,ui,battle,market=pets.world,pets.ui,pets.battle,pets.market
command,record=pets.command,pets.record
ART=ROOT/'var/s6/smoke'
ART.mkdir(parents=True,exist_ok=True)
ui.ART=ART

def run(browser):
    pages,ids=battle.new_pair(browser)
    a,b=pages
    market.starter(a,0)
    ui.shot(a,'guide')
    a.locator('#quest-list').select_option('1')
    command(a,'quest-submit')
    assert command(a,'quest-submit',409)['code']=='QUEST_MATERIAL'
    a.locator('#skill-list').select_option('fireball')
    detail=a.locator('#skill-detail')
    assert '学习需角色 Lv.1' in detail.inner_text()
    command(a,'skill-learn')
    assert '升级需角色 Lv.2' in detail.inner_text()
    a.locator('#skill-list').select_option('focus')
    assert '· 自身 ·' in detail.inner_text()
    command(a,'skill-learn')
    command(a,'skill-cast')
    assert command(a,'skill-cast',409)['code'] in ['CAST_BUSY','SKILL_COOLDOWN']
    a.wait_for_timeout(1100)
    ui.shot(a,'training')
    for zone in ('130','057','111','057'):
        a.locator('#travel-list').select_option(zone)
        command(a,'travel-submit')
        world.wait(a,map=zone,moving='false')
        ui.shot(a,zone)
    record('travel and skills',gold=market.gold(a))
    for p in pages:world.nav(p,'003')
    for p in pages:world.wait(p,map='003',moving='false',peers=1)
    battle.choose(a,2)
    command(a,'quick-fireball')
    a.wait_for_timeout(1000)
    print(a.locator('#combat-log').inner_text()[:220])
    world.check_public(world.reset(b),ids[0])
    battle.victory(a,battle.attack(a,2))
    pets.home(a)
    a.locator('#quest-list').select_option('1')
    assert a.locator('#quest-list option:checked').get_attribute('data-state')=='1'
    assert not ui.errors,ui.errors
    for p in pages:ui.logout(p)
    record('S6 smoke passed')

if __name__=='__main__':world.main(run)

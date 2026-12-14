"""Fresh e2e account, one uninterrupted ordinary journey through the first two bands."""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from server.acceptance.v010.high.common import (
    Check, battle, campaign, launch, levels, market, pets, safe, ui, world)
from server.acceptance.v010.play.route import Game


class Journal:
    """Only event timestamps. No credited time or long-run report."""
    def __init__(self):
        self.start = time.monotonic()
        self.phase = None


class Early(Game):
    def mark(self,event,**data):
        row = dict(event=event, elapsed=time.monotonic()-self.clock.start, **data)
        self.events.write(json.dumps(row,ensure_ascii=False)+'\n')

    def progress(self):
        assert time.monotonic()-self.last_progress<900
        lv = campaign.level(self.a)
        if lv!=self.level:
            self.level = lv
            row = dict(level=lv, xp=battle.xp(self.a), gp=market.gold(self.a),
                       zone=self.zone(), kills=self.kills)
            self.levels.write(json.dumps(row)+'\n')
            print(row,flush=True)

    def room(self):
        # Keep several empty pocket slots for a natural drop and a quest core.
        p = self.a
        pocket = [r for r in pets.roster(p) if r['place']=='pocket']
        for r in pocket[15:]:
            p.locator('#pet-list').select_option(r['id'])
            p.locator('#pet-slot').fill('')
            self.cmd('pet-vault')
        assert sum(r['place']=='pocket' for r in pets.roster(p))<=15

    def submit(self,n):
        if n==139 and self.state(n)==1:
            self.go('057',91,110)
            self.room()
        super().submit(n)

    def reach(self,threshold):
        while True:
            self.progress()
            if (self.level>=threshold and self.state(2)==2 and len(self.team())==3
                    and (threshold<21 or self.state(201)==2)):
                return
            assert not ui.errors and ui.paths['/api/login']==1
            self.step()


def run(browser):
    p = ui.open_page(browser)
    assert ui.login(p,'A')==[]
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    assert campaign.level(p)==1 and battle.xp(p)==market.gold(p)==0
    assert not pets.roster(p) and not levels.snapshot(p)['world']['game']['version']
    check = Check(p,'early',cid)
    check.mark('fresh',level=1)
    g = Early(p,Journal(),ui.ART)
    g.start()
    for band,threshold in [(1,10),(2,27)]:
        g.reach(threshold)
        check.home()
        g.room()
        if band==1:
            g.stock()
        check.mark('ready', stage=band, level=campaign.level(p))
        check.extension(band)
        g.last_progress = time.monotonic()
    assert g.state(201)==2 and g.state(401)==2
    g.events.close()
    g.levels.close()
    return [dict(check.finish(), initial_level=1, route_kills=g.kills)]


def main():
    assert len(sys.argv)==1
    launch(run, {'A':(os.environ.pop('S1_USER_A'),os.environ.pop('S1_PASS_A'))}, 'early')


if __name__=='__main__':
    safe(main)

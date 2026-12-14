"""S8-C only. Six synthetic characters, three isolated Chrome contexts, no time credit."""
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance import audit
from server.acceptance.s5 import browser as pets
from server.acceptance.s6 import campaign, reconcile
from server.acceptance.s7a.browser import probe, view
from server.acceptance.s7b import browser as party
from server.acceptance.s7c.browser import settlements, balances
from server.acceptance.s8c.evidence import verify

battle, market, ui, world = pets.battle, pets.market, pets.ui, pets.world
from server.acceptance.s8b.levels import (
    PLAN, SKILLS, Characters, arrive, cmd, deny, go, move, private_accounts,
    shop, snapshot, travel, use,
)


def approach(p, kind):
    enemy = battle.choose(p,kind)
    with p.expect_response(ui.BASE+'/api/move') as moved:
        p.locator('#battle-approach').click()
    assert moved.value.status == 200
    p.wait_for_timeout(250)
    world.wait(p,moving='false')
    return enemy


def engage(p, kind, control):
    for _ in range(4):
        enemy = battle.choose(p,kind)
        if cmd(p,control,range_check=True):
            return enemy
        approach(p,kind)
    raise AssertionError(('out of range',kind,control))


def cast(p, kind, key):
    p.locator('#skill-list').select_option(key)
    before = campaign.mana(p)[0]
    cost = int(campaign.skill(p,key)['mp'])
    enemy = engage(p,kind,'skill-cast')
    p.locator('#skill-status[data-casting=""]').wait_for(state='attached', timeout=5000)
    assert campaign.mana(p)[0] == before-cost
    world.record('career cast', key=key, cost=cost)
    return enemy


def quest(p, number, state):
    row = campaign.quest(p,number)
    assert int(row['state']) == state and row['map'] == world.state(p)['map']
    anchor, title = {306:('59,53','讨伐·沙耶少女'),307:('116,112','讨伐·异次元简')}[number]
    assert row['cell']==anchor and title in p.locator(f'#quest-list option[value="{number}"]').text_content()
    move(p,*map(int,row['cell'].split(',')))
    p.locator('#quest-list').select_option(str(number))
    p.locator(f'#quest-list option[value="{number}"][data-allowed=true]').wait_for(state='attached')
    with p.expect_response(ui.BASE+'/api/game') as accepted:
        cmd(p,'quest-submit')
    assert int(campaign.quest(p,number)['state'])==state+1
    if state:
        assert p.locator('#quest-submit').is_disabled()
        replay = probe(p,'game',accepted.value.request.post_data_json)
        assert replay['replayed']
        deny(p,'quest_finish',number,'ALREADY_CLAIMED')
        ui.shot(p, f'quest-{number}')
    world.record('boss quest', quest=number, state=state+1)


class Round(Characters):
    def check(self, key, kind, players, before, rare):
        # One row per real enemy instance, never inferred from a vanishing DOM node.
        for _ in range(40):
            deaths = {r['id']:r for r in settlements(self.ids)}
            if key in deaths and not deaths[key]['unclaimed']:
                break
            self.pages[0].wait_for_timeout(200)
        assert set(deaths) == self.deaths.keys() | {key} and key not in self.deaths
        row = self.deaths[key] = deaths[key]
        participants = {self.ids[self.pages.index(p)] for p in players}
        owner = verify(row,kind,self.ids,before,balances(self.pages),participants,
                       self.group if len(players)>1 else '',rare)
        if rare:
            assert owner in participants
        world.record('settlement', species=kind, instance=key, contributors=len(players),
                     drops=len(row['drops']), rare=rare, owner=owner)
        return row

    def fight(self, players, kind, *, skill=None, rare=0, outsider=None, splash=False):
        before = balances(self.pages)
        if outsider:
            for p in players:
                cmd(p,'game-auto')
                assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
        targets = {approach(p,kind) for p in players}
        enemy, = targets
        if outsider:
            assert approach(outsider,kind)==enemy
            assert not view(outsider)['team']
            peers = snapshot(outsider)['world']['entities']
            assert set(peers)==set(self.ids[:2])
            for actor in peers.values():
                assert not {'bag','gold','vault','skills','quests','experience','economy'} & actor.keys()
        if splash:
            a,b = players
            deny(a,'attack',self.ids[1],'INVALID_TARGET')
            hp = battle.health(a)
            assert cast(b,kind,'nova')==enemy
            assert battle.health(a)==hp
            world.record('PVE rejects friendly target and leaves adjacent ally unharmed')
        if skill and skill != 'renewal':
            assert cast(players[0],kind,skill)==enemy
        for p in players:
            assert engage(p,kind,'battle-attack')==enemy
        if skill=='renewal':
            assert cast(players[0],kind,skill)==enemy
            assert cast(players[1],kind,'cleave')==enemy
        if len(players)==1:
            p = players[0]
            deadline = time.monotonic()+105
            while p.locator(f'#monster-list option[value="{enemy}"]').count():
                assert time.monotonic()<deadline, 'solo encounter timeout'
                hp, maximum = battle.health(p)
                assert hp>0
                if hp*2 < maximum:
                    use(p,4338)
                    world.record('combat supplies', kind=4338)
                p.wait_for_timeout(450)
        for p in players:
            battle.victory(p,enemy,timeout=105000)
            assert battle.health(p)[0] > 0
        at = time.monotonic()
        if outsider:
            drop, = [d for d in snapshot(outsider)['world']['drops'] if d['kind']==rare]
            assert drop['locked'] and not drop['mine']
            deny(outsider,'pickup',drop['id'],'PROTECTED')
            for p in players:
                cmd(p,'game-auto')
            world.record('rare protected from nearby nonmember', species=kind)
        for p in players:
            p.wait_for_timeout(350)
            p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
        self.check(enemy,kind,players,before,rare)
        ui.shot(players[0],'kill-'+str(kind)+'-'+str(len(self.deaths)))
        return enemy,at

    def respawn(self,p,kind,prior):
        old,at = prior
        option = p.locator(f'#monster-list option[data-kind="{kind}"]').first
        option.wait_for(state='attached',timeout=65000)
        elapsed = time.monotonic()-at
        assert option.get_attribute('value') != old and 27<=elapsed<=45,elapsed
        world.record('natural respawn', kind=kind, observed_seconds=round(elapsed,2))

    def lower(self):
        a,b,c = self.pages
        self.fight([a],212,skill='cleave')
        go(a,'083')
        self.fight([a],210)
        go(a,'082')
        go(a,'081')
        go(a,'060')
        shop(a,(98,36))
        self.fight([b],218,skill='siphon',rare=246)
        go(b,'086')
        go(b,'087')
        self.fight([c],421,skill='pierce')
        go(c,'075')
        move(c,27,116)
        self.fight([c],423,rare=6268)
        go(c,'073')
        go(c,'072')
        shop(c,(100,164))
        travel(c,'057')
        travel(c,'111')
        shop(c,(133,114))
        travel(c,'057')

    def upper(self):
        a,b,c = self.pages
        aid,bid,cid = self.ids
        for p in (a,b):
            quest(p,306,0)
        quest(c,307,0)
        party.act(a,'create')
        party.join(a,b,bid)
        self.group = view(a)['party']['id']
        party.check_roster(b,[aid,bid],aid,self.group)
        for p in (a,b):
            party.close(p)
        assert not view(c)['team'] and not view(c)['party']['members']
        first = self.fight([a,b],1911,rare=6301,splash=True,skill='renewal')
        for p in (a,b):
            assert market.count(p,8633) >= 1
            use(p,4339)
        self.respawn(a,1911,first)
        second = self.fight([a,b],1911,rare=6301)
        assert first[0] != second[0]
        assert sum(market.count(p,6301) for p in (a,b)) == 2
        for p in (a,b):
            quest(p,306,1)
            for _ in range(8):
                hp,limit = battle.health(p)
                if hp==limit:
                    break
                use(p,4338)
                assert battle.health(p)[0]==min(limit,hp+300)
        for zone in ('093','092','091'):
            for p in (a,b):
                world.nav(p,zone)
            for p in (a,b):
                arrive(p,zone)
        for p in (a,b):
            shop(p,(137,130))
            travel(p,'057')
            travel(p,'244')
            shop(p,(88,160))
            go(p,'245')
        party.check_roster(a,[aid,bid],aid,self.group)
        before = snapshot(c)['world']['game']
        prior=audit.accounts([cid])[cid]
        assert before['quests']['states']=={'307':1}
        remote = self.fight([a,b],2035,rare=6301,outsider=c)
        after=snapshot(c)['world']['game']
        for field in ('states','flags'):
            assert before['quests'][field]==after['quests'][field]
        for field in ('bag','grants','version'):
            assert before[field]==after[field]
        current=audit.accounts([cid])[cid]
        for field in ('state','wallet','experience','rewards','adventure','items','gp'):
            assert prior[field]==current[field],field
        assert not market.count(c,6301)
        world.record('bystander moved, no rewards, task or inventory changes')
        self.respawn(c,2035,remote)
        for p in (a,b):
            go(p,'244')
        self.fight([c],2035,skill='siphon',rare=6301)
        assert campaign.level(c)==200 and market.count(c,6301)==1
        quest(c,307,1)
        go(c,'244')
        for p in self.pages:
            travel(p,'057')
        party.act(b,'leave')
        party.act(a,'leave')
        for p in self.pages:
            party.close(p)

    def finish(self):
        snapshots = [reconcile.summary(p) for p in self.pages]
        ledger = audit.reconcile(snapshots,ui.ART/f'ledger-{self.slot}.json')
        assert sum(r['kills'] for r in ledger.values()) == len(self.deaths)
        assert {r['id']:r for r in settlements(self.ids)} == self.deaths
        if self.slot:
            for cid,q in zip(self.ids,(306,306,307)):
                assert ledger[cid]['grants'].count('quest:'+str(q)) == 1
        reconcile.save(ui.ART/f'deaths-{self.slot}.json',list(self.deaths.values()))
        for p in self.pages:
            ui.logout(p)
        assert not ui.errors


def run(browser,accounts):
    pages = [world.page(browser) for _ in accounts]
    assert len({p.context for p in pages})==3
    for p in pages:
        p.on('dialog',lambda d:d.accept())
    slots={'lower':(0,), 'upper':(1,), 'both':(0,1)}[os.environ.get('S8_ROUND','both')]
    for slot in slots:
        sample = Round(pages,accounts,slot)
        if slot:
            sample.upper()
        else:
            sample.lower()
        sample.finish()
    assert ui.paths['/api/login']==len(slots)*3 and not ui.errors and not ui.paths['/live-connection.js']
    reconcile.save(ui.ART/'report.json',dict(synthetic=True,net_time_credit=0,chrome=browser.version,
        levels=[s[0] for slot in slots for s in PLAN[slot]], events=world.events))


def main():
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('s8c requires one private fixture path and Python assertions')
    assert ROOT==Path('/Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web')
    assert ui.BASE=='http://[::1]:18872' and audit.SOCKET==ROOT/'var/s1/e2e/socket'
    path = Path(sys.argv[1])
    accounts = private_accounts(path)
    ui.ART = path.parent/'browser'
    ui.ART.mkdir(mode=0o700,exist_ok=False)
    ui.credentials = {k:(r['account'],r['password']) for k,r in zip('ABC',accounts)}
    with world.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            run(chrome,accounts)
        except Exception:
            for i,ctx in enumerate(chrome.contexts):
                for p in ctx.pages:
                    if world.screen(p).is_visible():
                        ui.shot(p,f'failure-{i}')
                        world.record('failure',map=world.state(p)['map'],cell=world.state(p)['cell'])
            raise
        finally:
            chrome.close()


if __name__=='__main__':
    main()

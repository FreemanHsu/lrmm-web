"""Repeat one state-based decision at a time. Read visible controls afresh after each kill."""
from collections import Counter
from functools import cache
import json
from pathlib import Path
import re
import time

from tests.e2e.campaign import campaign
from tests.e2e.progression.levels import arrive, go, move

ui, world, battle, market, pets = campaign.ui, campaign.world, campaign.battle, campaign.market, campaign.pets
EQUIPMENT = {20: (8368, 262, 242), 40: (8390, 264, 244), 60: (8412, 266, 246)}
QUESTS = (1, 2, 401, 138, 139, 201, 202)
CAT = json.loads((Path(__file__).resolve().parents[3]/'content/v010.json').read_text())['catalog']
PATROLS = {}
for row in CAT['encounters']:
    PATROLS.setdefault((row['Zone'],row['Kind']),[]).append(row)


@cache
def patrol_stops(zone, x, y, *kinds):
    """Keep a route's preferred area, then visit all published alternatives."""
    sites = [tuple(m['Cell']) for k in kinds for m in PATROLS.get((zone,k),())]
    if not sites:
        # External chapter probes may supply a separately published target.
        return ((x,y),)
    return tuple(sorted(sites,key=lambda c:max(abs(x-c[0]),abs(y-c[1]))))


def settlement(lines, xp, net, balance):
    """A revival and a payout can be in the same confirmed game message."""
    for text in lines:
        hits = re.findall(r'获得 (\d+) 经验，宠物合计 (\d+)，(\d+) GP',text)
        if not hits:
            continue
        fee = re.search(r'已在马吉利塔复活，支付 (\d+) GP',text)
        paid = int(fee[1]) if fee else 0
        if sum(int(h[0]) for h in hits)!=xp or sum(int(h[2]) for h in hits)-paid!=net:
            return {}
        if fee and paid!=min(30,(balance+paid)//2):
            return {}
        return dict(gross_gp=net+paid,revive_fee=paid,pet_xp=sum(int(h[1]) for h in hits))
    return {}


def cleave_ready(page):
    button = page.locator('#quick-cleave')
    return button.count() == 1 and button.is_enabled()


class Game:
    def __init__(self, p, clock, folder):
        self.a, self.clock, self.folder = p, clock, folder
        self.events = (folder/'events.jsonl').open('x', buffering=1)
        self.levels = (folder/'levels.jsonl').open('x', buffering=1)
        self.kills = self.level = self.last_report = 0
        self.counts = Counter()
        self.patrol_index = Counter()
        self.field = None
        self.serviced = set()
        self.last_progress = time.monotonic()

    def mark(self, event, **data):
        data.setdefault('active', self.clock.active)
        self.events.write(json.dumps(dict(event=event, t=time.monotonic()-self.clock.start,
                                          **data), ensure_ascii=False)+'\n')

    def progress(self):
        p = self.a
        self.clock.phase = None
        lv = campaign.level(p)
        now = time.monotonic()
        if lv != self.level or now - self.last_report > 60:
            quests = {n:self.state(n) for n in QUESTS}
            party = p.locator('#party-toggle').text_content()
            assert '队伍 ' not in party
            row = dict(level=lv, xp=battle.xp(p), gp=market.gold(p), zone=self.zone(),
                       quests=quests, crystals=market.count(p,8624), team=[int(r['kind']) for r in self.team()],
                       kills=self.kills, streams=ui.paths['/api/events']-self.streams_before_login, logins=ui.paths['/api/login'],
                       party=party, version=int(p.locator('#battle-panel').get_attribute('data-version')), **self.clock.stats())
            if lv != self.level:
                # A single payout may cross several cumulative XP thresholds.
                for threshold in range(self.level+1 if self.level else lv, lv+1):
                    self.levels.write(json.dumps(dict(row, level=threshold, observed_level=lv))+'\n')
                if lv in (10,20,30,40,50):
                    ui.shot(p, f'level-{lv}')
            self.mark('progress', **row)
            print(json.dumps(row), flush=True)
            self.last_report = now
            self.level = lv
        assert now - self.last_progress < 900, 'no kill or quest in fifteen minutes'

    def state(self, n):
        return int(campaign.quest(self.a, n)['state'])

    def team(self):
        return [r for r in pets.roster(self.a) if r['place']=='team']

    def zone(self):
        return world.state(self.a)['map']

    def cmd(self, control, p=None, status=200):
        for _ in range(6):
            value = battle.command(p or self.a, control, None)
            if value.get('code') != 'STALE_ASSETS':
                break
            self.mark('stale', control=control)
            self.a.wait_for_timeout(280)
        self.mark('command', control=control, code=value.get('code'), version=value.get('version'))
        if status is not None:
            assert not value.get('code'), control
        return value

    def arrive(self, p, zone, cell=None):
        arrive(p, zone, cell)

    def go(self, zone, x=None, y=None):
        self.clock.phase = 'walk'
        if self.zone() != zone:
            self.mark('travel', origin=self.zone(), destination=zone)
            go(self.a,zone)
        if x is not None:
            move(self.a,x,y)

    def equip(self, kind):
        p = self.a
        self.clock.phase = 'gear'
        market.panel(p)
        market.choose(p, kind)
        self.cmd('item-equip')
        assert p.locator(f'#gear-list [data-kind="{kind}"]').count()
        market.panel(p, False)

    def start(self):
        p = self.a
        self.clock.phase = 'starter'
        if p.locator('#grant-gold').is_enabled():
            self.cmd('grant-gold')
        market.panel(p)
        for key in ('grant-equipment','grant-supplies'):
            if p.locator('#'+key).is_enabled():
                self.cmd(key)
        market.panel(p, False)
        for kind, part in [(5911,'weapon'), (5905,'armor')]:
            if market.count(p,kind) and not p.locator('#unequip-'+part).count():
                self.equip(kind)
        if p.locator('#game-auto').get_attribute('aria-pressed') == 'false':
            self.cmd('game-auto')
        if p.locator('#pet-grant-2').is_enabled():
            self.cmd('pet-grant-2')
        if self.zone() == '057' and self.state(1) == 0:
            self.go('057',91,110)
            self.stock()
        self.deploy()

    def deploy(self):
        p = self.a
        self.clock.phase = 'pets'
        crew = self.team()
        for r in sorted(pets.roster(p), key=lambda r:r['place']!='team'):
            pocket = r['place']=='pocket'
            if r['place']=='vault' or pocket and len(crew)>=3:
                continue
            if not int(r['hp']):
                p.locator('#pet-list').select_option(r['id'])
                if p.locator('#pet-revive').is_enabled():
                    self.cmd('pet-revive')
                elif p.locator('#pet-scroll').is_enabled():
                    self.cmd('pet-scroll')
                else:
                    # No funds or scroll. Never click a disabled control.
                    self.mark('revive_deferred', species=int(r['kind']), zone=self.zone())
                    continue
            if pocket:
                p.locator('#pet-list').select_option(r['id'])
                p.locator('#pet-slot').fill('')
                self.cmd('pet-team')
                crew = self.team()
                self.mark('deploy', species=int(r['kind']), count=len(crew))
                if len(crew)==3:
                    ui.shot(p,'team')
            if r['gear']=='0' and market.count(p,1330):
                p.locator('#pet-list').select_option(r['id'])
                self.cmd('pet-equip')

    def train(self):
        self.clock.phase = 'stats'
        points = battle.meter(self.a,'#game-points')[0]
        for left in range(points,0,-1):
            self.cmd('stat-'+('str','dex','aim')[left%3])
        if self.level >= 21:
            skill = campaign.skill(self.a,'cleave')
            if (int(skill['level']) < (2 if self.level>=60 else 1)
                    and market.gold(self.a)>1000+int(skill['cost'])):
                self.a.locator('#skill-list').select_option('cleave')
                self.cmd('skill-learn')

    def submit(self, n):
        p = self.a
        self.clock.phase = 'walk'
        if n==139 and self.state(n)==1:
            # The quest grants a pet, so reserve an empty pocket slot.
            self.go('057',91,110)
            pocket = [r for r in pets.roster(p) if r['place']=='pocket']
            if len(pocket)>=20:
                self.clock.phase = 'pets'
                p.locator('#pet-list').select_option(pocket[-1]['id'])
                p.locator('#pet-slot').fill('')
                self.cmd('pet-vault')
                assert sum(r['place']=='pocket' for r in pets.roster(p))<20
                self.mark('pocket_reserved', quest=n)
                self.clock.phase = 'walk'
        campaign.approach(self,n)
        self.clock.phase = 'quest'
        before, xp = self.state(n), battle.xp(p)
        stock = market.count(p,8624)
        assert before < 2 and campaign.quest(p,n)['allowed']=='true'
        self.cmd('quest-submit')
        after = market.count(p,8624)
        self.mark('quest', quest=n, state=self.state(n), xp=battle.xp(p), reward=battle.xp(p)-xp,
                  crystals_before=stock, crystals_after=after)
        assert self.state(n)==before+1
        if before and n in (201,202):
            assert stock-after == {201:3,202:5}[n] and battle.xp(p)>xp
        if before:
            self.clock.phase = None
            ui.shot(p,'quest-'+str(n))
        self.last_progress = time.monotonic()

    def heal(self):
        p = self.a
        hp, cap = battle.health(p)
        if hp >= cap*.58:
            return
        self.clock.phase = 'supply'
        for kind in (4338,8344):
            if market.count(p,kind):
                market.panel(p)
                market.choose(p,kind)
                result = self.cmd('item-use',status=None)
                market.panel(p,False)
                if result.get('code'):
                    # A kill can level the hero to full HP during the panel click.
                    assert result['code']=='ALREADY_FULL' and battle.health(p)[0]>=hp
                self.mark('potion', kind=kind, applied=not result.get('code'), hp_before=hp)
                return
        self.clock.phase = None
        battle.rest(p)
        self.mark('rest')

    def hunt(self, zone, x, y, *kinds):
        p = self.a
        key = (zone,x,y,kinds)
        stops = patrol_stops(zone,x,y,*kinds)
        index = self.patrol_index[key]
        x,y = stops[index]
        if self.zone()!=zone or self.field!=(zone,x,y):
            self.go(zone,x,y)
            self.field = (zone,x,y)
        self.heal()
        self.clock.phase = None
        selector = ','.join(f'#monster-list option[data-kind="{k}"]' for k in kinds)
        from playwright.sync_api import TimeoutError as PageTimeout
        try:
            p.locator(selector).first.wait_for(state='attached', timeout=1200 if len(stops)>1 else 18000)
        except PageTimeout:
            # An empty field, resync or interrupted walk may hide the patrol.
            self.patrol_index[key] = (index+1)%len(stops)
            self.mark('anchor_retry', expected=zone, zone=self.zone(), cell=world.state(p)['cell'])
            self.field=None
            return
        self.clock.phase = 'select'
        here = list(map(int,world.state(p)['cell'].split(',')))
        rows = p.locator(selector).evaluate_all('opts=>opts.map(o=>({...o.dataset}))')
        if not rows:
            return
        def distance(r):
            return max(abs(a-b) for a,b in zip(here,map(int,r['cell'].split(','))))
        mob = min(rows,key=distance)
        kind = int(mob['kind'])
        p.locator('#monster-list').select_option(mob['id'])
        self.mark('select', zone=zone, kind=kind, distance=distance(mob))
        if distance(mob)>5:
            return self.chase()
        before, gp = battle.xp(p), market.gold(p)
        bag = self.bag()
        cores = len(pets.roster(p))
        self.clock.phase = 'combat'
        result = self.cmd('battle-attack', status=None)
        if result.get('code')=='INVALID_TARGET':
            return self.chase()
        assert not result.get('code')
        start = time.monotonic()
        if (self.level>=21 and self.kills%4==0 and campaign.mana(p)[0]>=18
                and cleave_ready(p)
                and p.locator('#battle-panel').get_attribute('data-target')==mob['id']
                and p.locator('#monster-list').input_value()==mob['id']):
            cast = self.cmd('quick-cleave',status=None)
            assert cast.get('code') in (None,'INVALID_TARGET','SKILL_COOLDOWN')
        while battle.xp(p)==before:
            if not p.locator('#battle-panel').get_attribute('data-target'):
                break
            assert time.monotonic()-start < 100
            hp, cap = battle.health(p)
            if 0<hp<cap*.42 and (market.count(p,4338) or market.count(p,8344)):
                self.heal()
                self.clock.phase = 'combat'
            p.wait_for_timeout(230)
        self.clock.phase = None
        p.wait_for_timeout(260)
        if battle.xp(p)>before:
            self.last_progress = time.monotonic()
            self.kills += 1
            self.counts[kind] += 1
            xp, wallet = battle.xp(p), market.gold(p)
            payout = settlement(p.locator('#combat-log > div').all_text_contents(),xp-before,wallet-gp,wallet)
            self.mark('kill', zone=zone, kind=kind, count=self.counts[kind], level=campaign.level(p),
                      xp=xp, reward=xp-before, gp=wallet, prior_gp=gp, settled_zone=self.zone(), **payout,
                      coins=wallet-gp, crystals=market.count(p,8624),
                      received=dict(self.bag()-bag), new_cores=len(pets.roster(p))-cores,
                      hp=battle.health(p), team=[int(r['kind']) for r in self.team()])
        else:
            self.mark('interrupted', zone=self.zone(), hp=battle.health(p))

    def bag(self):
        items = self.a.locator('#game-bag li[data-kind]').evaluate_all(
            'els=>els.map(e=>[Number(e.dataset.kind),Number(e.dataset.qty)])')
        bag = Counter()
        for kind, qty in items:
            bag[kind] += qty
        return bag

    def chase(self):
        p = self.a
        self.clock.phase = 'chase'
        with p.expect_response(ui.BASE+'/api/move') as r:
            p.locator('#battle-approach').click()
        assert r.value.status == 200
        body = r.value.request.post_data_json
        self.arrive(p,self.zone(),(body['x'],body['y']))
        self.mark('chase', cell=[body['x'],body['y']])

    def stock(self):
        p = self.a
        self.clock.phase = 'supply'
        lv = campaign.level(p)
        market.panel(p)
        p.locator('#shop-open').click()
        sell = p.locator('#shop-sell input').evaluate_all(
            'opts=>opts.map(o=>({...o.dataset,qty:+o.max,rare:o.ariaLabel.includes("★")}))')
        lines = [r for r in sell if int(r['kind']) in (5917,5905,5911,262,242,264,244,8368,8390,266,246,268,248)
                 and not int(r.get('upgrade',0)) and not int(r.get('misses',0))]
        if lines:
            for r in lines:
                market.fill(p,'shop-sell input[data-slot="'+r['slot']+'"]',r['qty'])
            gp = market.gold(p)
            if any(r['rare'] for r in lines):
                p.locator('#sell-submit').click()
                self.cmd('sell-confirm')
            else:
                self.cmd('sell-submit')
            income = market.gold(p)-gp
            assert income == sum(r['qty']*int(r['price']) for r in lines)
            self.mark('sale', kinds=[int(r['kind']) for r in lines], income=income)
            p.locator('#shop-open').click()
        money = market.gold(p)
        order = {}
        belt = lv==1 and not any(r['gear']=='1330' for r in self.team())
        for slot,kind,limit in [(2,431,4),(4,434,4),(5,1330,int(belt)),(6,4338,40 if lv>=20 else 0)]:
            line = p.locator(f'#shop-buy input[data-slot="{slot}"][data-kind="{kind}"]')
            price = int(line.get_attribute('data-price'))
            qty = max(0,min(limit-market.count(p,kind), (money-120)//price))
            if qty:
                order[slot] = qty
                money -= qty*price
        market.panel(p,False)
        if order:
            campaign.buy(self,order)
            assert market.gold(p)==money
            self.mark('purchase', order=order, gp=market.gold(p))
        if lv>=20:
            tier = max(i for i in EQUIPMENT if i<=lv)
            self.serviced.add(tier)
            for kind in EQUIPMENT[tier]:
                if p.locator(f'#gear-list [data-kind="{kind}"]').count():
                    continue
                if not market.count(p,kind):
                    row = p.locator(f'#shop-buy input[data-kind="{kind}"]')
                    if market.gold(p) < int(row.get_attribute('data-price'))+500:
                        continue
                    campaign.buy(self,{int(row.get_attribute('data-slot')):1})
                self.equip(kind)

    def complete(self):
        team=self.team()
        return (self.level>=50 and len(team)==3 and all(int(r['hp'])>0 for r in team) and
                all(self.state(n)==2 for n in QUESTS))

    def step(self):
        p, lv = self.a, self.level
        self.train()
        self.deploy()
        if self.state(1)==0:
            return self.submit(1)
        if self.state(401)==0:
            return self.submit(401)
        if self.state(1)==1:
            for item,kind in ((376,5),(354,149),(355,201),(356,252)):
                if not market.count(p,item):
                    return self.hunt('003',40,187,5) if kind==5 else self.hunt('003',27,182,kind)
            if len(self.team())<3:
                return self.hunt('003',27,182,2,85)
            return self.submit(1)
        if self.state(401)==1:
            return self.submit(401)
        if self.state(2)==0:
            return self.submit(2)
        if self.state(2)==1:
            if lv<7:
                return self.hunt('017',37,136,53)
            if not market.count(p,357):
                return self.hunt('023',35,171,197)
            return self.submit(2)
        if lv < 10:
            return self.hunt('017',37,136,53)
        if self.state(138)<2:
            return self.submit(138)
        if lv < 15:
            return self.hunt('014',154,219,203)
        if self.state(139)==0:
            return self.submit(139)
        if (self.state(139)==1 and market.count(p,4418)<10) or lv<21:
            return self.hunt('025',162,222,101)
        if self.state(139)==1:
            return self.submit(139)
        tier = max(i for i in EQUIPMENT if i<=lv)
        upgrade = (tier not in self.serviced and
                   not p.locator(f'#gear-list [data-kind="{EQUIPMENT[tier][0]}"]').count())
        if (self.zone()=='057' or upgrade or
                (market.count(p,4338)<2 and market.gold(p)>=1200) or
                battle.meter(p,'#game-capacity')[0]>56 or
                (not market.count(p,434) and any(int(r['hp'])==0 for r in self.team()))):
            if self.zone()!='057' and market.count(p,431):
                self.clock.phase = 'supply'
                pets.home(p)
            self.go('057',91,110)
            self.stock()
            self.deploy()
        for n,minimum,qty in [(201,21,3),(202,40,5)]:
            if lv>=minimum and self.state(n)<2:
                if self.state(n)==0 or market.count(p,8624)>=qty:
                    return self.submit(n)
                if n==201:
                    return self.hunt('052',141,35,259,33)
                return self.hunt('033',166,215,109,145)
        if lv<27:
            return self.hunt('052',141,35,259,33)
        if lv<32:
            return self.hunt('015',55,175,141,185,200)
        if lv<40:
            return self.hunt('021',84,219,105,169,240)
        if lv<50:
            return self.hunt('033',166,215,109,145)
        if lv<59:
            return self.hunt('033',178,215,173,211)
        if lv<66:
            return self.hunt('031',42,89,270,333)
        if lv<75:
            return self.hunt('036',217,209,268,328)
        return self.hunt('035',208,117,281)

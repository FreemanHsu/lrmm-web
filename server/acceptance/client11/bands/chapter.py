"""Short pre-levelled quest route derived from v010/play/chapter. No time credit."""
from collections import Counter
import json
import time

from server.acceptance.client11.lab import ROOT
from .journeys import battle, campaign, Early, Journal, levels, market, pets, ui, world


CAT = json.loads((ROOT/'server/content/v010.json').read_text())['catalog']
PLAN = (401,402,404,405,405,406,501,502,502,503,505,506,506,507,509,510)
TASK = {q['id']:q for q in CAT['quests'] if q['id'] in PLAN}
MOBS = {(m['Zone'],m['Kind']):m for m in CAT['encounters']}
HUB = {z:hub for hub,zones in [('130',('001','183','251','252')),
                                ('057',('246','096','097','098','099'))] for z in zones}
SOURCES = {402:{5405:113},406:{5407:248,5405:225},501:{5401:237},505:{5402:239}}


def route(origin, dest):
    """Only return station legs. The caller handles walking to/from the hub."""
    if origin==dest:
        return []
    legs=[]
    while origin in HUB:
        origin=HUB[origin]
        legs.append(origin)
    to=HUB.get(dest,dest)
    if origin!=to:
        if origin!='057':
            legs.append('057')
        if to!='057':
            legs.append(to)
    if dest in HUB:
        legs.append(dest)
    return legs


class Chapter(Early):
    def __init__(self,p):
        super().__init__(p,Journal(),ui.ART)
        self.paid=Counter()

    def progress(self):
        super().progress()
        assert not ui.errors and ui.paths['/api/login']==1
        if (self.folder/'STOP').exists():
            raise InterruptedError('chapter stopped')

    def go(self,zone,x=None,y=None):
        origin=self.zone()
        self.clock.phase='walk'
        stations=(*HUB,'130','057')
        if zone!=origin and (zone in HUB or origin in HUB or origin=='130'):
            if origin not in stations:
                self.go('057')
                origin='057'
            for leg in route(origin,zone if zone in stations else '057'):
                start=self.zone()
                money=market.gold(self.a)
                assert money >= (40 if start=='057' else 0)
                levels.travel(self.a,leg)
                self.mark('station',origin=start,destination=leg,cost=money-market.gold(self.a))
                self.field=None
        if self.zone()!=zone:
            if zone=='057' and market.count(self.a,431):
                self.clock.phase='supply'
                pets.home(self.a)
                self.mark('scroll',origin=origin)
            else:
                super().go(zone)
            self.field=None
        if x is not None:
            self.clock.phase='walk'
            levels.move(self.a,x,y)
        assert self.zone()==zone

    def fight(self,z,k,anchor=None):
        self.progress()
        x,y=anchor or MOBS[z,k]['Cell']
        super().hunt(z,x,y,k)
        self.progress()

    def gather(self,item,count,z,k,anchor=None):
        before=market.count(self.a,item)
        while market.count(self.a,item)<count:
            self.fight(z,k,anchor)
        self.mark('materials',item=item,before=before,after=market.count(self.a,item),
                  required=count,source=z,kind=k)

    def turn(self,n,finish):
        q=TASK[n]
        p=self.a
        self.progress()
        self.go(q['map'])
        self.field=None
        if finish and q['core']:
            assert sum(r['place']=='pocket' for r in pets.roster(p))<20
        self.clock.phase='walk'
        campaign.approach(self,n)
        self.clock.phase='quest'
        option=campaign.quest(p,n)
        prior=1 if finish else 2 if self.paid[n] else 0
        assert int(option['state'])==prior and option['allowed']=='true'
        assert option['near']=='true' and option['map']==q['map']
        assert q['title'] in p.locator('#quest-list option:checked').text_content()
        assert q['npc'] in p.locator('#quest-npc').inner_text()
        assert p.locator('#quest-submit').inner_text()==('交付任务' if finish else '再次接取' if prior else '接取任务')
        objective=p.locator('#quest-objective').inner_text()
        if q['repeat']:
            assert f'已完成 {self.paid[n]} 次' in objective
        if finish and q['kill']:
            assert f"{q['kills']}/{q['kills']}" in objective
        if finish and q['boss']:
            assert '已讨伐' in objective
        xp=battle.xp(p)
        costs=q['materials'][int(finish)]
        before=self.bag()
        cores={r['id'] for r in pets.roster(p)}
        self.cmd('quest-submit')
        self.clock.phase=None
        after=self.bag()
        for item,qty in costs:
            assert before[item]>=qty and before[item]-after[item]==(qty if q['consume'][int(finish)] else 0)
        game=levels.snapshot(p)['world']['game']
        state=2 if finish else 1
        assert self.state(n)==game['quests']['states'][str(n)]==state
        assert battle.xp(p)-xp==(q['xp'] if finish else 0)
        if finish:
            self.paid[n]+=1
            assert game['grants']['quest:'+str(n)]
            if q['item']:
                assert after[q['item']]==before[q['item']]+1
            if q['core']:
                new,=[r for r in pets.roster(p) if r['id'] not in cores]
                assert int(new['kind'])==q['core'] and not int(new['hp'])
            if q['title_reward']:
                title=q['title_reward']
                assert title in game['quests']['titles'] and title in p.locator('#quest-title').inner_text()
            if q['repeat']:
                assert f'已完成 {self.paid[n]} 次' in p.locator('#quest-objective').inner_text()
            else:
                assert p.locator('#quest-submit').is_disabled()
            ui.shot(p,f'chapter-{n}-{self.paid[n]}')
        if n>=400:
            flags=game['quests']['flags']
            times=self.paid[n]
            assert flags[str(n+2000)]==times+int(not finish)
            assert flags.get(str(n+3000),0)==times
            assert flags.get(str(n+4000),0)==times*(q['kills'] or int(bool(q['boss'])))
        self.mark('quest',quest=n,state=state,round=self.paid[n],zone=self.zone(),
                  xp=battle.xp(p),reward=battle.xp(p)-xp,version=game['version'],
                  costs=[[k,before[k],after[k]] for k,_ in costs],
                  title=q['title_reward'] if finish else '',core=q['core'] if finish else 0)
        self.last_progress=time.monotonic()
        self.progress()

    def mission(self,n):
        q=TASK[n]
        assert campaign.level(self.a)>=q['level']
        self.turn(n,False)
        if n==401:
            self.gather(376,1,'003',5)
        elif n in SOURCES:
            for item,qty in q['materials'][1]:
                self.gather(item,qty,q['map'],SOURCES[n][item])
        elif q['kill'] or q['boss']:
            goal=q['kills'] or 1
            # Read the cumulative journal after settlement. Re-accepting a
            # bounty does not zero its counter, and respawns may reuse IDs.
            credit=self.paid[n]*goal
            while credit<(self.paid[n]+1)*goal:
                self.fight(q['map'],q['kill'] or q['boss'])
                flags=levels.snapshot(self.a)['world']['game']['quests']['flags']
                new=flags.get(str(4000+n),0)
                assert credit<=new<=credit+1
                if new>credit:
                    self.mark('objective',quest=n,kind=q['kill'] or q['boss'],
                              previous=credit,total=new,round=self.paid[n]+1)
                credit=new
        self.turn(n,True)


def run(browser,account,net):
    p=ui.open_page(browser)
    net.listen(p,'B')
    hero,=[c for c in ui.login(p,'B') if c['slot']==0]
    spec=levels.PLAN[0][1]
    assert hero['id']==account['ids'][0] and (hero['level'],hero['type'])==spec[:2]
    world.enter(p,hero['name'],hero['id'],spec[2])
    start=levels.snapshot(p)
    assert start['world']['game']['version']==1 and not start['world']['game']['quests']['states']
    levels.equip(p,spec)
    market.panel(p)
    levels.cmd(p,'grant-supplies')
    market.panel(p,False)
    pets.home(p)
    g=Chapter(p)
    try:
        campaign.buy(g,{2:2})
        for n in PLAN:
            g.mission(n)
        g.go('057',91,110)
        assert g.paid==Counter(PLAN)
        snap=levels.snapshot(p)
        assert snap['epoch']==start['epoch']
        assert TASK[510]['title_reward'] in snap['world']['game']['quests']['titles']
        result=dict(character=hero['id'],quests=list(PLAN),level=campaign.level(p),
                    kills=g.kills,paid=dict(g.paid),title=TASK[510]['title_reward'])
    finally:
        g.events.close()
        g.levels.close()
    ui.logout(p)
    p.context.close()
    return [result]

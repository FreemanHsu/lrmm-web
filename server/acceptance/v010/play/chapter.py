"""One fresh e2e character. Chapter pace comparison only, never a duration certificate."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tests.e2e.progression import levels
from server.acceptance.v010.play.timing import Clock, replay
from server.acceptance.v010.play.route import CAT, PATROLS, Game, battle, campaign, market, pets, ui, world


def require_installation():
    if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web'):
        raise SystemExit('isolated acceptance tree and assertions required')


FIRST = (1,401,402,2,403,138,404,405,405,139,406,407)
SECOND = (501,502,502,503,201,504,505,506,506,507,508,509,202,510)
TASK = {q['id']:q for q in CAT['quests'] if q['id'] in FIRST+SECOND}
# Use the first site in publication order, as the offline driver does.
# Game.hunt retains every other site for walking after a field is cleared.
MOBS = {key:sites[0] for key,sites in PATROLS.items()}
HUB = {z:hub for hub,zones in [('130',('001','183','251','252')),
                                ('057',('246','096','097','098','099'))] for z in zones}
BOOKS = {0:'2+85',401:'177+125',501:'238+101'}
TARGET = {10:(20,40),20:(60,120),50:(360,600)}
SOURCES = {402:{5405:113},406:{5407:248,5405:225},501:{5401:237},
           505:{5402:239},508:{5402:6,5401:341}}
# Level before each task, zone, ordinary targets nearest to the level band.
# Quests and the guild/crystal routes always take priority over filler kills.
TRAIN = [(3,'003',85),(5,'001',113),(7,'001',232),(9,'001',245),
         (11,'001',125),(13,'183',256),(15,'251',225),(18,'251',217),
         (19,'252',234),(20,'252',65),(21,'252',221),(23,'246',237),
         (25,'246',236),(27,'096',263),(30,'096',238),(33,'097',239),
         (36,'097',73),(38,'097',278),(40,'098',341),(43,'098',6),
         (45,'098',224),(47,'099',242),(49,'099',340),(50,'099',457)]


def plan(cap):
    assert cap in (20,50)
    return FIRST + (SECOND if cap==50 else ())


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


def nearest(level):
    # Same stage partition, early-level limit and stable publication order
    # as simRun.nearest. This selector only applies between quest objectives.
    assert 1<=level<50
    lower,upper=(1,20) if level<=20 else (21,50)
    m=min((m for m in CAT['encounters'] if lower<=m['Level']<=upper
           and not m['Boss'] and (level>20 or m['Level']<=level)),
          key=lambda m:abs(m['Level']-level))
    return m['Zone'],m['Kind']


def validate():
    assert len(TASK)==len(set(plan(50)))
    directions={f'{r[0]}+{r[1]}' for r in CAT['companions']['recipes']}
    assert set(BOOKS.values())|{'193+177'}<=directions
    done=Counter()
    for n in plan(50):
        q=TASK[n]
        assert not q['previous'] or done[q['previous']]
        assert not done[n] or q['repeat']
        done[n]+=1
        if q['kill'] or q['boss']:
            assert MOBS[q['map'],q['kill'] or q['boss']]['Boss']==bool(q['boss'])
        for item,qty in q['materials'][1] if n>=402 else []:
            assert qty>0 and item in dict(MOBS[q['map'],SOURCES[n][item]]['Drops'])
    for n,count in done.items():
        assert count==1+TASK[n]['repeat']
    for z in ('057','130',*HUB):
        for dest in ('057','130',*HUB):
            origin=z
            for leg in route(z,dest):
                assert leg in [x['map'] for x in CAT['travel'][origin]]
                origin=leg
            assert origin==dest
    for lv in range(1,50):
        _,z,k=next(r for r in TRAIN if lv<r[0])
        mob=MOBS[z,k]
        assert not mob['Boss'] and abs(mob['Level']-lv)<=4


def verify_flow(rows, cap, final_xp, kills, nearest_mode=False):
    """Each XP delta belongs to exactly one UI action, including bounty repeats."""
    paid=Counter()
    by_zone=Counter()
    earned=Counter()
    accepted=set()
    by_species=Counter()
    source_xp=Counter()
    xp=0
    sequence=[]
    selection=None
    training=0
    for r in rows:
        event=r['event']
        if event=='training':
            assert nearest_mode
            selection=nearest(r['level'])
            assert selection==(r['zone'],r['kind'])
            training+=1
            continue
        if event=='kill':
            if selection or r['kind']==53:
                assert nearest_mode and selection==(r['zone'],r['kind'])
            selection=None
            assert r['reward']>0
            by_zone[r['zone']]+=1
            by_species[r['kind']]+=1
            source_xp[r['zone']]+=r['reward']
        elif event=='quest':
            n=r['quest']
            task=TASK[n]
            step=r['state']-1
            assert step in (0,1) and r['zone']==task['map']
            assert r['core']==(task['core'] if step else 0)
            assert r['title']==(task['title_reward'] if step else '')
            assert len(r['costs'])==len(task['materials'][step])
            for (kind,amount),(found,a,b) in zip(task['materials'][step],r['costs']):
                assert kind==found and a>=amount and a-b==(amount if task['consume'][step] else 0)
            if r['state']==1:
                assert n not in accepted and not r['reward'] and r['round']==paid[n]
                accepted.add(n)
            else:
                assert r['state']==2 and n in accepted
                accepted.remove(n)
                paid[n]+=1
                assert r['reward']==TASK[n]['xp']
                assert r['round']==paid[n] and (paid[n]==1 or TASK[n]['repeat'])
                sequence.append(n)
        else:
            continue
        xp+=r['reward']
        earned[event]+=r['reward']
        assert xp==r['xp']
    assert tuple(sequence)==plan(cap) and not accepted
    assert final_xp==xp and sum(by_zone.values())==kills
    assert all(by_zone[z]>0 for z in ('001','183','251','252'))
    if nearest_mode:
        assert training>0
    else:
        assert not by_species[53]
    return dict(kills_by_map=dict(by_zone),kills_by_kind=dict(by_species),
                kill_xp_by_map=dict(source_xp),xp_by_action=dict(earned),
                top_map_kill_share=max(by_zone.values())/kills, rounds=dict(paid))


class Chapter(Game):
    def __init__(self,p,clock,folder):
        require_installation()
        super().__init__(p,clock,folder)
        self.paid=Counter()
        self.books=set()
        self.last_service=-100
        self.nearest_mode=False

    def progress(self):
        super().progress()
        assert not self.clock.bad and not ui.errors and ui.paths['/api/login']==1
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

    def supply(self):
        self.go('057',91,110)
        self.field=None
        self.clock.phase='pets'
        roster=pets.roster(self.a)
        pocket=[r for r in roster if r['place']=='pocket']
        free=80-sum(r['place']=='vault' for r in roster)
        for row in pocket[8:8+free]:
            self.a.locator('#pet-list').select_option(row['id'])
            self.a.locator('#pet-slot').fill('')
            self.cmd('pet-vault')
        self.deploy()
        self.stock()
        self.last_service=self.kills
        self.mark('supply',gp=market.gold(self.a),pocket=sum(
            r['place']=='pocket' for r in pets.roster(self.a)))

    def prepare(self):
        self.progress()
        self.train()
        self.deploy()
        p=self.a
        tier=40 if self.level>=40 else 20 if self.level>=20 else 0
        if (tier and tier not in self.serviced or
            self.kills-self.last_service>=6 and (
                self.level>=20 and market.count(p,4338)<2 and market.gold(p)>1300 or
                not market.count(p,434) and any(int(r['hp'])==0 for r in self.team()) or
                battle.meter(p,'#game-capacity')[0]>=64)):
            self.supply()

    def fight(self,z,k,anchor=None):
        self.prepare()
        x,y=anchor or MOBS[z,k]['Cell']
        super().hunt(z,x,y,k)
        self.progress()

    def reach(self,goal):
        self.progress()
        while self.level<goal:
            if self.nearest_mode:
                z,k=nearest(self.level)
                self.mark('training',level=self.level,zone=z,kind=k)
            else:
                _,z,k=next(r for r in TRAIN if self.level<r[0])
            self.fight(z,k)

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
        if finish and q['core'] and sum(r['place']=='pocket' for r in pets.roster(p))>=19:
            self.supply()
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
        self.reach(q['level'])
        self.prepare()
        self.turn(n,False)
        if n==2:
            self.gather(357,1,'023',197)
        elif n==139:
            self.gather(4418,10,'025',101)
        elif n in (201,202):
            self.gather(8624,3 if n==201 else 5,q['map'],259 if n==201 else 109)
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

    def collection(self,cap):
        p=self.a
        self.go('057',91,110)
        self.clock.phase='pets'
        p.locator('#dex-progress').click()
        p.locator('#dex-view').wait_for()
        for n,key in BOOKS.items():
            if n and not self.paid[n]:
                continue
            p.locator('#dex-volumes').select_option(str(n))
            selected=p.locator('#dex-volumes option:checked')
            prior='已收录' in selected.text_content()
            if not prior:
                assert '可读' in selected.text_content()
                self.cmd('dex-read')
            assert '已收录' in selected.text_content()
            self.mark('book',quest=n,direction=key,already_known=prior)
            self.books.add(key)
        p.locator('#dex-filter').fill('')
        game=levels.snapshot(p)['world']['game']
        dex=game['pets']['dex']
        unlocked={str(row['kind']) for row in dex['pets']}
        formulas={str(r['main'])+'+'+str(r['sub']) for r in dex['recipes']}
        assert self.books<=formulas
        expected={str(r['kind']) for r in pets.roster(p)}
        expected.update(str(TASK[n]['core']) for n in self.paid if TASK[n]['core'])
        assert expected<=unlocked
        if self.paid[2]:
            assert '193+177' in formulas
        for name,keys in (('pets',unlocked),('recipes',formulas)):
            p.locator('#dex-view').select_option(name)
            shown=p.locator('#dex-records li[data-key]').evaluate_all('a=>a.map(x=>x.dataset.key)')
            assert len(shown)==len(keys) and set(shown)==keys
            ui.shot(p,f'chapter-dex-{cap}-{name}')
        titles={TASK[n]['title_reward'] for n in self.paid if TASK[n]['title_reward']}
        assert set(game['quests']['titles'] or [])==titles
        assert all(x in p.locator('#quest-title').inner_text() for x in titles)
        p.locator('#dex-progress').click()
        self.mark('collection',band=cap,species=len(unlocked),recipes=len(formulas),
                  titles=sorted(titles),directions=sorted(self.books))

    def explore(self,cap):
        self.start()
        self.turn(1,False)
        self.turn(401,False)
        for item,k in [(376,5),(354,149),(355,201),(356,252)]:
            self.gather(item,1,'003',k)
        while len(self.team())<3:
            self.prepare()
            if len(self.team())<3:
                self.fight('003',85)
        self.turn(1,True)
        self.turn(401,True)
        self.collection(0)
        self.reach(3)
        self.mission(402)
        # Train on the pasture before the Lv11 leaf encounter.
        self.reach(8)
        self.mission(2)
        self.mission(403)
        self.mission(138)
        self.mission(404)
        self.mission(405)
        self.mission(405)
        self.reach(15)
        self.mission(139)
        self.mission(406)
        self.mission(407)
        self.supply()
        self.collection(20)
        if cap==50:
            for n in SECOND:
                if n==201:
                    self.reach(25)
                if n==202:
                    self.reach(46)
                if n==510:
                    self.supply()
                self.mission(n)
            self.reach(50)
            self.supply()
            self.collection(50)
        self.progress()
        assert self.level>=cap and len(self.team())==3 and all(int(r['hp'])>0 for r in self.team())
        assert self.paid==Counter(plan(cap))


def milestones(rows,cap,total):
    assert rows and rows[0]['level']==1 and rows[-1]['level']>=cap
    assert all(row['level']==i and row['observed_level']>=i and 0<=row['active']<=total
               for i,row in enumerate(rows,1))
    assert all(a['active']<=b['active'] for a,b in zip(rows,rows[1:]))
    result={}
    for lv,(low,high) in TARGET.items():
        if lv<=cap:
            row=rows[lv-1]
            m=row['active']/60
            result[lv]=dict(active_minutes=m,wall_minutes=row['wall']/60,target_minutes=[low,high],
                            delta_to_band=m-low if m<low else m-high if m>high else 0,
                            kills=row['kills'],xp=row['xp'],zone=row['zone'])
    return result


def summary(folder,cap,xp,kills,nearest_mode=False):
    active=replay(folder)
    assert active>0
    with (folder/'events.jsonl').open() as f:
        flow=verify_flow((json.loads(line) for line in f),cap,xp,kills,nearest_mode)
    with (folder/'levels.jsonl').open() as f:
        thresholds=[json.loads(line) for line in f]
        pace=milestones(thresholds,cap,active)
    # A threshold is tied to the exact count of samples that Game.progress
    # saw, even when a single reward crosses more than one level.
    with (folder/'activity.jsonl').open() as f:
        credit=[0]+[json.loads(line)['active'] for line in f]
    for row in thresholds:
        assert 0<=row['samples']<len(credit)
        assert row['active']==credit[row['samples']]
    return dict(comparison_only=True,formal_credit_seconds=0,observed_active_seconds=active,
                thresholds=pace,**flow)


def run(browser,cap,nearest_mode=False):
    require_installation()
    folder=ui.ART
    clock=Clock(folder)
    p=ui.open_page(browser)
    clock.listen(p)
    streams=ui.paths['/api/events']
    assert ui.login(p,'A')==[]
    cid=ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    initial=levels.snapshot(p)
    game=initial['world']['game']
    assert initial['world']['player']['id']==cid and game['version']==0
    assert campaign.level(p)==1 and battle.xp(p)==market.gold(p)==0
    assert not pets.roster(p) and not game['bag'] and not game['grants'] and not game['quests']['states']
    g=Chapter(p,clock,folder)
    g.nearest_mode=nearest_mode
    g.streams_before_login=streams
    clock.begin(cid)
    try:
        try:
            g.mark('fresh',until=cap,nearest=nearest_mode)
            g.progress()
            g.explore(cap)
        finally:
            clock.stop()
            g.events.close()
            g.levels.close()
        final=levels.snapshot(p)
        assert final['epoch']==initial['epoch'] and final['world']['player']['id']==cid
        assert market.gold(p)==int(final['world']['player']['gold'])
        assert int(p.locator('#battle-panel').get_attribute('data-version'))==final['world']['game']['version']
        xp=battle.xp(p)
        assert xp==int(final['world']['player']['experience'])
        assert g.level==final['world']['player']['level']
        assert all(final['world']['game']['quests']['states'][str(n)]==2 for n in plan(cap))
        assert ui.paths['/api/characters/select']==ui.paths['/api/login']==1
        ui.shot(p,'chapter-finish')
        data=summary(folder,cap,xp,g.kills,nearest_mode)
        proof=dict(nearest=nearest_mode,level=g.level,quests=sorted(g.paid),until=cap,kills=g.kills,xp=xp,
                   streams=ui.paths['/api/events']-streams,**data)
        (folder/'chapter.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
        return [proof]
    finally:
        try:
            ui.logout(p)
        finally:
            p.context.close()


def main():
    require_installation()
    from server.acceptance.v010.high.common import launch
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--until',type=int,choices=(20,50),default=20)
    parser.add_argument('--nearest',action='store_true',
                        help='use the simulation level selector for filler encounters')
    args=parser.parse_args()
    validate()
    launch(lambda browser:run(browser,args.until,args.nearest),
           {'A':(os.environ.pop('S1_USER_A'),os.environ.pop('S1_PASS_A'))},'chapter')


if __name__=='__main__':
    require_installation()
    from server.acceptance.v010.high.common import safe
    safe(main)

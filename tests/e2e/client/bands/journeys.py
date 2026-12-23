"""Candidate routes adapted from v010/high and v010/respawn. Historical launchers stay isolated."""
import json
import time

from tests.e2e.campaign import campaign
from tests.e2e.progression import levels
from tests.integration.coverage.browser import approach, cast, engage
from server.acceptance.v010.high.routes import NEW, OLD, SAMPLES, routes
from server.acceptance.v010.play.route import Game

ui, world, battle, market, pets = campaign.ui, campaign.world, campaign.battle, campaign.market, campaign.pets
QUESTS = routes()


# Observe the successful on-canvas draw itself, forwarding all arguments.
# Reading loaded data or a menu label alone cannot prove a sprite was drawn.
DRAW = r"""c=>{
 const ctx=c.getContext('2d'),draw=ctx.drawImage,seen=Object.create(null);
 ctx.drawImage=function(image,...a){
  const result=draw.call(this,image,...a);
  if(image.currentSrc && image.naturalWidth && a.length===8){
   const [x,y,w,h]=a.slice(4);
   if(x<c.width && y<c.height && x+w>0 && y+h>0){
    const match=image.currentSrc.match(/\/(gameplay\/\d+|maps\/\d+\/(?:ground|objects)-atlas)\.png$/);
    if(match) seen[match[1]]=(seen[match[1]]||0)+1;
   }
  }
  return result;
 };
 window.highDraws=seen;
}"""


def zone(p):
    return world.state(p)['map']


class Check:
    def __init__(self, p, band, cid):
        self.p, self.band, self.cid = p, band, cid
        self.start = time.monotonic()
        self.quests, self.kills = [], []
        self.rewards = {}
        self.events = (ui.ART/f'band-{band}.jsonl').open('x', buffering=1)
        self.epoch = levels.snapshot(p)['epoch']
        world.screen(p).evaluate(DRAW)

    def mark(self, action, **values):
        data = dict(action=action, seconds=round(time.monotonic()-self.start,3),
                    zone=zone(self.p), **values)
        self.events.write(json.dumps(data,ensure_ascii=False)+'\n')
        print(data,flush=True)

    def travel(self, dest):
        p = self.p
        origin = zone(p)
        levels.travel(p,dest)
        assert zone(p)==dest
        self.mark('station', origin=origin, gp=market.gold(p))

    def home(self):
        p = self.p
        if zone(p)!='057':
            assert market.count(p,431)>0
            pets.home(p)
            self.mark('scroll')
        levels.move(p,91,110)

    def map(self, n):
        p, q = self.p, QUESTS[n]
        z = q['zone']
        levels.arrive(p,z,q['cell'])
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-canvas').wait_for()
        p.locator('#minimap-map-name').filter(has_text=z).wait_for(state='attached')
        ui.shot(p,f'map-{z}')
        p.locator('#minimap-toggle').click()
        # Sky maps draw a large object background, some have few ground tiles.
        p.wait_for_function("z=>['ground','objects'].some(k=>window.highDraws['maps/'+z+'/'+k+'-atlas'])",arg=z)
        draws = p.evaluate("z=>Object.keys(window.highDraws).filter(k=>k.startsWith('maps/'+z+'/'))",z)
        self.mark('render', layer=world.state(p)['layer'], atlases=draws)

    def quest(self,n,step):
        p, q = self.p, QUESTS[n]
        assert zone(p)==q['zone']
        levels.move(p,*q['cell'])
        p.locator('#quest-list').select_option(str(n))
        state = campaign.quest(p,n)
        assert tuple(map(int,state['cell'].split(',')))==q['cell']
        assert int(state['state'])==step and state['near']=='true' and state['allowed']=='true'
        assert q['title'] in p.locator('#quest-list option:checked').text_content()
        label = p.locator('#quest-npc').inner_text()
        assert zone(p) in label and q.get('npc','') in label
        xp = battle.xp(p)
        before = {r['id'] for r in pets.roster(p)}
        levels.cmd(p,'quest-submit')
        snap = levels.snapshot(p)['world']['game']
        new = int(campaign.quest(p,n)['state'])
        reward = battle.xp(p)-xp
        if step:
            assert reward>0 and n not in self.quests
            if not q['repeat']:
                assert new==2 and p.locator('#quest-submit').is_disabled()
                assert snap['grants']['quest:'+str(n)] and snap['quests']['states'][str(n)]==2
            else:
                assert new in (0,2)
            if q['core']:
                fresh, = [r for r in pets.roster(p) if r['id'] not in before]
                assert int(fresh['kind'])==q['core'] and fresh['hp']=='0'
                self.rewards[n] = fresh['id']
            self.quests.append(n)
        else:
            assert new==1 and not reward
        ui.shot(p,f'quest-{n}-{step+1}')
        self.mark('delivery' if step else 'accept', quest=n, npc=label, xp=reward,
                  state=new, version=snap['version'], core=q['core'] if step else 0)

    def fight(self,n,skill=None):
        p, q = self.p, QUESTS[n]
        k = q['kind']
        assert zone(p)==q['zone']
        if battle.health(p)[0]*2 < battle.health(p)[1]:
            battle.rest(p)
        option = p.locator(f'#monster-list option[data-kind="{k}"]').first
        option.wait_for(state='attached',timeout=50000)
        enemy = option.get_attribute('value')
        if option.get_attribute('data-cell')!=world.state(p)['cell']:
            assert approach(p,k)==enemy
        else:
            assert battle.choose(p,k)==enemy
        seen=p.evaluate("k=>window.highDraws['gameplay/'+k]||0",k)
        p.wait_for_function("([k,n])=>window.highDraws['gameplay/'+k]>n",arg=[k,seen],timeout=7000)
        assert p.locator('#monster-list').input_value()==enemy
        xp,gp = battle.xp(p),market.gold(p)
        uid = zone(p)+'-'+enemy
        assert uid not in self.kills
        if not any(x.startswith(zone(p)+'-') for x in self.kills):
            ui.shot(p,'target-'+str(k))
        if skill and skill!='renewal':
            assert cast(p,k,skill)==enemy
        assert engage(p,k,'battle-attack')==enemy
        started = time.monotonic()
        if skill=='renewal':
            assert cast(p,k,skill)==enemy
        used = 0
        while p.locator(f'#monster-list option[value="{enemy}"]').count():
            assert time.monotonic()-started < 150 and zone(p)==q['zone']
            hp, cap = battle.health(p)
            assert hp>0
            if hp*2 < cap:
                if market.count(p,4338):
                    levels.use(p,4338)
                else:
                    levels.use(p,8344)
                used += 1
            p.wait_for_timeout(325)
        p.wait_for_timeout(500)
        assert battle.xp(p)>xp and market.gold(p)>gp and zone(p)==q['zone']
        assert battle.health(p)[0]>0
        self.kills.append(uid)
        self.mark('kill', quest=n, kind=k, instance=enemy, boss=q['boss'], skill=skill,
                  xp=battle.xp(p)-xp, gp=market.gold(p)-gp, potions=used, render=True)
        if q['boss']:
            ui.shot(p,'boss-'+str(k))

    def equip_loot(self,n):
        p = self.p
        gloves, crystal = {301:(244,8624),303:(6180,8627),305:(6279,8630)}[n]
        assert market.count(p,gloves)==market.count(p,crystal)==1
        market.panel(p)
        uid = market.choose(p,gloves)
        levels.cmd(p,'item-equip')
        item = levels.snapshot(p)['world']['game']['economy']['gear']['gloves']
        assert item['id']==uid and item['kind']==gloves and not market.count(p,gloves)
        self.mark('equip_from_boss', gloves=gloves, crystal=crystal)
        ui.shot(p,'gloves-'+str(n))
        market.panel(p,False)

    def deploy_reward(self,n):
        p, uid = self.p, self.rewards[n]
        assert zone(p)=='057'
        levels.move(p,91,110)
        pets.pet(p,uid,'revive')
        pets.pet(p,uid,'team',2)
        row = pets.byid(p,uid)
        assert int(row['hp'])>0 and row['place']=='team' and row['slot']=='2'
        self.mark('reward_pet', quest=n, kind=int(row['kind']))
        ui.shot(p,'reward-team-'+str(n))

    def mission(self,n,skill=None):
        q = QUESTS[n]
        self.quest(n,0)
        levels.move(self.p,*q['home'])
        for _ in range(q['count']):
            self.fight(n,skill)
        self.quest(n,1)

    def extension(self,band):
        p = self.p
        hub = NEW[band][0][0]
        assert zone(p)=='057'
        if hub!='057':
            self.travel(hub)
        for _,z,n,*_ in NEW[band]:
            assert campaign.level(p)>=QUESTS[n]['level']
            self.travel(z)
            self.map(n)
            self.mission(n)
            self.travel(hub)
        if hub!='057':
            self.travel('057')
        assert zone(p)=='057'
        if band==4:
            self.deploy_reward(706)

    def finish(self):
        p = self.p
        data = levels.snapshot(p)
        assert data['epoch']==self.epoch and data['world']['player']['id']==self.cid
        assert zone(p)=='057'
        g = data['world']['game']
        for n in self.quests:
            if not QUESTS[n]['repeat']:
                assert g['grants']['quest:'+str(n)] and g['quests']['states'][str(n)]==2
        self.mark('return', level=campaign.level(p), xp=battle.xp(p), gp=market.gold(p))
        self.events.close()
        proof = dict(band=self.band, character=self.cid, level=campaign.level(p),
                     epoch=self.epoch, quests=self.quests, kills=self.kills, version=g['version'],
                     items=[[x['kind'],x['qty']] for x in g['bag']])
        ui.logout(p)
        p.context.close()
        return proof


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


def early(browser,net):
    p = ui.open_page(browser)
    net.listen(p)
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


def sample(browser, accounts, band, net):
    idx, slot = SAMPLES[band]
    spec = levels.PLAN[slot][idx]
    lv, template, start, *_ = spec
    p = ui.open_page(browser)
    net.listen(p,'ABC'[idx])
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
    mp, maximum = campaign.mana(p)
    assert mp==maximum
    after = balances(p)
    assert after['version']>before['version']
    assert after['gp']==before['gp']-expected
    assert after['bound']==max(0,before['bound']-expected)
    for key in ('zone','cid','xp','level','assets','bank','pets'):
        assert before[key]==after[key], key
    row = dict(wallet=before['gp'],fee=expected,left=after['gp'],bound=after['bound'],
               bank=after['bank']['bank'],hp=hp,mp=mp,level=after['level'],xp=after['xp'],version=after['version'])
    print('recovered',row,flush=True)
    ui.shot(p,'return-'+str(expected))
    return row


def respawn(browser,net):
    p = ui.open_page(browser)
    net.listen(p)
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
    assert market.gold(p)==440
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
    net.listen(p)
    assert ui.login(p,'A')[0]['id']==cid
    world.enter(p,ui.NAMES[0],cid)
    assert balances(p)==before and pets.byid(p,uid)['place']=='team'
    ui.shot(p,'relogin')
    ui.logout(p)
    p.context.close()
    return [dict(character=cid,level=before['level'],quests=[],revivals=ledger),
            dict(level=before['level'],quests=[],version=before['version'],team=1)]

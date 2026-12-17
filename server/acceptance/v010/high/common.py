"""Shared Chrome checks, no SQL connection or non-browser gameplay writes."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import traceback

from server.acceptance.s6 import campaign
from server.acceptance.s8a import browser as ops
from server.acceptance.s8b import levels
from server.acceptance.s8c.browser import approach, cast, engage
from server.acceptance.v010.high.routes import ROOT, NEW, routes

ui, world, battle, market, pets = campaign.ui, campaign.world, campaign.battle, campaign.market, campaign.pets
QUESTS = routes()
if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web'):
    raise SystemExit('Requires the isolated worktree and assertions')


def launch(fn, credentials, mode):
    assert ui is ops.ui
    ops.guard()
    binary=hashlib.sha256((ROOT/'var/s1/lrmm').read_bytes()).hexdigest()
    catalog=json.loads((ROOT/'server/content/v010.json').read_bytes())['id']
    ui.credentials = credentials
    os.umask(0o077)
    for k in list(os.environ):
        if k.startswith(('S1_', 'LRMM_', 'PG', 'DEBUG', 'PWDEBUG')):
            del os.environ[k]
    parent = ROOT/'var/v010/highdraft'
    assert parent.resolve()==parent
    parent.mkdir(parents=True, exist_ok=True)
    ui.ART = Path(tempfile.mkdtemp(prefix=mode+'-',dir=parent))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            proof = fn(browser)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==len(proof)
            assert hashlib.sha256((ROOT/'var/s1/lrmm').read_bytes()).hexdigest()==binary
            report = dict(binary=binary,catalog=catalog,mode=mode, synthetic_levels=mode in ('high','party','assist'), timed=False, origin=ui.BASE,
                          chrome=browser.version, logins=len(proof), samples=proof)
            (ui.ART/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
            print('PASS', mode, [(v['level'], v['quests']) for v in proof], flush=True)
        finally:
            browser.close()


def safe(main):
    try:
        main()
    except Exception as e:
        for frame in traceback.extract_tb(e.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(e).__name__) from None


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

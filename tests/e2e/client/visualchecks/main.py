"""A local Chrome pair. Observe renderer calls, SSE, WebAudio nodes and receipts."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import Installation, BASE, ROOT
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from ..combatcheck.main import Combat, learn, ready, ended
from ..combatcheck.checks import hit, effect
from ..castchange.main import select_enemy, hp
from ..bands.main import verify_requests
from ..compat.window import closed, listen
from . import checks as c

HERE=Path(__file__).parent
LOOP=['127.0.0.1:18975','[::1]:18974']


def drain(p):
    return p.evaluate("""()=>{
      const trace=window[Symbol.for('client11.visualchecks')];
      if(trace.errors)throw Error('incomplete probe');
      return trace.frames.splice(0);
    }""")


class Visual(Combat):
    def install(self):
        self.tones=[[],[]]
        self.timeline=[]
        self.windows=[]
        def receiver(i,event):
            try:
                s=json.loads(event['data'])['state']
                if not s['ready']:
                    return
                w=s['world']
                if i:
                    peer=(w['entities'] or {}).get(self.cid)
                    if not peer:
                        return
                    row=dict(hp=peer['hp'],target=peer['target_id'])
                else:
                    row=dict(v=w['game']['version'],hp=w['player']['stats']['hp'],
                             target=w['game']['target'],cast=w['game']['skills'].get('casting',''))
                self.timeline.append(dict(t=time.monotonic_ns(),side=i,**row))
            except Exception as exc:
                self.bad.append(type(exc).__name__)
        for i,(p,cdp) in enumerate(zip((self.a,self.b),(self.cdp,self.peer_cdp))):
            cdp.on('Network.eventSourceMessageReceived',lambda e,i=i:receiver(i,e))
            cdp.on('WebAudio.audioNodeCreated',lambda e,i=i:self.tones[i].append(time.monotonic_ns())
                   if 'oscillator' in e['node']['nodeType'].lower() else None)
            cdp.send('WebAudio.enable')
            p.evaluate((HERE/'observe.js').read_text())
            pack=p.evaluate("()=>window.LRMM_AVATARS['0:5911:5905:8569']")
            assert pack['supported'] and 'type0-hb000-hw000-a0-w5911-' in pack['atlas']
            if i:
                assert pack==self.pack
            else:
                self.pack=pack
                save(self.out/'pack.json',pack)
            p.locator('#sound-enabled').check()
            assert p.evaluate('!document.hidden')
            assert p.locator('#minimap-panel').is_hidden()
            p.locator('#minimap-toggle').click()
            p.locator('#minimap-panel').wait_for()
            p.locator('#minimap-toggle').click()
            p.wait_for_timeout(400)
            assert len(self.tones[i])==1
        self.note('positive-control',tones=self.tones)

    def begin(self):
        assert not self.bad and not (self.out/'STOP').exists()
        self.a.wait_for_timeout(220)
        self.before=self.read()
        self.see(self.before)
        self.start=[len(t) for t in self.tones]
        self.mark=len(self.timeline)
        for page in (self.a,self.b):
            assert page.locator('#sound-enabled').is_checked() and page.evaluate('!document.hidden')
            drain(page)

    def finish(self,label,enemy='',key=''):
        self.a.wait_for_timeout(350)
        end=self.read()
        self.see(end)
        a,b=[drain(p) for p in (self.a,self.b)]
        if label=='reconnect':
            # The scene can be rebuilt while reconnecting, retain the raw gap.
            poses_a=[f for f in a if f['map']=='003' and any(im['path']=='/'+self.pack['atlas'] for im in f['images'])]
        else:
            poses_a=a
        tones=[len(t)-n for t,n in zip(self.tones,self.start)]
        events=self.timeline[self.mark:]
        save(self.out/(label+'.json'),dict(owner=a,peer=b,events=events,tones=tones))
        assert not self.bad and not end['target'] and not end['cast']
        poses=[c.portrait(fs,self.pack,i) for i,fs in enumerate((poses_a,b))]
        save(self.out/(label+'-poses.json'),poses)
        summary=dict(label=label,low=self.before['v'],high=end['v'],tones=tones,
                     frames=[len(a),len(b)],rings=c.rings(a,b,key),
                     numeric_labels=[sum(bool(f['numbers']) for f in fs) for fs in (a,b)],
                     hp=[self.before['hp'],end['hp']],bars=sorted({x for f in b for x in f['bars']}),
                     hud=sorted({f['hp'] for f in a}))
        if key:
            if summary['rings']['radii']<2:
                self.partial.append(label+'-animated-ring')
        else:
            assert not summary['rings']['frames']
        if label=='idle' or label.startswith('fight'):
            action=2 if enemy else 0
            views=[c.unique(view,action,enemy) for view in poses]
            common=sorted(set(views[0])&set(views[1]))
            summary.update(shared=common,views=views)
            if not common:
                self.partial.append(label+'-unambiguous-shared-tile')
            if enemy:
                summary['targets']=[any(r['side']==i and r['target']==enemy for r in events)
                                    for i in range(2)]
                assert all(summary['targets'])
                changed=[any(r['side']==i and r['hp']<self.before['hp'] for r in events)
                         for i in range(2)]
                summary['hurt']=all(changed) and len(summary['bars'])>1 and len(summary['hud'])>1
        self.windows.append(summary)
        self.note('sample',**summary)
        return summary

    def stop_fire(self):
        p=self.a
        ready(p,'fireball')
        enemy=select_enemy(p)
        self.begin()
        cast=self.cmd('skill-cast')
        p.locator('#skill-status[data-casting="fireball"]').wait_for(state='attached',timeout=1600)
        p.wait_for_timeout(135)
        stop=self.cmd('battle-stop')
        assert '中断' in stop['result'] and stop['version']==cast['version']+1
        ended(p)
        p.wait_for_timeout(1200)
        sample=self.finish('interrupt',key='fireball')
        assert self.read()['mp']==self.before['mp']-15 and sample['high']==stop['version']
        assert hp(p,enemy)==hp(self.b,enemy)==54 and sample['tones']==[0,0]

    def battles(self):
        p=self.a
        outcomes=[]
        healed=False
        hurt=False
        self.begin()
        enemy=select_enemy(p)
        self.cmd('battle-attack')
        self.r.battle.victory(p,enemy)
        first=self.finish('fight-plain',enemy)
        hurt=first['hurt']
        assert first['tones'][0]>0
        if self.read()['hp']<self.read()['limit']:
            self.begin()
            restored,_=self.heal('heal')
            assert restored>0
            scene=self.finish('heal-plain',key='heal')
            healed=len(scene['bars'])>=2 and len(scene['hud'])>=2
        for i in range(5):
            self.refill(22)
            ready(p,'fireball')
            enemy=select_enemy(p)
            assert hp(p,enemy)==hp(self.b,enemy)==54
            self.begin()
            ack=self.cmd('skill-cast')
            ended(p)
            sample=self.finish('fire'+str(i),key='fireball')
            assert self.frames[ack['version']]['cast']=='fireball'
            assert self.read()['mp']==self.before['mp']-15
            message=next(r['message'] for v,r in self.frames.items()
                         if ack['version']<v<=sample['high'] and effect(r['message'])!='unknown')
            sample['outcome']=hit(message,54,hp(p,enemy),hp(self.b,enemy))
            assert sample['outcome'] in ('hit','miss','resisted')
            outcomes.append(sample['outcome'])
            if hp(p,enemy):
                self.begin()
                assert select_enemy(p)==enemy
                self.cmd('battle-attack')
                self.r.battle.victory(p,enemy)
                fight=self.finish('fight'+str(i),enemy)
                hurt|=fight['hurt']
                assert fight['tones'][0]>0
            if self.read()['hp']<self.read()['limit']:
                self.begin()
                restored,_=self.heal('heal')
                assert restored>0
                scene=self.finish('heal'+str(i),key='heal')
                healed|=len(scene['bars'])>=2 and len(scene['hud'])>=2
            if healed and hurt and 'hit' in outcomes and len(set(outcomes))>1:
                break
        for name,seen in [('fireball-hit','hit' in outcomes),('resist-or-miss',
                any(x in outcomes for x in ['miss','resisted'])),('hurt-bars',hurt),('heal-bars',healed)]:
            if not seen:
                self.partial.append(name)

    def reconnect(self):
        p=self.a
        first=self.snap(p)
        count=len(self.actions)
        self.begin()
        recovered=self.r.world.offline(p,1400)
        assert recovered['epoch']==first['epoch'] and projected(first)==projected(recovered)
        d.arrive(p,'003','27,182')
        if not p.locator('#sound-enabled').is_checked():
            p.locator('#sound-enabled').check()
        p.wait_for_timeout(1100)
        sample=self.finish('reconnect')
        assert sample['low']==sample['high'] and sample['tones']==[0,0] and count==len(self.actions)
        assert p.locator('#sound-enabled').is_checked()
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-panel').wait_for()
        p.locator('#minimap-toggle').click()
        p.wait_for_timeout(400)
        assert len(self.tones[0])==self.start[0]+1
        self.note('reconnected',writes=0,replay=0,control=1)

    def ledger(self,site):
        rows=site.query(f"""SELECT json_build_object('id',request_id,'v',version,'result',result)
             FROM receipts WHERE character_id={int(self.cid)} AND kind='game' ORDER BY version""")
        save(self.out/'ledger.json',rows)
        by_id={r['id']:r for r in rows}
        for cmd in self.actions:
            rid=cmd['request_id']
            ack=self.replies[rid].json()
            if 'code' in ack:
                assert ack['code']=='STALE_ASSETS' and not ack['committed'] and rid not in by_id
            else:
                assert by_id[rid]==dict(id=rid,v=ack['version'],result=ack['result'])
        for scene in self.windows:
            subset=[r for r in rows if scene['low']<r['v']<=scene['high']]
            assert len(subset)==scene['high']-scene['low']
            scene['hit_versions']=c.cues(subset,*scene['tones'])

    def run(self,site):
        from tests.e2e.progression.levels import snapshot
        self.snap=snapshot
        a,b=self.enter('A',0),self.enter('B',1)
        self.setup(a,b)
        self.cmd('grant-gold')
        self.r.market.panel(a)
        for button in ('grant-equipment','grant-supplies'):
            self.cmd(button)
        for kind in (5911,5905):
            a.locator(f'#game-bag li[data-kind="{kind}"] button').click()
            self.cmd('item-equip')
        self.r.market.panel(a,False)
        learn(a,'heal')
        learn(a,'fireball')
        assert a.locator('#game-auto').get_attribute('aria-pressed')=='false'
        for page in (b,a):
            d.walk(page,'003')
            d.move(page,'003',27,182)
        self.install()
        try:
            self.begin()
            a.wait_for_timeout(1200)
            self.finish('idle')
            self.stop_fire()
            self.refill(22)
            self.battles()
            self.reconnect()
        finally:
            save(self.out/'trace.json',dict(tones=self.tones,sse=self.timeline,frames=self.frames,
                                            actions=self.actions,samples=self.windows))
        assert not self.bad and snapshot(b)['world']['game']['version']==0
        self.ledger(site)
        self.cdp.detach()
        self.peer_cdp.detach()
        self.logout(b)
        d.walk(a,'057')
        d.move(a,'057',91,110)
        final=snapshot(a)
        self.logout(a)
        proof=verify_save(site,final)
        fresh=self.enter('A',0,projected(final))
        check=snapshot(fresh)
        assert check['epoch']>final['epoch'] and verify_save(site,check)==proof
        assert not check['world']['game']['target'] and not check['world']['game']['skills'].get('casting')
        self.logout(fresh)
        return dict(mode='visualchecks',saved=proof,samples=self.windows,uncovered=self.partial+[
            'independent-hurt-animation','skill-specific-flight-and-sound','audibility',
            'legacy-floating-text','level-up-audio-and-light','all-directions'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['winpc2','winpc3','winpc4'])
    parser.add_argument('group',type=c.group_name)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[key]
    site = Installation(args.installation)
    closed()
    assert listen(site)==LOOP
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    players = site.players(args.group)
    assert set(players)=={'A','B'} and players['A'][0]!=players['B'][0]
    account(site,players['B'][0])
    account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='visualchecks-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Visual(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py','observe.js')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==3
            network.file.flush()
            verify_requests(out/'network.jsonl',3)
            closed()
            assert listen(site)==LOOP and not site.check()['active']
            save(out/'result.json',result)
            print('uncovered',result['uncovered'],flush=True)
        finally:
            w.log.close()
            network.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None

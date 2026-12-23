"""One new player, normal controls. No mutations through API calls."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import BASE, ROOT, Installation
from ..progression.main import Network
from ..storage.main import verify_save
from ..workshop.main import OUTPUT, Workshop, projected, save, digest
from ..petchecks.main import snap
from ..petchecks.checks import roster


def count(a,kind):
    return sum(x['qty'] for x in a['bag'] if x['kind']==kind)


def check(a,b,uid,action):
    old,new=roster(a['pets']),roster(b['pets'])
    x,y=old.pop(uid),new.pop(uid)
    assert old==new
    assert b['version']==a['version']+1
    cost=30 if action=='revive' else 0
    assert action in ('hp','mp','revive','scroll')
    gold=int(a['hero']['gold'])-cost
    assert gold>=0 and b['hero']==dict(a['hero'],gold=str(gold))
    bound=a['bound']>gold
    assert b['bound']==(max(0,a['bound']-cost) if bound else a['bound'])
    item=dict(hp=8344,mp=8345,scroll=434).get(action)
    if item:
        assert count(a,item)==count(b,item)+1
        before=[i for i in a['bag'] if i['kind']==item]
        assert len(before)==1
        used=before[0]
        rest=[i for i in a['bag'] if i['kind']!=item]
        if used['qty']>1:
            rest.append(dict(used,qty=used['qty']-1))
        assert sorted(rest,key=lambda i:i['id'])==sorted(b['bag'],key=lambda i:i['id'])
        bound=action=='scroll' and bool(used.get('bound'))
    else:
        assert a['bag']==b['bag']
    assert bool(y.get('bound'))==(bool(x.get('bound')) or bound)
    keys={'hp','mp','effective_hp','effective_mp','bound'}
    assert {k:v for k,v in x.items() if k not in keys}=={k:v for k,v in y.items() if k not in keys}
    assert (x['hp']==0)==(action in ('scroll','revive'))
    for k in ('hp','mp'):
        if action in ('hp','mp') and action!=k:
            assert x[k]==y[k] and x['effective_'+k]==y['effective_'+k]
        else:
            assert x[k]<=y[k]==y['max_'+k]
            assert x['effective_'+k]<=y['effective_'+k]==y['effective_max_'+k]
            if k=='hp' or action=='mp':
                assert x[k]<y[k] and x['effective_'+k]<y['effective_'+k]


class Run(Workshop):
    def sample(self,p,uid,tag):
        p.locator('#pet-list').select_option(uid)
        s=snap(p)
        a=projected(s)['assets']
        pet=roster(a['pets'])[uid]
        detail=p.locator('#pet-vitals').inner_text()
        for prefix in ('','effective_'):
            for k in ('hp','mp'):
                assert f"{k.upper()} {pet[prefix+k]}/{pet[prefix+'max_'+k]}" in detail
        disabled={k:p.locator('#pet-'+k).is_disabled() for k in ('revive','scroll','hp','mp')}
        self.note(tag,pet=pet,detail=detail,disabled=disabled,epoch=s['epoch'],event_id=s['last_event_id'],
                  version=a['version'],gold=a['hero']['gold'],bound=a['bound'],zone=a['hero']['map'],
                  items={i:count(a,i) for i in (434,8344,8345)})
        if not pet['hp']:
            assert disabled['hp'] and disabled['mp'] and not disabled['scroll']
            assert disabled['revive']==(a['hero']['map']!='057')
        else:
            assert disabled['revive'] and disabled['scroll']
            for k in ('hp','mp'):
                assert disabled[k]==(pet['effective_'+k]==pet['effective_max_'+k])
        return a

    def restore(self,p,uid,key):
        before=self.sample(p,uid,'before-'+key)
        ack=self.confirm(p,'pet-'+key,'pet_'+key,True)
        after=self.sample(p,uid,'after-'+key)
        assert ack['version']==after['version']
        check(before,after,uid,key)
        assert p.locator('#pet-'+key).is_disabled()
        self.r.ui.shot(p,'after-'+key)

    def observe(self,p,uid,key):
        old=self.sample(p,uid,'idle-start-'+key)
        start=time.monotonic()
        p.wait_for_timeout(12500)
        new=self.sample(p,uid,'idle-end-'+key)
        elapsed=time.monotonic()-start
        assert elapsed>=12 and old==new
        self.note('idle-window',elapsed=elapsed,key=key,unchanged=True)
        self.restore(p,uid,key)

    def run(self,site):
        r=self.r
        p=self.enter('A',0)
        r.market.starter(p,0)
        r.pets.stock(p)
        r.battle.command(p,'pet-grant-2')
        uid=r.pets.roster(p)[0]['id']
        r.pets.pet(p,uid,'team',0)
        p.locator('#skill-list').select_option('bite')
        r.battle.command(p,'skill-learn')
        r.go(p,'003')
        damaged=False
        for _ in range(3):
            r.battle.victory(p,r.pets.solo(p,uid,2))
            r.pets.pet(p,uid,'follow')
            row=r.pets.byid(p,uid)
            if 0<int(row['hp'])<int(row['maxHp']):
                damaged=True
                break
        if damaged:
            self.observe(p,uid,'hp')
        else:
            self.note('missing-hp-window')
        p.locator('#pet-list').select_option(uid)
        p.locator('#skill-list').select_option('bite')
        for _ in range(4):
            r.battle.choose(p,2)
            result=r.battle.command(p,'skill-cast',None)
            if not result.get('code'):
                break
            assert result['code']=='INVALID_TARGET'
            with p.expect_response(BASE+'/api/move'):
                p.locator('#battle-approach').click()
            p.wait_for_timeout(250)
            r.world.wait(p,moving='false')
        else:
            raise AssertionError('no bite target')
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=5000)
        p.wait_for_timeout(1000)
        r.pets.home(p)
        self.observe(p,uid,'mp')
        r.go(p,'003')
        wild=r.pets.hunt(p,85)
        self.sample(p,wild,'field-service-disabled')
        r.pets.home(p)
        self.restore(p,wild,'revive')
        r.go(p,'003')
        r.go(p,'006')
        r.pets.solo(p,uid,216)
        p.locator(f'#pet-list option[value="{uid}"][data-hp="0"]').wait_for(state='attached',timeout=60000)
        assert r.world.state(p)['map']=='006'
        r.ui.shot(p,'fallen')
        self.restore(p,uid,'scroll')
        r.pets.home(p)
        def current():
            return roster(projected(snap(p))['assets']['pets'])[uid]
        team=current()
        r.pets.pet(p,uid,'vault',0)
        stored=current()
        assert stored==dict(team,place='vault',slot=0)
        self.note('vault',pet=stored)
        r.pets.pet(p,uid,'team',0)
        assert current()==team
        before=r.world.reset(p)
        audit=verify_save(site,before)
        self.logout(p)
        p=self.enter('A',0,projected(before))
        after=snap(p)
        assert after['epoch']>before['epoch'] and verify_save(site,after)==audit
        for pet in (uid,wild):
            self.sample(p,pet,'relogin')
        self.logout(p)
        assert self.drops==3+int(damaged)
        return dict(complete=damaged,mp=True,hp=damaged,paid=True,scroll=True,
                    lost=self.drops,epochs=[before['epoch'],after['epoch']],audit=audit)


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise SystemExit('client-11 worktree and assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',choices=['revextra'])
    args=parser.parse_args()
    site=Installation(args.installation)
    players=site.players(args.group)
    assert set(players)=={'A'}
    os.umask(0o077)
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='revextra-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Run(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,mode="revextra",group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=False,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            n=2
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==n
            site.check()
            save(out/'result.json',result)
            if not result['complete']:
                raise SystemExit('No injured HP sample. Preserve the sample as partial.')
            print('PASS',args.group,flush=True)
        except Exception:
            for k,p in w.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p,'failure-'+k)
            raise
        finally:
            w.log.close()
            w.net.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None

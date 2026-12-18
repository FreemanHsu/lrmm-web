"""rc6high. Only UI writes, local read-only state and ledger checks."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..fixture import high_accounts
from ..lab import BASE, ROOT, Installation
from ..progression.main import Network
from ..storage.main import Session, verify_save
from ..workshop.main import OUTPUT, projected, save, digest
from ..extension.evidence import revision
from ..petchecks.main import game, snap, pet_move, command
from ..party.main import click, social, ORIGIN
from ..desktop import run as d
from .checks import dex, progress, outcome, picked, roster, reconcile, sql


def pets(g):
    return roster(g['pets']['list'])


def count(g,kind):
    return sum(v['qty'] for v in g['bag'] if v['kind']==kind)


def ground(p,uid):
    return p.locator(f'#drop-list option[value="{uid}"]')


def book(p):
    p.locator('#compendium summary').click()
    p.locator('#dex-view').select_option('pets')
    p.locator('#dex-filter').fill('琥珀球')
    line=p.locator('#dex-records li[data-key="5"]').inner_text()
    assert '琥珀球' in line and '40‰' in line and '25 次保底' in line
    p.locator('#compendium summary').click()
    return line


class Core(Session):
    def idle(self,p):
        g=game(p)
        uid=next(k for k,v in pets(g).items() if v['place']=='team' and v['slot']==0)
        p.locator('#pet-list').select_option(uid)
        p.locator('#skill-list').select_option('pet_shell')
        command(self,p,'skill-learn','learn',key='pet_shell')
        start=pets(game(p))[uid]
        cast=command(self,p,'skill-cast','cast',key='pet_shell',other=uid)
        # The cast and its effect each have a separate receipt. Start the
        # observation after settlement so the second write is not idle time.
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=5000)
        g=game(p)
        assert g['version']==cast['version']+1
        self.note('settled',version=g['version'])
        depleted=pets(g)[uid]
        assert start['mp']==depleted['mp']+6
        rows=[]
        t=time.monotonic()
        for i in range(7):
            if i:
                p.wait_for_timeout(5000)
            sample=game(p)
            assert p.locator('#pet-list').input_value()==uid
            assert sample['version']==g['version'] and sample['bag']==g['bag']
            assert not sample.get('target') and not sample.get('rest')
            rows.append(dict(elapsed=time.monotonic()-t,pet=pets(sample)[uid],
                             display=p.locator('#pet-vitals').inner_text()))
        assert rows[-1]['elapsed']>=30
        save(self.out/'idle.json',rows)
        assert all(v['pet']==depleted for v in rows)
        command(self,p,'pet-mp','pet_mp',target=uid)
        end=game(p)
        assert count(g,8345)-count(end,8345)==1 and pets(end)[uid]['mp']==start['mp']
        self.note('idle',before=start,depleted=depleted,seconds=rows[-1]['elapsed'],after=pets(end)[uid])

    def prepare(self,a,b):
        for p in (a,b):
            g=game(p)
            assert not g['auto'] and not dex(g) and not progress(g)
        self.idle(b)
        # B's pocket is filled entirely through actual transfers at the service.
        vault=sorted((v for v in pets(game(b)).values() if v['place']=='vault'),key=lambda v:v['slot'])
        for slot,row in enumerate(vault[:20]):
            pet_move(self,b,row['id'],'pocket',slot)
        assert sum(v['place']=='pocket' for v in pets(game(b)).values())==20
        market=self.r.market
        market.panel(a)
        a.locator('#shop-open').click()
        market.fill(a,'shop-buy input[data-slot="4"]',1)
        self.r.battle.command(a,'buy-submit')
        market.panel(a,False)
        assert count(game(a),434)==1 and next(v for v in game(a)['bag'] if v['kind']==434)['bound']
        for p in (a,b):
            p.locator('#world[data-peers="1"]').wait_for()
            p.locator('#party-toggle').click()
        bid=snap(b)['world']['player']['id']
        click(a,'#party-body [data-action=create]','party')
        click(a,f'#party-body [data-action=invite][data-target="{bid}"]','party')
        click(b,'#party-body [data-action=accept]','party')
        for p in (a,b):
            p.locator('#party-title').filter(has_text='2 / 6').wait_for()
            p.locator('#party-close').click()
        team=social(a)['party']['id']
        assert team and social(b)['party']['id']==team
        for p in (a,b):
            p.locator('#walk-destination').select_option('003')
            d.press(p,'#walk-start','move')
        for p in (a,b):
            d.arrive(p,'003')
            d.move(p,'003',40,187)
            assert len(snap(p)['world']['pets'])==3
        return team

    def roll(self,p,peer,key,samples):
        initial=game(peer)
        for _ in range(25):
            assert not (self.out/'STOP').exists() and time.monotonic()<self.deadline
            d.move(p,'003',40,187)
            before=game(p)
            assert not before['auto']
            for _approach in range(4):
                enemy=d.amber(p)
                with p.expect_response(BASE+'/api/game') as event:
                    reply=self.r.battle.command(p,'battle-attack',None)
                req=event.value.request.post_data_json
                assert req['action']=='attack' and req['target']==enemy
                if event.value.status==200:
                    assert reply['request_id']==req['request_id']
                    break
                assert event.value.status==409 and reply==dict(code='INVALID_TARGET',committed=False)
                self.note('out-of-range',target=enemy)
                move,_=d.press(p,'#battle-approach','move')
                d.arrive(p,'003',f"{move['x']},{move['y']}")
            else:
                raise AssertionError('unreachable amber')
            p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=45000)
            world=snap(p)['world']
            drop=outcome(before,world)
            other=game(peer)
            assert progress(other)==progress(initial) and other['version']==initial['version']
            row=dict(seat=key,enemy=enemy,attempt=progress(before)+1,after=progress(world['game']),
                     drop=drop and drop['id'],attack=req['request_id'])
            line=p.locator('#pet-pity').inner_text()
            assert ('琥珀球 '+str(row['after'])+'。' if row['after'] else '暂无。') in line
            row['display']=line
            samples.append(row)
            self.note('roll',**row)
            if not drop:
                continue
            for page,mine in ((p,True),(peer,False)):
                d.move(page,'003',*drop['cell'])
                node=ground(page,drop['id'])
                node.wait_for(state='attached')
                assert node.get_attribute('data-mine')==str(mine).lower()
                assert node.get_attribute('data-locked')==str(not mine).lower()
                text=node.text_content()
                assert '琥珀球核心' in text and ('本人' if mine else '保护') in text
                page.locator('#drop-list').select_option(drop['id'])
                self.r.ui.shot(page,f'{key}-{len(samples)}-{mine}')
            self.reject(peer,drop,'PROTECTED')
            return drop
        raise AssertionError('missed guarantee')

    def reject(self,p,drop,code):
        before=snap(p)
        req,ack=self.reject_click(p)
        assert req['action']=='pickup' and req['target']==drop['id']
        assert ack==dict(code=code,committed=False)
        after=snap(p)
        assert projected(before)==projected(after)
        assert any(v['id']==drop['id'] for v in after['world']['drops'])
        self.note('rejected',request=req['request_id'],drop=drop['id'],code=code,
                  version=before['world']['game']['version'])

    def reject_click(self,p):
        with p.expect_response(BASE+'/api/game') as event:
            p.locator('#drop-pickup').click()
        reply=event.value
        assert reply.status==409
        return reply.request.post_data_json,reply.json()

    def take(self,a,b,samples):
        drop=self.roll(a,b,'A',samples)
        before=game(a)
        ack=command(self,a,'drop-pickup','pickup',target=drop['id'])
        assert '拾取 琥珀球核心 ×1' in ack['result']
        for p in (a,b):
            ground(p,drop['id']).wait_for(state='detached')
        egg=picked(before,game(a))
        samples[-1].update(egg=egg['id'],request=ack['request_id'])
        a.locator('#pet-list').select_option(egg['id'])
        assert a.locator('#pet-team').is_disabled() and a.locator('#pet-revive').is_disabled()
        self.note('picked',egg=egg,drop=drop['id'],book=book(a),repeat=dex(before))
        return egg['id']

    def return_home(self,p,uid):
        before=game(p)['pets']['list']
        d.walk(p,'057')
        ground(p,uid).wait_for(state='detached')
        assert p.locator('#drop-pickup').is_disabled()
        d.move(p,'057',91,110)
        assert pets(game(p))==roster(before)
        self.note('return',members=len(before),old_drop_removed=uid)

    def restore(self,p,eggs):
        assert len(set(eggs))==2
        for uid,mode in zip(eggs,('revive','scroll'),strict=True):
            p.locator('#pet-list').select_option(uid)
            prev=game(p)
            assert not pets(prev)[uid]['hp']
            wallet=self.r.market.gold(p)
            scroll=next(v for v in prev['bag'] if v['kind']==434)
            ack=command(self,p,'pet-'+mode,'pet_'+mode,target=uid)
            new=game(p)
            pet=pets(new)[uid]
            fee=30 if mode=='revive' else 0
            assert wallet-self.r.market.gold(p)==fee and count(prev,434)-count(new,434)==int(not fee)
            bound=prev['economy']['bound_gold']
            uses_bound=bound>wallet-fee if fee else bool(scroll.get('bound'))
            assert new['economy']['bound_gold']==bound-(fee if fee and uses_bound else 0)
            assert bool(pet.get('bound'))==uses_bound
            assert pet['hp']==pet['max_hp'] and pet['mp']==pet['max_mp']
            assert p.locator('#pet-revive').is_disabled() and p.locator('#pet-scroll').is_disabled()
            assert all(v==pets(prev)[k] for k,v in pets(new).items() if k!=uid)
            self.note('revived',mode=mode,pet=pet,fee=fee,bound=uses_bound,receipt=ack)
        old=game(p)
        command(self,p,'pet-grant-2','pet_grant',target='2')
        new=game(p)
        uid,=pets(new).keys()-pets(old).keys()
        starter=pets(new)[uid]
        assert starter['kind']==2 and starter['bound'] and starter['hp']==starter['max_hp']
        assert new['pets']['granted'] and new['grants']['pet']
        assert all(p.locator('#pet-grant-'+k).is_disabled() for k in ('2','85'))
        self.note('starter',pet=starter)

    def run(self,site,rows):
        from ..party.main import offline
        self.deadline=time.monotonic()+1500
        a,b=[self.open_slot(row,k,0) for row,k in zip(rows,'AB',strict=True)]
        team=self.prepare(a,b)
        samples={'A':[],'B':[]}
        eggs=[self.take(a,b,samples['A']) for _ in range(2)]
        drop=self.roll(b,a,'B',samples['B'])
        self.reject(b,drop,'POCKET_FULL')
        assert not dex(game(b))
        self.r.ui.shot(b,'full')
        uid=drop['id']
        self.return_home(b,uid)
        prior=snap(a)
        assert any(r['id']==uid for r in prior['world']['drops'])
        again=offline(a)
        assert projected(prior)==projected(again) and prior['epoch']==again['epoch']
        assert len(again['world']['pets'])==3
        node=ground(a,uid)
        node.wait_for(state='attached')
        assert node.get_attribute('data-locked')=='true'
        self.note('peer-resumed',drop=uid,epoch=again['epoch'])
        node.wait_for(state='detached',timeout=135000)
        expired=snap(a)
        assert expired['world']['clock']['server_tick']>=drop['expires']
        assert projected(prior)==projected(expired)
        self.note('expired',drop=uid,expires=drop['expires'],tick=expired['world']['clock']['server_tick'])
        self.return_home(a,uid)
        self.restore(a,eggs)
        for p in (b,a):
            p.locator('#party-toggle').click()
            if p==a:
                p.locator('#party-title').filter(has_text='1 / 6').wait_for()
            p.once('dialog',lambda d:d.accept() if d.message=='确认退出当前队伍？' else d.dismiss())
            click(p,'#party-body [data-action=leave]','party')
            p.locator('#party-body [data-action=create]').wait_for()
            p.locator('#party-close').click()
        result={}
        for p,key,row in zip((a,b),'AB',rows,strict=True):
            end=snap(p)
            self.logout(p)
            saved=verify_save(site,end)
            owner=row['ids'][0]
            ledger=site.query(sql(owner))
            save(self.out/(key+'-ledger.json'),ledger)
            reconcile(samples[key],ledger,owner,team)
            page=self.open_slot(row,key,0,end)
            final=snap(page)
            assert len(final['world']['pets'])==3 and final['world']['map']=='057'
            if key=='A':
                assert book(page) and all(pets(game(page))[k]['hp']>0 for k in eggs)
            else:
                assert not dex(game(page))
            self.r.ui.shot(page,key+'-returned')
            self.logout(page)
            assert verify_save(site,final)==saved
            result[key]=dict(saved=saved,kills=len(ledger),samples=samples[key],
                guarantees=sum(s['attempt']==25 for s in samples[key]))
        return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high'])
    parser.add_argument('group',choices=['high14','high15','high16'])
    args=parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    site=Installation(args.installation)
    assert not site.baseline['active'] and BASE==ORIGIN
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    rows=high_accounts(site,args.group,storage=True)[:2]
    ids=','.join(r['ids'][0] for r in rows)
    assert site.query(f"""SELECT count(*) FROM characters c JOIN character_assets a ON a.character_id=c.id
        WHERE c.id IN ({ids}) AND c.slot=0 AND a.state->>'version'='1'
        AND NOT EXISTS (SELECT FROM kill_settlements WHERE character_id=c.id)""")==[2]
    players={k:(r['account'],r['password']) for k,r in zip('AB',rows,strict=True)}
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='corecheck-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Core(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=True,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.run(site,rows)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==4
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified corecheck',flush=True)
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

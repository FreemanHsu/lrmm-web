"""rc6high/rc7high. Only UI writes, local read-only state and ledger checks."""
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
from ..storage.main import verify_save
from ..workshop.main import Workshop, OUTPUT, projected, save, digest
from ..extension.evidence import revision
from ..petchecks.main import game, snap, command
from ..party.main import ORIGIN
from types import SimpleNamespace
from .checks import SPEC, offer_ok, equip


class Jewelry(Workshop):
    def enter_a(self,row,expected=None):
        r=self.r
        p=self.pages['A']=r.ui.open_page(self.browser)
        self.net.listen(p,'A')
        chars=r.ui.login(p,'A')
        assert len(chars)==2 and {v['id'] for v in chars}==set(row['ids'])
        hero,=[v for v in chars if v['slot']==0]
        assert hero['id']==row['ids'][0] and hero['type']==0
        r.world.enter(p,hero['name'],hero['id'],'057' if expected else '082')
        start=snap(p)
        if expected:
            assert projected(start)==projected(expected) and start['epoch']>expected['epoch']
            return p
        g=start['world']['game']
        assert hero['level']==30 and g['version']==1
        assert r.market.gold(p)==g['economy']['bound_gold']==25000
        assert sorted(v['kind'] for v in g['bag'])==[262,4338,4339,8368]
        r.market.panel(p)
        r.battle.command(p,'grant-supplies')
        r.market.panel(p,False)
        r.pets.home(p)
        return p

    def mine(self,p):
        r=self.r
        if p.locator('#game-auto').get_attribute('aria-pressed')=='false':
            r.battle.command(p,'game-auto')
        clock=SimpleNamespace(start=time.monotonic(),active=0,phase=None)
        g=r.Game(p,clock,self.out)
        g.level=30
        try:
            for dest in ('130','001'):
                self.station(p,dest)
            for attempt in range(151):
                assert not (self.out/'STOP').exists() and not r.ui.errors
                count=r.market.count(p,5405)
                if count>=8:
                    self.note('collected',kind=5405,count=count,kills=g.kills,attempts=attempt)
                    break
                assert attempt<150 and time.monotonic()-clock.start<1500
                g.hunt('001',55,183,113)
            for dest in ('130','057'):
                self.station(p,dest)
            r.move(p,91,110)
        finally:
            g.events.close()
            g.levels.close()

    def craft(self,p,kind):
        m=self.r.market
        before=game(p)
        ids={v['id'] for v in before['bag']}
        gp,ore=m.gold(p),m.count(p,5405)
        with p.expect_response(BASE+'/api/workshop') as reply:
            p.locator('#work-refresh').click()
        q=reply.value.json()
        assert reply.value.status==200 and q['near'] and q['version']==before['version']
        offer=q['craft'][str(kind)]
        offer_ok(offer,kind)
        p.locator('#work-mode').select_option('craft')
        p.locator('#work-choice').select_option(str(kind))
        assert '51 GP' in p.locator('#work-preview').inner_text()
        p.locator('#work-review').click()
        ack=command(self,p,'work-confirm','craft',asset_version=q['version'])
        assert gp-m.gold(p)==51 and ore-m.count(p,5405)==2
        item,=[v for v in game(p)['bag'] if v['id'] not in ids]
        assert item['kind']==kind and item['name']==SPEC[kind][1] and item['qty']==1
        assert item.get('bound',False)==offer['bound']
        self.note('made',offer=offer,item=item,gp=m.gold(p))
        return item['id'],ack

    def display(self,p):
        g=game(p)
        rows=p.locator('#gear-list > *').all_text_contents()
        for kind,(part,name,stat) in SPEC.items():
            label='戒指' if part=='ring' else '手镯'
            line,=[r for r in rows if r.startswith(label+' · ')]
            item=(g['economy']['gear'] or {}).get(part)
            if item:
                assert name in line and item['kind']==kind
                assert p.locator('#unequip-'+part).locator('..').get_attribute('data-id')==item['id']
            else:
                assert '未装备' in line
        return rows

    def run(self,site,row):
        p=self.enter_a(row)
        self.mine(p)
        m=self.r.market
        m.panel(p)
        gp,ore=m.gold(p),m.count(p,5405)
        p.locator('#shop-open').click()
        p.locator('#workshop summary').click()
        made=[self.craft(p,k) for k in (270,290,270,290)]
        assert gp-m.gold(p)==204 and ore-m.count(p,5405)==8
        assert len({uid for uid,_ in made})==4
        p.locator('#workshop summary').click()
        self.note('empty',slots=self.display(p))
        ledger=[(receipt,-51) for _,receipt in made]
        for n,(uid,_) in enumerate(made):
            before=game(p)
            p.locator(f'#game-bag li[data-id="{uid}"] button').click()
            detail=[p.locator('#'+k).inner_text() for k in ('item-name','item-description','item-equip','economy-status')]
            if n>=2:
                self.r.ui.shot(p,'before-replace-'+str(n))
            ack=command(self,p,'item-equip','equip',target=uid)
            ledger.append((ack,None))
            after=game(p)
            previous=equip(before,after,uid)
            assert previous==(made[n-2][0] if n>=2 else None)
            self.note('slots',incoming=uid,replaced=previous,preview=detail,rows=self.display(p),
                      status=p.locator('#economy-status').inner_text(),effective=after['economy']['effective'])
            self.r.ui.shot(p,'worn-'+str(n))
        expected=self.display(p)
        m.panel(p,False)
        end=snap(p)
        self.logout(p)
        saved=verify_save(site,end)
        p=self.enter_a(row,end)
        m.panel(p)
        assert self.display(p)==expected
        self.r.ui.shot(p,'returned')
        m.panel(p,False)
        again=snap(p)
        self.logout(p)
        assert verify_save(site,again)==saved
        cid=int(row['ids'][0])
        rows=site.query(f"""SELECT json_build_object('id',r.request_id,'v',r.version,'result',r.result,
             'delta',g.delta) FROM receipts r LEFT JOIN gp_ledger g USING(character_id,version)
             WHERE r.character_id={cid} AND r.kind='game' ORDER BY r.version""")
        by_id={v['id']:v for v in rows}
        assert len(by_id)==len(rows)
        for ack,delta in ledger:
            assert by_id[ack['request_id']]==dict(id=ack['request_id'],v=ack['version'],result=ack['result'],delta=delta)
        save(self.out/'receipts.json',rows)
        return dict(saved=saved,gear=expected,ids=[v[0] for v in made],gp_spent=204,consumed=8)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',choices=['high18','high21'])
    args=parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    site=Installation(args.installation)
    assert not site.baseline['active'] and BASE==ORIGIN
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    rows=high_accounts(site,args.group)[:1]
    ids=','.join(r['ids'][0] for r in rows)
    assert site.query(f"""SELECT count(*) FROM characters c JOIN character_assets a ON a.character_id=c.id
        WHERE c.id IN ({ids}) AND c.slot=0 AND a.state->>'version'='1'
        AND NOT EXISTS (SELECT FROM kill_settlements WHERE character_id=c.id)""")==[1]
    players={k:(r['account'],r['password']) for k,r in zip('A',rows,strict=True)}
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='jewelry-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Jewelry(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=True,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.run(site,rows[0])
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified jewelry',flush=True)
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

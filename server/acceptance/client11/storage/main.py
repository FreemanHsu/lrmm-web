"""11A3. Dedicated storage fixtures or restored, verified workshop recipient."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import traceback

from server.acceptance.client11.fixture import STORAGE, high_accounts
from server.acceptance.client11.lab import BASE, LAB, PINS, ROOT, Installation
from server.acceptance.client11.progression.main import Network
from server.acceptance.client11.workshop.main import OUTPUT, Workshop, projected
from server.acceptance.s8e.run import ARCHIVE, digest, owned, save
from server.acceptance.v010.web_audit import web_audit


def read(path):
    return json.loads(owned(path,private=True).read_bytes())


def restore_chain(site,run):
    match=re.fullmatch(r'withdraw([1-9][0-9]*)',site.root.name)
    assert match and re.fullmatch(r'rc[1-9][0-9]*',Path(run['installation']).name)
    chain=[]
    name,system=site.root.name,site.system_id
    seen=set()
    while str(LAB/name)!=run['installation']:
        assert re.fullmatch(r'(restore|withdraw)[1-9][0-9]*',name) and name not in seen
        seen.add(name)
        marker=read(LAB/(name+'-source.json'))
        source=marker['source']
        assert source in PINS and source not in seen
        assert marker['package']==site.proof['package']==run['package']==PINS[source]
        assert marker['system_id']==system and system!=run['system_id']
        assert ARCHIVE.fullmatch(marker['archive'])
        profile=owned(LAB/source/'var/s1/candidate',directory=True,private=True)
        location,previous=owned(profile/'cluster.id',private=True).read_text().split()
        assert location==str(LAB/source) and previous.isdecimal() and previous!=system
        folder=owned(profile/'backups'/marker['archive'],directory=True,private=True)
        meta=read(folder/'metadata.json')
        assert meta['sha256']==marker['sha256']==digest(owned(folder/'database.dump',private=True))
        assert meta['software_sha256']==site.proof['binary'] and meta['rules_digest']==run['rules']
        assert meta['name']==marker['archive'] and meta['database']=='lrmm_s1_candidate'
        chain.append(marker)
        name,system=source,previous
    assert len(chain)==2 and chain[0]['source']=='restore'+match[1]
    assert run['system_id']==system
    return chain


def resale_source(site,group,prior):
    assert re.fullmatch(r'(restore|withdraw)[1-9][0-9]*',site.root.name)
    assert prior.parent==OUTPUT and prior.name.startswith('workshop-')
    owned(prior,directory=True,private=True)
    run=read(prior/'run.json')
    result=read(prior/'result.json')
    after=read(prior/'after.json')['B']
    assert run['group']==group and run['mode']==result['mode']=='transfer'
    assert run['rules']==site.baseline['rules_digest']
    chain=restore_chain(site,run)
    assert after['assets']['hero']['id']==result['actor_ids'][1]
    hat,=[v for v in after['assets']['bag'] if v['id']==result['hat']]
    assert hat['kind']==230 and hat['upgrade']==10 and not hat.get('bound')
    return after,hat,chain


def verify_save(site,snap):
    book=json.loads((ROOT/'server/content/v010.json').read_bytes())
    assert book['id']==site.proof['catalog']
    proof=web_audit.capture(snap,book,web_audit.curve(ROOT/'server/internal/combat/catalog.go'))
    return web_audit.verify(proof,site.query(web_audit.query_sql(proof)))


def loadout(pets):
    by_slot={p['slot']:p for p in pets if p['place']=='vault'}
    assert len(pets)==len({p['id'] for p in pets})==81
    assert set(by_slot)==set(range(78))
    assert all(v['kind']==(2,85)[i%2] and v['bound'] and v['hp']==v['max_hp']>0
               and v['mp']==v['max_mp'] and not v['gear']['kind'] for i,v in by_slot.items())
    assert sorted(p['slot'] for p in pets if p['place']=='team')==[0,1,2]
    return [by_slot[i]['id'] for i in range(78)]


class Session(Workshop):
    def open_slot(self,row,key,slot,expected=None):
        from server.acceptance.s8b import levels
        r=self.r
        p=self.pages[key]=r.ui.open_page(self.browser)
        self.net.listen(p,key)
        chars=r.ui.login(p,key)
        assert len(chars)==2 and {v['id'] for v in chars}==set(row['ids'])
        hero,=[c for c in chars if c['slot']==slot]
        spec=levels.PLAN[slot]['ABC'.index(key)]
        assert hero['id']==row['ids'][slot] and (hero['level'],hero['type'])==spec[:2]
        r.world.enter(p,hero['name'],hero['id'],'057' if expected else spec[2])
        start=levels.snapshot(p)
        if expected:
            assert projected(start)==projected(expected)
            assert start['epoch']>expected['epoch']
            return p
        g=start['world']['game']
        assert g['version']==1 and not g['pets']['mix_skill']
        assert g['economy']['bound_gold']==r.market.gold(p)==25000
        assert len(g['bag'])==7 and all(i['bound'] for i in g['bag'])
        assert {5980,5981,5982}<={v['kind'] for v in g['bag']}
        loadout(g['pets']['list'])
        r.market.panel(p)
        levels.cmd(p,'grant-supplies')
        r.market.panel(p,False)
        r.pets.home(p)
        self.note('storage-fixture',seat=key+str(slot),epoch=start['epoch'])
        return p

    def fixture(self,site,rows,mode):
        from . import checks
        pairs={'capacity':[('A',0)],'set':[('B',0)],'mix':[('C',0),('C',1),('A',1),('B',1)]}
        completed=[]
        for key,slot in pairs[mode]:
            row=rows['ABC'.index(key)]
            p=self.open_slot(row,key,slot)
            name=key+str(slot)
            result={'capacity':checks.capacity,'set':checks.outfit,'mix':checks.fusion}[mode](self,p,name)
            end=self.r.world.reset(p)
            audit=verify_save(site,end)
            self.logout(p)
            p=self.open_slot(row,key,slot,end)
            returned=self.r.world.reset(p)
            assert audit==verify_save(site,returned)
            if mode=="capacity":
                game=returned["world"]["game"]
                economy=game["economy"]
                assert int(economy["bank"])==economy["bound_bank"]==600
                assert len(game["bag"])==80 and len(economy["vault"])==79
                assert any(v["gear"].get("id")==result["worn"] for v in game["pets"]["list"])
                result.update(relogin_bank=600,relogin_bound_bank=600)
            self.r.ui.shot(p,'relogin-'+name)
            self.logout(p)
            sample=dict(result,seat=name,relogin=audit)
            save(self.out/(name+'.json'),sample)
            completed.append(sample)
            if mode=='mix' and result['guaranteed']:
                break
        return dict(samples=completed,complete=mode!='mix' or completed[-1]['guaranteed'])

    def resale(self,site,after,hat,marker):
        from .checks import resale
        p=self.enter('B',2,after)
        assert verify_save(site,self.r.world.reset(p))
        result=resale(self,p,hat)
        snap=self.r.world.reset(p)
        audit=verify_save(site,snap)
        self.logout(p)
        p=self.enter('B',2,projected(snap))
        assert audit==verify_save(site,self.r.world.reset(p))
        self.r.ui.shot(p,'relogin-sale')
        self.logout(p)
        return dict(samples=[dict(result,relogin=audit)],source=marker,complete=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation')
    parser.add_argument('group')
    parser.add_argument('mode',choices=('capacity','set','mix','resale'))
    parser.add_argument('--prior',type=Path)
    parser.add_argument('--restart',type=Path)
    parser.add_argument('--withdrawal',type=Path)
    args=parser.parse_args()
    assert all(bool(arg)==(args.mode=='resale') for arg in (args.prior,args.restart,args.withdrawal))
    site=Installation(args.installation)
    if args.prior:
        from ..restart.verify import verify
        from ..drain import assert_idle
        assert_idle(site)
        verify(args.restart,args.withdrawal)
        report=read(args.withdrawal/'result.json')
        assert report['target']==site.root.name and report['system_id']==site.system_id
        source=resale_source(site,args.group,args.prior)
        players=site.players(args.group)
        assert set(players)=={'A','B'}
    else:
        assert args.group in STORAGE
        rows=high_accounts(site,args.group,storage=True)
        players={key:(r['account'],r['password']) for key,r in zip('ABC',rows,strict=True)}
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='storage-'+args.mode+'-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Session(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,mode=args.mode,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 prior=args.prior.name if args.prior else None,synthetic=not args.prior,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.resale(site,*source) if args.prior else w.fixture(site,rows,args.mode)
            assert not ui.errors and not ui.paths['/live-connection.js']
            n=2*len(result['samples'])
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==n
            site.check()
            save(out/'result.json',result)
            if not result['complete']:
                raise SystemExit('No guaranteed attempt observed. Preserve the sample as partial.')
            print('PASS',args.mode,flush=True)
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

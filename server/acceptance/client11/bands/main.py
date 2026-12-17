"""11A ordinary Chrome journeys on a single pinned candidate."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import traceback

from server.acceptance.client11.lab import BASE, ROOT, Installation
from server.acceptance.s8e.run import digest, save


def accounts(site, mode, groups):
    assert len(groups)==len(set(groups))==(3 if mode=='party6' else 1)
    if mode in ('early','respawn'):
        players=site.players(groups[0])
        assert set(players)=={'A'}
        username,password=players['A']
        assert username.startswith('c11_') and password
        return players, []
    from server.acceptance.client11.fixture import high_accounts
    limit=2 if mode=='party6' else 3
    batches=[high_accounts(site,group) for group in groups]
    assert len({row['account'] for batch in batches for row in batch})==3*len(groups)
    assert len({cid for batch in batches for row in batch for cid in row['ids']})==6*len(groups)
    rows=[row for batch in batches for row in batch[:limit]]
    return {k:(row['account'],row['password']) for k,row in zip('ABCDEF',rows)}, rows


def validate_revivals(rows, receipts):
    assert len(rows)==len(receipts)==3
    previous=0
    for r,record,wallet,fee in zip(rows,receipts,(440,9,0),(30,4,0),strict=True):
        version=record['version']
        assert version>previous
        previous=version
        assert (record['wallet'],record['fee'],record['left'])==(wallet,fee,wallet-fee)
        assert r==[version,wallet,fee,wallet-fee,'revival' if fee else None,
                   -fee if fee else None,wallet if fee else None,wallet-fee if fee else None]


def check_revivals(site, report):
    cid=report['character']
    assert cid.isascii() and cid.isdecimal()
    rows=site.query(f"""SELECT json_build_array(r.version,r.wallet_before,r.fee,r.wallet_after,
        g.reason,g.delta,g.balance_before,g.balance_after) FROM revival_ledger r
        LEFT JOIN gp_ledger g USING(character_id,version)
        WHERE r.character_id={cid} ORDER BY r.version""")
    validate_revivals(rows,report['revivals'])
    report['revival_ledger']=rows


def verify_requests(path,n):
    import json
    records=[json.loads(line) for line in path.read_text().splitlines()]
    for endpoint in ('login','characters/select','logout'):
        assert sum(r['path']==endpoint and r['event']=='response' and 200<=r['status']<300
                   for r in records)==n
    assert not any(r['event']=='failed' and r['path'] in ('move','game','party','characters/select','logout')
                   for r in records)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation')
    parser.add_argument('mode',choices=('early','respawn','high','party6','assist','income','chapter'))
    parser.add_argument('groups',nargs='+')
    parser.add_argument('--band',choices=(3,4,5),type=int)
    args=parser.parse_args()
    assert args.mode=='high' or not args.band
    site=Installation(args.installation)
    credentials,rows=accounts(site,args.mode,args.groups)
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    folder=ROOT/'var/client11'
    assert folder.resolve()==folder
    folder.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(dir=folder,prefix='bands-'+args.mode+'-'))
    print(out,flush=True)
    from server.acceptance.client11.progression.main import Network
    from . import journeys, team
    ui=journeys.ui
    assert ui is team.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',credentials
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        net=Network(out)
        try:
            run=dict(site.proof, mode=args.mode, groups=args.groups, band=args.band, chrome=browser.version,
                     platform=platform.platform(), system_id=site.system_id, rules_digest=site.baseline['rules_digest'],
                     head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                     scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')},
                     synthetic_levels=bool(rows), net_time_credit=0)
            save(out/'run.json',run)
            from . import extra, chapter
            if args.mode=='assist':
                proof=extra.assist(browser,rows[2],net)
            elif args.mode=='income':
                proof=extra.income(browser,rows,site,net)
            elif args.mode=='chapter':
                proof=chapter.run(browser,rows[1],net)
            elif args.mode=='party6':
                proof=team.run(browser,rows,site,net)
            elif args.mode=='high':
                proof=[journeys.sample(browser,rows,b,net) for b in ([args.band] if args.band else [3,4,5])]
            elif args.mode=='early':
                proof=journeys.early(browser,net)
            else:
                proof=journeys.respawn(browser,net)
                check_revivals(site,proof[0])
            assert not ui.errors and not ui.paths['/live-connection.js']
            n=12 if args.mode=="party6" else len(proof)
            if args.mode in ('early','high','chapter','income'):
                from .review import relog
                for result in proof:
                    relog(browser,rows,site,net,result)
                    n+=1
            assert ui.paths['/api/login']==ui.paths['/api/characters/select']==ui.paths['/api/logout']==n
            assert ui.paths['/api/game'] and not net.bad
            net.file.flush()
            verify_requests(out/'network.jsonl',n)
        except Exception:
            for i,context in enumerate(browser.contexts):
                for p in context.pages:
                    if not p.is_closed() and p.locator('#world').is_visible():
                        ui.shot(p,'failure-'+str(i))
            raise
        finally:
            net.file.close()
            browser.close()
    site.check()
    save(out/'report.json',dict(run,logins=n,samples=proof))
    print('PASS',args.mode,[(v['level'],v['quests']) for v in proof],flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None

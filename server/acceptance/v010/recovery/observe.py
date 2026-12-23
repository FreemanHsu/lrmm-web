"""Compare online snapshots with persisted candidate rows, without exporting saves."""
import argparse, json, os, re, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
assert __debug__ and ROOT==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')==Path.cwd()
sys.path.insert(0,str(ROOT))
from tests.recovery.restore.run import BASELINE, Recovery, owned, digest, restricted_env
from server.acceptance.v010.play.route import ui, world, battle
from server.acceptance.v010.web_audit import web_audit as check


class Guard:
    query=Recovery.query

    def __init__(self,root,package,catalog):
        self.root=owned(root,directory=True,private=True)
        assert root==Path('/Users/jun/lrmm-v010') or re.fullmatch(r'/private/tmp/lrmm-(?:v010[.]|recovery-)[a-zA-Z0-9_-]{6,24}',str(root))
        profile=owned(root/'var/s1/candidate',directory=True,private=True)
        assert not (profile/'network.json').exists()
        self.data=owned(profile/'data',directory=True,private=True)
        self.SOCKET=owned(profile/'socket',directory=True,private=True)
        self.psql=Path('/opt/homebrew/opt/postgresql@17/bin/psql').resolve(strict=True)
        marker=owned(profile/'cluster.id').read_text().split()
        assert len(marker)==2 and marker[0]==str(root) and marker[1].isdecimal()
        self.system_id=marker[1]
        assert digest(owned(root/'SHA256SUMS'))==package
        self.sig={n:digest(owned(root/n)) for n in ('lrmm','control')}
        subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=root,env=restricted_env(),check=True,stdout=subprocess.DEVNULL)
        self.pid=owned(profile/'server.pid').read_text().strip()
        self.check()
        row,=self.query(BASELINE)
        assert row['manifest']==catalog['id'] and row['schema']==15

    def check(self):
        assert self.pid.isdecimal() and int(self.pid)>1
        assert subprocess.check_output(['ps','-ww','-p',self.pid,'-o','command='],text=True).strip()==str(self.root/'lrmm')+' serve candidate'
        assert all(digest(owned(self.root/n))==v for n,v in self.sig.items())


def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument('install',type=Path)
    ap.add_argument('package')
    ap.add_argument('--catalog',type=Path,default=ROOT/'server/content/v010.json')
    ap.add_argument('--prior',type=Path)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    assert not args.write or args.prior
    catalog=json.loads(args.catalog.read_bytes())
    thresholds=check.curve(ROOT/'server/internal/combat/catalog.go')
    guard=Guard(args.install,args.package,catalog)
    ui.BASE='http://[::1]:18974'
    ui.URL=ui.BASE+'/?mode=remake'
    ui.ART=Path(tempfile.mkdtemp(prefix='observe-',dir=ROOT/'var/v010'))
    print(ui.ART,flush=True)
    ui.credentials={k:(os.environ.pop('S1_USER_'+k),os.environ.pop('S1_PASS_'+k)) for k in 'ABC' if 'S1_USER_'+k in os.environ}
    assert 'A' in ui.credentials
    results={}
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            for key in ui.credentials:
                guard.check()
                p=world.page(browser)
                role,=ui.login(p,key)
                world.enter(p,role['name'],role['id'],role['map'])
                def observe():
                    snap=world.reset(p)
                    assert snap['world']['player']['id']==role['id']
                    proof=check.capture(snap,catalog,thresholds)
                    return check.verify(proof,guard.query(check.query_sql(proof)))
                results[key]=observe()
                print(key,results[key]['fields'],'fields verified',flush=True)
                if args.prior:
                    previous=json.loads((args.prior/'report.json').read_bytes())
                    assert check.compare(previous[key],results[key])
                    print('unchanged',key,flush=True)
                if args.write and key=='B':
                    assert p.locator('#grant-gold').is_enabled()
                    battle.command(p,'grant-gold')
                    results['continued']=observe()
                    assert results['continued']!=results[key]
                    print('new durable operation',key,flush=True)
                ui.logout(p)
                p.context.close()
            assert not ui.errors
        finally:
            browser.close()
    guard.check()
    (ui.ART/'report.json').write_text(json.dumps(results)+'\n')

if __name__=='__main__':
    main()

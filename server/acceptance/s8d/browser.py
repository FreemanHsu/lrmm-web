"""Candidate only. Exercise roles, archived snapshots and a restore on an isolated local copy."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.acceptance.s8a import browser as ops

def checked(root):
    assert __debug__ and re.fullmatch(r'/private/tmp/lrmm-candidate-[a-zA-Z0-9_-]{6,24}',str(root))
    assert root==root.resolve(strict=True) and root.stat().st_mode&0o777==0o700
    subprocess.run(['./control','status'],cwd=root,check=True)
    profile=root/'var/s1/candidate'
    def private(file):
        return file.resolve()==file and file.stat().st_uid==os.getuid() and file.stat().st_mode&0o777==0o600
    path=profile/'initial-access.json'
    assert private(path)
    return profile,{r['name']:r['password'] for r in json.loads(path.read_bytes())}

def main():
    root=Path(sys.argv[1])
    profile,keys=checked(root)
    ops.ORIGIN='http://127.0.0.1:18975'
    ops.OPS=ops.ORIGIN+'/ops/'
    ops.ui.BASE='http://[::1]:18974'
    ops.ui.URL=ops.ui.BASE+'/?mode=remake'
    ops.ART=ops.ui.ART=root/'verification'
    ops.ART.mkdir(mode=0o700,exist_ok=False)
    with ops.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ops.ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            ops.run(browser,keys)
            with (ops.ART/'players.json').open('x') as output:
                json.dump(dict(accounts=ops.ui.credentials,names=ops.ui.NAMES[:2]),output)
            viewer,_=ops.login(browser,'viewer',keys['viewer'])
            for action in ['backup','restore']:
                assert ops.probe(viewer,'preview',dict(action=action),403)['code']=='OPERATOR_DENIED'
            admin,_=ops.login(browser,'maintainer',keys['maintainer'])
            admin.set_default_timeout(120000)
            ops.preview(admin,'backup')
            saved=ops.confirm(admin)
            archive=saved['backups'][0]['name']
            record=saved['data']['audit'][0]
            assert record['action']=='backup' and record['status']=='success' and record['archive']==archive
            ops.preview(admin,'restore',f'[data-backup="{archive}"]')
            restored=ops.confirm(admin)
            record=restored['data']['audit'][0]
            assert record['status']=='success' and record['action']=='restore' and record['archive']==archive
            assert re.fullmatch('r[0-9a-f]{8}',record['destination'])
            recovered=root/'var/s1/restores'/record['destination']
            metadata=json.loads((recovered/'restored.json').read_bytes())
            assert metadata==json.loads((profile/'backups'/archive/'metadata.json').read_bytes())
            assert not (recovered/'data/postmaster.pid').exists()
            assert metadata['accounts']==metadata['characters']==2
            for p in [viewer,admin]:
                ops.click(p,'#logout','logout')
                ops.probe(p,'read',{'query':''},401)
            (ops.ART/'archive.json').write_text(json.dumps(dict(archive=archive,recovered=record['destination'])))
            print('web backup and isolated restore',archive,record['destination'])
        finally:
            browser.close()

if __name__=='__main__':
    os.umask(0o077)
    try:
        main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            if f.filename.endswith('.py'): print(Path(f.filename).name,f.lineno)
        raise SystemExit(type(exc).__name__) from None

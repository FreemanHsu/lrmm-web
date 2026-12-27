"""Pull exactly one synthetic mini archive, recover in a fresh local PG, check all ledgers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'audit'))
from backup_cycle import NAME, digest, verify, check
import audit

SSH=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8',
     '-o','ServerAliveInterval=15','-o','ServerAliveCountMax=4','mini']
PG=Path('/opt/homebrew/opt/postgresql@17/bin').resolve()
INSTALL=Path('/Users/jun/lrmm-v010')
ENV={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':str(Path.home()),'LC_ALL':'C'}
PROFILE=Path('var/s1/candidate')
LIMIT=20*1024**3


def remote(folder,package,name):
    # No remote path, option or command is accepted as a caller string.
    check(NAME.fullmatch(name) and re.fullmatch('[0-9a-f]{64}',package),'pins')
    guard=f"""set -eu
cd /Users/jun/lrmm-v010
test "$(pwd -P)" = /Users/jun/lrmm-v010
test "$(sysctl -n hw.model)" = Mac16,10
test "$(shasum -a 256 SHA256SUMS|cut -d' ' -f1)" = {package}
cmp var/s7/fixture.id var/s1/candidate/cluster.id
cd var/s1/candidate/backups/{name}
test "$(pwd -P)" = /Users/jun/lrmm-v010/var/s1/candidate/backups/{name}
test -O . && test ! -L metadata.json && test ! -L database.dump || exit 8
"""
    for f in ['metadata.json','database.dump']:
        path=folder/f
        limit=16383 if f=='metadata.json' else m['bytes']
        command=f'test -O {f}; test -f {f}; test "$(stat -f %z {f})" -le {limit}; head -c {limit+1} {f}'
        with path.open('xb') as out:
            subprocess.run([*SSH,guard+command],check=True,stdout=out,timeout=1200)
        check(0<path.stat().st_size<=limit,'transfer length')
        if f=='metadata.json':
            check(path.stat().st_size<16384,'metadata')
            m=json.loads(path.read_bytes())
            check(m['name']==name and m['database']=='lrmm_s1_candidate' and
                  0<m['bytes']<shutil.disk_usage(folder).free-LIMIT,'archive allocation')


def restore(install,archive,check_sql,evidence):
    start=time.monotonic()
    r=Path(tempfile.mkdtemp(prefix='lrmm-recovery-',dir='/private/tmp'))
    print('new root',r,flush=True)
    def run(*args):
        return subprocess.check_output(args,cwd=r,env=ENV,timeout=1500,text=True).strip()
    for f in ['lrmm','server','web','assets.txt','SHA256SUMS','control','prepare']:
        run('/bin/cp','-cR',install/f,r)
    # Older releases have no license entry in their pinned manifest.
    if any(line.endswith('  LICENSE') for line in (r/'SHA256SUMS').read_text().splitlines()):
        check(not (install/'LICENSE').is_symlink() and (install/'LICENSE').is_file(), 'package license')
        run('/bin/cp','-c',install/'LICENSE',r)
    run('./prepare',PG)
    run('./control','init')
    folder=r/PROFILE/'backups'/archive.name
    folder.parent.mkdir(exist_ok=True,mode=0o700)
    run('/bin/cp','-cR',archive,folder)
    meta=verify(folder,digest(r/'lrmm'))
    run('./control','db-start')
    try:
        run('./lrmm','migrate','candidate')
        t=time.monotonic()
        db=Path(run('./control','restore',folder.name))
        restored=time.monotonic()
    finally:
        run('./control','stop')
    check(db.resolve()==db and db.parent==r/'var/s1/restores' and re.fullmatch('r[0-9a-f]{8}',db.name),'restore root')
    check(json.loads((db/'restored.json').read_bytes())['sha256']==meta['sha256'],'snapshot')
    data=db/'data'
    sock=db/'socket'
    for key,expected in [('listen_addresses',''),('unix_socket_directories',str(sock)),('port','55437'),('data_directory',str(data))]:
        check(run(PG/'postgres','-D',data,'-C',key)==expected,'restore isolation')
    run(PG/'pg_ctl','-D',data,'-l',db/'postgres.log','-w','start')
    try:
        pid=(data/'postmaster.pid').read_text().splitlines()
        check(pid[1]==str(data) and pid[4]==str(sock),'postmaster')
        conn=[PG/'psql','-XAtqw','-v','ON_ERROR_STOP=1','-h',sock,'-U','lrmm_s1','-p','55437','-d','lrmm_s1_candidate']
        check(run(*conn,'-c',"select current_setting('data_directory') where inet_client_addr() is null and current_setting('listen_addresses')=''")==str(data),'cluster')
        out=subprocess.run(conn,cwd=r,env=dict(ENV,PGOPTIONS='-c default_transaction_read_only=on'),
                           input=check_sql,text=True,capture_output=True,timeout=800,check=True)
        path=evidence/'ledger.json'
        path.write_text(out.stdout)
        proof=audit.read(path)
        failures=audit.verify(proof,[],True)
        check(proof['stats']['characters']==meta['characters'],'character count')
        check(not failures,'ledger '+str(failures))
    finally:
        check((data/'postmaster.pid').read_text().splitlines()[:2]==pid[:2] and
              run('/bin/ps','-ww','-p',pid[0],'-o','command=')==str(PG/'postgres')+' -D '+str(data),'owned restore pid')
        run(PG/'pg_ctl','-D',data,'-m','fast','-w','stop')
    return dict(restore_seconds=round(restored-t,3),install_restore_audit_seconds=round(time.monotonic()-start,3),
                stopped_restore=str(db),stats=proof['stats'],ledger_sha256=digest(path))


def main():
    check(__debug__ and ROOT==Path.cwd()==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web'),'worktree')
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('archive')
    p.add_argument('package')
    args=p.parse_args()
    check(INSTALL==INSTALL.resolve() and INSTALL.stat().st_uid==os.getuid() and
          digest(INSTALL/'SHA256SUMS')==args.package,'local package')
    check(NAME.fullmatch(args.archive) and shutil.disk_usage(ROOT).free>LIMIT,'archive')
    began=time.time()
    evidence=Path(tempfile.mkdtemp(dir=ROOT/'var/v010',prefix='offsite-'))
    print(evidence,flush=True)
    folder=evidence/args.archive
    folder.mkdir(mode=0o700)
    remote(folder,args.package,args.archive)
    m=verify(folder,digest(INSTALL/'lrmm'))
    catalog=ROOT/'server/content/v010.json'
    check(m['manifest']==json.loads(catalog.read_bytes())['id'] and m['schema']==15,'content')
    completed=time.time()
    sql=audit.render(catalog,ROOT/'server/content/equipment.json')
    result=restore(INSTALL,folder,sql,evidence)
    result.update(source='mini',package=args.package,archive=args.archive,sha256=m['sha256'],
                  snapshot_ms=m['at'],copied_ms=round(completed*1000),transfer_seconds=round(completed-began,3),
                  snapshot_age_at_copy_seconds=round(completed-m['at']/1000,3))
    (evidence/'report.json').write_text(json.dumps(result,sort_keys=True)+'\n')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    main()

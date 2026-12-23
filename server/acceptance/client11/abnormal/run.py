"""Offline by default. --postgres creates a new private PG17 test cluster, no listeners."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from server.acceptance.client11.lab import CONTENT, ROOT, LAB, digest, owned, restricted_env, save

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'abnormal_test.go.txt'
GO='/opt/homebrew/bin/go'
PORT=55439


def execute(args,**kwargs):
    return subprocess.check_output(args,text=True,timeout=180,**kwargs)


@contextmanager
def isolated(folder):
    assert folder.parent==LAB and re.fullmatch(r'abnormal-[a-z0-9_-]{8}',folder.name)
    owned(folder,private=True,directory=True)
    pg=Path('/opt/homebrew/opt/postgresql@17/bin').resolve(strict=True)
    env=dict(restricted_env(),LC_ALL='C',PGCONNECT_TIMEOUT='5',PGPASSFILE='/var/empty/c11-unused')
    def invoke(tool,*args):
        return execute([pg/tool,*args],env=env,cwd=folder)
    assert 'PostgreSQL) 17.' in invoke('postgres','--version')
    data,sock=folder/'data',folder/'socket'
    assert not os.path.lexists(data) and not os.path.lexists(sock)
    sock.mkdir(mode=0o700)
    invoke('initdb','-D',data,'-U','lrmm_s1','--locale=C','--encoding=UTF8',
           '--auth-local=trust','--auth-host=reject','--no-clean')
    owned(data,directory=True,private=True)
    marker=re.search(r'^Database system identifier:\s+([1-9]\d+)$',invoke('pg_controldata',data),re.M)
    system=marker.group(1)
    with owned(data/'postgresql.conf').open('a') as config:
        config.write(f"\nlisten_addresses=''\nport={PORT}\nunix_socket_directories='{sock}'\nunix_socket_permissions=0700\n")
    def verify():
        lines=owned(data/'postmaster.pid').read_text().splitlines()
        pid=int(lines[0])
        assert pid>1 and lines[1]==str(data) and lines[3:5]==[str(PORT),str(sock)]
        command=execute(['/bin/ps','-ww','-p',str(pid),'-o','command='],env=env)
        assert command.strip()==f'{pg}/postgres -D {data}'
        st=(sock/f'.s.PGSQL.{PORT}').lstat()
        assert stat.S_ISSOCK(st.st_mode) and st.st_uid==os.getuid()
        return pid
    invoke('pg_ctl','-D',data,'-l',folder/'postgres.log','-w','-t','60','start')
    pid=verify()
    try:
        invoke('createdb','-h',sock,'-p',str(PORT),'-U','lrmm_s1','-w','-T','template0','lrmm_s1_test')
        yield system
    finally:
        assert verify()==pid
        invoke('pg_ctl','-D',data,'-m','fast','-t','60','-w','stop')
        assert not os.path.lexists(data/'postmaster.pid')


def suite(folder,postgres):
    src=ROOT/'server/internal/release/client11_abnormal_test.go'
    assert not os.path.lexists(src)
    overlay=folder/'overlay.json'
    save(overlay,dict(Replace={str(src):str(owned(SOURCE))}))
    env=dict(restricted_env(),GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(folder/'cache'),
             GOENV='off',GOPROXY='off',GOWORK='off',GOTOOLCHAIN='local',GOSUMDB='off')
    path=folder/'release.test'
    execute([GO,'test','-overlay',overlay,'-mod=readonly','-c','-o',path,'./internal/release'],
            cwd=ROOT/'server',env=env)
    def check(name,extra):
        run=subprocess.run([path,'-test.run','^'+name+'$','-test.v','-test.timeout=90s'],
            env=dict(env,**extra),cwd=src.parent,text=True,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,timeout=110)
        with (folder/(name+'.log')).open('x') as file:
            file.write(run.stdout)
        print(run.stdout,flush=True)
        assert run.returncode==0 and '--- PASS: '+name in run.stdout and 'SKIP' not in run.stdout
    check('TestC11Memory',{})
    if postgres:
        with isolated(folder) as system:
            check('TestC11Database',dict(C11_TEST_ROOT=str(folder),C11_TEST_CLUSTER=system))
        save(folder/'result.json',dict(system_id=system,database='lrmm_s1_test',postgres=17,
             stopped=True,catalog=CONTENT,overlay=digest(SOURCE),binary=digest(path),runner=digest(Path(__file__)),
             tests={name:digest(folder/(name+'.log')) for name in ('TestC11Memory','TestC11Database')},
             head=execute(['/usr/bin/git','rev-parse','HEAD'],cwd=ROOT,env=env).strip()))


def main():
    if not __debug__ or ROOT!=Path.cwd() or ROOT!=Path('/Users/jun/.codex/worktrees/client-11/lrmm-web'):
        raise SystemExit('Expected client-11 worktree and assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--postgres',action='store_true')
    args=parser.parse_args()
    os.umask(0o077)
    if args.postgres:
        owned(LAB,directory=True,private=True)
        folder=Path(tempfile.mkdtemp(dir=LAB,prefix='abnormal-'))
        print(folder,flush=True)
        suite(folder,True)
    else:
        with tempfile.TemporaryDirectory(dir=HERE) as folder:
            suite(Path(folder),False)


if __name__=='__main__':
    main()

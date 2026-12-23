"""Offline by default. --postgres creates a new private PG17 test cluster, no listeners."""
import argparse
from ..abnormal.run import GO, isolated, execute
import os
from pathlib import Path
import subprocess
import tempfile

from server.acceptance.client11.lab import CONTENT, ROOT, LAB, digest, owned, restricted_env, save

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'revive_test.go.txt'
def suite(folder,postgres):
    src=ROOT/'server/internal/session/client11_revive_test.go'
    assert not os.path.lexists(src)
    overlay=folder/'overlay.json'
    save(overlay,dict(Replace={str(src):str(owned(SOURCE))}))
    env=dict(restricted_env(),GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(folder/'cache'),
             GOENV='off',GOPROXY='off',GOWORK='off',GOTOOLCHAIN='local',GOSUMDB='off')
    path=folder/'session.test'
    execute([GO,'test','-overlay',overlay,'-mod=readonly','-c','-o',path,'./internal/session'],
            cwd=ROOT/'server',env=env)
    def check(name,extra):
        run=subprocess.run([path,'-test.run','^'+name+'$','-test.v','-test.timeout=90s'],
            env=dict(env,**extra),cwd=src.parent,text=True,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,timeout=110)
        with (folder/(name+'.log')).open('x') as file:
            file.write(run.stdout)
        print(run.stdout,flush=True)
        assert run.returncode==0 and '--- PASS: '+name in run.stdout and 'SKIP' not in run.stdout
    check('TestHeroRecovery',{})
    check('TestC11Memory',{})
    if postgres:
        with isolated(folder) as system:
            check('TestC11Database',dict(C11_TEST_ROOT=str(folder),C11_TEST_CLUSTER=system))
        save(folder/'result.json',dict(system_id=system,database='lrmm_s1_test',postgres=17,
             stopped=True,expected_catalog=CONTENT,overlay=digest(SOURCE),binary=digest(path),runner=digest(Path(__file__)),
             tests={name:digest(folder/(name+'.log')) for name in ('TestHeroRecovery','TestC11Memory','TestC11Database')},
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

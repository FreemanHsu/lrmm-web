"""11C02. Test control's foreign PID and expired PID paths on a new stopped empty cluster."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from .lab import LAB, ROOT, PINS, digest, owned, restricted_env, save


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise SystemExit('use client-11 root with assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('candidate',choices=('rc6','rc7'),nargs='?',default='rc6')
    candidate=parser.parse_args().candidate
    os.umask(0o077)
    src=owned(ROOT/'var'/candidate,directory=True)
    assert digest(owned(src/'SHA256SUMS'))==PINS[candidate] and not os.path.lexists(src/'var')
    base=owned(LAB,directory=True,private=True)
    folder=Path(tempfile.mkdtemp(prefix='pid-',dir=base))
    root=folder/'empty'
    assert len(str(root/'var/s1/restores/r12345678/socket/.s.PGSQL.55437'))<=103
    print(folder,flush=True)
    def call(*args,check=True):
        return subprocess.run(args,cwd=root,env=restricted_env(),text=True,
                              check=check,timeout=90,capture_output=True)
    subprocess.run(['/bin/cp','-cR',src,root],check=True)
    call('shasum','-a','256','-c','SHA256SUMS')
    for name in ('control','prepare'):
        assert digest(root/name)==digest(ROOT/'server/deploy'/name)
    call('./prepare','/opt/homebrew/opt/postgresql@17/bin')
    call('./control','init')
    profile=owned(root/'var/s1/candidate',directory=True,private=True)
    pidfile=profile/'server.pid'
    assert not os.path.lexists(profile/'data/postmaster.pid')
    # Only a child created by this probe. No services or other processes are used.
    with subprocess.Popen(['/bin/sleep','10']) as witness:
        with pidfile.open('x') as f:
            f.write(str(witness.pid)+'\n')
        refused=call('./control','stop',check=False)
        assert refused.returncode!=0 and 'PID ownership mismatch; no signal sent' in refused.stderr
        assert witness.poll() is None and pidfile.read_text().strip()==str(witness.pid)
        assert witness.wait(timeout=15)==0
        assert call('ps','-p',str(witness.pid),'-o','pid=',check=False).returncode==1
    call('./control','stop')
    assert not os.path.lexists(pidfile) and not os.path.lexists(profile/'data/postmaster.pid')
    result=dict(package=PINS[candidate],live_refused=True,witness_exit=0,stale_cleared=True)
    save(folder/'result.json',result)
    print(result)


if __name__=='__main__':
    main()

"""Separate native Chrome tab test. No debugger port, Playwright focus override or game API calls."""
import json
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile

from server.acceptance.client11.lab import BASE, ROOT, Installation, digest, restricted_env, save


def main(name):
    site = Installation(name)
    assert site.baseline['active']==0
    source = Path(__file__).with_name('background.cjs')
    parent = ROOT/'var/client11'
    assert parent.resolve()==parent
    out = Path(tempfile.mkdtemp(prefix='visibility-'+name+'-',dir=parent))
    print(out,flush=True)
    # The credentials only enter the driver via stdin. Chrome receives a
    # separate private user-data-dir and an anonymous local debugging pipe.
    with tempfile.TemporaryDirectory(prefix='c11-chrome-') as profile:
        node = which('node')
        assert node
        proc = subprocess.run([node,source], text=True, env=restricted_env(),
                              input=json.dumps(dict(origin=BASE,profile=profile,login=site.players('perf')['A'])),
                              capture_output=True, timeout=120)
    if proc.returncode or proc.stderr:
        print(proc.stderr[:70] if proc.stderr.startswith(('start', '#', '.', 'input[', 'background')) else 'driver error')
        raise SystemExit('native Chrome probe failed')
    result = json.loads(proc.stdout)
    save(out/'visibility.json',dict(site.proof,script=digest(source),result=result))
    assert site.check()['active']==0
    assert result['states']==['visible','hidden','visible'] and result['same_window']
    assert result['logins']==1 and result['unchanged'] and result['closed']
    print('One login, same window, native hidden/visible and post-return movement verified')


if __name__=='__main__':
    main(sys.argv[1])

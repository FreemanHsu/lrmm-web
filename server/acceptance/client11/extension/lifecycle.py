"""Run D with real tab visibility instead of Playwright's default focus override."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import playwright

from ..lab import ROOT

BUNDLE='driver/package/lib/coreBundle.js'
SHA='874451b4e7acf90cda4330be42db2259c9e5036c22150f18016f04768434234c'
ORIGINAL='this._client.send("Emulation.setFocusEmulationEnabled", { enabled: true })'


def main(token, pin):
    return native_tabs(__package__+'.run', token, pin)


def native_tabs(module, *args):
    """Only disable the automation focus override in a temporary driver copy."""
    assert module in (__package__+'.run', 'server.acceptance.client11.visibility.main')
    assert __debug__ and Path.cwd()==ROOT
    source=Path(playwright.__file__).resolve().parent
    assert source.is_relative_to(ROOT/'.venv')
    assert hashlib.sha256((source/BUNDLE).read_bytes()).hexdigest()==SHA
    with tempfile.TemporaryDirectory(dir=ROOT/'var/client11',prefix='tab-') as temp:
        dest=Path(temp)/'playwright'
        subprocess.run(['/bin/cp','-cR',source,dest],check=True)
        bundle=dest/BUNDLE
        assert bundle.resolve()==bundle and not os.path.samefile(bundle,source/BUNDLE)
        text=bundle.read_text()
        assert text.count(ORIGINAL)==1
        bundle.write_text(text.replace(ORIGINAL,ORIGINAL.replace('enabled: true','enabled: false')))
        assert hashlib.sha256((source/BUNDLE).read_bytes()).hexdigest()==SHA
        print('Temporary driver with native visibility',hashlib.sha256(bundle.read_bytes()).hexdigest(),flush=True)
        return subprocess.run([sys.executable,'-B','-m',module,*args],
                              env=dict(os.environ,PYTHONPATH=temp)).returncode


if __name__=='__main__':
    os.umask(0o077)
    sys.exit(main(*sys.argv[1:]))

"""Install a verified S8-E copy without starting listeners or changing the source."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from run import ROOT, PROFILE, Recovery, digest, owned, restricted_env
from review import standard

# The mainline installer differs from the rehearsed one by one trailing LF.
PACKAGES = {
    '76edcd3b18177c342c5b61f2a8093b1ac517d1a5b155fd00f3af94363824d627',
    '0d660c71c83a6adab8a0b68903b3f52be68ad9a00878dfbb7f1bccf05f204fd9',
}
SOURCE = re.compile(r'/private/tmp/lrmm-(?:recovery|candidate)-[a-zA-Z0-9_-]{6,24}/var/s1/restores/r[a-f0-9]{8}')


def verify_package(package):
    if not __debug__:
        raise SystemExit('Python assertions required')
    owned(package, directory=True, private=True)
    assert package.parent == ROOT/'var/s8' and not (package/'var').exists()
    checksum = digest(owned(package/'SHA256SUMS'))
    assert checksum in PACKAGES
    files = {'SHA256SUMS'}
    for line in (package/'SHA256SUMS').read_text().splitlines():
        sha, path = line.split('  ',1)
        assert path not in files and digest(owned(package/path))==sha
        files.add(path)
    assert len(files)==291
    assert {str(p.relative_to(package)) for p in package.rglob('*') if p.is_symlink() or not p.is_dir()}==files
    return checksum


def materialize(package, source):
    checksum = verify_package(package)
    assert SOURCE.fullmatch(str(source))
    owned(source, directory=True, private=True)
    saved = owned(source/'restored.json', private=True).read_bytes()
    meta = json.loads(saved)
    standard(meta)
    assert meta['software_sha256']==digest(package/'lrmm')
    assert not (source/'data/postmaster.pid').exists()
    archive = source.parents[1]/'candidate/backups'/meta['name']
    assert re.fullmatch(r'b-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}',meta['name'])
    assert json.loads(owned(archive/'metadata.json',private=True).read_bytes())==meta
    assert digest(owned(archive/'database.dump',private=True))==meta['sha256']
    dest = Path(tempfile.mkdtemp(prefix='lrmm-recovery-',dir='/private/tmp'))
    def call(*args):
        subprocess.run(args,cwd=dest,env=restricted_env(),check=True,timeout=180,
                       stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
    call('/bin/cp','-cR',str(package)+'/.',str(dest))
    assert digest(dest/'SHA256SUMS') == checksum
    call('./prepare','/opt/homebrew/opt/postgresql@17/bin')
    call('./control','adopt-restored',str(source))
    with (dest/PROFILE/'restored.json').open('xb') as f:
        f.write(saved)
        f.flush()
        os.fsync(f.fileno())
    db = Recovery(str(dest),None)
    assert db.meta==meta and db.signatures[db.app]==meta['software_sha256']
    return dest


if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:
        raise SystemExit('Usage: recover.py <clean package dir> <stopped verified restore dir>')
    print(materialize(Path(sys.argv[1]),Path(sys.argv[2])))

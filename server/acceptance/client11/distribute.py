"""Create a local, reproducible uninitialized A-C package from the pinned manifest."""
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[3]
PIN = json.loads((ROOT/'server/acceptance/client11/fixtures/matrix/target.json').read_bytes())['AC']


def manifest(src):
    if src.is_symlink() or src.resolve()!=src or (src/'var').exists():
        raise ValueError('expected a pristine absolute package root')
    raw=(src/'SHA256SUMS').read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError('package identity')
    files={'SHA256SUMS':PIN}
    for line in raw.decode('ascii').splitlines():
        digest,name=line.split('  ')
        if not re.fullmatch(r'lrmm|prepare|control|assets\.txt|(?:web|server/world)/[a-zA-Z0-9_./-]+',name):
            raise ValueError('path outside distribution')
        if name in files or '..' in name or (src/name).resolve()!=src/name:
            raise ValueError('ambiguous path')
        files[name]=digest
    if len(files)!=564 or any(p.is_symlink() for p in src.rglob('*')):
        raise ValueError('unexpected release layout')
    if {str(p.relative_to(src)) for p in src.rglob('*') if not p.is_dir()}!=files.keys():
        raise ValueError('unexpected files')
    return files


def build(src,dest):
    files=manifest(src)
    os.umask(0o077)
    dest.mkdir(mode=0o700)
    out=dest/'lrmm-client11-macos-arm64.tar'
    with tarfile.open(out,'x',format=tarfile.GNU_FORMAT) as arc:
        for name in sorted(files):
            entry=tarfile.TarInfo(name)
            entry.mode=0o700 if name in ('lrmm','control','prepare') else 0o600
            with (src/name).open('rb') as stream:
                entry.size=os.fstat(stream.fileno()).st_size
                arc.addfile(entry,stream)
    with tarfile.open(out,'r:') as arc:
        for member in arc:
            if not member.isfile() or sha256(arc.extractfile(member).read()).hexdigest()!=files.pop(member.name):
                raise ValueError('archive verification')
    if files:
        raise ValueError('incomplete archive')
    with out.open('rb') as stream:
        digest=file_digest(stream,'sha256').hexdigest()
    (dest/'SHA256SUMS').write_text(digest+'  '+out.name+'\n')
    print(out, out.stat().st_size, digest)


if __name__=='__main__':
    if sys.platform!='darwin' or os.uname().machine!='arm64':
        raise SystemExit('expected macOS Apple Silicon')
    build(Path(sys.argv[1]),Path(sys.argv[2]))

"""Copy an existing Apple Silicon PG17 keg for a second Mac of the same OS/arch.
Run from a development checkout. No package installation or shared service changes.
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

KEG = Path('/opt/homebrew/Cellar/postgresql@17/17.12')
TOOLS = 'pg_ctl pg_controldata initdb postgres psql pg_dump pg_restore pg_config'.split()


def build(root):
    root.mkdir(mode=0o700)
    prefix = root / 'Cellar/postgresql@17/17.12'
    binary = prefix / 'bin'
    modules = root / 'lib/postgresql@17'
    shared = root / 'share/postgresql@17'
    linked = root / 'runtime'
    for folder in (binary, modules, linked):
        folder.mkdir(parents=True)
    shutil.copytree(KEG/'share/postgresql', shared)
    shutil.copyfile(KEG/'COPYRIGHT', root/'COPYRIGHT')
    sources = {}

    def relocate(original, new):
        path = original.resolve(strict=True)
        if not path.is_relative_to('/opt/homebrew/Cellar') or not path.is_file():
            raise ValueError(path)
        if new in sources:
            if sources[new] != path:
                raise ValueError(new)
            return
        sources[new] = path
        shutil.copyfile(path, new)
        new.chmod(0o700)
        changes = []
        lines = subprocess.check_output(['otool', '-L', new], text=True).splitlines()
        for line in lines[1:]:
            dep = line.strip().split(' (compatibility')[0]
            if dep.startswith(('/usr/lib/', '/System/Library/')):
                continue
            old = Path(dep)
            if dep.startswith('@loader_path/'):
                old = path.parent / dep.removeprefix('@loader_path/')
            elif not dep.startswith('/opt/homebrew/'):
                raise ValueError(dep)
            if old.resolve() == path:
                changes.extend(['-id', '@loader_path/'+new.name])
                continue
            dest = linked / old.name
            relocate(old, dest)
            changes.extend(['-change', dep, '@loader_path/'+os.path.relpath(dest, new.parent)])
        if changes:
            subprocess.run(['install_name_tool', *changes, new], check=True)
            subprocess.run(['codesign', '--force', '--sign', '-', new], check=True)
        subprocess.run(['codesign', '-v', new], check=True)
        new.chmod(0o500)

    for name in TOOLS:
        relocate(KEG/'bin'/name, binary/name)
    for lib in sorted((KEG/'lib/postgresql').glob('*.dylib')):
        if lib.name.startswith('lib') or 'perl' in lib.name:
            continue
        relocate(lib, modules/lib.name)
    for option, expected in [('--sharedir', shared), ('--pkglibdir', modules)]:
        value = subprocess.check_output([binary/'pg_config', option], text=True).strip()
        if value != str(expected):
            raise ValueError(value)
    with (root/'PGSUMS').open('x') as out:
        for f in sorted(root.rglob('*')):
            if f.is_symlink():
                raise ValueError(f)
            if f.is_file() and f.name != 'PGSUMS':
                print(hashlib.sha256(f.read_bytes()).hexdigest(), f.relative_to(root), sep='  ', file=out)
    print(binary)


if __name__ == '__main__':
    os.umask(0o077)
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit('Expected a fresh absolute output path')
    build(Path(sys.argv[1]).resolve())

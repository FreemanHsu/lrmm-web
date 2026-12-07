"""Copy old task-worktree var directories into a private, verified local archive.

Read-only toward worktrees. No Git refs, worktrees or source files are removed.
No symlinks are followed; no private file contents are emitted or committed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORKTREES = Path('/Users/jun/.codex/worktrees')
MAX_BYTES = 2 * 1024**3


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd, text=True).strip()


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024**2), b''):
            h.update(chunk)
    return h.hexdigest()


def manifest(root):
    result, total = {}, 0
    for current, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            p = Path(current) / name
            s = p.lstat()
            key = p.relative_to(root).as_posix()
            if stat.S_ISLNK(s.st_mode):
                result[key] = {'kind': 'symlink', 'target': os.readlink(p)}
            elif stat.S_ISREG(s.st_mode):
                total += s.st_size
                if total > MAX_BYTES or len(result) > 100000:
                    raise ValueError('Archive bound exceeded')
                result[key] = {'kind': 'file', 'size': s.st_size, 'sha256': digest(p)}
            elif not stat.S_ISDIR(s.st_mode):
                raise ValueError('Special file refused')
    return result


def candidates():
    result = []
    for block in git('worktree', 'list', '--porcelain').split('\n\n'):
        row = dict(line.split(' ', 1) for line in block.splitlines() if ' ' in line)
        path, branch = Path(row['worktree']), row.get('branch', '')
        if not re.fullmatch(r'refs/heads/codex/t[0-9]+-[a-z0-9-]+', branch):
            continue
        if (path.name != 'lrmm-web' or path.parent.parent != WORKTREES
                or path.is_symlink() or path.resolve() != path):
            raise ValueError('Unexpected task worktree path')
        source = path / 'var'
        if source.exists():
            if source.is_symlink() or not source.is_dir():
                raise ValueError('Unexpected var directory')
            result.append(dict(path=str(path), branch=branch, head=row['HEAD']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    out = ROOT / args.output
    base = ROOT / 'var' / 'milestone-archives'
    if out.parent != base or not re.fullmatch(r'[a-z0-9-]+', out.name) or out.exists():
        raise ValueError('Fresh private milestone archive required')
    if any(p.is_symlink() for p in (out, *out.parents)):
        raise ValueError('Symlink output refused')
    out.mkdir(mode=0o700, parents=True)
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  main_commit=git('rev-parse', 'HEAD'), complete=False, worktrees=[])
    try:
        for row in candidates():
            path = Path(row['path'])
            before = manifest(path / 'var')
            target = out / path.parent.name / 'var'
            target.parent.mkdir(mode=0o700)
            shutil.copytree(path / 'var', target, symlinks=True)
            if manifest(target) != before or manifest(path / 'var') != before:
                raise ValueError('Source or archive changed')
            if git('rev-parse', 'HEAD', cwd=path) != row['head']:
                raise ValueError('Worktree HEAD changed')
            report['worktrees'].append({**row, 'archive':str(target), 'manifest':before})
        report['complete'] = True
    finally:
        (out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'complete':True, 'worktrees':len(report['worktrees']),
                      'files':sum(len(r['manifest']) for r in report['worktrees']),
                      'manifest_sha256':digest(out/'manifest.json')}))


if __name__ == '__main__':
    main()

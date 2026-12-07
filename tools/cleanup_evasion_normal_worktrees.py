"""Root T444 normal-cast/audio milestone: archive, prove patch equivalence, clean.

Fixed stopped/accepted task set only. Default archives and reports without Git
deletion. --execute repeats every check, bundles refs and removes only this set.
No force worktree removal, history rewrite or main/current branch changes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / 'var/milestone-archives/t444/cleanup'
TASKS = (
    ('446', 'self-evasion-ui', 'd4d12ea', '6e24a76'),
    ('447', 'evasion-presentation', '00a6019', '0a9d267'),
    ('449', 'evasion-renderer', 'fedce64', 'c28b02d'),
    ('450', 'evasion-browser', '0cfdee7', 'b373865'),
    ('451', 'evasion-live', 'ea89e4a', '4f2b047'),
    ('454', 'evasion-audio', '23bf913', '3f6b5bf'),
)


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd)


def need(value):
    if not value:
        raise ValueError('Fixed milestone cleanup precondition changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    need(git('branch', '--show-current').strip() == b'codex/1707-complete-client')
    proof = json.loads((ROOT/'docs/evidence/t451-root-verification.json').read_text())
    need(proof['status'] == 'verified' and proof['one_cast'])
    audio = json.loads((ROOT/'docs/evidence/t454-audio-02/report.json').read_text())
    need(audio['status'] == 'passed' and audio['source_hashes_stable'])
    rows = []
    for task, suffix, original, integrated in TASKS:
        p = Path('/Users/jun/.codex/worktrees') / ('t'+task) / 'lrmm-web'
        branch = 'codex/t'+task+'-'+suffix
        head = git('rev-parse', original).decode().strip()
        target = git('rev-parse', integrated).decode().strip()
        need(p.resolve() == p and git('rev-parse', 'HEAD', cwd=p).decode().strip() == head)
        need(git('branch', '--show-current', cwd=p).decode().strip() == branch)
        need(git('rev-parse', branch).decode().strip() == head)
        need(not git('status', '--porcelain', '--untracked-files=all', cwd=p))
        subprocess.run(['git', 'merge-base', '--is-ancestor', target, 'HEAD'], cwd=ROOT, check=True)
        patch = git('diff', '--binary', head+'^', head)
        need(patch == git('diff', '--binary', target+'^', target))
        if task == '450':
            need(git('diff','--binary','fc21f77^','fc21f77') == git('diff','--binary','0f53d71^','0f53d71'))
            subprocess.run(['git','merge-base','--is-ancestor','0f53d71','HEAD'],cwd=ROOT,check=True)
        files = {}
        for raw in git('ls-files', '--others', '--ignored', '--exclude-standard', '-z', cwd=p).split(b'\0'):
            if not raw:
                continue
            name = raw.decode()
            source = p/name
            need((name.startswith('var/') or (source.parent.name == '__pycache__' and source.suffix == '.pyc')) and not any(x.is_symlink() for x in (source, *source.parents)))
            data = source.read_bytes()
            dest = BACKUP/('t'+task)/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                dest.write_bytes(data)
            need(dest.read_bytes() == data)
            files[name] = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
        rows.append(dict(task='T'+task, path=str(p), branch=branch, original=head, integrated=target,
            stopped=True, accepted_scope='T451 normal cast/UI/presentation and T454 offline audio; recovery remains pending',
            full_binary_patch_equal=True, clean=True, archived_files=files, worktree_removed=False, branch_removed=False))
    BACKUP.mkdir(parents=True, exist_ok=True)
    result = dict(rows=rows, retained=['main', 'codex/1707-complete-client', 'codex/t441-evasion-effects', 'codex/t445-self-evasion-session', 'codex/t452-evasion-recovery'], complete=False)
    output = ROOT / ('docs/evidence/t444-worktree-cleanup.json' if args.execute else 'var/t444-cleanup-audit.json')
    def save():
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    save()
    if args.execute:
        bundle = BACKUP/'accepted-task-branches.bundle'
        need(not bundle.exists())
        git('bundle', 'create', str(bundle), *[r['branch'] for r in rows])
        git('bundle', 'verify', str(bundle))
        refs = dict(line.split()[::-1] for line in git('bundle','list-heads',str(bundle)).decode().splitlines())
        need(all(refs['refs/heads/'+r['branch']] == r['original'] for r in rows))
        result.update(bundle=str(bundle.relative_to(ROOT)), bundle_verified=True, bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest())
        save()
        for row in rows:
            need(not git('status','--porcelain','--untracked-files=all',cwd=Path(row['path'])))
            git('worktree', 'remove', row['path'])
            row['worktree_removed'] = True
            save()
            need(git('rev-parse',row['branch']).decode().strip() == row['original'])
            git('branch', '-D', row['branch'])
            row['branch_removed'] = True
            save()
        result['complete'] = True
        save()
    print(json.dumps(dict(executed=args.execute, tasks=len(rows), archived_files=sum(len(r['archived_files']) for r in rows), complete=result['complete'])))


if __name__ == '__main__':
    main()

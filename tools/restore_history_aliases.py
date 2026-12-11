#!/usr/bin/env python3
"""Restore historical source lookups after the historical-evidence Git history cleanup.

Only missing original commits receive local refs/replace aliases. Existing
original history is left untouched. No network, checkout or game operation.
"""
from pathlib import Path
import argparse
import os
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true', help='Create missing local aliases atomically')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1')

    def git(*parts, check=True, data=None):
        return subprocess.run(['git', '-C', str(root), *parts], input=data,
                              text=True, capture_output=True, env=env, check=check)

    rows = (root / 'docs/repository/history-commit-map.tsv').read_text().splitlines()
    if not rows or rows[0].split() != ['old', 'new']:
        raise ValueError('Invalid history-map header')
    actions = []
    seen = set()
    for row in rows[1:]:
        old, new = row.split()
        if not all(re.fullmatch(r'[0-9a-f]{40}', value) and int(value, 16) for value in (old, new)):
            raise ValueError('Invalid commit ID in history map')
        if old in seen:
            raise ValueError('Duplicate original commit in history map')
        seen.add(old)
        if old == new or git('cat-file', '-e', old + '^{commit}', check=False).returncode == 0:
            continue
        if git('cat-file', '-t', new).stdout.strip() != 'commit':
            raise ValueError('Mapped commit is unavailable')
        ref = 'refs/replace/' + old
        existing = git('rev-parse', '--verify', '--quiet', ref, check=False)
        if existing.returncode == 0:
            if existing.stdout.strip() != new:
                raise ValueError('Existing history alias conflicts; nothing changed')
            continue
        if existing.returncode != 1:
            raise ValueError('Cannot inspect history alias')
        actions.append((ref, new))
    if args.install and actions:
        commands = ['start', *(f'create {ref} {new}' for ref, new in actions), 'prepare', 'commit', '']
        git('update-ref', '--stdin', data='\n'.join(commands))
    print(f'Historical source aliases: {len(actions)} ' + ('installed' if args.install else 'needed (use --install)'))


if __name__ == '__main__':
    main()

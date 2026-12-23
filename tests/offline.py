"""Run acceptance tooling unit tests without starting a service or a browser."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CLIENT = (Path('tests/e2e/client'), Path('tests/performance/client'))


def run(*args):
    result = subprocess.run([sys.executable, '-B', '-m', 'unittest', *args],
                   cwd=ROOT, env=dict(os.environ, PYTHONPATH=str(ROOT)))
    if result.returncode:
        raise SystemExit(result.returncode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-only', action='store_true')
    args = parser.parse_args()
    os.chdir(ROOT)
    client = sorted(p for base in CLIENT for p in base.rglob('test_*.py'))
    if not client:
        raise SystemExit('Missing client unit tests')
    run(*client)
    if not args.client_only:
        # Some standalone replay tools import sibling modules of the same name.
        # Discover each directory in a fresh interpreter to isolate those imports.
        suites = {p.parent for base in ('tests', 'server')
                  for p in Path(base).rglob('test_*.py')
                  if not p.is_relative_to('tests/unit') and p not in client}
        for directory in sorted(suites):
            print(directory, flush=True)
            run('discover', '-s', directory, '-p', 'test_*.py')


if __name__ == '__main__':
    main()

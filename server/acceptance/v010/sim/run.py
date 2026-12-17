"""Offline simulation using an isolated copy. Does not start a game or a database."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SERVER = HERE.parents[2]
ROOT = SERVER.parent
VAR = ROOT / 'var/v010'
BASE = '889a142027bb1c142293758a13a895bdc0dbe8df'
S82 = 'cd534447fb240b9fc9cef70d316c6420e9c12f62'
PARAMS = {'aim_ms', 'menu_ms', 'party_kills', 'party_ms', 'pickup_ms',
          'quest_ms', 'trip_ms', 'use_ms'}


def inputs(temp, archive):
    """Freeze the input files and fingerprint the tree actually compiled."""
    target = temp / 'server'
    if archive:
        paths = ['server/go.mod', 'server/go.sum', 'server/internal']
        if archive == S82:
            paths.append('server/content')
        with (temp / 'base.tar').open('wb') as stream:
            subprocess.run(['git', 'archive', archive, *paths], stdout=stream, cwd=ROOT, check=True)
        subprocess.run(['tar', '-xf', 'base.tar'], cwd=temp, check=True)
    if archive == BASE:
        # The archived session/game.go restored full health for free.
        (target / 'internal/session/v010sim_recovery.go').write_text('''package session
import ("lrmm/internal/store"; "lrmm/internal/combat"; "lrmm/internal/maps")
func recoverHero(ch *store.Change) {
    ch.Hero = at(ch.Hero, maps.Position{Map:"057", Cell:maps.Cell{91,110}, Layer:254})
    ch.Hero.Stats.HP, ch.Hero.Stats.MP = combat.MaxHP(ch.Hero), combat.MaxMP(ch.Hero)
}
''')
        # Keep both halves of the historical comparison on the S8.2 driver.
        for name in ('fight_test', 'route_test', 'test', 'world_test'):
            source = f'server/internal/session/v010sim_{name}.go'
            (temp / source).write_bytes(subprocess.check_output(
                ['git', 'show', f'{S82}:{source}'], cwd=ROOT))
    if not archive:
        for name in ('internal', 'content'):
            shutil.copytree(SERVER / name, target / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ['go.mod', 'go.sum']:
            shutil.copyfile(SERVER / name, target / name)
    # This file is never written to the source combat package or release tree.
    overlay = target / 'internal/combat/v010sim_overlay.go'
    if archive:
        overlay.write_bytes(subprocess.check_output(
            ['git', 'show', f'{S82}:server/acceptance/v010/sim/arena.go.txt'], cwd=ROOT))
    else:
        shutil.copyfile(HERE / 'arena.go.txt', overlay)
        shutil.copyfile(HERE / 'pets.go.txt', target / 'internal/pets/v010sim_profile.go')
    digest = hashlib.sha256()
    for path in sorted(target.rglob('*')):
        if path.is_file():
            digest.update(str(path.relative_to(target)).encode() + b'\0')
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return target, digest.hexdigest()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--v09', action='store_true', help='archived v0.9 with S8.2 driver')
    mode.add_argument('--s82', action='store_true', help='archived S8.2 with original driver')
    mode.add_argument('--expanded', action='store_true', help='play all published chapter quests')
    parser.add_argument('--preset',choices=('standard','casual','test'),default='standard')
    parser.add_argument('--seeds', default='41,81,121')
    parser.add_argument('--classes', default='0,1,2,3')
    parser.add_argument('--params', type=Path, default=HERE / 'params.json')
    parser.add_argument('--out', type=Path, default=VAR / 'sim.jsonl')
    parser.add_argument('--intro', choices=['nearest', 'early', 'farm53', 'farm101'],
                        help='stop after the first stage, skip party and market probes')
    args = parser.parse_args()
    if args.expanded and args.intro:
        parser.error('chapter campaigns require the complete route')
    archive = BASE if args.v09 else S82 if args.s82 else None
    if archive and args.preset != 'standard':
        parser.error('archived drivers use their standard preset')
    if args.out.exists():
        parser.error('choose a new output path')
    for raw, limit in ((args.seeds, 2**64), (args.classes, 4)):
        if not all(v.isascii() and v.isdecimal() for v in raw.split(',')):
            parser.error('expected comma-separated unsigned integers')
        values = list(map(int, raw.split(',')))
        if len(set(values)) != len(values) or any(not 0 <= x < limit for x in values):
            parser.error('invalid or duplicate seed/class')
    params = json.loads(args.params.read_text())
    if params.keys() != PARAMS or any(
            type(x) is not int or not 0 <= x <= 60000 for x in params.values()):
        parser.error('invalid parameters')
    if args.intro:
        params['party_kills'] = 0
    VAR.mkdir(exist_ok=True, parents=True)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=VAR) as temp:
        commit = archive or subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        target, digest = inputs(Path(temp), archive)
        out = Path(temp) / 'rows.jsonl'
        env = dict(os.environ, GOENV='off', GOWORK='off', GOPROXY='off',
                   GOPATH=str(ROOT / 'var/s1/go'), GOCACHE=str(VAR / 'balance-buildcache'),
                   LRMM_SIM_PRESET=args.preset,
                   LRMM_SIM_EXPANDED='yes' if args.expanded else '',
                   LRMM_SIM_INTRO=args.intro or '', LRMM_SIM_OUT=str(out), LRMM_SIM_SEEDS=args.seeds,
                   LRMM_SIM_CLASSES=args.classes, LRMM_SIM_PARAMS=json.dumps(params))
        env.pop('S1_TEST_DSN', None)
        subprocess.run(['go', 'test', '-count=1', '-v', '-timeout=6h',
                        '-tags=v010sim', '-run', '^TestV010Sim', './internal/session'],
                       cwd=target, env=env, check=True)
        with out.open() as src, args.out.open('x') as dst:
            meta = json.loads(next(src))
            meta.update(commit=commit, source_sha256=digest, archived=args.v09,
                        classes=list(map(int, args.classes.split(','))),
                        seeds=list(map(int, args.seeds.split(','))))
            if args.expanded:
                meta['expanded'] = True
                meta['audit'] = params['party_kills'] > 0
            if args.s82:
                meta['snapshot'] = 'S8.2'
            if args.intro:
                meta['intro'] = args.intro
            print(json.dumps(meta, sort_keys=True), file=dst)
            shutil.copyfileobj(src, dst)
        print(args.out)


if __name__ == '__main__':
    run()

"""Two isolated v0.9 upgrades and a third, pristine restore. No existing PG profiles."""
import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from server.acceptance.client11 import lab
from server.acceptance.s8e.run import digest, owned, restricted_env, save
from server.acceptance.v010.audit import audit
from server.acceptance.v010.recovery import upgrade as legacy

ROOT = Path('/Users/jun/.codex/worktrees/client-11/lrmm-web')
LAB = Path('/Users/jun/Documents/lrmm/c11lab')
DUMP_SHA = '38f972e900f4fa1e46fed304438d19de5acb4e223d3594688e9997af52dcfe95'
PINS = {
    'acceptance/v010/recovery/upgrade.py': '34334919085bce45ed5dd03f09f01b29d9da89cd2106ba974a14fc5f269f4cc3',
    'acceptance/v010/recovery/replay.go': '37698499869bc7179cac3269e3ddf919d810b29b5313e7db7a8a1a0b42276b3a',
    'acceptance/v010/audit/audit.py': '63db62352b71f3fdf06de305107d84bc3f997500f3035af063054d9a55c582b4',
    'acceptance/v010/audit/audit.sql': 'b8749e7be1abc37fed6876cbd74041e50ba01180e93cd2dabb08ca14568dc727',
    'content/v010.json': '6d7bc9eb1da5f0e11b798619e192e3b79cd942a4a27df5e19a9c21dcf092030f',
    'content/equipment.json': '2cd35c9b9497311ff5921553fcb28f817a8b50a43a871cade5dd66ea91d41152',
}
TRIALS = ('upgrade-1', 'upgrade-2', 'rollback')
REPLAY = dict(lookups=30, replayed=9, conflicts=9)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source_check():
    if not __debug__ or Path.cwd() != ROOT or ROOT != lab.ROOT or LAB != lab.LAB or legacy.ROOT != ROOT:
        raise SystemExit('Run in the client-11 worktree, with Python assertions enabled')
    for name, sha in PINS.items():
        require(digest(owned(ROOT/'server'/name)) == sha, name)
    catalog = ROOT/'server/content/v010.json'
    require(json.loads(catalog.read_bytes())['id'] == lab.CONTENT, 'catalog ID')
    return audit.render(catalog, ROOT/'server/content/equipment.json')


def install_check(name):
    require(re.fullmatch('[a-z0-9-]+', name) and name in lab.PINS, 'unregistered installation')
    install = owned(owned(LAB, directory=True, private=True)/name, directory=True, private=True)
    manifest = owned(install/'SHA256SUMS')
    require(digest(manifest) == lab.PINS[name], 'package pin')
    paths = set()
    for line in manifest.read_text().splitlines():
        sha, relative = line.split()
        require(re.fullmatch('[a-f0-9]{64}', sha) and relative not in paths and '..' not in relative and
                re.fullmatch(r'lrmm|control|prepare|assets\.txt|(?:web|server/world)/[a-zA-Z0-9_./-]+', relative),
                'unexpected package entry')
        paths.add(relative)
        require(digest(owned(install/relative)) == sha, relative)
    require({'lrmm', 'control', 'prepare', 'assets.txt', 'server/world/057.json'} <= paths and
            digest(owned(install/'lrmm')) == lab.binary_for(lab.PINS[name]), 'candidate binary')
    # trial() clones only lrmm, server and web. No unlisted input in either copied subtree.
    for prefix in ('web', 'server'):
        for root, folders, files in os.walk(owned(install/prefix, directory=True)):
            for folder in folders:
                owned(Path(root)/folder, directory=True)
            for filename in files:
                require(str((Path(root)/filename).relative_to(install)) in paths, 'unlisted asset')
    return install


def replay_build(out):
    env = dict(restricted_env(), GOPATH=str(ROOT/'var/s1/go'), GOCACHE=str(ROOT/'var/s1/buildcache'),
               GOENV='off', GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local')
    subprocess.run(['/opt/homebrew/bin/go', 'build', '-mod=readonly', '-tags', 'v010receipt',
                    '-trimpath', '-buildvcs=false', '-o', out, './acceptance/v010/recovery'],
                   env=env, cwd=ROOT/'server', check=True, timeout=180)
    return digest(owned(out))


def read(folder, key):
    return json.loads(owned(folder/(key+'.json'), private=True).read_bytes(), object_pairs_hook=audit.unique)


def verify(folder):
    original, first_audit = None, None
    clusters = set()
    timings = {}
    for label in TRIALS:
        stage = owned(folder/label, directory=True, private=True)
        meta = read(stage, 'trial')
        cluster = meta['cluster']
        require(cluster.isdecimal() and cluster not in clusters and meta['stopped'] is True, 'cluster reuse/state')
        clusters.add(cluster)
        timings[label] = meta['seconds']
        rollback = label == 'rollback'
        prior = read(stage, 'rollback-prior' if rollback else 'upgrade-prior')
        require(set(prior) == set(legacy.TABLES) and len(prior) == 33, 'table set')
        require(all(re.fullmatch('[0-9]+:[0-9a-f]{64}', h) for h in prior.values()), 'table digest')
        for key, count in [('accounts', 8), ('characters', 6), ('receipts', 30)]:
            require(prior[key].startswith(str(count)+':'), key)
        if original is None:
            original = prior
        require(prior == original, label + ' restore differs')
        if not rollback:
            require(read(stage, 'after') == original, label + ' migration differs')
            require(read(stage, 'replay') == REPLAY, label + ' replay mismatch')
            ledger = audit.read(owned(stage/'audit.json', private=True))
            require(not audit.verify(ledger, []) and ledger['stats']['characters'] == 6
                    and ledger['stats']['operations'] == 9, label + ' ledger')
            if first_audit is None:
                first_audit = ledger
            require(ledger == first_audit, label + ' ledger differs')
    return dict(tables=len(original), checks=len(first_audit['checks']), trials=timings, replay_per_upgrade=REPLAY,
                gp=2850, accounts=8, characters=6, schema=[13, 15], rules=[15, 16],
                old=legacy.FROM, new=lab.CONTENT, dump=DUMP_SHA, distinct_stopped_clusters=len(clusters))


def stopped_cluster(log, mode):
    first = log.read_text().splitlines()[0].split()
    require(len(first) == 2 and first[0] == mode and
            re.fullmatch(r'/private/tmp/lrmm-v010-up\.[a-zA-Z0-9_-]{8}', first[1]), 'scratch path')
    scratch = owned(Path(first[1]), directory=True, private=True)
    data = owned(scratch/'var/s1/e2e/data', directory=True, private=True)
    require(not os.path.lexists(data/'postmaster.pid'), 'scratch PG still running')
    control = subprocess.check_output([legacy.PG/'pg_controldata', '-D', data], text=True, env=legacy.ENV, timeout=10)
    fields = {k.strip(): v.strip() for k, v in (line.split(':', 1) for line in control.splitlines() if ':' in line)}
    require(fields['Database cluster state'] == 'shut down', 'PG shutdown incomplete')
    return fields['Database system identifier']


def execute(folder, install, sql, snapshot):
    # The legacy trial owns its private scratch PG and validates PID/argv before pg_ctl.
    # Redirect the one fixed snapshot in this interpreter only. Never invoke legacy.main.
    previous = legacy.DUMP
    try:
        legacy.DUMP = snapshot
        prior = None
        for label in TRIALS:
            stage = folder/label
            stage.mkdir(mode=0o700)
            rollback = label == 'rollback'
            if not rollback:
                (stage/'check.sql').write_text(sql)
                (stage/'replay').write_bytes((folder/'replay').read_bytes())
                (stage/'replay').chmod(0o700)
            require(digest(owned(snapshot, private=True)) == DUMP_SHA, 'v0.9 snapshot pin')
            require(install_check(install.name) == install, 'installation changed')
            start = time.monotonic()
            log = stage/'run.log'
            print(label, log, flush=True)
            with log.open('x') as stream, redirect_stdout(stream):
                restored = legacy.trial(stage, install, lab.CONTENT, prior, rollback=rollback, replay=not rollback)
            cluster = stopped_cluster(log, 'rollback' if rollback else 'upgrade')
            save(stage/'trial.json', dict(cluster=cluster, stopped=True, seconds=round(time.monotonic()-start, 3)))
            if prior is None:
                prior = restored
            require(prior == restored, 'different fixture')
    finally:
        legacy.DUMP = previous


def main():
    sql = source_check()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=sorted(lab.PINS))
    parser.add_argument('--review', metavar='FOLDER', help='recheck an existing private evidence set, without PG')
    args = parser.parse_args()
    os.umask(0o077)
    pins = dict(package=lab.PINS[args.name], binary=lab.binary_for(lab.PINS[args.name]), installation=str(LAB/args.name))
    if args.review:
        require(re.fullmatch(r'upgrade-[a-zA-Z0-9_-]{8}', args.review), 'evidence directory')
        folder = owned(owned(LAB, directory=True, private=True)/args.review, directory=True, private=True)
        summary = verify(folder) | pins
        require(read(folder, 'report') == summary, 'report mismatch')
    else:
        install = install_check(args.name)
        snapshot = owned(LAB/'v09.dump', private=True)
        require(digest(snapshot) == DUMP_SHA, 'v0.9 snapshot pin')
        folder = Path(tempfile.mkdtemp(prefix='upgrade-', dir=LAB))
        print(folder, flush=True)
        save(folder/'inputs.json', pins | dict(source=PINS, replay_sha256=replay_build(folder/'replay')))
        execute(folder, install, sql, snapshot)
        summary = verify(folder) | pins
        save(folder/'report.json', summary)
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()

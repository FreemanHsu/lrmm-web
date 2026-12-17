"""Only temporary mock files. Never launch PG or read an installation."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from server.acceptance.client11.upgrade import run


def write(path, value):
    path.write_text(json.dumps(value))
    path.chmod(0o600)


class TrialTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir='/private/tmp')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.prior = {k: str({'characters': 6, 'accounts': 8, 'receipts': 30}.get(k, 0)) + ':' + 'a'*64
                      for k in run.legacy.TABLES}
        self.audit = {field: dict.fromkeys(group, 0) for field, group in run.audit.parse()[1].items()}
        self.audit['stats'].update(characters=6, operations=9)
        self.audit.update(format=run.audit.FORMAT, hashes=dict.fromkeys([*run.audit.TABLES, 'rules'], 'b'*64))
        for i, name in enumerate(run.TRIALS):
            folder = self.root/name
            folder.mkdir(0o700)
            write(folder/'trial.json', dict(cluster=str(100+i), stopped=True, seconds=0.01))
            if name == 'rollback':
                write(folder/'rollback-prior.json', self.prior)
            else:
                write(folder/'upgrade-prior.json', self.prior)
                write(folder/'after.json', self.prior)
                write(folder/'replay.json', run.REPLAY)
                write(folder/'audit.json', self.audit)

    def test_complete(self):
        result = run.verify(self.root)
        self.assertEqual((result['tables'], result['checks'], result['distinct_stopped_clusters']), (33, 42, 3))

    def test_prior_or_migration_drift(self):
        for file in ('upgrade-1/after', 'upgrade-2/upgrade-prior', 'rollback/rollback-prior'):
            target = self.root/(file + '.json')
            write(target, self.prior | {'guilds': '0:' + 'e'*64})
            with self.assertRaises(ValueError):
                run.verify(self.root)
            write(target, self.prior)

    def test_replayed_twice(self):
        write(self.root/'upgrade-2/replay.json', run.REPLAY | {'conflicts': 8})
        with self.assertRaises(ValueError):
            run.verify(self.root)

    def test_cluster_state(self):
        for cluster, stopped in [('100', True), ('102', False)]:
            write(self.root/'rollback/trial.json', dict(cluster=cluster, stopped=stopped, seconds=1))
            with self.assertRaises(ValueError):
                run.verify(self.root)

    def test_audit_difference(self):
        self.audit['hashes']['progress'] = 'c'*64
        write(self.root/'upgrade-2/audit.json', self.audit)
        with self.assertRaises(ValueError):
            run.verify(self.root)
        self.audit['checks'][next(iter(self.audit['checks']))] = 1
        for label in run.TRIALS[:2]:
            write(self.root/label/'audit.json', self.audit)
        with self.assertRaises(ValueError):
            run.verify(self.root)

    def test_install_pin_and_unlisted_file(self):
        install = self.root/'fixture'
        install.mkdir(0o700)
        (install/'web').mkdir(0o700)
        lines = []
        for key in ['lrmm', 'control', 'prepare', 'assets.txt', 'server/world/057.json', 'web/index.html']:
            file = install/key
            file.parent.mkdir(parents=True, exist_ok=True)
            write(file, key)
            lines.append(f'{run.digest(file)}  {key}\n')
        manifest = install/'SHA256SUMS'
        manifest.write_text(''.join(lines))
        manifest.chmod(0o600)
        with patch.object(run, 'LAB', self.root), patch.object(run.lab, 'BINARY', run.digest(install/'lrmm')), \
                patch.object(run.lab, 'PINS', {'fixture': run.digest(manifest)}):
            self.assertEqual(run.install_check('fixture'), install)
            with self.assertRaises(ValueError):
                run.install_check('../fixture')
            write(install/'web/extra.js', 'unexpected')
            with self.assertRaises(ValueError):
                run.install_check('fixture')
            write(manifest, 'wrong')
            with self.assertRaisesRegex(ValueError, 'package pin'):
                run.install_check('fixture')

    def test_snapshot_mismatch_stops_before_trial(self):
        snapshot = self.root/'fake.dump'
        write(snapshot, 'bad dump')
        previous = run.legacy.DUMP
        stage = self.root/'run'
        stage.mkdir()
        write(stage/'replay', 'fake')
        with patch.object(run.legacy, 'trial', side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(ValueError, 'snapshot pin'):
                run.execute(stage, self.root, 'no SQL', snapshot)
        self.assertEqual(run.legacy.DUMP, previous)


if __name__ == '__main__':
    unittest.main()

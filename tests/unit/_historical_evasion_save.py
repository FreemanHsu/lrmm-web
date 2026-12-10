"""Dedicated offline test isolation for the already completed first877 trace.

Materialize only verified gateway/browser proof sources, never root var scripts.
Each unittest runs in a fresh interpreter so neither proof imports nor patches
can replace current modules cached by the surrounding default test suite.
"""
import ast
from functools import wraps
import gzip
import hashlib
import importlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

IS_WORKER = False
ORIGINAL_ROOT = None
TEST_MODULE = 'test_refined_evasion_save'
HELPER_MODULE = '_historical_evasion_save'
SAVE_TOOL = 'tools/check_enchant_result_save.py'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(condition, message):
    if not condition:
        raise AssertionError(message)


class HistoricalEvasionRoot:
    def __init__(self, repository):
        self.repository = Path(repository).resolve()
        self.temporary = tempfile.TemporaryDirectory(prefix='lrmm-877-proof-')
        self.root = Path(self.temporary.name).resolve()
        try:
            self._materialize()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.temporary.cleanup()

    def _write(self, name, data):
        relative = Path(name)
        checked(not relative.is_absolute() and '..' not in relative.parts
                and relative.as_posix() == name, 'Noncanonical historical source path')
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def _materialize(self):
        tool = (self.repository / SAVE_TOOL).read_bytes()
        parsed = ast.parse(tool)
        pins = ast.literal_eval(next(n.value for n in parsed.body
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name)
                and t.id == 'EVASION_EVIDENCE_PINS' for t in n.targets)))
        for name, expected in pins.items():
            raw = (self.repository / name).read_bytes()
            checked(len(raw) <= 64 * 1024 * 1024 and digest(raw) == expected,
                    'Pinned historical evidence changed: ' + name)
            self._write(name, raw)
        written = {}
        counts = []
        for phase, count in (('acquisition', 582), ('prepared', 585)):
            folder = self.root / ('docs/evidence/t1201-' + phase + '-actual01')
            report = json.loads(gzip.decompress((folder / 'actual/report.json.gz').read_bytes()))
            sources = report['source_sha256']
            with tarfile.open(folder / 'execution-sources.tar.gz', 'r:gz') as archive:
                members = archive.getmembers()
                checked(len(members) == len(sources) == count
                        and len({m.name for m in members}) == count
                        and {m.name for m in members} == set(sources)
                        and sum(m.size for m in members) <= 128 * 1024 * 1024,
                        'Historical source archive membership/bound differs')
                for member in members:
                    name = member.name
                    checked(member.isfile() and 0 <= member.size <= 64 * 1024 * 1024
                            and not Path(name).is_absolute() and '..' not in Path(name).parts
                            and Path(name).as_posix() == name, 'Unsafe historical member')
                    raw = archive.extractfile(member).read()
                    checked(digest(raw) == sources[name], 'Historical member SHA differs: ' + name)
                    if name.startswith(('gateway/', 'tests/browser/')) and name.endswith('.py'):
                        checked(name not in written or written[name] == sources[name],
                                'Two phases disagree on proof implementation: ' + name)
                        self._write(name, raw)
                        written[name] = sources[name]
            counts.append(count)
        # CROSS imports a finite tools closure absent from the gameplay source
        # tar. T1215 recorded those exact loaded bytes; never substitute drift.
        saved_raw=(self.repository / 'docs/evidence/t1215-selected-save01/t1215-selected-save01.json').read_bytes()
        checked(digest(saved_raw) == '41757cc2d2ca1f42c2ecaad4caf5c412d93d1603219a09c5842c86afbc2ecef0',
                'Historical selected-save source manifest changed')
        saved=json.loads(saved_raw)
        commit='59ff1ed4d9de9cfb2d93c8cd4e26676144e6d2c7'
        checked(saved['source_commit'] == commit, 'Historical tools commit differs')
        packed=subprocess.run(['git','archive',commit,'tools'],cwd=self.repository,
                              check=True,capture_output=True,timeout=20).stdout
        checked(len(packed) <= 32 * 1024 * 1024, 'Historical tools archive too large')
        historical_tools={}
        with tarfile.open(fileobj=io.BytesIO(packed),mode='r:') as archive:
            members=[m for m in archive.getmembers() if m.name.endswith('.py')]
            checked(len(members) <= 512 and len({m.name for m in members}) == len(members),
                    'Historical tools membership differs')
            for member in members:
                name=member.name
                checked(member.isfile() and name.startswith('tools/')
                        and 0 <= member.size <= 4 * 1024 * 1024,
                        'Only bounded regular historical tools Python sources allowed')
                raw=archive.extractfile(member).read()
                historical_tools[name]=digest(raw)
                self._write(name,raw)
        tool_sources={k:v for k,v in saved['source_sha256'].items()
                      if k.startswith('tools/') and k != SAVE_TOOL}
        checked(all(historical_tools.get(k) == v for k,v in tool_sources.items()),
                'Listed T1215 proof tool dependency differs')
        # Current fixed save tool remains under test, separate from proof code.
        self._write(SAVE_TOOL, tool)
        for name in ('tests/unit/_paths.py', 'tests/unit/' + TEST_MODULE + '.py',
                     'tests/unit/' + HELPER_MODULE + '.py',
                     'docs/evidence/t1203-review/selected877-query.sql'):
            self._write(name, (self.repository / name).read_bytes())
        # The real duration comparator has its own immutable static-data pin.
        duration_source=ast.parse((self.root/'tests/browser/test_storage_expansion_recovery.py').read_bytes())
        duration_pins=ast.literal_eval(next(n.value for n in duration_source.body
            if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)
                and t.id == 'DURATION_PINS' for t in n.targets)))
        timer_name='docs/evidence/t489-timed-profile-source.json'
        timer_raw=(self.repository/timer_name).read_bytes()
        checked(digest(timer_raw) == duration_pins[timer_name], 'Pinned timer profile differs')
        self._write(timer_name,timer_raw)
        dep = json.loads((self.root / 'docs/evidence/t1199-deployment/t1199-deployment01.json').read_bytes())
        name = 'gateway/cipher-table.json'
        raw = (self.repository / name).read_bytes()
        checked(digest(raw) == dep['source_sha256'][name], 'Historical cipher table differs')
        self._write(name, raw)
        (self.root / 'var').mkdir()
        self.manifest = {'archive_members_verified': counts, 'proof_source_sha256': written,
                         'current_save_tool_sha256': digest(tool),
                         'historical_tools_commit': commit,
                         'historical_git_tools_sha256': historical_tools,
                         't1215_listed_tool_dependencies': tool_sources,
                         'duration_profile': {timer_name: digest(timer_raw)}}
        self._write('var/historical-test-root.json', json.dumps(self.manifest).encode())

    def run(self, method):
        command = [sys.executable, '-I', '-B',
                   str(self.root / 'tests/unit' / (HELPER_MODULE + '.py')),
                   str(self.root), str(self.repository), method]
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=60)


def archived_test(function):
    """Preserve individual unittest names/results, execute real bodies only in worker."""
    @wraps(function)
    def run(self):
        if IS_WORKER:
            return function(self)
        result = self.historical.run(function.__name__)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Ran 1 test', result.stderr)
    return run


def _worker():
    global IS_WORKER, ORIGINAL_ROOT
    root, original, method = map(str, sys.argv[1:])
    root = Path(root).resolve()
    ORIGINAL_ROOT = Path(original).resolve()
    checked(Path(__file__).resolve() == root / 'tests/unit' / (HELPER_MODULE + '.py'),
            'Worker must run from its isolated root')
    checked(method.startswith('test_') and method.isidentifier(), 'Fixed unittest method required')
    IS_WORKER = True
    sys.modules[HELPER_MODULE] = sys.modules[__name__]
    sys.path[:0] = [str(root / 'tests/unit'), str(root / 'tools'),
                   str(root / 'gateway'), str(root / 'tests/browser')]

    def offline_only(event, args):
        if event in ('socket.connect', 'socket.connect_ex', 'socket.bind',
                     'subprocess.Popen', 'os.system', 'os.posix_spawn'):
            raise AssertionError('External operation forbidden in historical proof worker')
    sys.addaudithook(offline_only)
    module = importlib.import_module(TEST_MODULE)
    checked(module.m.ROOT.resolve() == root, 'Save tool escaped historical test root')
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestSuite([module.RefinedEvasionSave(method)]))
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    _worker()

"""One fresh three-person run on one verified local S8-E recovery installation."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
DATABASE = 'lrmm_s1_candidate'
BASE = 'http://[::1]:18874'
PROFILE = Path('var/s1/candidate')
RECOVERY = re.compile(r'/private/tmp/lrmm-recovery-[a-zA-Z0-9_-]{6,24}')
ARCHIVE = re.compile(r'b-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}')
BASELINE = """
SELECT json_build_object(
    'accounts',(SELECT count(*) FROM accounts),
    'characters',(SELECT count(*) FROM characters),
    'gold',(SELECT coalesce(sum(gold),0) FROM progress),
    'bank',(SELECT coalesce(sum((state->>'bank')::bigint),0) FROM character_assets),
    'schema',(SELECT max(version) FROM migrations),
    'rules_version',version,'rules_digest',digest,'manifest',data::json->>'manifest',
    'active',(SELECT count(*) FROM login_leases WHERE expires_at>now()))
FROM rule_revisions ORDER BY version DESC LIMIT 1
"""


def owned(path, *, directory=False, private=False):
    assert path.resolve(strict=True) == path
    st = path.lstat()
    assert st.st_uid == os.getuid() and not st.st_mode & 0o022
    assert stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    if private:
        assert stat.S_IMODE(st.st_mode) == (0o700 if directory else 0o600)
    return path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())


def restricted_env():
    allowed = {'HOME', 'LANG', 'USER', 'LOGNAME', 'TMPDIR'}
    return {k: v for k, v in os.environ.items() if k in allowed} | {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin'}


class Recovery:
    def __init__(self, path, evidence):
        assert RECOVERY.fullmatch(path), 'expected an isolated /private/tmp/lrmm-recovery-<nonce> installation'
        self.root = owned(Path(path), directory=True, private=True)
        self.folder = evidence
        self.profile = owned(self.root / PROFILE, directory=True, private=True)
        self.data = owned(self.profile / 'data', directory=True, private=True)
        self.SOCKET = owned(self.profile / 'socket', directory=True, private=True)
        self.control = owned(self.root / 'control')
        self.app = owned(self.root / 'lrmm')
        self.signatures = {path:digest(path) for path in (self.app, self.control)}
        self.meta = json.loads(owned(self.profile / 'restored.json', private=True).read_bytes())
        assert self.meta['database'] == DATABASE and ARCHIVE.fullmatch(self.meta['name'])
        claim = self.profile/'acceptance.claim'
        if claim.exists() or claim.is_symlink():
            raise SystemExit('Recovery tree already claimed. Keep its evidence and use a fresh restored copy.')
        for key in ('software_sha256', 'sha256', 'rules_digest', 'manifest'):
            assert re.fullmatch('[a-f0-9]{64}', self.meta[key])
        assert 0 < self.meta['at'] <= self.meta['completed_at']
        marker = owned(self.profile / 'cluster.id').read_text().strip().split()
        assert len(marker) == 2 and marker[0] == path and re.fullmatch('[0-9]+', marker[1])
        self.system_id = marker[1]
        pgbin = Path(owned(self.profile / 'pgbin').read_text().strip())
        assert pgbin.is_absolute() and pgbin.name == 'bin'
        self.bin = pgbin.resolve(strict=True)
        self.psql = self.bin / 'psql'
        self.names = [secrets.token_hex(16) for _ in 'ABC']
        assert len(set(self.names)) == 3
        self.restarted = False

    def call(self, *args):
        assert digest(owned(self.control)) == self.signatures[self.control]
        assert digest(owned(self.app)) == self.signatures[self.app]
        subprocess.run([str(self.control), *args], cwd=self.root, env=restricted_env(),
                       check=True, timeout=180, capture_output=True)

    def health(self):
        self.call('status')
        game = int(owned(self.profile/'server.pid').read_text())
        lines = owned(self.data/'postmaster.pid').read_text().splitlines()
        pg = int(lines[0])
        assert lines[1] == str(self.data) and lines[3:5] == ['55437', str(self.SOCKET)]
        assert game > 1 and pg > 1 and game != pg
        for pid, expected in [(game, f'{self.app} serve candidate'), (pg, f'{self.bin}/postgres -D {self.data}')]:
            command = subprocess.check_output(['/bin/ps', '-ww', '-p', str(pid), '-o', 'command='],
                                               env=restricted_env(), timeout=5, text=True).strip()
            assert command == expected
        return [game, pg]

    def query(self, statement):
        socket = self.SOCKET/'.s.PGSQL.55437'
        st = socket.lstat()
        assert stat.S_ISSOCK(st.st_mode) and st.st_uid == os.getuid()
        # The identity guard and query run in the very same read-only session.
        guard = f"""
        BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
        SELECT 1 / ((current_database()='{DATABASE}' AND current_user='lrmm_s1'
            AND inet_client_addr() IS NULL AND current_setting('data_directory')='{self.data}'
            AND current_setting('listen_addresses')='' AND current_setting('port')='55437'
            AND current_setting('unix_socket_directories')='{self.SOCKET}'
            AND current_setting('server_version_num')::int/10000=17
            AND system_identifier::text='{self.system_id}')::int)
        FROM pg_control_system();
        """
        args = [str(self.psql), '-XqAtw', '-v', 'ON_ERROR_STOP=1', '-h', str(self.SOCKET),
                '-U', 'lrmm_s1', '-p', '55437', '-d', DATABASE, '-f', '-']
        env = dict(restricted_env(), PGCONNECT_TIMEOUT='5', PGCLIENTENCODING='UTF8', PGPASSFILE='/var/empty/lrmm-no-password',
                   PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=45000')
        output = subprocess.run(args, input=guard + statement + ';\nCOMMIT;\n', cwd=self.root,
                                env=env, timeout=60, check=True, capture_output=True, encoding='utf-8')
        first, *rows = output.stdout.strip().split('\n')
        assert first == '1'
        return [json.loads(line) for line in rows]

    def prepare(self):
        from server.acceptance.s8e.review import standard
        standard(self.meta)
        self.initial = self.health()
        counts, = self.query(BASELINE)
        assert counts.pop('active') == 0, 'log out all verification accounts before starting'
        for name, value in counts.items():
            assert self.meta[name] == value, 'recovery metadata mismatch in ' + name
        self.baseline = counts
        self.claim = self.profile / 'acceptance.claim'
        save(self.claim, dict(evidence=self.folder.name, initial=self.initial, at_ms=time.time_ns()//1_000_000,
                              snapshot=self.meta['sha256'], binary=self.signatures[self.app]))
        for key, name in zip('ABC', self.names):
            password = secrets.token_urlsafe(24)
            subprocess.run([str(self.app), 'account', 'candidate'], input=name+'\n'+password+'\n',
                           env=restricted_env(), cwd=self.root, check=True, capture_output=True, text=True, timeout=30)
            os.environ['S1_USER_'+key] = name
            os.environ['S1_PASS_'+key] = password
        counts, = self.query(BASELINE)
        assert counts == dict(self.baseline, accounts=self.baseline['accounts']+3, active=0)
        assert self.health() == self.initial

    def leases(self):
        names = ','.join("'" + name + "'" for name in self.names)
        rows = self.query(f"""
            SELECT json_build_object('id',c.id::text,'epoch',l.epoch,
                'active',coalesce(l.expires_at>now(),false),'released',l.expires_at IS NULL)
            FROM login_leases l JOIN characters c USING(account)
            WHERE l.account IN ({names}) AND NOT l.disabled ORDER BY c.id
        """)
        assert len(rows) == 3 and len({r['id'] for r in rows}) == 3
        return rows

    def own(self, ids):
        assert len(ids) == 3 and {r['id'] for r in self.leases()} == set(ids)

    def accounts(self, ids):
        from server.acceptance import audit
        self.own(ids)
        rows = self.query(audit.accounts_sql(ids, recovered=True))
        assert len(rows) == 3 and {r['id'] for r in rows} == set(ids)
        return {r['id']: r for r in rows}

    def settlements(self, ids):
        from server.acceptance.s7c import browser as rewards
        self.own(ids)
        return self.query(rewards.settlements_sql(ids, recovered=True))

    def reconcile(self, summaries, path):
        from server.acceptance import audit
        assert path.parent == self.folder and not path.exists() and not path.is_symlink()
        return audit.reconcile(summaries, path, read_accounts=self.accounts)

    @staticmethod
    def check(rows):
        from server.acceptance import audit
        audit.check(rows)

    def restart(self):
        from server.acceptance.s8e.timing import replay
        assert not self.restarted and self.health() == self.initial
        assert json.loads(owned(self.claim, private=True).read_bytes())['evidence'] == self.folder.name
        with (self.folder/'events.jsonl').open() as stream:
            events = [json.loads(line) for line in stream]
        assert events[0]['event'] == 'fresh trio' and events[-1]['event'] == 'net time complete'
        ids = events[0]['ids']
        assert replay(self.folder, ids) == events[-1]['checked']
        assert set(json.loads((self.folder/'ledger-before.json').read_bytes())) == set(ids)
        self.own(ids)
        before = self.leases()
        assert all(row['active'] and row['epoch'] == 1 for row in before)
        stats, = self.query(BASELINE)
        assert all(stats[k]==self.baseline[k] for k in ('rules_version','rules_digest','schema','manifest'))
        assert stats['active'] == 3 and stats['accounts'] == self.baseline['accounts'] + 3
        assert stats['characters'] == self.baseline['characters'] + 3
        self.restarted = True
        started = time.time_ns() // 1_000_000
        self.call('stop')
        for file in [self.profile/'server.pid', self.data/'postmaster.pid', self.SOCKET/'.s.PGSQL.55437']:
            assert not file.exists() and not file.is_symlink()
        self.call('start')
        current = self.health()
        assert all(x != y for x, y in zip(self.initial, current))
        assert self.leases() == [dict(row, active=False, released=True) for row in before]
        assert self.query(BASELINE) == [dict(stats, active=0)]
        save(self.folder/'restart.json', dict(before=self.initial, after=current, started_ms=started,
             ready_ms=time.time_ns()//1_000_000, released=3, snapshot=self.meta['sha256'],
             software=self.signatures[self.app], aggregate=stats))
        return self.initial, current

    def finish(self):
        assert self.restarted and self.health() == json.loads((self.folder/'restart.json').read_bytes())['after']
        verified = json.loads((self.folder/'verified.json').read_bytes())
        assert verified['accounts'] == 3
        assert all(row['released'] and row['epoch'] == 2 for row in self.leases())
        save(self.folder/'complete.json', dict(verified=verified, relogins=3, logged_out=3,
             recovery=self.folder.name, at_ms=time.time_ns()//1_000_000))


def main():
    if not __debug__ or len(sys.argv) != 2 or ROOT != Path('/Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web'):
        raise SystemExit('Use python3 -B server/acceptance/s8e/run.py /private/tmp/lrmm-recovery-<nonce>')
    assert Path(__file__).resolve() == ROOT/'server/acceptance/s8e/run.py'
    os.umask(0o077)
    for key in list(os.environ):
        if key.startswith(('PG', 'S1_USER_', 'S1_PASS_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[key]
    evidence = ROOT/'var/s8'
    evidence.mkdir(mode=0o700, exist_ok=True)
    owned(evidence, directory=True)
    folder = evidence/('new-' + secrets.token_hex(12))
    assert not folder.exists() and not folder.is_symlink()
    recovery = Recovery(sys.argv[1], folder)
    assert recovery.meta['software_sha256'] == recovery.signatures[recovery.app]
    sys.path.insert(0, str(ROOT))
    from server.acceptance import audit
    from server.acceptance.s8e import browser
    from server.acceptance.s7c import browser as rewards
    ui = browser.ui
    assert ui is rewards.ui is browser.social.ui is browser.world.ui
    assert callable(audit.accounts_sql) and callable(rewards.settlements_sql)
    ui.BASE, ui.URL = BASE, BASE + '/?mode=remake'
    browser.routes.check()  # Fail before reserving a fresh tree if the content has drifted.
    print('S8-E evidence:', folder, flush=True)
    try:
        recovery.prepare()
        browser.main(folder=folder, audit=recovery, restart=recovery.restart)
        recovery.finish()
    finally:
        for key in 'ABC':
            os.environ.pop('S1_USER_'+key, None)
            os.environ.pop('S1_PASS_'+key, None)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # A failed fill() may include password text in a Playwright call log.
        tb = exc.__traceback__
        locations = []
        while tb:
            source = Path(tb.tb_frame.f_code.co_filename)
            if source.is_relative_to(ROOT):
                locations.append(f'{source.name}:{tb.tb_lineno}')
            tb = tb.tb_next
        raise SystemExit(f'S8-E failed ({type(exc).__name__}) at {", ".join(locations)}') from None

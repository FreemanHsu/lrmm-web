"""Root lease wrapper for the existing zero-business observer; no new game flow."""
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys
import urllib.request

ROOT = Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import observe_owned_session as d
import test_quest2_return_submit_live as recovery

ENVELOPE = 'var/t1060_root_runner_before_t1068.py'
spec = importlib.util.spec_from_file_location('t1082_existing_slot2_envelope', ROOT/ENVELOPE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = 'var/t1082-loading01'
DEPLOYMENT = ROOT/'var/t1082-deployment01.json'
RUNTIME = ROOT/'var/t1082-runtime01.json'
LEASE = ROOT/'var/t1082-lease01-active.json'
d.EXTRA = m.sources()[0] + (ENVELOPE, 'var/t1082_observe_slot2.py')

def read(p):
    return json.loads(Path(p).read_text())

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def put(p, value):
    assert not Path(p).exists()
    Path(p).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')

def local(r, *, expected_purpose='T1082 load pet18 self-target backend, own loopback only'):
    assert type(expected_purpose) is str and expected_purpose and r['purpose'] == expected_purpose
    for p, h in r['source_sha256'].items():
        assert sha(ROOT/p) == h
    assert sha(ROOT/'assets-manifest.json') == r['manifest_sha256']
    for p, item in r['assets'].items():
        assert sha(ROOT/'web'/p) == item['sha256'] and (ROOT/'web'/p).stat().st_size == item['bytes']
    for p, h in r['http_sha256'].items():
        assert hashlib.sha256(urllib.request.urlopen(d.ORIGIN+'/'+p, timeout=10).read()).hexdigest() == h
    for key in ('gateway', 'ssh'):
        pid = str(r[key+'_pid'])
        assert subprocess.check_output(['ps', '-p', pid, '-o', 'lstart='], text=True).strip() == r[key+'_lstart']
        assert '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof', '-a', '-p', pid, '-d', 'cwd', '-Fn'], text=True)
    listeners = subprocess.check_output(['lsof', '-nP', '-a', '-p', str(r['gateway_pid']), '-iTCP', '-sTCP:LISTEN'], text=True)
    assert len(listeners.splitlines()) == 2 and '127.0.0.1:18800 (LISTEN)' in listeners
    assert subprocess.run(['lsof', '-nP', '-a', '-p', str(r['gateway_pid']), '-iTCP:18800', '-sTCP:ESTABLISHED'], capture_output=True).returncode == 1
    s = json.load(urllib.request.urlopen(d.ORIGIN+'/api/state', timeout=10))
    assert s['mode'] == 'standalone' and s['phase'] == 'offline' and s['world'] is None and s['pending'] is None
    assert not s['ready'] and not s['connected'] and not s['latest'] and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs']
    return s

def main():
    assert sys.argv[1:] in (['--prepare'], ['--execute'])
    if sys.argv[1:] == ['--prepare']:
        r = read(DEPLOYMENT)
        s = local(r)
        now = dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s, attested_at_utc=now.isoformat(), driver_source_sha256=d.source_hashes(d.EXTRA), observer_sha256=sha(__file__), deployment_sha256=sha(DEPLOYMENT))
        put(RUNTIME, r)
        put(LEASE, dict(owner='root', status='active', character='1707120702', slot=2,
            purpose='T1082 slot2 fresh baseline only', max_logins=1, max_resync=0, max_business=0,
            script_sha256=sha(ROOT/ENVELOPE), observer_sha256=sha(__file__), runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(), expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'], before_last_close=s['transport']['last_close'], gateway_pid=r['gateway_pid'],
            expected_end='One ordinary selected entry and exact own logout; no move/NPC/item/skill/summon/recall/revival'))
        print(json.dumps(dict(status='attested', offline_epoch=s['epoch'], game_POSTs=0)))
        return 0
    assert not (ROOT/OUT).exists()
    r, lease = read(RUNTIME), read(LEASE)
    now = dt.datetime.now(dt.timezone.utc)
    assert lease['owner'] == 'root' and lease['status'] == 'active' and lease['slot'] == 2 and lease['character'] == m.CHARACTER and lease['purpose'] == 'T1082 slot2 fresh baseline only'
    assert lease['gateway_pid'] == r['gateway_pid'] and lease['script_sha256'] == sha(ROOT/ENVELOPE)
    assert lease['max_business'] == lease['max_resync'] == 0 and lease['max_logins'] == 1
    assert lease['observer_sha256'] == r['observer_sha256'] == sha(__file__) and lease['runtime_sha256'] == sha(RUNTIME)
    assert r['deployment_sha256'] == sha(DEPLOYMENT)
    assert now < dt.datetime.fromisoformat(lease['expires_at_utc']) and 0 <= (now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds() < 120
    assert d.source_hashes(d.EXTRA) == r['driver_source_sha256']
    s = local(r)
    assert all(s[k] == r['offline_state'][k] for k in ('mode', 'phase', 'epoch', 'retry', 'world', 'pending', 'transport'))
    assert lease['before_offline_epoch'] == s['epoch'] and lease['before_last_close'] == s['transport']['last_close']
    args = SimpleNamespace(lease=LEASE, lease_sha256=sha(LEASE), runtime_sha256=sha(RUNTIME))
    auth = m.load('t1082_auth', m.AUTH, m.AUTH_SHA)
    filt = m.load('t1082_filter', m.FILTER, m.FILTER_SHA)
    Base = m.make_session(d.OwnedSession, auth, filt, recovery, args, r, lease)
    class LoadingOnly(Base):
        def prewrite(self, path, body, state, *, dispatch=False):
            m.require(path in ('/api/login', '/api/characters/select', '/api/characters/cancel', '/api/logout'), 'Zero-business observation only')
            m.require(sha(__file__) == lease['observer_sha256'], 'Observer changed')
            return super().prewrite(path, body, state, dispatch=dispatch)
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.report.update(root_scope='T1082 one slot2 fresh loading only; zero gameplay writes', observer_sha256=sha(__file__))
    d.OwnedSession = LoadingOnly
    sys.argv = [d.__file__, '--execute', '--slot', '2', '--gateway-pid', str(r['gateway_pid']), '--output', OUT]
    return d.main()

if __name__ == '__main__':
    raise SystemExit(main())

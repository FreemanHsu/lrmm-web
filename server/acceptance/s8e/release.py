"""Dedicated e2e only. Exercise rollback with zero player writes, then with writes."""
from pathlib import Path
import json
import os
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance.s8a import browser as ops


def snapshot():
    # Only compare non-sensitive aggregates for the quiescent browser fixture.
    sql = """
    SELECT json_build_object('version',version,'digest',digest,
      'characters',(SELECT count(*) FROM characters),
      'receipts',(SELECT count(*) FROM receipts),
      'gp',(SELECT count(*) FROM gp_ledger),
      'wallet',(SELECT coalesce(sum(gold),0) FROM progress),
      'assets',(SELECT coalesce(sum((state->>'version')::bigint),0) FROM character_assets),
      'online',(SELECT count(*) FROM login_leases WHERE expires_at>now()))
    FROM rule_revisions
    WHERE current_database()='lrmm_s1_e2e' AND current_setting('listen_addresses')=''
      AND current_setting('data_directory')=$$%s$$
    ORDER BY version DESC LIMIT 1
    """ % (ROOT/'var/s1/e2e/data')
    pg = ROOT/'var/s1/e2e/socket'
    env = {k:v for k,v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    args = ['/opt/homebrew/opt/postgresql@17/bin/psql','-wXAt','-v','ON_ERROR_STOP=1',
            '-h',str(pg),'-U','lrmm_s1','-p','55437','-d','lrmm_s1_e2e','-c',sql]
    result = json.loads(subprocess.check_output(args,env=env,timeout=10))
    assert result['online'] == 0
    return result


def run():
    ops.guard()
    passwords = {key:os.environ.pop('LRMM_'+key.upper()) for key in ops.ROLES}
    before = snapshot()
    with ops.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ops.ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            admin, _ = ops.login(chrome, 'maintainer', passwords['maintainer'])
            initial = ops.read(admin)['current']
            version = initial['version']
            assert version == before['version'] and initial['values']['market_percent'] == 100
            changed = dict(initial['values'],market_percent=150)
            ops.edit(admin,changed)
            try:
                assert ops.confirm(admin)['current']==dict(version=version+1,values=changed)
                during = snapshot()
                assert during['digest'] != before['digest']
                assert during == dict(before,version=version+1,digest=during['digest'])
            finally:
                current = ops.read(admin)['current']
                if current == dict(version=version+1,values=changed):
                    ops.preview(admin,'rollback',f'[data-version="{version}"]')
                    assert ops.confirm(admin)['current']==dict(version=version+2,values=initial['values'])
            assert snapshot()==dict(before,version=version+2)
            ops.click(admin,'#logout','logout')
            admin.context.close()
            print('pre-write rollback OK',version,version+1,version+2,flush=True)
            ops.run(chrome,passwords)
        finally:
            chrome.close()
    after = snapshot()
    assert after['digest']==before['digest'] and after['version']==version+4
    assert after['wallet']==before['wallet']+950 and after['gp']==before['gp']+3
    assert after['characters']==before['characters']+2 and after['assets']==before['assets']+3
    assert after['receipts']>before['receipts']
    print('post-write rollback OK',version+2,version+3,version+4,'wallet +950 GP, 2 potions, 3 entries retained')


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            if f.filename.startswith(str(ROOT)): print(Path(f.filename).name, f.lineno)
        raise SystemExit(type(exc).__name__) from None

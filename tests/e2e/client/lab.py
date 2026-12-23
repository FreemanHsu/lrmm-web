"""Client 11 only. Verify an isolated deployment before browser or ledger access."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

from tests.recovery.restore.run import BASELINE, Recovery, digest, owned, restricted_env, save

ROOT = Path(__file__).resolve().parents[3]
LAB = Path('/Users/jun/Documents/lrmm/c11lab')
BASE = 'http://[::1]:18974'
OPS = 'http://127.0.0.1:18975/ops/'
BINARY = '4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d'
CONTENT = 'dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
PINS = {'base': '096db8e984ab1d12324fa5b1dc465c20b1f1b3810705b9477d9103800f1b03ad'}
PINS['base2'] = PINS['base']  # fresh reference after local Chrome updated
PINS['rc1'] = '777b28dc80e7222fb26238357404819096b591e4e1324eacc5e79a42ac5f17dc'
PINS['rc2'] = '072d7505370d878aa8245ced613871d902f5e7763882ca3beba36f83cb413755'

PINS['rc3'] = '0e00fa1bb053697217a19989ed92b91014592e67f1fd46394653a0f53b9e753e'
ENTRY_BINARY = '384a7be1651bb5f1701de79a0745f1c4874b301e66ae17321a12921cc0ff3693'
PINS['rc4'] = '8344209e4df0b880303d7dbf0f980bde1ea43813b5190a1952d0ebc527c82303'
PINS['rc5'] = 'ca69dc360cd451a2d1b79bc9aa1794b48cc6252770705d4bde56cde54c860aa1'
CATALOG_BINARY = 'ffc5d6abff7d4b3b3f08439cfdc920435c58096c3625a377889f0750adfff07a'
PINS['restore1'] = PINS['withdraw1'] = PINS['winpc1'] = PINS['rc5']
PINS['rc5load'] = PINS['rc5high'] = PINS['rc5perf'] = PINS['rc5']
PINS['rc6'] = '890f5f0398bdbfc2f92f50f3943cb0a0aea3af143aa2ad8c38a8345d115145d9'
PINS['restore2'] = PINS['withdraw2'] = PINS['winpc2'] = PINS['rc6']
PINS['rc6load'] = PINS['rc6high'] = PINS['rc6perf'] = PINS['rc6']
PINS['rc6view'] = PINS['rc6']  # clean desktop replay after Chrome update

PINS['rc7'] = '06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d'
PINS['restore3'] = PINS['withdraw3'] = PINS['winpc3'] = PINS['winpc4'] = PINS['rc7']
PINS['rc7load'] = PINS['rc7high'] = PINS['rc7perf'] = PINS['rc7view'] = PINS['rc7']


def binary_for(package):
    assert package in PINS.values()
    if package in {PINS['rc5'], PINS['rc6'], PINS['rc7']}:
        return CATALOG_BINARY
    if package == PINS['rc4']:
        return ENTRY_BINARY
    assert package in {PINS[key] for key in ('base','rc1','rc2','rc3')}
    return BINARY


class Installation:
    query = Recovery.query
    health = Recovery.health
    call = Recovery.call

    def __init__(self, name):
        if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/client-11/lrmm-web') or ROOT != Path.cwd():
            raise SystemExit('Expected the isolated client-11 worktree with assertions')
        os.umask(0o077)
        assert name in PINS and re.fullmatch('[a-z0-9-]+', name)
        self.root = owned(owned(LAB, directory=True, private=True)/name, directory=True, private=True)
        self.profile = owned(self.root/'var/s1/candidate', directory=True, private=True)
        assert not os.path.lexists(self.profile/'network.json')
        manifest = owned(self.root/'SHA256SUMS')
        assert digest(manifest) == PINS[name]
        self.app, self.control = owned(self.root/'lrmm'), owned(self.root/'control')
        self.signatures = {p: digest(p) for p in (self.app, self.control)}
        assert self.signatures[self.app] == binary_for(PINS[name])
        subprocess.run(['shasum','-a','256','-c','SHA256SUMS'], cwd=self.root, check=True,
                       env=restricted_env(), stdout=subprocess.DEVNULL)
        self.data = owned(self.profile/'data', directory=True, private=True)
        self.SOCKET = owned(self.profile/'socket', directory=True, private=True)
        path, self.system_id = owned(self.profile/'cluster.id').read_text().split()
        assert path == str(self.root) and self.system_id.isdecimal()
        self.bin = Path('/opt/homebrew/opt/postgresql@17/bin').resolve(strict=True)
        self.psql = self.bin/'psql'
        self.pids = self.health()
        self.baseline, = self.query(BASELINE)
        assert self.baseline['schema'] == 15 and self.baseline['manifest'] == CONTENT
        self.proof = dict(package=PINS[name], binary=self.signatures[self.app], installation=str(self.root),
                          catalog=CONTENT, origin=BASE, schema=15)

    def check(self):
        assert self.health() == self.pids
        last, = self.query(BASELINE)
        for field in ('schema','manifest','rules_version','rules_digest'):
            assert last[field] == self.baseline[field]
        return last

    def credentials(self, group):
        assert re.fullmatch('[a-z0-9-]+', group)
        return LAB/(self.root.name+'-'+group+'.json')

    def provision(self, group, count):
        from playwright.sync_api import sync_playwright
        assert 1 <= count <= 8
        dest = self.credentials(group)
        assert not os.path.lexists(dest)
        role, = [r for r in json.loads(owned(self.profile/'initial-access.json', private=True).read_bytes())
                 if r['role'] == r['name'] == 'operator']
        players = {key: ['c11_'+secrets.token_hex(8), secrets.token_urlsafe(21)]
                   for key in 'ABCDEFGH'[:count]}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
            ctx = browser.new_context(service_workers='block')
            ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(OPS) else r.abort())
            page = ctx.new_page()
            page.set_default_timeout(12000)
            page.goto(OPS)

            def click(selector, action):
                with page.expect_response(OPS+action) as event:
                    page.locator(selector).click()
                assert event.value.status == 200
                return event.value.json()

            page.locator('#login [name=name]').fill(role['name'])
            page.locator('#login [name=password]').fill(role['password'])
            assert click('#login button','login')['role'] == 'operator'
            pending = dest.with_suffix('.pending')
            save(pending, players)
            for account, password in players.values():
                page.locator('#account').fill(account)
                page.locator('#password').fill(password)
                result = click('[data-action=create]', 'preview')
                assert '创建玩家账号' in result['summary'] and result['token']
                assert not page.locator('#password').input_value()
                with page.expect_response(OPS+'read') as read:
                    assert click('#confirm','confirm')['ok']
                audit = read.value.json()['data']['audit'][0]
                assert audit['account'] == account and audit['action'] == 'create'
            page.locator('#logout').click()
            page.locator('#login:visible').wait_for()
            browser.close()
        assert self.check()['accounts'] == self.baseline['accounts']+count
        assert not os.path.lexists(dest)
        pending.rename(dest)
        print('Created and audited', count, 'ordinary players in', group)

    def players(self, group):
        return json.loads(owned(self.credentials(group), private=True).read_bytes())


if __name__ == '__main__':
    instance = Installation(sys.argv[1])
    print(instance.baseline, flush=True)
    if len(sys.argv) > 2:
        instance.provision(sys.argv[2], int(sys.argv[3]))

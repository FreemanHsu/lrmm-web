"""Trace quest 139 in two existing rc7 backups. Read COPY data only, never connect."""
from hashlib import sha256
import json
import subprocess

from . import petledger as ledger
from .lab import LAB, ROOT, PINS, digest, owned, restricted_env

TABLES = ('reward_grants', 'receipts', 'pet_ledger', 'character_assets')


def select(dump, actors):
    raw = subprocess.check_output([
        '/opt/homebrew/opt/postgresql@17/bin/pg_restore', '--data-only',
        *['--table='+name for name in TABLES], '-f', '-', dump],
        env=restricted_env(), timeout=90).decode()
    tables = {actor: {name: [] for name in TABLES} for actor in actors}
    for name in TABLES:
        _, block = raw.split('COPY public.'+name+' (')
        header, data = block.split(') FROM stdin;\n', 1)
        body, stop, _ = data.partition('\n\\.\n')
        assert stop
        keys = header.split(', ')
        for line in body.splitlines():
            row = dict(zip(keys, line.split('\t'), strict=True))
            if row['character_id'] in tables:
                tables[row['character_id']][name].append(row)
    return tables


def trace(tables, version, saved, place, request_hash=None):
    grant, = [r for r in tables['reward_grants'] if r['reward'] == 'quest:139']
    assert int(grant['version']) == version
    receipt, = [r for r in tables['receipts'] if r['kind'] == 'game' and int(r['version']) == version]
    key = sha256(receipt['request_id'].encode()).hexdigest()
    if request_hash is not None:
        assert key == request_hash
    rows = tables['pet_ledger']
    first, = [r for r in rows if int(r['version']) == version and r['prior'] == r'\N']
    uid = first['pet_id']
    pet = json.loads(first['current_state'])
    assert (pet['id'], pet['kind'], pet['level'], pet['hp'], pet['place']) == (uid, 101, 18, 0, 'pocket')
    assert pet['bound'] is True
    chain = sorted((r for r in rows if r['pet_id'] == uid), key=lambda r: int(r['version']))
    assert chain[0] == first
    last = version
    for change in chain[1:]:
        assert last < int(change['version']) <= saved
        assert json.loads(change['prior']) == pet
        pet = json.loads(change['current_state'])
        last = int(change['version'])
    asset, = tables['character_assets']
    state = json.loads(asset['state'])
    assert state['version'] == saved and state['grants']['quest:139']
    current, = [p for p in state['pets'] if p['id'] == uid]
    assert current == pet and current['place'] == place and current['bound'] is True
    return key, uid, chain, current


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    natural = ROOT/'var/client11/progression-r2e_t63d'
    early = ROOT/'var/client11/bands-early-3jzud9_0'
    assert digest(owned(natural/'seal.json', private=True)) == '37672ce1d53988cc83b897dc67771cae877e28344f334284b346e25a31b0bb69'
    assert digest(owned(early/'report.json', private=True)) == 'e09558e3916e110c7cf971c9afa4cb76d8c982e7632f02ec5e79cbebda9f4207'
    result = ledger.checks.verify(natural)
    report = ledger.checks.read(early, 'report')
    run = ledger.checks.read(natural, 'run')
    for field in ('system_id', 'rules_digest', 'package', 'installation'):
        assert report[field] == run[field]
    assert report['package'] == PINS['rc7'] and report['logins'] == 2
    sample, = report['samples']
    assert sample['relogin']['fields'] == 31 and sample['version'] == 32442
    assert result['version'] == 91392
    with (natural/'events.jsonl').open() as f:
        event, = [e for e in map(json.loads, f) if e['event'] == 'material' and
                  e['quest'] == 139 and e['state'] == 2]
    assert event['version'] == 18568 and event['costs'] == [[4418, 10, 0]]
    first, marker = ledger.backup(LAB/'rehearsal-9my96jcx', 'rc7', 'restore3',
                                  run['system_id'], run['rules_digest'])
    second, _ = ledger.backup(LAB/'rehearsal-ur2wvka1', 'restore3', 'withdraw3',
                              marker['system_id'], run['rules_digest'])
    a, b = str(result['cid']), str(sample['character'])
    assert a != b
    def verify(dump):
        data = select(dump, (a, b))
        return (trace(data[a], 18568, 91392, 'pocket', event['request_sha256']),
                trace(data[b], 18190, 32442, 'vault'))
    traces = verify(first)
    assert traces == verify(second) and traces[0][1] != traces[1][1]
    for _, _, chain, current in traces:
        print([int(r['version']) for r in chain], current['place'], current['level'], current['hp'])


if __name__ == '__main__':
    main()

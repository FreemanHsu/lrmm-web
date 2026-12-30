"""Restart the isolated test suite, compare both browser states and SQL exports."""
import json
import os
import subprocess

from tests.e2e.items import read_ledger
from tests.e2e.items.controls import checkpoint, event, reconcile, save, state, ui, world
from tests.e2e.town import checks
from tests.e2e.windows import dismiss
from tests.integration import audit


def revival_rows(ids):
    # The campaign helper requires precisely two ids. Keep this one scoped even
    # for a single hero, with the same socket and read-only database guard.
    assert 1 <= len(ids) <= 2 and len(ids) == len(set(ids))
    assert all(type(i) is str and i.isascii() and i.isdecimal() and int(i) > 0 for i in ids)
    sql = f"""
    SELECT json_build_object('cid',character_id::text,'version',version,
                             'fee',fee,'wallet_before',wallet_before,'wallet_after',wallet_after)
      FROM revival_ledger
     WHERE current_database()='lrmm_s1_e2e' AND character_id IN ({','.join(ids)})
     ORDER BY character_id, version
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    rows = subprocess.run(['psql', '-XAt', '-v', 'ON_ERROR_STOP=1', '-w', '-h', str(audit.SOCKET),
                           '-U', 'lrmm_s1', '-p', '55447', '-d', 'lrmm_s1_e2e', '-c', sql],
                          env=env, check=True, text=True, capture_output=True, timeout=25)
    return [json.loads(line) for line in rows.stdout.splitlines()]


def snapshot(p):
    dismiss(p)
    result = checkpoint(p)
    game = state(p)['game']
    assert game['contact'] is None and not game['economy'].get('counter')
    result['home'] = game['home']
    return result


def verify(saved, ids, ledger, deaths, fees, phase):
    events = world.events
    operations = checks.verify_contacts(events, ledger)
    checks.verify_money(events, ledger, deaths)
    for s, cid in zip(saved, ids):
        assert s['hero']['id'] == cid
        target = ledger[cid]['state'].get('home', '')
        assert target in ('', '111')
        assert s['home'] == (checks.SNOW if target else checks.DEFAULT)
    orders = [e for e in events if e['action'] == 'write']
    counts = {}
    if phase == 'pair':
        a, b = ids
        assert not fees and all(s['home'] == checks.DEFAULT for s in saved)
        counts = checks.verify_fights(events, ledger, deaths, a, b)
        checks.verify_writes(ledger[a], [e for e in orders if e['cid'] == a])
        checks.verify_shoes(ledger[b], [e for e in orders if e['cid'] == b])
        assert {e['npc'] for e in orders if e['operation'] == 'buy'} == {
            '57', 'merchant:9', 'merchant:32', 'merchant:33', 'merchant:57', 'merchant:90', 'merchant:91'}
        assert operations['deposit'] == operations['withdraw'] == 1
        assert operations['bank_in'] == operations['bank_out'] == 1
        assert all(sum(e['action'] == tag for e in events) == 1 for tag in
                   ('late response', 'near then far', 'renewed stream', 'two windows'))
    else:
        assert phase in ('snow', 'route') and not deaths
        cid, = ids
        row = ledger[cid]
        fee, = fees
        assert fee['cid'] == cid and not row['kills'] and not row['picks'] and int(row['experience']) == 0
        death, = [e for e in events if e['action'] == 'defeat']
        checks.verify_revival(fee, row, death)
        checks.verify_route(row, orders, phase)
        assert saved[0]['home'] == (checks.SNOW if phase == 'snow' else checks.DEFAULT)
        trips = [(e['speaker'], e['destination']) for e in orders if e['operation'] == 'journey']
        homes = [e['speaker'] for e in orders if e['operation'] == 'set_home']
        assert trips == [('guide:283', '111')] + (
            [('guide:283', '091'), ('guide:282', '067')] if phase == 'route' else [])
        assert homes == (['home:75'] if phase == 'snow' else ['home:75', 'home:2'])
        for e in orders:
            if e['operation'] in ('set_home', 'journey'):
                for table in ('gp', 'items', 'pets'):
                    assert not checks.changes(row[table], e['version'])
        if phase == 'route':
            assert {e['npc'] for e in orders if e['operation'] == 'buy'} == {
                '58', 'merchant:58', 'merchant:59', 'merchant:60', 'merchant:61', 'merchant:68'}
            assert {e['npc'] for e in orders if e['operation'] in ('deposit', 'withdraw')} == {
                'clerk:' + str(x) for x in range(85, 90)}
            assert operations['bank_in'] == operations['bank_out'] == 1
            assert row['bank'] == '0' and not row['state']['vault']
    return dict(operations=operations, hunts=counts, kills=len(deaths), revivals=len(fees),
                wallets=[s['hero']['gold'] for s in saved], receipts=[ledger[i]['receipts'] for i in ids])


def restart(pages, phase):
    interim = phase == 'snow'
    label = 'snow-' if interim else ''
    saved = [snapshot(p) for p in pages]
    ids = [s['hero']['id'] for s in saved]
    save(label+'before.json', saved)
    ledger = reconcile(saved, label+'before-ledger.json')
    deaths, fees = read_ledger.settlements(ids), revival_rows(ids)
    save(label+'before-deaths.json', deaths)
    save(label+'before-revivals.json', fees)
    totals = verify(saved, ids, ledger, deaths, fees, phase)
    event('before restart', phase=phase, **totals)
    subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
    restored = []
    for i, p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status == 401
        ui.phase(p, 'offline')
        assert ui.login(p, 'AB'[i])[0] == saved[i]['hero']
        world.enter(p, ui.NAMES[i], ids[i], saved[i]['hero']['map'])
        restored.append(snapshot(p))
        ui.shot(p, f'{label}relogin-{i}')
    save(label+'after.json', restored)
    assert restored == saved
    if not interim:
        for p in pages:
            ui.logout(p)
            for key in ('npc-text', 'npc-options', 'npc-quantity-name', 'bank-balance', 'vault-gold'):
                node = p.locator('#'+key)
                assert not node.text_content() and not node.get_attribute('title')
    final = reconcile(restored, label+'ledger.json')
    assert final == ledger
    now, fees_after = read_ledger.settlements(ids), revival_rows(ids)
    save(label+'deaths.json', now)
    save(label+'revivals.json', fees_after)
    assert fees_after == fees
    assert totals == verify(restored, ids, final, now, fees_after, phase)
    assert not ui.errors, ui.errors
    event('after restart', phase=phase, statuses=[401]*len(pages), **totals)
    save(label+'report.json', dict(events=world.events, saved=restored, totals=totals))

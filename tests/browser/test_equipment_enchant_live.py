"""Root opt-in: normal 057 shops -> optional bank withdrawal -> 875/201 enchant.

Import and --self-check are offline. No service/credential/SQL control, retry,
teleport, synthetic packet or historical-balance substitution. Root owns lease.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
import time

from live_owned_session import ROOT, ORIGIN, OwnedSession, npc, require, source_hashes
from test_pet_heal_live import complete, writes
from test_dye_item_live import assets
from test_fireball_live import differences

EXTRA = (__file__, 'tests/browser/test_dye_item_live.py',
         'tests/browser/test_pet_heal_live.py', 'tests/browser/test_area_stun_live.py',
         'tests/browser/test_fireball_live.py', 'docs/tasks/T800-enchant-live-flow.md',
         'docs/evidence/t792-enchant-config-01.json',
         'docs/evidence/t792-config-root-verification.json',
         'docs/evidence/t792-enchant-shop-config-01.json',
         'docs/evidence/t798-enchant-shop-generation.json')
PROFILE = dict(profile_id='refined-hit-stone-875-v1', material_item=875,
               target_items=[201, 5910], quantity=1, option=1, option_level=1, random=False)
SOURCES = {201: (33, [97, 95], 2500), 875: (57, [97, 104], 5000000)}
WITHDRAW = 3000000
FIELDS = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def ordinary(slot, item):
    return dict(slot=slot, item=item, count=1, **dict.fromkeys(FIELDS, 0))


def reviewed_quote(catalog, item):
    resource, _, ceiling = SOURCES[item]
    rows = [r for r in catalog['items'] if r['kind'] == 2 and r['resource'] == item]
    require(catalog['resource'] == resource and catalog['mode'] == 0
            and type(catalog['tax_ratio']) is int and catalog['tax_ratio'] == 100
            and len(rows) == 1, 'Fresh unique ordinary shop row required')
    row = rows[0]
    require(type(row['base_price']) is int and 1 <= row['base_price'] <= ceiling,
            'Current quote exceeds reviewed unit-price ceiling; stop')
    # Current provider supports only tax100; fail before any funding for other tax.
    return dict(kind=2, resource=item, base_price=row['base_price'],
                tax_ratio=catalog['tax_ratio'], quantity=1, total=row['base_price'],
                profile_id=f'ordinary-{item}-v1'), deepcopy(row)


def raw_rows(path, offset, epoch):
    with path.open('rb') as f:
        f.seek(offset)
        return [r for line in f if line.strip()
                for r in [json.loads(line)] if r['epoch'] == epoch]


def raw_proofs(rows, *, gold=None, stored=None, slots=None, target=None):
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta
        from storage import storage_event
        result = {}
        if gold is not None: result['goldBE'] = []
        if stored is not None: result['storedF8'] = []
        for slot in slots or {}: result[f'slot85_{slot}'] = []
        if target is not None: result['enchantC4'] = []
        for r in rows:
            b = bytes.fromhex(r['data'])
            if gold is not None and b == b'\xbe' + gold.to_bytes(4, 'little'):
                result['goldBE'].append(r)
            if stored is not None and b[:2] == b'\xf8\x0b' and storage_event(b) == dict(
                    action=11, kind='gold_update', mode=1, stored_gold=stored):
                result['storedF8'].append(r)
            if b[:1] == b'\x85':
                slot, record = inventory_delta(b)
                if slot in (slots or {}) and record == slots[slot]:
                    result[f'slot85_{slot}'].append(r)
            if target is not None and b == bytes((0xc4, 1, 0, target)):
                result['enchantC4'].append(r)
        return result
    finally:
        sys.path.pop(0)


def one_command(before, after, opcode):
    expected = writes(before)
    key = 'zone:send:' + str(opcode)
    expected[key] = expected.get(key, 0) + 1
    require(after['epoch'] == before['epoch'] and writes(after) == expected,
            'Exactly one reviewed command and unchanged epoch required')


class Flow:
    def __init__(self, session, raw):
        self.x, self.p, self.raw = session, session.page, raw
        self.epoch = None
        self.expected = None
        self.bank_catalog = None
        self.total = None
        self.spent = 0
        self.deadline = time.monotonic() + 900

    def check(self, s, _moves=0):
        require(time.monotonic() < self.deadline and complete(s) and s['epoch'] == self.epoch
                and not self.x.report['errors'], 'Current complete owned entry/deadline required')
        w = s['world']
        require(w['map'] == '057' and w['player']['name'] == '1707120702'
                and w['player']['type'] == 0 and w['player']['hp'] > 0
                and not w['inventory']['equipment'] and len(w['pets']) == 6
                and all(p['storage'] == 1 for p in w['pets'].values())
                and len(s['latest']) == 1 and s['latest'][0]['slot'] == 0
                and not w.get('pickup_pending') and not w['combat']['target']
                and w.get('synthesis_techniques_complete') is True,
                'Owned peaceful slot2 full assets required')
        actual = assets(w)
        if self.expected is not None:
            before_mp, now_mp = self.expected['player']['stats'][11], actual['player']['stats'][11]
            require(type(now_mp) is int and before_mp <= now_mp <= actual['player']['stats'][13],
                    'Only bounded natural owner MP recovery allowed')
            protected = deepcopy(actual)
            protected['player']['stats'][11] = before_mp
            require(protected == self.expected, 'Non-target full decoded assets changed; stop for review')
        return s

    def snap(self, label, s=None):
        s = self.x.snapshot(label, s)
        self.x.report.setdefault('asset_differences', {})[label] = differences(
            self.x.report['initial_assets'], assets(s['world']))
        if self.bank_catalog is not None:
            carried, stored = s['world']['player']['gold'], self.bank_catalog['stored_gold']
            self.x.report.setdefault('wealth_ledger', []).append(dict(
                phase=label, epoch=s['epoch'], carried=carried, stored=stored,
                stored_source='fresh_catalog_or_confirmed_BE_F8_ledger',
                purchase_cost=self.spent, total=carried + stored))
            require(carried + stored == self.total - self.spent, 'Total-wealth ledger differs')
        self.x.save()
        return self.check(s)

    def wait(self, predicate):
        s = self.x.wait(lambda s: s['epoch'] != self.epoch or not complete(s) or predicate(s))
        require(s['epoch'] == self.epoch and complete(s), 'Entry changed; no ambiguous retry')
        return s

    def approach(self, resource, hint):
        self.x.approach(resource, hint, self.check)

    def close_shop(self):
        s = self.check(self.x.state()); c = s['shop_session']['catalog']
        self.x.click('#shop-close', '/api/shop/close', dict(epoch=self.epoch, request_id=c['request_id']))
        self.wait(lambda s: s['shop_session']['catalog'] is None)

    def open_shop(self, item, label):
        resource, hint, _ = SOURCES[item]
        self.approach(resource, hint); self.x.panel('shop')
        s = self.check(self.x.state()); n = npc(s, resource, near=True)
        self.p.locator('#shop-list').select_option(n['key'])
        self.x.click('#shop-open', '/api/shop/open',
                     dict(epoch=self.epoch, npc_key=n['key'], expected_resource=resource), fresh=True)
        rid = self.x.report['requests'][-1]['body']['request_id']
        s = self.wait(lambda s: s['shop_session'].get('catalog') is not None)
        c = s['shop_session']['catalog']; f = s['shop_session']
        require(not f['pending'] and not f['uncertain'] and c['request_id'] == rid
                and c['npc'] == n['id'] and npc(s, resource, near=True)['key'] == n['key'],
                'Current catalog identity required')
        require(s['shop_capabilities'][str(resource)]['purchase_profiles'][str(item)] == dict(
            profile_id=f'ordinary-{item}-v1', item=item, max_count=1 if item == 201 else 999,
            generation='ordinary-zero-v1'), 'Current ordinary purchase capability differs')
        quote, row = reviewed_quote(c, item)
        self.p.wait_for_function('id => shopUI.flow.catalog?.request_id === id && !shopUI.locked()', arg=rid)
        self.snap(label, s)
        return s, quote, row

    def open_bank(self, label):
        self.approach(84, [72, 82]); self.x.panel('storage')
        s = self.check(self.x.state()); n = npc(s, 84, near=True)
        self.p.locator('#storage-list').select_option(n['key'])
        self.x.click('#storage-open', '/api/storage/open',
                     dict(epoch=self.epoch, npc_key=n['key'], expected_resource=84), fresh=True)
        s = self.wait(lambda s: (s['storage_session'].get('state') or {}).get('complete') is True)
        f = s['storage_session']; c = f['state']['catalog']
        require(not f['closed'] and not f['pending'] and not f['uncertain']
                and f['resource'] == 84 and f['npc_key'] == n['key']
                and f['state']['epoch'] == self.epoch and f['state']['generation'] == f['generation']
                and f['state']['npc_key'] == n['key'] and c['unowned'] == 0
                and type(c['stored_gold']) is int and 0 <= c['stored_gold'] <= 4200000000,
                'Current owned bank catalog required')
        if self.bank_catalog is None:
            self.bank_catalog = deepcopy(c)
            self.total = c['stored_gold'] + s['world']['player']['gold']
            self.x.report['initial_total_wealth'] = self.total
        require(c == self.bank_catalog and c['stored_gold'] + s['world']['player']['gold'] == self.total - self.spent,
                'Current bank/carried total wealth differs')
        self.p.wait_for_function('() => storageUI.flow.state?.complete && !storageUI.busy')
        self.snap(label, s)
        return s

    def close_bank(self):
        s = self.check(self.x.state())
        self.x.click('#storage-close', '/api/storage/close',
                     dict(epoch=self.epoch, session_id=s['storage_session']['session_id']))
        self.wait(lambda s: s['storage_session']['closed'])

    def cancel(self, label, preview, selector):
        before = self.check(self.x.state()); count = len(self.x.report['requests'])
        preview(); self.x.shot(label + '_preview'); self.p.locator(selector).click()
        s = self.snap(label + '_cancel')
        require(len(self.x.report['requests']) == count and writes(s) == writes(before),
                'Preview/cancel must send zero POST and zero game command')

    def result(self, field, before, opcode, label):
        rid = self.x.report['requests'][-1]['body']['request_id']
        def operation(s): return s.get(field) if field == 'storage_gold_operation' else (s.get('world') or {}).get(field)
        s = self.wait(lambda s: (operation(s) or {}).get('request_id') == rid
                      and operation(s)['status'] != 'pending')
        self.x.snapshot(label, s)
        op = deepcopy(operation(s)); self.x.report.setdefault('receipts', {})[label] = op; self.x.save()
        require(op['status'] == 'confirmed' and not op.get('prior_session'), 'Result not confirmed; stop, never resend')
        one_command(before, s, opcode)
        return s, op

    def prove(self, label, offset, **kwargs):
        proof = raw_proofs(raw_rows(self.raw, offset, self.epoch), **kwargs)
        self.x.report.setdefault('raw_proofs', {})[label] = proof; self.x.save()
        require(proof and all(proof.values()), 'Actual same-entry raw evidence missing')

    def fund(self, required):
        s = self.open_bank('initial_bank')
        gold, stored = s['world']['player']['gold'], self.bank_catalog['stored_gold']
        if gold < required:
            require(stored >= WITHDRAW and required <= gold + WITHDRAW <= 4200000000,
                    'One reviewed withdrawal cannot fund both purchases')
            def preview():
                self.p.locator('#storage-gold-withdraw').click()
                self.p.locator('#storage-gold-amount').fill(str(WITHDRAW))
            self.cancel('withdraw', preview, '#storage-cancel'); preview()
            before = self.snap('before_withdraw'); f = before['storage_session']
            body = dict(epoch=self.epoch, session_id=f['session_id'], generation=f['generation'],
                        revision=f['state']['revision'], direction='withdraw', amount=WITHDRAW,
                        expected_gold=gold, expected_stored_gold=stored)
            offset = self.raw.stat().st_size
            self.x.click('#storage-confirm', '/api/storage/gold', body, fresh=True)
            s, op = self.result('storage_gold_operation', before, 247, 'withdraw_result')
            required_receipt = dict(kind='storage_gold', direction='withdraw', amount=WITHDRAW,
                gold_before=gold, stored_gold_before=stored, expected_gold_after=gold + WITHDRAW,
                expected_stored_gold_after=stored - WITHDRAW, gold_observed=True, stored_gold_observed=True,
                transfer_possible=True, raw_result=None, epoch=self.epoch,
                session_id=f['session_id'], generation=f['generation'], revision=f['state']['revision'],
                npc_key=f['npc_key'], npc_resource=84)
            require(all(op.get(k) == v for k, v in required_receipt.items()), 'Withdrawal receipt differs')
            self.prove('withdraw', offset, gold=gold + WITHDRAW, stored=stored - WITHDRAW)
            expected_flow = deepcopy(f); expected_flow['state']['revision'] += 1
            expected_flow['state']['catalog']['stored_gold'] -= WITHDRAW
            require(s['storage_session'] == expected_flow, 'Unrelated bank state changed')
            self.bank_catalog['stored_gold'] -= WITHDRAW
            self.expected['player']['gold'] += WITHDRAW
            self.snap('withdraw_confirmed', s)
            self.p.wait_for_function('id => storageUI.operation?.request_id === id && storageUI.operation.status === "confirmed" && !storageUI.busy', arg=op['request_id'])
        self.close_bank()

    def buy(self, item, prior_quote, prior_row):
        s, quote, row = self.open_shop(item, 'purchase_catalog_' + str(item))
        require(quote == prior_quote and row == prior_row, 'Quote/tax/catalog row changed; do not retry')
        require(not any(r['item'] == item for r in s['world']['inventory']['pocket'].values()),
                'Existing same-ID record outside this finite acquisition scope')
        slot = next(i for i in range(80) if str(i) not in s['world']['inventory']['pocket'])
        record = ordinary(slot, item)
        def preview():
            self.p.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
            quantity=self.p.locator('#shop-buy-quantity')
            if item==201:
                require(quantity.is_disabled() and quantity.input_value()=='1', 'Nonstack quantity must already be fixed at one')
            else:quantity.fill('1')
        self.cancel('buy_' + str(item), preview, '#shop-buy-cancel'); preview()
        before = self.snap('before_buy_' + str(item)); c = before['shop_session']['catalog']
        gold = before['world']['player']['gold']; require(gold >= quote['total'], 'Insufficient actual balance')
        offset = self.raw.stat().st_size
        self.x.click('#shop-buy-confirm', '/api/shop/buy', dict(epoch=self.epoch,
            npc_key='5:' + str(c['npc']), expected_resource=c['resource'], revision=c['revision'],
            slot=row['slot'], expected=quote), fresh=True)
        s, op = self.result('shop_operation', before, 157, 'buy_result_' + str(item))
        expected = dict(kind='shop_purchase', item=item, quantity=1, profile_id=quote['profile_id'],
            unit_price=quote['base_price'], total_price=quote['total'], gold_before=gold,
            expected_gold_after=gold - quote['total'], inventory_observed=True, gold_observed=True,
            gold_received=True, slot=slot, epoch=self.epoch, npc_key='5:' + str(c['npc']),
            npc_resource=c['resource'], catalog_revision=c['revision'], catalog_slot=row['slot'])
        require(all(op.get(k) == v for k, v in expected.items()), 'Purchase dual-proof receipt differs')
        self.prove('buy_' + str(item), offset, gold=gold - quote['total'], slots={slot: record})
        self.expected['inventory']['pocket'][str(slot)] = record
        self.expected['player']['gold'] -= quote['total']; self.spent += quote['total']
        self.snap('buy_confirmed_' + str(item), s)
        self.p.wait_for_function('id => shopUI.purchase?.request_id === id && shopUI.purchase.status === "confirmed" && !shopUI.locked()', arg=op['request_id'])
        self.x.shot('buy_confirmed_' + str(item)); self.close_shop()
        return record

    def enchant(self, material, target):
        s = self.check(self.x.state())
        require(s['enchant_capability'] == PROFILE and s['shop_session']['catalog'] is None
                and s['storage_session']['closed'] and s['npc_session']['dialog'] is None,
                'Close services before normal bag enchant')
        self.x.panel('bag')
        def preview():
            self.p.locator('#enchant-material').select_option(str(material['slot']))
            self.p.locator('#enchant-target').select_option(str(target['slot']))
            self.p.locator('#enchant-select').click()
        self.cancel('enchant', preview, '#enchant-cancel'); preview()
        before = self.snap('before_enchant'); offset = self.raw.stat().st_size
        self.x.click('#enchant-confirm', '/api/inventory/enchant', dict(epoch=self.epoch,
            material_slot=material['slot'], expected_material=material,
            target_slot=target['slot'], expected_target=target), fresh=True)
        s, op = self.result('inventory_operation', before, 195, 'enchant_result')
        after = dict(target, option=1, option_level=1)
        require(op['kind'] == 'enchant_item' and op['profile_id'] == PROFILE['profile_id']
                and op['material_slot'] == material['slot'] and op['material'] == material
                and op['target_slot'] == target['slot'] and op['target'] == target
                and op['expected_after'] == dict(material=None, target=after)
                and op['observed'] == dict(material=True, target=True, result=dict(result=1, target_slot=target['slot'])),
                'Attributed enchant three-proof receipt differs')
        self.prove('enchant', offset, slots={material['slot']: None, target['slot']: after}, target=target['slot'])
        del self.expected['inventory']['pocket'][str(material['slot'])]
        self.expected['inventory']['pocket'][str(target['slot'])] = after
        self.snap('enchant_confirmed', s)
        self.p.wait_for_function('id => equipmentEnchantUI.operation?.request_id === id && equipmentEnchantUI.operation.status === "confirmed"', arg=op['request_id'])
        self.x.shot('enchant_confirmed')

    def run(self):
        self.p.goto(ORIGIN + '/', wait_until='domcontentloaded')
        self.p.wait_for_function('!!window.equipmentEnchantUI && !!window.shopUI && !!window.storageUI')
        self.x.select_owned_character(2, '1707120702')
        s = self.x.wait(complete); self.epoch = s['epoch']
        self.x.snapshot('fresh_entry', s)
        self.expected = assets(s['world']); self.x.report['initial_assets'] = deepcopy(self.expected)
        self.check(s)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Initial entry contains unexpected action')
        require(not any(r['item'] in (201, 875) for r in s['world']['inventory']['pocket'].values())
                and len(s['world']['inventory']['pocket']) <= 78, 'Two new ordinary acquisitions require empty capacity/no same ID')
        quotes = {}
        for item in SOURCES:
            _, quote, row = self.open_shop(item, 'initial_quote_' + str(item))
            quotes[item] = (quote, row); self.close_shop()
        self.fund(sum(q[0]['total'] for q in quotes.values()))
        target = self.buy(201, *quotes[201]); material = self.buy(875, *quotes[875])
        self.enchant(material, target)
        old = self.epoch
        self.x.write('/api/resync', dict(epoch=old),
                     lambda: self.p.evaluate('e => worldPreview.live.post("/api/resync", {epoch:e})', old))
        s = self.x.wait(lambda s: complete(s) and s['epoch'] > old, timeout=60)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Completed recovery replayed an action')
        self.epoch = s['epoch']; self.snap('recovered', s); self.x.shot('recovered')
        self.x.close(); self.x.report['completed_logouts'] = [deepcopy(self.x.report['terminal_state'])]
        self.x.select_owned_character(2, '1707120702', label='relogin')
        s = self.x.wait(complete); self.epoch = s['epoch']
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Relogin replayed an action')
        self.snap('relogged', s); self.x.shot('relogged')
        self.open_bank('relogged_bank_wealth'); self.close_bank(); self.snap('final_assets')
        self.x.report['final_wealth'] = dict(carried=self.expected['player']['gold'],
            stored=self.bank_catalog['stored_gold'], total=self.total - self.spent, purchase_cost=self.spent)
        self.x.close()
        limits = {'/api/login': 2, '/api/characters/select': 2, '/api/logout': 2,
                  '/api/move': 72, '/api/shop/open': 4, '/api/shop/close': 4,
                  '/api/storage/open': 2, '/api/storage/close': 2, '/api/shop/buy': 2,
                  '/api/storage/gold': 1, '/api/inventory/enchant': 1, '/api/resync': 1}
        counts = {path: sum(r['path'] == path for r in self.x.report['requests']) for path in limits}
        require(all(r['path'] in limits for r in self.x.report['requests'])
                and all(counts[path] <= cap for path, cap in limits.items()), 'Lifetime POST budget exceeded')
        require(counts['/api/shop/buy'] == 2 and counts['/api/storage/gold'] <= 1
                and counts['/api/inventory/enchant'] == counts['/api/resync'] == 1,
                'Finite economic lifetime budget differs')
        require(not self.x.report['errors'] and source_hashes(self.x.extra_sources) == self.x.source, 'Source drift/browser errors')
        self.x.report.update(status='observed_confirmed_requires_root_asset_review', source_hashes_stable=True,
                             action_budget=counts); self.x.save()


def self_check():
    for item in SOURCES:
        resource, _, ceiling = SOURCES[item]
        c = dict(resource=resource, mode=0, tax_ratio=100,
                 items=[dict(kind=2, resource=item, slot=0, base_price=ceiling)])
        q, _ = reviewed_quote(c, item)
        require(q['total'] == ceiling and q['tax_ratio'] == 100, 'Quote must not reapply tax')
        for tax in (0,50,101,731,True):
            try: reviewed_quote(dict(c,tax_ratio=tax),item)
            except AssertionError:pass
            else:raise AssertionError('Unsupported tax accepted before funding')
        c['items'][0]['base_price'] += 1
        try: reviewed_quote(c, item)
        except AssertionError: pass
        else: raise AssertionError('Over-budget quote accepted')
    target, material = ordinary(12, 201), ordinary(13, 875)
    after = dict(target, option=1, option_level=1)
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from equipment_enchant import EquipmentEnchant, enchant_request
        op = EquipmentEnchant('offline-check', 13, material, 12, target)
        pocket = {'12': target, '13': material}
        del pocket['13']; require(op.observe(pocket, slot=13) is None, 'Single85 cannot confirm')
        pocket['12'] = after; require(op.observe(pocket, slot=12) is None, 'Two85 cannot confirm')
        require(op.observe_result(pocket, dict(result=1, target_slot=12)) == 'confirmed', 'Three proofs required')
        require(enchant_request(12, 13) == bytes.fromhex('c3000c0d'), 'Target/material wire order')
        import struct
        rows = [dict(epoch=1, data=b.hex()) for b in (
            bytes.fromhex('850d00'),
            bytes((0x85, 12, 1)) + struct.pack('<HHBBIBB', 201, 1, 1, 1, 0, 0, 0),
            bytes.fromhex('c401000c'), b'\xbe' + struct.pack('<I', 100),
            b'\xf8\x0b\x01' + struct.pack('<I', 200))]
        proof = raw_proofs(rows, gold=100, stored=200, slots={12: after, 13: None}, target=12)
        require(all(len(v) == 1 for v in proof.values()), 'Raw85/BE/F8/C4 decoder mismatch')
        require(not raw_proofs(rows[:-3], target=12)['enchantC4'], 'Missing C4 cannot confirm')
    finally: sys.path.pop(0)
    print('T800 offline quote bounds, tax binding, target/material order, three-proof and raw85/BE/F8/C4 checks passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-check', action='store_true')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args()
    if args.self_check:
        require(not args.execute and not args.output and not args.gateway_pid, 'Self-check cannot execute')
        self_check(); return 0
    require(args.execute and args.gateway_pid and args.gateway_pid > 0 and args.output,
            'Explicit root-owned execution/output/PID required')
    out = (ROOT / args.output).resolve()
    require(out.parent == ROOT / 'var' and out.name.startswith('t800-enchant-actual'), 'Fresh dedicated output required')
    out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, ended_offline=False,
        gateway_pid_attested=args.gateway_pid, source_commit=subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        limits=['Only fixed875/ordinary201; no wearability/random/refusal/partial-cut claim.',
                'Current bank catalog summaries preserved; no stored item/pet detail reads.',
                'Root must review full snapshots/raw proof and perform selected SQL separately.',
                'PID/exclusivity attested; driver never controls gateway/credentials/processes.'])
    raw = ROOT / 'var/transition-packets.ndjson'; require(raw.is_file(), 'Existing root packet trace required')
    offset = raw.stat().st_size
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width': 1440, 'height': 1100}), out, report, extra_sources=EXTRA)
        try: Flow(x, raw).run()
        except Exception as e:
            report.update(status='failed', failure=dict(type=type(e).__name__, message=str(e)[:200] if type(e) is AssertionError else ''))
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try: x.close()
            except Exception as e: report.update(status='failed', cleanup_error=type(e).__name__)
            with raw.open('rb') as f: f.seek(offset); data = f.read()
            (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'ended_offline', 'cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'].startswith('observed_') and report['ended_offline'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

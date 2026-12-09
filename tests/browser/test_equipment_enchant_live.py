"""Root opt-in: normal 057 shops -> 875/201, or bounded --material311/--material319/--wear5910 flows.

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
RANDOM_PROFILE = dict(PROFILE, profile_id='ordinary-hit-stone-311-v1', material_item=311, random=True)
RANDOM_SOURCES = {201: SOURCES[201], 311: (77, [155, 50], 0)}
RANDOM_EXTRA = ('docs/tasks/T811-random-enchant-live.md',
                'docs/evidence/t804-random-enchant-source.json',
                'docs/evidence/t804-zero-price-source.json')
RANDOM_LIMIT = 6
OPTION_LIMIT = 4
OPTION_PROFILE = dict(RANDOM_PROFILE, profile_id='ordinary-option-upgrade-319-v1',
                      material_item=319, target_items=[201], option_level=2)
OPTION_SOURCES = {319: (77, [155, 50], 0)}
OPTION_EXTRA = ('docs/tasks/T828-option-live.md', 'docs/evidence/t822-option-upgrade-source.json',
                'docs/evidence/t825-option-config-01.json')
WITHDRAW = 3000000
FIELDS = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def ordinary(slot, item):
    return dict(slot=slot, item=item, count=1, **dict.fromkeys(FIELDS, 0))


def reviewed_quote(catalog, item, *, random=False, upgrade=False, quantity=1):
    require(not upgrade or random and item == 319, 'Only reviewed319 upgrade acquisition')
    resource, _, ceiling = (OPTION_SOURCES if upgrade else RANDOM_SOURCES if random else SOURCES)[item]
    require(type(quantity) is int and (quantity == 1 and not upgrade or random and item == 311 and quantity == RANDOM_LIMIT
            or upgrade and quantity == OPTION_LIMIT),
            'Only reviewed finite purchase quantity allowed')
    rows = [r for r in catalog['items'] if r['kind'] == 2 and r['resource'] == item]
    require(catalog['resource'] == resource and catalog['mode'] == 0
            and type(catalog['tax_ratio']) is int and catalog['tax_ratio'] == 100
            and len(rows) == 1, 'Fresh unique ordinary shop row required')
    row = rows[0]
    require(type(row['base_price']) is int and
            (row['base_price'] == ceiling if random else 1 <= row['base_price'] <= ceiling),
            'Current quote exceeds reviewed unit-price ceiling; stop')
    # Current provider supports only tax100; fail before any funding for other tax.
    return dict(kind=2, resource=item, base_price=row['base_price'],
                tax_ratio=catalog['tax_ratio'], quantity=quantity, total=row['base_price'] * quantity,
                profile_id=f'ordinary-{item}-v1'), deepcopy(row)


def raw_rows(path, offset, epoch):
    with path.open('rb') as f:
        f.seek(offset)
        return [r for line in f if line.strip()
                for r in [json.loads(line)] if r['epoch'] == epoch]


def raw_proofs(rows, *, gold=None, stored=None, slots=None, target=None, branch=1, catalog=None):
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta
        from storage import storage_event
        from shop import shop_catalog
        result = {}
        if gold is not None: result['goldBE'] = []
        if stored is not None: result['storedF8'] = []
        for slot in slots or {}: result[f'slot85_{slot}'] = []
        if target is not None: result['enchantC4'] = []
        if catalog is not None: result['catalog9C'] = []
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
            expected_c4 = bytes((0xc4, 1, 0, target)) if branch == 1 and target is not None else bytes((0xc4, branch, 0))
            if target is not None and b == expected_c4:
                result['enchantC4'].append(r)
            if catalog is not None and b[:1] == b'\x9c' and shop_catalog(b) == {
                    k: catalog[k] for k in ('npc', 'mode', 'tax_ratio', 'items')}:
                result['catalog9C'].append(r)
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
    random = False
    upgrade = False
    sources = SOURCES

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

    def open_shop(self, item, label, *, quantity=1):
        resource, hint, _ = self.sources[item]
        self.approach(resource, hint); self.x.panel('shop')
        s = self.check(self.x.state()); n = npc(s, resource, near=True)
        self.p.locator('#shop-list').select_option(n['key'])
        offset = self.raw.stat().st_size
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
        quote, row = reviewed_quote(c, item, random=self.random, upgrade=self.upgrade, quantity=quantity)
        if self.random:
            self.prove(label, offset, catalog=c)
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
        def operation(s): return s.get(field) if field in ('storage_gold_operation', 'equipment_operation') else (s.get('world') or {}).get(field)
        s = self.wait(lambda s: (operation(s) or {}).get('request_id') == rid
                      and operation(s)['status'] != 'pending')
        self.x.snapshot(label, s)
        op = deepcopy(operation(s)); self.x.report.setdefault('receipts', {})[label] = op; self.x.save()
        if self.random: self.x.shot(label)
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

    def buy(self, item, prior_quote, prior_row, *, label=None):
        label = str(item) if label is None else label
        quantity = prior_quote['quantity']
        s, quote, row = self.open_shop(item, 'purchase_catalog_' + label, quantity=quantity)
        require(quote == prior_quote and row == prior_row, 'Quote/tax/catalog row changed; do not retry')
        require(self.random and item == 201 or not any(r['item'] == item for r in s['world']['inventory']['pocket'].values()),
                'Existing same-ID record outside this finite acquisition scope')
        slot = next(i for i in range(80) if str(i) not in s['world']['inventory']['pocket'])
        record = dict(ordinary(slot, item), count=quantity)
        def preview():
            self.p.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
            quantity_input=self.p.locator('#shop-buy-quantity')
            if item==201:
                require(quantity_input.is_disabled() and quantity_input.input_value()=='1', 'Nonstack quantity must already be fixed at one')
            else:quantity_input.fill(str(quantity))
        self.cancel('buy_' + label, preview, '#shop-buy-cancel'); preview()
        before = self.snap('before_buy_' + label); c = before['shop_session']['catalog']
        gold = before['world']['player']['gold']; require(gold >= quote['total'], 'Insufficient actual balance')
        offset = self.raw.stat().st_size
        self.x.click('#shop-buy-confirm', '/api/shop/buy', dict(epoch=self.epoch,
            npc_key='5:' + str(c['npc']), expected_resource=c['resource'], revision=c['revision'],
            slot=row['slot'], expected=quote), fresh=True)
        s, op = self.result('shop_operation', before, 157, 'buy_result_' + label)
        expected = dict(kind='shop_purchase', item=item, quantity=quantity, profile_id=quote['profile_id'],
            unit_price=quote['base_price'], total_price=quote['total'], gold_before=gold,
            expected_gold_after=gold - quote['total'], inventory_observed=True, gold_observed=True,
            gold_received=True, slot=slot, epoch=self.epoch, npc_key='5:' + str(c['npc']),
            npc_resource=c['resource'], catalog_revision=c['revision'], catalog_slot=row['slot'])
        require(all(op.get(k) == v for k, v in expected.items()), 'Purchase dual-proof receipt differs')
        self.prove('buy_' + label, offset, gold=gold - quote['total'], slots={slot: record})
        self.expected['inventory']['pocket'][str(slot)] = record
        self.expected['player']['gold'] -= quote['total']; self.spent += quote['total']
        self.snap('buy_confirmed_' + label, s)
        self.p.wait_for_function('id => shopUI.purchase?.request_id === id && shopUI.purchase.status === "confirmed" && !shopUI.locked()', arg=op['request_id'])
        self.x.shot('buy_confirmed_' + label); self.close_shop()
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
        self.recover()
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

    def recover(self):
        """One completed-state recovery and one normal relogin; never redo an action."""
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


class RandomFlow(Flow):
    random = True
    sources = RANDOM_SOURCES
    profile = RANDOM_PROFILE

    def target_before(self, slot):
        return ordinary(slot, 201)

    def target_slot_allowed(self, slot):
        return (not self.upgrade or slot == 14) and slot != 12

    def check_random_preview(self, text):
        require('随机' in text and '永久销毁' in text and '消耗材料' in text,
                'Normal preview must disclose random destruction and material consumption')

    def postimage(self, target, branch):
        require(type(branch) is int and branch in ((1, 2, 3, 4) if self.upgrade else (1, 2, 3)),
                'Unknown random branch; never resend')
        return {1: dict(target, option=1, option_level=self.profile['option_level']),
                2: target, 3: None, 4: dict(target, option=0, option_level=0)}[branch]

    def snap(self, label, s=None):
        s = super().snap(label, s)
        carried = s['world']['player']['gold']
        initial = self.x.report['initial_assets']['player']['gold']
        require(carried == initial - self.spent, 'Fresh carried-gold purchase ledger differs')
        self.x.report.setdefault('carried_gold_ledger', []).append(dict(
            phase=label, epoch=s['epoch'], initial=initial, carried=carried,
            purchase_cost=self.spent, expected=initial - self.spent))
        self.x.save()
        return s

    def enchant_random(self, material, target, attempt):
        label = ('upgrade_' if self.upgrade else 'random_') + str(attempt)
        s = self.check(self.x.state()); pocket = s['world']['inventory']['pocket']
        supported = [{'profiles': [PROFILE, RANDOM_PROFILE, OPTION_PROFILE]}]
        if not self.upgrade: supported.append({'profiles': [PROFILE, RANDOM_PROFILE]})
        require(s['enchant_capability'] == PROFILE
                and s.get('enchant_capabilities') in supported
                and s['shop_session']['catalog'] is None and s['storage_session']['closed']
                and s['npc_session']['dialog'] is None and target == self.target_before(target['slot'])
                and self.target_slot_allowed(target['slot']) and pocket.get(str(target['slot'])) == target
                and type(material.get('count')) is int and 1 <= material['count'] <= (OPTION_LIMIT if self.upgrade else RANDOM_LIMIT)
                and material == dict(ordinary(material['slot'], self.profile['material_item']), count=material['count'])
                and pocket.get(str(material['slot'])) == material,
                'Fresh purchased target/material and closed services required')
        self.x.panel('bag')
        def preview():
            self.p.locator('#enchant-material').select_option(str(material['slot']))
            self.p.locator('#enchant-target').select_option(str(target['slot']))
            self.p.locator('#enchant-select').click()
            text = self.p.locator('#enchant-preview').inner_text()
            self.check_random_preview(text)
            if self.upgrade:
                require('清除附加属性' in text and '等级 1 升级至 1 / 等级 2' in text,
                        'Upgrade preview must disclose property clearing and next level2')
            self.x.report.setdefault('random_previews', {})[label] = text
        self.cancel(label, preview, '#enchant-cancel'); preview()
        before = self.snap('before_' + label); offset = self.raw.stat().st_size
        self.x.click('#enchant-confirm', '/api/inventory/enchant', dict(epoch=self.epoch,
            material_slot=material['slot'], expected_material=material,
            target_slot=target['slot'], expected_target=target), fresh=True)
        s, op = self.result('inventory_operation', before, 195, label + '_result')
        branch = (op.get('observed', {}).get('result') or {}).get('result')
        after = self.postimage(target, branch)
        remaining = dict(material, count=material['count'] - 1) if material['count'] > 1 else None
        require(op['kind'] == 'enchant_item' and op['profile_id'] == self.profile['profile_id']
                and op['material_slot'] == material['slot'] and op['material'] == material
                and op['target_slot'] == target['slot'] and op['target'] == target
                and op['expected_after'] == dict(material=remaining, target=after)
                and op['observed'] == dict(material=True, target=True,
                    result=dict(result=branch, target_slot=target['slot'] if branch == 1 else None)),
                'Attributed random enchant three-proof receipt differs')
        self.prove(label, offset, slots={material['slot']: remaining, target['slot']: after},
                   target=target['slot'], branch=branch)
        for original, replacement in ((material, remaining), (target, after)):
            key = str(original['slot'])
            if replacement is None: del self.expected['inventory']['pocket'][key]
            else: self.expected['inventory']['pocket'][key] = deepcopy(replacement)
        self.snap(label + '_confirmed', s)
        self.p.wait_for_function('id => equipmentEnchantUI.operation?.request_id === id && equipmentEnchantUI.operation.status === "confirmed"', arg=op['request_id'])
        self.x.shot(label + '_confirmed')
        feedback = self.p.locator('#enchant-status').inner_text()
        require({1: '成功升级至 1 / 等级 2' if self.upgrade else '添加目标附加属性',
                 2: '保持原样', 3: '已销毁', 4: '附加属性已清除，装备保留'}[branch] in feedback,
                'Normal UI does not show the actual random branch')
        self.x.report.setdefault('random_attempts', []).append(dict(
            attempt=attempt, request_id=op['request_id'], branch=branch, feedback=feedback,
            target_before=target, target_after=after, material_before=material, material_after=remaining,
            raw_proof_label=label, outcome={1: 'success', 2: 'failed_retained', 3: 'failed_destroyed', 4: 'failed_property_cleared'}[branch]))
        self.x.save()
        return remaining, branch

    def run(self):
        self.p.goto(ORIGIN + '/', wait_until='domcontentloaded')
        self.p.wait_for_function('!!window.equipmentEnchantUI && !!window.shopUI && !!window.storageUI')
        self.x.select_owned_character(2, '1707120702')
        s = self.x.wait(complete); self.epoch = s['epoch']; self.x.snapshot('fresh_entry', s)
        self.expected = assets(s['world']); self.x.report['initial_assets'] = deepcopy(self.expected)
        self.check(s)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Initial entry contains unexpected action')
        pocket = s['world']['inventory']['pocket']
        protected = dict(ordinary(12, 201), option=1, option_level=1)
        require(pocket.get('12') == protected and not any(r['item'] == 311 for r in pocket.values())
                and len(pocket) <= 80 - (RANDOM_LIMIT + 1),
                'Old enchanted slot12 must remain; six new targets and one new material slot required')
        self.x.report.update(protected_existing201=protected, random_attempt_limit=RANDOM_LIMIT,
            historical_bank_reference=dict(stored_gold=4196989900,
                source='T800 actual02 / t800-root-acceptance; historical external reference only',
                freshly_observed=False, no_bank_requests=True))
        self.snap('initial_assets', s)
        # Validate 201 price/budget without buying; only then travel to NPC77.
        _, quote, row = self.open_shop(201, 'initial_quote_201')
        self.close_shop()
        require(self.expected['player']['gold'] >= quote['total'] * RANDOM_LIMIT,
                'Fresh carried gold cannot fund six targets; no withdrawal allowed')
        self.x.report['stage'] = 'npc77_fresh_catalog'; self.x.save()
        _, material_quote, material_row = self.open_shop(311, 'initial_quote_311', quantity=RANDOM_LIMIT)
        self.close_shop()
        material = self.buy(311, material_quote, material_row, label='311_batch6')
        self.x.report['stage'] = 'random_trials'; self.x.save()
        observed = set()
        for attempt in range(1, RANDOM_LIMIT + 1):
            self.snap('trial_' + str(attempt) + '_full_before')
            target = self.buy(201, quote, row, label='201_trial_' + str(attempt))
            material, branch = self.enchant_random(material, target, attempt)
            observed.add(branch)
            if observed == {1, 2, 3}: break
        self.x.report.update(observed_random_branches=sorted(observed),
            missing_random_branches=sorted({1, 2, 3} - observed), remaining311=deepcopy(material),
            stop_reason='all_three_branches_observed' if observed == {1, 2, 3} else 'six_attempt_limit',
            fully_accepted=False)
        self.recover(); self.snap('final_assets'); self.x.close()
        attempts = len(self.x.report['random_attempts'])
        limits = {'/api/login': 2, '/api/characters/select': 2, '/api/logout': 2,
                  '/api/move': 108, '/api/shop/open': 9, '/api/shop/close': 9,
                  '/api/shop/buy': 7, '/api/inventory/enchant': 6, '/api/resync': 1}
        counts = {path: sum(r['path'] == path for r in self.x.report['requests']) for path in limits}
        require(all(r['path'] in limits for r in self.x.report['requests'])
                and all(counts[path] <= cap for path, cap in limits.items())
                and counts['/api/shop/buy'] == attempts + 1
                and counts['/api/inventory/enchant'] == attempts
                and counts['/api/shop/open'] == counts['/api/shop/close'] == attempts + 3
                and counts['/api/resync'] == 1 and self.spent == attempts * 2500,
                'Finite random-flow lifetime budget differs')
        require(not self.x.report['errors'] and source_hashes(self.x.extra_sources) == self.x.source,
                'Source drift/browser errors')
        self.x.report.update(status='observed_random_confirmed_requires_root_asset_review',
                             source_hashes_stable=True, action_budget=counts)
        self.x.save()


class OptionFlow(RandomFlow):
    upgrade = True
    sources = OPTION_SOURCES
    profile = OPTION_PROFILE

    def target_before(self, slot):
        return dict(ordinary(slot, 201), option=1, option_level=1)

    def fresh_target(self, pocket):
        require(all(type(v) is int for slot in ('12', '14') for v in (pocket.get(slot) or {}).values())
                and pocket.get('12') == self.target_before(12)
                and pocket.get('14') == self.target_before(14)
                and not any(r['item'] == 319 for r in pocket.values()) and len(pocket) < 80,
                'Fresh slot14 single201 option1/level1, protected slot12 and one empty material slot required')
        return deepcopy(pocket['14'])

    def run(self):
        config = json.loads((ROOT / 'docs/evidence/t825-option-config-01.json').read_text())
        require(all(config.get(k) is True for k in ('complete', 'console_logged_out', 'source_hashes_stable')),
                'Reviewed current319 configuration required before entry')
        self.p.goto(ORIGIN + '/', wait_until='domcontentloaded')
        self.p.wait_for_function('!!window.equipmentEnchantUI && !!window.shopUI && !!window.storageUI')
        self.x.select_owned_character(2, '1707120702')
        s = self.x.wait(complete); self.epoch = s['epoch']; self.x.snapshot('fresh_entry', s)
        self.expected = assets(s['world']); self.x.report['initial_assets'] = deepcopy(self.expected)
        self.check(s)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Initial entry contains unexpected action')
        target = self.fresh_target(s['world']['inventory']['pocket'])
        require(s.get('enchant_capability') == PROFILE
                and s.get('enchant_capabilities') == {'profiles': [PROFILE, RANDOM_PROFILE, OPTION_PROFILE]},
                'Fresh complete319 capability required before material acquisition')
        self.x.report.update(protected_existing201=deepcopy(s['world']['inventory']['pocket']['12']),
            upgrade_target=deepcopy(target), random_attempt_limit=OPTION_LIMIT,
            historical_bank_reference=dict(stored_gold=4196989900,
                source='T811 saved inventory / t811-root-acceptance; historical external reference only',
                freshly_observed=False, no_bank_requests=True))
        self.snap('initial_assets', s)
        self.x.report['stage'] = 'npc77_fresh_catalog'; self.x.save()
        _, quote, row = self.open_shop(319, 'initial_quote_319', quantity=OPTION_LIMIT)
        self.close_shop()
        material = self.buy(319, quote, row, label='319_batch4')
        self.x.report['stage'] = 'option_upgrade_trials'; self.x.save()
        observed = set()
        for attempt in range(1, OPTION_LIMIT + 1):
            self.snap('upgrade_trial_' + str(attempt) + '_full_before')
            material, branch = self.enchant_random(material, target, attempt)
            observed.add(branch)
            if branch != 2: break  # Only fully confirmed original1/1 retained is eligible again.
        self.x.report.update(observed_random_branches=sorted(observed),
            missing_random_branches=sorted({1, 2, 3, 4} - observed), remaining319=deepcopy(material),
            stop_reason={1: 'target_upgraded_to_level2', 3: 'target_destroyed',
                         4: 'target_property_cleared'}.get(branch, 'four_attempt_limit'), fully_accepted=False)
        self.recover(); self.snap('final_assets'); self.x.close()
        attempts = len(self.x.report['random_attempts'])
        limits = {'/api/login': 2, '/api/characters/select': 2, '/api/logout': 2,
                  '/api/move': 24, '/api/shop/open': 2, '/api/shop/close': 2,
                  '/api/shop/buy': 1, '/api/inventory/enchant': OPTION_LIMIT, '/api/resync': 1}
        counts = {path: sum(r['path'] == path for r in self.x.report['requests']) for path in limits}
        require(all(r['path'] in limits for r in self.x.report['requests'])
                and all(counts[path] <= cap for path, cap in limits.items())
                and counts['/api/shop/buy'] == 1 and counts['/api/inventory/enchant'] == attempts
                and 1 <= attempts <= OPTION_LIMIT
                and counts['/api/shop/open'] == counts['/api/shop/close'] == 2
                and counts['/api/resync'] == 1 and self.spent == 0,
                'Finite319 lifetime budget differs; no target purchase or withdrawal allowed')
        require(not self.x.report['errors'] and source_hashes(self.x.extra_sources) == self.x.source,
                'Source drift/browser errors')
        self.x.report.update(status='observed_option_upgrade_confirmed_requires_root_asset_review',
                             source_hashes_stable=True, action_budget=counts)
        self.x.save()


WEAR_EXTRA = ('docs/tasks/T890-enchanted-equipment-flow.md',
              'docs/tasks/T819-enchanted-wear.md', 'docs/tasks/T821-character-stats.md',
              'tests/unit/test_enchanted_equipment_live_driver.py')
WEAR_CAPABILITY = dict(item=5910, required_level=5, allowed_slots=[6], ordinary=True, can_equip_type=True)


def wear_choose(pocket):
    """Unique fresh records, with no historical slots or material acquisition."""
    targets = [r for r in pocket.values() if r['item'] == 5910]
    require(len(targets) == 1, 'Exactly one existing5910 required; no acquisition/substitution')
    target = targets[0]
    require(type(target.get('slot')) is int and 0 <= target['slot'] < 80
            and all(type(v) is int for v in target.values())
            and target in (ordinary(target['slot'], 5910),
                           dict(ordinary(target['slot'], 5910), option=1, option_level=1))
            and pocket.get(str(target['slot'])) == target, 'Fresh full ordinary or1/1 single5910 required')
    if target['option'] == 1:
        return deepcopy(target), None
    materials = [r for r in pocket.values() if r['item'] == 311]
    require(len(materials) == 1, 'Unique existing311 required; never buy more')
    material = materials[0]
    require(type(material.get('slot')) is int and 0 <= material['slot'] < 80
            and all(type(v) is int for v in material.values())
            and material == ordinary(material['slot'], 311)
            and pocket.get(str(material['slot'])) == material, 'Only one existing ordinary311 permitted')
    return deepcopy(target), deepcopy(material)


def wear_assets(expected, actual, elapsed):
    """Exact non-target assets; only monotonic living-owner regen and timers."""
    normalized = deepcopy(actual)
    p, old = normalized['player'], expected['player']
    require(len(p['stats']) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in p['stats'])
            and p['hp'] == p['stats'][10] and p['max_hp'] == p['stats'][12], 'Full owner stats differ')
    for index, maximum in ((10, 12), (11, 13)):
        require(old['stats'][index] <= p['stats'][index] <= p['stats'][maximum],
                'Only bounded natural owner HP/MP increase allowed')
        p['stats'][index] = old['stats'][index]
    p['hp'] = old['hp']
    for group in ('pocket', 'equipment'):
        require(normalized['inventory'][group].keys() == expected['inventory'][group].keys(),
                'Unexpected inventory container/slot change')
        for slot, item in normalized['inventory'][group].items():
            prior = expected['inventory'][group][slot]['duration']
            duration = item['duration']
            require(type(duration) is int and (duration == prior or
                    0 < duration <= prior and prior - duration <= elapsed + 5),
                    'Unbounded timer change or expiry; stop for review')
            item['duration'] = prior
    require(normalized == expected, 'Non-target full assets changed; stop for root review')


def wear_raw(rows, epoch, kind, actor, item, pocket_slot, player):
    """Replay actual85/33B BC/own8A or8B; never infer stats from an item name."""
    import struct
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta
        from equipment import equipment_event
        require(kind in ('equip', 'unequip'), 'Unknown equipment action')
        after = None if kind == 'equip' else dict(item, slot=pocket_slot)
        worn = dict(item, slot=6) if kind == 'equip' else None
        result = dict(inventory85=[], ownerBC=[], equipment=[], ownerBD=[])
        role = deepcopy(player)
        for i, row in enumerate(rows):
            if row['epoch'] != epoch:
                continue
            b = bytes.fromhex(row['data'])
            require(b, 'Empty raw record')
            require(b[0] not in (0x66, 0x67, 0x68, 0x8e, 0x8f, 0x53),
                    'Entry/roster/full inventory changed during equipment proof')
            if b[0] == 0x85:
                require(inventory_delta(b) == (pocket_slot, after) and not result['inventory85'],
                        'Unexpected or duplicate inventory85')
                result['inventory85'].append(dict(index=i, raw=deepcopy(row)))
            elif b[:2] == b'\xbc\x03':
                require(len(b) == 33 and result['inventory85'], 'Owner BC03 must be exactly33B after85')
                stats = list(struct.unpack_from('<14H', b, 2))
                free = int.from_bytes(b[30:32], 'little')
                require(free == player['free_points'], 'Equipment cannot allocate free points')
                role.update(stats=stats, hp=stats[10], max_hp=stats[12], free_points=free, budget=b[32])
                result['ownerBC'].append(dict(index=i, raw=deepcopy(row), stats=stats[:],
                                             free_points=free, budget=b[32]))
            elif b[:2] == b'\xbd\x03':
                require(len(b) == 5 and b[2] in (10, 11), 'Unexpected owner stat delta during equipment')
                index, value = b[2], int.from_bytes(b[3:5], 'little')
                require(role['stats'][index] <= value <= role['stats'][index + 2],
                        'Only actual bounded natural HP/MP delta allowed')
                role['stats'][index] = value
                if index == 10: role['hp'] = value
                result['ownerBD'].append(dict(index=i, raw=deepcopy(row)))
            elif b[0] in (0x8a, 0x8b):
                event = equipment_event(b)
                if event['actor'] != actor:
                    continue
                require(event['opcode'] == (0x8a if kind == 'equip' else 0x8b)
                        and event['slot'] == 6 and event['item'] == worn and event['reason'] in (None, 0)
                        and result['inventory85'] and result['ownerBC'] and not result['equipment'],
                        'Missing ordered85/BC or wrong own equipment receipt')
                role['appearance'] = event['appearance']
                result['equipment'].append(dict(index=i, raw=deepcopy(row), parsed=event))
        require(result['inventory85'] and result['ownerBC'] and result['equipment'],
                'Actual ordered85/33B BC/own8A or8B proof required')
        result['player_after_raw'] = role
        result['all14_differences'] = [dict(index=i, before=a, after=b) for i, (a, b) in
                                      enumerate(zip(player['stats'], role['stats'])) if a != b]
        result['root_stat_review_required'] = True
        return result
    finally:
        sys.path.pop(0)


class WearFlow(RandomFlow):
    """One finite existing-material flow; all transport/cleanup stays shared."""
    def __init__(self, session, raw):
        super().__init__(session, raw)
        self.started = time.monotonic()
        self.deadline = self.started + 600
        self.claimed = set()

    def claim(self, opcode):
        require(time.monotonic() < self.deadline and opcode in (195, 136, 137)
                and opcode not in self.claimed, '600s/oneC3/one88/one89 hard budget exceeded')
        self.claimed.add(opcode)  # Reserve before dispatch, even if response is unknown.

    def target_before(self, slot):
        return ordinary(slot, 5910)

    def target_slot_allowed(self, slot):
        return type(slot) is int and 0 <= slot < 80

    def check_random_preview(self, text):
        require('随机' in text and '失败时装备保持原样' in text and '材料仍消耗' in text
                and '永久销毁' not in text, 'Rank0 preview must disclose retained failure and material consumption')

    def postimage(self, target, branch):
        require(type(branch) is int and branch in (1, 2), 'Rank0 only success or retained failure; never retry')
        return dict(target, option=1, option_level=1) if branch == 1 else deepcopy(target)

    def enchant_random(self, material, target, attempt):
        require(attempt == 1 and wear_choose(self.check(self.x.state())['world']['inventory']['pocket'])
                == (target, material), 'One freshly located existing311/5910 required')
        self.claim(195)
        return super().enchant_random(material, target, attempt)

    def check(self, s, _moves=0):
        require(time.monotonic() < self.deadline and complete(s) and s['epoch'] == self.epoch
                and not self.x.report['errors'], 'Complete same-entry owner within600s required')
        w, p = s['world'], s['world']['player']
        require(w['map'] == '057' and p['name'] == '1707120702' and p['type'] == 0
                and p['level'] >= 5 and p['hp'] > 0 and p.get('status', 0) == 0
                and len(w['pets']) == 6 and all(r['storage'] == 1 for r in w['pets'].values())
                and w.get('synthesis_techniques_complete') is True and not s.get('pending')
                and not w.get('pickup_pending') and not w['combat']['target']
                and len(s['latest']) == 1 and s['latest'][0]['slot'] == 0
                and s['latest'][0].get('position_valid') is True
                and s['latest'][0]['cell'] == s['latest'][0]['target']
                and not s['latest'][0].get('position_requires_resync'),
                'Peaceful stationary same owned character and six pocket pets required')
        require(s['shop_session']['catalog'] is None and s['storage_session']['closed']
                and s['npc_session']['dialog'] is None, 'No NPC/service interactions permitted')
        if self.expected is not None:
            wear_assets(self.expected, assets(w), time.monotonic() - self.started)
        return s

    def equipment(self, kind):
        s = self.check(self.x.state()); inv = s['world']['inventory']
        require(s.get('equipment_capabilities', {}).get('items', {}).get('5910') == WEAR_CAPABILITY,
                'Fresh exact5910 equipment capability required')
        if kind == 'equip':
            item, material = wear_choose(inv['pocket'])
            require(material is None and item['option'] == item['option_level'] == 1 and not inv['equipment'],
                    'Only confirmed1/1 into empty equipment6 permitted')
            destination = item['slot']
        else:
            require(kind == 'unequip' and set(inv['equipment']) == {'6'}, 'Only current equipment6 permitted')
            item = deepcopy(inv['equipment']['6'])
            require(item == dict(ordinary(6, 5910), option=1, option_level=1), 'Current full1/1 record required')
            destination = next((i for i in range(80) if str(i) not in inv['pocket']), None)
            require(destination is not None, 'Fresh first empty pocket required')
        self.x.panel('bag')
        def preview():
            self.p.locator('#equipment-source' if kind == 'equip' else '#equipment-worn').select_option(str(item['slot']))
            require('附加 1/1' in self.p.locator('#equipment-preview').inner_text(), 'Full1/1 normal preview required')
        self.cancel(kind, preview, '#equipment-cancel'); preview()
        before = self.snap('before_' + kind); self.claim(136 if kind == 'equip' else 137)
        body = dict(epoch=self.epoch, equipment_slot=6, expected_item=item)
        if kind == 'equip': body['pocket_slot'] = item['slot']
        offset = self.raw.stat().st_size
        self.x.click('#equipment-confirm', '/api/equipment/' + kind, body, fresh=True)
        s, op = self.result('equipment_operation', before, 136 if kind == 'equip' else 137, kind + '_result')
        required = dict(kind=kind, epoch=self.epoch, actor=before['world']['player']['entity_id'],
                        pocket_slot=destination, equipment_slot=6, item=item, assets_status='assets_confirmed',
                        inventory_observed=True, equipment_observed=True, assets_confirmed=True, stats_observed=True)
        require(all(type(op.get(k)) is type(v) and op[k] == v for k, v in required.items()), 'Attributed equipment receipt differs')
        proof = wear_raw(raw_rows(self.raw, offset, self.epoch), self.epoch, kind,
                         required['actor'], item, destination, before['world']['player'])
        self.x.report.setdefault('raw_proofs', {})[kind] = proof; self.x.save()
        actual_player = s['world']['player']; raw_player = proof['player_after_raw']
        # Snapshot may be after another natural HP/MP tick; protect every nonvital stat.
        for i in range(14):
            require(raw_player['stats'][i] <= actual_player['stats'][i] <= actual_player['stats'][i + 2]
                    if i in (10, 11) else raw_player['stats'][i] == actual_player['stats'][i],
                    'Snapshot stats not backed by actual equipment BC')
        require(all(actual_player[k] == raw_player[k] for k in ('appearance', 'max_hp', 'free_points', 'budget')),
                'Snapshot equipment role not backed by raw BC/8A/8B')
        if kind == 'unequip':
            initial = getattr(self, 'unworn_player', self.x.report['initial_assets']['player'])
            require(all(actual_player['stats'][i] == initial['stats'][i] for i in range(14) if i not in (10, 11))
                    and actual_player['appearance'] == initial['appearance'], 'Unequip did not restore original nonvital stats/appearance')
        candidate = deepcopy(self.expected)
        if kind == 'equip':
            del candidate['inventory']['pocket'][str(item['slot'])]
            candidate['inventory']['equipment']['6'] = dict(item, slot=6)
        else:
            del candidate['inventory']['equipment']['6']
            candidate['inventory']['pocket'][str(destination)] = dict(item, slot=destination)
        for key in ('stats', 'hp', 'max_hp', 'appearance', 'free_points'):
            candidate['player'][key] = deepcopy(raw_player[key])
        wear_assets(candidate, assets(s['world']), time.monotonic() - self.started)
        self.expected = candidate
        self.snap(kind + '_confirmed', s)
        self.p.wait_for_function('id => equipmentUI.operation?.request_id === id && equipmentUI.operation.status === "confirmed" && !equipmentUI.busy', arg=op['request_id'])
        self.x.shot(kind + '_confirmed')

    def run(self):
        self.p.goto(ORIGIN + '/', wait_until='domcontentloaded')
        self.p.wait_for_function('!!window.equipmentEnchantUI && !!window.equipmentUI')
        self.x.select_owned_character(2, '1707120702')
        s = self.x.wait(complete); self.epoch = s['epoch']; self.x.snapshot('fresh_entry', s)
        self.expected = assets(s['world']); self.x.report['initial_assets'] = deepcopy(self.expected)
        self.check(s)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1} and not s['world']['inventory']['equipment']
                and s.get('equipment_capabilities', {}).get('items', {}).get('5910') == WEAR_CAPABILITY,
                'Fresh no-equipment entry,5910 capability and only64/69 required')
        target, material = wear_choose(s['world']['inventory']['pocket'])
        self.x.report.update(mode='wear5910', wear_completed=False, fresh_target=target, fresh_material=material, fully_accepted=False,
                             stat_attribution_requires_root_review=True)
        self.snap('initial_assets', s)
        branch = None
        if material is not None:
            _, branch = self.enchant_random(material, target, 1)
        success = material is None or branch == 1
        if success:
            self.equipment('equip'); self.equipment('unequip')
        self.x.report.update(enchant_skipped=material is None, enchant_branch=branch, wear_completed=success,
                             enchanted_wear_observed=success,
                             stop_reason='completed_one_wear_cycle' if success else 'rank0_failure_retained_no_retry')
        self.recover(); self.snap('final_assets'); self.x.close()
        expected_paths = ['/api/login', '/api/characters/select']
        if material is not None: expected_paths += ['/api/inventory/enchant']
        if success: expected_paths += ['/api/equipment/equip', '/api/equipment/unequip']
        expected_paths += ['/api/resync', '/api/logout', '/api/login', '/api/characters/select', '/api/logout']
        require([r['path'] for r in self.x.report['requests']] == expected_paths,
                'Lifetime exact action sequence differs; no extra purchase/move/interaction permitted')
        require(time.monotonic() < self.deadline and not self.x.report['errors']
                and source_hashes(self.x.extra_sources) == self.x.source, '600s deadline/source drift/browser errors')
        self.x.report.update(status='observed_enchanted_wear_requires_root_asset_review' if success else
                             'observed_rank0_failure_retained_requires_root_asset_review',
                             source_hashes_stable=True, action_budget={p: expected_paths.count(p) for p in set(expected_paths)})
        self.x.save()


def worn_resume_source(path):
    """Validate a completed equip before a driver-only stop; never repeat it."""
    raw = path.read_bytes(); report = json.loads(raw)
    require(report['mode'] == 'wear5910' and report['status'] == 'failed'
            and report['failure'] == dict(type='AssertionError', message='Equipment cannot allocate basic stats/free points')
            and report['actual_game_server'] is True and report['synthetic_events'] is False
            and report['ended_offline'] is True and report['normal_close_verified'] is True
            and not report['errors'], 'Only reviewed completed-equip driver stop may resume')
    packets = (path.parent / 'packets.ndjson').read_bytes()
    require(hashlib.sha256(packets).hexdigest() == report['raw_sha256'], 'Prior packet archive changed')
    require([r['path'] for r in report['requests']] == ['/api/login', '/api/characters/select',
            '/api/inventory/enchant', '/api/equipment/equip', '/api/logout'], 'Prior exact one enchant/equip sequence')
    states = {s['step']: s['state'] for s in report['steps']}
    require(len(states) == len(report['steps']), 'Unique prior states required')
    before, after = states['before_equip'], states['failed_current']
    item = report['receipts']['equip_result']['item']
    require(item == dict(ordinary(item['slot'], 5910), option=1, option_level=1)
            and report['receipts']['equip_result']['status'] == 'confirmed'
            and report['receipts']['random_1_result']['observed']['result']['result'] == 1
            and after['world']['inventory']['equipment'] == {'6': dict(item, slot=6)}
            and not any(r['item'] in (5910, 311) for r in after['world']['inventory']['pocket'].values()),
            'Prior actual success and full worn item required')
    # Root reviews complete original85/BC/8A and assets separately; no report rewrite.
    return report, states, hashlib.sha256(raw).hexdigest()


class FinishWornFlow(WearFlow):
    def claim(self, opcode):
        require(opcode == 137, 'Finish mode permits only one89; no enchant or equip replay')
        super().claim(opcode)

    def run(self):
        prior, states, digest = worn_resume_source(self.resume_source)
        self.p.goto(ORIGIN + '/', wait_until='domcontentloaded')
        self.p.wait_for_function('!!window.equipmentUI')
        self.x.select_owned_character(2, '1707120702')
        s = self.x.wait(complete); self.epoch = s['epoch']; self.x.snapshot('fresh_entry', s)
        self.expected = assets(s['world'])
        wear_assets(assets(states['failed_current']['world']), self.expected, 600)
        self.unworn_player = deepcopy(prior['initial_assets']['player'])
        self.x.report.update(mode='finish_worn5910', initial_assets=deepcopy(self.expected),
            resume_source_report=str(self.resume_source.relative_to(ROOT)), resume_source_report_sha256=digest,
            resume_source_raw_sha256=prior['raw_sha256'], enchant_skipped=True, enchant_branch=None,
            wear_completed=False, fully_accepted=False, stat_attribution_requires_root_review=True)
        self.check(s)
        require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Fresh finish entry only64/69')
        self.snap('initial_assets', s)
        self.equipment('unequip')
        self.x.report.update(wear_completed=True, stop_reason='finished_prior_confirmed_equip_once')
        self.recover(); self.snap('final_assets'); self.x.close()
        require([r['path'] for r in self.x.report['requests']] == ['/api/login', '/api/characters/select',
            '/api/equipment/unequip', '/api/resync', '/api/logout', '/api/login', '/api/characters/select', '/api/logout'],
            'Finish sequence must never replay C3 or88')
        require(time.monotonic() < self.deadline and not self.x.report['errors']
                and source_hashes(self.x.extra_sources) == self.x.source
                and hashlib.sha256(self.resume_source.read_bytes()).hexdigest() == digest,
                'Finish source/deadline/browser drift')
        self.x.report.update(status='observed_finished_worn_requires_root_asset_review', source_hashes_stable=True)
        self.x.save()


def wear_self_check():
    import unittest
    import importlib.util
    path = ROOT / 'tests/unit/test_enchanted_equipment_live_driver.py'
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location('t890_offline_checks', path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(module))
        require(result.wasSuccessful(), 'T890 pure driver checks failed')
    finally:
        sys.path.pop(0)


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


def random_self_check():
    """Offline falsification only; synthetic rows never enter the live transport."""
    import struct
    for item, quantity in ((201, 1), (311, RANDOM_LIMIT)):
        resource, _, price = RANDOM_SOURCES[item]
        c = dict(npc=1, resource=resource, mode=0, tax_ratio=100,
                 items=[dict(kind=2, resource=item, slot=0, base_price=price)])
        q, _ = reviewed_quote(c, item, random=True, quantity=quantity)
        require(q['total'] == price * quantity and q['quantity'] == quantity, 'Finite random quote differs')
        for changed in (dict(c, tax_ratio=50), dict(c, items=[]),
                        dict(c, items=[dict(c['items'][0], base_price=price + 1)]),
                        dict(c, items=c['items'] * 2)):
            try: reviewed_quote(changed, item, random=True, quantity=quantity)
            except AssertionError: pass
            else: raise AssertionError('Changed/ambiguous random quote accepted')
        raw = bytes((0x9c, 1, 0, 100, 1)) + struct.pack('<BII', 2, item, price)
        require(raw_proofs([{'data': raw.hex()}], catalog=c)['catalog9C'], 'Current9C evidence missing')
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from equipment_enchant import EquipmentEnchant
        from shop_purchase import OrdinaryPurchase
        target = ordinary(14, 201); material = dict(ordinary(13, 311), count=6)
        protected = dict(ordinary(12, 201), option=1, option_level=1)
        for branch in (1, 2, 3):
            op = EquipmentEnchant('offline-random-' + str(branch), 13, material, 14, target)
            after = {1: dict(target, option=1, option_level=1), 2: target, 3: None}[branch]
            remaining = dict(material, count=5)
            pocket = {'12': protected, '13': material, '14': target}
            if branch == 3:
                del pocket['14']; require(op.observe(pocket, slot=14) is None, 'Pre-C4 deletion cannot confirm')
            pocket['13'] = remaining; require(op.observe(pocket, slot=13) is None, 'Material85 alone cannot confirm')
            receipt = dict(result=branch, target_slot=14 if branch == 1 else None)
            status = op.observe_result(pocket, receipt)
            if branch == 3: require(status == 'confirmed', 'Actual pre-C4 target deletion is valid evidence')
            else:
                require(status is None, 'Target85 required even for unchanged failure')
                pocket['14'] = after
                require(op.observe(pocket, slot=14) == 'confirmed', 'Complete random evidence must confirm')
            require(op.public()['expected_after'] == dict(material=remaining, target=after), 'Branch postimage differs')
            def delta(slot, record):
                return bytes((0x85, slot, 0)) if record is None else bytes((0x85, slot, 1)) + struct.pack(
                    '<HHBBIBB', *(record[k] for k in ('item', 'count', *FIELDS)))
            c4 = bytes((0xc4, 1, 0, 14)) if branch == 1 else bytes((0xc4, branch, 0))
            rows = [{'data': b.hex()} for b in (delta(13, remaining), c4, delta(14, after))]
            proof = raw_proofs(rows, slots={13: remaining, 14: after}, target=14, branch=branch)
            require(all(proof.values()), 'Random raw branch evidence differs')
            if branch == 3:
                duplicate = raw_proofs([rows[2], *rows], slots={13: remaining, 14: None}, target=14, branch=3)
                require(all(duplicate.values()) and len(duplicate['slot85_14']) == 2,
                        'Original duplicate target deletion85 must remain valid evidence')
            require(not raw_proofs(rows[:2], slots={14: after})['slot85_14'], 'Missing target85 cannot be fabricated')
            require(not raw_proofs(rows[::2], target=14, branch=branch)['enchantC4'], 'Missing C4 cannot be fabricated')
        profile = dict(profile_id='ordinary-311-v1', item=311, max_count=999, generation='ordinary-zero-v1',
                       expected_new_fields=dict.fromkeys(FIELDS, 0))
        buy = OrdinaryPurchase('offline-zero-six', {'12': protected}, 783712, 0,
                               profile=profile, quantity=6, unit_price=0)
        require(buy.observe_gold(783712, 1) is None, 'Same-value BE alone cannot confirm zero-price purchase')
        require(buy.observe_inventory({'12': protected, '0': dict(ordinary(0, 311), count=6)}, 0, 2) == 'confirmed',
                'Exact six-material85 and same-valueBE must confirm')
    finally: sys.path.pop(0)
    print('T811 offline fresh quote, zero-price batch6, three random branches and missing-receipt checks passed')


def option_self_check():
    """Pure319 quote/target/branch checks; no transport, credentials or browser."""
    import struct
    flow = object.__new__(OptionFlow)
    old = object.__new__(RandomFlow)
    target = flow.target_before(14); protected = flow.target_before(12)
    pocket = {'12': protected, '14': target, '13': ordinary(13, 311)}
    require(flow.fresh_target(pocket) == target, 'Existing311 may remain protected; never consume it')
    for changed in ({'12': protected}, {'14': target},
                    dict(pocket, **{'14': dict(target, option_level=2)}),
                    dict(pocket, **{'14': ordinary(14, 201)}),
                    dict(pocket, **{'14': dict(target, count=2)}),
                    dict(pocket, **{'14': dict(target, count=True)}),
                    dict(pocket, **{'15': ordinary(15, 319)})):
        try: flow.fresh_target(changed)
        except AssertionError: pass
        else: raise AssertionError('Unreviewed fresh target/material accepted')
    catalog = dict(npc=1, resource=77, mode=0, tax_ratio=100,
                   items=[dict(kind=2, resource=319, slot=0, base_price=0)])
    quote, _ = reviewed_quote(catalog, 319, random=True, upgrade=True, quantity=OPTION_LIMIT)
    require(quote['quantity'] == 4 and quote['total'] == 0, 'Exactly four zero-price319 required')
    for changed in (dict(catalog, tax_ratio=True), dict(catalog, tax_ratio=50), dict(catalog, items=[]),
                    dict(catalog, items=catalog['items'] * 2),
                    dict(catalog, items=[dict(catalog['items'][0], base_price=1)])):
        try: reviewed_quote(changed, 319, random=True, upgrade=True, quantity=OPTION_LIMIT)
        except AssertionError: pass
        else: raise AssertionError('Unreviewed319 quote accepted')
    for quantity in (True, 0, 1, 2, 3, 5, 999):
        try: reviewed_quote(catalog, 319, random=True, upgrade=True, quantity=quantity)
        except AssertionError: pass
        else: raise AssertionError('Unreviewed319 batch size accepted')
    catalog_raw = bytes((0x9c, 1, 0, 100, 1)) + struct.pack('<BII', 2, 319, 0)
    require(raw_proofs([dict(data=catalog_raw.hex())], catalog=catalog)['catalog9C'], '319 current9C needed')
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from equipment_enchant import EquipmentEnchant
        from shop_purchase import OrdinaryPurchase
        from enchant_profiles import enchant_capability
        require(enchant_capability(319) == OPTION_PROFILE, 'Reviewed319 profile differs')
        def delta(slot, record):
            return bytes((0x85, slot, 0)) if record is None else bytes((0x85, slot, 1)) + struct.pack(
                '<HHBBIBB', *(record[k] for k in ('item', 'count', *FIELDS)))
        for count in (4, 1):
            material = dict(ordinary(18, 319), count=count)
            for branch in (1, 2, 3, 4):
                op = EquipmentEnchant('offline-upgrade-' + str(count) + '-' + str(branch), 18, material, 14, target)
                after = flow.postimage(target, branch)
                require(after == {1: dict(target, option_level=2), 2: target, 3: None,
                                  4: dict(target, option=0, option_level=0)}[branch], 'Exact319 postimage differs')
                remaining = dict(material, count=count-1) if count > 1 else None
                current = {'12': protected, '14': target, '18': material}
                if remaining is None: del current['18']
                else: current['18'] = remaining
                require(op.observe(current, slot=18) is None, 'Material85 cannot confirm')
                receipt = dict(result=branch, target_slot=14 if branch == 1 else None)
                require(op.observe_result(current, receipt) is None, 'Actual target85 required even for retained1/1')
                if after is None: del current['14']
                else: current['14'] = after
                require(op.observe(current, slot=14) == 'confirmed', 'All319 proofs must confirm')
                require(current['12'] == protected and op.public()['expected_after'] == dict(material=remaining, target=after),
                        '319 receipt/postimage or protected old201 changed')
                c4 = bytes((0xc4, 1, 0, 14)) if branch == 1 else bytes((0xc4, branch, 0))
                rows = [dict(data=b.hex()) for b in (delta(18, remaining), c4, delta(14, after))]
                require(all(raw_proofs(rows, slots={18: remaining, 14: after}, target=14, branch=branch).values()),
                        'Exact319 three raw proofs required')
                require(not raw_proofs(rows[:2], slots={14: after})['slot85_14'], 'Missing target85 cannot confirm')
                require(not raw_proofs(rows[::2], target=14, branch=branch)['enchantC4'], 'Missing C4 cannot confirm')
                if branch == 3:
                    early = EquipmentEnchant('offline-early-delete-' + str(count), 18, material, 14, target)
                    before = {'12': protected, '18': material}
                    require(early.observe(before, slot=14) is None, 'Early deletion alone cannot confirm')
                    require(early.observe(current, slot=18) is None, 'Early two85 cannot confirm')
                    require(early.observe_result(current, receipt) == 'confirmed', 'Early deletion must be preserved')
                    proof = raw_proofs([rows[2], *rows], slots={14: None}, target=14, branch=3)
                    require(len(proof['slot85_14']) == 2 and proof['enchantC4'], 'Duplicate deletion raw proof preserved')
                if branch == 4:
                    require(not raw_proofs([dict(data=(c4+b'\x0e').hex())], target=14, branch=4)['enchantC4'],
                            'Result4 must be exact three bytes without target')
        for invalid in (0, 5, True):
            try: flow.postimage(target, invalid)
            except AssertionError: pass
            else: raise AssertionError('Unconfirmed/unknown319 branch accepted')
        try: old.postimage(ordinary(14, 201), 4)
        except AssertionError: pass
        else: raise AssertionError('Old311 accepted319 result4')
        profile = dict(profile_id='ordinary-319-v1', item=319, max_count=999, generation='ordinary-zero-v1',
                       expected_new_fields=dict.fromkeys(FIELDS, 0))
        buy = OrdinaryPurchase('offline-zero-four', pocket, 771212, 0,
                               profile=profile, quantity=4, unit_price=0)
        require(buy.observe_gold(771212, 1) is None, 'Same-valueBE cannot alone confirm319 purchase')
        new = dict(pocket, **{'0': dict(ordinary(0, 319), count=4)})
        require(buy.observe_inventory(new, 0, 2) == 'confirmed', 'Four319 actual85 plus unchangedBE required')
    finally: sys.path.pop(0)
    print('T828 offline fresh slot14, zero-price batch4, four319 branches, raw proofs and missing-evidence checks passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-check', action='store_true')
    parser.add_argument('--execute', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--material311', action='store_true', help='T811: buy six311 once; at most six independent new201 trials; never withdraw')
    mode.add_argument('--material319', action='store_true', help='T828: buy four319 once; at most four attempts on fresh slot14 option1/level1; never withdraw')
    mode.add_argument('--wear5910', action='store_true', help='T890: one existing311 at most, then one5910 equip/unequip; no acquisition')
    mode.add_argument('--finish-worn5910', action='store_true', help='T891: only one unequip after reviewed completed-equip driver stop')
    parser.add_argument('--resume-report', type=__import__('pathlib').Path)
    parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args()
    if args.self_check:
        require(not args.execute and not args.output and not args.gateway_pid, 'Self-check cannot execute')
        self_check()
        if args.material311: random_self_check()
        if args.material319: option_self_check()
        if args.wear5910 or args.finish_worn5910: wear_self_check()
        return 0
    require(args.execute and args.gateway_pid and args.gateway_pid > 0 and args.output,
            'Explicit root-owned execution/output/PID required')
    require(bool(args.resume_report) == args.finish_worn5910, 'Resume report only for finish mode')
    if args.finish_worn5910:
        args.resume_report = args.resume_report.resolve()
        require(args.resume_report.is_relative_to(ROOT / 'var'), 'Owned local prior report required')
        worn_resume_source(args.resume_report)
    wear_mode = args.wear5910 or args.finish_worn5910
    out = (ROOT / args.output).resolve()
    prefix = 't891-finish-worn-actual' if args.finish_worn5910 else 't890-enchanted-equipment-actual' if args.wear5910 else 't828-option-upgrade-actual' if args.material319 else 't811-random-enchant-actual' if args.material311 else 't800-enchant-actual'
    require(out.parent == ROOT / 'var' and out.name.startswith(prefix), 'Fresh dedicated output required')
    out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, ended_offline=False,
        gateway_pid_attested=args.gateway_pid, source_commit=subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        limits=['Only fixed875/ordinary201; no wearability/random/refusal/partial-cut claim.',
                'Current bank catalog summaries preserved; no stored item/pet detail reads.',
                'Root must review full snapshots/raw proof and perform selected SQL separately.',
                'PID/exclusivity attested; driver never controls gateway/credentials/processes.'])
    if args.material311:
        report['limits'] = [
            'Only311/new ordinary201; at most six independent server-random C3; no probability changes.',
            'NPC77 service is established only by fresh exact9C; absence may block acquisition.',
            'No withdrawal or bank opening; bank reference is historical, not current total-wealth evidence.',
            'All observed results require three raw proofs; missing branches remain acceptance debt.',
            'Root reviews full assets/screenshots/raw and any selected SQL; no Windows/refusal/partial-cut claim.']
    if args.material319:
        report['limits'] = [
            'Only319/fresh slot14 ordinary201 option1/level1; buy four materials once; at most four C3.',
            'Only retained1/1 may continue; success1/2, clearing0/0 or destruction immediately ends trials.',
            'Fresh exact NPC77 zero-price9C required; no target purchase,311 preparation, bank or withdrawal.',
            'All confirmed outcomes require three raw proofs; missing branches remain acceptance debt.',
            'Bank reference is historical only; root reviews full assets/raw/recovery/save; no Windows/refusal claim.']
    if wear_mode:
        report.update(mode='wear5910', wear_completed=False)
        report['limits'] = [
            'Only fresh existing5910 and at most one existing311; 600 seconds, oneC3/one88/one89.',
            'Already1/1 skips C3; result2 consumes material and retains target, without wear or retry.',
            'All14 stats come from actual33B BC; full differences require independent root review.',
            'No bank, purchase, movement, foreign interaction, probability, refusal or partial-cut claim.',
            'Normal completed recovery and relogin only; no SQL/Windows or full acceptance claim.']
        if args.finish_worn5910:
            report['limits'][0] = 'Only one89 from fresh worn5910 after reviewed prior success; no C3/88 replay.'
    raw = ROOT / 'var/transition-packets.ndjson'; require(raw.is_file(), 'Existing root packet trace required')
    offset = raw.stat().st_size
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width': 1440, 'height': 1100}), out, report,
                         extra_sources=EXTRA + (WEAR_EXTRA if wear_mode else OPTION_EXTRA if args.material319 else RANDOM_EXTRA if args.material311 else ()))
        flow = (FinishWornFlow if args.finish_worn5910 else WearFlow if args.wear5910 else OptionFlow if args.material319 else RandomFlow if args.material311 else Flow)(x, raw)
        if args.finish_worn5910: flow.resume_source = args.resume_report
        try: flow.run()
        except Exception as e:
            report.update(status='failed', failure=dict(type=type(e).__name__, message=str(e)[:200] if type(e) is AssertionError else ''))
            try:
                s = x.snapshot('failed_current')
                if args.material311 or args.material319 or wear_mode: x.shot('failed_current')
                if (args.material311 or args.material319) and report.get('stage') == 'npc77_fresh_catalog' and not any(
                        r['path'] == '/api/shop/buy' for r in report['requests']):
                    flow.check(s)
                    report.update(stop_classification='stopped_before_material_acquisition_requires_root_review',
                                  full_original_assets_preserved=True, product_defect_claimed=False)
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

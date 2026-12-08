"""T379 root-only normal UI: one NPC90 sale, reload/read recovery, owned close.

Import/help/digest/tests are offline. No retries, movement, fault injection,
SQL, process control, credential files or earlier asset operations. Root must
independently attest the live PID/cwd and loaded commit before executing.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('t379_reentry', ROOT/'tests/browser/test_pet_management_reentry_live.py')
history = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(history)
management = history.management
base, observe, reward, reentry = history.base, history.observe, history.reward, history.reentry
selection, creation, helper = history.selection, history.creation, history.helper
require, digest, copy, safe_error, ORIGIN = history.require, history.digest, history.copy, history.safe_error, history.ORIGIN
OPEN, SELL = '/api/shop/sell/open', '/api/shop/sell/one'
OWN = ('tools/check_shop_sale_live.py', 'tests/unit/test_shop_sale_live_driver.py', 'docs/tasks/T379-sale-live.md')
PRODUCTION = {'gateway/shop_sale.py', 'gateway/shop_sale_price.py', 'gateway/shop_sale_session.py',
              'gateway/standalone.py', 'web/index.html', 'web/shop-sale-ui.js', 'web/live-connection.js'}
REQUIRED_STATIC = {'/', '/shop-sale-ui.js', '/live-connection.js', '/world-player.js', '/shop-ui.js'}
QUOTE = dict(item=5904, quantity=1, base_price=550, sell_ratio=50, revenue=275)
OPERATION_SHA = management.OPERATION_SHA


def hashes():
    result = history.hashes()
    for name in (*OWN, 'docs/tasks/T373-pet-reentry-timer.md'):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name, 128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen source changed')


def tool_tree_sources(source, head):
    result = history.tool_tree_sources(source, head)
    require(set(OWN) | PRODUCTION <= result.keys(), 'Frozen tree lacks sale integration')
    return result


def parsed_assets(public):
    """Cross-entry functional comparison; original bytes remain in the report.

    T373: wire96..99 is not a functional client asset. Reparse the complete
    actual packet first; omit raw/provenance/session metadata only from this
    historical comparison, never from the same-entry transaction baseline.
    """
    management.ordinary_public(public)
    value = copy(public)
    value.pop('epoch'); value['player'].pop('entity_id')
    require(set(value['pets']) == {f'1:{s}' for s in (0, 2, 3, 4, 5, 19)}, 'Six fixed pockets required')
    generations = set()
    for key, row in value['pets'].items():
        raw = management.packet_row(row)
        require(raw[:2] == bytes((1, row['slot'])) and key == f"1:{row['slot']}"
                and row['generation'] not in generations, 'Current pet address/generation differs')
        generations.add(row['generation'])
        for field in ('experience','base_experience','next_experience'):row.pop(field,None)
        for field in ('generation', 'origin', 'record_hex', 'raw_hash', 'projection_revision', 'provenance', 'stats_current'):
            row.pop(field)
    return value


def compare_history(prior, current):
    require(current['epoch'] > prior['epoch'], 'New entry must follow fixed T359')
    require(digest(parsed_assets(prior)) == digest(parsed_assets(current)), 'Historical functional assets differ')
    differences = {}
    for key, old in prior['pets'].items():
        a, b = management.packet_row(old), management.packet_row(current['pets'][key])
        require(a[37:61] == b[37:61], 'Historical pet growth bytes differ')
        differences[key] = dict(before_sha256=hashlib.sha256(a).hexdigest(), after_sha256=hashlib.sha256(b).hexdigest(),
                                changed_offsets=[i for i in range(120) if a[i] != b[i]])
    return dict(parsed_functional_assets_match=True, raw_comparison= differences,
                historical_raw_equality_required=False, wire96_functional_asset=False,
                basis='docs/tasks/T373-pet-reentry-timer.md', same_entry_raw_exclusions=[],
                database_persistence_verified=False, permanent_pet_identity_inferred=False)


def current_assets(state, epoch):
    base.owner(state, epoch)
    value = reward.public_snapshot(state)
    require(state.get('connected') is True and state.get('transport', {}).get('zone_connections') == 1,
            'One owned Zone required')
    require(value['map'] == '057' and value['player']['cell'] == [107, 108]
            and value['player']['level'] == 1 and value['player']['hp'] == value['player']['max_hp'] == 16,
            'Fixed character position/health differs')
    for row in value['pets'].values():
        management.packet_row(row)
    return value


def compare_assets(before, after, *, submitted=False, confirmed=False):
    """All public fields and all 720 raw pet bytes stay exact within this entry."""
    expected = copy(before)
    require(not confirmed or submitted, 'Confirmation needs submitted sale')
    if submitted:
        pocket = after['inventory']['pocket']
        require(after['player']['gold'] in (0, 275), 'Unexpected balance')
        if '3' not in pocket:
            del expected['inventory']['pocket']['3']
        require(after['player']['gold'] == 0 or '3' not in pocket, 'BE before source removal')
        expected['player']['gold'] = after['player']['gold']
    if confirmed:
        require('3' not in after['inventory']['pocket'] and after['player']['gold'] == 275,
                'Exact sale final assets absent')
    require(digest(expected) == digest(after), 'Same-entry complete assets differ')


def target(state):
    rows = [(k, n) for k, n in base.visible_npcs(state) if n.get('resource') == 90]
    require(len(rows) == 1, 'Unique visible NPC90 required; no navigation fallback')
    key, n = rows[0]
    require(type(n.get('id')) is int and 0 <= n['id'] <= 63 and key == n.get('key') == f"5:{n['id']}"
            and n.get('cell') == [100, 104] and base.near(state, n), 'NPC90 identity/range differs')
    return dict(key=key, id=n['id'], resource=90, cell=copy(n['cell']))


def offer(state, npc, open_id):
    flow = state.get('shop_sale_session')
    require(type(flow) is dict and flow.get('pending') is None and flow.get('uncertain') is False,
            'Sale service unresolved')
    value = flow.get('offer')
    require(type(value) is dict and set(value) == {'request_id', 'npc', 'resource', 'revision', 'mode', 'sell_type', 'sell_ratio', 'quotes'}
            and value['request_id'] == open_id and value['npc'] == npc['id'] and value['resource'] == 90
            and type(value['revision']) is int and value['revision'] > 0 and value['mode'] == 1
            and value['sell_type'] == 2 and value['sell_ratio'] == 50, 'Current mode1 9C offer differs')
    require(type(value['quotes']) is list and len(value['quotes']) <= 7
            and [q for q in value['quotes'] if q.get('item') == 5904] == [QUOTE], 'Exact current 275GP quote absent')
    return copy(value)


def intent(path, body, epoch, npc, baseline, service=None):
    require(type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', body['request_id'])
            and body['request_id'] != base.REWARD_ID, 'Fresh request ID required')
    expected = dict(epoch=epoch, request_id=body['request_id'], npc_key=npc['key'], expected_resource=90)
    if path == SELL:
        require(service is not None and body['request_id'] != service['request_id'], 'Fresh sale/service IDs required')
        expected.update(service_request_id=service['request_id'], revision=service['revision'], item_slot=3,
                        expected_item=baseline['inventory']['pocket']['3'], expected_gold=0, expected_quote=QUOTE)
    require(path in (OPEN, SELL) and digest(body) == digest(expected), 'Exact sale intent differs')
    return copy(expected)


def audit(state, *, opened=False, sold=False, selected=True, complete=False):
    counts = selection.counters(state)
    for op, used in ((155, opened), (158, sold)):
        count = counts.get(f'zone:send:{op}', 0)
        require(count <= int(used) and (not complete or count == int(used)), 'Single sale/service wire budget differs')
    reentry.audit_packets(dict(state, packet_counts={k:v for k,v in counts.items()
        if k not in ('zone:send:155', 'zone:send:158')}), selected=selected, complete=complete)
    for op, maximum in ((102, 1), (103, 6), (104, 1), (156, int(opened)), (133, int(sold))):
        require(counts.get(f'zone:receive:{op}', 0) <= maximum, 'Unexpected entry/service/inventory packet')
    require(all(counts.get(f'zone:receive:{op}', 0) == 0 for op in (143, 144, 142, 83, 145, 164)),
            'Unexpected pet operation')
    if complete and selected:
        require(all(counts.get(f'zone:receive:{op}', 0) == n for op, n in ((102, 1), (103, 6), (104, 1))),
                'Complete actual entry packets required')
    return counts


def confirmation(state, before, body, service, counts_before):
    after = current_assets(state, before['epoch'])
    compare_assets(before, after, submitted=True, confirmed=True)
    expected = dict(kind='shop_sell_one', request_id=body['request_id'], epoch=before['epoch'], item_slot=3,
        item=5904, quantity=1, item_count_before=1, offer={k:service[k] for k in ('npc','mode','sell_type','sell_ratio')},
        base_price=550, revenue=275, gold_before=0, expected_gold_after=275, status='confirmed',
        inventory_observed=True, gold_received=True, npc_key=body['npc_key'], npc_resource=90,
        service_request_id=body['service_request_id'], service_revision=body['revision'])
    require(digest(state.get('shop_sale_operation')) == digest(expected), 'Full authoritative sale receipt differs')
    require(state.get('shop_sale_operations') == [expected], 'Unique same-entry sale history required')
    counts = audit(state, opened=True, sold=True, complete=True)
    for key in ('zone:send:158', 'zone:receive:133', 'zone:receive:190'):
        require(counts.get(key, 0)-counts_before.get(key, 0) == 1, 'Single 9E/85/BE evidence missing')
    return dict(receipt=expected, packet_counts_before=copy(counts_before), packet_counts_after=counts,
                ordered_85_then_be_by_frozen_authoritative_observer=True, raw_wire_capture=False,
                full_same_entry_pet_bytes=720, other_assets_unchanged=True, database_persistence_verified=False)


def refresh_counts(before, after):
    # Incoming remote-map broadcasts are not a replay of this owner's action.
    # Complete owner assets/receipt are independently compared on both sides.
    protected = {f'zone:receive:{op}' for op in (102,103,104,133,143,144,142,83,145,164,156,190)}
    protected.update(k for k in set(before)|set(after) if k.startswith('zone:send:') and k != 'zone:send:None')
    require(all(after.get(k,0) == before.get(k,0) for k in protected), 'Action/owner asset packets changed across reload')


class Budget(reentry.Once):
    def claim(self, path):
        if path in (OPEN, SELL):
            require(path not in self.used, 'Already attempted; never resend')
            self.used.add(path)
        else:
            super().claim(path)


def permitted(method, url, static, stage, owned, body=None, identity=None, npc=None, baseline=None, service=None):
    if method != 'POST' or urlsplit(url).path not in (OPEN, SELL):
        return reentry.permitted_request(method, url, static, stage, owned, body, identity)
    path = urlsplit(url).path
    if url != ORIGIN+path or not owned or stage != ('open' if path == OPEN else 'sell') or not selection.cancel_body(identity):
        return False
    try:
        intent(path, body, identity['epoch'], npc, baseline, service)
        return True
    except (AssertionError, TypeError, KeyError):
        return False


UI_VIEW = '''()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 same_world:shopSaleUI.world===gameplay.world,busy:shopSaleUI.busy,
 source:document.getElementById('shop-sale-source').value,
 confirm_disabled:document.getElementById('shop-sale-confirm').disabled,
 cancel_disabled:document.getElementById('shop-sale-cancel').disabled,
 preview:document.getElementById('shop-sale-preview').textContent,
 status:document.getElementById('shop-sale-status').textContent,
 operation:shopSaleUI.operation,flow:shopSaleUI.flow,
 inventory:shopSaleUI.world.inventory,gold:shopSaleUI.world.player.gold})'''


class Run(base.Run):
    def __init__(self, *args, prior, owner_pid, owner_cwd, **kwargs):
        super().__init__(*args, **kwargs)
        self.prior = copy(prior)
        self.budget = Budget(); self.intents = {}; self.service = None; self.counts_before = None
        self.report.update(tool='T379', read_only_service=False, expected_uid=1, uid_is_root_attestation=True,
            gateway_owner_pid=owner_pid, gateway_owner_cwd=owner_cwd, process_identity_is_root_attestation=True,
            prior_report=history.PRIOR, prior_report_sha256=history.PRIOR_SHA,
            prior_after_public=copy(prior['after_public']), persistence_verified=False,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One normal login/slot1, NPC90 mode1 open, preview/cancel zero POST, one slot3 5904 sale, normal reload/refresh/logout.',
                    'No movement, retry, auto resend, fault injection, SQL, process discovery/control or earlier asset operations.',
                    'PID/cwd/loaded commit are independently verified root attestations; local Git hashes alone are not process proof.',
                    'Historical comparison uses parsed functional assets (T373); current-entry complete raw assets have no exclusions.',
                    'Confirmed means authoritative 85 then BE; no durable SQL save or subsequent login claim.'])
        for key in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(key, None)

    cleanup = management.Run.cleanup

    def capture_owned_observation(self, state):
        management.Run.capture_owned_observation(self, state)
        if self.owned and selection.owned_context(state, self.epoch, 0):
            self.report['last_sale_observation'] = {k:copy(state.get(k)) for k in
                ('epoch','phase','ready','shop_sale_session','shop_sale_operation','shop_sale_operations','packet_counts')}
            self.save()

    def state(self):
        state = super().state()
        self.capture_owned_observation(state)
        if helper.is_offline(state):
            self.report['last_terminal_state'] = {k:copy(state.get(k)) for k in
                ('mode','epoch','retry','phase','connected','ready','world','character_selection','pending','transport','packet_counts')}
            self.save()
        return state

    def inspect(self, state):
        self.capture_owned_observation(state); base.owner(state, self.epoch)
        audit(state, opened=OPEN in self.budget.used, sold=SELL in self.budget.used, selected=self.stage != 'login')
        if state.get('phase') == 'online' and state.get('ready') is True:
            current = current_assets(state, self.epoch)
            self.report['last_public'] = current; self.save()
            management.idle(state)
            if self.baseline is not None:
                compare_assets(self.baseline, current, submitted=SELL in self.budget.used)
            if 'after_public' in self.report:
                require(digest(current) == digest(self.report['after_public']), 'Final sale assets changed')
            original = base.original_receipt(state)
            self.report['original_receipt_last'] = original
            require(digest(original) == digest(self.prior['original_receipt_before']), 'Original reward receipt changed')
        return state

    def guard(self, route):
        req = route.request
        try:
            self.check_time(); self.http_count += 1
            require(self.http_count <= 1200, 'Browser request budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(permitted(req.method, req.url, self.static, self.stage, self.owned, body,
                              self.identity, self.npc, self.baseline, self.service), 'Request outside fixed allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Earlier browser error'); unchanged(self.source, self.head)
                state = self.state()
                if path == '/api/login':
                    self.offline_preflight(state)
                    op, _ = self.journal(self.offline_epoch)
                    require(digest(op) == digest(self.initial_operation), 'Original reward changed')
                else:
                    self.inspect(state)
                if path == '/api/characters/select':
                    require(reentry.lobby(state, self.epoch, self.old_hash) == self.identity, 'Lobby identity changed')
                if path in (OPEN, SELL):
                    require(target(state) == self.npc and digest(current_assets(state, self.epoch)) == digest(self.baseline),
                            'NPC or complete sale preimage changed')
                    if path == OPEN:
                        require(state.get('shop_sale_session') == dict(pending=None, offer=None, uncertain=False)
                                and state.get('shop_sale_operation') is None and state.get('shop_sale_operations') == [],
                                'Sale service/history already exists')
                    else:
                        require(self.report.get('cancel_zero_post') is True, 'Cancel proof required')
                        require(offer(state, self.npc, self.intents[OPEN]['request_id']) == self.service, 'Service changed')
                        self.counts_before = audit(state, opened=True, complete=True)
                    self.intents[path] = intent(path, body, self.epoch, self.npc, self.baseline, self.service)
                    self.report.update(intents=copy(self.intents), counts_before=copy(self.counts_before))
                if path == '/api/logout': self.capture_close(state)
                self.budget.claim(path)  # Consume before forwarding, even on unknown delivery.
                if path == '/api/login': self.owned, self.report['ended_offline'], self.closed_epoch = True, False, None
                self.report['requests'].append(dict(method='POST', path=path, stage=self.stage, body=copy(body))); self.save()
            elif path in reentry.READ_API:
                self.report['requests'].append(dict(method='GET', path=path, stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request', stage=self.stage, error=safe_error(error)))
            self.save(); route.abort()

    def response(self, reply):
        super().response(reply)
        if urlsplit(reply.url).path in (OPEN, SELL):
            self.report['responses'].append(dict(path=urlsplit(reply.url).path, status=reply.status, stage=self.stage))

    def shot(self, name):
        path = self.out/name
        self.page.locator('#shop-sale-panel').screenshot(path=str(path), timeout=5000)
        self.report['screenshots'].append(dict(file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), kind='own_sale_panel'))

    def preview(self):
        self.page.locator('#shop-sale-source').select_option('3')
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['source'] == '3' and view['confirm_disabled'] is False
                and view['cancel_disabled'] is False and '数量 1' in view['preview'] and '收入 275 GP' in view['preview']
                and view['flow']['offer'] == self.service and view['inventory'] == self.baseline['inventory'] and view['gold'] == 0,
                'Normal exact sale preview differs')
        return view

    def check_ui(self, state):
        op = state['shop_sale_operation']
        self.page.wait_for_function('op=>JSON.stringify(shopSaleUI.operation)===JSON.stringify(op)&&!shopSaleUI.busy', arg=op)
        view = self.page.evaluate(UI_VIEW)
        require(view['same_world'] is True and view['ready'] is True and view['epoch'] == self.epoch
                and view['operation'] == op and view['gold'] == 275 and view['inventory'] == state['world']['inventory']
                and '服务器已确认出售' in view['status'] and '收入 275 GP' in view['status'], 'Authoritative normal UI differs')
        return view

    def normal(self):
        before = self.state()
        self.report['offline_preflight'], self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'], self.closed_epoch = True, self.offline_epoch
        self.initial_operation, raw_hash = self.journal(self.offline_epoch)
        require(digest(self.initial_operation) == OPERATION_SHA, 'Original reward operation differs')
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=OPERATION_SHA, journal_sha256_before=raw_hash)
        self.record('offline_before', before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
            headless=True, timeout=15000, args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440, 'height':1100}, service_workers='block')
        context.route('**/*', self.guard)
        context.route_web_socket('**/*', lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
        self.report['browser'] = dict(version=self.browser.version)
        self.page = context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror', lambda e:self.report['errors'].append(dict(source='pageerror', **safe_error(e))))
        self.page.on('response', self.response); self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.shopSaleUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay')
        self.stage = 'login'; self.click('#character-login', '/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity = reentry.lobby(waiting, self.epoch, self.old_hash); self.capture_close(waiting)
        self.record('protected_lobby_identity', waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id', arg=self.identity['selection_id'])
        self.stage = 'select'; self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click()
        require(reply.value.status == 200, 'Selection HTTP failed')
        state = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.capture_close(state); self.baseline = current_assets(state, self.epoch)
        self.report['before_public'] = copy(self.baseline); self.save()
        self.report['historical_comparison'] = compare_history(self.prior['after_public'], self.baseline)
        self.report['original_receipt_before'] = base.original_receipt(state)
        # Ready is not a complete-NPC barrier. Bounded passive GETs only;
        # absence/ambiguity never causes movement, reopening or a new login.
        if not any(n.get('resource') == 90 for _, n in base.visible_npcs(state)):
            self.stage = 'await_npc'
            state = self.wait(lambda s:any(n.get('resource') == 90 for _, n in base.visible_npcs(s)))
        self.npc = target(state); self.report['target_npc'] = copy(self.npc)
        audit(state, complete=True)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&shopSaleUI.world===gameplay.world', arg=self.epoch)
        self.stage = 'ui_navigation'; self.page.locator('[data-panel-target="shop-panel"]').click()
        self.page.locator('#shop-list').select_option(self.npc['key'])
        self.page.wait_for_function('()=>!document.getElementById("shop-sale-open").disabled')
        self.stage = 'open'; self.click('#shop-sale-open', OPEN)
        state = self.wait(lambda s:(s.get('shop_sale_session') or {}).get('offer') is not None)
        self.service = offer(state, self.npc, self.intents[OPEN]['request_id'])
        counts = audit(state, opened=True, complete=True)
        require(counts.get('zone:receive:156') == 1, 'Actual unique 9C required')
        self.report['service_offer'] = copy(self.service)
        self.page.wait_for_function('()=>!document.getElementById("shop-sale-source").disabled')
        self.stage = 'cancel_preview'; posts = len([r for r in self.report['requests'] if r['method'] == 'POST'])
        self.report['cancel_preview'] = self.preview(); self.page.locator('#shop-sale-cancel').click()
        view = self.page.evaluate(UI_VIEW)
        require(view['source'] == '' and view['confirm_disabled'] is True and view['cancel_disabled'] is True
                and view['operation'] is None and '已取消预览，未发送出售请求' in view['status'], 'Local cancel differs')
        self.inspect(self.state())
        require(len([r for r in self.report['requests'] if r['method'] == 'POST']) == posts and SELL not in self.budget.used,
                'Preview/cancel submitted action')
        self.report.update(cancel_zero_post=True, cancel_view=view); self.shot('01-cancel.png')
        self.stage = 'preview'; self.report['sale_preview'] = self.preview(); self.shot('02-preview.png')
        self.stage = 'sell'; self.click('#shop-sale-confirm', SELL)
        state = self.wait(lambda s:(s.get('shop_sale_operation') or {}).get('status') in ('confirmed','conflict','unconfirmed'))
        self.report['confirmation'] = confirmation(state, self.baseline, self.intents[SELL], self.service, self.counts_before)
        self.report['confirmed_view'] = self.check_ui(state)
        self.report['after_public'] = current_assets(state, self.epoch)
        self.report['sale_confirmed'] = True; self.save(); self.shot('03-confirmed.png')
        self.stage = 'refresh'; counts_before = selection.counters(state)
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.shopSaleUI&&!!window.worldPreview')
        self.page.locator('#live-refresh').click()
        self.page.wait_for_function('()=>worldPreview.live.ready&&shopSaleUI.world===gameplay.world')
        self.page.locator('[data-panel-target="shop-panel"]').click()
        refreshed = self.inspect(self.state())
        self.report['refresh_confirmation'] = confirmation(refreshed, self.baseline, self.intents[SELL], self.service, self.counts_before)
        self.report['refresh_view'] = self.check_ui(refreshed)
        counts_after = selection.counters(refreshed)
        refresh_counts(counts_before, counts_after)
        self.report['refresh_zero_action'] = True; self.shot('04-refreshed.png')
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Required actual static responses absent')
        self.stage = 'logout'; self.click('#live-disconnect', '/api/logout')
        ended = self.state(); self.report['closes'].append(reward.validate_closed(ended, *self.close_observation))
        self.owned, self.report['ended_offline'], self.closed_epoch = False, True, ended['epoch']
        audit(ended, opened=True, sold=True, complete=True); base.unselected_receipts(ended); self.record('normally_closed', ended)
        expected = ['/api/login', '/api/characters/select', OPEN, SELL, '/api/logout']
        require([r['path'] for r in self.report['requests'] if r['method'] == 'POST'] == expected, 'Exact five POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed', other_assets_unchanged=True)

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed', failed_stage=self.stage, error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try: self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error), root_action_required=True)
            for obj, method in ((self.browser, 'close'), (self.playwright, 'stop')):
                if obj:
                    try: getattr(obj, method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup', **safe_error(error)))
            try:
                if self.closed_epoch is not None and hasattr(self, 'initial_operation'):
                    final, raw_hash = self.journal(self.closed_epoch)
                    require(digest(final) == digest(self.initial_operation) == OPERATION_SHA, 'Original reward changed')
                    self.report.update(original_reward_unchanged=True, original_reward_operation_sha256_after=digest(final), journal_sha256_after=raw_hash)
                unchanged(self.source, self.head)
                require(history.pinned_prior() == self.prior, 'Pinned prior changed')
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')), 128*1024*1024)).hexdigest() == h
                            for p, h in self.report['assets'].items()), 'Actual static bytes changed')
                self.report.update(source_hashes_stable=True, assets_stable=True, source_sha256_end=self.source, commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed', final_integrity_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']: self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat(); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','sale_confirmed','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch(r't379-shop-sale-[A-Za-z0-9_-]+', out.name)
            and not out.exists(), 'Fresh dedicated output required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('exclusive-root-lease','print-source-digest','fresh-start'): p.add_argument('--'+name, action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output','gateway-owner-cwd'): p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections','gateway-owner-pid'): p.add_argument('--'+name, type=int)
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None, False) for k,v in vars(args).items() if k != 'print_source_digest'), 'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.output and type(args.gateway_owner_pid) is int and args.gateway_owner_pid > 0
            and args.gateway_owner_cwd == str(ROOT) and type(args.expected_offline_epoch) is int and args.expected_offline_epoch > 41
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections == 0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch > 0
                     and args.expected_zone_connections == 1)), 'Fresh root ownership/offline attestations required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}', args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}', args.source_digest), 'Frozen tool identity required')
    if not args.fresh_start: reward.close_identity(args.expected_close_epoch, args.expected_offline_epoch-1, 1)
    source, head = hashes(), selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    tracked = tool_tree_sources(source, head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    require({n for n in PRODUCTION if n.startswith('gateway/')} <= loaded.keys(), 'Loaded sale integration absent')
    prior = history.pinned_prior(); old_hash = reentry.pinned_creation()
    out = fresh_output(args.output); out.mkdir(exist_ok=False)
    run = Run(out, source, head, old_hash, args.expected_offline_epoch, args.expected_close_epoch,
        args.expected_zone_connections, args.loaded_gateway_commit, loaded, fresh_start=args.fresh_start,
        prior=prior, owner_pid=args.gateway_owner_pid, owner_cwd=args.gateway_owner_cwd)
    run.report['tool_tracked_tree_sha256'] = tracked
    return run.execute()


if __name__ == '__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed', failed_stage='preflight', error=safe_error(error))))
        raise SystemExit(1)

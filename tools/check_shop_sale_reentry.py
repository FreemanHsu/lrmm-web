"""T384 root-only: passive normal reentry after the pinned T379 sale.

Import/help/digest/tests are offline. Only login/select/logout are permitted.
No purchase/sale service, movement, pet/reward action, retry, SQL or process IO.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('t384_sale', ROOT/'tools/check_shop_sale_live.py')
sale = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sale)
history, management = sale.history, sale.management
base, observe, reward, reentry = sale.base, sale.observe, sale.reward, sale.reentry
selection, creation, helper = sale.selection, sale.creation, sale.helper
require, digest, copy, safe_error, ORIGIN = sale.require, sale.digest, sale.copy, sale.safe_error, sale.ORIGIN
PRIOR = 'docs/evidence/t379-shop-sale-live-01/report.json'
PRIOR_SHA = 'c5c24499ffd9c9d744815b473dfc8b6f2a2aad1c03f60b04ce3a22a7d7f9d8b9'
OWN = ('tools/check_shop_sale_reentry.py', 'tests/unit/test_shop_sale_reentry_driver.py', 'docs/tasks/T384-sale-reentry.md')
OPERATION_SHA = sale.OPERATION_SHA
REQUIRED_STATIC = sale.REQUIRED_STATIC | {'/gameplay-ui.js'}
POSTS = ['/api/login', '/api/characters/select', '/api/logout']


def hashes():
    result = sale.hashes()
    for name in (*OWN, PRIOR):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name, 128*1024*1024)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T379 bytes changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tool_tree_sources(source, head):
    result = sale.tool_tree_sources(source, head)
    require(set(OWN) | {PRIOR} <= result.keys(), 'Frozen tree lacks T384 or T379 evidence')
    return result


def parsed_assets(public):
    # T379's parser has a pre-sale gold0 guard. Adapt ONLY its validation input,
    # after requiring actual gold275, then restore that gold in the comparison.
    # Never change stored public/raw state or omit any parsed functional field.
    require(type(public['player']['gold']) is int and public['player']['gold'] == 275
            and set(public['inventory']['pocket']) == {str(s) for s in (0,1,2,4,5,6,7,8,9,10,11)},
            'Exact post-sale balance and eleven occupied slots required')
    value = copy(public); value['player']['gold'] = 0
    result = sale.parsed_assets(value)
    result['player']['gold'] = public['player']['gold']
    return result


def compare_reentry(prior, current):
    require(current['epoch'] > prior['epoch'], 'Reentry must follow T379')
    a, b = parsed_assets(prior), parsed_assets(current)
    differences = {};growth_equal=True
    for key, old in prior['pets'].items():
        before, after = management.packet_row(old), management.packet_row(current['pets'][key])
        growth_equal = growth_equal and before[37:61] == after[37:61]
        differences[key] = dict(before_sha256=hashlib.sha256(before).hexdigest(),
            after_sha256=hashlib.sha256(after).hexdigest(),
            changed_offsets=[i for i in range(120) if before[i] != after[i]])
    return dict(parsed_functional_assets_match=digest(a) == digest(b) and growth_equal,
        before_functional_sha256=digest(a), after_functional_sha256=digest(b), raw_comparison=differences,
        wire96_functional_asset=False, basis='docs/tasks/T373-pet-reentry-timer.md',
        historical_raw_equality_required=False, same_entry_raw_exclusions=[],
        database_persistence_verified=False, permanent_pet_identity_inferred=False)


def pinned_prior(raw=None):
    raw = creation.read_regular(ROOT/PRIOR, 4*1024*1024) if raw is None else raw
    require(type(raw) is bytes and len(raw) <= 4*1024*1024
            and hashlib.sha256(raw).hexdigest() == PRIOR_SHA, 'Pinned T379 SHA differs')
    report = json.loads(raw, object_pairs_hook=creation.unique_pairs)
    require(report['tool'] == 'T379' and report['status'] == 'observed'
            and report['synthetic_events'] is False and report['errors'] == []
            and all(report[k] is True for k in ('actual_game_server','ended_offline','sale_confirmed',
                'other_assets_unchanged','original_reward_unchanged','source_hashes_stable','assets_stable')),
            'Actual completed T379 required')
    sale.compare_assets(report['before_public'], report['after_public'], submitted=True, confirmed=True)
    require(report['after_public']['epoch'] == 45
            and digest(report['after_public']) == digest(report['last_public'])
            and report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after'] == OPERATION_SHA,
            'Pinned sale final assets/reward differ')
    require(report['closes'] == [reward.validate_closed(report['last_terminal_state'],45,45,1)],
            'Pinned complete sale close differs')
    parsed_assets(report['after_public'])
    return report


def audit_packets(state, *, selected=False, complete=False):
    return sale.audit(state, selected=selected, complete=complete)


def historical_receipt(state, prior):
    expected = dict(copy(prior['confirmation']['receipt']), prior_session=True)
    require(state['epoch'] > expected['epoch'] and state.get('shop_sale_operation') == expected
            and state.get('shop_sale_operations') == []
            and state.get('shop_sale_session') == dict(pending=None, offer=None, uncertain=False),
            'Historical-only sale receipt and unopened service required')
    return expected


def validate_report(report):
    prior = pinned_prior()
    require(report.get('tool') == 'T384' and report.get('status') == 'observed'
            and report.get('errors') == [] and report.get('synthetic_events') is False
            and report.get('root_action_required') is not True and 'cleanup_error' not in report
            and all(report.get(k) is True for k in ('actual_game_server','observation_only','ended_offline',
                'passive_reentry_matches','original_reward_unchanged','source_hashes_stable','assets_stable',
                'normal_shop_and_bag_ui_verified')), 'Successful actual T384 required')
    require(report['prior_report'] == PRIOR and report['prior_report_sha256'] == PRIOR_SHA
            and digest(report['prior_after_public']) == digest(prior['after_public']), 'Fixed T379 predecessor differs')
    comparison = compare_reentry(prior['after_public'], report['reentry_public'])
    require(comparison['parsed_functional_assets_match'] is True and report['comparison'] == comparison
            and digest(report['reentry_public']) == digest(report['last_public']), 'Final assets differ')
    epoch = report['reentry_public']['epoch']
    require(report['closes'] == [dict(epoch=epoch,complete=True,roles=['login','manager','zone'])]
            and [r['path'] for r in report['requests'] if r['method']=='POST'] == POSTS, 'Normal three POST sequence required')
    reward.validate_closed(report['last_terminal_state'],epoch,epoch,1)
    audit_packets(report['last_terminal_state'],selected=True,complete=True)
    require(report['historical_sale_receipt'] == dict(prior['confirmation']['receipt'],prior_session=True), 'Historical receipt differs')
    require(report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after'] == OPERATION_SHA
            and digest(report['original_receipt_before']) == digest(report['original_receipt_last']) == digest(prior['original_receipt_before']),
            'Original reward changed')
    source = report['source_sha256_start']
    require(source == report['source_sha256_end'] and digest(source) == report['source_digest']
            and type(report['commit_start']) is str and re.fullmatch('[0-9a-f]{40}',report['commit_start'])
            and report['commit_start'] == report['commit_end'], 'Frozen source envelope differs')
    return comparison


class Budget(reentry.Once):
    def claim(self,path):
        require(path in POSTS, 'Only login/select/logout allowed')
        super().claim(path)


def cleanup_logout(opener,read_state,connection_epoch,last_public_epoch,zones,budget,record):
    """Existing bounded close protocol, always normal logout even in lobby."""
    current = read_state()
    if helper.is_offline(current):
        return reward.validate_closed(current,connection_epoch,last_public_epoch,zones)
    require(reward.current_close_identity(current,connection_epoch,last_public_epoch) == zones,
            'Cleanup Zone identity changed')
    identity = copy(current.get('character_selection'))
    with opener.open(ORIGIN+'/api/config',timeout=5) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/config', 'Cleanup config response differs')
        raw = reply.read(4*1024*1024+1)
    require(len(raw) <= 4*1024*1024, 'Cleanup config size bound exceeded')
    token = json.loads(raw,object_pairs_hook=creation.unique_pairs).get('token')
    require(type(token) is str and bool(token), 'Cleanup authentication unavailable')
    latest = read_state()
    if helper.is_offline(latest):
        return reward.validate_closed(latest,connection_epoch,last_public_epoch,zones)
    require(reward.current_close_identity(latest,connection_epoch,last_public_epoch) == zones
            and latest.get('character_selection') == identity, 'Cleanup ownership changed before dispatch')
    budget.claim('/api/logout')
    request = reward.urllib.request.Request(ORIGIN+'/api/logout',data=b'{}',method='POST',
        headers={'Content-Type':'application/json','X-Bridge-Token':token})
    record('/api/logout')
    with opener.open(request,timeout=15) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/logout', 'Cleanup HTTP failed')
        reply.read(4096)
    return reward.validate_closed(read_state(),connection_epoch,last_public_epoch,zones)


class Run(base.Run):
    def __init__(self,*args,prior,owner_pid,owner_cwd,**kwargs):
        super().__init__(*args,**kwargs)
        self.prior = copy(prior)
        self.budget = Budget()
        self.report.update(tool='T384',observation_only=True,read_only_service=False,
            first_grant=False,moved=False,revived=False,summoned=False,recalled=False,sold=False,
            expected_uid=1,uid_is_root_attestation=True,persistence_verified=False,
            gateway_owner_pid=owner_pid,gateway_owner_cwd=owner_cwd,process_identity_is_root_attestation=True,
            prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,prior_after_public=copy(prior['after_public']),
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One normal login/slot1/type0/name1707120701, passive complete entry, shop/bag panels and normal logout.',
                    'Only login/select/logout POSTs; no buy/sell service, 9E, movement, pet/reward action, resync, retry, SQL or fault.',
                    'T379 parsed functional comparison; full raw records/hashes/differences retained. Same-entry raw equality required.',
                    'Owned-safe failure cleanup has one shared close budget and cannot retry an attempted logout.',
                    'This observation does not establish independent SQL persistence or crash durability.'])
        for key in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(key,None)

    def offline_preflight(self,state):
        require(state.get('transport',{}).get('zone_connections') == 0,
                'Closed current transport must have zero Zone connections')
        return super().offline_preflight(state)

    capture_owned_observation = sale.Run.capture_owned_observation
    def cleanup(self):
        self.opener.end,self.opener.remaining = time.monotonic()+35,8
        current = self.state()
        # A response wait can fail after a management request was handled. Preserve this final
        # same-owner GET before logout clears world, even without ready/ACK.
        self.capture_owned_observation(current)
        if not helper.is_offline(current):
            # Only extend the captured same login attempt; never adopt new ownership.
            require(selection.owned_context(current,self.epoch,0), 'Cleanup ownership changed')
            world = current.get('world')
            if world:
                require(world.get('map') == '057' and world.get('player',{}).get('name') == '1707120701'
                        and type(world['player'].get('type')) is int and world['player']['type'] == 0,
                        'Cleanup fixed owner changed')
            if self.close_observation is None:
                require(self.owned and '/api/login' in self.budget.used, 'No owned login attempt')
            zones = reward.current_close_identity(current,self.epoch,self.epoch)
            require(zones in (0,1) and (self.close_observation is None or zones >= self.close_observation[2]), 'Captured close ownership regressed')
            if current.get('character_selection') is not None and self.identity is not None:
                require(all(current['character_selection'].get(k) == v for k,v in self.identity.items()), 'Captured selection changed')
            self.capture_close(current)
        require(self.close_observation is not None, 'No captured owned close identity')
        def record(path):
            self.report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
            self.save()
        def owned_read():
            state=self.state()
            self.capture_owned_observation(state)
            if not helper.is_offline(state):
                require(selection.owned_context(state,self.epoch,0), 'Cleanup epoch/retry replaced')
                world=state.get('world')
                if world:
                    require(world.get('map')=='057' and world.get('player',{}).get('name')=='1707120701'
                            and type(world['player'].get('type')) is int and world['player']['type']==0,
                            'Cleanup owner/map replaced before dispatch')
            return state
        close = cleanup_logout(self.opener,owned_read,*self.close_observation,self.budget,record)
        self.report['closes'].append(close)
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,self.epoch+1


    def state(self):
        state = super().state()
        self.capture_owned_observation(state)
        # Preserve final public transport evidence before close validation, also
        # on failed/uncertain cleanup. No config/token or arbitrary world dump.
        if helper.is_offline(state):
            self.report['last_terminal_state'] = {k:copy(state.get(k)) for k in
                ('mode','epoch','retry','phase','connected','ready','world','character_selection',
                 'pending','transport','packet_counts')}
            self.save()
        return state

    def journal(self,epoch):
        operation, raw_hash = super().journal(epoch)
        require(digest(operation) == OPERATION_SHA, 'Original reward changed')
        return operation, raw_hash

    def inspect(self,state):
        self.capture_owned_observation(state)
        base.owner(state,self.epoch)
        audit_packets(state,selected=self.stage != 'login')
        if state.get('phase') == 'online' and state.get('ready') is True:
            current = sale.current_assets(state,self.epoch)
            self.report['last_public'] = current
            self.save()  # Keep actual differences, never normalize stored state.
            management.idle(state)
            self.report['comparison'] = compare_reentry(self.prior['after_public'],current)
            self.save()
            require(self.report['comparison']['parsed_functional_assets_match'], 'Post-sale functional assets changed')
            self.report['historical_sale_receipt'] = historical_receipt(state,self.prior)
            if self.baseline is not None:
                require(digest(current) == digest(self.baseline), 'Same-entry assets changed')
            receipt = base.original_receipt(state)
            self.report['original_receipt_last'] = receipt
            require(digest(receipt) == digest(self.prior['original_receipt_before']), 'Original receipt changed')
        return state

    def guard(self,route):
        req = route.request
        try:
            self.check_time()
            self.http_count += 1
            require(self.http_count <= 1200, 'Browser request budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(req.method != 'POST' or path in POSTS, 'Only three POST routes allowed')
            require(reentry.permitted_request(req.method,req.url,self.static,self.stage,self.owned,body,self.identity),
                    'Request outside passive allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Previous browser error')
                unchanged(self.source,self.head)
                s = self.state()
                if path == '/api/login':
                    self.offline_preflight(s)
                    op,_ = self.journal(self.offline_epoch)
                    require(digest(op) == digest(self.initial_operation), 'Reward changed before login')
                else:
                    self.inspect(s)
                if path == '/api/characters/select':
                    require(reentry.lobby(s,self.epoch,self.old_hash) == self.identity, 'Lobby changed')
                if path == '/api/logout':
                    self.capture_close(s)
                self.budget.claim(path)
                if path == '/api/login':
                    self.owned,self.report['ended_offline'],self.closed_epoch = True,False,None
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
                self.save()
            elif path in reentry.READ_API:
                self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)))
            self.save()
            route.abort()

    def shot(self,name,selector):
        path = self.out/name
        self.page.locator(selector).screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='own_panel'))

    def observe_panels(self):
        self.page.wait_for_function('e=>worldPreview.live.epoch===e&&worldPreview.live.ready&&shopSaleUI.world===gameplay.world&&!shopSaleUI.busy',arg=self.epoch)
        self.page.locator('[data-panel-target="shop-panel"]').click()
        self.page.wait_for_function('()=>!document.getElementById("shop-panel").hidden&&!!shopSaleUI.previousOperation')
        view = self.page.evaluate("""()=>({operation:shopSaleUI.operation,previous:shopSaleUI.previousOperation,
            flow:shopSaleUI.flow,gold:shopSaleUI.world.player.gold,inventory:shopSaleUI.world.inventory,
            status:document.getElementById('shop-sale-status').textContent,
            confirm_disabled:document.getElementById('shop-sale-confirm').disabled,
            source_disabled:document.getElementById('shop-sale-source').disabled})""")
        self.report['shop_view'] = view; self.save()
        require(view['operation'] is None and view['previous'] == self.report['historical_sale_receipt']
                and view['flow'] == dict(pending=None,offer=None,uncertain=False)
                and view['gold'] == 275 and view['inventory'] == self.baseline['inventory']
                and view['confirm_disabled'] is True and view['source_disabled'] is True
                and '上次出售记录' in view['status'] and '此记录不确认当前操作' in view['status'],
                'Normal shop historical-only UI differs')
        self.shot('01-historical-sale.png','#shop-panel')
        self.page.locator('[data-panel-target="bag-panel"]').click()
        self.page.wait_for_function('()=>!document.getElementById("bag-panel").hidden&&document.getElementById("gold-balance").textContent==="金币 275 GP"')
        bag = self.page.evaluate("""()=>({gold:document.getElementById('gold-balance').textContent,
            count:document.getElementById('bag-count').textContent,
            empty3:document.querySelector('#bag-grid [data-slot="3"]').getAttribute('aria-label'),
            items:Array.from(document.querySelectorAll('#bag-grid [data-item]'),n=>({slot:Number(n.dataset.slot),item:Number(n.dataset.item),count:Number(n.dataset.count)}))})""")
        self.report['bag_view'] = bag; self.save()
        expected = [dict(slot=r['slot'],item=r['item'],count=r['count'])
                    for _,r in sorted(self.baseline['inventory']['pocket'].items(),key=lambda kv:int(kv[0]))]
        require(bag['gold'] == '金币 275 GP' and bag['count'] == '背包 11/80 · 槽位编号 0–79'
                and bag['empty3'] == '背包槽 3 空' and bag['items'] == expected, 'Normal eleven-item bag UI differs')
        self.shot('02-post-sale-bag.png','#bag-panel')
        self.report['normal_shop_and_bag_ui_verified'] = True

    def normal(self):
        before = self.state()
        self.report['offline_preflight'],self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'],self.closed_epoch = True,self.offline_epoch
        self.initial_operation,raw_hash = self.journal(self.offline_epoch)
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=digest(self.initial_operation),journal_sha256_before=raw_hash)
        self.record('offline_before',before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser'] = dict(version=self.browser.version)
        self.page = context.new_page()
        self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.shopSaleUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay')
        self.stage = 'login'
        self.click('#character-login','/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity = reentry.lobby(waiting,self.epoch,self.old_hash)
        self.capture_close(waiting)
        self.record('protected_lobby_identity',waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage = 'select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection HTTP failed')
        s = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.capture_close(s)
        self.baseline = sale.current_assets(s,self.epoch)
        self.report['reentry_public'] = copy(self.baseline)
        # Actual public context only; never synthesize private owner/barriers.
        self.report['reentry_context'] = {k:copy(s[k]) for k in
            ('mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending') if k in s}
        if 'clock' in s['world']:
            self.report['reentry_context']['world_clock'] = copy(s['world']['clock'])
        self.report['current_starter_snapshot_available'] = False
        self.report['original_receipt_before'] = base.original_receipt(s)
        self.save()
        self.stage = 'observe'
        self.observe_panels()
        self.inspect(self.state())
        audit_packets(s,selected=True,complete=True)
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Actual required static response bodies absent')
        self.report['packet_counts_before_logout'] = selection.counters(s)
        self.stage = 'logout'
        self.click('#live-disconnect','/api/logout')
        ended = self.state()
        self.report['closes'].append(reward.validate_closed(ended,*self.close_observation))
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,ended['epoch']
        audit_packets(ended,selected=True,complete=True)
        base.unselected_receipts(ended)
        self.record('normally_closed',ended)
        final,raw_hash = self.journal(ended['epoch'])
        require(digest(final) == digest(self.initial_operation), 'Original reward changed')
        self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash)
        require([r['path'] for r in self.report['requests'] if r['method'] == 'POST'] ==
                ['/api/login','/api/characters/select','/api/logout'], 'Three POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed',passive_reentry_matches=True,original_reward_unchanged=True)

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as error:
                        self.report['errors'].append(dict(source='browser_cleanup',**safe_error(error)))
            if self.closed_epoch is not None and hasattr(self,'initial_operation'):
                try:
                    final,raw_hash = self.journal(self.closed_epoch)
                    require(digest(final) == digest(self.initial_operation), 'Original reward changed')
                    self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash,
                                       original_reward_unchanged=True)
                except BaseException as error:
                    self.report.update(status='failed',reward_integrity_error=safe_error(error))
            try:
                unchanged(self.source,self.head)
                pinned_prior()
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            if self.report['status'] == 'observed':
                try:
                    validate_report(self.report)
                except BaseException as error:
                    self.report.update(status='failed',final_validation_error=safe_error(error))
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch(r't384-shop-sale-reentry-[A-Za-z0-9_-]+',out.name)
            and not out.exists(), 'Fresh dedicated T384 output required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','allow-passive-reentry','print-source-digest'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output','gateway-owner-cwd'):
        p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections','gateway-owner-pid'):
        p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k != 'print_source_digest'), 'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.allow_passive_reentry and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch >= 46
            and type(args.expected_close_epoch) is int and args.expected_close_epoch == args.expected_offline_epoch-1
            and args.expected_zone_connections == 1
            and type(args.gateway_owner_pid) is int and args.gateway_owner_pid > 0
            and args.gateway_owner_cwd == str(ROOT), 'Root lease and normal complete close required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source required')
    source,head = hashes(),selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    require({n for n in sale.PRODUCTION if n.startswith('gateway/')} <= loaded.keys(), 'Loaded sale integration absent')
    prior = pinned_prior()
    old_hash = reentry.pinned_creation()
    require(old_hash == prior['protected_full_public_row_sha256'], 'Protected full lobby identity differs')
    out = fresh_output(args.output); out.mkdir(exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,prior=prior,owner_pid=args.gateway_owner_pid,owner_cwd=args.gateway_owner_cwd)
    run.report['tool_tracked_tree_sha256'] = tracked
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)

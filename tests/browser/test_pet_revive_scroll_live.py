"""T354 PREPARED ONLY: one root-owned ordinary8115 normal-UI revive.

Import/help/digest are offline. Explicit consumption flag is a tool gate, not
user authorization. No retry, second scroll, summon, 9F, movement, SQL, console,
process control or reentry. Root separately owns deployment and live approval.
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

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t354_read_helpers', Path(__file__).with_name('test_pet_revive_read_live.py'))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
observe, reward, menu, reentry = base.observe, base.reward, base.menu, base.reentry
selection, creation, helper = base.selection, base.creation, base.helper
require, digest, ORIGIN, copy, safe_error = base.require, base.digest, base.ORIGIN, base.copy, base.safe_error
SCROLL = '/api/pets/revive/scroll'
POSTS = reentry.POST_API | {SCROLL}
REQUIRED_STATIC = {'/', '/pet-revive-scroll-ui.js', '/live-connection.js', '/map-object-renderer.js'}
UI_IDS = ('pet-revive-scroll-panel', 'pet-revive-scroll-source', 'pet-revive-scroll-item', 'pet-revive-scroll-confirm',
          'pet-revive-scroll-cancel', 'pet-revive-scroll-status', 'pet-revive-scroll-preview')
ITEMS = [(8326,1),(8593,99),(8115,10),(5904,1),(5905,1),(5906,1),
         (5907,1),(5908,1),(5908,1),(5909,1),(5909,1),(5910,1)]


def hashes():
    result = base.hashes()
    for path in (Path(__file__), ROOT/'tests/unit/test_pet_revive_scroll_live_harness.py'):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')



def tool_tree_sources(source, commit):
    """Tracked bytes must belong to the frozen tool commit; cache hashes stay separate."""
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines()
    required = {'tests/browser/test_pet_revive_scroll_live.py','tests/unit/test_pet_revive_scroll_live_harness.py',
                'web/pet-revive-scroll-ui.js','web/index.html','gateway/pet_revive_scroll.py','gateway/pet_revive_scroll_session.py'}
    require(required <= set(names) and required <= set(source), 'Frozen tree lacks required integration')
    result = {}
    for name in sorted(set(names) & set(source)):
        raw = observe.subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == source[name], 'Tool tree differs from frozen bytes')
        result[name] = source[name]
    return result


def ui_sources(source):
    require(all(('web/index.html' if p == '/' else 'web'+p) in source for p in REQUIRED_STATIC), 'Required production source absent')
    html = creation.read_regular(ROOT/'web/index.html', 1024*1024).decode('utf-8')
    js = creation.read_regular(ROOT/'web/pet-revive-scroll-ui.js', 1024*1024).decode('utf-8')
    require(all(f'id="{name}"' in html for name in UI_IDS)
            and '/api/pets/revive/scroll' in js and 'pet_revive_scroll' in js, 'T350 production controls not integrated')


def packet_row(row):
    """Reparse actual 120B origin; no synthetic network or lifecycle evidence."""
    import sys
    sys.path.insert(0, str(ROOT/'gateway'))
    try:
        from pet_view import PetView
        from owner_pet_session import _rows
    finally:
        sys.path.pop(0)
    require(type(row) is dict and type(row.get('generation')) is int and row['generation'] > 0,
            'Current full generation required')
    raw_hex = row.get('record_hex')
    require(type(raw_hex) is str and re.fullmatch('[0-9a-f]{240}',raw_hex), 'Actual complete 120B required')
    raw = bytes.fromhex(raw_hex)
    projected = PetView.from_packet(b'\x67'+raw).public()
    expected = _rows({'row':dict(generation=row['generation'],projection=projected)})['row']
    # T619 schema addition: retain exact validation of pre-growth archived rows.
    growth_fields=('experience','base_experience','next_experience')
    if not any(field in row for field in growth_fields):
        for field in growth_fields:expected.pop(field)
    require(digest(row) == digest(expected), 'Current full row differs from actual packet')
    require(row['storage'] == 1 and row['variant'] == 1 and row['equipment_slots'] == 0, 'Dormant zero equipment slots required')
    return raw


def initial_assets(state, epoch):
    public = base.public_assets(state, epoch)
    expected_pets = {1:(208,16), 2:(208,16), 3:(208,16), 4:(327,38), 5:(278,35), 19:(341,38)}
    require(set(public['pets']) == {f'1:{i}' for i in expected_pets}, 'Current six post-swap pocket addresses differ')
    for slot, profile in expected_pets.items():
        row = public['pets'][f'1:{slot}']
        packet_row(row)
        require(type(row['slot']) is int and row['slot'] == slot
                and (row['resource'], row['level']) == profile, 'Fixed pet profile/address differs')
    pocket = public['inventory']['pocket']
    require(set(pocket) == {str(i) for i in range(12)}, 'Fixed item addresses differ')
    for slot, (item, count) in enumerate(ITEMS):
        require(all(type(pocket[str(slot)].get(k)) is int and pocket[str(slot)][k] == v
                    for k,v in dict(slot=slot,item=item,count=count).items()), 'Fixed inventory differs')
    require(pocket['0'].get('duration') == 10800, 'Protected item duration differs')
    scroll = dict(slot=2,item=8115,count=10,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    require(reentry.exact_fields(pocket['2'],scroll) and digest(pocket['2']) == digest(scroll), 'Ordinary8115 count10 required')
    return public


def revived_row(row):
    # Compute the expected projection from real origin bytes; never feed a
    # manufactured packet into the running gateway or browser.
    import sys
    sys.path.insert(0, str(ROOT/'gateway'))
    try:
        from pet_view import PetView
        from owner_pet_session import _rows
    finally:
        sys.path.pop(0)
    raw = packet_row(row)
    projection = PetView.from_packet(b'\x67'+raw).revived().public()
    return _rows({'1:1':dict(generation=row['generation'],projection=projection)})['1:1']

def compare_assets(before, after, *, revived=False, partial=False):
    """Only target A4 projection and ordinary source count10->9 may differ."""
    expected = copy(before)
    expected['pets']['1:1'] = revived_row(before['pets']['1:1'])
    expected['inventory']['pocket']['2']['count'] = 9
    if revived:
        require(digest(after) == digest(expected), 'Complete after-state differs')
        row = after['pets']['1:1']
        require(row['variant'] == 0 and row['hp'] == row['max_hp']
                and row['stats'][10:12] == row['stats'][12:14], 'Target not full HP/MP revived')
        return
    permitted_states = [before]
    if partial:
        a4_only = copy(before)
        a4_only['pets']['1:1'] = copy(expected['pets']['1:1'])
        permitted_states += [a4_only, expected]
    require(any(digest(after) == digest(v) for v in permitted_states), 'Unexpected asset change or reverse scroll decrement')

def idle(state):
    base.idle(state)
    require(state.get('pet_revive_service') == dict(service=None,pending=None,uncertain=False,quotes=[]), 'NPC revive flow exists')
    require(base.motion(state)['cell'] == base.motion(state)['target'], 'Stationary player required')
    require(state.get('pet_revive_operation') is None and state.get('pet_revive_scroll_operation') is None
            and state.get('pet_revive_scroll_operations') == [], 'Prior economic receipt in current process')

def audit(state, submitted=False, selected=True, complete=False):
    counts = selection.counters(state)
    sent = counts.get('zone:send:195',0)
    require(sent <= int(submitted) and (not complete or sent == int(submitted)), 'Single C3 budget differs')
    projected = dict(state,packet_counts={k:v for k,v in counts.items() if k != 'zone:send:195'})
    reentry.audit_packets(projected,selected=selected,complete=complete)
    for opcode, maximum in ((102,1),(103,6),(104,1)):
        count = counts.get(f'zone:receive:{opcode}',0)
        require(count <= maximum and (not complete or not selected or count == maximum), 'One complete six-pet entry required')
    require(counts.get('zone:receive:145',0) == 0, 'No pet removal allowed')
    require(counts.get('zone:receive:164',0) <= int(submitted)
            and counts.get('zone:receive:133',0) <= int(submitted), 'Unexpected A4/85 count')
    return counts

def intent(body, epoch, baseline):
    require(type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
            and body['request_id'] != base.REWARD_ID, 'Fresh scroll request ID required')
    expected = dict(epoch=epoch,request_id=body['request_id'],item_slot=2,pocket_slot=1,
                    expected_item=baseline['inventory']['pocket']['2'],
                    expected_source=baseline['pets']['1:1'],expected_gold=0)
    require(reentry.exact_fields(body,expected) and digest(body) == digest(expected), 'Exact seven-field current scroll intent required')
    return copy(expected)


def confirmed(state, before, body, counts_before):
    base.owner(state,body['epoch'])
    after = reward.public_snapshot(state)
    compare_assets(before,after,revived=True)
    expected = dict(kind='pet_revive_scroll',request_id=body['request_id'],item_slot=2,pocket_slot=1,
                    source_generation=body['expected_source']['generation'],item_count_before=10,
                    gold_before=0,epoch=body['epoch'],status='confirmed')
    require(reentry.exact_fields(state.get('pet_revive_scroll_operation'),expected)
            and digest(state['pet_revive_scroll_operation']) == digest(expected)
            and state.get('pet_revive_scroll_operations') == [expected], 'Unique authoritative confirmed receipt required')
    counts = audit(state,True,complete=True)
    require(all(counts.get(k,0)-counts_before.get(k,0) == 1
                for k in ('zone:send:195','zone:receive:164','zone:receive:133')), 'One C3, actual A4 and actual85 required')
    return dict(receipt=copy(expected),item_count_before=10,item_count_after=9,target=copy(after['pets']['1:1']),
                packet_counts_before=copy(counts_before),packet_counts_after=copy(counts),
                ordering_source='T349/T351 authoritative A4-before-85 observer; counters alone do not prove order',
                raw_wire_capture=False,persistence_verified=False)



class Budget:
    def __init__(self):
        self.used = set()
    def claim(self,path):
        require(path in POSTS, 'Forbidden POST')
        key = 'close' if path in ('/api/logout','/api/characters/cancel') else path
        require(key not in self.used, 'Already attempted; never resend')
        self.used.add(key)


def permitted(method,url,static,stage,owned,body=None,identity=None,baseline=None):
    if method != 'POST' or urlsplit(url).path != SCROLL:
        return reentry.permitted_request(method,url,static,stage,owned,body,identity)
    if url != ORIGIN+SCROLL or stage != 'submit' or not owned or not selection.cancel_body(identity) or baseline is None:
        return False
    try:
        intent(body,identity['epoch'],baseline)
        return True
    except (AssertionError,KeyError,TypeError,ValueError):
        return False


# Read existing public UI fields only; no commands or event dispatch through JS.
UI_VIEW = '''()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 same_world:petReviveScrollUI.world===gameplay.world,busy:petReviveScrollUI.busy,
 item:document.getElementById('pet-revive-scroll-item').value,
 source:document.getElementById('pet-revive-scroll-source').value,
 confirm_disabled:document.getElementById('pet-revive-scroll-confirm').disabled,
 cancel_disabled:document.getElementById('pet-revive-scroll-cancel').disabled,
 preview:document.getElementById('pet-revive-scroll-preview').textContent,
 status:document.getElementById('pet-revive-scroll-status').textContent,
 operation:petReviveScrollUI.operation,pets:petReviveScrollUI.world?.pets,
 inventory:petReviveScrollUI.world?.inventory})'''



class Run(base.Run):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.budget = Budget()
        self.scroll_intent = self.counts_before = None
        self.refreshes = 0
        self.report.update(tool='T354',read_only_service=False,first_grant=False,revived=False,
            item_slot=2,pocket_slot=1,expected_uid=1,uid_is_root_attestation=True,
            authorize_one_scroll_consumption_attested=True,user_authorization_is_external=True,
            summoned=False,persistence_verified=False,actual_loaded_static_sha256=self.report['assets'],
            limits=['One normal login/slot1 selection, preview/cancel zero POST, one ordinary8115 consumption and normal logout.',
                    'No repeat, second scroll, NPC payment, summon, move, SQL, process control, reentry or fault injection.',
                    'Root independently attests user authorization, lease and loaded process provenance.',
                    'Actual A4/85 counters plus authoritative receipt and full public diff; no raw wire capture or persistence claim.',
                    'At most one ordinary browser reload after confirmation; reload must not emit another C3.'])
        for key in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(key,None)



    def capture_owned_observation(self,s):
        # Keep a bounded own-state observation even when gateway recovery has
        # already lowered ready, or UI/HTTP failed before inspect could run.
        # This records evidence only; it does not certify success or ownership.
        world = s.get('world')
        if (self.owned is True and selection.owned_context(s,self.epoch,0)
                and type(world) is dict and world.get('map') == '057'
                and world.get('player',{}).get('name') == '1707120701'
                and type(world['player'].get('type')) is int and world['player']['type'] == 0):
            self.report['last_owned_observation'] = dict(
                epoch=s['epoch'],phase=s.get('phase'),ready=s.get('ready'),
                public={key:copy(world.get(key)) for key in reward.FIELDS if key != 'epoch'},
                operation=copy(s.get('pet_revive_scroll_operation')),
                packet_counts=selection.counters(s))
            self.save()

    def inspect(self,s):
        self.capture_owned_observation(s)
        base.owner(s,self.epoch)
        audit(s,SCROLL in self.budget.used,selected=self.stage != 'login')
        if s.get('phase') == 'online' and s.get('ready') is True:
            # Retain raw own public even if unexpected pet count makes validation fail.
            current = reward.public_snapshot(s)
            self.report['last_public'] = current
            self.save()
            if self.baseline is not None:
                compare_assets(self.baseline,current,partial=SCROLL in self.budget.used)
                if 'after_public' in self.report:
                    require(digest(current) == digest(self.report['after_public']), 'Confirmed full after-state changed')
            if hasattr(self,'initial_receipt'):
                current_receipt = base.original_receipt(s)
                self.report['original_receipt_last'] = current_receipt
                require(digest(current_receipt) == digest(self.initial_receipt), 'Original reward receipt changed')
            op = s.get('pet_revive_scroll_operation')
            if self.scroll_intent is not None and op is not None:
                require(op.get('request_id') == self.scroll_intent['request_id']
                        and op.get('status') in ('pending','confirmed'), 'Scroll unknown or conflict; never resend')
        return s

    def guard(self,route):
        req = route.request
        try:
            self.check_time()
            self.http_count += 1
            require(self.http_count <= 1200, 'Browser request budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity,self.baseline), 'Request outside allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Previous browser error')
                unchanged(self.source,self.head)
                s = self.state()
                if path == '/api/login':
                    self.offline_preflight(s)
                    op,_ = self.journal(self.offline_epoch)
                    require(digest(op) == digest(self.initial_operation), 'Original operation changed before login')
                else:
                    self.inspect(s)
                if path == '/api/characters/select':
                    require(reentry.lobby(s,self.epoch,self.old_hash) == self.identity, 'Lobby changed')
                if path == SCROLL:
                    idle(s)
                    current = initial_assets(s,self.epoch)
                    compare_assets(self.baseline,current)
                    require(self.report.get('cancel_zero_post') is True and self.scroll_intent is None, 'Cancel proof or fresh intent missing')
                    self.scroll_intent = intent(body,self.epoch,current)
                    self.counts_before = audit(s)
                    require(body['request_id'] not in {base.REWARD_ID, self.request_id}, 'Request ID reused')
                    self.request_id = body['request_id']
                    self.report.update(scroll_intent=self.scroll_intent,before_scroll_public=current,counts_before=self.counts_before)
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

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path == SCROLL:
            self.report['responses'].append(dict(path=SCROLL,status=reply.status,stage=self.stage))

    def shot(self,name):
        path = self.out/name
        self.page.locator('#pet-revive-scroll-panel').screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='pet_revive_scroll_panel_only'))

    def select_pair(self):
        self.page.locator('#pet-revive-scroll-item').select_option('2')
        self.page.locator('#pet-revive-scroll-source').select_option('1')
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['item'] == '2' and view['source'] == '1'
                and view['confirm_disabled'] is False and view['cancel_disabled'] is False
                and '为口袋槽 1' in view['preview'] and '消耗物品槽 2' in view['preview']
                and '数量 10 → 9' in view['preview'] and '满HP仍会消耗' in view['preview']
                and digest(view['pets']) == digest(self.baseline['pets'])
                and digest(view['inventory']) == digest(self.baseline['inventory']), 'Actual UI preview differs')
        return view

    def check_confirmed_ui(self, state):
        operation = state['pet_revive_scroll_operation']
        self.page.wait_for_function('v=>JSON.stringify(petReviveScrollUI.operation)===JSON.stringify(v)&&!petReviveScrollUI.busy',arg=operation)
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['same_world'] is True and view['busy'] is False
                and view['ready'] is True and view['operation'] == operation
                and digest(view['pets']) == digest(state['world']['pets'])
                and digest(view['inventory']) == digest(state['world']['inventory'])
                and '服务器已完整确认' in view['status'], 'UI lacks authoritative confirmation')
        return view

    def cleanup(self):
        self.opener.end,self.opener.remaining = time.monotonic()+35,8
        current = self.state()
        # A response wait can fail after C3 was handled. Preserve this final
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
        close = reward.cleanup_owned(self.opener,self.state,*self.close_observation,self.budget,record)
        self.report['closes'].append(close)
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,self.epoch+1

    def normal(self):
        before = self.state()
        self.report['offline_preflight'], self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'] = True
        self.closed_epoch = self.offline_epoch
        self.initial_operation, raw_hash = self.journal(self.offline_epoch)
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=digest(self.initial_operation), journal_sha256_before=raw_hash)
        self.record('offline_before', before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True, timeout=15000, args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')
        context.route('**/*', self.guard)
        context.route_web_socket('**/*', lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
        self.report['browser'] = dict(version=self.browser.version)
        self.page = context.new_page()
        self.page.set_default_timeout(10000)
        self.page.on('pageerror', lambda e:self.report['errors'].append(dict(source='pageerror', **safe_error(e))))
        self.page.on('response', self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.petReviveScrollUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay&&!!document.getElementById("pet-revive-scroll-panel")')
        self.stage = 'login'
        self.click('#character-login', '/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity = reentry.lobby(waiting, self.epoch, self.old_hash)
        self.capture_close(waiting)
        self.record('actual02_protected_identity', waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id', arg=self.identity['selection_id'])
        self.stage = 'select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click()
        require(reply.value.status == 200, 'Selection HTTP failed')
        s = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.capture_close(s)
        idle(s)
        self.baseline = initial_assets(s, self.epoch)
        self.report['before_public'] = self.baseline
        self.initial_receipt = base.original_receipt(s)
        self.report['original_receipt_before'] = self.initial_receipt
        self.save()
        self.page.wait_for_function('e=>petReviveScrollUI.world===gameplay.world&&worldPreview.live.epoch===e&&worldPreview.live.ready&&!document.getElementById("pet-revive-scroll-item").disabled',arg=self.epoch)
        self.stage = 'ui_navigation'
        self.page.locator('[data-panel-target="pets-panel"]').click()
        self.page.wait_for_function('()=>document.getElementById("pets-panel").hidden===false')
        self.stage = 'cancel_preview'
        posts_before = len([r for r in self.report['requests'] if r['method'] == 'POST'])
        self.report['cancel_preview'] = self.select_pair()
        self.page.locator('#pet-revive-scroll-cancel').click()
        view = self.page.evaluate(UI_VIEW)
        require(view['confirm_disabled'] is True and view['cancel_disabled'] is True
                and view['operation'] is None and '已取消预览，未发送卷轴复活请求' in view['status'], 'Local cancel not reflected')
        self.inspect(self.state())
        require(len([r for r in self.report['requests'] if r['method'] == 'POST']) == posts_before
                and SCROLL not in self.budget.used and not self.report['errors'], 'Cancel submitted a request')
        self.report.update(cancel_zero_post=True,cancel_view=view)
        self.shot('01-cancel.png')
        self.stage = 'preview'
        self.report['submit_preview'] = self.select_pair()
        self.shot('02-preview.png')
        self.stage = 'submit'
        self.click('#pet-revive-scroll-confirm',SCROLL)
        require(self.scroll_intent is not None, 'Scroll not captured by HTTP guard')
        s = self.wait(lambda s:(s.get('pet_revive_scroll_operation') or {}).get('status') == 'confirmed')
        self.report['confirmation_evidence'] = confirmed(s,self.baseline,self.scroll_intent,self.counts_before)
        self.report['after_public'] = reward.public_snapshot(s)
        self.report['confirmed_view'] = self.check_confirmed_ui(s)
        self.shot('03-confirmed.png')
        last = self.inspect(self.state())
        confirmed(last,self.baseline,self.scroll_intent,self.counts_before)
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Actual required static responses absent')
        self.stage = 'refresh'
        require(self.refreshes == 0, 'Only one browser reload allowed')
        self.refreshes += 1
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.petReviveScrollUI&&worldPreview.live.ready')
        self.page.locator('[data-panel-target="pets-panel"]').click()
        refreshed = self.inspect(self.state())
        self.report['refresh_confirmation'] = confirmed(refreshed,self.baseline,self.scroll_intent,self.counts_before)
        self.report['refreshed_view'] = self.check_confirmed_ui(refreshed)
        refresh_counts = audit(refreshed,True,complete=True)
        require(all(refresh_counts.get(key,0) == self.report['confirmation_evidence']['packet_counts_after'].get(key,0)
                    for key in ('zone:send:195','zone:receive:164','zone:receive:133')),
                'Scroll packets changed across browser reload')
        self.report['refresh_zero_c3'] = True
        self.shot('04-refreshed.png')
        self.stage = 'logout'
        self.click('#live-disconnect','/api/logout')
        ended = self.state()
        self.report['closes'].append(reward.validate_closed(ended,*self.close_observation))
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,ended['epoch']
        audit(ended,True,complete=True)
        base.unselected_receipts(ended)
        self.record('normally_closed',ended)
        final,raw_hash = self.journal(ended['epoch'])
        self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash)
        require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
        paths = [r['path'] for r in self.report['requests'] if r['method'] == 'POST']
        require(paths == ['/api/login','/api/characters/select',SCROLL,'/api/logout'], 'POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed',bounded_scroll_confirmed=True,revived=True,other_assets_unchanged=True,original_reward_unchanged=True)

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed', failed_stage=self.stage, error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error), root_action_required=True)
            for obj, method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as error:
                        self.report['errors'].append(dict(source='browser_cleanup', **safe_error(error)))
            if self.closed_epoch is not None and hasattr(self, 'initial_operation'):
                try:
                    final, raw_hash = self.journal(self.closed_epoch)
                    self.report.update(original_reward_operation_sha256_after=digest(final), journal_sha256_after=raw_hash)
                    require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
                    self.report['original_reward_unchanged'] = True
                except BaseException as error:
                    self.report.update(status='failed', reward_integrity_error=safe_error(error))
            try:
                unchanged(self.source, self.head)
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True, assets_stable=True, source_sha256_end=self.source, commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed', source_hashes_stable=False, source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch(r't354-pet-revive-scroll-[A-Za-z0-9_-]+', out.name)
            and not out.exists(), 'Fresh dedicated var directory required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('exclusive-root-lease','authorize-one-scroll-consumption','print-source-digest','fresh-start'):
        p.add_argument('--'+name, action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output'):
        p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections'):
        p.add_argument('--'+name, type=int)
    return p


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k != 'print_source_digest'), 'Digest cannot execute')
        print(digest(hashes()))
        return 0
    require(args.exclusive_root_lease and args.authorize_one_scroll_consumption and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch > 0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections == 0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch > 0 and args.expected_zone_connections in (1,2))),
            'Explicit root lease/one-scroll-consumption/offline and fresh-or-closed attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source identity required')
    if not args.fresh_start:
        reward.close_identity(args.expected_close_epoch, args.expected_offline_epoch-1, args.expected_zone_connections)
    source, head = hashes(), selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    ui_sources(source)
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    require({'gateway/pet_revive_scroll.py','gateway/pet_revive_scroll_session.py'} <= loaded.keys(), 'Loaded commit lacks scroll integration')
    old_hash = reentry.pinned_creation()
    out = fresh_output(args.output)
    out.mkdir(exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,fresh_start=args.fresh_start)
    run.report['tool_tracked_tree_sha256'] = tracked
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed', failed_stage='preflight', error=safe_error(error))))
        raise SystemExit(1)

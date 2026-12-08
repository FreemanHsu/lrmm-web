"""T292 PREPARED ONLY: one root-owned normal-UI pocket move 0 -> empty 19.

Import/help/digest are offline; flags do not grant a live lease. No retry,
restore, second move, summon, revive, reward, SQL, console or process control.
Root must independently review/deploy/freeze sources and attest current owner.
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
_spec = importlib.util.spec_from_file_location('t292_read_helpers', Path(__file__).with_name('test_pet_revive_read_live.py'))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
observe, reward, menu, reentry = base.observe, base.reward, base.menu, base.reentry
selection, creation, helper = base.selection, base.creation, base.helper
require, digest, ORIGIN, copy, safe_error = base.require, base.digest, base.ORIGIN, base.copy, base.safe_error
MOVE = '/api/pets/move'
POSTS = reentry.POST_API | {MOVE}
REQUIRED_STATIC = {'/', '/pet-ui.js', '/live-connection.js', '/map-object-renderer.js'}
UI_IDS = ('pet-move-panel', 'pet-move-source', 'pet-move-target', 'pet-move-confirm',
          'pet-move-cancel', 'pet-move-status', 'pet-move-preview')
ITEMS = [(8326,1),(8593,99),(8115,10),(5904,1),(5905,1),(5906,1),
         (5907,1),(5908,1),(5908,1),(5909,1),(5909,1),(5910,1)]


def hashes():
    result = base.hashes()
    for path in (Path(__file__), ROOT/'tests/unit/test_pet_pocket_move_live_harness.py'):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')



def tool_tree_sources(source, commit):
    """Tracked bytes must belong to the frozen tool commit; cache hashes stay separate."""
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines()
    required = {'tests/browser/test_pet_pocket_move_live.py','tests/unit/test_pet_pocket_move_live_harness.py',
                'web/pet-ui.js','web/index.html','gateway/pet_pocket_move.py','gateway/pet_pocket_move_session.py'}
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
    js = creation.read_regular(ROOT/'web/pet-ui.js', 1024*1024).decode('utf-8')
    require(all(f'id="{name}"' in html for name in UI_IDS)
            and '/api/pets/move' in js and 'pet_pocket_move' in js, 'T290 production controls not integrated')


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
    require(set(public['pets']) == {f'1:{i}' for i in range(6)}, 'Initial six pocket addresses differ')
    pets = list(public['pets'].values())
    for key,row in public['pets'].items():
        packet_row(row)
        require(key == f"1:{row['slot']}", 'Pet address/key differs')
    require(sorted((p['resource'],p['level']) for p in pets) == [(208,16)]*3+[(278,35),(327,38),(341,38)], 'Fixed pet profile differs')
    require(public['pets']['1:0']['resource'] == 208 and public['pets']['1:0']['slot'] == 0, 'Fixed source differs')
    pocket = public['inventory']['pocket']
    require(set(pocket) == {str(i) for i in range(12)}, 'Fixed item addresses differ')
    for i,(item,count) in enumerate(ITEMS):
        row = pocket[str(i)]
        require(all(type(row.get(k)) is int and row[k] == v for k,v in dict(slot=i,item=item,count=count).items()), 'Fixed inventory differs')
    require(pocket['0'].get('duration') == 10800, 'Protected item duration differs')
    return public


def compare_assets(before, after, *, moved=False, partial=False):
    """Keep every field exact except the explicitly moved pet address/metadata."""
    a,b = copy(before),copy(after)
    pa,pb = a.pop('pets'),b.pop('pets')
    require(digest(a) == digest(b), 'Non-pet assets changed')
    if not moved and not partial:
        require(digest(pa) == digest(pb), 'Pre-submit pets changed')
        return
    untouched = {k:v for k,v in pa.items() if k != '1:0'}
    require(digest({k:v for k,v in pb.items() if k not in ('1:0','1:19')}) == digest(untouched), 'Other pets changed')
    require(not ('1:0' in pb and '1:19' in pb), 'Source and target both occupied')
    if '1:0' in pb:
        require(not moved and digest(pb) == digest(pa), 'Source must be absent after confirmation')
    elif '1:19' in pb:
        raw = packet_row(pb['1:19'])
        require(raw[:2] == bytes((1,19)) and raw[2:] == packet_row(pa['1:0'])[2:]
                and pb['1:19']['generation'] > max(p['generation'] for p in pa.values()), 'New target record differs')
    else:
        require(partial and not moved and len(pb) == 5, 'Only pending source removal allowed')
    if moved:
        require(set(pb) == set(untouched)|{'1:19'}, 'Confirmed addresses differ')


def idle(state):
    base.idle(state)
    require(state.get('pet_revive_service') == dict(service=None,pending=None,uncertain=False), 'Revive flow exists')
    require(base.motion(state)['cell'] == base.motion(state)['target'], 'Stationary player required')


def audit(state, submitted=False, selected=True, complete=False):
    counts = selection.counters(state)
    sent = counts.get('zone:send:131',0)
    require(sent <= int(submitted) and (not complete or sent == int(submitted)), 'Single 83 budget differs')
    projected = dict(state,packet_counts={k:v for k,v in counts.items() if k != 'zone:send:131'})
    reentry.audit_packets(projected,selected=selected,complete=complete)
    return counts


def intent(body, epoch, baseline):
    require(type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
            and body['request_id'] != base.REWARD_ID, 'Fresh move ID required')
    expected = dict(epoch=epoch,request_id=body['request_id'],source_slot=0,target_slot=19,
                    expected_source=baseline['pets']['1:0'],expected_target=None)
    require(reentry.exact_fields(body,expected) and digest(body) == digest(expected), 'Exact six-field current move intent required')
    return copy(expected)


def confirmed(state, before, body, counts_before):
    after = base.public_assets(state,body['epoch'])
    compare_assets(before,after,moved=True)
    expected = dict(kind='pet_pocket_move',request_id=body['request_id'],source_slot=0,target_slot=19,
                    source_generation=body['expected_source']['generation'],target_generation=None,
                    epoch=body['epoch'],status='confirmed')
    require(reentry.exact_fields(state['world'].get('pet_operation'),expected), 'Current authoritative confirmed receipt required')
    counts = audit(state,True,complete=True)
    require(all(counts.get(k,0)-counts_before.get(k,0) == 1 for k in ('zone:receive:145','zone:receive:103')), 'One source91 and target67 required')
    return dict(receipt=copy(expected),source_absent=True,target_record=copy(after['pets']['1:19']),
                packet_counts_before=copy(counts_before),packet_counts_after=copy(counts),
                ordering_source='T287/T289 authoritative confirmed observer; public counters alone do not prove order',
                raw_wire_capture=False)


class Budget:
    def __init__(self):
        self.used = set()
    def claim(self,path):
        require(path in POSTS, 'Forbidden POST')
        key = 'close' if path in ('/api/logout','/api/characters/cancel') else path
        require(key not in self.used, 'Already attempted; never resend')
        self.used.add(key)


def permitted(method,url,static,stage,owned,body=None,identity=None,baseline=None):
    if method != 'POST' or urlsplit(url).path != MOVE:
        return reentry.permitted_request(method,url,static,stage,owned,body,identity)
    if url != ORIGIN+MOVE or stage != 'submit' or not owned or not selection.cancel_body(identity) or baseline is None:
        return False
    try:
        intent(body,identity['epoch'],baseline)
        return True
    except (AssertionError,KeyError,TypeError,ValueError):
        return False


# Read only public UI state and fixed own-panel controls; never dispatch events or call commands.
UI_VIEW = '''()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 same_world:petUI.world===gameplay.world,busy:petUI.busy,
 source:document.getElementById('pet-move-source').value,target:document.getElementById('pet-move-target').value,
 confirm_disabled:document.getElementById('pet-move-confirm').disabled,
 cancel_disabled:document.getElementById('pet-move-cancel').disabled,
 preview:document.getElementById('pet-move-preview').textContent,
 status:document.getElementById('pet-move-status').textContent,
 operation:petUI.world?.pet_operation,pets:petUI.world?.pets})'''


class Run(base.Run):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.budget = Budget()
        self.move_intent = self.counts_before = None
        self.report.update(tool='T292',read_only_service=False,first_grant=False,revived=False,
            source_slot=0,target_slot=19,expected_uid=1,uid_is_root_attestation=True,swap=False,summoned=False,persistence_verified=False,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One ordinary login/select, local cancel with zero POST, one pocket0 to empty19 move and normal logout.',
                    'No second move, restore, retry, consumption, summon, revive, reward, SQL, console or process control.',
                    'Source/tree hashes and root-attested loaded gateway bytes are separate; process provenance is not self-proven.',
                    'Confirmed receipt plus current full records and 91/67 count deltas; no raw wire capture or permanent pet identity.',
                    'Historical T266 is context only. Current complete assets must be captured fresh. Saving/reentry is another task.'])
        for k in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(k,None)

    def inspect(self,s):
        base.owner(s,self.epoch)
        audit(s,MOVE in self.budget.used,selected=self.stage != 'login')
        if s.get('phase') == 'online' and s.get('ready') is True:
            # Retain raw own public even if unexpected pet count makes validation fail.
            current = reward.public_snapshot(s)
            self.report['last_public'] = current
            self.save()
            if self.baseline is not None:
                compare_assets(self.baseline,current,partial=MOVE in self.budget.used)
                if 'after_public' in self.report:
                    require(digest(current) == digest(self.report['after_public']), 'Confirmed full after-state changed')
            if hasattr(self,'initial_receipt'):
                current_receipt = base.original_receipt(s)
                self.report['original_receipt_last'] = current_receipt
                require(digest(current_receipt) == digest(self.initial_receipt), 'Original reward receipt changed')
            op = s['world'].get('pet_operation')
            if self.move_intent is not None and op is not None:
                require(op.get('request_id') == self.move_intent['request_id']
                        and op.get('status') in ('pending','confirmed'), 'Move unknown or conflict; never resend')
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
                if path == MOVE:
                    idle(s)
                    current = initial_assets(s,self.epoch)
                    compare_assets(self.baseline,current)
                    require(self.report.get('cancel_zero_post') is True and self.move_intent is None, 'Cancel proof or fresh intent missing')
                    self.move_intent = intent(body,self.epoch,current)
                    self.counts_before = audit(s)
                    require(body['request_id'] not in {base.REWARD_ID, self.request_id}, 'Request ID reused')
                    self.request_id = body['request_id']
                    self.report.update(move_intent=self.move_intent,before_move_public=current,counts_before=self.counts_before)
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
        if urlsplit(reply.url).path == MOVE:
            self.report['responses'].append(dict(path=MOVE,status=reply.status,stage=self.stage))

    def shot(self,name):
        path = self.out/name
        self.page.locator('#pet-move-panel').screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='pet_move_panel_only'))

    def select_pair(self):
        self.page.locator('#pet-move-source').select_option('0')
        self.page.locator('#pet-move-target').select_option('19')
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['source'] == '0' and view['target'] == '19'
                and view['confirm_disabled'] is False and view['cancel_disabled'] is False
                and '整只移动：槽 0' in view['preview'] and '空口袋槽 19' in view['preview']
                and digest(view['pets']) == digest(self.baseline['pets']), 'Actual UI preview differs')
        return view

    def cleanup(self):
        self.opener.end,self.opener.remaining = time.monotonic()+35,8
        current = self.state()
        if not helper.is_offline(current):
            # Only extend the captured same login attempt; never adopt new ownership.
            base.owner(current,self.epoch)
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
        self.page.wait_for_function('()=>!!window.petUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay&&!!document.getElementById("pet-move-panel")')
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
        self.page.wait_for_function('e=>petUI.world===gameplay.world&&worldPreview.live.epoch===e&&worldPreview.live.ready&&!document.getElementById("pet-move-source").disabled',arg=self.epoch)
        self.stage = 'cancel_preview'
        posts_before = len([r for r in self.report['requests'] if r['method'] == 'POST'])
        self.report['cancel_preview'] = self.select_pair()
        self.page.locator('#pet-move-cancel').click()
        view = self.page.evaluate(UI_VIEW)
        require(view['confirm_disabled'] is True and view['cancel_disabled'] is True
                and view['operation'] is None and '已取消选择，未发送请求' in view['status'], 'Local cancel not reflected')
        self.inspect(self.state())
        require(len([r for r in self.report['requests'] if r['method'] == 'POST']) == posts_before
                and MOVE not in self.budget.used and not self.report['errors'], 'Cancel submitted a request')
        self.report.update(cancel_zero_post=True,cancel_view=view)
        self.shot('01-cancel.png')
        self.stage = 'preview'
        self.report['submit_preview'] = self.select_pair()
        self.shot('02-preview.png')
        self.stage = 'submit'
        self.click('#pet-move-confirm',MOVE)
        require(self.move_intent is not None, 'Move not captured by HTTP guard')
        s = self.wait(lambda s:(s.get('world',{}).get('pet_operation') or {}).get('status') == 'confirmed')
        self.report['confirmation_evidence'] = confirmed(s,self.baseline,self.move_intent,self.counts_before)
        self.report['after_public'] = reward.public_snapshot(s)
        self.page.wait_for_function('v=>JSON.stringify(petUI.world?.pet_operation)===JSON.stringify(v)&&!petUI.busy',arg=s['world']['pet_operation'])
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['same_world'] is True and view['busy'] is False
                and view['ready'] is True and view['operation'] == s['world']['pet_operation']
                and digest(view['pets']) == digest(s['world']['pets']) and '服务器已确认' in view['status'], 'UI lacks authoritative confirmation')
        self.report['confirmed_view'] = view
        self.shot('03-confirmed.png')
        last = self.inspect(self.state())
        confirmed(last,self.baseline,self.move_intent,self.counts_before)
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Actual required static responses absent')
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
        require(paths == ['/api/login','/api/characters/select',MOVE,'/api/logout'], 'POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed',bounded_move_confirmed=True,other_assets_unchanged=True,original_reward_unchanged=True)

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
    require(out.parent == ROOT/'var' and re.fullmatch(r't292-pet-pocket-move-[A-Za-z0-9_-]+', out.name)
            and not out.exists(), 'Fresh dedicated var directory required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('exclusive-root-lease','allow-pocket-move','print-source-digest','fresh-start'):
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
    require(args.exclusive_root_lease and args.allow_pocket_move and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch > 0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections == 0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch > 0 and args.expected_zone_connections in (1,2))),
            'Explicit root lease/one-move/offline and fresh-or-closed attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source identity required')
    if not args.fresh_start:
        reward.close_identity(args.expected_close_epoch, args.expected_offline_epoch-1, args.expected_zone_connections)
    source, head = hashes(), selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    ui_sources(source)
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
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

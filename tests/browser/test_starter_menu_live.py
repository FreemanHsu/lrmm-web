"""T216 root-only normal NPC383 open/close; preparation never executes this CLI.

One login, one fixed slot selection, one open, one local close, one logout.
Only pure T212/T193 helpers are reused; neither earlier main is called.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reentry = load(Path(__file__).with_name('test_created_character_reentry_live.py'), 't216_reentry')
archive = load(ROOT/'tools/verify_starter_source_archive.py', 't216_archive')
helper, selection, creation = reentry.helper, reentry.selection, reentry.creation
require, digest, safe_error = reentry.require, reentry.digest, reentry.safe_error
ORIGIN, NEW = reentry.ORIGIN, reentry.NEW
NPC_POST = {'/api/npc/open', '/api/npc/close'}
POST_API = reentry.POST_API | NPC_POST


def hashes():
    result = reentry.hashes()
    for path in (Path(__file__), Path(archive.__file__), archive.ARCHIVE):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path, 128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def original_menu():
    value, _ = archive.load_archive()  # Byte-pinned repository fixture, never full-source mode.
    function = archive.LuaReader(bytes.fromhex(value['quest534']['hex'])).prototype()['children'][0]
    texts = []
    for pc, register in ((11, 4), (13, 6)):
        word = function['code'][pc-1]
        require(archive.instruction(word)[:2] == (1, register), 'Original menu LOADK differs')
        text = function['constants'][word >> 14]
        require(type(text) is str, 'Original menu constant missing')
        texts.append(text)
    return [dict(id=i, text=t, text_encoding_valid=True) for i, t in zip((0, 2), texts)]


class Once(reentry.Once):
    def claim(self, path):
        if path in NPC_POST:
            require(path not in self.used, 'NPC request already attempted; no resend')
            self.used.add(path)
        else:
            super().claim(path)


def permitted_request(method, url, static, stage, owned, body=None, identity=None, npc=None, request_id=None):
    path = urlsplit(url).path
    if path not in NPC_POST:
        return reentry.permitted_request(method, url, static, stage, owned, body, identity)
    if (url != ORIGIN+path or method != 'POST' or not owned or not selection.cancel_body(identity)
            or type(body) is not dict or type(body.get('request_id')) is not str
            or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', body['request_id']) is None):
        return False
    expected = dict(epoch=identity['epoch'], request_id=body['request_id'])
    if path == '/api/npc/open':
        if stage != 'open' or type(npc) is not dict:
            return False
        expected.update(npc_key=npc['key'], expected_resource=383)
    elif stage != 'close' or body['request_id'] != request_id:
        return False
    return reentry.exact_fields(body, expected)


def passive_packet_projection(state, opened=False, complete=True):
    """Audit the added A6/A7 budget BEFORE passing other counters to T212.

    Only these two known counters are removed for its passive-only assertion;
    real counters are restored in every public snapshot and recorded separately.
    """
    counts = selection.counters(state)
    sent, received = (counts.get(k, 0) for k in ('zone:send:166', 'zone:receive:167'))
    require(0 <= received <= sent <= int(opened), 'Unexpected or repeated A6/A7')
    projected = dict(state, packet_counts={k:v for k,v in counts.items()
                                         if k not in ('zone:send:166', 'zone:receive:167')})
    # Called only after our one select was dispatched (login has its own audit).
    # Manager06 can be sent while the old selection projection still exists.
    reentry.audit_packets(projected, selected=True, complete=complete)
    return projected


def snapshot(state, epoch, opened=False):
    projected = passive_packet_projection(state, opened)
    row = reentry.initial_snapshot(projected, epoch)
    world=state['world']
    require(world.get('quests_snapshot_complete') is True and world.get('quests') == {},
            'Dedicated role requires a complete empty actual43 snapshot')
    nickname=world['player'].get('nickname')
    require(type(nickname) is int and 0 <= nickname <= 65535, 'Actual66 title missing')
    require(selection.counters(state).get('zone:receive:67') == 1, 'One actual43 required')
    row.update(quests={}, quests_snapshot_complete=True, nickname=nickname)
    row['packet_counts'] = {k:v for k,v in selection.counters(state).items() if k.startswith('zone:')}
    row['initial_public_sha256'] = digest({k:v for k,v in row.items() if k != 'initial_public_sha256'})
    return row


def target(state, epoch, opened=False):
    snapshot(state, epoch, opened)
    world = state['world']
    player = world['player']
    require(type(player.get('hp')) is int and player['hp'] > 0 and player.get('status') != 1,
            'Current alive character evidence missing')
    motion = [m for m in state['latest'] if m.get('slot') == 0]
    require(len(motion) == 1 and motion[0].get('cell') == [134,157]
            and motion[0].get('target') == [134,157] and motion[0].get('position_valid') is True
            and not motion[0].get('position_requires_resync') and not state.get('pending'),
            'Current stationary position not proven')
    require(not world.get('combat',{}).get('target') and not world.get('pickup_pending')
            and all(world.get(k) is None for k in ('inventory_operation','skill_operation','shop_operation','pet_operation')),
            'Concurrent action present')
    npcs = [e for e in world['entities'].values() if e.get('kind') == 5 and e.get('resource') == 383]
    require(len(npcs) == 1, 'One actual visible NPC383 required')
    e = npcs[0]
    require(type(e.get('id')) is int and 0 <= e['id'] < 64 and e.get('key') == f"5:{e['id']}"
            and e.get('cell') == [134,151]
            and max(abs(a-b) for a,b in zip(motion[0]['cell'],e['cell'])) <= 16,
            'Actual NPC identity/cell/range differs')
    require(reentry.exact_fields(state.get('npc_capabilities',{}).get('383'), dict(open=True, choices=[])),
            'Expected open-only resource policy missing')
    return {k:e[k] for k in ('key','kind','id','resource','cell')}


def validate_menu(state, epoch, npc, request_id, items):
    require(target(state, epoch, True) == npc, 'NPC changed while waiting')
    flow = state.get('npc_session',{})
    d = flow.get('dialog')
    require(flow.get('pending') is None and flow.get('uncertain') is False and type(d) is dict
            and d.get('npc') == npc['id'] and d.get('resource') == 383 and d.get('request_id') == request_id
            and type(d.get('revision')) is int and d['revision'] > 0 and d.get('items') == items
            and d.get('text') == items[0]['text'] and d.get('text_encoding_valid') is True
            and d.get('options') == items[1:], 'Actual A7 differs from current original menu')
    counts = selection.counters(state)
    require(counts.get('zone:send:166') == 1 and counts.get('zone:receive:167') == 1, 'One actual A6/A7 required')
    return {k:d[k] for k in ('npc','resource','revision','request_id','items','text','text_encoding_valid','options')}


MENU_VIEW = '''()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 quests:gameplay.world.quests,quests_complete:gameplay.world.quests_snapshot_complete,nickname:gameplay.world.player.nickname,
 same_world:npcUI.world===gameplay.world,busy:npcUI.busy,flow:npcUI.flow,
 selected:npcUI.selected,capability:npcUI.capabilities['383'],
 motion_safe:worldPreview.live.motion.get(0)?.position_valid===true&&!worldPreview.live.motion.get(0)?.position_requires_resync,
 hidden:document.getElementById('npc-dialog').hidden,text:document.getElementById('npc-text').textContent,
 text_mode:document.getElementById('npc-text').dataset.textMode,
 close_disabled:document.getElementById('npc-close').disabled,
 options:[...document.querySelectorAll('#npc-options button')].map(b=>({id:+b.dataset.choice,text:b.textContent,disabled:b.disabled}))})'''


def validate_menu_view(view, epoch, npc, dialog, nickname):
    rendered = lambda text: re.sub(r'\r\n?|\n|@', '\n', text)
    require(view.get('epoch') == epoch and view.get('ready') is True and view.get('same_world') is True
            and view.get('motion_safe') is True and view.get('busy') is False and view.get('selected') == npc['key']
            and view.get('capability') == {'open':True,'choices':[]} and view.get('hidden') is False
            and view.get('close_disabled') is False and view.get('text_mode') == 'a7-at-lines-v1'
            and view.get('flow') == dict(dialog=dialog,pending=None,uncertain=False)
            and view.get('text') == rendered(dialog['text'])
            and view.get('options') == [dict(id=2,text=rendered(dialog['options'][0]['text']),disabled=True)],
            'Actual menu UI/disabled choice differs')
    require(view.get('quests') == {} and view.get('quests_complete') is True
            and type(view.get('nickname')) is int and view['nickname'] == nickname,
            'Browser quest/title snapshot differs')


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in ('exclusive-root-lease','allow-starter-menu','print-source-digest'):
        p.add_argument('--'+flag, action='store_true')
    for flag in ('loaded-source-digest','source-commit','output'):
        p.add_argument('--'+flag)
    p.add_argument('--expected-offline-epoch', type=int)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    optins = (args.exclusive_root_lease,args.allow_starter_menu,args.loaded_source_digest,args.source_commit,args.output)
    if args.print_source_digest:
        if any(optins) or args.expected_offline_epoch is not None:
            parser().error('Digest-only mode cannot execute')
        print(digest(hashes()))
        return 0
    if not all(optins) or args.expected_offline_epoch is None or args.expected_offline_epoch < 0:
        parser().error('Root lease, menu permission, frozen commit/digest, offline epoch and fresh output required')
    require(re.fullmatch('[0-9a-f]{40}',args.source_commit) is not None, 'Full frozen commit required')
    source = hashes()
    require(digest(source) == args.loaded_source_digest, 'Loaded digest attestation differs')
    head = selection.commit()
    require(head == args.source_commit, 'Frozen commit differs')
    old_hash, historical, items = reentry.pinned_creation(), reentry.archive_preflight(), original_menu()
    out = helper.fresh_output(args.output)
    require(not any(p.is_symlink() for p in (ROOT/args.output,*(ROOT/args.output).parents)), 'Output symlink refused')
    out.mkdir(parents=True, exist_ok=False)
    run = Run(out, source, head, old_hash, items, args.expected_offline_epoch)
    run.report['archived_save'] = historical
    return run.execute()


class Run:
    """Small normal-UI driver; policy, snapshots and cleanup stay in pure helpers."""
    def __init__(self, out, source, head, old_hash, items, offline_epoch):
        self.out, self.source, self.head, self.old_hash, self.items = out, source, head, old_hash, items
        self.offline_epoch = offline_epoch
        self.stage, self.owned, self.epoch = 'preflight', False, None
        self.identity = self.npc = self.request_id = None
        self.budget, self.static = Once(), helper.static_paths()
        self.browser = self.playwright = self.page = None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), helper.NoRedirect())
        self.report = dict(tool='T216', status='running', actual_game_server=True, synthetic_events=False,
            started_utc=datetime.now(timezone.utc).isoformat(), source_sha256_start=source, commit_start=head,
            source_digest=digest(source), fixed_target=NEW, protected_full_public_row_sha256=old_hash,
            exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
            expected_offline_epoch=offline_epoch, first_entry=False, sql_reexecuted=False,
            steps=[], requests=[], responses=[], errors=[], assets={}, screenshots=[], closes=[], ended_offline=False,
            limits=['One normal login/select/open/close/logout. No select, movement, summon, asset action or SQL.',
                    'Root attests process identity and loaded source; this tool does not discover or restart processes.',
                    'A7 is a received menu, never reward success. VM binding and Windows comparison remain unverified.',
                    'Original choice1 also writes Lua globals name/req; unchanged observed assets do not prove no memory effects.'])

    def save(self):
        (self.out/'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2)+'\n')

    def state(self):
        with self.opener.open(ORIGIN+'/api/state', timeout=5) as reply:
            require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/state', 'State response differs')
            raw = reply.read(4*1024*1024+1)
        require(len(raw) <= 4*1024*1024, 'State size bound exceeded')
        return json.loads(raw, object_pairs_hook=creation.unique_pairs)

    def record(self, label, state):
        self.report['steps'].append(dict(step=label, **reentry.safe_state(state)))
        self.save()

    def wait(self, predicate):
        deadline = time.monotonic()+45
        while time.monotonic() < deadline:
            require(not self.report['errors'], 'Browser error; no retry')
            s = self.state()
            require(type(s.get('retry')) is int and s['retry'] == 0 and s.get('phase') not in ('failed','reconnecting'), 'Retry/failure prohibited')
            require(s.get('epoch') in ((self.epoch-1,self.epoch) if self.stage == 'login' else (self.epoch,)), 'Owned epoch changed')
            if s.get('epoch') == self.epoch:
                if self.stage == 'login':
                    reentry.audit_packets(s, complete=False)
                else:
                    passive_packet_projection(s, '/api/npc/open' in self.budget.used, complete=False)
            if s.get('world'):
                require(s['world']['map'] == '130', 'Unexpected map; never retry')
            if predicate(s):
                return s
            self.page.wait_for_timeout(100)
        raise helper.HarnessFailure('Timed out; outcome unknown, never resend')

    def guard(self, route):
        req = route.request
        try:
            body = req.post_data_json if req.method == 'POST' else None
            require(permitted_request(req.method,req.url,self.static,self.stage,self.owned,body,self.identity,self.npc,self.request_id), 'Request outside fixed allowlist')
            path = urlsplit(req.url).path
            if req.method == 'POST':
                require(not self.report['errors'], 'Earlier error blocks POST')
                unchanged(self.source,self.head)
                s = self.state()
                if path == '/api/login':
                    reentry.offline_preflight(s,self.offline_epoch)
                else:
                    require(selection.owned_context(s,self.epoch,0), 'POST ownership changed')
                if path == '/api/characters/select':
                    require(reentry.lobby(s,self.epoch,self.old_hash) == self.identity, 'Selection changed')
                if path in NPC_POST:
                    require(target(s,self.epoch,path == '/api/npc/close') == self.npc, 'NPC changed before POST')
                    if path == '/api/npc/open':
                        require(s.get('npc_session') == dict(dialog=None,pending=None,uncertain=False), 'Existing NPC session')
                    else:
                        validate_menu(s,self.epoch,self.npc,self.request_id,self.items)
                self.budget.claim(path)  # Consume BEFORE forwarding even if delivery is uncertain.
                if path == '/api/npc/open':
                    self.request_id = body['request_id']
                    self.report['open_intent'] = dict(body, fixed_wire_choice=1)
                if path == '/api/login':
                    self.owned, self.report['ended_offline'] = True, False
            if req.method == 'POST' or path in reentry.READ_API:
                self.report['requests'].append(dict(method=req.method,path=path,stage=self.stage))
                self.save()
            route.continue_()
        except Exception:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage))
            route.abort()

    def response(self, reply):
        path = urlsplit(reply.url).path
        if path in reentry.READ_API | POST_API:
            self.report['responses'].append(dict(path=path,status=reply.status,stage=self.stage))
        if reply.status >= 400 and path != '/favicon.ico':
            self.report['errors'].append(dict(source='http_status',status=reply.status,stage=self.stage))
        if reply.status == 200 and path in self.static and path not in ('/','/favicon.ico'):
            try:
                self.report['assets'][path] = hashlib.sha256(creation.read_regular(ROOT/'web'/path.lstrip('/'),128*1024*1024)).hexdigest()
            except Exception:
                self.report['errors'].append(dict(source='asset_fingerprint',stage=self.stage))

    def click(self, selector, path):
        with self.page.expect_response(lambda r:urlsplit(r.url).path == path) as reply:
            self.page.locator(selector).click()
        require(reply.value.status == 200, 'UI HTTP failed; no resend')

    def normal(self):
        before = self.state()  # First HTTP: existing sessions get zero POST and zero Chrome.
        self.report['offline_preflight'] = reentry.offline_preflight(before,self.offline_epoch)
        self.epoch, self.report['ended_offline'] = before['epoch']+1, True
        self.record('offline_before',before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        self.report['browser'] = dict(version=self.browser.version,channel='actual Chrome executable')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page = context.new_page()
        self.page.set_default_timeout(15000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('!!window.characterSelectionUI&&!!window.npcUI&&!!window.gameplay')
        self.stage = 'login'
        self.page.locator('#character-login').click()
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        self.identity = reentry.lobby(waiting,self.epoch,self.old_hash)
        self.record('actual02_old_and_new',waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id&&characterSelectionUI.confirmButton.disabled',arg=self.identity['selection_id'])
        self.stage = 'select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        require(self.page.evaluate("()=>characterSelectionUI.selectedSlot===1&&characterSelectionUI.selectedName==='1707120701'&&!characterSelectionUI.confirmButton.disabled"), 'Explicit slot1 selection failed')
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.evaluate_handle('()=>characterSelectionUI.confirmButton').as_element().click()
        require(reply.value.status == 200, 'Select HTTP failed')
        online = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.report['initial_public'] = snapshot(online,self.epoch)
        self.npc = target(online,self.epoch)
        self.record('initial_online',online)
        self.page.wait_for_function('worldPreview.live.ready&&npcUI.world===gameplay.world&&!npcUI.busy&&gameplay.images["npc:383"]?.complete&&gameplay.images["npc:383"].naturalWidth>0')
        resource = self.page.evaluate(reentry.NPC_VIEW)
        require(reentry.validate_npc(resource,online,self.report['assets']) is not None, 'Actual NPC renderer resource missing')
        self.report['npc_resource'] = resource  # No world screenshot, no extra renderer image file.
        self.page.locator('#npc-list').select_option(self.npc['key'])
        self.page.wait_for_function('!document.getElementById("npc-open").disabled')
        self.stage = 'open'
        self.click('#npc-open','/api/npc/open')
        current = self.wait(lambda s:s.get('npc_session',{}).get('dialog') is not None)
        dialog = validate_menu(current,self.epoch,self.npc,self.request_id,self.items)
        self.report['actual_a7'] = dialog  # Strict original constants validated BEFORE persisting text.
        self.page.wait_for_function('!npcUI.busy&&!!npcUI.flow.dialog')
        view = self.page.evaluate(MENU_VIEW)
        validate_menu_view(view,self.epoch,self.npc,dialog,self.report['initial_public']['nickname'])
        self.report['menu_ui'] = view
        validate_menu(self.state(),self.epoch,self.npc,self.request_id,self.items)
        file = self.out/'npc383-menu.png'
        self.page.locator('#npc-dialog').screenshot(path=str(file))
        self.report['screenshots'].append(dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),kind='menu_only_dom_crop'))
        self.record('actual_menu',current)
        self.stage = 'close'
        self.click('#npc-close','/api/npc/close')
        closed = self.wait(lambda s:s.get('npc_session') == dict(dialog=None,pending=None,uncertain=False))
        self.page.wait_for_function('!npcUI.busy&&document.getElementById("npc-dialog").hidden&&!npcUI.flow.dialog&&!npcUI.flow.pending')
        counts = selection.counters(closed)
        require(counts.get('zone:send:166') == 1 and counts.get('zone:receive:167') == 1, 'Close sent another A6 or A7 changed')
        self.report['local_close'] = dict(hidden=True,a6_before=1,a6_after=counts['zone:send:166'],game_cancel_sent=False)
        self.report['before_logout_public'] = snapshot(closed,self.epoch,True)
        require(self.report['initial_public']['asset_sha256'] == self.report['before_logout_public']['asset_sha256'], 'Observed assets changed')
        require(self.report['initial_public']['nickname'] == self.report['before_logout_public']['nickname'], 'Observed title changed')
        self.stage = 'logout'
        self.click('#live-disconnect','/api/logout')
        ended = self.state()
        self.report['closes'].append(reentry.validate_closed(ended,self.epoch,['login','manager','zone']))
        passive_packet_projection(ended,True)
        self.page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
        self.owned, self.report['ended_offline'] = False, True
        self.record('normal_closed',ended)
        require([r['path'] for r in self.report['requests'] if r['method']=='POST'] == ['/api/login','/api/characters/select','/api/npc/open','/api/npc/close','/api/logout'], 'Unexpected POST sequence')
        require(any(r['path']=='/api/events' and r['method']=='GET' for r in self.report['requests'])
                and any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']), 'Browser SSE GET/200 missing')
        self.report['status'] = 'passed'

    def execute(self):
        try:
            self.normal()
        except BaseException as e:
            self.report.update(status='failed',failed_stage=self.stage,error=safe_error(e))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    def record(path):
                        self.report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
                        self.save()
                    self.report['closes'].append(reentry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,record))
                    self.report['ended_offline'] = True
                except BaseException as e:
                    self.report.update(cleanup_error=safe_error(e),root_action_required=True)
            for obj, method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as e:
                        self.report['errors'].append(dict(source='browser_cleanup',**safe_error(e)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(creation.read_regular(ROOT/'web'/p.lstrip('/'),128*1024*1024)).hexdigest()==h for p,h in self.report['assets'].items()), 'Loaded assets changed')
                self.report['source_hashes_stable'] = self.report['assets_stable'] = True
            except BaseException as e:
                self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(e))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','error','ended_offline','source_hashes_stable')}))
        return 0 if self.report['status']=='passed' else 1


def cli():
    try:
        return main()
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        return 1


if __name__ == '__main__':
    raise SystemExit(cli())

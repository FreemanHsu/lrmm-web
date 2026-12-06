"""T193 PREPARED ONLY: root-only, one normal first entry of the fixed new role.

Import is inert. First entry may initialize durable assets even if later checks
fail. Never rerun this first-entry tool after dispatch without a new root task.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
CREATION_HELPER = Path(__file__).with_name('test_character_creation_live.py')
_spec = importlib.util.spec_from_file_location('t193_creation', CREATION_HELPER)
creation = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(creation)
selection, helper = creation.selection, creation.helper
require, digest, safe_error = helper.require, helper.digest, helper.safe_error
ORIGIN, NEW = creation.ORIGIN, creation.NEW
CREATION_REPORT = ROOT / 'docs/evidence/t186-character-creation-live-01/report.json'
CREATION_SHA = 'a7805fb183e21708bbc9841cbe0574345eb30c7cc2f02baa09467c775b75c168'
EXPECTED_MAP = '130'  # T187 configuration expectation; actual66 must independently agree.
READ_API = {'/api/config', '/api/state', '/api/events'}
POST_API = {'/api/login', '/api/characters/select', '/api/characters/cancel', '/api/logout'}
PLAYER_FIELDS = ('type', 'level', 'cell', 'gold', 'budget', 'stats', 'color', 'appearance', 'hp', 'max_hp')


def hashes():
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | set(ROOT.glob('web/*.css')) | {
        ROOT / 'web/index.html', Path(__file__).resolve(), CREATION_HELPER, creation.PREPARE,
        creation.prepare.SELECTION_HELPER, selection.HELPER, CREATION_REPORT,
        ROOT / 'tools/check_created_character_save.py', ROOT / 'tools/check_creation_slot.py',
        ROOT / 'tools/check_inventory_save.py', ROOT / 'tools/research_creation_initial_profile.py'}
    # Hash the exact exported target map, including textures. No original resources.
    paths.update(p for p in (ROOT / 'web/maps/130').rglob('*') if p.is_file())
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(creation.read_regular(p, 128*1024*1024)).hexdigest()
            for p in sorted(paths)}


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Source or HEAD changed')


def pinned_creation():
    raw = creation.read_regular(CREATION_REPORT, 1024*1024)
    require(hashlib.sha256(raw).hexdigest() == CREATION_SHA, 'Archived actual T186 differs')
    value = json.loads(raw, object_pairs_hook=creation.unique_pairs)
    require(value.get('tool') == 'T186' and value.get('status') == 'passed'
            and value.get('actual_game_server') is True and value.get('synthetic_events') is False
            and value.get('fixed_target') == NEW and value.get('relogin_listed') is True
            and value.get('ended_offline') is True and value.get('source_hashes_stable') is True,
            'Pinned actual creation prerequisite missing')
    old_hash = value.get('protected_full_public_row_sha256')
    require(type(old_hash) is str and re.fullmatch('[0-9a-f]{64}', old_hash), 'Old02 protection digest missing')
    return old_hash


def validate_save(value, source, now, before):
    require(type(value) is dict and value.get('tool') == 'T190'
            and value.get('status') == 'stored_creation_observed'
            and value.get('read_only') is True and value.get('console_logged_out') is True
            and value.get('inspection_stage') == 'complete' and value.get('creation_fields_match') is True
            and value.get('creation_report_sha256') == CREATION_SHA
            and value.get('exclusive_root_lease_attested') is True
            and value.get('loaded_source_attested_by_root') is True
            and value.get('game_actions') is False and value.get('creation_authorized') is False
            and type(value.get('uid')) is int and value['uid'] == 1
            and type(value.get('slot')) is int and value['slot'] == 1, 'Successful fixed T190 prerequisite missing')
    start, end = (datetime.fromisoformat(value[k]) for k in ('observed_start_utc', 'observed_end_utc'))
    require(start.tzinfo is not None and end.tzinfo is not None and start <= end
            and 0 <= (now-start).total_seconds() <= 1800 and 0 <= (now-end).total_seconds() <= 1800,
            'T190 report stale or future dated')
    fingerprints = value.get('source_sha256_start')
    require(type(fingerprints) is dict and fingerprints == value.get('source_sha256_end')
            and digest(fingerprints) == value.get('source_digest'), 'T190 source stability missing')
    # The SQL probe observes the gateway ownership state and fixed stored row;
    # presentation-only fixes do not invalidate that read. This entry run pins
    # its own current browser sources/assets separately and checks them at POST.
    required = {k: v for k, v in source.items() if k.startswith('gateway/')
                or k.startswith('tools/') or k == CREATION_REPORT.relative_to(ROOT).as_posix()}
    require(all(fingerprints.get(k) == v for k, v in required.items()), 'T190 runtime/helper source differs')
    expected = {k: before[k] for k in ('mode', 'phase', 'connected', 'ready', 'epoch', 'retry')}
    expected['transport'] = {'last_close': before.get('transport', {}).get('last_close')}
    require(helper.is_offline(before) and type(before.get('retry')) is int and before['retry'] == 0,
            'First GET must be offline/retry0')
    observations = [v for k, v in value.items() if k.startswith('offline_')]
    require(len(observations) >= 2 and value.get('offline_before') == expected
            and value.get('offline_after') == expected and all(v == expected for v in observations),
            'T190 offline ownership differs')
    counts = value.get('counts')
    require(type(counts) is dict and set(counts) == {t[0] for t in creation.TABLES}
            and all(type(n) is int and n >= 0 for n in counts.values()) and counts['u_hero'] == 1
            and type(value.get('hero_count_after')) is int and value['hero_count_after'] == 1,
            'T190 exact stored hero cardinality missing')
    wanted = dict(id_idx=1, hero_order=1, hero_type=0, avatar_head=8569, baselevel=1,
                  str=6, dex=5, aim=5, luck=5, skill_point=0)
    hero = value.get('hero')
    require(type(hero) is dict and hero.get('name_exact_match') is True
            and all(type(hero.get(k)) is int and hero[k] == v for k, v in wanted.items())
            and type(hero.get('serial')) is int and hero['serial'] > 0, 'T190 stored fixed role differs')
    return dict(status='stored_creation_observed', observed_end_utc=value['observed_end_utc'],
                offline_epoch=before['epoch'], counts=counts, creation_report_sha256=CREATION_SHA)


class Once:
    def __init__(self):
        self.used = set()

    def claim(self, path):
        require(path in POST_API, 'Unknown POST budget')
        key = 'close' if path in ('/api/logout', '/api/characters/cancel') else path
        require(key not in self.used, 'Repeated POST forbidden, including uncertain delivery')
        self.used.add(key)


def permitted_request(method, url, static, stage, owned, body=None, identity=None):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or '?' in url or '#' in url:
            return False
        path = parsed.path
        if method == 'GET':
            return path in READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict:
            return False
        if path == '/api/login':
            return stage == 'login' and not owned and body == {'select_character': True} and body['select_character'] is True
        if not owned:
            return False
        if path == '/api/logout':
            return stage in ('logout', 'cleanup') and body == {}
        if not selection.cancel_body(identity):
            return False
        if path == '/api/characters/cancel':
            return stage == 'cleanup' and selection.cancel_body(body) and body == identity
        expected = dict(identity, slot=1, name=NEW['name'])
        return (path == '/api/characters/select' and stage == 'select' and body == expected
                and set(body) == set(expected) and all(type(body[k]) is type(v) for k, v in expected.items()))
    except (ValueError, TypeError):
        return False


def audit_packets(state, selected=False, complete=True):
    counts = selection.counters(state)
    for key, count in counts.items():
        if not count:
            continue
        role, direction, opcode = key.split(':')
        if role == 'manager':
            allowed = {'0', '2'} | ({'6'} if selected else set())
            if direction == 'receive':
                allowed |= {'7', '9'}
            require(opcode in allowed, 'Unexpected Manager opcode')
            require(count <= (64 if opcode == '9' else 1), 'Repeated Manager packet')
        if role == 'zone':
            require(selected, 'Zone traffic before explicit selection')
            if direction == 'send':
                require(opcode in ('None', '100', '105'), 'Forbidden Zone action')
                require(opcode == 'None' or count == 1, 'Repeated Zone entry/ready')
    if complete:
        selection.audit_packets(counts, selected=selected)
        require(counts.get('manager:receive:7') == 1, 'Manager07 evidence missing')
    return counts


def lobby(state, epoch, old_hash):
    identity = creation.validate_lobby(state, epoch, relogin=True)
    require(digest(state['character_selection']['characters'][0]) == old_hash, 'Protected full old02 changed')
    audit_packets(state)
    return identity


def safe_state(state):
    result = creation.safe_state(state)
    world = state.get('world')
    if type(world) is dict:
        value = world.get('map')
        result['observed_map'] = value if type(value) is str and re.fullmatch(r'\d{3}', value) else None
        p = world.get('player', {})
        result['fixed_name_matches'] = p.get('name') == NEW['name']
    return result


def initial_snapshot(state, epoch):
    require(selection.owned_context(state, epoch, 0) and state.get('phase') == 'online'
            and state.get('connected') is True and state.get('ready') is True, 'Owned online/retry0 required')
    world = state['world']
    require(world.get('pets_snapshot_complete') is True and world.get('skills_snapshot_complete') is True,
            'Initial pet/skill snapshot incomplete')
    player = world['player']
    require(player.get('name') == NEW['name'] and type(player.get('type')) is int and player['type'] == 0
            and type(player.get('level')) is int and player['level'] == 1, 'Actual66 role differs')
    # Own-only T142 projection; no world.entities/guild/initial_sections or raw records.
    row = helper.public_state(state)
    # 0x66 always carries stats; hp/max_hp named projections only appear if a
    # subsequent 0xBC has arrived. That packet is not an entry-ready barrier.
    row['player'] = {k: copy.deepcopy(player[k]) for k in PLAYER_FIELDS
                     if k not in ('hp', 'max_hp') or k in player}
    row['player']['name'] = NEW['name']
    row['skills'] = []
    require(type(world.get('skills')) is list, 'Invalid skills')
    for item in world['skills']:
        require(type(item) is dict and set(item) == {'skill', 'level', 'allocated_sp'}
                and all(type(n) is int and n >= 0 for n in item.values()), 'Invalid public skill row')
        row['skills'].append(dict(item))
    require(type(world.get('skill_points')) is int and world['skill_points'] >= 0, 'Invalid skill points')
    row['skill_points'] = world['skill_points']
    require(type(row['map']) is str and re.fullmatch(r'\d{3}', row['map']), 'Invalid actual map')
    require(type(row['cell']) is list and len(row['cell']) == 2
            and all(type(n) is int and 0 <= n <= 255 for n in row['cell']), 'Invalid actual cell')
    require(type(row['pet_roster_revision']) is int and row['pet_roster_revision'] >= len(row['pets']), 'Invalid pet revision')
    generations, active = set(), {}
    for key, pet in row['pets'].items():
        require(key == f"{pet['storage']}:{pet['slot']}" and type(pet['generation']) is int
                and pet['generation'] > 0 and pet['generation'] not in generations, 'Invalid actual pet lifecycle')
        generations.add(pet['generation'])
        if pet['storage'] == 0:
            active[pet['slot']+1] = pet['generation']
    require(len(row['latest']) == len(active)+1 and
            {a['slot']: a['generation'] for a in row['latest']} == {0:0, **active}, 'Actual active slots differ')
    audit_packets(state, selected=True)
    require(state.get('character_selection') is None and state.get('transport', {}).get('zone_connections') == 1,
            'Unexpected Zone count or retained selection')
    row['initial_public_sha256'] = digest(row)
    return row


def validate_closed(state, epoch, roles=None):
    require(helper.is_offline(state) and state['epoch'] == epoch+1
            and type(state.get('retry')) is int and state['retry'] == 0, 'Wrong current close epoch/retry')
    close = state.get('transport', {}).get('last_close')
    require(type(close) is dict and close.get('epoch') == epoch and close.get('complete') is True
            and type(close.get('roles')) is list and len(close['roles']) == len(set(close['roles']))
            and all(r in ('login', 'manager', 'zone') for r in close['roles'])
            and 'login' in close['roles'], 'Matching complete owned close required')
    if roles is not None:
        require(sorted(close['roles']) == sorted(roles), 'Closed roles differ from current round')
    return {k:close[k] for k in ('epoch', 'complete', 'roles')}


def cleanup_owned(opener, read_state, epoch, budget, record):
    current = read_state()
    if helper.is_offline(current):
        return validate_closed(current, epoch)
    require(selection.owned_context(current, epoch, 0), 'Cleanup withheld: ownership changed')
    selected = current.get('character_selection')
    identity = {k:selected.get(k) for k in ('epoch','selection_id')} if type(selected) is dict else None
    cancel = selection.cancel_body(identity) and identity['epoch'] == epoch and selected.get('status') == 'waiting'
    path, body = ('/api/characters/cancel', identity) if cancel else ('/api/logout', {})
    budget.claim(path)
    with opener.open(ORIGIN+'/api/config', timeout=5) as reply:
        token = json.load(reply)['token']
    latest = read_state()
    require(selection.owned_context(latest, epoch, 0), 'Cleanup withheld: ownership changed before dispatch')
    if cancel:
        require(all((latest.get('character_selection') or {}).get(k) == v for k,v in identity.items())
                and latest['character_selection'].get('status') == 'waiting', 'Cleanup lobby changed')
    request = urllib.request.Request(ORIGIN+path, data=json.dumps(body).encode(), method='POST',
                                    headers={'Content-Type':'application/json','X-Bridge-Token':token})
    record(path)
    with opener.open(request, timeout=15) as reply:
        require(reply.status == 200, 'Cleanup HTTP failed')
        reply.read(4096)
    roles = (['login','manager','zone'] if current.get('phase') == 'online' else
             ['login','manager'] if current.get('phase') == 'selecting' else None)
    return validate_closed(read_state(), epoch, roles)


VIEW = '''()=>{const v=worldPreview,w=gameplay.world,a=liveAvatar;
 const items=id=>[...document.querySelectorAll('#'+id+' [data-item]')].map(n=>({slot:+n.dataset.slot,item:+n.dataset.item,count:+n.dataset.count}));
 return {epoch:v.live.epoch,ready:v.live.ready,revision:v.live.ownerRevision,map:v.data.map,
 registered:!!MAP_WORLDS[w.map],cell:[v.sim.player.cell.x,v.sim.player.cell.y],
 motion:[...v.live.motion.values()].map(a=>({slot:a.slot,generation:a.generation})),
 sim:[v.sim.player,...v.sim.pets].map(a=>({slot:a.serverSlot,generation:a.generation})),
 pets:Object.fromEntries(Object.entries(w.pets).map(([k,p])=>[k,{generation:p.generation,resource:p.resource}])),
 skills:w.skills,skill_points:w.skill_points,gold:w.player.gold,
 avatar_key:a.selectionKey,avatar_supported:a.current?.supported===true,avatar_loaded:!!a.image?.complete&&a.image.naturalWidth>0,
 ground:v.data.ground_atlas,objects:v.data.objects_atlas,atlas:a.current?.atlas||null,
 bag:items('bag-grid'),equipment:items('equipment-grid'),
 pet_assets:Object.values(w.pets).filter(p=>p.storage===0).map(p=>({resource:p.resource,atlas:GAMEPLAY_ASSETS[p.resource]?.atlas||null,loaded:!!gameplay.images[p.resource]?.complete&&gameplay.images[p.resource].naturalWidth>0})),
 pocket_icon_slots:[...document.querySelectorAll('#pet-pocket-grid button[data-slot]')].filter(n=>n.querySelector('canvas.core-icon')).map(n=>+n.dataset.slot),
 item_icons_ready:[...document.querySelectorAll('#bag-grid [data-item],#equipment-grid [data-item]')].every(n=>Number.isInteger(GAME_CATALOG.items[+n.dataset.item]?.icon)&&n.querySelector('.item-icon')?.textContent==='')&&(!Object.keys(w.inventory.pocket).length&&!Object.keys(w.inventory.equipment).length||gameplay.icons.complete&&gameplay.icons.naturalWidth>0),
 skill_rows:[...document.querySelectorAll('#skills-list [data-skill]')].map(n=>+n.dataset.skill),
 bag_slots:document.querySelectorAll('#bag-grid [data-slot]').length,
 pet_slots:document.querySelectorAll('#pet-pocket-grid [data-slot]').length,
 gold_hud:document.getElementById('gold-balance').textContent===`金币 ${w.player.gold.toLocaleString('zh-CN')} GP`,
 own_hud:document.getElementById('session-status').textContent.startsWith('1707120701 · Lv.1 · 地图 '+w.map),
 position_hud:document.getElementById('position').textContent.startsWith(`角色 (${w.player.cell[0]}, ${w.player.cell[1]})`)} }'''


def validate_view(row, view, assets):
    helper.validate_presentation(row, view)
    require(row['map'] == EXPECTED_MAP and view['map'] == row['map'] and view['registered'] is True
            and view['cell'] == row['cell'], 'Actual map/cell mismatch; never guess')
    require(view['skills'] == row['skills'] and view['skill_points'] == row['skill_points']
            and view['gold'] == row['gold'], 'Page initial assets differ')
    for name, section in (('bag','pocket'), ('equipment','equipment')):
        expected = sorted([{k:item[k] for k in ('slot','item','count')} for item in row['inventory'][section].values()], key=lambda r:r['slot'])
        require(sorted(view[name], key=lambda r:r['slot']) == expected, 'Inventory DOM differs')
    require(view['bag_slots'] == 80 and view['pet_slots'] == 20
            and view['skill_rows'] == [r['skill'] for r in row['skills']]
            and view['gold_hud'] is True and view['own_hud'] is True and view['position_hud'] is True,
            'Normal HUD/panel content differs')
    require(view['item_icons_ready'] is True, 'Actual inventory icon missing')
    require(sorted(view['pocket_icon_slots']) == sorted(p['slot'] for p in row['pets'].values() if p['storage'] == 1),
            'Actual pocket core icon missing')
    require(sorted(p['resource'] for p in view['pet_assets']) == sorted(p['resource'] for p in row['pets'].values() if p['storage'] == 0)
            and all(p['loaded'] is True and '/' + str(p['atlas']).lstrip('/') in assets for p in view['pet_assets']),
            'Actual active pet asset missing')
    equipment = row['inventory']['equipment']
    expected_key = f"0:{equipment.get('1',{}).get('item',0)}:{equipment.get('3',{}).get('item',0)}:{row['player']['color']}"
    require(view['avatar_key'] == expected_key and view['avatar_supported'] is True
            and view['avatar_loaded'] is True, 'Actual avatar cache missing; placeholder is not acceptance')
    for key in ('ground','objects','atlas'):
        path = '/' + str(view[key]).lstrip('/')
        require(path in assets, 'Actual renderer asset response/hash missing')


def parser():
    result = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in ('exclusive-root-lease','allow-first-entry-natural-initialization','print-source-digest'):
        result.add_argument('--'+flag, action='store_true')
    for flag in ('loaded-source-digest','save-preflight','save-preflight-sha256','output'):
        result.add_argument('--'+flag)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    flags = (args.exclusive_root_lease,args.allow_first_entry_natural_initialization,args.loaded_source_digest,
             args.save_preflight,args.save_preflight_sha256,args.output)
    if args.print_source_digest:
        if any(flags):
            parser().error('Digest-only mode cannot execute')
        print(digest(hashes()))
        return 0
    if not all(flags):
        parser().error('Root lease, first-entry initialization permission, loaded digest, pinned successful T190 and fresh output required')
    source = hashes()
    require(args.loaded_source_digest == digest(source), 'Loaded source attestation differs')
    head, old_hash = selection.commit(), pinned_creation()
    out = helper.fresh_output(args.output)
    require(not any(p.is_symlink() for p in (ROOT / args.output, *(ROOT / args.output).parents)), 'Output symlink refused')
    report_path = Path(os.path.abspath(args.save_preflight))
    require(report_path.is_relative_to(ROOT/'var') and report_path.suffix == '.json', 'T190 report must be repository var JSON')
    raw = creation.read_regular(report_path,1024*1024)
    require(hashlib.sha256(raw).hexdigest() == args.save_preflight_sha256, 'Root-pinned T190 bytes differ')
    save_evidence = json.loads(raw,object_pairs_hook=creation.unique_pairs)
    require({'web/maps/130/world.json','web/maps/130/world-data.js'} <= set(source), '130 exported cache missing')
    out.mkdir(parents=True,exist_ok=False)
    report = dict(tool='T193',status='running',actual_game_server=True,synthetic_events=False,
        started_utc=datetime.now(timezone.utc).isoformat(),source_sha256_start=source,commit_start=head,
        source_digest=digest(source),fixed_target=NEW,creation_report_sha256=CREATION_SHA,
        save_preflight_sha256=args.save_preflight_sha256,protected_full_public_row_sha256=old_hash,
        exclusive_root_lease_attested=True,loaded_source_attested_by_root=True,
        natural_initialization_authorized=True,first_entry_may_have_initialized=False,
        steps=[],requests=[],responses=[],screenshots=[],errors=[],assets={},closes=[],ended_offline=False,
        limits=['One first-entry attempt only; failure after select may already initialize durable rewards or saves.',
                'No repeat login, automatic retry, manual asset action, SQL or endpoint guessing.',
                'Initial public snapshot is not SQL persistence or crash-recovery proof.',
                'Only own HUD crops; no world canvas, foreign names, raw auth or opaque records retained.',
                'Subsequent entry requires a separately reviewed task/tool; never blindly rerun this tool.'])
    stage,owned,epoch,identity = 'preflight',False,None,None
    budget,static = Once(),helper.static_paths()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),helper.NoRedirect())
    browser = playwright = page = None

    def save():
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

    def state():
        with opener.open(ORIGIN+'/api/state',timeout=5) as reply:
            require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/state','State response differs')
            raw_state=reply.read(4*1024*1024+1)
        require(len(raw_state)<=4*1024*1024,'State size bound exceeded')
        return json.loads(raw_state,object_pairs_hook=creation.unique_pairs)

    def record(label,current):
        report['steps'].append(dict(step=label,**safe_state(current)))
        save()

    def wait_for(predicate):
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            require(not report['errors'],'Browser/route error; no retry')
            current=state()
            record_map=current.get('world',{} ) or {}
            if record_map:
                report['entry_observed']=safe_state(current)
                save()
                require(record_map.get('map') == EXPECTED_MAP,'Observed map differs from130; no guessing')
            require(type(current.get('retry')) is int and current['retry']==0,'Retry prohibited')
            require(current.get('epoch') in ((epoch-1,epoch) if stage=='login' else (epoch,)),'Owned epoch changed')
            require(current.get('phase') not in ('failed','reconnecting'),'Session failed; no retry')
            # Offline counters belong to the prior round until our login epoch starts.
            if current.get('epoch') == epoch:
                audit_packets(current,selected=stage=='select',complete=False)
            if predicate(current):
                return current
            page.wait_for_timeout(100)
        raise helper.HarnessFailure('Timed out; outcome unknown, never resend')

    def click_ui(field):
        node=page.evaluate_handle('(field)=>characterSelectionUI[field]',field).as_element()
        require(node is not None,'Selection button missing')
        node.click()

    try:
        before=state()  # First network action, before Chrome/config.
        report['save_preflight']=validate_save(save_evidence,source,datetime.now(timezone.utc),before)
        epoch=before['epoch']+1
        report['ended_offline']=True
        record('offline_before',before)
        from playwright.sync_api import sync_playwright
        playwright=sync_playwright().start()
        browser=playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        report['browser']={'version':browser.version,'channel':'actual Chrome executable'}

        def guard(route):
            nonlocal owned
            req=route.request
            try:
                body=req.post_data_json if req.method=='POST' else None
                require(permitted_request(req.method,req.url,static,stage,owned,body,identity),'Request outside fixed allowlist')
                path=urlsplit(req.url).path
                if req.method=='POST':
                    require(not report['errors'],'Earlier error blocks POST')
                    unchanged(source,head)
                    current=state()
                    if path=='/api/login':
                        require(helper.is_offline(current) and current['epoch']+1==epoch and current.get('retry')==0,'Login ownership changed')
                        validate_save(save_evidence,source,datetime.now(timezone.utc),current)
                    else:
                        require(selection.owned_context(current,epoch,0),'POST ownership changed')
                    if path=='/api/characters/select':
                        require(lobby(current,epoch,old_hash)==identity,'Selection identity changed')
                    budget.claim(path)
                    report['requests'].append(dict(method='POST',path=path,stage=stage))
                    if path=='/api/login':
                        owned=True
                        report['ended_offline']=False
                    if path=='/api/characters/select':
                        report['first_entry_may_have_initialized']=True
                    save()
                elif path in READ_API:
                    report['requests'].append(dict(method='GET',path=path,stage=stage))
                route.continue_()
                return
            except Exception:
                report['errors'].append(dict(source='blocked_request',stage=stage))
            route.abort()

        def response(reply):
            path=urlsplit(reply.url).path
            if path in READ_API|POST_API:
                report['responses'].append(dict(path=path,status=reply.status,stage=stage))
            if reply.status>=400 and path!='/favicon.ico':
                report['errors'].append(dict(source='http_status',status=reply.status,stage=stage))
            if reply.status==200 and path in static and path not in ('/','/favicon.ico'):
                try:
                    file=ROOT/'web'/path.lstrip('/')
                    report['assets'][path]=hashlib.sha256(creation.read_regular(file,128*1024*1024)).hexdigest()
                except Exception:
                    report['errors'].append(dict(source='asset_fingerprint'))

        context.route('**/*',guard)
        context.route_web_socket('**/*',lambda ws:(report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        page=context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['errors'].append(dict(source='pageerror',**safe_error(e))))
        page.on('response',response)
        page.goto(ORIGIN+'/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        stage='login'
        page.locator('#character-login').click()
        current=wait_for(lambda s:s.get('phase')=='selecting' and s.get('character_selection') is not None)
        identity=lobby(current,epoch,old_hash)
        record('actual02_old_and_new',current)
        page.wait_for_function('''id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id&&characterSelectionUI.confirmButton.disabled''',arg=identity['selection_id'])
        stage='select'
        page.locator('#character-selection input[type="radio"][value="1"]').check()
        require(page.evaluate("()=>characterSelectionUI.selectedSlot===1&&characterSelectionUI.selectedName==='1707120701'&&!characterSelectionUI.confirmButton.disabled"),'Explicit fixed slot selection failed')
        with page.expect_response(lambda r:urlsplit(r.url).path=='/api/characters/select') as reply:
            click_ui('confirmButton')
        require(reply.value.status==200,'Select HTTP failed; no resend')
        online=wait_for(lambda s:s.get('phase')=='online' and s.get('ready') is True)
        report['initial_public']=initial_snapshot(online,epoch)
        record('initial_online',online)  # Saved BEFORE any appearance/HUD failure.
        page.wait_for_function('worldPreview.live.ready&&worldPreview.liveMode&&gameplay.world?.pets_snapshot_complete&&gameplay.world?.skills_snapshot_complete&&worldPreview.liveWorld===gameplay.world')
        page.locator('#skills-toggle').click()  # Only opens local read-only panel.
        view=page.evaluate(VIEW)
        report['presentation']=view
        save()
        validate_view(report['initial_public'],view,report['assets'])
        for label,selector in (('own-status','#session-status'),('own-position','.hud'),('own-gold','#gold-balance'),('own-skills','#skills-panel'),('own-bag','#bag-grid')):
            current=state()
            require(selection.owned_context(current,epoch,0) and current.get('world',{}).get('player',{}).get('name')==NEW['name'],'Screenshot owner changed')
            file=out/(label+'.png')
            page.locator(selector).screenshot(path=str(file))
            report['screenshots'].append(dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
        current=state()
        report['before_logout_public']=initial_snapshot(current,epoch)
        stage='logout'
        with page.expect_response(lambda r:urlsplit(r.url).path=='/api/logout') as reply:
            page.locator('#live-disconnect').click()
        require(reply.value.status==200,'Normal logout HTTP failed')
        ended=state()
        report['closes'].append(validate_closed(ended,epoch,['login','manager','zone']))
        audit_packets(ended,selected=True)
        page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
        owned=False
        report['ended_offline']=True
        record('normal_closed',ended)
        require([r['path'] for r in report['requests'] if r['method']=='POST']==['/api/login','/api/characters/select','/api/logout'],'Unexpected POST sequence')
        require(any(r['path']=='/api/events' and r['method']=='GET' for r in report['requests'])
                and any(r['path']=='/api/events' and r['status']==200 for r in report['responses']),'Actual Chrome SSE GET/200 missing')
        require(not report['errors'],'Browser/request error')
        report['status']='passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error=safe_error(error))
    finally:
        if owned:
            stage='cleanup'
            try:
                record('failure_before_cleanup',state())
                def cleanup_record(path):
                    report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
                    save()
                report['closes'].append(cleanup_owned(opener,state,epoch,budget,cleanup_record))
                report['ended_offline']=True
                record('failure_closed',state())
            except BaseException as error:
                report['cleanup_error']=safe_error(error)
                report['root_action_required']=True
        for obj,method in ((browser,'close'),(playwright,'stop')):
            if obj:
                try:
                    getattr(obj,method)()
                except BaseException as error:
                    report['errors'].append(dict(source='browser_cleanup',**safe_error(error)))
        try:
            report['source_sha256_end'],report['commit_end']=hashes(),selection.commit()
            report['source_hashes_stable']=source==report['source_sha256_end'] and head==report['commit_end']
            report['assets_stable']=all(hashlib.sha256(creation.read_regular(ROOT/'web'/p.lstrip('/'),128*1024*1024)).hexdigest()==h for p,h in report['assets'].items())
        except BaseException as error:
            report['source_hashes_stable']=False
            report['source_error']=safe_error(error)
        if not report['ended_offline'] or not report['source_hashes_stable'] or not report.get('assets_stable') or report['errors']:
            report['status']='failed'
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error','ended_offline','first_entry_may_have_initialized','source_hashes_stable')}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    raise SystemExit(main())

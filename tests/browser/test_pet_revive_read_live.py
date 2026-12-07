"""T266 PREPARED ONLY: root-owned, bounded normal-UI resource28 read.

Import/help/digest are offline. This file does not grant a live lease. No 9F,
reward, NPC choice, summon, consumption, SQL, console, process discovery, or
synthetic game/UI state. A failed/unknown read is never resubmitted.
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
_spec = importlib.util.spec_from_file_location('t266_observe', Path(__file__).with_name('test_starter_reward_observe_live.py'))
observe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(observe)
reward, menu, reentry = observe.reward, observe.menu, observe.reentry
selection, creation, helper = observe.selection, observe.creation, observe.helper
require, digest, ORIGIN = observe.require, observe.digest, observe.ORIGIN
OPEN, CLOSE, MOVE = '/api/pets/revive/open', '/api/pets/revive/close', '/api/move'
POSTS = reentry.POST_API | {OPEN, CLOSE, MOVE}
REWARD_ID = 'b3162d4e-a9ee-4fa7-85f2-18b4a65e124f'
MAX_MOVES, DEADLINE = 12, 240
QUOTE_PROFILE = 't343-original-libm-levels-16-35-38-tax-u8-v1'
QUOTE_BASES = {16: 1024, 35: 7247, 38: 8901}
QUOTE_LEVELS = {1: 16, 2: 16, 3: 16, 4: 38, 5: 35, 19: 38}
HINT_SOURCE = 'docs/evidence/t220-pet-revive-deployment-03.json'
HINT_SHA256 = 'a217df6263b40a8c23be6ae09395ab77054d2a7128cd77627c0bcf4fe603eb29'
WAIT_SAMPLES, STEP_SAMPLES, SAMPLE_MS = 16, 6, 200
FAILURE_CODES = frozenset(('NPC_ABSENT', 'NPC_DUPLICATE', 'NPC_IDENTITY_INVALID',
    'NPC_LIST_INVALID', 'NPC_LIST_LIMIT', 'NPC_ONLINE_REQUIRED', 'NPC_CAPABILITY_MISMATCH',
    'NPC_CHANGED', 'HINT_EVIDENCE_INVALID', 'HINT_REACHED_WITHOUT_ENTITY',
    'MOVE_LIMIT', 'PLAN_REJECTED', 'OBSERVATION_LIMIT', 'HINT_CONTEXT_CHANGED'))


class AcquisitionFailure(AssertionError):
    def __init__(self, code):
        self.code = code if code in FAILURE_CODES else 'PLAN_REJECTED'
        super().__init__(self.code)


def gate(condition, code):
    if not condition:
        raise AcquisitionFailure(code)


def copy(value):
    return json.loads(json.dumps(value, allow_nan=False))


def safe_error(error):
    # Never store browser/HTTP/exception text, headers, config, or auth tickets.
    result = {'type': type(error).__name__, 'code': error.code if isinstance(error, AcquisitionFailure) else 'HARNESS_GATE_FAILED'}
    tb = error.__traceback__
    while tb:
        path = Path(tb.tb_frame.f_code.co_filename)
        if any(path.is_relative_to(ROOT/part) for part in ('tests', 'tools')) and tb.tb_frame.f_code.co_name not in ('require', 'gate'):
            result.update(source=path.name, lineno=tb.tb_lineno)
        tb = tb.tb_next
    return result


def navigation_hint(raw=None):
    if raw is None:
        raw = creation.read_regular(ROOT/HINT_SOURCE, 1024*1024)
    gate(hashlib.sha256(raw).hexdigest() == HINT_SHA256, 'HINT_EVIDENCE_INVALID')
    data = json.loads(raw, object_pairs_hook=creation.unique_pairs)
    expected = dict(idx=28, type=4, birth_zone_idx=57, birth_zone_x=119, birth_zone_y=108)
    rows = data.get('npcs')
    gate(data.get('status') == 'configuration_observed' and data.get('read_only') is True
         and data.get('console_logged_out') is True and type(rows) is list
         and len(rows) == data.get('observed_row_count')
         and [r for r in rows if r.get('idx') == 28] == [expected]
         and all(type(v) is int for r in rows for v in r.values()), 'HINT_EVIDENCE_INVALID')
    return dict(kind='navigation_hint', source=HINT_SOURCE, sha256=HINT_SHA256,
                map='057', resource=28, cell=[119,108], current_entity=False)


def hashes():
    result = observe.hashes()
    for path in (Path(__file__), ROOT/'tests/unit/test_pet_revive_read_live_harness.py'):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path, 128*1024*1024)).hexdigest()
    navigation_hint()  # Pinned history is navigation evidence, never an entity.
    result[HINT_SOURCE] = HINT_SHA256
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen source changed')


def cell(value):
    return type(value) is list and len(value) == 2 and all(type(v) is int and 0 <= v <= 255 for v in value)


def fresh_start_preflight(state, epoch):
    """Explicit restarted gateway: durable watermark, no connection history.

    Does not manufacture a prior close. The caller separately authenticates the
    unchanged historical reward operation and exact current journal watermark.
    """
    require(type(epoch) is int and epoch > 0 and helper.is_offline(state)
            and type(state.get('epoch')) is int and state['epoch'] == epoch
            and type(state.get('retry')) is int and state['retry'] == 0,
            'Fresh startup offline identity differs')
    require(reentry.exact_fields(state.get('creation_last_result'), reentry.CREATION_WATERMARK),
            'Fixed historical creation record differs')
    transport = dict(last_close=None, manager_login_result=None, zone_port=None,
                     zone_connections=0, handoffs=[])
    require(reentry.exact_fields(state.get('transport'), transport),
            'Fresh startup contains connection evidence')
    empty = dict(world=None, map=None, characters=[], character_selection=None,
                 creation_operation=None, creation_previous=None, creation_unavailable=False,
                 packet_counts={}, latest=[], pending=None, transition=None,
                 transitions=[], dialog=None, dropped_old_updates=0)
    require(all(k in state and type(state[k]) is type(v) and state[k] == v
                for k, v in empty.items()), 'Fresh startup contains game activity')
    unselected_receipts(state)
    return dict(kind='fresh_boot_reward_watermark', epoch=epoch,
                no_connection_evidence=True, prior_close_observed=False)


def owner(state, epoch):
    require(type(epoch) is int and selection.owned_context(state, epoch, 0), 'Owned epoch/retry changed')
    require(state.get('phase') not in ('failed', 'reconnecting'), 'Recovery is outside this run')
    world = state.get('world')
    if world:
        require(world.get('map') == '057' and world.get('player', {}).get('name') == '1707120701'
                and type(world['player'].get('type')) is int and world['player']['type'] == 0,
                'Fixed map/character changed')
    return state


def public_assets(state, epoch):
    owner(state, epoch)
    value = reward.public_snapshot(state)
    require(state.get('connected') is True and state.get('transport', {}).get('zone_connections') == 1,
            'One current Zone required')
    # Full own public snapshots, including all 120B pet records, are retained.
    require(type(value['player'].get('gold')) is int and value['player']['gold'] == 0 and len(value['inventory'].get('pocket', {})) == 12
            and value['inventory'].get('equipment') == {} and len(value['pets']) == 6,
            'Dedicated asset cardinality/gold differs')
    require(all(type(p.get('storage')) is int and p['storage'] == 1
                and type(p.get('variant')) is int and p['variant'] == 1 for p in value['pets'].values()),
            'Only six dormant pocket pets allowed')
    return value


def asset_values(snapshot):
    result = copy(snapshot)
    result.pop('epoch')
    # These two positional fields may legitimately change during normal walking.
    for key in ('cell', 'direction'):
        result['player'].pop(key, None)
    return result


def assert_assets(before, after):
    require(digest(asset_values(before)) == digest(asset_values(after)), 'Own assets changed')


def original_receipt(state):
    require(state.get('phase') == 'online' and state.get('ready') is True
            and type(state.get('world')) is dict, 'Receipt requires selected ready identity')
    row = reward.receipt(state, REWARD_ID)
    require(len(state['starter_reward']['operations']) == 1
            and row.get('identity') == {'slot':1,'name':'1707120701','type':0}
            and row.get('blocks_actions') is False, 'Original receipt unavailable or blocks actions')
    result = copy(row)
    result.pop('journal_revision', None)  # Envelope watermark advances normally.
    return result


def unselected_receipts(state):
    summary = state.get('starter_reward')
    require(state.get('phase') in ('offline','selecting') and state.get('world') is None
            and type(summary) is dict and summary.get('storage_fault') is False
            and summary.get('operations') == [], 'Unselected public receipt projection differs')


def visible_npcs(state):
    entities = state.get('world', {}).get('entities')
    gate(type(entities) is dict and all(type(e) is dict for e in entities.values()), 'NPC_LIST_INVALID')
    rows = [(key,e) for key,e in entities.items() if e.get('kind') == 5]
    gate(len(rows) <= 64, 'NPC_LIST_LIMIT')
    return rows


def npc_diagnostic(state):
    # Only kind5 fields; malformed values become null, never arbitrary strings.
    rows = []
    for _, n in visible_npcs(state):
        key = n.get('key')
        rows.append(dict(key=key if type(key) is str and re.fullmatch(r'5:[0-9]{1,4}',key) else None,
            id=n.get('id') if type(n.get('id')) is int and 0 <= n['id'] <= 1023 else None,
            resource=n.get('resource') if type(n.get('resource')) is int and 0 <= n['resource'] <= 65535 else None,
            cell=copy(n['cell']) if cell(n.get('cell')) else None))
    return rows


def target(state, epoch, allow_missing=False, verify_current_quotes=False):
    owner(state, epoch)
    gate(state.get('ready') is True and state.get('phase') == 'online', 'NPC_ONLINE_REQUIRED')
    rows = [(key,e) for key,e in visible_npcs(state) if e.get('resource') == 28]
    capability = dict(map='057', name='恢复宠物', open=True, read_only=True)
    if verify_current_quotes:
        capability.update(read_only=False, single_revive=True)
    gate(reentry.exact_fields(state.get('pet_revive_capabilities', {}).get('28'), capability),
         'NPC_CAPABILITY_MISMATCH')
    gate(len(rows) <= 1, 'NPC_DUPLICATE')
    if not rows and allow_missing:
        return None
    gate(len(rows) == 1, 'NPC_ABSENT')
    key, n = rows[0]
    gate(type(n.get('kind')) is int and type(n.get('resource')) is int
         and type(n.get('id')) is int and 0 <= n['id'] <= 63 and n.get('key') == key == '5:'+str(n['id'])
         and cell(n.get('cell')), 'NPC_IDENTITY_INVALID')
    return {k:copy(n[k]) for k in ('key', 'kind', 'id', 'resource', 'cell')}


def motion(state):
    rows = state.get('latest')
    require(type(rows) is list and len(rows) == 1 and rows[0].get('slot') == 0,
            'Only player motion allowed')
    m = rows[0]
    require(cell(m.get('cell')) and cell(m.get('target')) and m.get('position_valid') is True
            and m.get('position_requires_resync', False) is False and state.get('pending') is None,
            'Authoritative movement proof unavailable')
    return m


def near(state, npc, radius=16):
    m = motion(state)
    a, b = m['cell'], m['target']
    distance = lambda p: max(abs(p[i]-npc['cell'][i]) for i in (0, 1))
    dx, dy = (abs(a[i]-b[i]) for i in (0, 1))
    # Same conservative score bound as gateway/movement_guard.reported_near;
    # browser additionally verifies both endpoints on the actual overlaid grid.
    return (distance(a) <= radius and distance(b) <= radius
            and (max(dx, dy) <= 1 or distance(b)+(max(dx, dy)+dx+dy)//2 <= radius))


def idle(state):
    m = motion(state)
    w, p = state['world'], state['world']['player']
    require(type(p.get('hp')) is int and type(p.get('max_hp')) is int and 0 < p['hp'] <= p['max_hp']
            and p.get('status') != 1, 'Alive proof missing')
    require(not w.get('combat', {}).get('target') and not w.get('pickup_pending')
            and all(w.get(k) is None for k in ('inventory_operation', 'skill_operation', 'shop_operation', 'pet_operation')),
            'Concurrent action blocks service')
    for key in ('npc_session', 'shop_session'):
        flow = state.get(key, {})
        require(flow.get('pending') is None and flow.get('uncertain') is False, 'Other service not idle')
    return m


def audit(state, moves=0, opened=False, selected=True, complete=False):
    counts = selection.counters(state)
    require(counts.get('zone:send:114', 0) <= moves <= MAX_MOVES
            and counts.get('zone:send:155', 0) <= int(opened)
            and counts.get('zone:receive:156', 0) <= int(opened), 'Unexpected movement/service packet budget')
    projected = dict(state, packet_counts={k:v for k,v in counts.items() if k not in ('zone:send:114', 'zone:send:155')})
    reentry.audit_packets(projected, selected=selected, complete=complete)
    return counts


def received(state, epoch, npc, request_id, verify_current_quotes=False):
    require(target(state, epoch, verify_current_quotes=verify_current_quotes) == npc
            and near(state, npc), 'Service target/range changed')
    flow = state.get('pet_revive_service', {})
    s = flow.get('service')
    require(flow.get('pending') is None and flow.get('uncertain') is False and type(s) is dict
            and set(s) == {'service','npc','resource','mode','tax_ratio_raw','revision','request_id'}
            and s.get('service') == 'pet_revive' and s.get('npc') == npc['id']
            and s.get('resource') == 28 and s.get('mode') == 0 and s.get('request_id') == request_id
            and type(s.get('tax_ratio_raw')) is int and 0 <= s['tax_ratio_raw'] <= 255
            and type(s.get('revision')) is int and s['revision'] > 0, 'Fresh current service missing')
    counts = selection.counters(state)
    require(counts.get('zone:send:155') == 1 and counts.get('zone:receive:156') == 1, 'One actual 9B/9C required')
    return copy(s)


def service_idle(state, verify_current_quotes=False):
    expected = dict(service=None, pending=None, uncertain=False)
    if verify_current_quotes:
        expected['quotes'] = []
    return state.get('pet_revive_service') == expected


def current_quotes(state, epoch, npc, request_id):
    """Compare actual gateway quotes; never supply quotes or authorize payment."""
    service = received(state, epoch, npc, request_id, verify_current_quotes=True)
    public_assets(state, epoch)
    pets = state['world']['pets']
    require(set(pets) == {f'1:{slot}' for slot in QUOTE_LEVELS}, 'Current six pocket slots differ')
    rows = state['pet_revive_service'].get('quotes')
    require(type(rows) is list and len(rows) == 6, 'Six actual current quotes required')
    seen = set()
    for row in rows:
        require(type(row) is dict and set(row) == {'pocket_slot', 'source_generation', 'level',
                'fee', 'price_profile', 'affordable'}, 'Quote shape differs')
        slot = row['pocket_slot']
        require(type(slot) is int and slot in QUOTE_LEVELS and slot not in seen, 'Quote slot differs')
        seen.add(slot)
        pet = pets[f'1:{slot}']
        level = QUOTE_LEVELS[slot]
        require(type(pet.get('slot')) is int and pet['slot'] == slot
                and type(pet.get('level')) is int and pet['level'] == level
                and pet.get('stats_current') is True
                and type(pet.get('equipment_slots')) is int and pet['equipment_slots'] == 0
                and type(pet.get('generation')) is int and 0 < pet['generation'] <= 2**53-1,
                'Current pet quote source differs')
        fee = (QUOTE_BASES[level]*service['tax_ratio_raw']+50)//100
        require(type(row['source_generation']) is int and row['source_generation'] == pet['generation']
                and type(row['level']) is int and row['level'] == level
                and type(row['fee']) is int and row['fee'] == fee and row['fee'] > 0
                and row['price_profile'] == QUOTE_PROFILE and row['affordable'] is False,
                'Current quote math/source/insufficient balance differs')
    return copy(rows)


# Only compare existing state and DOM with the GET observation. No writes/events.
QUOTE_UI_OBSERVATION = r'''({epoch,service,quotes})=>{
 const ui=window.petReviveUI,source=document.getElementById('pet-revive-source'),
 confirm=document.getElementById('pet-revive-confirm'),panel=document.getElementById('pet-revive-window');
 const options=Array.from(source?.options||[]);
 return {epoch_matches:worldPreview.live.epoch===epoch&&ui?.boundEpoch===epoch,
  service_matches:JSON.stringify(ui?.flow?.service)===JSON.stringify(service),
  quotes_match:JSON.stringify(ui?.flow?.quotes)===JSON.stringify(quotes),
  window_visible:panel?.hidden===false,source_disabled:source?.disabled===true,
  confirm_disabled:confirm?.disabled===true,no_choice:ui?.choice===null,
  option_count:options.length,
  rows:quotes.map(q=>{const found=options.filter(o=>o.value===String(q.pocket_slot)),o=found[0];
   return {pocket_slot:q.pocket_slot,unique:found.length===1,disabled:o?.disabled===true,
    slot_label_matches:o?.textContent.startsWith(`口袋槽 ${q.pocket_slot} · `)===true,
    level_fee_balance_matches:o?.textContent.endsWith(` · 等级 ${q.level} · 费用 ${q.fee} GP · 余额不足`)===true};})};
}'''


def quote_ui_matches(observed):
    flags = ('epoch_matches','service_matches','quotes_match','window_visible',
             'source_disabled','confirm_disabled','no_choice')
    row_flags = ('unique','disabled','slot_label_matches','level_fee_balance_matches')
    return (type(observed) is dict and set(observed) == set(flags) | {'option_count','rows'}
            and all(observed[k] is True for k in flags)
            and type(observed['option_count']) is int and observed['option_count'] == 7
            and type(observed['rows']) is list and len(observed['rows']) == 6
            and all(type(row) is dict and set(row) == set(row_flags) | {'pocket_slot'}
                    and type(row['pocket_slot']) is int and row['pocket_slot'] in QUOTE_LEVELS
                    and all(row[k] is True for k in row_flags) for row in observed['rows'])
            and len({row['pocket_slot'] for row in observed['rows']}) == 6)


class Budget:
    def __init__(self):
        self.used, self.moves = set(), 0

    def claim(self, path):
        require(path in POSTS, 'Unknown request')
        if path == MOVE:
            require(self.moves < MAX_MOVES, 'Movement budget exhausted')
            self.moves += 1
            return
        key = 'close' if path in ('/api/logout', '/api/characters/cancel') else path
        require(key not in self.used, 'Attempt already budgeted; never resend')
        self.used.add(key)


def permitted(method, url, static, stage, owned, body=None, identity=None, npc=None, request_id=None, planned=None):
    if method != 'POST' or urlsplit(url).path not in (OPEN, CLOSE, MOVE):
        return reentry.permitted_request(method, url, static, stage, owned, body, identity)
    path = urlsplit(url).path
    if url != ORIGIN+path or not owned or not selection.cancel_body(identity) or type(body) is not dict:
        return False
    if path == MOVE:
        return (stage == 'walk' and type(planned) is dict and valid_move(body, identity['epoch'])
                and reentry.exact_fields(body, planned))
    if type(body.get('request_id')) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', body['request_id']) is None:
        return False
    expected = dict(epoch=identity['epoch'], request_id=body['request_id'])
    if path == OPEN:
        if stage != 'open' or type(npc) is not dict or npc.get('resource') != 28:
            return False
        expected.update(npc_key=npc['key'], expected_resource=28)
    elif stage != 'close_service' or body['request_id'] != request_id:
        return False
    return reentry.exact_fields(body, expected)


def valid_move(body, epoch):
    if type(body) is not dict or type(body.get('epoch')) is not int or body['epoch'] != epoch:
        return False
    if set(body) == {'epoch','targets'}:
        return type(body['targets']) is list and len(body['targets']) == 1 and cell(body['targets'][0])
    if set(body) != {'epoch','actors'} or type(body['actors']) is not list or len(body['actors']) != 1:
        return False
    a = body['actors'][0]
    return (type(a) is dict and set(a) == {'slot','generation','target'}
            and type(a['slot']) is int and a['slot'] == 0 and type(a['generation']) is int
            and a['generation'] >= 0 and cell(a['target']))


def journal_operation(data, public_epoch):
    checked = observe.validate_journal(data)
    require(checked['epoch_high_water'] == public_epoch and checked['tombstone'] == REWARD_ID,
            'Current journal watermark/tombstone differs')
    require(len(checked['operations']) == 1, 'Unique original reward required')
    op = checked['operations'][0]
    require(op['request']['request_id'] == REWARD_ID and op['delivery'] == {'state':'may_have_sent', 'reason':None}
            and op['baseline']['snapshot']['identity'] == {'slot':1, 'name':'1707120701', 'type':0}
            and all(op['postcondition'][k] is not None
                    and op['postcondition'][k]['state'] == 'visible_targets_match'
                    and op['postcondition'][k]['snapshot']['epoch'] < public_epoch
                    for k in ('destination_entry', 'reentry')), 'Completed historical original operation required')
    return copy(op)


# Pure reads of production renderer/navigation inputs. Never command(), move(),
# post(), event(), sync(), or fabricated state. Actual action is a pointer click.
PLAN = r'''({epoch,npc,hint})=>{
 const w=worldPreview,p=w.sim.player,m=w.live.motion.get(0),entities=Object.values(w.liveWorld?.entities||{}),rows=entities.filter(e=>e.kind===5&&e.resource===28);
 const actual=npc!==null,goal=actual?npc:hint,n=actual?w.liveWorld?.entities?.[npc.key]:null;
 if(!w.liveMode||!w.live.ready||w.live.epoch!==epoch||w.data.map!=='057'||!goal)throw Error('context');
 if(actual?rows.length!==1||!n||n.kind!==5||n.id!==npc.id||n.key!==npc.key||n.resource!==28||JSON.stringify(n.cell)!==JSON.stringify(npc.cell):rows.length!==0||hint.kind!=='navigation_hint'||hint.current_entity!==false||hint.map!=='057'||hint.resource!==28)throw Error('target');
 if(w.live.slots.length!==1||w.live.slots[0]!==0||w.sim.pets.length||w.live.pending.size||w.sim.updates.length||p.action||p.route.length||m?.position_valid!==true||m?.position_requires_resync)throw Error('motion');
 if(![m.cell,m.target].every(c=>w.nav.walkable({x:c[0],y:c[1]}))||p.cell.x!==m.target[0]||p.cell.y!==m.target[1])throw Error('endpoints');
 const goals=[];
 for(const r of (actual?[8,12]:[8]))for(const [x,y] of [[-r,0],[r,0],[0,-r],[0,r],[-r,-r],[-r,r],[r,-r],[r,r]]){
  const c={x:goal.cell[0]+x,y:goal.cell[1]+y};if(!w.nav.walkable(c))continue;
  const route=w.nav.find(p.cell,c);if(route.status==='ok'&&route.path.length>1&&route.path.length<=81)goals.push(route.path);
 }
 goals.sort((a,b)=>a.length-b.length);
 for(const path of goals)for(let i=Math.min(6,path.length-1);i>0;i--){
  const c=path[i],route=w.nav.findNative(p.cell,c);if(route.status!=='ok'||route.path.length>9)continue;
  const pos=WorldNavigation.gridToWorld(c.x,c.y);
  if(entities.some(e=>{const q=e.kind===4?gameplay.pos(e.key):e.kind===5?WorldNavigation.gridToWorld(...e.cell):null;return q&&Math.abs(q.x-pos.x)<33&&pos.y>q.y-81&&pos.y<q.y+16}))continue;
  if(Object.values(w.liveWorld.drops||{}).some(d=>{const q=WorldNavigation.gridToWorld(...d.cell);return Math.abs(q.x-pos.x)<25&&Math.abs(q.y-pos.y)<31}))continue;
  const screen=w.screen(c),canvas=document.getElementById('world'),rect=canvas.getBoundingClientRect();
  if(screen.x<4||screen.y<4||screen.x>canvas.width-4||screen.y>canvas.height-4)continue;
  const body=w.live.ownerRevision===null?{epoch,targets:[[c.x,c.y]]}:{epoch,actors:[{slot:0,generation:m.generation,target:[c.x,c.y]}]};
  return {mode:actual?'actual':'hint',body,target:[c.x,c.y],start:[p.cell.x,p.cell.y],native_steps:route.path.length-1,x:screen.x*rect.width/canvas.width,y:screen.y*rect.height/canvas.height};
 }throw Error('no bounded visible route');
}'''
UI_BINDING_OBSERVATION = "/* Read-only bounded diagnostic. No arbitrary text, entity lists or world copies. */\n({epoch,key})=>{\n const wp=window.worldPreview,live=wp?.live,ui=window.petReviveUI,g=window.gameplay;\n const num=v=>Number.isSafeInteger(v)&&v>=0?v:null;\n const world=w=>!!w&&typeof w==='object';\n const entity=w=>{\n  const n=w?.entities?.[key];\n  return {present:!!n,kind:num(n?.kind),id:num(n?.id),resource:num(n?.resource),\n   key_matches:n?.key===key,cell:Array.isArray(n?.cell)&&n.cell.length===2&&n.cell.every(x=>Number.isInteger(x)&&x>=0&&x<=255)?[...n.cell]:null};\n };\n const rw=ui?.world,gw=g?.world,pw=wp?.liveWorld;\n const list=document.getElementById('pet-revive-list');\n const keyOnly=v=>typeof v==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(v)?v:null;\n return {expected_epoch:num(epoch),live_epoch:num(live?.epoch),bound_epoch:num(ui?.boundEpoch),\n  ready:live?.ready===true,live_mode:wp?.liveMode===true,stream:num(live?.generation),\n  revive_present:!!ui,gameplay_present:!!g,revive_world:world(rw),gameplay_world:world(gw),preview_world:world(pw),\n  revive_gameplay_same:rw===gw,revive_preview_same:rw===pw,gameplay_preview_same:gw===pw,\n  epoch_matches:live?.epoch===epoch,resource_matches:rw?.entities?.[key]?.resource===28,\n  busy:{revive:ui?.busy===true,flight:!!ui?.flight,intent:!!ui?.intent,revive_pending:!!ui?.flow?.pending,\n   revive_uncertain:!!ui?.flow?.uncertain,local_unknown:!!ui?.localUnknown,close_flight:!!ui?.closeFlight,\n   starter:window.starterRewardUI?.busy===true,pet:window.petUI?.busy===true,\n   motion_pending:num(live?.pending?.size),skill:rw?.skill_operation?.status==='pending',shop_operation:rw?.shop_operation?.status==='pending',\n   inventory:['pending','conflict','unconfirmed'].includes(rw?.inventory_operation?.status),combat:!!rw?.combat?.target,\n   pickup:!!Object.keys(rw?.pickup_pending||{}).length,shop_pending:!!window.shopUI?.flow?.pending,shop_uncertain:!!window.shopUI?.flow?.uncertain,\n   shop_open:!!window.shopUI?.openFlight,shop_buy:!!window.shopUI?.buyFlight,shop_buy_uncertain:!!window.shopUI?.buyUncertain,\n   npc_pending:!!window.npcUI?.flow?.pending,npc_uncertain:!!window.npcUI?.flow?.uncertain,npc_busy:!!window.npcUI?.busy,\n   inventory_transfer:window.inventoryTransferUI?.locked?.()===true},\n  revive_entity:entity(rw),gameplay_entity:entity(gw),preview_entity:entity(pw),\n  list_has_target:Array.from(list?.options||[]).some(o=>o.value===key),\n  list_options:Array.from(list?.options||[]).slice(0,65).map(o=>keyOnly(o.value)),\n  list_option_count:num(list?.options?.length),list_selected:keyOnly(list?.value),selected_key:keyOnly(ui?.selected?.key),\n  list_disabled:list?.disabled===true,\n  open_disabled:document.getElementById('pet-revive-open')?.disabled===true};\n}\n"

UI_READY = '''()=>!!window.petReviveUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay'''
UI_IDLE = '''()=>worldPreview.live.ready&&!worldPreview.live.pending.size&&!worldPreview.sim.updates.length&&!worldPreview.sim.player.action&&!worldPreview.sim.player.route.length'''


class BoundedOpener:
    def __init__(self, opener):
        self.opener, self.end, self.remaining = opener, time.monotonic()+DEADLINE, 900

    def open(self, *args, timeout=5, **kwargs):
        require(self.remaining > 0 and time.monotonic() < self.end, 'HTTP/time budget exhausted')
        self.remaining -= 1
        return self.opener.open(*args, timeout=min(timeout, max(.1, self.end-time.monotonic())), **kwargs)


class Run(menu.Run):
    def __init__(self, out, source, head, old_hash, offline_epoch, close_epoch, zones, loaded_commit, loaded_sources, *, fresh_start=False, verify_current_quotes=False):
        super().__init__(out, source, head, old_hash, [], offline_epoch)
        self.opener = BoundedOpener(self.opener)
        self.budget = Budget()
        self.close_epoch, self.prior_zones = close_epoch, zones
        self.fresh_start = fresh_start
        self.verify_current_quotes = verify_current_quotes
        self.close_observation = self.baseline = self.planned = None
        self.closed_epoch = self.plan_start = None
        self.hint = self.plan_mode = None
        self.http_count = 0
        self.report.update(tool='T266', read_only_service=True, target_resource=28, mode=0,
            first_grant=False, exact_target_fee_verified=False, revived=False,
            loaded_gateway_commit=loaded_commit, loaded_gateway_sha256=loaded_sources,
            loaded_gateway_is_root_attestation=True, fresh_start_attested=fresh_start, walks=[], npc_observations=[],
            limits=['Only one normal login/slot1 selection, up to 12 player-only moves, one resource28 mode0 open/close and logout.',
                    'Pinned T220-03 historical119,108 may guide navigation only; current unique map057 entity/cell is required for service.',
                    'Tax is a raw observed service ratio, not an exact fee, revive result, or payment permission.',
                    'Root attests loaded process/lease separately. No SQL/process/console/log/capture or secret file reads.',
                    'Original reward operation must remain byte-equivalent as canonical JSON; journal envelope revision may advance.',
                    'No same-NPC delayed-wire-reply attribution, reconnect, pending-close, persistence or original Windows comparison claim.'])

        self.report.update(verify_current_quotes=verify_current_quotes,
            current_quote_math_verified=False, insufficient_balance_ui_verified=False,
            actual_charge_verified=False, payment_attempted=False)
        if verify_current_quotes:
            self.report['tool'] = 'T345'
            self.report['limits'][2] = ('Current gateway quotes are compared only for six observed pets at levels '
                '16/35/38 and the actual 9C tax. Exact charged fees, BE/A4 and persistence are not verified.')
            self.report['limits'].append('All six fees must be positive and unaffordable at gold0; '
                'normal source options and confirm must be disabled. Never click confirm or send 9F.')

    def offline_preflight(self, state):
        if self.fresh_start:
            require(self.close_epoch is None and self.prior_zones == 0, 'Mixed fresh/closed attestation')
            proof = fresh_start_preflight(state, self.offline_epoch)
            operation, _ = self.journal(self.offline_epoch)
            if hasattr(self, 'initial_operation'):
                require(digest(operation) == digest(self.initial_operation), 'Startup reward changed')
            return proof, None
        proof = reentry.offline_preflight(state, self.offline_epoch)
        close = reward.validate_closed(state, self.close_epoch, self.offline_epoch-1, self.prior_zones)
        return proof, close

    def check_time(self):
        require(time.monotonic() < self.opener.end, 'Run deadline exceeded')

    def inspect(self, s):
        owner(s, self.epoch)
        audit(s, self.budget.moves, OPEN in self.budget.used, selected=self.stage != 'login')
        if self.baseline is not None and s.get('ready') is True:
            current = public_assets(s, self.epoch)
            self.report['last_public'] = current  # Retain the changed assets before failing.
            self.save()
            assert_assets(self.baseline, current)
        if hasattr(self, 'initial_receipt') and s.get('phase') == 'online' and s.get('ready') is True:
            current_receipt = original_receipt(s)
            self.report['original_receipt_last'] = current_receipt
            require(digest(current_receipt) == digest(self.initial_receipt), 'Original public receipt changed')
        return s

    def capture_close(self, s):
        zones = reward.current_close_identity(s, self.epoch, self.epoch)
        self.close_observation = (self.epoch, self.epoch, zones)
        self.report['owned_close_identity'] = dict(connection_epoch=self.epoch, last_public_epoch=self.epoch, zone_connections=zones)

    def observe_target(self, s, reason):
        self.inspect(s)
        rows = self.report['npc_observations']
        gate(len(rows) < 512, 'OBSERVATION_LIMIT')
        rows.append(dict(reason=reason, epoch=self.epoch, move_count=self.budget.moves,
                         npcs=npc_diagnostic(s), receive_6a=selection.counters(s).get('zone:receive:106',0)))
        self.save()  # Preserve the current finite list even if a target gate fails.
        current = target(s, self.epoch, allow_missing=True, verify_current_quotes=self.verify_current_quotes)
        if self.npc is not None:
            gate(current == self.npc, 'NPC_CHANGED')
        elif current is not None:
            self.npc = current
            self.report['current_target'] = copy(current)
            self.save()
        return current

    def await_target(self, s, reason, samples):
        # ready has no complete-6A barrier. This is only finite observation;
        # elapsed time never proves that all NPCs have arrived.
        for i in range(samples):
            self.check_time()
            require(not self.report['errors'], 'Browser error; never retry')
            if self.observe_target(s, reason) is not None:
                return s
            if i+1 < samples:
                self.page.wait_for_timeout(SAMPLE_MS)
                s = self.state()
        return s

    def walk_to_target(self, s):
        self.stage = 'walk'
        self.npc = None
        s = self.await_target(s, 'initial_wait', WAIT_SAMPLES)
        if self.npc is None:
            self.hint = navigation_hint()
            self.report['navigation_hint'] = copy(self.hint)
            self.save()
        for step in range(MAX_MOVES+1):
            self.check_time()
            self.page.wait_for_function(UI_IDLE)
            s = self.state()
            self.observe_target(s, 'before_plan')
            idle(s)
            require(self.page.evaluate('()=>[worldPreview.live.motion.get(0).cell,worldPreview.live.motion.get(0).target].every(c=>worldPreview.nav.walkable({x:c[0],y:c[1]}))'), 'Reported endpoint blocked')
            if self.npc is not None and near(s, self.npc):
                return s
            # This stops exploration at the hint; it is NOT a service range proof.
            if self.npc is None and max(abs(motion(s)['target'][i]-self.hint['cell'][i]) for i in (0,1)) <= 8:
                s = self.await_target(s, 'hint_vicinity_wait', WAIT_SAMPLES)
                gate(self.npc is not None, 'HINT_REACHED_WITHOUT_ENTITY')
                # New actual position may differ from the historical hint.
                if near(s, self.npc):
                    return s
            gate(step < MAX_MOVES, 'MOVE_LIMIT')
            self.plan_mode = 'actual' if self.npc is not None else 'hint'
            try:
                plan = self.page.evaluate(PLAN, dict(epoch=self.epoch,npc=self.npc,hint=self.hint))
            except Exception:
                raise AcquisitionFailure('PLAN_REJECTED') from None
            gate(type(plan) is dict and plan.get('mode') == self.plan_mode
                 and cell(plan.get('target')) and cell(plan.get('start')) and plan['target'] != plan['start']
                 and plan['start'] == motion(s)['target'] and type(plan.get('native_steps')) is int
                 and 1 <= plan['native_steps'] <= 8 and valid_move(plan.get('body'),self.epoch), 'PLAN_REJECTED')
            self.planned, self.plan_start = plan['body'], plan['start']
            self.report['walks'].append(copy(plan))
            self.save()
            with self.page.expect_response(lambda r:urlsplit(r.url).path == MOVE) as reply:
                self.page.locator('#world').click(position=dict(x=plan['x'],y=plan['y']))
            require(reply.value.status == 200, 'Movement outcome unknown')
            s = self.wait(lambda s:s.get('pending') is None and motion(s)['target'] == plan['target'])
            self.planned = None
            s = self.await_target(s, 'after_move', STEP_SAMPLES)
        raise AcquisitionFailure('MOVE_LIMIT')

    def guard(self, route):
        req = route.request
        try:
            self.check_time()
            self.http_count += 1
            require(self.http_count <= 1200, 'Browser HTTP budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(permitted(req.method, req.url, self.static, self.stage, self.owned, body,
                              self.identity, self.npc, self.request_id, self.planned), 'Request outside allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Previous browser error')
                unchanged(self.source, self.head)
                s = self.state()
                if path == '/api/login':
                    self.offline_preflight(s)
                else:
                    self.inspect(s)
                if path == '/api/characters/select':
                    require(reentry.lobby(s, self.epoch, self.old_hash) == self.identity, 'Lobby changed')
                if path in (OPEN, CLOSE, MOVE):
                    current = self.observe_target(s, 'http_guard')
                    if path == MOVE and self.plan_mode == 'hint':
                        gate(current is None and self.npc is None and self.hint is not None, 'HINT_CONTEXT_CHANGED')
                    else:
                        gate(current is not None and current == self.npc, 'NPC_CHANGED')
                    idle(s)
                    if path == MOVE:
                        require(service_idle(s, self.verify_current_quotes), 'Service is not idle')
                        m = motion(s)
                        require(m['target'] == self.plan_start, 'Planned starting position changed')
                        actors = body.get('actors')
                        if actors is not None:
                            require(len(actors) == 1 and actors[0]['slot'] == 0
                                    and type(actors[0]['generation']) is int and actors[0]['generation'] == m.get('generation'), 'Actor generation changed')
                    else:
                        require(near(s, self.npc), 'Range not proven')
                        if path == OPEN:
                            require(service_idle(s, self.verify_current_quotes), 'Prior service exists')
                        else:
                            received(s, self.epoch, self.npc, self.request_id, self.verify_current_quotes)
                if path == '/api/logout':
                    self.capture_close(s)
                self.budget.claim(path)  # Before forwarding, including unknown delivery.
                if path == OPEN:
                    self.request_id = body['request_id']
                    self.report['open_intent'] = dict(body, mode=0)
                if path == '/api/login':
                    self.owned, self.report['ended_offline'] = True, False
                    self.closed_epoch = None
                self.report['requests'].append(dict(method='POST', path=path, stage=self.stage, body=copy(body)))
                self.save()
            elif path in reentry.READ_API:
                self.report['requests'].append(dict(method='GET', path=path, stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request', stage=self.stage, error=safe_error(error)))
            self.save()
            route.abort()

    def response(self, reply):
        path = urlsplit(reply.url).path
        if path in reentry.READ_API | POSTS:
            self.report['responses'].append(dict(path=path, status=reply.status, stage=self.stage))
        if reply.status >= 400 and path != '/favicon.ico':
            self.report['errors'].append(dict(source='http_status', status=reply.status, stage=self.stage))
        if reply.status == 200 and path in self.static and path != '/favicon.ico':
            try:
                name = 'web/index.html' if path == '/' else 'web/'+path.lstrip('/')
                raw = reply.body()
                require(len(raw) <= 128*1024*1024, 'Static HTTP response too large')
                observed = hashlib.sha256(raw).hexdigest()
                self.report['assets'][path] = observed  # Actual response bytes, not a disk substitute.
                require(self.source.get(name) == observed, 'Served static bytes differ from frozen source')
            except Exception:
                self.report['errors'].append(dict(source='asset_fingerprint'))

    def wait(self, predicate):
        end = min(self.opener.end, time.monotonic()+40)
        while time.monotonic() < end:
            require(not self.report['errors'], 'Browser error; never retry')
            s = self.state()
            if self.stage == 'login' and s.get('epoch') == self.offline_epoch:
                self.offline_preflight(s)
            else:
                self.inspect(s)
                if predicate(s):
                    return s
            self.page.wait_for_timeout(200)
        raise AssertionError('Observation timed out; never resend')

    def journal(self, epoch):
        raw = creation.read_regular(observe.JOURNAL, 1024*1024)
        op = journal_operation(json.loads(raw, object_pairs_hook=creation.unique_pairs), epoch)
        return op, hashlib.sha256(raw).hexdigest()

    def shot(self, name):
        # Only this service panel; never world/login/config/other-player screenshots.
        path = self.out/name
        self.page.locator('#pet-revive-panel').screenshot(path=str(path), timeout=5000)
        self.report['screenshots'].append(dict(file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), kind='pet_revive_panel_only'))

    def normal(self):
        before = self.state()
        self.report['offline_preflight'], self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'] = True
        self.closed_epoch = self.offline_epoch
        self.initial_operation, raw_hash = self.journal(self.offline_epoch)
        unselected_receipts(before)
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
        self.page.wait_for_function(UI_READY)
        self.stage = 'login'
        self.click('#character-login', '/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        unselected_receipts(waiting)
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
        self.baseline = public_assets(s, self.epoch)
        self.report['before_public'] = self.baseline
        self.initial_receipt = original_receipt(s)
        self.report['original_receipt_before'] = self.initial_receipt
        self.save()
        s = self.walk_to_target(s)
        self.report['before_open_public'] = public_assets(s, self.epoch)
        self.report['range_proof'] = {k:copy(motion(s).get(k)) for k in ('slot','cell','target','position_valid','position_requires_resync')}
        if self.verify_current_quotes:
            self.stage = 'ui_navigation'
            self.page.locator('[data-panel-target="pet-revive-panel"]').click()
            self.page.wait_for_function('()=>document.getElementById("pet-revive-panel").hidden===false')
            self.report['normal_service_navigation'] = True
        def observe_binding(reason):
            row = dict(reason=reason)
            try:
                row['fields'] = self.page.evaluate(UI_BINDING_OBSERVATION, dict(epoch=self.epoch,key=self.npc['key']))
            except Exception:
                row['observation_unavailable'] = True
            self.report.setdefault('ui_binding_observations', []).append(row)
            self.save()
        self.stage = 'ui_bind_wait'
        observe_binding('before_wait')
        try:
            self.page.wait_for_function('v=>petReviveUI.world===gameplay.world&&worldPreview.live.epoch===v.epoch&&petReviveUI.world.entities[v.key]?.resource===28', arg=dict(epoch=self.epoch,key=self.npc['key']))
        except Exception:
            observe_binding('wait_failed')
            raise
        observe_binding('wait_passed')
        self.stage = 'ui_select'
        observe_binding('before_select')
        try:
            self.page.locator('#pet-revive-list').select_option(self.npc['key'])
        except Exception:
            observe_binding('select_failed')
            raise
        observe_binding('select_passed')
        self.stage = 'open'
        self.click('#pet-revive-open', OPEN)
        s = self.wait(lambda s:s.get('pet_revive_service', {}).get('service') is not None)
        service = received(s, self.epoch, self.npc, self.request_id, self.verify_current_quotes)
        self.report['service'] = service
        self.report['tax_observed'] = True
        self.page.wait_for_function('s=>petReviveUI.world===gameplay.world&&JSON.stringify(petReviveUI.flow.service)===JSON.stringify(s)&&!document.getElementById("pet-revive-window").hidden&&document.getElementById("pet-revive-tax").textContent===`服务费率：${s.tax_ratio_raw}%（100% 为基础费用）`', arg=service)
        if self.verify_current_quotes:
            self.verify_quotes(s, service)
        self.shot('01-received-tax.png')
        self.stage = 'close_service'
        self.click('#pet-revive-close', CLOSE)
        s = self.wait(lambda s:service_idle(s, self.verify_current_quotes))
        self.page.wait_for_function('()=>document.getElementById("pet-revive-window").hidden&&petReviveUI.flow.service===null&&petReviveUI.flow.pending===null')
        self.shot('02-closed-service.png')
        self.report['after_public'] = public_assets(s, self.epoch)
        self.report['original_receipt_after'] = original_receipt(s)
        require(digest(self.report['original_receipt_after']) == digest(self.initial_receipt), 'Original online receipt changed')
        assert_assets(self.baseline, self.report['after_public'])
        audit(s, self.budget.moves, True, complete=True)
        self.report['packet_counts_before_logout'] = selection.counters(s)
        self.stage = 'logout'
        self.click('#live-disconnect', '/api/logout')
        ended = self.state()
        self.report['closes'].append(reward.validate_closed(ended, *self.close_observation))
        self.owned, self.report['ended_offline'] = False, True
        self.closed_epoch = ended['epoch']
        audit(ended, self.budget.moves, True, complete=True)
        unselected_receipts(ended)
        self.report['offline_public_operations_empty'] = True
        self.record('normally_closed', ended)
        final, raw_hash = self.journal(ended['epoch'])
        self.report.update(original_reward_operation_sha256_after=digest(final), journal_sha256_after=raw_hash)
        require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
        paths = [r['path'] for r in self.report['requests'] if r['method'] == 'POST']
        require(paths == ['/api/login','/api/characters/select']+[MOVE]*self.budget.moves+[OPEN,CLOSE,'/api/logout'], 'POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE missing')
        self.report.update(status='observed', assets_unchanged=True, original_reward_unchanged=True, tax_observed=True)

    def verify_quotes(self, state, service):
        self.stage = 'verify_current_quotes'
        quotes = current_quotes(state, self.epoch, self.npc, self.request_id)
        self.report['current_quotes'] = dict(service=copy(service), gold=state['world']['player']['gold'],
            quotes=quotes, scope='gateway_quote_math_and_disabled_ui_only', price_profile=QUOTE_PROFILE)
        self.report['current_quote_math_verified'] = True
        self.save()
        args = dict(epoch=self.epoch, service=service, quotes=quotes)
        # Wait only for production UI to catch up to the GET observation.
        for attempt in range(WAIT_SAMPLES):
            self.check_time()
            require(not self.report['errors'], 'Browser error during quote observation')
            observed = self.page.evaluate(QUOTE_UI_OBSERVATION, args)
            self.report['current_quote_ui'] = observed
            self.save()
            if quote_ui_matches(observed):
                break
            if attempt+1 < WAIT_SAMPLES:
                self.page.wait_for_timeout(SAMPLE_MS)
        require(quote_ui_matches(observed), 'Current quote UI/insufficient balance differs')
        latest = self.inspect(self.state())
        require(current_quotes(latest, self.epoch, self.npc, self.request_id) == quotes
                and received(latest, self.epoch, self.npc, self.request_id, True) == service,
                'Quotes/service changed during UI observation')
        self.report.update(insufficient_balance_ui_verified=True,
            zero_9f_observed=selection.counters(latest).get('zone:send:159', 0) == 0)
        require(self.report['zero_9f_observed'], 'Payment packet forbidden')
        self.save()

    def cleanup(self):
        # One T255 close budget, separate 35s cleanup allowance. Never take over
        # a new epoch/retry/role or infer that offline means our close succeeded.
        self.opener.end, self.opener.remaining = time.monotonic()+35, 8
        current = self.state()
        if not helper.is_offline(current):
            self.capture_close(current)
        require(self.close_observation is not None, 'No captured owned close identity')
        def record(path):
            self.report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
            self.save()
        close = reward.cleanup_owned(self.opener, self.state, *self.close_observation, self.budget, record)
        self.report['closes'].append(close)
        self.owned, self.report['ended_offline'] = False, True
        self.closed_epoch = self.epoch+1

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
    require(out.parent == ROOT/'var' and re.fullmatch(r't266-pet-revive-read-[A-Za-z0-9_-]+', out.name)
            and not out.exists(), 'Fresh dedicated var directory required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('exclusive-root-lease','read-only-service','print-source-digest','fresh-start','verify-current-quotes'):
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
    require(args.exclusive_root_lease and args.read_only_service and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch > 0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections == 0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch > 0 and args.expected_zone_connections in (1,2))),
            'Explicit root lease/read-only/offline and fresh-or-closed attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source identity required')
    if not args.fresh_start:
        reward.close_identity(args.expected_close_epoch, args.expected_offline_epoch-1, args.expected_zone_connections)
    source, head = hashes(), selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    old_hash = reentry.pinned_creation()
    out = fresh_output(args.output)
    out.mkdir(exist_ok=False)
    return Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
               args.expected_zone_connections,args.loaded_gateway_commit,loaded,fresh_start=args.fresh_start,
               verify_current_quotes=args.verify_current_quotes).execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed', failed_stage='preflight', error=safe_error(error))))
        raise SystemExit(1)

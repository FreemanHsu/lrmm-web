"""T1420 explicit single skill3/7 learning: pure full-entry/assets proof, no transport.

No timer exemption: inventory and equipment durations must stay exact. Pocket
raw is exact within an entry; only T373/T530 bytes96..99 may differ on recovery.
Local raw ordinal is never represented as the gateway's receive sequence.
"""
from copy import deepcopy
import math
import json
import sys
from live_owned_session import ROOT, require, stable_assets

sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from entry import map_entry
    from gameplay import inventory_entry
    from skills import skill_list, skill_points
    from pet_view import PetView
    from pet_synthesis_technique import parse_synthesis_techniques
    from quest_state import parse_quest_snapshot
    from storage_pet import matches_transfer_record
    from pet_summon_session import strict_equal as equal
    from skill_learning import SkillLearningIntent
    from skill_learning_profiles import profile
    from npc import npc_dialog
    from protocol import decode_update
finally:
    sys.path.pop(0)

EXTRA = (__file__, 'tests/unit/test_counter_learning_assets.py',
         'tests/unit/test_counter_learning_seven.py',
         'docs/tasks/T1356-counter-learning-three-contract.md',
         'docs/tasks/T1357-counter-learning-three-flow.md',
         'docs/tasks/T373-pet-reentry-timer.md', 'docs/tasks/T530-storage-pet-wire-time.md',
         'docs/evidence/t700-skill-learning-family.json',
         'docs/evidence/t703-learning-config-01.json',
         'docs/evidence/t1114-bulk-actual03/actual/report.json.gz',
         'docs/evidence/t1114-bulk-actual03/actual/packets.ndjson.gz')
VISIBILITY = {0x6a, 0x6b, 0x6c, 0x6d, 0x70, 0x71, 0x77}
ENTRY = {0x66, 0x67, 0x68, 0x43, 0x44, 0x4a, 0x46, 0xce}
NEW_SKILL = dict(skill=3, level=0, allocated_sp=0)


def learned_skill(skill):
    require(type(skill) is int and skill in (3, 7), 'Only explicit single skill3/7 permitted')
    return dict(skill=skill, level=0, allocated_sp=0)


def clock(value):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, 'Finite bridge clock required')
    return value


def prefix(state, rows):
    """Strict snapshot cutoff, original order and duplicate rows retained."""
    selected = []
    last = -1
    for row in rows:
        require(type(row) is dict and type(row.get('epoch')) is int and type(row.get('data')) is str
                and row.get('role','zone')=='zone' and row.get('direction','receive')=='receive',
                'Original RX row required')
        when = clock(row.get('received_ms'))
        require(when >= last, 'Original RX order regressed'); last = when
        if row['epoch'] == state['epoch'] and when <= clock(state['bridge_ms']):
            require(bytes.fromhex(row['data']), 'Empty original RX'); selected.append(row)
    return selected



def raw_equal(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def logical_rows(rows):
    """One source-proven46 event has two captures; retain originals elsewhere.

    This is not generic deduplication: require adjacent equal timestamp/body,
    skill_capture redactions=[] followed by the general capture without that key.
    """
    result=[];i=0
    while i<len(rows):
        row=rows[i]
        if bytes.fromhex(row['data'])[0]==0x46:
            require(i+1<len(rows) and row.get('redactions')==[] and 'redactions' in row,
                    'Missing first46 skill capture')
            other=rows[i+1]; wanted={k:v for k,v in row.items() if k!='redactions'}
            require(raw_equal(other,wanted),'Exact adjacent46 dual capture required')
            result.append(row);i+=2
        else:result.append(row);i+=1
    return result


def natural(role, body):
    require(len(body) == 5 and body[:2] == b'\xbd\x03' and body[2] in (10, 11), 'Only exact owner natural BD allowed')
    i, v = body[2], int.from_bytes(body[3:], 'little')
    require(role['stats'][i] <= v <= role['stats'][i+2], 'Natural vital decreased or exceeded max')
    role['stats'][i] = v
    role['hp'] = role['stats'][10]
    if 'mp' in role: role['mp'] = role['stats'][11]


def current(state, *, map_id="057"):
    require(type(map_id) is str and map_id in ("057", "003", "006", "023"), "Only explicit057/003/006/023 map")
    w = state.get('world') or {}; p = w.get('player') or {}
    require(state.get('ready') is True and state.get('connected') is True and state.get('phase') == 'online'
            and type(state.get('epoch')) is int and state['epoch'] > 0 and w.get('map') == map_id
            and p.get('name') == '1707120702' and type(p.get('type')) is int and p['type'] == 0,
            'Fresh slot2 owner/map required')
    require(all(w.get(k) is True for k in ('pets_snapshot_complete', 'skills_snapshot_complete',
            'quests_snapshot_complete', 'synthesis_techniques_complete')) and len(w['pets']) == 6,
            'Complete six-pocket entry required')
    require(state.get('pending') is None and not w['pickup_pending'] and not w['combat']['target'], 'Only peaceful idle observations')
    for container in (state,w):
        for key,op in container.items():
            if key.endswith('_operation') and isinstance(op,dict):
                require(op.get('status') not in ('pending','unconfirmed','conflict'),'Other unresolved operation')
    for key in ('shop_session','storage_session'):
        flow=state[key]
        require(not flow.get('pending') and not flow.get('uncertain'),'Unresolved service')
    require(state['shop_session'].get('catalog') is None and state['storage_session'].get('closed') is True,'Other service open')
    require(len(state['latest']) == 1, 'Only owner motion allowed')
    m = state['latest'][0]
    require(type(m.get('slot')) is int and m['slot'] == 0 and m.get('position_valid') is True
            and not m.get('position_requires_resync', False), 'Current valid owner motion required')
    for cell in (p['cell'], m['cell'], m['target']):
        require(type(cell) is list and len(cell) == 2 and all(type(v) is int and 0 <= v <= 255 for v in cell), 'True integer owner cells required')
    require(type(p['budget']) is int and 0 <= p['budget'] <= 255 and equal(m['budget'], p['budget']), 'Owner budget mismatch')
    require(type(p['stats']) is list and len(p['stats']) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in p['stats'])
            and 0 < p['hp'] == p['stats'][10] <= p['max_hp'] == p['stats'][12]
            and 0 <= p['stats'][11] <= p['stats'][13], 'Complete living owner stats required')
    fx = w['skill_effects']
    require(equal(p['effects'], []) and fx.get('complete') is True and equal(fx.get('effects'), [])
            and equal(fx.get('epoch'), state['epoch']) and equal(fx.get('kind'), 3)
            and equal(fx.get('entity'), p['entity_id']), 'Complete empty owner effects required')
    for key, row in w['pets'].items():
        view = PetView.from_packet(b'\x67' + bytes.fromhex(row['record_hex'])).public()
        expected = dict(view['view'], generation=row['generation'], origin=view['origin'],
                        projection_revision=view['revision'], provenance=view['provenance'],
                        stats_current=view['stats_current'], record_hex=row['record_hex'], raw_hash=view['origin']['raw_hash'])
        require(type(row['generation']) is int and row['generation'] > 0 and key == '1:'+str(row['slot'])
                and row['storage'] == 1 and equal(row, expected), 'Full current pocket PetView/raw mismatch')
    return state


def entry(state, rows, learned=False, moves=(), *, skill=3, map_id="057"):
    added = learned_skill(skill)
    current(state, map_id=map_id); raw_selected=prefix(state, rows); selected = logical_rows(raw_selected); packets = [bytes.fromhex(r['data']) for r in selected]
    def one(op):
        found = [p for p in packets if p[0] == op]
        require(len(found) == 1, 'One complete original entry packet required: '+hex(op)); return found[0]
    for op in (0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x49,0xbe,0x75):
        require(equal(state['packet_counts'].get('zone:receive:'+str(op),0),sum(b[0]==op for b in packets)), 'RX capture/count mismatch: '+hex(op))
    original = map_entry(one(0x66), 0)
    role = deepcopy(original['player']); role.update(hp=role['stats'][10], max_hp=role['stats'][12])
    if 'mp' in state['world']['player']: role['mp'] = role['stats'][11]
    w = state['world']; require(original['map'] == map_id, 'Raw66 map differs')
    require(equal(inventory_entry(one(0x68)), w['inventory']), 'Full original68 inventory differs')
    pets = [p[1:].hex() for p in packets if p[0] == 0x67]
    require(len(pets) == 6 and sorted(pets) == sorted(p['record_hex'] for p in w['pets'].values()), 'Exactly six original67 records required')
    require(equal(parse_quest_snapshot(one(0x43)), w['quests']), 'Full original43 differs')
    b44 = one(0x44)
    require(equal(parse_synthesis_techniques(b44), w['synthesis_techniques'])
            and equal(w['initial_sections']['0x44'], dict(bytes=len(b44)-1, payload_hex=b44[1:].hex())), 'Complete original44 differs')
    skills = skill_list(one(0x4a)); points = [skill_points(b) for b in packets if b[0] == 0x46]
    require(len(points) == 1 + int(learned) and all(equal(v, w['skill_points']) for v in points), 'Exact initial/zero-cost46 required')
    require(len([b for b in packets if b[0] == 0x49]) == int(learned)
            and len([b for b in packets if b[0] == 0xbe]) == int(learned), 'Only one learned49/BE allowed')
    if learned: skills.append(added)
    require(equal(sorted(skills,key=lambda r:r['skill']), sorted(w['skills'],key=lambda r:r['skill'])), 'Complete skills differ')
    entry_seen = False; motion = None; moved = 0
    for row, b in zip(selected, packets):
        require(b[0] in ENTRY | VISIBILITY | {0xbd,0x75,0xa7,0x49,0xbe}, 'Unexpected owner/asset packet')
        if b[0] == 0x66: entry_seen = True
        elif b[0] == 0xbd:
            require(entry_seen, 'BD before current66'); natural(role, b)
        elif b[0] == 0xbe:
            require(learned and len(b) == 5 and int.from_bytes(b[1:],'little') == role['gold']-4000, 'Exact4000GP raw debit required')
            role['gold'] -= 4000
        elif b[0] == 0x75:
            motion = decode_update(b)
            require(entry_seen and motion is not None and moved < len(moves) and equal(motion['target'], moves[moved]), 'Original75 not bound to owned move')
            moved += 1
    require(moved == len(moves), 'Every owned move needs original75')
    require(equal(role, w['player']), 'Full owner66/BD/BE replay differs')
    m = state['latest'][0]
    expected = motion or dict(slot=0, cell=role['cell'], target=role['cell'], deadline=original['clock']['server_tick'])
    require(all(equal(m[k],expected[k]) for k in ('slot','cell','target','deadline')), 'Latest motion differs from original66/75')
    return dict(epoch=state['epoch'], raw_count=len(raw_selected), player66=original['player'],
                roster={k:r['record_hex'] for k,r in w['pets'].items()}, full_entry=True)


def learning_proof(before, after, body, rows, *, skill=3):
    learned_skill(skill)
    current(before); current(after)
    require(before['epoch'] == after['epoch'] and clock(before['bridge_ms']) < clock(after['bridge_ms']), 'One current learning interval required')
    candidate = before['skill_learning']['candidate']; require(candidate is not None, 'Current selected skill candidate required')
    dialog=before['npc_session']['dialog']
    require(dialog is not None and equal(candidate['epoch'],before['epoch'])
            and equal(candidate['expected_resource'],267) and equal(dialog['resource'],267)
            and type(candidate['revision']) is int and equal(candidate['revision'],dialog['revision'])
            and candidate['npc_key']=='5:'+str(dialog['npc']), 'Current267 candidate binding required')
    wanted = {k:v for k,v in candidate.items() if k != 'cost'}; wanted['request_id'] = body.get('request_id')
    require(equal(body,wanted) and equal(candidate['skill'],skill) and equal(candidate['cost'],dict(gold=4000,skill_points=0))
            and equal(candidate['expected'], dict(gold=before['world']['player']['gold'],skill_points=before['world']['skill_points'],skills=before['world']['skills'])), 'Exact current selected skill request required')
    for op in (0x46,0xbe,0x49,0xa7):
        key='zone:receive:'+str(op)
        require(all(type(s['packet_counts'].get(key,0)) is int and s['packet_counts'].get(key,0)>=0 for s in (before,after))
                and after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==1, 'Unique current learning RX counter required')
    model = SkillLearningIntent(body['request_id'],skill,body['expected'],profile(skill),sequence=0)
    interval = [r for r in prefix(after, rows) if r['received_ms'] > before['bridge_ms']]
    business = [bytes.fromhex(r['data']) for r in logical_rows(interval) if bytes.fromhex(r['data'])[0] in (0x46,0xbe,0x49,0xa7)]
    require([b[0] for b in business] == [0x46,0xbe,0x49,0xa7], 'Exact original46/BE/49/A7 order required')
    for seq,b in enumerate(business,1):model.observe(b,sequence=seq)
    actual = after['skill_learning']['operation']; expected = model.public()
    require(expected['status'] == 'confirmed' and equal(actual,dict(expected,epoch=before['epoch'],npc_key=body['npc_key'],revision=body['revision'])), 'Actual/model complete learning receipt differs')
    d = after['npc_session']['dialog']; raw = npc_dialog(business[-1]); n = before['npc_session']['dialog']
    require(d is not None and d['request_id'] == body['request_id'] and d['revision'] == body['revision']+1
            and d['npc'] == n['npc'] == raw['npc'] and d['resource'] == 267
            and all(equal(d.get(k),raw[k]) for k in ('text','text_encoding_valid','options'))
            and not after['npc_session']['pending'] and not after['npc_session']['uncertain'], 'Current full A7 binding differs')
    return dict(body=deepcopy(body), before=deepcopy(before), after=deepcopy(after), receipt=deepcopy(actual), raw=deepcopy(interval))


class CounterLearningAssets:
    def __init__(self, state, rows, *, skill=3):
        learned_skill(skill); self.skill = skill
        self.initial = deepcopy(current(state)); self.previous = deepcopy(state); self.receipt = None
        require(not any(r['skill'] == self.skill for r in state['world']['skills']) and type(state['world']['player']['gold']) is int
                and state['world']['player']['gold'] >= 4000, 'Fresh unlearned selected skill and sufficient GP required')
        self.fresh = entry(state,rows,skill=self.skill)
        self.prefixes = {state['epoch']: deepcopy(prefix(state, rows))}

    def observe(self, state, rows, requests=()):
        current(state); a, old, w = self.initial, self.previous, state['world']
        require(clock(a['bridge_ms']) <= clock(old['bridge_ms']) <= clock(state['bridge_ms']) <= clock(a['bridge_ms'])+600000, '600-second monotonic flow limit')
        same = state['epoch'] == a['epoch']
        require(same or self.receipt is not None and state['epoch'] > a['epoch'], 'Only completed learning recovery allowed')
        if self.receipt is not None:
            require(raw_equal(self.receipt,learning_proof(self.receipt['before'],self.receipt['after'],self.receipt['body'],rows,skill=self.skill)),'Stored receipt differs from original proof')
        moves=[]
        for r in requests:
            if r['path'] == '/api/move' and r['body']['epoch'] == state['epoch']:
                actors=r['body']['actors']
                require(set(r['body'])=={'epoch','actors'} and type(r['body']['epoch']) is int
                        and len(actors)==1 and set(actors[0])=={'slot','generation','target'}
                        and equal(actors[0]['slot'],0) and equal(actors[0]['generation'],a['latest'][0]['generation']), 'Only current owner movement allowed')
                moves.append(actors[0]['target'])
        require(len(moves)<=12, 'Twelve moves maximum')
        observed_prefix=prefix(state,rows); prior_prefix=self.prefixes.get(state['epoch'],[])
        require(raw_equal(observed_prefix[:len(prior_prefix)],prior_prefix),'Previously observed raw prefix changed')
        proof = entry(state,rows,learned=bool(self.receipt) and same,moves=moves,skill=self.skill)
        for key, row in a['world']['pets'].items():
            require(key in w['pets'] and (equal(row,w['pets'][key]) if same else
                    matches_transfer_record(row['record_hex'],w['pets'][key]['record_hex'])), 'Protected full pocket raw changed')
        expected=stable_assets(a['world']); actual=stable_assets(w)
        if self.receipt:
            expected['player']['gold']-=4000;expected['skills'].append(learned_skill(self.skill))
        for v in (expected,actual):v['skills'].sort(key=lambda r:r['skill'])
        # Natural HP/MP proven by original66/BD, never an unproved range exemption.
        expected['player']['stats'][10]=actual['player']['stats'][10];expected['player']['hp']=actual['player']['hp']
        require(equal(w['player']['budget'],a['world']['player']['budget']),'Owner budget changed without supported raw mechanism')
        require(equal(expected,actual), 'Protected non-target assets changed; no timer exemptions')
        op=state['skill_learning']['operation']
        if self.receipt:
            want=deepcopy(self.receipt['receipt'])
            if not same:want['prior_session']=True
            require(equal(op,want),'Learning receipt changed or recovery filled old ACK')
        else:require(op is None or op.get('status')=='confirmed','Unowned unresolved learning')
        if state['epoch']==old['epoch']:
            require(equal(state['latest'][0]['generation'],old['latest'][0]['generation']), 'Same-entry owner generation changed')
            require(equal(old['world']['player']['entity_id'],w['player']['entity_id']), 'Same-entry owner changed')
        else:
            previous_role=deepcopy(old['world']['player'])
            new66=next(r for r in prefix(state,rows) if bytes.fromhex(r['data'])[0]==0x66)
            tail=[r for r in prefix(dict(epoch=old['epoch'],bridge_ms=state['bridge_ms']),rows) if r['received_ms']>old['bridge_ms']]
            for r in tail:
                require(r['received_ms']<new66['received_ms'],'Late retired-entry packet')
                b=bytes.fromhex(r['data'])
                if b[0]==0xbd:natural(previous_role,b)
                else:require(b[0] in VISIBILITY,'Unexpected old-entry recovery tail')
            for k in ('stats','budget','free_points','gold','effects'):
                require(equal(proof['player66'][k],previous_role[k]),'Recovery66 rolled back/changed '+k)
            require(equal(proof['player66']['cell'],old['latest'][0]['target']), 'Recovery66 not at last proven target')
        self.previous=deepcopy(state)
        self.prefixes[state['epoch']]=deepcopy(observed_prefix)
        return proof

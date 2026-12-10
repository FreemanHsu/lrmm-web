"""T1114 bounded C7 composition for an already authenticated root OwnedSession.

No CLI, login, browser creation, transport, cleanup or retry. Root owns every
write/lease/authentication boundary and normal/exceptional close. Historical
T1103 is comparison evidence only, never an operational source or generation.
"""
from copy import copy, deepcopy
import gzip
import hashlib
import json
from math import isfinite
import time
import sys

from live_owned_session import ROOT, require, npc, source_hashes
from quickbar_member_item_flow import packet_rows, entry_proof as original_entry, DELAYED_MODE
from test_pet_heal_live import complete, writes
from test_pet_target_live import preparation_lifecycle, snapshot_rx_prefix, _rows, origin_bytes as unchanged_origin_bytes
from test_map113_live import assets
from test_self_effect_family_live import EXISTING_TIMERS
from test_fireball_live import differences
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from pet_revive import parse_revive_service
    from pet_revive_all_intent import PetReviveAllIntent
    from pet_revive_intent import _equal, _service
    from pet_revive_price import quote
    from storage_pet import matches_transfer_record
    from shop import gold_update
    from entry import map_entry
    from skills import skill_list, skill_points
finally:
    sys.path.pop(0)

OPEN, PAY, CLOSE = '/api/pets/revive/open', '/api/pets/revive/all', '/api/pets/revive/close'
MAX_SECONDS, MAX_MOVES, MAX_FEE = 600, 12, 45396
TARGETS = (3, 4)
BASELINE = 'docs/evidence/t1103-delayed-f-actual01/actual/report.json.gz'
BASELINE_SHA = 'b8b2228c235e571184912a37fd6b1195d16a3a468d3b8f8a7a8c4db9c1868714'
EXTRA = tuple(str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/browser').glob('*.py'))) + (
    BASELINE, 'docs/tasks/T1110-bulk-revive-shared-contract.md',
    'docs/tasks/T1114-bulk-revive-live-flow.md', 'tests/unit/test_pet_revive_all_flow.py')


def baseline():
    raw = gzip.decompress((ROOT / BASELINE).read_bytes())
    require(hashlib.sha256(raw).hexdigest() == BASELINE_SHA, 'Frozen T1103 report differs')
    states = [r['state'] for r in json.loads(raw)['steps'] if r['step'] == 'quick_item_before_close']
    require(len(states) == 1 and states[0]['epoch'] == 775, 'Actual T1103 final step required')
    return states[0]


def origin_bytes(pet):
    # Existing helper assumes immutable variant. A4 derives variant0 while
    # deliberately retaining its received variant1 origin; do not rewrite it.
    raw = bytes.fromhex(pet['record_hex'])
    require(len(raw)==120, 'Complete original120B required')
    if raw[30] != pet['variant']:
        require(pet['storage']==1 and pet['slot'] in TARGETS and raw[30]==1
                and pet['variant']==0 and pet['provenance']=='revive'
                and type(pet['projection_revision']) is int and pet['projection_revision']>0,
                'Only actual A4-derived variant may differ from origin')
    return unchanged_origin_bytes(dict(pet,variant=raw[30]))


def current(s, *, revived=False):
    require(complete(s) and s.get('connected') is True and s.get('pending') is None
            and s.get('mode') == 'standalone', 'Complete idle root-owned entry required')
    w, owner = s['world'], s['world']['player']
    require(w['map'] == s['map'] == '057' and owner['name'] == '1707120702'
            and type(owner['type']) is int and owner['type'] == 0
            and owner.get('status', 0) == 0 and not w['pickup_pending']
            and not w['combat']['target'], 'Fresh peaceful slot2 identity/map required')
    require(w['synthesis_techniques_complete'] is True and type(w['synthesis_techniques']) is list
            and type(w['initial_sections']['0x44']) is dict, 'Complete original assets required')
    require(set(w['pets']) == {f'1:{i}' for i in range(6)} and len(s['latest']) == 1
            and type(s['latest'][0]['slot']) is int and s['latest'][0]['slot'] == 0
            and s['latest'][0]['position_valid'] is True
            and not s['latest'][0].get('position_requires_resync'), 'Six pocket pets, only owner actor required')
    for key, pet in [('owner', owner), *w['pets'].items()]:
        stats = pet['stats']
        require(type(stats) is list and len(stats) == 14
                and all(type(v) is int and 0 <= v <= 65535 for v in stats)
                and stats[10] == pet['hp'] <= stats[12] == pet['max_hp']
                and stats[11] <= stats[13], 'Complete exact bounded stats required')
        if key == 'owner':
            require(stats[10] > 0, 'Living owner required')
            continue
        slot = pet['slot']; raw = origin_bytes(pet)
        require(type(slot) is int and type(pet['storage']) is int and pet['storage'] == 1
                and key == f'1:{slot}' and raw[:2] == bytes((1, slot))
                and pet['record_hex'] == raw.hex() and pet['raw_hash'] == hashlib.sha256(raw).hexdigest()
                and _equal(pet['origin'], dict(storage=1, slot=slot, record_hex=raw.hex(), raw_hash=pet['raw_hash']))
                and type(pet['generation']) is int and pet['generation'] > 0
                and pet['stats_current'] is True and type(pet['variant']) is int
                and pet['variant'] == (0 if revived or slot not in TARGETS else 1)
                and type(pet['equipment_slots']) is int and 0 <= pet['equipment_slots'] <= 3,
                'Exact current complete pocket source required')
        if slot in TARGETS:
            require(type(pet['level']) is int and pet['level'] == 38
                    and pet['resource'] == (341 if slot == 3 else 327), 'Only reviewed two Lv38 sources')
    return s['latest'][0]


def budget(s, *, moves=0, opened=0, paid=0):
    require(type(moves) is int and 0 <= moves <= MAX_MOVES and opened in (0, 1) and paid in (0, 1),
            'Finite action budget required')
    expected = {'zone:send:100': 1, 'zone:send:105': 1}
    for opcode, count in ((0x72, moves), (0x9b, opened), (0xc7, paid)):
        if count: expected['zone:send:' + str(opcode)] = count
    require(writes(s) == expected, 'Unexpected zone write; no other business or replay')
    require(s['packet_counts'].get('zone:receive:156',0)==opened
            and s['packet_counts'].get('zone:receive:190',0)==2*paid
            and s['packet_counts'].get('zone:receive:164',0)==2*paid,
            'Exact service and two-pair receive counts required')
    heartbeats = s['packet_counts'].get('zone:send:None', 0)
    require(type(heartbeats) is int and 0 <= heartbeats <= 24, 'Finite heartbeat budget exceeded')


def selection(s):
    current(s)
    service = s['pet_revive_service']['service']; _service(service)
    merchant = npc(s, 28, near=True)
    require(service['resource'] == 28 and service['npc'] == merchant['id']
            and not s['pet_revive_service']['pending'] and not s['pet_revive_service']['uncertain']
            and s['pet_revive_capabilities'].get('28', {}).get('all_revive') is True,
            'Fresh explicit bulk service capability required')
    targets = []
    for slot in TARGETS:
        pet = s['world']['pets'][f'1:{slot}']; price = quote(pet['level'], service['tax_ratio_raw'])
        maximum = max(quote(pet['level'], t)['fee'] for t in range(256))
        targets.append(dict(pocket_slot=slot, source_generation=pet['generation'], level=pet['level'],
                            **price, maximum_fee=maximum))
    gold = s['world']['player']['gold']
    require(type(gold) is int and MAX_FEE <= gold <= 0xffffffff, 'Full maximum budget required')
    expected = dict(profile_id='pet-revive-all-verified-v1', targets=targets,
                    quoted_total=sum(r['fee'] for r in targets), maximum_total_fee=MAX_FEE,
                    gold_before=gold, affordable=True)
    require(_equal(s['pet_revive_service'].get('bulk_quote'), expected), 'Fresh full bulk quote differs')
    return dict(epoch=s['epoch'], expected_service=deepcopy(service),
        expected_pockets=[deepcopy(s['world']['pets'].get(f'1:{i}')) for i in range(20)],
        expected_quotes=targets, expected_gold=gold, maximum_total_fee=MAX_FEE)


def entry_proof(rows, s, *, revived=False):
    current(s, revived=revived)
    prefix = snapshot_rx_prefix(s, rows)
    result = original_entry(prefix, s, mode=DELAYED_MODE)
    owner = [map_entry(bytes.fromhex(r['data']),r['received_ms'])['player'] for r in prefix if r['data'].startswith('66')]
    require(len(owner)==1 and all(_equal(v,s['world']['player'].get(k)) for k,v in owner[0].items()),
            'Full original66 owner fields differ')
    for opcode, parser, key in ((0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
        packets=[r for r in prefix if int(r['data'][:2],16)==opcode]
        if len(packets)==2 and opcode==0x46:
            require(packets[0]['data']==packets[1]['data'] and packets[0]['received_ms']==packets[1]['received_ms']
                    and sum('redactions' in r for r in packets)==1,'Unexplained duplicate skill point capture')
        else: require(len(packets)==1,'One original skill section required')
        require(all(_equal(parser(bytes.fromhex(r['data'])),s['world'][key]) for r in packets),'Original skill assets differ')
    life = preparation_lifecycle(s, prefix)
    require(len([r for r in prefix if r['data'].startswith('67')]) == 6, 'Exactly six full entry67')
    result.update(lifecycle_revision=life.snapshot()['revision'], raw_prefix=deepcopy(prefix))
    return result


def asset_observation(reference, previous, s, *, revived=False, spent=0, historical=False):
    """All decoded assets exact except evidenced A4 and existing bounded timers.

    Received origins stay unchanged. Recovery comparison copies may compensate
    exactly state30/currentHPMP82..85 derived from A4; only96..99 remain opaque.
    """
    current(s, revived=revived)
    stamps = [q['bridge_ms'] for q in (reference, previous, s)]
    require(all(type(v) in (int, float) and isfinite(v) and v >= 0 for v in stamps)
            and stamps[0] <= stamps[1] <= stamps[2], 'Finite monotonic snapshot clocks required')
    if not historical: require(stamps[2]-stamps[0] <= MAX_SECONDS*1000, '600 second observation budget exceeded')
    require(type(spent) is int and 0 <= spent <= MAX_FEE, 'Exact bounded actual debit required')
    a, b = assets(reference['world']), assets(s['world'])
    a['player']['gold'] -= spent
    evidence = dict(pet_wire_changes=[], timers=[], differences=[], owner_stats=deepcopy(s['world']['player']['stats']))
    for group, items in b['inventory'].items():
        for slot, row in items.items():
            old = a['inventory'][group].get(slot)
            if old is None or old['duration'] == row['duration']: continue
            recent = previous['world']['inventory'][group].get(slot)
            require(recent is not None and (group, old['item']) in EXISTING_TIMERS
                    and type(row['duration']) is int and 0 < row['duration'] <= recent['duration'] <= old['duration']
                    and old['duration']-row['duration'] <= (stamps[2]-stamps[0])/1000+5,
                    'Unknown timer change; no expanded exemption')
            evidence['timers'].append(dict(group=group, slot=slot, before=old['duration'], after=row['duration']))
            row['duration'] = old['duration']
    require(a['pets'].keys() == b['pets'].keys(), 'Frozen six-pet roster changed')
    for key, old in reference['world']['pets'].items():
        now = s['world']['pets'][key]; prior = previous['world']['pets'][key]
        expected = a['pets'][key]
        changed_by_a4 = revived and old['slot'] in TARGETS and old['variant'] == 1
        if changed_by_a4:
            expected['variant'] = 0; expected['stats'][10:12] = expected['stats'][12:14]
        oldraw, newraw = origin_bytes(old), origin_bytes(now)
        if previous['epoch'] == s['epoch']:
            require(prior['generation'] == now['generation'] and origin_bytes(prior) == newraw,
                    'Same-entry generation or complete origin changed')
        cross = reference['epoch'] != s['epoch']
        if cross:
            # These are comparison copies only, never stored as received67.
            comparison = bytearray(newraw)
            if changed_by_a4:
                require(newraw[30] == 0 and list(int.from_bytes(newraw[i:i+2], 'little') for i in (82,84))
                        == expected['stats'][10:12], 'Recovered A4 fields differ from actual expected max values')
                comparison[30] = oldraw[30]; comparison[82:86] = oldraw[82:86]
            require(matches_transfer_record(oldraw.hex(), comparison.hex()), 'Unproved recovery raw bytes changed')
        else:
            require(oldraw == newraw, 'Same-entry original120B changed')
        offsets = [i for i, (u,v) in enumerate(zip(oldraw,newraw)) if u != v]
        if offsets: evidence['pet_wire_changes'].append(dict(key=key, before=oldraw.hex(), after=newraw.hex(),
            before_sha256=hashlib.sha256(oldraw).hexdigest(), after_sha256=hashlib.sha256(newraw).hexdigest(),
            offsets=offsets, classification='actual_new_entry_record_difference_not_full120B_identity'))
    evidence['differences'] = differences(a,b)
    require(not evidence['differences'], 'Protected complete assets or exact owner stats changed')
    return evidence


def interval(rows, before, after):
    require(type(before['bridge_ms']) in (int,float) and isfinite(before['bridge_ms'])
            and before['bridge_ms'] <= after['bridge_ms'] and before['epoch'] == after['epoch'],
            'Exact finite same-entry raw interval required')
    return [r for r in snapshot_rx_prefix(after, rows) if r['received_ms'] > before['bridge_ms']]



def service_reply_proof(before, after, rows):
    """One received9C captured by on_packet and accepted observe_npc_service.

    Both synchronous writers use the same epoch/t/body. This is a specific
    accepted-revive capture shape, not payload/time deduplication. Keep both
    original rows and require independent Connection trace counts.
    """
    interval(rows,before,after)  # Strict existing epoch/time prefix validation.
    service=selection(after)['expected_service']
    deltas={}
    for key in ('zone:send:155','zone:receive:156'):
        a=before['packet_counts'].get(key,0);b=after['packet_counts'].get(key,0)
        require(type(a) is int and type(b) is int and a>=0 and b==a+1,
                'Exactly one actual9B/9C trace increment required')
        deltas[key]=b-a
    captures=[(i,r) for i,r in enumerate(rows) if r['epoch']==after['epoch']
              and before['bridge_ms']<r['received_ms']<=after['bridge_ms']
              and bytes.fromhex(r['data'])[:1]==b'\x9c']
    require(len(captures)==2,'Exactly two accepted-revive9C capture rows required')
    (i,a),(j,b)=captures
    require(j==i+1 and set(a)==set(b)=={'epoch','received_ms','data'}
            and type(a['epoch']) is int and type(b['epoch']) is int
            and type(a['received_ms']) is type(b['received_ms']) and a==b,
            'Exact adjacent same-schema accepted-revive9C capture pair required')
    require(a['data']==bytes.fromhex(a['data']).hex()
            and _equal(parse_revive_service(bytes.fromhex(a['data'])),
                       {k:service[k] for k in ('npc','mode','tax_ratio_raw')}),
            'Actual current9C service differs')
    return dict(classification='one_received_9c_two_accepted_revive_capture_sites',
                capture_row_indexes=[i,j],capture_rows=deepcopy([a,b]),
                packet_count_deltas=deltas,service=deepcopy(service))


def receipt_proof(before, after, body, rows, events):
    require(_equal({k:v for k,v in body.items() if k!='request_id'}, selection(before))
            and set(body) == set(selection(before)) | {'request_id'}, 'Exact guarded bulk body required')
    current(after, revived=True)
    require(before['epoch'] == after['epoch'] == body['epoch'], 'No cross-entry ACK')
    life = preparation_lifecycle(before, rows)
    snap = life.snapshot(); sequence = snap['last_sequence']
    tracker = PetReviveAllIntent(body['request_id'], life,
        expected_pockets=[snap['records'].get(f'1:{i}') for i in range(20)],
        service=body['expected_service'], expected_service=body['expected_service'],
        quotes=body['expected_quotes'], maximum_total_fee=body['maximum_total_fee'],
        gold=body['expected_gold'], sequence=sequence)
    frames = interval(rows,before,after)
    economic = [r for r in frames if int(r['data'][:2],16) in (0xbe,0xa4)]
    require([int(r['data'][:2],16) for r in economic] == [0xbe,0xa4,0xbe,0xa4]
            and [bytes.fromhex(r['data'])[1] for r in economic if r['data'].startswith('a4')] == list(TARGETS),
            'Exactly two ordered original BE/A4 pairs required')
    gold = body['expected_gold']; result = None; stages=[tracker.public()]; owner_stages=[]
    for row in economic:
        packet = bytes.fromhex(row['data']); prior = copy(life); oldgold = gold; sequence += 1
        if packet[0] == 0xbe: gold = gold_update(packet)
        else: life.apply(packet,before['epoch'],sequence)
        result = tracker.observe(packet,prior,life,before['epoch'],sequence,gold_before=oldgold,gold_after=gold)
        stages.append(tracker.public())
        if packet[0]==0xa4: owner_stages.append(_rows(life.snapshot()['records']))
    require(result == 'confirmed' and _equal(_rows(life.snapshot()['records']), after['world']['pets'])
            and life.snapshot()['revision'] == after['world']['pet_roster_revision']
            and gold == after['world']['player']['gold'], 'Actual lifecycle, charges or complete final pets differ')
    # Replay the whole current prefix too, so other lifecycle frames cannot disappear.
    preparation_lifecycle(after, rows)
    actual = after['pet_revive_all_operation']; expected = tracker.public()
    last = 0; sequence_map={}
    for old, row in zip(expected['targets'], actual.get('targets', [])):
        bseq, aseq = row.get('be_sequence'), row.get('a4_sequence')
        require(type(bseq) is int and type(aseq) is int and last < bseq < aseq <= 2**53-1,
                'Actual receipt RX sequences must be strict ordered integers')
        sequence_map[old['be_sequence']]=bseq;sequence_map[old['a4_sequence']]=aseq
        old.update(be_sequence=bseq,a4_sequence=aseq); last=aseq
    require(_equal(expected, actual), 'Current full confirmed receipt differs')
    require(after['packet_counts'].get('zone:receive:190',0)-before['packet_counts'].get('zone:receive:190',0)==2
            and after['packet_counts'].get('zone:receive:164',0)-before['packet_counts'].get('zone:receive:164',0)==2,
            'Exactly two BE and A4 RX counts required')
    sent = writes(before); sent['zone:send:199'] = sent.get('zone:send:199',0)+1
    require(writes(after)==sent, 'One C7 only; no 9F/C3/items or replay')
    ev = [e for e in events if e.get('epoch')==before['epoch'] and type(e.get('id')) is int
          and before['last_event_id'] < e['id'] <= after['last_event_id']]
    require(all(a['id']<b['id'] for a,b in zip(ev,ev[1:])), 'Ordered unique actual SSE required')
    for stage in stages:
        for row in stage['targets']:
            for field in ('be_sequence','a4_sequence'):
                if row[field] is not None:row[field]=sequence_map[row[field]]
        if stage['pending_gold'] is not None:
            stage['pending_gold']['sequence']=sequence_map[stage['pending_gold']['sequence']]
    progress=[e for e in ev if e['type']=='pet_revive_all_operation'
              and (e.get('operation') or {}).get('request_id')==body['request_id']]
    matched=-1
    for e in progress:
        indices=[i for i,stage in enumerate(stages) if _equal(stage,e['operation'])]
        require(len(indices)==1 and indices[0]>=matched,'Actual SSE full progress differs or regressed')
        matched=indices[0]
    require(all(any(_equal(stage,e['operation']) for e in progress) for stage in stages[1:]),
            'Every actual BE/A4 must have full matching progress SSE')
    cursor=0; bindings=[]
    for index,row in enumerate(actual['targets']):
        gold_events=[e for e in ev if e['id']>cursor and e['type']=='gold' and e.get('gold')==row['gold_after']
                     and e.get('received_ms')==economic[2*index]['received_ms']]
        require(gold_events,'Missing actual BE gold SSE'); g=gold_events[0]
        owner=[e for e in ev if e['id']>g['id'] and e['type']=='owner_pets' and e.get('opcode')==0xa4
               and _equal(e.get('pets'),owner_stages[index])
               and e.get('sequence')==row['a4_sequence'] and e.get('received_ms')==economic[2*index+1]['received_ms']]
        pending=[e for e in ev if e['type']=='pet_revive_all_operation'
                 and (e.get('operation') or {}).get('request_id')==body['request_id']
                 and (e['operation'].get('pending_gold') or {}).get('sequence')==row['be_sequence']]
        require(owner and pending and any(g['id']<p['id']<owner[0]['id']
            and _equal(p['operation']['pending_gold'],dict(sequence=row['be_sequence'],gold_before=row['gold_before'],gold_after=row['gold_after']))
            for p in pending), 'Missing actual SSE unpaired BE / owner A4 sequence evidence')
        cursor=owner[0]['id']; bindings.append(dict(gold=g,owner_a4=owner[0],pending=pending))
    final=[e for e in ev if e['id']>cursor and e['type']=='pet_revive_all_operation' and _equal(e.get('operation'),actual)]
    require(final,'Missing exact final confirmed SSE')
    return dict(receipt=deepcopy(actual), actual_pairs=deepcopy(economic), sse_bindings=bindings,
        final_sse=final[-1], ordered_raw_verified=True,
        absolute_rx_sequences_evidence='actual SSE receipts and owner_pets.sequence, not raw capture',
        raw_outbound_C7_captured=False, send_C7_evidence='guarded exact body + zone:send:199 delta1',
        wire_transaction_id=False)


def owner_stats_window(rows, reference, after):
    """A transient owner debit cannot disappear into equal endpoint vitals."""
    source=reference['world']['player']; evidence=[]
    for row in interval(rows,reference,after):
        packet=bytes.fromhex(row['data'])
        if packet[0] in (0xbc,0xbd) and len(packet)>1 and packet[1]==3:
            if packet[0]==0xbd:
                require(len(packet)==5 and packet[2]<14
                        and int.from_bytes(packet[3:],'little')==source['stats'][packet[2]],
                        'Actual owner stat changed during bulk flow')
            else:
                require(len(packet)==33 and [int.from_bytes(packet[i:i+2],'little') for i in range(2,30,2)]==source['stats']
                        and int.from_bytes(packet[30:32],'little')==source['free_points'],
                        'Actual owner full stats changed during bulk flow')
            evidence.append(deepcopy(row))
    return evidence


def run(x, raw, entry_offset):
    require(callable(getattr(x,'bulk_revive_boundary',None)), 'Root bulk boundary callback required')
    require(not x.report.get('bulk_revive_started'), 'Finite flow already started; never retry')
    x.report['bulk_revive_started']=True; x.save(); start=time.monotonic()
    p=x.page; fresh=x.snapshot('bulk_revive_fresh'); previous=fresh
    start_requests=len(x.report['requests']); moves=opened=paid=0; spent=0; successful=False
    def boundary(stage,before,after):
        require(time.monotonic()-start<=MAX_SECONDS and not x.report['errors'], 'Deadline/error: root cleanup only')
        require(x.bulk_revive_boundary(stage,before,after) is True, 'Root boundary rejected: '+stage)
    def same(s):
        require(all(_equal(s[k],fresh[k]) for k in ('epoch','entry_generation','retry','transport'))
                and s['world']['player']['entity_id']==fresh['world']['player']['entity_id'], 'Entry changed; no inferred recovery')
    def capture():return packet_rows(raw,entry_offset,raw.stat().st_size)
    def observe(label,s,*,recovered=False):
        nonlocal previous
        x.snapshot(label,s)
        if not recovered:
            same(s);budget(s,moves=moves,opened=opened,paid=paid)
            x.report['bulk_owner_stat_packets']=owner_stats_window(capture(),fresh,s)
        else:budget(s)
        preparation_lifecycle(s,capture())
        proof=asset_observation(fresh,previous,s,revived=successful,spent=spent)
        x.report.setdefault('bulk_asset_observations',[]).append(dict(label=label,**proof));x.save();previous=s
    boundary('fresh',None,fresh);current(fresh);budget(fresh)
    x.report['bulk_baseline_comparison']=asset_observation(baseline(),baseline(),fresh,historical=True)
    x.report['bulk_fresh_raw']=entry_proof(capture(),fresh);x.save()
    # The existing helper checks proximity again after the twelfth move.
    def movement_check(s,count):
        nonlocal moves
        moves=count;observe('bulk_move_'+str(count),s);budget(s,moves=moves)
        boundary('approach',fresh,s)
    near,moves=x.approach(28,[119,108],movement_check,limit=MAX_MOVES)
    x.panel('pet-revive');p.locator('#pet-revive-list').select_option(npc(near,28,near=True)['key'])
    # Passive bounded SSE observation; no parallel action/transport implementation.
    p.evaluate('''()=>{window.t1114Events=[];window.t1114Overflow=false;window.t1114Last=0;
      window.t1114Observer=new EventSource('/api/events');window.t1114Open=false;
      t1114Observer.addEventListener('open',()=>{window.t1114Open=true});
      t1114Observer.addEventListener('message',m=>{const e=JSON.parse(m.data);t1114Last=Math.max(t1114Last,e.id||0);
        if(t1114Events.length>=4096){window.t1114Overflow=true;return}t1114Events.push(e)});}''')
    try:
        p.wait_for_function('()=>window.t1114Open===true',timeout=10000)
        before=x.state();observe('bulk_before_open',before);boundary('before_open',fresh,before)
        merchant=npc(before,28,near=True)
        x.click('#pet-revive-open',OPEN,dict(epoch=before['epoch'],npc_key=merchant['key'],expected_resource=28),fresh=True)
        service_state=x.wait(lambda s:s['epoch']!=fresh['epoch'] or (s.get('pet_revive_service') or {}).get('service') is not None)
        opened=1;observe('bulk_service',service_state);budget(service_state,moves=moves,opened=1)
        x.report['bulk_service_raw']=service_reply_proof(before,service_state,capture());x.save()
        service=x.report['bulk_service_raw']['service']
        boundary('after_open',before,service_state)
        p.wait_for_function('()=>window.petReviveAllUI&&!document.getElementById("pet-revive-all-preview").disabled',timeout=5000)
        p.locator('#pet-revive-all-preview').click();x.shot('bulk-preview')
        p.wait_for_function('()=>!document.getElementById("pet-revive-all-confirm").disabled',timeout=5000)
        posted=len(x.report['requests']);p.locator('#pet-revive-all-cancel').click()
        cancelled=x.state();observe('bulk_cancelled',cancelled)
        require(len(x.report['requests'])==posted and writes(cancelled)==writes(service_state),'Preview cancel must send zero POST')
        x.report['bulk_cancel_zero_POST']=True;boundary('cancelled',service_state,cancelled)
        p.locator('#pet-revive-all-preview').click()
        before=x.state();observe('bulk_before_confirm',before);body=selection(before)
        summary=p.locator('#pet-revive-all-summary').inner_text()
        require(all(str(v) in summary for v in (2,sum(t['fee'] for t in body['expected_quotes']),MAX_FEE)), 'Normal preview totals missing')
        require(p.locator('#pet-revive-all-targets').locator('li').count()==2,'Normal preview must list exactly two targets')
        boundary('before_confirm',service_state,before);x.click('#pet-revive-all-confirm',PAY,body,fresh=True)
        body=deepcopy(x.report['requests'][-1]['body']);x.report['bulk_body']=body;x.save()
        result=x.wait(lambda s:s['epoch']!=before['epoch'] or
            (s.get('pet_revive_all_operation') or {}).get('request_id')==body['request_id']
            and (s['pet_revive_all_operation']['status']!='pending'),timeout=10)
        x.snapshot('bulk_result',result);same(result)
        p.wait_for_function('id=>(window.t1114Last||0)>=id',arg=result['last_event_id'],timeout=5000)
        require(p.evaluate('()=>!window.t1114Overflow'),'Bounded SSE capture overflow')
        events=p.evaluate('()=>window.t1114Events');x.report['bulk_events']=events;x.save()
        x.report['bulk_proof']=receipt_proof(before,result,body,capture(),events);x.save()
        successful=True;paid=1;spent=x.report['bulk_proof']['receipt']['confirmed_total_fee']
        observe('bulk_confirmed_assets',result);budget(result,moves=moves,opened=1,paid=1)
        boundary('confirmed',before,result);x.shot('bulk-confirmed')
        x.click('#pet-revive-close',CLOSE,dict(epoch=result['epoch'],request_id=service['request_id']))
        closed=x.wait(lambda s:(s.get('pet_revive_service') or {}).get('service') is None)
        observe('bulk_closed',closed);require(writes(closed)==writes(result),'Service close must not write zone')
        boundary('closed',result,closed)
    finally:
        p.evaluate('()=>window.t1114Observer?.close()')
    posted=len(x.report['requests']);p.reload(wait_until='domcontentloaded')
    p.wait_for_function('()=>window.worldPreview?.live?.ready&&window.petReviveAllUI',timeout=20000)
    reload=x.state();observe('bulk_reload',reload)
    require(len(x.report['requests'])==posted and writes(reload)==writes(closed)
            and _equal(reload['pet_revive_all_operation'],result['pet_revive_all_operation']), 'Hard reload replay or receipt drift')
    x.report['bulk_hard_reload_zero_POST']=True;boundary('reloaded',closed,reload)
    before=x.state();observe('bulk_before_resync',before);boundary('before_resync',reload,before)
    offset=raw.stat().st_size
    x.write('/api/resync',dict(epoch=before['epoch']),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',before['epoch']))
    recovered=x.wait(lambda s:complete(s) and s['epoch']>before['epoch'],timeout=60)
    x.snapshot('bulk_recovered',recovered);boundary('recovered',before,recovered)
    observe('bulk_recovered_assets',recovered,recovered=True)
    x.report['bulk_recovery_raw']=entry_proof(packet_rows(raw,offset,raw.stat().st_size),recovered,revived=True)
    require(_equal(recovered['pet_revive_all_operation'],dict(result['pet_revive_all_operation'],prior_session=True))
            and recovered['pet_revive_all_operations']==[], 'Recovery receipt must be history only')
    budget(recovered)
    final=x.state();observe('bulk_before_close',final,recovered=True)
    require(all(_equal(final[k],recovered[k]) for k in ('epoch','entry_generation','retry','transport'))
            and writes(final)==writes(recovered), 'Final recovered entry changed')
    boundary('before_close',recovered,final)
    require([r['path'] for r in x.report['requests'][start_requests:]] ==
            ['/api/move']*moves+[OPEN,PAY,CLOSE,'/api/resync'], 'Exact finite successful path required')
    require(source_hashes(x.extra_sources)==x.source,'Frozen imported source changed')
    x.report.update(bulk_revive_observed=True,bulk_maximum_fee=MAX_FEE,bulk_actual_fee=spent,
                    raw_persistence_scope='six complete recovered records; only documented wire differences',
                    selected_sql_verified=False,normal_logout_owned_by_root=True);x.save()
    return final

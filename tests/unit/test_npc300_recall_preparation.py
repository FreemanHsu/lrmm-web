"""Finite offline checks. Archived732 prefix is historical, new replies synthetic."""
from copy import copy, deepcopy
import gzip
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
import npc300_recall_preparation as f
from pet_lifecycle import PetLifecycle


def historical():
    report = json.loads(gzip.open(ROOT / 'docs/evidence/t1052-actual01/report.json.gz', 'rt').read())
    s = deepcopy(next(x['state'] for x in report['steps'] if x['step'] == 'quick_item_fresh'))
    rows = [json.loads(x) for x in gzip.open(ROOT / 'docs/evidence/t1052-actual01/packets.ndjson.gz', 'rt')]
    return s, [x for x in rows if x['epoch'] == s['epoch'] and x['received_ms'] <= s['bridge_ms']]


def fixture(count=3):
    s, rows = historical()
    if count == 3: return s, rows
    pets = list(s['world']['pets'].values()); occupied = {p['slot'] for p in pets if p['storage'] == 1}
    packets = []; life = PetLifecycle(s['epoch'])
    for p in pets:
        raw = bytearray.fromhex(p['record_hex'])
        struct.pack_into('<14H', raw, 62, *p['stats'])
        if p['storage'] == 0 and p['slot'] >= count:
            slot = next(i for i in range(20) if i not in occupied); occupied.add(slot); raw[:2] = bytes((1, slot))
        packet = b'\x67' + raw; packets.append(packet); life.apply(packet, s['epoch'], len(packets))
    result = []; cursor = iter(packets)
    for row in rows:
        opcode = int(row['data'][:2], 16)
        if opcode in (0xbc, 0xbd): continue
        result.append(dict(row, data=next(cursor).hex()) if opcode == 0x67 else row)
    s['world']['pets'] = f._rows(life.snapshot()['records']); s['world']['pet_roster_revision'] = life.snapshot()['revision']
    s['latest'] = [m for m in s['latest'] if m['slot'] <= count]
    s['packet_counts'] = {'zone:send:100': 1, 'zone:send:105': 1}
    for row in result:
        key = 'zone:receive:' + str(int(row['data'][:2], 16)); s['packet_counts'][key] = s['packet_counts'].get(key, 0) + 1
    return s, result


def step(s, prefix, slot=0, *, timer=0, updates=(), rid='test-recall'):
    life = f.preparation_lifecycle(s, prefix); tracker = f.PetRecall(rid, slot, life)
    target = tracker.public()['pocket_slot']; source = s['world']['pets']['0:' + str(slot)]
    raw = bytearray.fromhex(source['record_hex']); raw[:2] = bytes((1, target))
    projected = copy(life)
    for packet in updates: projected.apply(packet, s['epoch'], projected.snapshot()['last_sequence']+1)
    p = f._rows(projected.snapshot()['records'])['0:' + str(slot)]
    struct.pack_into('<14H', raw, 62, *p['stats']); raw[100] = p['synergy']
    durations = [x-timer for x in source['equipment_durations']]
    for i, duration in enumerate(durations): struct.pack_into('<I', raw, 104+6*i, duration)
    # Actual-style serialization changes are received bytes, never production synthesis.
    raw[61] = (raw[61]+1) % 255
    packets = [*updates, bytes((0x53, slot)), struct.pack('<BBB3I', 0x8e, slot, target, *durations), b'\x67'+raw]
    after = deepcopy(s); after['bridge_ms'] += 1000
    rows = [dict(epoch=s['epoch'], received_ms=after['bridge_ms'], data=p.hex()) for p in packets]
    result = copy(life)
    for row in rows:
        result.apply(bytes.fromhex(row['data']), s['epoch'], result.snapshot()['last_sequence']+1)
        key = 'zone:receive:'+str(int(row['data'][:2], 16)); after['packet_counts'][key] = after['packet_counts'].get(key, 0)+1
    after['world']['pets'] = f._rows(result.snapshot()['records']); after['world']['pet_roster_revision'] = result.snapshot()['revision']
    after['world']['pet_operation'] = dict(tracker.public(), status='confirmed')
    after['latest'] = [m for m in after['latest'] if m['slot'] != slot+1]
    after['packet_counts']['zone:send:140'] = after['packet_counts'].get('zone:send:140', 0)+1
    body = dict(f.intent(s, slot), request_id=rid)
    return after, rows, life, body


class Locator:
    def __init__(self, page, selector): self.page, self.selector = page, selector
    def select_option(self, value, **kwargs): self.page.slot = int(value); self.page.selected = True
    def is_enabled(self): return self.page.selected
    def click(self, **kwargs):
        if self.selector == '#pet-recall-cancel':
            self.page.selected = False
            if self.page.cancel_write: self.page.owner.report['requests'].append(dict(path='/unexpected', body={}))
        elif self.selector == '#pet-recall-confirm': self.page.selected = False
        else: raise AssertionError('Unexpected UI action')


class Page:
    def __init__(self): self.selected = False; self.cancel_write = False
    def locator(self, selector): return Locator(self, selector)
    def evaluate(self, script): return f.intent(self.owner.s, self.slot) if self.selected else None


class Session(f.OwnedSession):
    """Test-owned already authenticated adapter; no network or browser exists."""
    def __init__(self, s, rows, raw):
        self.s, self.rows, self.raw = deepcopy(s), deepcopy(rows), raw
        self.page = Page(); self.page.owner = self; self.owned = True
        self.report = dict(requests=[dict(path='/api/characters/select', body=dict(slot=0, name='arlen1707'))], steps=[])
        self.calls = []; self.unconfirmed = False; self.reject = None
        self.raw.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    def save(self): pass
    def snapshot(self, label, state=None):
        result = deepcopy(self.s if state is None else state)
        self.report['steps'].append(dict(step=label, state=result)); return result
    def panel(self, name): assert name == 'pets'
    def recall_preparation_boundary(self, stage, before, after): self.calls.append(stage); return stage != self.reject
    def write(self, path, expected, action, *, fresh=False):
        assert path == f.PATH and fresh
        rid = 'test-' + str(len(self.report['requests'])); action()
        after, rows, life, body = step(self.s, self.rows, expected['active_slot'], rid=rid)
        self.report['requests'].append(dict(path=path, body=body))
        self.s = after; self.rows += rows
        with self.raw.open('a') as out:
            for row in rows: out.write(json.dumps(row)+'\n')
        if self.unconfirmed: self.s['world']['pet_operation']['status'] = 'unconfirmed'
    def wait(self, predicate, timeout): assert predicate(self.s); return deepcopy(self.s)


class RecallPreparation(unittest.TestCase):
    def run_flow(self, count, change=None):
        s, rows = fixture(count)
        with tempfile.TemporaryDirectory() as directory:
            owned = Session(s, rows, Path(directory)/'raw.ndjson')
            if change: change(owned)
            final = f.prepare_slot0_pocket_roster(owned.page, owned, owned.report, raw_path=owned.raw, entry_offset=0)
            return final, owned

    def test_archived_original_entry_full_eight_and_exact_lifecycle(self):
        s, rows = historical(); self.assertEqual(f.current(s), [0, 1, 2])
        self.assertEqual(f.entry_proof(rows, s)['pets67'], 8)
        self.assertEqual(f._rows(f.preparation_lifecycle(s, rows).snapshot()['records']), s['world']['pets'])
        self.assertEqual(f.interval(s, s, f.preparation_lifecycle(s, rows), [])['protected_differences'], [])

    def test_zero_one_three_active_normal_ui_sequence(self):
        for count in (0, 1, 3):
            with self.subTest(count=count):
                final, owned = self.run_flow(count)
                rec = owned.report['recall_preparation']
                self.assertEqual(len(final['world']['pets']), 8)
                self.assertTrue(all(p['storage'] == 1 for p in final['world']['pets'].values()))
                self.assertEqual(rec['attempts'], list(range(count)))
                self.assertEqual(len(rec['receipts']), count)
                self.assertEqual(owned.calls, ['fresh'] + ['confirm_before', 'confirmed']*count)
                self.assertFalse(rec['persistence_verified'])
                self.assertEqual([r['post_delta'] for r in rec.get('cancellations', [])], [0]*count)
                if count == 3: self.assertEqual([r['receipt']['pocket_slot'] for r in rec['receipts']], [0, 6, 7])

    def test_source_variant_and_equipment_open_counts_are_model_supported(self):
        s, rows = fixture(1)
        for variant in (0, 1):
            for slots in range(4):
                q = deepcopy(s); prefix = deepcopy(rows); model = PetLifecycle(s['epoch'])
                for r in prefix:
                    if r['data'].startswith('670000'):
                        raw = bytearray.fromhex(r['data']); raw[31] = variant; raw[102] = slots; r['data'] = raw.hex()
                for i, r in enumerate(f.preparation_frames(prefix, s['epoch'], s['world']['player']['entity_id']), 1):
                    model.apply(bytes.fromhex(r['data']), s['epoch'], i)
                q['world']['pets'] = f._rows(model.snapshot()['records'])
                after, packets, life, body = step(q, prefix)
                proof = f.interval(q, after, life, packets, body=body)
                self.assertEqual(proof['source']['equipment_slots'], slots)
                self.assertEqual(proof['source']['variant'], variant)

    def test_missing_each_control_wrong_order_duplicate_stale_source_stop(self):
        s, prefix = historical(); after, rows, life, body = step(s, prefix)
        for bad in (rows[1:], rows[:1]+rows[2:], rows[:-1], rows[::-1], rows+rows):
            with self.subTest(count=len(bad)), self.assertRaises((AssertionError, ValueError)):
                f.interval(s, after, copy(life), bad, body=body)
        for change in (lambda b:b['expected_source'].update(generation=999), lambda b:b.update(pocket_slot=5)):
            bad = deepcopy(body); change(bad)
            with self.assertRaises(AssertionError): f.interval(s, after, copy(life), rows, body=bad)

    def test_wrong_epoch_generation_receipt_and_extra_send_stop(self):
        s, prefix = historical(); after, rows, life, body = step(s, prefix)
        for change in (lambda q:q.update(epoch=q['epoch']+1), lambda q:q.update(entry_generation=999),
                       lambda q:q['world']['pet_operation'].update(pocket_slot=9),
                       lambda q:q['world']['pet_operation'].update(status='unconfirmed'),
                       lambda q:q['packet_counts'].update({'zone:send:114': 1})):
            q = deepcopy(after); change(q)
            with self.assertRaises(AssertionError): f.interval(s, q, copy(life), rows, body=body)

    def test_full_pockets_and_unknown_profile_stop(self):
        s, rows = historical(); life = f.preparation_lifecycle(s, rows)
        from test_pet_recall import packet
        for slot in range(20):
            if '1:'+str(slot) not in life.snapshot()['records']:
                life.apply(packet(1, slot), s['epoch'], life.snapshot()['last_sequence']+1)
        with self.assertRaises(ValueError): f.PetRecall('full', 0, life)
        for value in (2, True):
            q = deepcopy(s); q['world']['pets']['0:0']['variant'] = value
            with self.assertRaises(AssertionError): f.intent(q, 0)

    def test_all_non_source_and_full_economic_assets_protected(self):
        s, prefix = historical(); after, rows, life, body = step(s, prefix)
        for change in (lambda w:w['pets']['1:1'].update(generation=999),
                       lambda w:w['pets']['0:1']['stats'].__setitem__(0, 1),
                       lambda w:w['player'].update(gold=1), lambda w:w['player'].update(experience='1'),
                       lambda w:w.update(skill_points=1), lambda w:w['skills'][0].update(level=1),
                       lambda w:w['quests'].update({'165': 1}), lambda w:w['inventory']['pocket']['0'].update(count=2)):
            q = deepcopy(after); change(q['world'])
            with self.assertRaises(AssertionError): f.interval(s, q, copy(life), rows, body=body)

    def test_narrow_source_equipment_timer_actual8e67_new_baseline(self):
        s, prefix = historical(); after, rows, life, body = step(s, prefix, timer=1)
        evidence = f.interval(s, after, life, rows, body=body)
        self.assertEqual(len(evidence['pet_equipment_timers']), 3)
        self.assertEqual(len(evidence['non_source_pets']), 7)
        next_life = f.preparation_lifecycle(after, prefix+rows)
        f.interval(after, after, next_life, [])
        q = deepcopy(after); q['world']['pets']['1:0']['equipment_durations'][0] -= 1
        with self.assertRaises(AssertionError): f.interval(after, q, copy(next_life), [])
        for timer in (8, -1):
            q, packets, model, request = step(s, prefix, timer=timer)
            with self.assertRaises(AssertionError): f.interval(s, q, model, packets, body=request)

    def test_nine_inventory_timers_only_positive_bounded_at_original_addresses(self):
        s, prefix = historical()
        for (group, slot), item in f.TIMERS.items():
            q = deepcopy(s); q['bridge_ms'] += 1000; q['world']['inventory'][group][slot]['duration'] -= 1
            self.assertEqual(len(f.interval(s, q, f.preparation_lifecycle(s, prefix), [])['timers']), 1)
        for change in (lambda w:w['inventory']['pocket']['0'].update(duration=0),
                       lambda w:w['inventory']['pocket']['0'].update(duration=w['inventory']['pocket']['0']['duration']-20)):
            q = deepcopy(s); change(q['world'])
            with self.assertRaises(AssertionError): f.interval(s, q, f.preparation_lifecycle(s, prefix), [])

    def test_actual_pet_bc_bd_required_and_damage_never_normalized(self):
        s, prefix = historical(); p = s['world']['pets']['0:0']
        plus = struct.pack('<BBBH', 0xbd, 0, 10, p['hp']+1)
        after, rows, life, body = step(s, prefix, updates=[plus])
        out = f.interval(s, after, life, rows, body=body)
        self.assertEqual(out['vitals'][0]['actor'], '0:0'); self.assertFalse(out['persistence_verified'])
        minus = struct.pack('<BBBH', 0xbd, 0, 10, p['hp']-1)
        after, rows, life, body = step(s, prefix, updates=[minus])
        with self.assertRaisesRegex(AssertionError, 'vitality decreased'): f.interval(s, after, life, rows, body=body)
        q = deepcopy(s); q['world']['pets']['0:0']['stats'][10] += 1; q['world']['pets']['0:0']['hp'] += 1
        with self.assertRaises(AssertionError): f.interval(s, q, f.preparation_lifecycle(s, prefix), [])

    def test_raw_damage_unknown_growth_and_lifecycle_changes_stop(self):
        s, prefix = historical()
        for packet in ('7c', '6e', 'b6', '8f0000', '6700', '850000', 'be00000000', '420001'):
            rows = [dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data=packet)]
            with self.assertRaises((AssertionError, ValueError)): f.interval(s, s, f.preparation_lifecycle(s, prefix), rows)

    def test_callback_required_and_rejected_before_any_write(self):
        for change in (lambda x:setattr(x, 'recall_preparation_boundary', None), lambda x:setattr(x, 'reject', 'fresh'),
                       lambda x:setattr(x, 'reject', 'confirm_before')):
            s, rows = historical()
            with tempfile.TemporaryDirectory() as d:
                x = Session(s, rows, Path(d)/'raw'); change(x)
                with self.assertRaises(AssertionError): f.prepare_slot0_pocket_roster(x.page, x, x.report, raw_path=x.raw, entry_offset=0)
                self.assertEqual(len(x.report['requests']), 1)

    def test_unconfirmed_never_second_source_or_retry(self):
        s, rows = historical()
        with tempfile.TemporaryDirectory() as d:
            x = Session(s, rows, Path(d)/'raw'); x.unconfirmed = True
            for attempt in range(2):
                with self.assertRaises(AssertionError): f.prepare_slot0_pocket_roster(x.page, x, x.report, raw_path=x.raw, entry_offset=0)
            self.assertEqual(len(x.report['requests']), 2)
            self.assertEqual(x.report['recall_preparation']['attempts'], [0])
            self.assertEqual(x.report['recall_preparation']['status'], 'failed')

    def test_cancel_zero_post_is_a_checked_gate(self):
        with self.assertRaisesRegex(AssertionError, 'zero POST'):
            self.run_flow(3, lambda x:setattr(x.page, 'cancel_write', True))

    def test_finite_seconds_other_map_dead_owner_or_unresolved_operation_stop(self):
        s, prefix = historical()
        for change in (lambda q:q.update(bridge_ms=q['bridge_ms']+181000),
                       lambda q:q['world'].update(map='057'), lambda q:q['world']['player'].update(hp=0),
                       lambda q:q['world'].update(inventory_operation={'status':'unconfirmed'})):
            q = deepcopy(s); change(q)
            with self.assertRaises(AssertionError): f.current(q, s)

    def test_entry_missing_duplicate_bad_raw_and_wrong_owner_rejected(self):
        s, rows = historical()
        for opcode in (0x66, 0x67, 0x68, 0x43, 0x4a, 0x46):
            bad = [r for r in rows if int(r['data'][:2],16) != opcode]
            with self.assertRaises(AssertionError): f.entry_proof(bad, s)
        extra = next(r for r in rows if r['data'].startswith('67'))
        with self.assertRaises(AssertionError): f.entry_proof(rows+[extra], s)
        q = deepcopy(s); q['world']['player']['gold'] -= 1
        with self.assertRaises(AssertionError): f.entry_proof(rows, q)

    def test_owner_actual_bc_bd_exact_nondecreasing_and_no_unproved_gain(self):
        s, prefix = historical(); s['world']['player']['stats'][10] -= 2; s['world']['player']['hp'] -= 2
        for opcode in (0xbc, 0xbd):
            q = deepcopy(s); p = q['world']['player']; p['stats'][10] += 1; p['hp'] += 1
            raw = (struct.pack('<BB14HHB', opcode, 3, *p['stats'], p['free_points'], p['budget'])
                   if opcode == 0xbc else struct.pack('<BBBH', opcode, 3, 10, p['hp']))
            rows = [dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data=raw.hex())]
            key = 'zone:receive:'+str(opcode); q['packet_counts'][key] = s['packet_counts'].get(key, 0)+1
            out = f.interval(s, q, f.preparation_lifecycle(s, prefix), rows)
            self.assertEqual(out['vitals'][-1]['actor'], 'owner')
            with self.assertRaises(AssertionError): f.interval(s, q, f.preparation_lifecycle(s, prefix), [])
        q = deepcopy(s); q['world']['player']['stats'][10] -= 1; q['world']['player']['hp'] -= 1
        raw = struct.pack('<BBBH', 0xbd, 3, 10, q['world']['player']['hp'])
        rows = [dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data=raw.hex())]
        q['packet_counts']['zone:receive:189'] += 1
        with self.assertRaisesRegex(AssertionError, 'damage/death'):
            f.interval(s, q, f.preparation_lifecycle(s, prefix), rows)

    def test_non_source_bc_bd_must_be_actual_vitals_only(self):
        s, prefix = historical()
        # Slot1 is already full HP; bounded MP increase is available in this prefix.
        p = s['world']['pets']['0:1']; self.assertLess(p['stats'][11], p['stats'][13])
        update = struct.pack('<BBBH', 0xbd, 1, 11, p['stats'][11]+1)
        after, rows, life, body = step(s, prefix, updates=[update])
        out = f.interval(s, after, life, rows, body=body)
        self.assertEqual(len(out['non_source_pets']), 7)
        self.assertEqual(out['vitals'][0]['actor'], '0:1')
        update = struct.pack('<BBBH', 0xbd, 1, 0, p['stats'][0]+1)
        after, rows, life, body = step(s, prefix, updates=[update])
        with self.assertRaisesRegex(AssertionError, 'Non-source pet stat'):
            f.interval(s, after, life, rows, body=body)

    def test_inventory_timer_cumulative_bound_and_pocket_profile_not_generalized(self):
        initial, prefix = historical(); prior = deepcopy(initial); after = deepcopy(initial)
        prior['world']['inventory']['pocket']['0']['duration'] -= 5
        after['world']['inventory']['pocket']['0']['duration'] -= 10
        with self.assertRaisesRegex(AssertionError, 'Cumulative'):
            f.interval(prior, after, f.preparation_lifecycle(prior, prefix), [], baseline=initial)
        # A historical pocket543 has the same three3709; it is still immutable.
        q = deepcopy(initial); p = q['world']['pets']['1:1']; p['equipment_durations'][0] -= 1
        with self.assertRaises(AssertionError): f.interval(initial, q, f.preparation_lifecycle(initial, prefix), [])

    def test_dead_variant1_source_supported_without_new_death(self):
        s, rows = fixture(1); model = PetLifecycle(s['epoch'])
        for row in rows:
            if row['data'].startswith('670000'):
                b = bytearray.fromhex(row['data']); b[31] = 1; struct.pack_into('<H', b, 83, 0); row['data'] = b.hex()
        for i, row in enumerate(f.preparation_frames(rows, s['epoch'], s['world']['player']['entity_id']), 1):
            model.apply(bytes.fromhex(row['data']), s['epoch'], i)
        s['world']['pets'] = f._rows(model.snapshot()['records'])
        after, packets, life, body = step(s, rows)
        self.assertEqual(f.interval(s, after, life, packets, body=body)['destination']['hp'], 0)

    def test_t1071_exact_source_bc_mp_clamp_three_profiles(self):
        for slot in (0, 1, 2):
            s, prefix = historical(); p = s['world']['pets']['0:'+str(slot)]
            stats = deepcopy(p['stats']); stats[13] = stats[4]+10
            stats[11] = min(stats[11], stats[13])
            self.assertLess(stats[11], p['stats'][11])
            update = struct.pack('<BB14HB', 0xbc, slot, *stats, p['synergy'])
            after, rows, life, body = step(s, prefix, slot, updates=[update])
            out = f.interval(s, after, life, rows, body=body)
            self.assertEqual(len(out['source_mp_clamps']), 1)
            self.assertEqual(out['vitals'][0]['classification'], 'actual_recall_source_max_mp_clamp_not_persistence')
            self.assertFalse(out['source_mp_clamps'][0]['persistence_verified'])
            self.assertEqual(out['destination']['stats'][11:14:2], [stats[11],stats[13]])

    def test_t1071_wrong_max_arbitrary_mp_and_hp_loss_rejected(self):
        s, prefix = historical(); p = s['world']['pets']['0:0']
        for mp, maximum, hp, stat4 in ((212,212,p['hp'],201), (210,211,p['hp'],201),
                                      (211,211,p['hp']-1,201), (211,211,p['hp'],65526)):
            stats = deepcopy(p['stats']); stats[11] = mp; stats[13] = maximum
            stats[10] = hp; stats[4] = stat4
            update = struct.pack('<BB14HB',0xbc,0,*stats,p['synergy'])
            after, rows, life, body = step(s,prefix,updates=[update])
            with self.assertRaisesRegex(AssertionError, 'vitality decreased'):
                f.interval(s,after,life,rows,body=body)

    def test_t1071_non_source_bd_and_cross_entry_do_not_gain_exception(self):
        s, prefix = historical(); p = s['world']['pets']['0:1']
        stats = deepcopy(p['stats']); stats[13]=stats[4]+10; stats[11]=min(stats[11],stats[13])
        update=struct.pack('<BB14HB',0xbc,1,*stats,p['synergy'])
        after,rows,life,body=step(s,prefix,updates=[update])
        with self.assertRaisesRegex(AssertionError, 'outside exact'):
            f.interval(s,after,life,rows,body=body)
        p=s['world']['pets']['0:0']; maximum=p['stats'][4]+10
        updates=[struct.pack('<BBBH',0xbd,0,13,maximum),struct.pack('<BBBH',0xbd,0,11,maximum)]
        after,rows,life,body=step(s,prefix,updates=updates)
        with self.assertRaises(AssertionError):f.interval(s,after,life,rows,body=body)
        stats=deepcopy(p['stats']);stats[11]=stats[13]=maximum
        update=struct.pack('<BB14HB',0xbc,0,*stats,p['synergy'])
        after,rows,life,body=step(s,prefix,updates=[update]);after['epoch']+=1
        with self.assertRaises(AssertionError):f.interval(s,after,life,rows,body=body)

    def test_t1071_unknown_resource_and_full_equipment_profile_rejected(self):
        for resource, items in ((544,[3709]*3),(543,[3709,3709,0]),(2035,[3709]*3)):
            s, prefix = fixture(1); model=PetLifecycle(s['epoch'])
            for row in prefix:
                if row['data'].startswith('670000'):
                    raw=bytearray.fromhex(row['data']);struct.pack_into('<H',raw,3,resource)
                    for i,item in enumerate(items):struct.pack_into('<H',raw,103+i*6,item)
                    row['data']=raw.hex()
            for i,row in enumerate(f.preparation_frames(prefix,s['epoch'],s['world']['player']['entity_id']),1):
                model.apply(bytes.fromhex(row['data']),s['epoch'],i)
            s['world']['pets']=f._rows(model.snapshot()['records']);p=s['world']['pets']['0:0']
            stats=deepcopy(p['stats']);stats[11]=stats[13]=stats[4]+10
            update=struct.pack('<BB14HB',0xbc,0,*stats,p['synergy'])
            after,rows,life,body=step(s,prefix,updates=[update])
            with self.assertRaisesRegex(AssertionError, 'outside exact'):
                f.interval(s,after,life,rows,body=body)

    def test_original_source_files_and_raw_capture_are_not_modified(self):
        import ast
        tree = ast.parse(Path(f.__file__).read_text())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
        forbidden = {'resync', 'close', 'select_owned_character', 'run', 'Popen', 'navigate', 'goto'}
        self.assertFalse(any(isinstance(n.func, ast.Attribute) and n.func.attr in forbidden for n in calls))
        self.assertEqual([n.func.id for n in calls if isinstance(n.func, ast.Name) and n.func.id == 'PetRecall'], ['PetRecall'])


if __name__ == '__main__': unittest.main()

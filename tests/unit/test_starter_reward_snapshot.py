"""Pure synthetic snapshots/67 vectors; archived manifest is configuration only."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest

from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from starter_reward_manifest import derive_expected_manifest
from starter_reward_snapshot import (canonical_baseline, compare_postcondition,
                                     compare_quests, normalize_snapshot)


def manifest():
    # T228 observed configuration, not actual generated item or pet samples.
    items = [dict(idx=r, type=t, maxCnt=m, duration=d, duration_type=dt)
             for r, t, m, d, dt in ((5904, 1, 0, 0, 0), (5905, 1, 0, 0, 0),
                 (5906, 1, 0, 0, 0), (5907, 1, 0, 0, 0), (5908, 1, 0, 0, 0),
                 (5909, 1, 0, 0, 0), (5910, 1, 0, 0, 0), (8115, 4, 999, 0, 0),
                 (8326, 1, 0, 180, 1), (8423, 0, 0, 0, 0), (8593, 2, 999, 0, 0))]
    monsters = [dict(type=r, start_base_level=level, restrict_type=2, sp=62,
                     sexratio=50, duration=0, duration_type=0)
                for r, level in ((208, 16), (278, 35), (327, 38), (341, 38))]
    return derive_expected_manifest(items, monsters)


def snapshot(epoch=10, generation=20):
    return dict(epoch=epoch, entry_generation=generation,
        identity=dict(slot=1, name='1707120701', type=0),
        world=dict(map='130', player=dict(name='1707120701', type=0,
                   cell=[134, 157], gold=0, nickname=0),
                   inventory={'pocket': {}, 'equipment': {}}, pets={}, skills=[],
                   skill_points=0, quests={}, pets_snapshot_complete=True,
                   skills_snapshot_complete=True, quests_snapshot_complete=True),
        barriers={name: dict(epoch=epoch, entry_generation=generation,
                             current=True, complete=True)
                  for name in ('entry66', 'inventory68', 'pets', 'skills', 'quests43', 'gold', 'owner')},
        owner=dict(active=[], pocket=[], retired_count=0))


def item(slot, resource, count=1, duration=0):
    return dict(slot=slot, item=resource, count=count, duration=duration,
                option=0, option_level=0, synergy=0, synergy_level=0)


def pet_packet(slot, resource, marker=0, storage=1, variant=1, level=None):
    # Each test creates bytes explicitly; none are advertised as real rewards.
    raw = bytearray(120)
    raw[0:2] = bytes((storage, slot))
    struct.pack_into('<H', raw, 2, resource)
    raw[4:7] = b'pet'
    raw[29:33] = bytes((marker % 2, variant, marker, marker + 1))
    struct.pack_into('<H', raw, 35, level if level is not None else {208: 16, 278: 35, 327: 38, 341: 38}.get(resource, 7))
    struct.pack_into('<14H', raw, 62, *(100 + marker + i for i in range(14)))
    raw[101] = 3
    return b'\x67' + raw


def install_pets(value, packets):
    lifecycle = PetLifecycle(value['epoch'])
    for sequence, packet in enumerate(packets, 1):
        lifecycle.apply(packet, value['epoch'], sequence)
    value['world']['pets'] = _rows(lifecycle.snapshot()['records'])
    value['owner']['active'] = [k for k in value['world']['pets'] if k.startswith('0:')]
    value['owner']['pocket'] = [k for k in value['world']['pets'] if k.startswith('1:')]
    return lifecycle


def destination(epoch=11, generation=21, marker=0):
    value = snapshot(epoch, generation)
    value['world']['map'] = '057'
    value['world']['player'].update(cell=[90, 110], nickname=1)
    # Nonstackable repeats occupy distinct slots. No test requires item slots.
    for slot, call in enumerate(manifest()['item_calls']):
        value['world']['inventory']['pocket'][str(slot)] = item(
            slot, call['resource'], call['expected_quantity'],
            0x12345678 if call['resource'] == 8326 else 0)
    install_pets(value, [pet_packet(i, resource, i + marker)
                        for i, resource in enumerate((208, 208, 208, 341, 327, 278))])
    return value


class StarterRewardSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.baseline = canonical_baseline(snapshot())
        self.manifest = manifest()

    def compare(self, value=None, stage='destination_entry', expected=None):
        return compare_postcondition(self.baseline, destination() if value is None else value,
                                     self.manifest if expected is None else expected, stage)

    def test_complete_targets_are_not_ack_revive_or_persistence(self):
        result = self.compare()
        self.assertEqual(result['state'], 'visible_targets_match')
        self.assertEqual(result['differences'], [])
        self.assertEqual(result['revive'], 'unknown')
        self.assertEqual(result['persistence'], 'unverified')
        self.assertEqual(result['manifest_state'], 'configuration_derived')
        self.assertEqual(result['configuration_provenance'], 'external_loader_responsibility')
        self.assertNotIn('saved', result)
        self.assertNotIn('ack', result)

    def test_archive_manifest_is_accepted_as_configuration_not_source_authentication(self):
        path = Path(__file__).resolve().parents[2] / 'docs/evidence/t229-starter-derived-manifest-01.json'
        observed = json.loads(path.read_text())['manifest']
        self.assertEqual(self.manifest, observed)
        result = self.compare(expected=observed)
        self.assertEqual(result['state'], 'visible_targets_match')
        self.assertEqual(result['configuration_provenance'], 'external_loader_responsibility')

    def test_every_barrier_is_needed_even_for_empty_dictionaries(self):
        for barrier in snapshot()['barriers']:
            for field, bad in (('current', False), ('complete', False), ('epoch', 9), ('entry_generation', 19)):
                with self.subTest(barrier=barrier, field=field):
                    source = snapshot()
                    source['barriers'][barrier][field] = bad
                    normalized = normalize_snapshot(source)
                    self.assertFalse(normalized['complete'])
                    self.assertIn(f'barrier.{barrier}', normalized['missing'])
                    with self.assertRaises(ValueError):
                        canonical_baseline(source)
                    after = destination()
                    after['barriers'][barrier][field] = bad
                    after['world']['inventory']['pocket'].clear()
                    result = self.compare(after)
                    self.assertEqual(result['state'], 'incomplete')
                    self.assertEqual(result['differences'], [])

    def test_world_flags_and_skill_points_cannot_be_inferred(self):
        for field in ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete', 'skill_points'):
            with self.subTest(field=field):
                after = destination()
                after['world'][field] = None if field == 'skill_points' else False
                result = self.compare(after)
                self.assertEqual(result['state'], 'incomplete')
                self.assertIn(field, result['missing'])

    def test_old_epoch_incomplete_and_generation_restart_allowed(self):
        for epoch in (9, 10):
            result = self.compare(destination(epoch=epoch, generation=30))
            self.assertEqual(result['state'], 'incomplete')
            self.assertIn('new_entry_required', result['missing'])
        result = self.compare(destination(epoch=50, generation=1), stage='reentry')
        self.assertEqual(result['state'], 'visible_targets_match')
        self.assertEqual(result['persistence'], 'unverified')

    def test_baseline_requires_dedicated_identity_and_empty_assets(self):
        edits = [lambda s: s['identity'].update(slot=0),
                 lambda s: (s['identity'].update(name='other'), s['world']['player'].update(name='other')),
                 lambda s: (s['identity'].update(type=1), s['world']['player'].update(type=1)),
                 lambda s: s['world'].update(map='057'),
                 lambda s: s['world']['player'].update(gold=1),
                 lambda s: s['world']['player'].update(nickname=1),
                 lambda s: s['world'].update(skill_points=1),
                 lambda s: s['world']['quests'].update({'161': 1}),
                 lambda s: s['world']['skills'].append(dict(skill=1, level=0, allocated_sp=0)),
                 lambda s: s['world']['inventory']['pocket'].update({'0': item(0, 1)}),
                 lambda s: s['world']['inventory']['equipment'].update({'0': item(0, 1)}),
                 lambda s: install_pets(s, [pet_packet(0, 208)])]
        for index, edit in enumerate(edits):
            with self.subTest(index=index):
                source = snapshot()
                edit(source)
                with self.assertRaises(ValueError):
                    canonical_baseline(source)

    def test_first_profile_has_no_authentication_or_sql_serial(self):
        for field in ('uid', 'serial', 'password', 'token'):
            value = snapshot()
            value['identity'][field] = 'forbidden'
            with self.assertRaises(ValueError):
                canonical_baseline(value)
        self.assertEqual(set(self.baseline['snapshot']['identity']), {'slot', 'name', 'type'})

    def test_partial_reward_counts_report_each_missing_asset_not_success(self):
        after = destination()
        after['world']['inventory']['pocket'].pop('1')  # 8593
        after['world']['inventory']['pocket']['2']['count'] = 9
        install_pets(after, [pet_packet(i, 208, i) for i in range(2)])
        result = self.compare(after)
        self.assertEqual(result['state'], 'mismatch')
        paths = {d['path']: d for d in result['differences']}
        self.assertEqual(paths['inventory.pocket.resource.8593']['reason'], 'requested_quantity_not_observed')
        self.assertEqual(paths['inventory.pocket.resource.8115']['actual'], 9)
        for resource in (208, 278, 327, 341):
            self.assertIn(f'pets.pocket.resource.{resource}', paths)

    def test_title_and_map_alone_are_never_success(self):
        after = snapshot(11, 21)
        after['world']['map'] = '057'
        after['world']['player']['nickname'] = 1
        result = self.compare(after)
        self.assertEqual(result['state'], 'mismatch')
        self.assertGreaterEqual(len(result['differences']), 14)

    def test_extra_assets_gold_skills_quests_and_active_pet_are_individual_differences(self):
        after = destination()
        after['world']['inventory']['pocket']['79'] = item(79, 8423)
        after['world']['inventory']['pocket']['78'] = item(78, 12345, 2)
        after['world']['inventory']['equipment']['14'] = item(14, 3)
        after['world']['player']['gold'] = 9
        after['world']['skills'] = [dict(skill=1, level=1, allocated_sp=1)]
        after['world']['skill_points'] = 1
        after['world']['quests'] = {'99': 255, '161': 2}
        packets = [pet_packet(i, r, i) for i, r in enumerate((208, 208, 208, 341, 327, 278))]
        install_pets(after, packets + [pet_packet(0, 208, 8, storage=0)])
        result = self.compare(after)
        paths = {d['path'] for d in result['differences']}
        self.assertTrue({'inventory.pocket.resource.8423', 'inventory.pocket.resource.12345',
                         'inventory.equipment.14', 'player.gold', 'skills', 'skill_points',
                         'quests.99', 'quests.161', 'pets.0:0.storage'} <= paths)

    def test_item_slot_layout_is_not_predicted_and_duration_is_raw(self):
        after = destination()
        pocket = after['world']['inventory']['pocket']
        pocket['79'] = pocket.pop('0')
        pocket['79']['slot'] = 79
        # Two accessory calls can be represented by a total in one observed row.
        pocket['7']['count'] += pocket.pop('8')['count']
        result = self.compare(after)
        self.assertEqual(result['state'], 'visible_targets_match')
        observed = result['snapshot']['world']['inventory']['pocket']['79']
        self.assertEqual(observed['duration'], 0x12345678)
        self.assertEqual(observed['slot'], 79)
        self.assertNotIn('duration_seconds', observed)

    def test_six_pet_records_retain_different_random_values(self):
        result = self.compare()
        pets = result['snapshot']['world']['pets']
        self.assertEqual(len({pets[f'1:{i}']['raw_hash'] for i in range(3)}), 3)
        for row in pets.values():
            raw = bytes.fromhex(row['origin']['record_hex'])
            self.assertEqual(len(raw), 120)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row['origin']['raw_hash'])
            self.assertEqual(row['record_hex'], row['origin']['record_hex'])
        self.assertEqual(result['state'], 'visible_targets_match')

    def test_reentry_hash_changes_do_not_create_new_pets_or_imply_persistence(self):
        first = self.compare()
        later = self.compare(destination(epoch=12, generation=1, marker=20), stage='reentry')
        self.assertNotEqual(first['snapshot']['world']['pets']['1:0']['raw_hash'],
                            later['snapshot']['world']['pets']['1:0']['raw_hash'])
        self.assertEqual(first['snapshot']['pet_totals'], later['snapshot']['pet_totals'])
        self.assertEqual(later['state'], 'visible_targets_match')
        self.assertEqual(later['persistence'], 'unverified')

    def test_level_and_historical_bounds_are_diagnostics_not_hard_rules(self):
        after = destination()
        after['world']['player']['cell'] = [1, 254]
        install_pets(after, [pet_packet(i, r, i, level=99) for i, r in enumerate((208, 208, 208, 341, 327, 278))])
        result = self.compare(after)
        self.assertEqual(result['state'], 'visible_targets_match')
        self.assertFalse(result['diagnostics'][0]['within_historical_bounds'])
        levels = [d for d in result['diagnostics'] if d['path'].endswith('.level')]
        self.assertEqual(len(levels), 6)
        self.assertTrue(all(d['actual'] == 99 and not d['equals_current_parameter'] for d in levels))

    def test_variant_and_resource_order_are_observable_differences(self):
        after = destination()
        install_pets(after, [pet_packet(i, r, i, variant=0 if i == 0 else 1)
                            for i, r in enumerate((341, 208, 208, 208, 327, 278))])
        result = self.compare(after)
        paths = {d['path'] for d in result['differences']}
        self.assertIn('pets.1:0.variant', paths)
        self.assertIn('pets.pocket_order', paths)
        self.assertNotIn('pets.pocket.resource.208', paths)

    def test_full_raw_pet_origin_hash_projection_and_address_are_checked(self):
        edits = [lambda r: r['origin'].update(raw_hash='0' * 64),
                 lambda r: r['origin'].update(record_hex='00' * 119),
                 lambda r: r.update(raw_hash='0' * 64),
                 lambda r: r.update(level=r['level'] + 1),
                 lambda r: r.update(slot=19),
                 lambda r: r.update(storage=True),
                 lambda r: r.update(stats_current=1),
                 lambda r: r.update(generation=0),
                 lambda r: r.update(projection_revision=1),
                 lambda r: r.update(hp=999),
                 lambda r: r.update(untrusted=True)]
        for index, edit in enumerate(edits):
            with self.subTest(index=index):
                after = destination()
                edit(after['world']['pets']['1:0'])
                before = copy.deepcopy(after)
                with self.assertRaises(ValueError):
                    normalize_snapshot(after)
                self.assertEqual(after, before)

    def test_owner_proofs_must_match_and_retired_records_are_incomplete(self):
        after = destination()
        after['owner']['pocket'].pop()
        with self.assertRaises(ValueError):
            normalize_snapshot(after)
        after = destination()
        after['owner']['retired_count'] = 1
        result = self.compare(after)
        self.assertEqual(result['state'], 'incomplete')
        self.assertIn('owner_retired_records', result['missing'])

    def test_real_public_derived_projection_is_preserved_without_new_origin(self):
        after = destination()
        lifecycle = install_pets(after, [pet_packet(0, 208, storage=0, variant=0)])
        lifecycle.observe_state(0, 1, after['epoch'], 2)
        after['world']['pets'] = _rows(lifecycle.snapshot()['records'])
        normalized = normalize_snapshot(after)
        row = normalized['world']['pets']['0:0']
        self.assertEqual(row['variant'], 1)
        self.assertEqual(row['status'], 1)
        self.assertEqual(row['hp'], 0)
        self.assertEqual(bytes.fromhex(row['origin']['record_hex'])[30], 0)
        self.assertEqual(row['provenance'], 'state')

    def test_future_quest_rules_preserve_unknown_and_absent_entries(self):
        before = {'161': 1, '162': 2, '163': 17, '999': 255}
        target = {'161': 2, '162': 2, '163': 17, '999': 255}
        self.assertEqual(compare_quests(before, target), [])
        self.assertEqual(compare_quests({}, {}), [])
        self.assertEqual(len(compare_quests({}, {'161': 2})), 1)
        self.assertEqual(len(compare_quests(before, {'161': 2, '162': 2, '163': 17})), 1)
        self.assertEqual(before['161'], 1)
        for key in ('161', '162', '163'):
            self.assertEqual(compare_quests({key: 1}, {key: 2}), [])

    def test_wrong_map_title_or_selected_identity_are_differences(self):
        after = destination()
        after['world']['map'] = '130'
        after['world']['player']['nickname'] = 0
        after['identity']['slot'] = 0
        result = self.compare(after)
        self.assertTrue({'map', 'player.nickname', 'identity'} <= {d['path'] for d in result['differences']})
        after['world']['player']['name'] = 'notselected'
        with self.assertRaises(ValueError):
            self.compare(after)

    def test_canonical_digest_is_order_stable_and_all_returns_are_detached(self):
        source = snapshot()
        source_copy = copy.deepcopy(source)
        baseline = canonical_baseline(source)
        reordered = {k: source[k] for k in reversed(list(source))}
        self.assertEqual(baseline, canonical_baseline(reordered))
        baseline['snapshot']['world']['player']['cell'][0] = 9
        self.assertEqual(source, source_copy)
        after = destination()
        after_copy = copy.deepcopy(after)
        manifest_copy = copy.deepcopy(self.manifest)
        result = self.compare(after)
        result['snapshot']['world']['pets']['1:0']['stats'][0] = 9
        result['checks'][0]['actual']['slot'] = 9
        self.assertEqual(after, after_copy)
        self.assertEqual(self.manifest, manifest_copy)
        normalized = normalize_snapshot(after)
        digest = normalized.pop('digest')
        self.assertEqual(digest, hashlib.sha256(json.dumps(normalized, sort_keys=True,
            separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest())

    def test_baseline_and_manifest_tampering_fail_even_with_new_hash(self):
        baseline = copy.deepcopy(self.baseline)
        baseline['snapshot']['world']['quests']['161'] = 1
        with self.assertRaises(ValueError):
            compare_postcondition(baseline, destination(), self.manifest, 'reentry')
        for mutate in (lambda m: m['item_totals'][0].update(expected_quantity=500),
                       lambda m: m['item_calls'][0].update(expected_quantity=True),
                       lambda m: m.update(state='verified'),
                       lambda m: m.update(unexpected='extra'),
                       lambda m: m['pet_calls'][1]['configuration'].update(sp=2)):
            expected = copy.deepcopy(self.manifest)
            mutate(expected)
            expected.pop('digest')
            expected['digest'] = hashlib.sha256(json.dumps(expected, sort_keys=True,
                separators=(',', ':'), ensure_ascii=True).encode('ascii')).hexdigest()
            with self.assertRaises(ValueError):
                self.compare(expected=expected)

    def test_unsupported_configuration_never_reports_match(self):
        items = {c['resource']: c['configuration'] for c in self.manifest['item_calls']}
        items[8423] = self.manifest['negative_item_call']['configuration']
        items[8593] = dict(items[8593], maxCnt=1)
        monsters = {c['resource']: c['configuration'] for c in self.manifest['pet_calls']}
        expected = derive_expected_manifest(list(items.values()), list(monsters.values()))
        result = self.compare(expected=expected)
        self.assertEqual(result['state'], 'incomplete')
        self.assertEqual(result['differences'], [])
        self.assertIn('manifest_configuration_unsupported', result['missing'])

    def test_exact_types_extra_fields_and_bounds(self):
        edits = [lambda s: s.update(ready=True), lambda s: s.update(epoch=True),
                 lambda s: s.update(epoch=0), lambda s: s.update(entry_generation=1.0),
                 lambda s: s['world'].update(map='0057'),
                 lambda s: s['world']['player'].update(gold=-1),
                 lambda s: s['world']['player'].update(nickname=65536),
                 lambda s: s['world']['player'].update(cell=[0, 256]),
                 lambda s: s['world']['player'].update(cell=(0, 0)),
                 lambda s: s['world']['quests'].update({'0161': 1}),
                 lambda s: s['world']['quests'].update({'161': True}),
                 lambda s: s['barriers']['quests43'].update(complete=1),
                 lambda s: s['world']['inventory']['pocket'].update({'80': item(80, 1)}),
                 lambda s: s['world']['inventory']['equipment'].update({'15': item(15, 1)}),
                 lambda s: s['world']['inventory']['pocket'].update({'0': item(0, 1, 0)}),
                 lambda s: s['world']['inventory']['pocket'].update({'0': item(0, 1, duration=0x100000000)}),
                 lambda s: s['world']['skills'].extend([dict(skill=1, level=1, allocated_sp=0)] * 2),
                 lambda s: s['world']['quests'].update({str(i): 1 for i in range(1866)}),
                 lambda s: s['identity'].update(name='x' * 1025)]
        for index, edit in enumerate(edits):
            with self.subTest(index=index):
                value = snapshot()
                edit(value)
                original = copy.deepcopy(value)
                with self.assertRaises(ValueError):
                    normalize_snapshot(value)
                self.assertEqual(value, original)
        cycle = snapshot()
        cycle['world']['quests']['1'] = cycle
        with self.assertRaises(ValueError):
            normalize_snapshot(cycle)
        with self.assertRaises(ValueError):
            self.compare(stage='saved')


if __name__ == '__main__':
    unittest.main()

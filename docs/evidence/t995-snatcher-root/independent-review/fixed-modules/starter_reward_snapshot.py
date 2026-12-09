"""Bounded, pure starter-profile snapshots, not delivery or save receipts.

The adapter supplies an allowlisted world projection and current-entry proofs.
It must check client/world/zone object identity before making those proofs;
this module cannot authenticate an adapter, configuration source, or account.
No hash here is a permanent character/pet identity or an authorization token.
"""
import copy
import hashlib
import json
import re
from collections import Counter

from pet_view import PetView
from starter_reward_manifest import derive_expected_manifest


PROFILE = 'starter383-first-grant-v1'
_IDENTITY = {'slot': 1, 'name': '1707120701', 'type': 0}
_INPUT_KEYS = {'epoch', 'entry_generation', 'identity', 'world', 'barriers', 'owner'}
_BARRIERS = ('entry66', 'inventory68', 'pets', 'skills', 'quests43', 'gold', 'owner')
_WORLD_KEYS = {'map', 'player', 'inventory', 'pets', 'skills', 'skill_points',
               'quests', 'pets_snapshot_complete', 'skills_snapshot_complete',
               'quests_snapshot_complete'}
_ITEM_FIELDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
                'option_level': 255, 'duration': 0xffffffff,
                'synergy': 255, 'synergy_level': 255}
_MAX_COUNTER = (1 << 53) - 1


def _json_bound(value, depth=0, budget=None):
    """Reject non-JSON types, cycles/depth, and oversized inputs before copying."""
    if budget is None:
        budget = [30000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 16:
        raise ValueError('Snapshot data exceeds bounded size/depth')
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if not -_MAX_COUNTER <= value <= _MAX_COUNTER:
            raise ValueError('JSON integer exceeds bounds')
        return
    if type(value) is str:
        if len(value) > 1024:
            raise ValueError('JSON string exceeds bounds')
        return
    if type(value) is dict:
        if len(value) > 1865 or any(type(k) is not str or len(k) > 128 for k in value):
            raise ValueError('Invalid JSON object')
        for child in value.values():
            _json_bound(child, depth + 1, budget)
        return
    if type(value) is list and len(value) <= 1865:
        for child in value:
            _json_bound(child, depth + 1, budget)
        return
    raise ValueError('Only bounded native JSON values are accepted')


def _keys(value, keys, label):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError(f'{label}: exact fields required')


def _uint(value, maximum, label, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f'{label}: invalid unsigned integer')


def _bool(value, label):
    if type(value) is not bool:
        raise ValueError(f'{label}: exact boolean required')


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_canonical(value).encode('ascii')).hexdigest()


def _sealed(value):
    value['digest'] = _digest(value)
    return value


def _numeric_key(key, maximum, label):
    if type(key) is not str or not re.fullmatch(r'0|[1-9][0-9]{0,4}', key):
        raise ValueError(f'{label}: canonical decimal key required')
    value = int(key)
    _uint(value, maximum, label)
    return value


def _quests(value):
    if type(value) is not dict or len(value) > 1865:
        raise ValueError('Invalid bounded quest table')
    for key, state in value.items():
        _numeric_key(key, 65535, 'quest')
        _uint(state, 255, 'quest state')
    return {key: value[key] for key in sorted(value, key=int)}


def compare_quests(before, after):
    """Future EndQuest rule only; this does not admit nonempty first baselines."""
    _json_bound(before)
    _json_bound(after)
    expected, actual = _quests(before), _quests(after)
    for key in ('161', '162', '163'):
        if expected.get(key) == 1:
            expected[key] = 2
    return [dict(path=f'quests.{key}', expected=expected.get(key),
                 actual=actual.get(key), reason='quest_target_difference')
            for key in sorted(set(expected) | set(actual), key=int)
            if expected.get(key) != actual.get(key)]


def _inventory(value):
    _keys(value, ('pocket', 'equipment'), 'inventory')
    result, totals = {}, Counter()
    for storage, capacity in (('pocket', 80), ('equipment', 15)):
        slots = value[storage]
        if type(slots) is not dict or len(slots) > capacity:
            raise ValueError('Invalid inventory storage')
        result[storage] = {}
        for key in sorted(slots, key=lambda k: _numeric_key(k, capacity - 1, 'item slot')):
            row = slots[key]
            _keys(row, _ITEM_FIELDS, 'item record')
            for field, maximum in _ITEM_FIELDS.items():
                _uint(row[field], maximum, f'item {field}')
            if row['slot'] != int(key) or row['count'] == 0:
                raise ValueError('Invalid occupied item slot/count')
            result[storage][key] = dict(row)
            if storage == 'pocket':
                totals[row['item']] += row['count']
    return result, [dict(resource=r, quantity=totals[r]) for r in sorted(totals)]


def _pets(value):
    if type(value) is not dict or len(value) > 23:
        raise ValueError('Invalid bounded pet table')
    result, totals = {}, Counter()
    for key in sorted(value):
        row = value[key]
        if type(row) is not dict or type(row.get('origin')) is not dict:
            raise ValueError('Pet requires received origin')
        origin = row['origin']
        _keys(origin, ('storage', 'slot', 'record_hex', 'raw_hash'), 'pet origin')
        raw = origin['record_hex']
        if type(raw) is not str or not re.fullmatch('[0-9a-f]{240}', raw):
            raise ValueError('Pet origin requires exact 120-byte lowercase record')
        try:
            parsed = PetView.from_packet(b'\x67' + bytes.fromhex(raw)).public()
        except (ValueError, UnicodeError) as error:
            raise ValueError('Invalid pet origin record') from error
        if _canonical(origin) != _canonical(parsed['origin']):
            raise ValueError('Pet origin address/hash does not match raw record')
        view = parsed['view']
        growth_fields = ('experience', 'base_experience', 'next_experience')
        legacy_growth = not any(field in row for field in growth_fields)
        if legacy_growth:
            # Keep pre-T619 journal canonical bytes/digests unchanged. Those
            # records still carry all three exact u64s in their original67.
            for field in growth_fields:
                view.pop(field)
        required = set(view) | {'generation', 'origin', 'projection_revision',
                                'provenance', 'stats_current'}
        storage, slot = row.get('storage'), row.get('slot')
        _uint(storage, 1, 'pet storage')
        _uint(slot, 2 if storage == 0 else 19, 'pet slot')
        if key != f'{storage}:{slot}':
            raise ValueError('Pet address does not match key')
        same_address = (storage, slot) == (origin['storage'], origin['slot'])
        if same_address:
            required |= {'record_hex', 'raw_hash'}
        if 'status' in row:
            required.add('status')
        _keys(row, required, 'owner pet row')
        if same_address and (row['record_hex'] != raw or row['raw_hash'] != origin['raw_hash']):
            raise ValueError('Pet compatibility origin mismatch')
        _uint(row['generation'], _MAX_COUNTER, 'pet generation', 1)
        _uint(row['projection_revision'], _MAX_COUNTER, 'pet projection revision')
        _bool(row['stats_current'], 'pet stats current')
        provenance = row['provenance']
        if provenance not in ('packet', 'conversion', 'revive', 'stats', 'stat_delta', 'state', 'experience', 'level'):
            raise ValueError('Unknown pet projection provenance')
        if legacy_growth and provenance in ('experience', 'level'):
            raise ValueError('Pet growth requires the complete growth schema')
        mutable = {'storage', 'slot', 'equipment_durations', 'stats', 'hp',
                   'max_hp', 'synergy', 'variant'}
        if not legacy_growth:
            mutable.update((*growth_fields, 'level'))
            _uint(row['level'], 65535, 'pet level')
            for field in growth_fields:
                growth_value = row[field]
                if (type(growth_value) is not str or not re.fullmatch(r'0|[1-9][0-9]{0,19}', growth_value)
                        or int(growth_value) > 0xffffffffffffffff):
                    raise ValueError('Invalid canonical pet growth u64')
        for field in set(view) - mutable:
            if _canonical(row[field]) != _canonical(view[field]):
                raise ValueError('Pet immutable projection disagrees with origin')
        for field, size, maximum in (('stats', 14, 65535),
                                    ('equipment_durations', 3, 0xffffffff)):
            if type(row[field]) is not list or len(row[field]) != size:
                raise ValueError('Invalid pet projection array')
            for item in row[field]:
                _uint(item, maximum, f'pet {field}')
        for field, maximum in (('hp', 65535), ('max_hp', 65535), ('synergy', 255), ('variant', 255)):
            _uint(row[field], maximum, f'pet {field}')
        if row['hp'] != row['stats'][10] or row['max_hp'] != row['stats'][12]:
            raise ValueError('Pet HP projection aliases disagree')
        if 'status' in row:
            _uint(row['status'], 255, 'pet status')
            if row['status'] != row['variant']:
                raise ValueError('Pet state aliases disagree')
        if provenance == 'packet':
            if row['projection_revision'] != 0 or 'status' in row or not row['stats_current']:
                raise ValueError('Invalid packet projection metadata')
            if any(_canonical(row[field]) != _canonical(view[field]) for field in view):
                raise ValueError('Packet projection differs from complete origin')
        elif row['projection_revision'] == 0:
            raise ValueError('Derived projection requires a revision')
        result[key] = copy.deepcopy(row)
        if storage == 1:
            totals[row['resource']] += 1
    return result, [dict(resource=r, quantity=totals[r]) for r in sorted(totals)]


def normalize_snapshot(snapshot):
    """Validate adapter schema; return detached canonical evidence and completeness.

    False or stale barriers are incomplete, never inferred from dictionaries.
    Malformed schemas/inconsistent redundant records raise ValueError atomically.
    The world argument is the exact allowlist below, not the live world object.
    """
    _json_bound(snapshot)
    _keys(snapshot, _INPUT_KEYS, 'snapshot')
    for field in ('epoch', 'entry_generation'):
        _uint(snapshot[field], _MAX_COUNTER, field, 1)
    identity, world = snapshot['identity'], snapshot['world']
    _keys(identity, ('slot', 'name', 'type'), 'selected identity')
    _uint(identity['slot'], 2, 'selected slot')
    _uint(identity['type'], 255, 'selected type')
    if type(identity['name']) is not str or not 1 <= len(identity['name']) <= 24:
        raise ValueError('Invalid selected name')
    _keys(world, _WORLD_KEYS, 'world projection')
    if type(world['map']) is not str or not re.fullmatch('[0-9]{3,5}', world['map']):
        raise ValueError('Invalid map')
    if not 0 <= int(world['map']) <= 65535 or world['map'] != f"{int(world['map']):03d}":
        raise ValueError('Noncanonical map')
    player = world['player']
    _keys(player, ('name', 'type', 'cell', 'gold', 'nickname'), 'player projection')
    if player['name'] != identity['name'] or type(player['name']) is not str:
        raise ValueError('Selected/player name mismatch')
    _uint(player['type'], 255, 'player type')
    if player['type'] != identity['type']:
        raise ValueError('Selected/player type mismatch')
    _uint(player['gold'], 0xffffffff, 'gold')
    _uint(player['nickname'], 65535, 'nickname')
    if type(player['cell']) is not list or len(player['cell']) != 2:
        raise ValueError('Invalid player cell')
    for coordinate in player['cell']:
        _uint(coordinate, 255, 'cell')
    inventory, item_totals = _inventory(world['inventory'])
    pets, pet_totals = _pets(world['pets'])
    quests = _quests(world['quests'])
    skills = world['skills']
    if type(skills) is not list or len(skills) > 32:
        raise ValueError('Invalid skill table')
    seen = set()
    for row in skills:
        _keys(row, ('skill', 'level', 'allocated_sp'), 'skill')
        _uint(row['skill'], 31, 'skill ID', 1)
        _uint(row['level'], 9, 'skill level')
        _uint(row['allocated_sp'], 65535, 'allocated SP')
        if row['skill'] in seen:
            raise ValueError('Duplicate skill ID')
        seen.add(row['skill'])
    if world['skill_points'] is not None:
        _uint(world['skill_points'], 65535, 'skill points')
    missing = []
    for field in ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete'):
        _bool(world[field], field)
        if not world[field]:
            missing.append(field)
    if world['skill_points'] is None:
        missing.append('skill_points')
    _keys(snapshot['barriers'], _BARRIERS, 'barriers')
    for name in _BARRIERS:
        proof = snapshot['barriers'][name]
        _keys(proof, ('epoch', 'entry_generation', 'current', 'complete'), f'{name} proof')
        for field in ('epoch', 'entry_generation'):
            _uint(proof[field], _MAX_COUNTER, f'{name}.{field}', 1)
        _bool(proof['current'], f'{name}.current')
        _bool(proof['complete'], f'{name}.complete')
        if (not proof['current'] or not proof['complete']
                or any(proof[field] != snapshot[field] for field in ('epoch', 'entry_generation'))):
            missing.append(f'barrier.{name}')
    owner = snapshot['owner']
    _keys(owner, ('active', 'pocket', 'retired_count'), 'owner proof')
    _uint(owner['retired_count'], 23, 'owner retired count')
    for label, storage, maximum in (('active', 0, 3), ('pocket', 1, 20)):
        addresses = owner[label]
        if (type(addresses) is not list or len(addresses) > maximum
                or any(type(key) is not str for key in addresses)
                or len(set(addresses)) != len(addresses)):
            raise ValueError('Invalid owner address proof')
        if set(addresses) != {key for key, row in pets.items() if row['storage'] == storage}:
            raise ValueError('Owner/world pet roster mismatch')
    if owner['retired_count']:
        missing.append('owner_retired_records')
    for key, row in pets.items():
        if not row['stats_current']:
            missing.append(f'pets.{key}.stats_current')
    result = copy.deepcopy(snapshot)
    result['world'].update(inventory=inventory, pets=pets, quests=quests,
                           skills=sorted(copy.deepcopy(skills), key=lambda row: row['skill']))
    for label in ('active', 'pocket'):
        result['owner'][label] = sorted(owner[label])
    result.update(schema='lrmm-starter-snapshot-v1', complete=not missing,
                  missing=missing, item_totals=item_totals, pet_totals=pet_totals)
    return _sealed(result)


def canonical_baseline(snapshot):
    """Require this deployment's complete, empty first-profile map130 baseline."""
    normalized = normalize_snapshot(snapshot)
    world = normalized['world']
    if not normalized['complete']:
        raise ValueError('First baseline requires all current complete barriers')
    if normalized['identity'] != _IDENTITY or world['map'] != '130':
        raise ValueError('First baseline requires dedicated selected character on map130')
    if (world['inventory']['pocket'] or world['inventory']['equipment'] or world['pets']
            or world['skills'] or world['quests'] or world['skill_points'] != 0
            or world['player']['gold'] != 0 or world['player']['nickname'] != 0):
        raise ValueError('First baseline requires empty assets, quests, points, gold and title')
    return _sealed(dict(schema='lrmm-starter-baseline-v1', profile=PROFILE,
                        snapshot=normalized,
                        identity_scope='single_deployment_selected_slot_name_type_no_wire_serial'))


def character_baseline(snapshot):
    """Complete empty map130 assets for the selected deployment character.

    Existing GP/SP are preserved, not part of the reward or reset to zero.
    The owner, not this pure snapshot, authenticates the selected identity.
    """
    normalized = normalize_snapshot(snapshot)
    world = normalized['world']
    if not normalized['complete']:
        raise ValueError('Character baseline requires all current complete barriers')
    if world['map'] != '130':
        raise ValueError('Character baseline requires map130')
    if (world['inventory']['pocket'] or world['inventory']['equipment'] or world['pets']
            or world['skills'] or world['quests'] or world['player']['nickname'] != 0):
        raise ValueError('Character baseline requires empty assets, quests and title')
    return _sealed(dict(schema='lrmm-starter-character-baseline-v1', profile=PROFILE,
                        snapshot=normalized,
                        identity_scope='single_deployment_selected_slot_name_type_no_wire_serial'))


def _baseline(value):
    _json_bound(value)
    _keys(value, ('schema', 'profile', 'snapshot', 'identity_scope', 'digest'), 'baseline')
    source = value['snapshot']
    if type(source) is not dict or not _INPUT_KEYS <= set(source):
        raise ValueError('Invalid baseline snapshot')
    if value['schema'] == 'lrmm-starter-baseline-v1':
        factory = canonical_baseline
    elif value['schema'] == 'lrmm-starter-character-baseline-v1':
        factory = character_baseline
    else:
        raise ValueError('Unsupported starter baseline schema')
    expected = factory({key: source[key] for key in _INPUT_KEYS})
    if _canonical(value) != _canonical(expected):
        raise ValueError('Baseline does not match canonical evidence/digest')
    return expected


def _manifest(value):
    """Re-derive every field, not merely its digest. Provenance remains external."""
    _json_bound(value)
    if type(value) is not dict or value.get('state') != 'configuration_derived':
        raise ValueError('Configuration-derived manifest required')
    items, monsters = {}, {}
    try:
        if type(value['item_calls']) is not list or len(value['item_calls']) != 12:
            raise ValueError('Invalid manifest item calls')
        if type(value['pet_calls']) is not list or len(value['pet_calls']) != 6:
            raise ValueError('Invalid manifest pet calls')
        for call in value['item_calls'] + [value['negative_item_call']]:
            config = call['configuration']
            items[config['idx']] = config
        for call in value['pet_calls']:
            config = call['configuration']
            monsters[config['type']] = config
        expected = derive_expected_manifest(list(items.values()), list(monsters.values()))
    except (KeyError, TypeError) as error:
        raise ValueError('Invalid manifest configuration') from error
    if _canonical(value) != _canonical(expected):
        raise ValueError('Manifest differs from full canonical derivation')
    return expected


def compare_postcondition(baseline, snapshot, manifest, stage):
    """Compare complete visible targets, never 25 ACKs, revive, or persistence.

    Incomplete inputs retain actual observations but produce no missing-asset
    differences. Random records/hashes are preserved and never matched across
    entries as identities. Configuration authenticity is the loader's job.
    """
    before = _baseline(baseline)
    after = normalize_snapshot(snapshot)
    expected = _manifest(manifest)
    if type(stage) is not str or stage not in ('destination_entry', 'reentry'):
        raise ValueError('Invalid comparison stage')
    missing = list(after['missing'])
    if expected['configuration_status'] != 'supported':
        missing.append('manifest_configuration_unsupported')
    # entry_generation is local to a process and can restart at one. Epoch's
    # durable high-water discipline belongs to the future adapter/journal.
    if after['epoch'] <= before['snapshot']['epoch']:
        missing.append('new_entry_required')
    result = dict(schema='lrmm-starter-postcondition-v1', profile=PROFILE,
                  stage=stage, state='incomplete', missing=missing,
                  differences=[], checks=[], diagnostics=[], snapshot=after,
                  baseline_digest=before['digest'], manifest_digest=expected['digest'],
                  manifest_state='configuration_derived',
                  configuration_provenance='external_loader_responsibility',
                  revive='unknown', persistence='unverified',
                  evidence_limits=['no_whole_script_ack', 'no_permanent_pet_identity',
                                   'no_runtime_configuration_authentication',
                                   'no_revive_or_persistence_observation'])
    if missing:
        return _sealed(result)
    differences, checks = result['differences'], result['checks']

    def check(path, target, actual, reason='visible_target_difference'):
        matches = _canonical(target) == _canonical(actual)
        checks.append(dict(path=path, expected=copy.deepcopy(target),
                           actual=copy.deepcopy(actual), matches=matches))
        if not matches:
            differences.append(dict(path=path, expected=copy.deepcopy(target),
                                    actual=copy.deepcopy(actual), reason=reason))

    world = after['world']
    check('identity', before['snapshot']['identity'], after['identity'])
    check('map', '057', world['map'])
    x, y = world['player']['cell']
    result['diagnostics'].append(dict(
        path='historical_layer254_bounds', actual_cell=[x, y],
        historical_bounds={'x': [88, 94], 'y': [107, 113]},
        within_historical_bounds=88 <= x <= 94 and 107 <= y <= 113,
        status='historical_reference_only_not_current_rule_or_layer_ack'))
    before_world = before['snapshot']['world']
    for field, target in (('nickname', 1), ('gold', before_world['player']['gold'])):
        check(f'player.{field}', target, world['player'][field])
    for field, target in (('skills', []), ('skill_points', before_world['skill_points'])):
        check(field, target, world[field])
    for key, row in world['inventory']['equipment'].items():
        check(f'inventory.equipment.{key}', None, row, 'unexpected_equipment')
    if not world['inventory']['equipment']:
        check('inventory.equipment', {}, {})
    target_items = {row['resource']: row['expected_quantity'] for row in expected['item_totals']}
    target_items[8423] = 0
    actual_items = {row['resource']: row['quantity'] for row in after['item_totals']}
    for resource in sorted(set(target_items) | set(actual_items)):
        target, actual = target_items.get(resource, 0), actual_items.get(resource, 0)
        reason = ('requested_quantity_not_observed' if actual < target
                  else 'unexpected_item_quantity')
        check(f'inventory.pocket.resource.{resource}', target, actual, reason)
    pet_calls = expected['pet_calls']
    target_pets = Counter(row['resource'] for row in pet_calls)
    actual_pets = {row['resource']: row['quantity'] for row in after['pet_totals']}
    for resource in sorted(set(target_pets) | set(actual_pets)):
        check(f'pets.pocket.resource.{resource}', target_pets.get(resource, 0),
              actual_pets.get(resource, 0), 'pet_resource_count_difference')
    config_by_resource = {row['resource']: row for row in pet_calls}
    for key, row in world['pets'].items():
        check(f'pets.{key}.storage', 1, row['storage'], 'unexpected_active_pet')
        check(f'pets.{key}.variant', 1, row['variant'], 'pet_not_reward_variant1')
        config = config_by_resource.get(row['resource'])
        if config is not None:
            result['diagnostics'].append(dict(
                path=f'pets.{key}.level', actual=row['level'],
                configuration_parameters=copy.deepcopy(config['level_parameters']),
                equals_current_parameter=(row['level'] == config['level_parameters']['current_level_u16']),
                status='generation_input_not_verified_final_level'))
    check('pets.pocket_order', [row['resource'] for row in pet_calls],
          [row['resource'] for row in sorted(world['pets'].values(), key=lambda row: row['slot'])
           if row['storage'] == 1], 'pet_order_difference_not_individual_identity')
    check('pets.pocket_slots', list(range(6)),
          sorted(row['slot'] for row in world['pets'].values() if row['storage'] == 1),
          'pet_slot_order_difference_not_call_attribution')
    quest_differences = compare_quests(before['snapshot']['world']['quests'], world['quests'])
    checks.append(dict(path='quests', expected={}, actual=copy.deepcopy(world['quests']),
                       matches=not quest_differences))
    differences.extend(quest_differences)
    result['state'] = 'mismatch' if differences else 'visible_targets_match'
    return _sealed(result)

"""Bounded synchronous first-grant journal; no sender, context proof or reset.

The trusted owner supplies a fixed path and serializes network/context decisions.
It must authenticate snapshots/configuration and validate source ownership before
calling this module. JSON identities and digests cannot authenticate a client.
A successful mark is a write-before-send prerequisite, never a grant receipt.
"""
from collections import Counter
from copy import deepcopy
import json
import re
from threading import RLock

from durable_json_store import AtomicJSONStore
from pet_view import PetView
from starter_reward_snapshot import (PROFILE, canonical_baseline, character_baseline,
                                     compare_postcondition)


SCHEMA = 'lrmm-starter-reward-journal-v1'
CHARACTER_SCHEMA = 'lrmm-starter-reward-character-journal-v1'
MAX_OPERATIONS = 256
MAX_OBSERVATIONS = 256
MAX_BYTES = 1024 * 1024
MAX_COUNTER = (1 << 53) - 1
NOT_SENT_REASONS = frozenset(('guard_rejected', 'cancelled', 'closed', 'context_changed'))
SEAL_REASONS = frozenset(('entry_changed', 'disconnected', 'logout', 'send_failed',
                          'cancelled', 'timeout', 'observation_overflow'))
_SNAPSHOT_KEYS = ('epoch', 'entry_generation', 'identity', 'world', 'barriers', 'owner')
_STAGES = ('destination_entry', 'reentry')
_ITEM_FIELDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
                'option_level': 255, 'duration': 0xffffffff,
                'synergy': 255, 'synergy_level': 255}


def _keys(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError('Journal requires exact object fields')


def _uint(value, maximum=MAX_COUNTER, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Journal integer outside bounds')


def _bounded(value, depth=0, budget=None):
    # Run before copying/encoding any caller input. The depth bound also rejects
    # cycles without recursive deepcopy or unbounded JSON encoding.
    budget = [350000] if budget is None else budget
    budget[0] -= 1
    if depth > 24 or budget[0] < 0:
        raise ValueError('Journal data exceeds bounds')
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if not -MAX_COUNTER <= value <= MAX_COUNTER:
            raise ValueError('Journal integer outside bounds')
        return
    if type(value) is str:
        if len(value) > 1024:
            raise ValueError('Journal string exceeds bounds')
        return
    if type(value) is dict and len(value) <= 1865:
        if any(type(k) is not str or len(k) > 128 for k in value):
            raise ValueError('Journal object key outside bounds')
        children = value.values()
    elif type(value) is list and len(value) <= 1865:
        children = value
    else:
        raise ValueError('Journal requires bounded native JSON')
    for child in children:
        _bounded(child, depth + 1, budget)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False)


def _request_id(value):
    if type(value) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is None:
        raise ValueError('Invalid starter reward request ID')


def _input_snapshot(normalized):
    if type(normalized) is not dict or not set(_SNAPSHOT_KEYS) <= set(normalized):
        raise ValueError('Invalid normalized snapshot')
    return {key: normalized[key] for key in _SNAPSHOT_KEYS}


def _intent(request, baseline, manifest, *, baseline_factory=canonical_baseline):
    _bounded([request, baseline, manifest])
    _keys(request, ('request_id', 'epoch', 'entry_generation', 'npc', 'menu_revision', 'choice'))
    _request_id(request['request_id'])
    for key in ('epoch', 'entry_generation', 'menu_revision'):
        _uint(request[key], minimum=1)
    _uint(request['choice'], 2, 2)
    npc = request['npc']
    _keys(npc, ('id', 'resource', 'map', 'cell'))
    _uint(npc['id'], 63)
    _uint(npc['resource'], 383, 383)
    if type(npc['map']) is not str or npc['map'] != '130':
        raise ValueError('Starter NPC must be on map130')
    if type(npc['cell']) is not list or len(npc['cell']) != 2:
        raise ValueError('Invalid NPC cell')
    for coordinate in npc['cell']:
        _uint(coordinate, 255)
    if type(baseline) is not dict or 'snapshot' not in baseline:
        raise ValueError('Complete canonical baseline required')
    source = _input_snapshot(baseline['snapshot'])
    if _canonical(baseline_factory(source)) != _canonical(baseline):
        raise ValueError('Invalid full baseline evidence')
    # Public comparison re-derives the entire manifest and validates the entire
    # baseline, including nested evidence/digests; the result here is incomplete
    # because this is the source entry, not an invented destination snapshot.
    compare_postcondition(baseline, source, manifest, 'destination_entry')
    if manifest['configuration_status'] != 'supported':
        raise ValueError('Unsupported starter configuration')
    if any(request[key] != source[key] for key in ('epoch', 'entry_generation')):
        raise ValueError('Request does not bind baseline generation')
    return deepcopy((request, baseline, manifest))


def _event(event):
    _bounded(event)
    _keys(event, ('epoch', 'entry_generation', 'sequence', 'kind', 'payload'))
    for key in ('epoch', 'entry_generation', 'sequence'):
        _uint(event[key], minimum=1)
    kind, payload = event['kind'], event['payload']
    if type(kind) is not str or kind not in ('85', '67', '42', '57'):
        raise ValueError('Unsupported source observation')
    if kind == '85':
        _keys(payload, ('slot', 'item'))
        _uint(payload['slot'], 79)
        if payload['item'] is not None:
            _keys(payload['item'], _ITEM_FIELDS)
            for field, maximum in _ITEM_FIELDS.items():
                _uint(payload['item'][field], maximum)
            if payload['item']['slot'] != payload['slot']:
                raise ValueError('Pocket observation slot mismatch')
    elif kind == '67':
        _keys(payload, ('record_hex', 'raw_hash', 'storage', 'slot', 'resource', 'variant'))
        raw = payload['record_hex']
        if type(raw) is not str or re.fullmatch(r'[0-9a-f]{240}', raw) is None:
            raise ValueError('Complete canonical 120-byte pet record required')
        parsed = PetView.from_packet(b'\x67' + bytes.fromhex(raw)).public()
        _uint(payload['storage'], 1)
        _uint(payload['slot'], 2 if payload['storage'] == 0 else 19)
        _uint(payload['resource'], 65535)
        _uint(payload['variant'], 255)
        expected = {key: parsed['origin'][key] for key in ('record_hex', 'raw_hash')}
        expected.update({key: parsed['view'][key] for key in ('storage', 'slot', 'resource', 'variant')})
        if _canonical(payload) != _canonical(expected):
            raise ValueError('Pet observation differs from complete raw record')
    elif kind == '42':
        _keys(payload, ('quest', 'state'))
        _uint(payload['quest'], 65535)
        _uint(payload['state'], 255)
    else:
        _keys(payload, ('nickname',))
        _uint(payload['nickname'], 65535)
    return deepcopy(event)


def _validate(value):
    # Legacy callers intentionally accept only the original profile schema.
    return _validate_journal(value)


def _identity(value):
    _bounded(value)
    _keys(value, ('slot', 'name', 'type'))
    _uint(value['slot'], 2)
    _uint(value['type'], 255)
    if type(value['name']) is not str or not 1 <= len(value['name']) <= 24:
        raise ValueError('Invalid selected character name')
    return deepcopy(value)


def _validate_character(value, identity):
    return _validate_journal(value, selected_identity=_identity(identity))


def _validate_journal(value, *, selected_identity=None):
    _bounded(value)
    fields = ('schema', 'profile', 'revision', 'epoch_high_water', 'tombstone', 'operations')
    _keys(value, fields if selected_identity is None else fields + ('identity',))
    schema = SCHEMA if selected_identity is None else CHARACTER_SCHEMA
    if value['schema'] != schema or value['profile'] != PROFILE:
        raise ValueError('Unsupported starter reward journal schema/profile')
    if selected_identity is not None and _identity(value['identity']) != selected_identity:
        raise ValueError('Character journal identity mismatch')
    _uint(value['revision'])
    _uint(value['epoch_high_water'])
    operations = value['operations']
    if type(operations) is not list or len(operations) > MAX_OPERATIONS:
        raise ValueError('Starter request capacity exceeded')
    seen, marked = set(), []
    for operation in operations:
        _keys(operation, ('request', 'baseline', 'manifest', 'revision', 'delivery',
                          'source', 'postcondition', 'persistence'))
        request, baseline, manifest = _intent(
            operation['request'], operation['baseline'], operation['manifest'],
            baseline_factory=canonical_baseline if selected_identity is None else character_baseline)
        if selected_identity is not None and baseline['snapshot']['identity'] != selected_identity:
            raise ValueError('Character baseline identity mismatch')
        identity = request['request_id']
        if identity in seen:
            raise ValueError('Duplicate stored starter request ID')
        seen.add(identity)
        _uint(operation['revision'], value['revision'], 1)
        if request['epoch'] > value['epoch_high_water']:
            raise ValueError('Journal epoch high water regressed')
        delivery, source = operation['delivery'], operation['source']
        _keys(delivery, ('state', 'reason'))
        if delivery['state'] not in ('prepared', 'not_sent', 'may_have_sent'):
            raise ValueError('Invalid delivery state')
        if delivery['state'] == 'not_sent':
            if type(delivery['reason']) is not str or delivery['reason'] not in NOT_SENT_REASONS:
                raise ValueError('Invalid not-sent reason')
        elif delivery['reason'] is not None:
            raise ValueError('Unexpected delivery reason')
        _keys(source, ('state', 'reason', 'write_sequence', 'last_sequence', 'events'))
        events = source['events']
        if type(events) is not list or len(events) > MAX_OBSERVATIONS:
            raise ValueError('Source observation capacity exceeded')
        if delivery['state'] != 'may_have_sent':
            if source != _empty_source() or operation['postcondition'] != dict.fromkeys(_STAGES):
                raise ValueError('Unsent operation cannot contain observations')
        else:
            marked.append(identity)
            if source['state'] not in ('observing', 'sealed'):
                raise ValueError('Invalid marked source state')
            if source['state'] == 'sealed':
                if type(source['reason']) is not str or source['reason'] not in SEAL_REASONS:
                    raise ValueError('Invalid source seal reason')
                if source['reason'] == 'observation_overflow' and len(events) != MAX_OBSERVATIONS:
                    raise ValueError('Invalid source overflow marker')
            elif source['reason'] is not None:
                raise ValueError('Unexpected source reason')
            _uint(source['write_sequence'])
            previous = source['write_sequence']
            for event in events:
                _event(event)
                if any(event[key] != request[key] for key in ('epoch', 'entry_generation')):
                    raise ValueError('Source observation generation mismatch')
                if event['sequence'] <= previous:
                    raise ValueError('Source observation sequence must increase')
                previous = event['sequence']
            _uint(source['last_sequence'])
            if source['last_sequence'] != previous:
                raise ValueError('Source last sequence mismatch')
        posts = operation['postcondition']
        _keys(posts, _STAGES)
        for stage in _STAGES:
            result = posts[stage]
            if result is None:
                continue
            if type(result) is not dict or 'snapshot' not in result:
                raise ValueError('Invalid postcondition evidence')
            source_snapshot = _input_snapshot(result['snapshot'])
            if selected_identity is not None and source_snapshot['identity'] != selected_identity:
                raise ValueError('Character postcondition identity mismatch')
            expected = compare_postcondition(baseline, source_snapshot, manifest, stage)
            if expected['state'] == 'incomplete' or _canonical(result) != _canonical(expected):
                raise ValueError('Postcondition does not match complete recomputed evidence')
            if result['snapshot']['epoch'] > value['epoch_high_water']:
                raise ValueError('Postcondition exceeds epoch high water')
        if all(posts[stage] is not None for stage in _STAGES):
            if posts['reentry']['snapshot']['epoch'] <= posts['destination_entry']['snapshot']['epoch']:
                raise ValueError('Reentry epoch must follow destination')
        if operation['persistence'] != {'state': 'unverified'}:
            raise ValueError('This journal has no persistence verification importer')
    if len(marked) > 1 or value['tombstone'] != (marked[0] if marked else None):
        raise ValueError('Invalid permanent profile tombstone')
    return value


def _accounted_after_play(operation):
    """A later comparison is not another attempt to receive the starter kit.

    Keep both exact comparisons, including every mismatch. Only an already
    matched arrival can use this narrower conservation check on a later login.
    It proves neither individual pet identity nor persistence of the grant.
    """
    posts = operation['postcondition']
    arrival, later = posts['destination_entry'], posts['reentry']
    if (not arrival or arrival['state'] != 'visible_targets_match'
            or not later or later['state'] != 'mismatch'
            or operation['source']['state'] != 'sealed'
            or operation['source']['reason'] != 'entry_changed'):
        return False
    before, after = arrival['snapshot'], later['snapshot']
    a, b = before['world'], after['world']
    if (before['identity'] != after['identity'] or b['map'] == '130'
            or b['player']['nickname'] != a['player']['nickname']):
        return False

    def pet_counts(world, alive_only=False):
        return Counter(row['resource'] for row in world['pets'].values()
                       if not alive_only or row['variant'] == 0)

    expected = pet_counts(a)
    if expected - pet_counts(b):
        return False
    revived = sum((pet_counts(b, True) & expected).values())

    def items(world):
        totals = Counter()
        for section in ('pocket', 'equipment'):
            for row in world['inventory'][section].values():
                totals[row['item']] += row['count']
        return totals

    missing = items(a) - items(b)
    # One scroll can account for at most one living pet of a granted type.
    if missing.pop(8115, 0) > revived or missing:
        return False
    return bool(b['inventory']['equipment'] or revived or b['quests'] or b['skills']
                or b['skill_points'] > a['skill_points'])


def _empty_source():
    return dict(state='unobserved', reason=None, write_sequence=None,
                last_sequence=None, events=[])


class StarterRewardJournal:
    """All accepted changes synchronously durable before publishing revisions.

    Loaded prepared records have an effective not_sent/restart_before_write
    view and are never sendable. Loaded marked records have a sealed source
    view and cannot accept source events. Stored facts are retained unchanged.
    Any failed persistence attempt locks this instance; do not recreate it to
    retry. Startup errors propagate rather than treating corrupt data as empty.
    """
    def __init__(self, path):
        empty = dict(schema=SCHEMA, profile=PROFILE, revision=0,
                     epoch_high_water=0, tombstone=None, operations=[])
        self._initialize(path, _validate, empty)

    def _initialize(self, path, validator, empty, *, create=None):
        self._lock = RLock()
        self._store = AtomicJSONStore(path, validator, max_bytes=MAX_BYTES)
        self._data = self._store.value
        if create is True and self._data is not None:
            raise ValueError('Character journal already exists')
        if self._data is None:
            if create is False:
                raise ValueError('Character journal is missing; explicit initialization required')
            if create is True:
                self._store.write(empty)
            self._data = deepcopy(empty)
        self._loaded = {op['request']['request_id'] for op in self._data['operations']}
        self._faulted = False
        self._uncertain_mark = None

    def _intent(self, request, baseline, manifest):
        return _intent(request, baseline, manifest)

    def _check_snapshot_identity(self, snapshot):
        pass

    @property
    def faulted(self):
        return self._faulted or self._store.faulted

    @property
    def epoch_high_water(self):
        return self._data['epoch_high_water']

    def _available(self):
        if self.faulted:
            raise ValueError('Starter journal storage unavailable; all mutations forbidden')

    def _find(self, request_id, data=None):
        _request_id(request_id)
        for operation in (self._data if data is None else data)['operations']:
            if operation['request']['request_id'] == request_id:
                return operation
        raise ValueError('Unknown starter reward request ID')

    def _commit(self, data, changed=None):
        if self._data['revision'] == MAX_COUNTER:
            self._faulted = True
            raise ValueError('Starter journal revision exhausted')
        data['revision'] = self._data['revision'] + 1
        if changed is not None:
            self._find(changed, data)['revision'] = data['revision']
        try:
            self._store.write(data)
        except BaseException:
            # Even a pre-I/O capacity failure after send means observation loss;
            # do not advertise continued durable tracking or allow new actions.
            self._faulted = True
            raise
        self._data = data

    def _receipt(self, operation):
        request = operation['request']
        identity = request['request_id']
        prior = identity in self._loaded
        delivery = deepcopy(operation['delivery'])
        source = operation['source']
        source_view = {key: deepcopy(source[key]) for key in
                       ('state', 'reason', 'write_sequence', 'last_sequence')}
        source_view['observation_count'] = len(source['events'])
        if prior and delivery['state'] == 'prepared':
            delivery = dict(state='not_sent', reason='restart_before_write')
        if prior and source['state'] == 'observing':
            source_view.update(state='sealed', reason='restart')
        if self._uncertain_mark == identity:
            delivery = dict(state='may_have_sent', reason='storage_unavailable')
            source_view.update(state='sealed', reason='storage_unavailable')
        elif self.faulted and delivery['state'] == 'may_have_sent':
            source_view.update(state='sealed', reason='storage_unavailable')
        posts = {stage: (None if result is None else {
                    key: deepcopy(result[key]) for key in
                    ('stage', 'state', 'checks', 'differences', 'diagnostics', 'revive', 'persistence', 'digest')})
                 for stage, result in operation['postcondition'].items()}
        for stage, result in operation['postcondition'].items():
            if result is not None:
                posts[stage].update(epoch=result['snapshot']['epoch'],
                                    entry_generation=result['snapshot']['entry_generation'])
        latest = posts['reentry'] or posts['destination_entry']
        marked = delivery['state'] == 'may_have_sent'
        return dict(request_id=identity, profile=PROFILE, original_epoch=request['epoch'],
                    intent=dict(epoch=request['epoch'], request_id=identity, profile=PROFILE,
                                npc_key='5:' + str(request['npc']['id']), expected_resource=383,
                                revision=request['menu_revision'],
                                baseline_digest=operation['baseline']['digest']),
                    identity=deepcopy(operation['baseline']['snapshot']['identity']),
                    operation_revision=operation['revision'], journal_revision=self._data['revision'],
                    delivery=delivery, stored_delivery=deepcopy(operation['delivery']),
                    source=source_view, postcondition=posts,
                    expected_manifest=dict(state='configuration_derived', digest=operation['manifest']['digest'],
                                           provenance='external_loader_responsibility'),
                    persistence={'state': 'unverified'}, prior_session=prior,
                    storage_fault=self.faulted,
                    blocks_actions=(self.faulted or delivery['state'] == 'prepared' or
                                    (marked and (latest is None or latest['state'] != 'visible_targets_match')
                                     and not _accounted_after_play(operation))),
                    prevents_profile_repeat=(self._data['tombstone'] is not None or self._uncertain_mark is not None))

    def get(self, request_id):
        with self._lock:
            return self._receipt(self._find(request_id))

    def state(self):
        with self._lock:
            return dict(schema=self._data['schema'], profile=PROFILE, revision=self._data['revision'],
                        epoch_high_water=self._data['epoch_high_water'], storage_fault=self.faulted,
                        tombstone=self._data['tombstone'],
                        uncertain_mark=self._uncertain_mark,
                        blocks_actions=(self.faulted or any(self._receipt(op)['blocks_actions']
                                                           for op in self._data['operations'])),
                        operations=[self._receipt(op) for op in self._data['operations']])

    def advance_epoch(self, epoch):
        with self._lock:
            self._available()
            _uint(epoch, minimum=1)
            if epoch < self.epoch_high_water:
                raise ValueError('Epoch cannot regress')
            if epoch > self.epoch_high_water:
                data = deepcopy(self._data)
                data['epoch_high_water'] = epoch
                self._commit(data)
            return self.epoch_high_water

    def prepare(self, request, baseline, manifest):
        with self._lock:
            request, baseline, manifest = self._intent(request, baseline, manifest)
            for previous in self._data['operations']:
                if previous['request']['request_id'] == request['request_id']:
                    if any(_canonical(previous[key]) != _canonical(value) for key, value in
                           (('request', request), ('baseline', baseline), ('manifest', manifest))):
                        raise ValueError('Starter request ID reused with different intent')
                    return self._receipt(previous), False
            self._available()
            if self._data['tombstone'] is not None:
                raise ValueError('Starter profile permanently marked may_have_sent')
            if len(self._data['operations']) >= MAX_OPERATIONS:
                raise ValueError('Starter request capacity reached; history cannot be evicted')
            if any(op['delivery']['state'] == 'prepared' and op['request']['request_id'] not in self._loaded
                   for op in self._data['operations']):
                raise ValueError('Another starter request is prepared')
            if request['epoch'] < self.epoch_high_water:
                raise ValueError('Prepared epoch is below durable high water')
            operation = dict(request=request, baseline=baseline, manifest=manifest,
                             revision=0, delivery=dict(state='prepared', reason=None),
                             source=_empty_source(), postcondition=dict.fromkeys(_STAGES),
                             persistence={'state': 'unverified'})
            data = deepcopy(self._data)
            data['operations'].append(operation)
            data['epoch_high_water'] = request['epoch']
            self._commit(data, request['request_id'])
            return self.get(request['request_id']), True

    def mark_may_have_sent(self, request_id, rx_sequence):
        with self._lock:
            self._available()
            operation = self._find(request_id)
            _uint(rx_sequence)
            if (request_id in self._loaded or operation['delivery']['state'] != 'prepared'
                    or self._data['tombstone'] is not None
                    or operation['request']['epoch'] != self.epoch_high_water):
                raise ValueError('Only a current unmarked prepared intent may be marked')
            data = deepcopy(self._data)
            changed = self._find(request_id, data)
            changed['delivery'] = dict(state='may_have_sent', reason=None)
            changed['source'].update(state='observing', write_sequence=rx_sequence,
                                     last_sequence=rx_sequence)
            data['tombstone'] = request_id
            try:
                self._commit(data, request_id)
            except BaseException:
                self._uncertain_mark = request_id
                raise
            return self.get(request_id)

    def mark_not_sent(self, request_id, reason):
        with self._lock:
            self._available()
            operation = self._find(request_id)
            if type(reason) is not str or reason not in NOT_SENT_REASONS:
                raise ValueError('Invalid not-sent reason')
            if request_id in self._loaded or operation['delivery']['state'] != 'prepared':
                raise ValueError('Only current prepared intent can be proved not sent')
            data = deepcopy(self._data)
            self._find(request_id, data)['delivery'] = dict(state='not_sent', reason=reason)
            self._commit(data, request_id)
            return self.get(request_id)

    def observe_validated(self, request_id, event):
        """Record an adapter-validated business event; never prove its ownership."""
        with self._lock:
            self._available()
            operation = self._find(request_id)
            event = _event(event)
            source, request = operation['source'], operation['request']
            if (request_id in self._loaded or source['state'] != 'observing'
                    or any(event[key] != request[key] for key in ('epoch', 'entry_generation'))
                    or event['sequence'] <= source['last_sequence']):
                raise ValueError('Source event is stale, duplicate or sealed')
            data = deepcopy(self._data)
            target = self._find(request_id, data)['source']
            if len(source['events']) == MAX_OBSERVATIONS:
                target.update(state='sealed', reason='observation_overflow')
            else:
                target['events'].append(event)
                target['last_sequence'] = event['sequence']
            self._commit(data, request_id)
            return self.get(request_id)

    def seal_source(self, request_id, reason):
        with self._lock:
            self._available()
            operation = self._find(request_id)
            if type(reason) is not str or reason not in SEAL_REASONS - {'observation_overflow'}:
                raise ValueError('Invalid explicit source seal reason')
            if request_id in self._loaded or operation['source']['state'] != 'observing':
                raise ValueError('Source is already sealed or was never marked')
            data = deepcopy(self._data)
            self._find(request_id, data)['source'].update(state='sealed', reason=reason)
            self._commit(data, request_id)
            return self.get(request_id)

    def record_postcondition(self, request_id, snapshot, stage):
        with self._lock:
            self._available()
            operation = self._find(request_id)
            if type(stage) is not str or stage not in _STAGES:
                raise ValueError('Invalid postcondition stage')
            if operation['delivery']['state'] != 'may_have_sent':
                raise ValueError('Unsent operation has no reward postcondition')
            if request_id not in self._loaded and operation['source']['state'] != 'sealed':
                raise ValueError('Seal the old source before comparing a new entry')
            if operation['postcondition'][stage] is not None:
                raise ValueError('First complete postcondition cannot be overwritten')
            self._check_snapshot_identity(snapshot)
            result = compare_postcondition(operation['baseline'], snapshot, operation['manifest'], stage)
            if result['state'] == 'incomplete':
                return dict(receipt=self.get(request_id), comparison=result, recorded=False)
            epoch = result['snapshot']['epoch']
            if epoch < self.epoch_high_water:
                raise ValueError('Postcondition epoch is below durable high water')
            previous = operation['postcondition']['destination_entry']
            if stage == 'reentry' and previous is not None and epoch <= previous['snapshot']['epoch']:
                raise ValueError('Reentry must follow destination epoch')
            if stage == 'destination_entry' and operation['postcondition']['reentry'] is not None:
                raise ValueError('Cannot insert destination after reentry')
            data = deepcopy(self._data)
            data['epoch_high_water'] = epoch
            self._find(request_id, data)['postcondition'][stage] = result
            self._commit(data, request_id)
            return dict(receipt=self.get(request_id), comparison=deepcopy(result), recorded=True)


class CharacterStarterRewardJournal(StarterRewardJournal):
    """An explicitly initialized journal bound to one trusted selected identity.

    Missing files never imply a fresh grant. The host must preserve the legacy
    identity's original journal and persist its namespace registration itself.
    """
    def __init__(self, path, identity, *, create=False):
        if type(create) is not bool:
            raise ValueError('Character journal create requires an exact boolean')
        self._identity = _identity(identity)
        empty = dict(schema=CHARACTER_SCHEMA, profile=PROFILE, identity=self.identity,
                     revision=0, epoch_high_water=0, tombstone=None, operations=[])
        self._initialize(path, lambda value: _validate_character(value, self._identity),
                         empty, create=create)

    @property
    def identity(self):
        return deepcopy(self._identity)

    def _check_snapshot_identity(self, snapshot):
        if type(snapshot) is not dict or _identity(snapshot.get('identity')) != self._identity:
            raise ValueError('Character snapshot identity mismatch')

    def _intent(self, request, baseline, manifest):
        result = _intent(request, baseline, manifest, baseline_factory=character_baseline)
        self._check_snapshot_identity(result[1]['snapshot'])
        return result

    def state(self):
        result = super().state()
        result['identity'] = self.identity
        return result

"""One bounded C7 intent; actual ordered BE/A4 pairs, never an atomic ACK.

The adapter supplies recomputed trusted quotes, current service/entry ownership
and complete 20-slot readiness. This model validates private source preimages
and actual lifecycle replay; it neither prices, sends, mutates assets nor retries.
"""
import copy

from pet_revive import revive_all_request
from pet_revive_intent import _equal, _integer, _request_id, _service, _snapshot
from shop import gold_update

SAFE_INTEGER = 2 ** 53 - 1
QUOTE_FIELDS = {'pocket_slot', 'source_generation', 'level', 'fee',
                'maximum_fee', 'price_profile'}
OBSERVATION_FIELDS = ('be_sequence', 'a4_sequence', 'gold_before',
                      'gold_after', 'observed_debit')


class PetReviveAllIntent:
    def __init__(self, request_id, lifecycle, *, expected_pockets, service,
                 expected_service, quotes, maximum_total_fee, gold, sequence):
        _request_id(request_id)
        _service(service)
        _service(expected_service)
        if not _equal(service, expected_service):
            raise ValueError('Pet revive all service changed')
        for value, maximum, name in ((gold, 0xffffffff, 'gold'),
                (maximum_total_fee, 0xffffffff, 'maximum total fee'),
                (sequence, SAFE_INTEGER, 'receive floor')):
            _integer(value, maximum, name)
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], SAFE_INTEGER, 'epoch')
        pockets = [initial['records'].get(f'1:{i}') for i in range(20)]
        if (type(expected_pockets) is not list or len(expected_pockets) != 20
                or not _equal(pockets, expected_pockets) or initial['retired']
                or initial['last_sequence'] is None
                or sequence < initial['last_sequence']):
            raise ValueError('Pet revive all incomplete or changed pockets')
        candidates = []
        for slot, source in enumerate(pockets):
            if source is None:
                continue
            projection, generation = source['projection'], source['generation']
            view = projection['view']
            _integer(generation, SAFE_INTEGER, 'source generation')
            _integer(view['variant'], 1, 'pocket variant')
            _integer(view['level'], 65535, 'source level')
            _integer(view['equipment_slots'], 3, 'equipment slots')
            if (generation == 0 or projection['stats_current'] is not True
                    or view['storage'] != 1 or view['slot'] != slot):
                raise ValueError('Pet revive all requires complete pocket sources')
            if view['variant'] == 1:
                candidates.append((slot, generation, view['level']))
        if (not candidates or type(quotes) is not list
                or len(quotes) != len(candidates)):
            raise ValueError('Pet revive all quote set does not cover all sources')
        total = maximum = 0
        profile = None
        for row, (slot, generation, level) in zip(quotes, candidates):
            if type(row) is not dict or set(row) != QUOTE_FIELDS:
                raise ValueError('Invalid pet revive all quote fields')
            for key, limit in (('pocket_slot', 19), ('source_generation', SAFE_INTEGER),
                               ('level', 65535), ('fee', 0xffffffff),
                               ('maximum_fee', 0xffffffff)):
                _integer(row[key], limit, key)
            if ((row['pocket_slot'], row['source_generation'], row['level'])
                    != (slot, generation, level)
                    or type(row['price_profile']) is not str
                    or not row['price_profile'].strip()
                    or profile is not None and profile != row['price_profile']
                    or row['fee'] > row['maximum_fee']):
                raise ValueError('Pet revive all quote/source mismatch')
            profile = row['price_profile']
            total += row['fee']
            maximum += row['maximum_fee']
        if maximum != maximum_total_fee or maximum > gold or total > 0xffffffff:
            raise ValueError('Pet revive all maximum budget or balance conflict')
        self._payload = revive_all_request(service['npc'], service['tax_ratio_raw'])
        self._public = dict(kind='pet_revive_all', request_id=request_id,
            epoch=initial['epoch'], npc=service['npc'], resource=service['resource'],
            tax_ratio_raw=service['tax_ratio_raw'], service_request_id=service['request_id'],
            service_revision=service['revision'], quoted_total=total,
            maximum_total_fee=maximum, gold_before=gold, status='pending',
            targets=[dict(copy.deepcopy(row), status='not_observed',
                          **dict.fromkeys(OBSERVATION_FIELDS)) for row in quotes],
            observed_gold=gold, confirmed_total_fee=0, pending_gold=None,
            partial_observed=False)
        self._sources = {f'1:{slot}': pockets[slot] for slot, _, _ in candidates}
        self._last, self._sequence = initial, sequence
        self._last_a4_slot = -1
        self._a4_observed = False

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def finish_unconfirmed(self):
        if self._public['status'] == 'pending':
            self._public['status'] = 'unconfirmed'
        return self._public['status']

    def observe(self, body, before, after, epoch, sequence, *, gold_before, gold_after):
        """Replay first; malformed inputs raise before any receipt mutation.

        Older epoch/receive events are ignored. Duplicate equal unpaired BE
        retains the first real event; every A4 consumes its own BE. An actual
        rejected duplicate A4 may have unchanged before/after and conflicts.
        """
        if self._public['status'] != 'pending':
            return self._public['status']
        _integer(epoch, SAFE_INTEGER, 'epoch')
        _integer(sequence, SAFE_INTEGER, 'sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _integer(gold_before, 0xffffffff, 'gold before')
        _integer(gold_after, 0xffffffff, 'gold after')
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid pet revive all lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet revive all packet')
        body = bytes(body)
        is_gold, is_a4 = body[0] == 0xbe, body[0] == 0xa4
        rejected_a4 = False
        if is_gold:
            if gold_update(body) != gold_after or not _equal(pre, post):
                raise ValueError('Pet revive all BE does not match transition')
        else:
            replay = copy.copy(before)
            try:
                replay.apply(body, epoch, sequence)
            except ValueError:
                # A wire-valid A4 on a missing/live source is an observed conflict,
                # not permission to manufacture a successful lifecycle transition.
                rejected_a4 = (is_a4 and len(body) == 2 and body[1] < 20
                               and _equal(pre, post))
                if not rejected_a4:
                    raise
            if not rejected_a4 and not _equal(replay.snapshot(), post):
                raise ValueError('Pet revive all packet does not match lifecycle')

        state = copy.deepcopy(self._public)
        conflict = (not _equal(pre, self._last)
                    or gold_before != state['observed_gold'])
        for row in state['targets']:
            key = f"1:{row['pocket_slot']}"
            if row['status'] == 'not_observed' and not _equal(pre['records'].get(key), self._sources[key]):
                conflict = True
        state['observed_gold'] = gold_after
        if is_gold:
            if (gold_after > gold_before
                    or state['gold_before'] - gold_after > state['maximum_total_fee']):
                conflict = True
            pending = state['pending_gold']
            if pending is None:
                state['pending_gold'] = dict(sequence=sequence, gold_before=gold_before,
                                             gold_after=gold_after)
            elif gold_after != pending['gold_after']:
                conflict = True
        else:
            if gold_after != gold_before:
                conflict = True
            if is_a4:
                self._a4_observed = True
                slot = body[1]
                row = next((r for r in state['targets'] if r['pocket_slot'] == slot), None)
                pending = state['pending_gold']
                if row is None or row['status'] != 'not_observed':
                    conflict = True
                else:
                    row['a4_sequence'] = sequence
                    if pending is not None:
                        row.update(be_sequence=pending['sequence'], gold_before=pending['gold_before'],
                                   gold_after=pending['gold_after'],
                                   observed_debit=pending['gold_before'] - pending['gold_after'])
                        state['pending_gold'] = None
                    if (conflict or rejected_a4 or pending is None or slot <= self._last_a4_slot
                            or row['observed_debit'] != row['fee']
                            or row['observed_debit'] > row['maximum_fee']):
                        row['status'], conflict = 'conflict', True
                    else:
                        row['status'] = 'confirmed'
                        state['confirmed_total_fee'] += row['observed_debit']
                    self._last_a4_slot = max(slot, self._last_a4_slot)
            elif body[0] in (0x67, 0x53, 0x8e, 0x8f, 0x91):
                conflict = True  # Entire frozen set/container identity matters.
            for row in state['targets']:
                key = f"1:{row['pocket_slot']}"
                if row['status'] == 'not_observed' and not _equal(post['records'].get(key), self._sources[key]):
                    conflict = True
        complete = all(r['status'] == 'confirmed' for r in state['targets'])
        state['status'] = 'conflict' if conflict else ('confirmed' if complete else 'pending')
        state['partial_observed'] = self._a4_observed and state['status'] != 'confirmed'
        self._last, self._sequence, self._public = post, sequence, state
        return None if state['status'] == 'pending' else state['status']

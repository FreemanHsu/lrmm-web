"""Bounded ordinary A0 intent, consuming real owner 91/67, BE and A3.

No transport, asset mutation, fee calculation, random draw, retry or persistence
claim. The adapter supplies a verified configuration/C2 profile and owns full
entry, NPC, inventory, equipment, skill, shared-lock and request-ID barriers.
"""
import copy
import re
import struct

from pet_lifecycle import PetLifecycle
from pet_summon_session import strict_equal
from shop import gold_update


def _uint(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid synthesis {name}')
    return value


def _request_id(value):
    if type(value) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is None:
        raise ValueError('Invalid synthesis request ID')


def synthesis_execute_request(npc, tax_ratio_raw, main_slot, sub_slot):
    values = [_uint(value, limit, name) for value, limit, name in (
        (npc, 63, 'npc'), (tax_ratio_raw, 255, 'tax'),
        (main_slot, 19, 'main slot'), (sub_slot, 19, 'sub slot'))]
    if main_slot == sub_slot:
        raise ValueError('Synthesis requires distinct pocket slots')
    return bytes((0xa0, *values, 80, 80))


def parse_synthesis_execution_result(body):
    """Do not pad the dedicated tax rejection into a random-failure result."""
    if not isinstance(body, (bytes, bytearray)) or not body or body[0] != 0xa3:
        raise ValueError('Invalid synthesis execution result')
    if bytes(body) == b'\xa3\0\0':
        return dict(outcome='tax_rejected')
    if len(body) != 7:
        raise ValueError('Invalid synthesis execution result length')
    result, slot, skill, experience = struct.unpack('<HBBH', body[1:])
    # Preserve unknown byte domains; the intent checks the observed association.
    return dict(outcome='success' if result else 'random_failure',
                result_resource=result, slot=slot, skill=skill, skill_experience=experience)


def _service(value):
    if (type(value) is not dict or set(value) != {
            'service', 'npc', 'mode', 'tax_ratio_raw', 'resource', 'request_id', 'revision'}
            or value['service'] != 'pet_synthesis'):
        raise ValueError('Invalid synthesis service')
    for key, maximum in (('npc', 63), ('mode', 1), ('tax_ratio_raw', 255),
                         ('resource', 65535), ('revision', 2 ** 53 - 1)):
        _uint(value[key], maximum, key)
    if value['mode'] != 1 or not value['resource'] or not value['revision']:
        raise ValueError('Invalid synthesis service identity')
    _request_id(value['request_id'])


def _profile(value):
    fields = {'result_resource', 'main_base_level', 'sub_base_level', 'min_loss', 'loss_span'}
    if type(value) is not dict or set(value) != fields:
        raise ValueError('Invalid synthesis verified profile')
    for key in fields:
        _uint(value[key], 255 if key in ('min_loss', 'loss_span') else 65535, key)
        if value[key] == 0:
            raise ValueError('Unsupported zero synthesis profile value')


def _snapshot(lifecycle):
    if type(lifecycle) is not PetLifecycle:
        raise ValueError('Synthesis requires an actual PetLifecycle')
    return lifecycle.snapshot()


def _ordinary(record):
    projection = record['projection']
    view = projection['view']
    return (projection['stats_current'] is True and projection['provenance'] == 'packet'
            and projection['revision'] == 0 and view['storage'] == 1
            # record101 is opened capacity, not occupied item count (T273).
            and type(view['equipment_slots']) is int and 0 <= view['equipment_slots'] <= 3
            and not any(view['equipment_items'])
            and not any(view['equipment_durations']))


class PetSynthesisIntent:
    """One continuous owner stream. Confirmed means the bounded visible result.

    Ordinary server order is main effect, sub effect, success-only new 67,
    absolute BE, complete A3. The outcome is never guessed from partial effects.
    All owner events and BE/A3 must be observed. Other asset changes, NPC loss or
    entry replacement must be handled by the adapter before any confirmation.
    """
    def __init__(self, request_id, main_slot, sub_slot, lifecycle, *, expected_main,
                 expected_sub, service, expected_service, profile, fee, gold, sequence):
        _request_id(request_id)
        _service(service)
        _service(expected_service)
        _profile(profile)
        if not strict_equal(service, expected_service):
            raise ValueError('Synthesis service changed')
        payload = synthesis_execute_request(service['npc'], service['tax_ratio_raw'], main_slot, sub_slot)
        for value, maximum, name in ((fee, 0xffffffff, 'fee'), (gold, 0xffffffff, 'gold'),
                                     (sequence, 2 ** 53 - 1, 'receive floor')):
            _uint(value, maximum, name)
        initial = _snapshot(lifecycle)
        _uint(initial['epoch'], 2 ** 53 - 1, 'epoch')
        if (initial['retired'] or initial['last_sequence'] is None
                or sequence < initial['last_sequence'] or fee > gold):
            raise ValueError('Synthesis entry, receive floor or balance conflict')
        keys = [f'1:{main_slot}', f'1:{sub_slot}']
        sources = [initial['records'].get(key) for key in keys]
        for role, source, expected in zip(('main', 'sub'), sources, (expected_main, expected_sub)):
            if (source is None or not strict_equal(source, expected) or not _ordinary(source)
                    or source['projection']['view']['variant'] != 0
                    or source['projection']['view']['level'] < profile[role + '_base_level']):
                raise ValueError('Synthesis requires unchanged complete ordinary living sources')
        if sources[0]['projection']['view']['sex'] == sources[1]['projection']['view']['sex']:
            raise ValueError('Ordinary synthesis requires different sexes')
        self._payload = payload
        self._public = dict(kind='pet_synthesis', request_id=request_id, epoch=initial['epoch'],
            main_slot=main_slot, sub_slot=sub_slot, main_generation=sources[0]['generation'],
            sub_generation=sources[1]['generation'], npc=service['npc'], resource=service['resource'],
            tax_ratio_raw=service['tax_ratio_raw'], service_request_id=service['request_id'],
            service_revision=service['revision'], profile=copy.deepcopy(profile), fee=fee, gold_before=gold)
        self._keys, self._sources = keys, sources
        self._initial, self._last = initial, initial
        self._sequence, self._gold = sequence, gold
        self._effects, self._new = [], None
        self._gold_observed = False
        self._state = self._result = None

    @property
    def payload(self):
        return self._payload

    def public(self):
        """Frozen preimage metadata; no locally predicted assets or outcome."""
        return copy.deepcopy(self._public)

    def evidence(self):
        """Observed result/effects only; not proof of permanent serial or save."""
        return copy.deepcopy(dict(status=self._state, result=self._result,
            source_effects=self._effects, new_pet=self._new, gold_observed=self._gold_observed))

    def _failure_losses(self, effects):
        profile = self._public['profile']
        losses = set(range(profile['min_loss'], profile['min_loss'] + profile['loss_span']))
        for role, source, effect in zip(('main', 'sub'), self._sources, effects):
            old = source['projection']['view']
            base = profile[role + '_base_level']
            if effect['kind'] == 'removed':
                losses = {loss for loss in losses if old['level'] - loss < max(1, base)}
            else:
                new = effect['record']['projection']['view']
                losses = {loss for loss in losses if old['level'] - loss == new['level']
                          and new['level'] >= base and new['level'] > 0}
        return losses

    def observe(self, body, before, after, epoch, sequence, *, gold_before, gold_after):
        """Replay actual applied owner transitions; malformed inputs are atomic.

        BE and A3 leave the lifecycle unchanged. Old epoch/sequence is ignored.
        Tax rejection is terminal only with zero observed effects and no debit.
        """
        if self._state is not None:
            return self._state
        _uint(epoch, 2 ** 53 - 1, 'epoch')
        _uint(sequence, 2 ** 53 - 1, 'sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _uint(gold_before, 0xffffffff, 'gold before')
        _uint(gold_after, 0xffffffff, 'gold after')
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch or pre['last_sequence'] is None
                or pre['last_sequence'] >= sequence or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid synthesis lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid synthesis observation packet')
        body = bytes(body)
        opcode = body[0]
        parsed = None
        if opcode in (0xbe, 0xa3):
            if pre != post:
                raise ValueError('Synthesis BE/A3 cannot change lifecycle')
            if opcode == 0xbe and gold_update(body) != gold_after:
                raise ValueError('Synthesis BE does not match actual balance')
            if opcode == 0xa3:
                parsed = parse_synthesis_execution_result(body)
        else:
            replay = copy.copy(before)
            replay.apply(body, epoch, sequence)
            if replay.snapshot() != post:
                raise ValueError('Synthesis packet does not match applied lifecycle')
        effects, new = copy.deepcopy(self._effects), self._new
        observed, result, state = self._gold_observed, self._result, None
        if pre != self._last or gold_before != self._gold:
            state = 'conflict'
        elif opcode == 0xbe:
            expected = self._public['gold_before'] - self._public['fee']
            if gold_after == expected:
                # Assets precede the debit in the proved ordinary path.
                if len(effects) != 2 or (new is None and not self._failure_losses(effects)):
                    state = 'conflict'
                else:
                    observed = True
            elif gold_after != self._public['gold_before'] or observed:
                state = 'conflict'
        elif gold_after != gold_before:
            state = 'conflict'
        elif opcode == 0xa3:
            result = parsed
            if parsed['outcome'] == 'tax_rejected':
                state = ('rejected' if not effects and new is None and not observed
                         and gold_after == self._public['gold_before'] else 'conflict')
            elif not observed or len(effects) != 2 or parsed['skill_experience'] > 9999:
                state = 'conflict'
            elif parsed['outcome'] == 'success':
                state = ('confirmed' if new is not None
                         and parsed['result_resource'] == self._public['profile']['result_resource']
                         and parsed['slot'] == new['projection']['view']['slot'] else 'conflict')
            else:
                state = ('confirmed' if new is None and self._failure_losses(effects)
                         and parsed['slot'] == self._public['main_slot'] else 'conflict')
        elif observed:
            state = 'conflict'
        elif opcode in (0x91, 0x67):
            if len(effects) < 2:
                key, source = self._keys[len(effects)], self._sources[len(effects)]
                actual = post['records'].get(key)
                if opcode == 0x91 and body[1] == int(key[2:]):
                    effects.append(dict(kind='removed', slot=body[1]))
                elif opcode == 0x67 and actual is not None and _ordinary(actual):
                    old, view = source['projection']['view'], actual['projection']['view']
                    if (view['variant'] == 1 and view['resource'] == old['resource']
                            and view['sex'] == old['sex'] and view['name'] == old['name']
                            and view['stats'][10:12] == [0, 0]):
                        effects.append(dict(kind='failed_record', slot=view['slot'], record=actual))
                    else:
                        state = 'conflict'
                else:
                    state = 'conflict'
                # Exactly this source may change; non-targets stay frozen.
                if ({k: v for k, v in pre['records'].items() if k != key}
                        != {k: v for k, v in post['records'].items() if k != key}
                        or pre['retired'] != post['retired']):
                    state = 'conflict'
                if state is None and any(e['kind'] != 'removed' for e in effects) and not self._failure_losses(effects):
                    state = 'conflict'
            elif opcode == 0x67 and new is None and all(e['kind'] == 'removed' for e in effects):
                key = f'{body[1]}:{body[2]}'
                actual = post['records'].get(key)
                if (actual is None or key in pre['records'] or not _ordinary(actual)
                        or actual['projection']['view']['variant'] != 0
                        or actual['projection']['view']['resource'] != self._public['profile']['result_resource']
                        or {k: v for k, v in post['records'].items() if k != key} != pre['records']
                        or pre['retired'] != post['retired']):
                    state = 'conflict'
                else:
                    new = actual
            else:
                state = 'conflict'
        else:
            state = 'conflict'  # Unknown owner events cannot strengthen attribution.
        self._last, self._sequence, self._gold = post, sequence, gold_after
        self._effects, self._new = effects, new
        self._gold_observed, self._result, self._state = observed, result, state
        return state

    def finish_unconfirmed(self):
        """Latch uncertainty; future entry snapshots never repair the old result."""
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state

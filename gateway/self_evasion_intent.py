"""Pure character self timed-effect evidence; no transport, timers or world writes.

The session supplies an internal verified cost/effect profile and observations
strictly after its actual send barrier. Snapshot recovery cannot complete this
old receipt. HP is unrelated; success needs MP, matching 99 and effect-start45.
"""
from copy import deepcopy


def integer(value, low, high):
    return type(value) is int and low <= value <= high


class SelfEffect:
    def __init__(self, request_id, entity_id, barrier, *, mp, cost, effect, max_mp,
                 skill, level, kind='self_effect'):
        from self_effect_candidates import original_profile
        if (original_profile(skill, level) is None
                or kind not in ('self_effect', 'self_evasion')
                or kind == 'self_evasion' and (skill, level) != (1, 1)):
            raise ValueError('Invalid self effect skill')
        self.skill, self.level, self.kind = skill, level, kind
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)
                or not integer(entity_id, 0, 1023) or not integer(barrier, 0, 2**63-1)
                or not integer(mp, 0, 65535) or not integer(cost, 1, 65535)
                or cost > mp or not integer(effect, 1, 255)
                or not integer(max_mp, 0, 65535) or mp > max_mp):
            raise ValueError('Invalid self evasion intent')
        self.request_id = request_id
        self.entity_id = entity_id
        self.barrier = barrier
        self.mp = mp
        self.last_authoritative_mp = mp
        self.max_mp = max_mp
        self.mp_evidence = None
        self.cost = cost
        self.effect = effect
        self.status = 'pending'
        self.mp_observed = False
        self.success_observed = False
        self.effect_observed = False
        self.raw_result = None

    def public(self):
        result = dict(kind=self.kind, request_id=self.request_id, skill=self.skill, level=self.level,
            target='self', status=self.status, expected=dict(mp=self.mp, cost=self.cost, effect=self.effect),
            mp_observed=self.mp_observed, success_observed=self.success_observed, effect_observed=self.effect_observed)
        if self.raw_result is not None:
            result['raw_result'] = self.raw_result
        return deepcopy(result)

    def _accept(self, sequence):
        if self.status != 'pending':
            return False
        if not integer(sequence, 0, 2**63-1):
            raise ValueError('Invalid receive sequence')
        return sequence > self.barrier

    def _result(self):
        if self.status == 'pending' and self.mp_observed and self.success_observed and self.effect_observed:
            self.status = 'confirmed'
        return None if self.status == 'pending' else self.status

    def observe_stats(self, values, sequence):
        if not self._accept(sequence):
            return self._result()
        if type(values) is not dict or any(not integer(k, 0, 13) or not integer(v, 0, 65535) for k, v in values.items()):
            raise ValueError('Invalid own stats')
        if 13 in values and values[13] != self.max_mp:
            self.status = 'conflict'
            return self._result()
        if 11 in values:
            value = values[11]
            previous = self.last_authoritative_mp
            if value > self.max_mp:
                self.status = 'conflict'
            elif value >= previous:
                # Absolute updates have no reason/transaction ID. Increases are
                # authoritative state, never evidence of a skill debit.
                self.last_authoritative_mp = value
            elif not self.mp_observed and previous - value == self.cost:
                self.mp_observed = True
                self.mp_evidence = dict(before=previous, after=value, sequence=sequence)
                self.last_authoritative_mp = value
            else:
                # Never infer a debit from net change or accept a second debit.
                self.status = 'conflict'
        return self._result()

    def observe_alarm(self, alarm, sequence):
        if not self._accept(sequence):
            return self._result()
        bounds = dict(caster_kind=(0,3), target_kind=(0,4), target_id=(0,1023), skill=(1,31), raw_result=(0,255))
        if type(alarm) is not dict or any(not integer(alarm.get(k), *b) for k, b in bounds.items()):
            raise ValueError('Invalid skill alarm')
        if (alarm['caster_kind'],alarm['target_kind'],alarm['target_id'],alarm['skill']) != (3,3,self.entity_id,self.skill):
            return None
        self.raw_result = alarm['raw_result']
        if self.raw_result == 1:
            self.success_observed = True
        else:
            # No fixed evasion rejection profile has yet been established.
            # Unknown replies never imply a refund, safe retry or no effect.
            self.status = 'conflict' if self.success_observed or self.mp_observed or self.effect_observed else 'unconfirmed'
        return self._result()

    def observe_effect(self, event, sequence):
        if not self._accept(sequence):
            return self._result()
        if (type(event) is not dict or set(event) != {'kind','entity','action','effects'}
                or not integer(event['kind'],0,255) or not integer(event['entity'],0,65535)
                or not integer(event['action'],0,255) or type(event['effects']) is not list
                or len(event['effects']) > 255
                or any(type(row) is not dict or set(row) != {'skill','effect'}
                    or not integer(row['skill'],0,255) or not integer(row['effect'],0,255) for row in event['effects'])):
            raise ValueError('Invalid effect delta')
        if event['kind'] != 3 or event['entity'] != self.entity_id:
            return None
        if event['action'] not in (0,1):
            self.status = 'conflict'
        elif event['action'] == 0:
            # Original client applies same-slot rows in order. A later different
            # skill in this same frame cannot establish our expected effect.
            slots = {r['effect']:r['skill'] for r in event['effects']}
            if self.effect in slots:
                if slots[self.effect] == self.skill:
                    self.effect_observed = True
                else:
                    self.status = 'conflict'
        return self._result()

    def finish(self, status):
        if self.status == 'pending':
            if status not in ('unconfirmed','conflict'):
                raise ValueError('Invalid terminal status')
            self.status = status
        return self.status


class SelfEvasion(SelfEffect):
    """Compatibility entry for the original fixed skill1/level1 pure model."""
    def __init__(self, request_id, entity_id, barrier, *, mp, cost, effect, max_mp):
        super().__init__(request_id, entity_id, barrier, mp=mp, cost=cost,
                         effect=effect, max_mp=max_mp, skill=1, level=1,
                         kind='self_evasion')

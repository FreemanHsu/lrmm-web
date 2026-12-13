"""Pure evidence windows for audited ordinary single-row purchases.

T091/T092 establish the ordinary non-stacking item; T090 observed base100 /
tax100. This is neither a general shop price calculation nor a transaction ACK.
The caller must provide a complete 68-based pocket, serialize economic actions,
and guard the same client/world/epoch. Only parsed 85 and BE events belong here;
new-epoch snapshots must never complete an old operation. No world/transport writes.
"""
import copy
import re


_BOUNDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
           'option_level': 255, 'duration': 4294967295, 'synergy': 255,
           'synergy_level': 255}
_STABLE = ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level')
_ORDINARY = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _pocket(value):
    """Validate a sparse complete pocket without normalizing key aliases."""
    if not isinstance(value, dict):
        raise ValueError('Invalid purchase pocket')
    for key, record in value.items():
        if (type(key) is not str or not isinstance(record, dict)
                or set(record) != set(_BOUNDS)
                or any(not _integer(record[field], 0, bound)
                       for field, bound in _BOUNDS.items())
                or key != str(record['slot'])):
            raise ValueError('Invalid purchase pocket record')
    return value


def _ordinary(record):
    return (record['item'] == 806 and record['count'] == 1
            and all(record[field] == 0 for field in _ORDINARY))


class _PurchaseEvidence:
    """Share post-send gold evidence and terminal latching across purchase windows.

    Wire packets carry no request ID. This is an isolated operation's observed
    postcondition, not proof of transaction identity or durable SQL serials.
    Every terminal state is latched even against late malformed observations.
    """

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid purchase receive sequence')
        return seq > self._barrier

    def _result(self):
        if self._inventory_observed and self._gold_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_gold(self, value, seq):
        """Observe a parsed absolute BE, never change the actual balance."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not _integer(value, 0, 4294967295):
            raise ValueError('Invalid purchase gold observation')
        self._gold_received = True
        if value == self._gold_before and self._total_price != 0:
            # A later reversal invalidates partial debit evidence. Ordinary
            # unchanged BE before any debit is only receipt, never rejection.
            if self._gold_observed:
                return self.finish('conflict')
            return None
        if value != self._gold_before - self._total_price:
            return self.finish('conflict')
        # An approved zero-price purchase still needs an actual post-barrier BE. Its
        # unchanged value alone can also mean failure; exact 85 remains required.
        self._gold_observed = True
        return self._result()

    def finish(self, status):
        """Close an incomplete operation; no external success or rejection."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid purchase finish status')
        self._state = status
        return self._state


class BuyOne806(_PurchaseEvidence):
    """Legacy 806 window: preserve its public shape and observed empty-slot rule."""

    def __init__(self, request_id, pocket, gold, rx_seq):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid purchase request ID')
        _pocket(pocket)
        if len(pocket) >= 80:
            raise ValueError('Purchase requires an empty pocket slot')
        if any(record['item'] == 806 and not _ordinary(record)
               for record in pocket.values()):
            raise ValueError('Invalid existing ordinary 806')
        if not _integer(gold, 100, 4294967295):
            raise ValueError('Invalid purchase gold baseline')
        if not _integer(rx_seq, 0):
            raise ValueError('Invalid purchase sequence barrier')
        self._request_id = copy.deepcopy(request_id)
        self._before = copy.deepcopy(pocket)
        self._gold_before = gold
        self._total_price = 100
        self._barrier = rx_seq
        self._state = 'pending'
        self._inventory_observed = False
        self._gold_observed = False
        self._gold_received = False
        self._slot = None

    def public(self):
        return copy.deepcopy({
            'kind': 'shop_buy_one', 'request_id': self._request_id,
            'item': 806, 'quantity': 1, 'total_price': 100,
            'gold_before': self._gold_before,
            'expected_gold_after': self._gold_before - 100,
            'inventory_observed': self._inventory_observed,
            'gold_observed': self._gold_observed,
            'gold_received': self._gold_received,
            'slot': self._slot, 'status': self._state})

    def observe_inventory(self, pocket, slot, seq):
        """Observe the full current pocket after applying one parsed 85."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        _pocket(pocket)
        if not _integer(slot, 0, 79):
            raise ValueError('Invalid purchase update slot')
        # Old duration can elapse naturally; all other old record fields stay.
        if any(key not in pocket or any(pocket[key][field] != record[field]
                                       for field in _STABLE)
               for key, record in self._before.items()):
            return self.finish('conflict')
        added = set(pocket) - set(self._before)
        if len(added) > 1:
            return self.finish('conflict')
        if not added:
            return self.finish('conflict') if self._inventory_observed else None
        key = next(iter(added))
        record = pocket[key]
        if (not _ordinary(record)
                or self._inventory_observed and record['slot'] != self._slot):
            return self.finish('conflict')
        # A new record elsewhere in a supplied snapshot is not this 85's proof.
        if record['slot'] == slot:
            self._inventory_observed = True
            self._slot = slot
        return self._result()


def _profile(value):
    """Validate the trusted caller's ordinary-generation contract, not its origin.

    HTTP must never supply this profile. Approval/evidence belongs to the
    provider; a syntactically valid dictionary does not grant purchase access.
    """
    if (not isinstance(value, dict)
            or type(value.get('profile_id')) is not str
            or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value['profile_id']) is None
            or not _integer(value.get('item'), 1, 65535)
            or not _integer(value.get('max_count'), 1, 65535)
            or value.get('generation') != 'ordinary-zero-v1'
            or not isinstance(value.get('expected_new_fields'), dict)
            or set(value['expected_new_fields']) != set(_ORDINARY)
            or any(type(field) is not int or field != 0
                   for field in value['expected_new_fields'].values())):
        raise ValueError('Invalid ordinary purchase profile')
    # Metadata, when supplied, must agree with the approved zero-generation
    # contract. Other item types require approval in the provider, not here.
    if 'type' in value and (not _integer(value['type'], 0, 255) or value['type'] == 60):
        raise ValueError('Unsupported ordinary purchase type')
    for field in ('duration', 'duration_type', 'make_synergy_type', 'make_synergy_level'):
        if field in value and (type(value[field]) is not int or value[field] != 0):
            raise ValueError('Unsupported ordinary purchase generation')
    if 'raw_max_count' in value:
        raw = value['raw_max_count']
        if not _integer(raw, 0, 65535) or max(1, raw) != value['max_count']:
            raise ValueError('Invalid ordinary purchase stack limit')
    return copy.deepcopy(value)


def purchase_quote(profile, quantity, unit_price, gold):
    """Validate tax100's already selected integer unit price, without I/O.

    Tax/catalog identity and capacity remain caller checks. A successful quote
    is neither an inventory reservation nor evidence of a purchase.
    """
    profile = _profile(profile)
    if not _integer(quantity, 1, profile['max_count']):
        raise ValueError('Invalid purchase quantity')
    # The ring's approval covers only its single-unit zero quote at merchant 90.
    # 311/319 retain their existing positive and zero quote policies.
    if profile['item'] == 170:
        if (profile['profile_id'] != 'ordinary-170-v1' or profile['max_count'] != 1
                or not _integer(unit_price, 0, 0)):
            raise ValueError('Invalid travel ring quote')
    elif not _integer(unit_price, 0 if profile['item'] in (311,319) else 1, 4294967295):
        raise ValueError('Invalid purchase unit price')
    if not _integer(gold, 0, 4294967295):
        raise ValueError('Invalid purchase gold baseline')
    total = quantity * unit_price
    if total > 4294967295:
        raise ValueError('Purchase price overflow')
    if total > gold:
        raise ValueError('Insufficient purchase gold')
    return {'item': profile['item'], 'profile_id': profile['profile_id'],
            'quantity': quantity, 'unit_price': unit_price, 'total_price': total,
            'affordable_max': (profile['max_count'] if unit_price == 0 else
                               min(profile['max_count'], gold // unit_price,
                                   4294967295 // unit_price))}


class OrdinaryPurchase(_PurchaseEvidence):
    """Strict single-row purchase using a caller-approved ordinary profile.

    Only current-owner parsed 85/BE events may be observed. The caller owns
    serialization, catalog/tax validation, epoch guards and recovery. Never
    feed full snapshots as synthetic 85/BE acknowledgements.
    """

    def __init__(self, request_id, pocket, gold, rx_seq, *, profile, quantity, unit_price):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid purchase request ID')
        _pocket(pocket)
        if not _integer(rx_seq, 0):
            raise ValueError('Invalid purchase sequence barrier')
        self._profile = _profile(profile)
        self._quote = purchase_quote(self._profile, quantity, unit_price, gold)
        item, limit = self._profile['item'], self._profile['max_count']
        # Non-stacking AddMyPocketItem uses the first empty slot regardless of
        # existing same-ID options (T798 080a4054 -> 080a40df). Only stacks can
        # merge, so their existing records still require ordinary zero fields.
        for record in pocket.values():
            if record['item'] == item and (
                    not 1 <= record['count'] <= limit
                    or limit > 1 and any(record[field] != 0 for field in _ORDINARY)):
                raise ValueError('Invalid existing ordinary purchase item')
        target = next((slot for slot in range(80)
                       if str(slot) in pocket and pocket[str(slot)]['item'] == item
                       and pocket[str(slot)]['count'] + quantity <= limit), None)
        if target is None:
            target = next((slot for slot in range(80) if str(slot) not in pocket), None)
        if target is None:
            raise ValueError('Insufficient purchase capacity')
        self._target = target
        self._before = copy.deepcopy(pocket)
        self._after = copy.deepcopy(pocket)
        if str(target) in pocket:
            self._after[str(target)]['count'] += quantity
        else:
            self._after[str(target)] = {'slot': target, 'item': item, 'count': quantity,
                                       **self._profile['expected_new_fields']}
        self._request_id = request_id
        self._gold_before = gold
        self._total_price = self._quote['total_price']
        self._barrier = rx_seq
        self._state = 'pending'
        self._inventory_observed = False
        self._gold_observed = False
        self._gold_received = False
        self._slot = None

    def public(self):
        return copy.deepcopy({
            'kind': 'shop_purchase', 'request_id': self._request_id,
            **{field: self._quote[field] for field in
               ('item', 'quantity', 'unit_price', 'total_price', 'profile_id')},
            'gold_before': self._gold_before,
            'expected_gold_after': self._gold_before - self._total_price,
            'inventory_observed': self._inventory_observed,
            'gold_observed': self._gold_observed,
            'gold_received': self._gold_received,
            'slot': self._slot, 'status': self._state})

    def _matches(self, pocket, expected):
        if pocket.keys() != expected.keys():
            return False
        for key, record in expected.items():
            fields = (_BOUNDS if record['item'] == self._profile['item'] else _STABLE)
            # Existing non-stacking equipment is untouched by this purchase.
            # Its duration may elapse, but every stable field must survive.
            # The newly added record and all stack rules remain exact.
            if self._profile['max_count'] == 1 and key in self._before:
                fields = _STABLE
                if (record['item'] == self._profile['item']
                        and pocket[key]['duration'] > self._before[key]['duration']):
                    return False
            if any(pocket[key][field] != record[field] for field in fields):
                return False
        return True

    def observe_inventory(self, pocket, slot, seq):
        """Require the entire current pocket after a real ordinary 85 delta."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        _pocket(pocket)
        if not _integer(slot, 0, 79):
            raise ValueError('Invalid purchase update slot')
        if self._matches(pocket, self._before):
            return self.finish('conflict') if self._inventory_observed else None
        if not self._matches(pocket, self._after):
            return self.finish('conflict')
        if slot == self._target:
            self._inventory_observed = True
            self._slot = slot
        return self._result()

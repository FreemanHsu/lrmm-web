"""A local write barrier for ordinary synthesis. No transport or automatic recovery."""
from copy import deepcopy
from hashlib import sha256
import json
import re

from durable_json_store import AtomicJSONStore
from pet_summon_session import strict_equal


UNSETTLED = ('pending', 'unconfirmed', 'conflict')
NOTICE = '上次合成结果待核，已暂停资产操作。请核对两只宠物、金币与技巧，不要重复提交。'


def require(ok):
    if not ok:
        raise ValueError('合成记录不完整，请保留原记录并核对。')


def number(value, upper):
    return type(value) is int and 0 <= value <= upper


def owner(bridge):
    selected = bridge.client.character
    player = bridge.world['player']
    key = [selected['slot'], selected['name'], selected['type']]
    require(number(key[0], 2) and type(key[1]) is str and key[1] and number(key[2], 255)
            and strict_equal(key[1:], [player['name'], player['type']]))
    return key


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(encoded.encode('ascii')).hexdigest()


def validate(data):
    require(type(data) is dict and set(data) == {'slots', 'ids', 'checksum'})
    slots, ids = data['slots'], data['ids']
    require(type(slots) is dict and slots and set(slots) <= {'0', '1', '2'}
            and type(ids) is list and all(type(i) is str and re.fullmatch('[a-f0-9]{64}', i) for i in ids)
            and len(ids) == len(set(ids)) and data['checksum'] == digest([slots, ids]))
    for slot, row in slots.items():
        require(type(row) is dict and set(row) == {'owner', 'entry', 'intent', 'assets', 'pets', 'receipt'})
        who, intent, image, receipt = (row[k] for k in ('owner', 'intent', 'assets', 'receipt'))
        require(type(who) is list and len(who) == 3 and number(who[0], 2) and str(who[0]) == slot
                and type(who[1]) is str and who[1] and number(who[2], 255)
                and number(row['entry'], 2**53-1) and type(intent) is dict and type(image) is dict
                and type(row['pets']) is dict and type(receipt) is dict)
        require(strict_equal(who[1:], [image['player']['name'], image['player']['type']])
                and type(intent['request_id']) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}', intent['request_id'])
                and digest(intent['request_id']) in ids and receipt['kind'] == 'pet_synthesis'
                and number(intent['epoch'], 2**53-1) and number(intent['expected_gold'], 0xffffffff)
                and number(intent['expected_fee'], intent['expected_gold'])
                and strict_equal(receipt['gold_before'], intent['expected_gold'])
                and strict_equal(receipt['fee'], intent['expected_fee'])
                and strict_equal(receipt['synthesis_techniques_before'], image['synthesis_techniques'])
                and intent['main_slot'] != intent['sub_slot'])
        for field in ('request_id', 'epoch', 'main_slot', 'sub_slot'):
            require(strict_equal(intent[field], receipt[field]))
        for role in ('main', 'sub'):
            index = intent[role+'_slot']
            require(number(index, 19) and strict_equal(intent['expected_'+role], row['pets'][f'1:{index}']))
        status = receipt['status']
        require(status in (*UNSETTLED, 'confirmed', 'rejected'))
        if status == 'confirmed':
            evidence = receipt['evidence']
            require(receipt['technique_growth_verified'] is True and evidence['status'] == 'confirmed'
                    and evidence['gold_observed'] is True and len(evidence['source_effects']) == 2
                    and (receipt['outcome'], evidence['result']['outcome']) in
                    (('success', 'success'), ('failure', 'random_failure')))
        elif status == 'rejected':
            require(receipt['outcome'] == 'tax_rejected' and receipt['evidence']['status'] == 'rejected')
    return data


class SynthesisJournal:
    """One checkpoint per selected slot, plus consumed request digests across entries."""
    def __init__(self, path):
        self.store = AtomicJSONStore(path, validate, max_bytes=1024*1024)
        data = self.store.value or {'slots': {}, 'ids': []}
        self.slots, self.ids = data['slots'], data['ids']
        self.failed = False
        self.active = None

    def _write(self, key, row, ids):
        slots = {**self.slots, key: row}
        try:
            self.store.write(dict(slots=slots, ids=ids, checksum=digest([slots, ids])))
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            self.failed = True
            raise ValueError(NOTICE) from None
        self.slots, self.ids = slots, ids

    def reserve(self, bridge, operation):
        who = owner(bridge)
        key = str(who[0])
        previous = self.slots.get(key)
        intent = operation['receipt']['intent']
        request = digest(intent['request_id'])
        require(not self.failed and self.active is None and request not in self.ids
                and (not previous or previous['receipt']['status'] not in UNSETTLED)
                and strict_equal(who, operation['owner']))
        row = dict(owner=who, entry=bridge.entry_generation, intent=deepcopy(intent),
                   assets=deepcopy(operation['assets']), pets=deepcopy(bridge.world['pets']),
                   receipt=deepcopy(operation['receipt']['result']))
        self._write(key, row, [*self.ids, request])
        self.active = operation

    def finish(self, operation):
        if self.active is not operation:
            return
        key = str(operation['owner'][0])
        try:
            row = {**self.slots[key], 'receipt': deepcopy(operation['receipt']['result'])}
            self._write(key, row, self.ids)
        finally:
            self.active = None

    def recovery(self, bridge):
        # A live reservation is handled by the existing pending operation gates.
        # After restart there is no in-memory writer. Never infer its outcome.
        if self.failed:
            return {'status': 'storage_error'}
        if not self.slots or self.active is not None:
            return None
        try:
            who = owner(bridge)
        except (AttributeError, KeyError, TypeError, ValueError):
            return {'status': 'unavailable'} if any(
                row['receipt']['status'] in UNSETTLED for row in self.slots.values()) else None
        row = self.slots.get(str(who[0]))
        if not row or row['receipt']['status'] not in UNSETTLED:
            return None
        if not strict_equal(who, row['owner']):
            return {'status': 'unavailable'}
        receipt = row['receipt']
        return dict(status='unknown', **{k: receipt[k] for k in ('main_slot','sub_slot','fee','gold_before')})

    def check_idle(self, bridge):
        if self.recovery(bridge):
            raise ValueError(NOTICE)

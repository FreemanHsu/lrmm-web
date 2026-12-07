"""Independent T519 pet records and dual wire evidence; no owner/world writes.

The adapter owns trusted eligibility, complete asset continuity, current owner,
NPC/session identity and the actual write barrier. Catalogs and reentry snapshots
cannot supply missing ACKs. Only new destination comparison excludes the four
T373/T530 packet-local time bytes; source identity remains exact.
"""
import copy
import hashlib
import re
import struct


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def decode_storage_pet(record_hex, *, expected_storage=None, expected_slot=None):
    """Decode an original pocket/storage record without rewriting any bytes.

    Fixed-width name bytes remain in record_hex, including bytes after NUL;
    name_hex is the exact pre-NUL name. Unknown fields have no invented meaning.
    """
    if type(record_hex) is not str or re.fullmatch(r'[0-9a-f]{240}', record_hex) is None:
        raise ValueError('Invalid storage pet record hex')
    b = bytes.fromhex(record_hex)
    if not ((b[0] == 1 and b[1] < 20) or (b[0] == 2 and b[1] < 60)):
        raise ValueError('Invalid storage pet address')
    if expected_storage is not None and (
            not _integer(expected_storage, 1, 2) or b[0] != expected_storage):
        raise ValueError('Unexpected storage pet domain')
    if expected_slot is not None and (
            not _integer(expected_slot, 0, 19 if b[0] == 1 else 59)
            or b[1] != expected_slot):
        raise ValueError('Unexpected storage pet slot')
    raw_name = b[4:29].split(b'\0', 1)[0]
    try:
        name, valid = raw_name.decode('gb18030', errors='strict'), True
    except UnicodeDecodeError:
        name, valid = None, False
    return {'storage': b[0], 'slot': b[1], 'resource': int.from_bytes(b[2:4], 'little'),
            'name': name, 'name_hex': raw_name.hex(), 'name_text_valid': valid,
            'level': int.from_bytes(b[35:37], 'little'), 'sex': b[29], 'variant': b[30],
            'record91': b[91], 'stats': list(struct.unpack_from('<14H', b, 62)),
            'budget': b[61], 'synergy': b[100], 'equipment_slots': b[101],
            'equipment_items': [int.from_bytes(b[i:i+2], 'little') for i in (102, 108, 114)],
            'equipment_durations': [int.from_bytes(b[i:i+4], 'little') for i in (104, 110, 116)],
            'record_hex': record_hex, 'raw_hash': hashlib.sha256(b).hexdigest()}


def matches_transfer_record(source_hex, destination_hex, *, readdress=False):
    """Compare valid transfer records, excluding only packet-local bytes 96..99.

    Source identity/cache gates must not use this comparison. Callers opting into
    readdress must separately enforce the actual destination domain and slot.
    Both original records and their hashes remain untouched.
    """
    if type(readdress) is not bool:
        raise ValueError('Invalid storage pet readdress flag')
    decode_storage_pet(source_hex)
    decode_storage_pet(destination_hex)
    start = 4 if readdress else 0
    return (source_hex[start:192] == destination_hex[start:192]
            and source_hex[200:] == destination_hex[200:])


def matches_summary(record, summary):
    """Compare only evidenced detail/catalog fields; malformed inputs mismatch.

    raw53/raw54 are deliberately neither synthesized nor verified here. An
    F80701 source-address record is not a storage detail, even if slots coincide.
    """
    if not isinstance(record, dict) or not isinstance(summary, dict):
        return False
    try:
        decoded = decode_storage_pet(record.get('record_hex'), expected_storage=2)
    except ValueError:
        return False
    # Reject a modified decoded projection (including bool/int substitutions).
    if set(record) != set(decoded) or any(
            type(record[k]) is not type(v) or record[k] != v for k, v in decoded.items()):
        return False
    if any(type(value) is not int for key in ('stats', 'equipment_items', 'equipment_durations')
           for value in record[key]):
        return False
    for key, bound in (('slot', 59), ('resource', 65535), ('level', 65535),
                       ('sex', 255), ('variant', 255), ('raw52', 255)):
        if not _integer(summary.get(key), 0, bound):
            return False
        if summary[key] != decoded['record91' if key == 'raw52' else key]:
            return False
    return type(summary.get('name_hex')) is str and summary['name_hex'] == decoded['name_hex']


class StoragePetTransfer:
    """Latch exact source/destination evidence for one ordinary pet transfer.

    Malformed observations raise ValueError atomically. Valid unexpected changes
    conflict; unknown refusal codes remain unconfirmed. Both domains share a
    monotonic receive sequence; stale/duplicate packets and terminal calls cannot
    add evidence. This model cannot verify the adapter's full asset continuity.
    """

    def __init__(self, request_id, direction, source_slot, source_record_hex,
                 pocket_records, stored_slots, capacity, barrier):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None
                or type(direction) is not str or direction not in ('deposit', 'withdraw')):
            raise ValueError('Invalid storage pet transfer identity')
        if not _integer(capacity, 1, 60) or not _integer(barrier, 0):
            raise ValueError('Invalid storage pet capacity or barrier')
        if not isinstance(pocket_records, dict):
            raise ValueError('Invalid storage pet pocket records')
        for key, raw in pocket_records.items():
            record = decode_storage_pet(raw, expected_storage=1)
            if type(key) is not str or key != str(record['slot']):
                raise ValueError('Invalid storage pet pocket key')
        if (type(stored_slots) is not list
                or any(not _integer(slot, 0, 59) for slot in stored_slots)
                or len(set(stored_slots)) != len(stored_slots)):
            raise ValueError('Invalid storage pet stored slots')
        if not _integer(source_slot, 0, 19 if direction == 'deposit' else 59):
            raise ValueError('Invalid storage pet source slot')
        source = decode_storage_pet(source_record_hex,
                                    expected_storage=1 if direction == 'deposit' else 2,
                                    expected_slot=source_slot)
        if (source['equipment_slots'] != 0 or any(source['equipment_items'])
                or any(source['equipment_durations'])):
            raise ValueError('Storage pet transfer requires an unequipped source')
        if direction == 'deposit':
            if pocket_records.get(str(source_slot)) != source_record_hex:
                raise ValueError('Storage pet source record mismatch')
            if len(stored_slots) >= capacity:
                raise ValueError('Storage pet transfer requires warehouse capacity')
            target = next((slot for slot in range(60) if slot not in stored_slots), None)
        else:
            if source_slot not in stored_slots:
                raise ValueError('Storage pet source is absent')
            target = next((slot for slot in range(20) if str(slot) not in pocket_records), None)
        if target is None:
            raise ValueError('Storage pet transfer requires an empty destination')
        self._request_id, self._direction = request_id, direction
        self._source_slot, self._target_slot = source_slot, target
        self._source_record_hex = source_record_hex
        self._destination_record_hex = None
        self._last_sequence = barrier
        self._source_observed = self._destination_observed = False
        self._state, self._reason, self._raw_result = 'pending', None, None

    def public(self):
        return copy.deepcopy({'kind': 'storage_pet', 'request_id': self._request_id,
                'direction': self._direction, 'source_slot': self._source_slot,
                'target_slot': self._target_slot,
                'expected_source_record_hex': self._source_record_hex,
                'destination_record_hex': self._destination_record_hex,
                'source_observed': self._source_observed,
                'destination_observed': self._destination_observed,
                'raw_result': self._raw_result, 'status': self._state, 'reason': self._reason})

    def _new_event(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid storage pet receive sequence')
        return sequence > self._last_sequence

    def _close(self, status, reason):
        self._state, self._reason = status, reason
        return status

    def _result(self):
        if self._source_observed and self._destination_observed:
            return self._close('confirmed', None)
        return None

    def observe_storage(self, event, sequence):
        """Observe an attributed F8 pet update/remove/refusal, never a detail."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if not isinstance(event, dict) or not _integer(event.get('action'), 7, 7):
            raise ValueError('Invalid storage pet event')
        kind = event.get('kind')
        if kind == 'pet_refusal':
            if (set(event) != {'kind', 'action', 'mode', 'raw_result'}
                    or not _integer(event.get('mode'), 0, 255)
                    or not _integer(event.get('raw_result'), 0, 255)
                    or event['mode'] != event['raw_result']):
                raise ValueError('Invalid storage pet refusal')
            self._last_sequence, self._raw_result = sequence, event['raw_result']
            if self._source_observed or self._destination_observed:
                return self._close('conflict', 'refusal_after_partial_evidence')
            return self._close('rejected', 'server_refusal') if 2 <= self._raw_result <= 6 else self._close(
                'unconfirmed', 'unrecognized_pet_refusal')
        fields = {'kind', 'action', 'mode', 'slot'}
        if kind == 'pet_update':
            fields.add('record_hex')
            decode_storage_pet(event.get('record_hex'))
        if (kind not in ('pet_update', 'pet_remove') or set(event) != fields
                or not _integer(event.get('mode'), 1 if kind == 'pet_update' else 0,
                                1 if kind == 'pet_update' else 0)
                or not _integer(event.get('slot'), 0, 59)):
            raise ValueError('Invalid storage pet increment')
        self._last_sequence = sequence
        if self._direction == 'deposit':
            if (kind != 'pet_update' or event['slot'] != self._target_slot
                    or not matches_transfer_record(self._source_record_hex, event['record_hex'])):
                return self._close('conflict', 'storage_destination_mismatch')
            if not self._destination_observed:
                self._destination_record_hex = event['record_hex']
            self._destination_observed = True
        else:
            if kind != 'pet_remove' or event['slot'] != self._source_slot:
                return self._close('conflict', 'storage_source_mismatch')
            self._source_observed = True
        return self._result()

    def observe_owner(self, kind, slot, record_hex, sequence):
        """Only actual post-reduction 67 entry / 91 removal supplied by owner."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if type(kind) is not str or kind not in ('entry', 'remove') or not _integer(slot, 0, 19):
            raise ValueError('Invalid storage pet owner event')
        if kind == 'entry':
            record = decode_storage_pet(record_hex, expected_storage=1)
            if record['slot'] != slot:
                raise ValueError('Storage pet owner event address mismatch')
        elif record_hex is not None:
            raise ValueError('Storage pet removal must not contain a record')
        self._last_sequence = sequence
        if self._direction == 'deposit':
            if kind != 'remove' or slot != self._source_slot:
                return self._close('conflict', 'pocket_source_mismatch')
            self._source_observed = True
        else:
            if (kind != 'entry' or slot != self._target_slot
                    or not matches_transfer_record(self._source_record_hex, record_hex, readdress=True)):
                return self._close('conflict', 'pocket_destination_mismatch')
            if not self._destination_observed:
                self._destination_record_hex = record_hex
            self._destination_observed = True
        return self._result()

    def finish(self, status):
        """End uncertainty without manufacturing success, refusal or recovery."""
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid storage pet finish status')
        return self._close(status, 'incomplete_evidence' if status == 'unconfirmed'
                           else 'owner_continuity_conflict')

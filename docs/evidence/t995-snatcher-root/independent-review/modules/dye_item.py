"""Fixed ordinary hair dye codecs and same-session FC/85 observation.

The adapter owns request deduplication, economic locks, write guards, RX floor
and world/entry identity. Only actual post-write FC and 85 packets are evidence;
new 66/68 snapshots cannot complete an old intent. No transport or world writes.
"""
from copy import deepcopy

from dye_profiles import ordinary_dye

_POCKET_KEYS = frozenset(str(i) for i in range(80))


def _u16(value):
    return type(value) is int and 0 <= value <= 65535


def dye_use_request(source):
    """Original 84/source/character3, with no caller-selected color or quantity."""
    if type(source) is not int or not 0 <= source < 80:
        raise ValueError('Invalid inventory slot')
    return bytes((0x84, source, 3))


def character_color(body):
    """Parse the complete FC body for the owner's only supported channel."""
    if type(body) not in (bytes, bytearray) or len(body) != 4:
        raise ValueError('Invalid character color type or length')
    if body[0] != 0xFC or body[1] != 0:
        raise ValueError('Invalid character color opcode or channel')
    return {'channel': 0, 'color': int.from_bytes(body[2:4], 'little')}


class DyeItemUse:
    def __init__(self, request_id, source, item, *, color_before):
        dye_use_request(source)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)):
            raise ValueError('Invalid request ID')
        profile = ordinary_dye(item, source)
        if profile is None:
            raise ValueError('Expected a supported ordinary single hair dye')
        if not _u16(color_before):
            raise ValueError('Invalid previous character color')
        self._request_id = request_id
        self._source = source
        self._item = deepcopy(item)
        self._profile = profile
        self._color_before = color_before
        self._color = None
        self._consumed = False
        self._terminal = None

    @property
    def request_id(self):
        return self._request_id

    @property
    def source(self):
        return self._source

    def public(self):
        return deepcopy({
            'kind': 'use_dye', 'request_id': self.request_id,
            'source_slot': self.source, 'item': self._item,
            'profile_id': self._profile['profile_id'],
            'status': self._terminal or 'pending',
            'state_before': {'color': self._color_before},
            'expected_after': {'color': self._profile['color']},
            'observed': {'source': self._consumed, 'color': self._color},
        })

    def _source_state(self, pocket):
        # An explicit null, zero-count record or Python numeric alias is not
        # the authoritative removal representation (absent string-keyed slot).
        if str(self.source) not in pocket:
            return 'absent'
        current = pocket[str(self.source)]
        if ordinary_dye(current, self.source) is not None and current == self._item:
            return 'unchanged'
        return 'conflict'

    @staticmethod
    def _validate_pocket(pocket):
        if type(pocket) is not dict:
            raise ValueError('Expected a string-keyed pocket')
        for key in pocket:
            if type(key) is not str or key not in _POCKET_KEYS:
                raise ValueError('Invalid pocket slot key')

    def _result(self, source_state):
        if source_state == 'conflict' or (self._consumed and source_state != 'absent'):
            self._terminal = 'conflict'
        elif self._consumed and self._color is not None:
            self._terminal = 'confirmed'
        return self._terminal

    def observe(self, pocket, slot=None, full=False):
        """Observe a projected 85; full=True retires pending on recovery 68."""
        if self._terminal is not None:
            return self._terminal
        self._validate_pocket(pocket)
        if type(full) is not bool:
            raise ValueError('Invalid full snapshot flag')
        if slot is not None:
            dye_use_request(slot)
        if full:
            self._terminal = 'unconfirmed'
            return self._terminal
        source_state = self._source_state(pocket)
        if slot == self.source and source_state == 'absent':
            self._consumed = True
        return self._result(source_state)

    def observe_color(self, pocket, channel, color):
        if self._terminal is not None:
            return self._terminal
        self._validate_pocket(pocket)
        if type(channel) is not int or channel != 0 or not _u16(color):
            raise ValueError('Invalid character color observation')
        source_state = self._source_state(pocket)
        self._color = color
        if color != self._profile['color']:
            self._terminal = 'conflict'
            return self._terminal
        return self._result(source_state)

    def finish(self, status):
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Only unresolved terminal outcomes may be forced')
        if self._terminal is None:
            self._terminal = status
        return self._terminal

"""Bounded, passive per-connection native pet observations; never a sender.

Only a fresh first RX one-byte challenge is a known-plaintext anchor, not
cryptographic authentication. Non-allowlisted bodies and all TX stay opaque.
The existing protocol import loads its fixed public cipher table; this module
adds no file/network IO, connection, logging, or authentication initialization.
"""
import math

from protocol import Framer, TABLE
from entry import pet_entry
from pet_control import parse_pet_control

MAX_CHUNK = 65536
MAX_FRAMES = 20000
MAX_BODY_RECORDS = 4096
MAX_BODY_BYTES = 1024 * 1024


class NativeVitalsObserver:
    """Use once per connection. Returned dictionaries contain no decoder state."""

    def __init__(self):
        self._parsers = {direction: Framer() for direction in ('rx', 'tx')}
        self._directions = {direction: {'frames': 0, 'bytes': 0,
                            'finished': False, 'residual_bytes': 0}
                            for direction in ('rx', 'tx')}
        self._factor = None
        self._early_anchor = False
        self._stopped = False
        self._reason = None
        self._last_ms = None
        self._frames = 0
        self._body_records = 0
        self._body_bytes = 0

    def __repr__(self):
        return '<NativeVitalsObserver>'

    def _clear(self):
        self._factor = None
        for direction, parser in self._parsers.items():
            row = self._directions[direction]
            row['residual_bytes'] = max(row['residual_bytes'], len(parser.buffer))
            parser.buffer.clear()

    def _stop(self, reason):
        if self._stopped:
            return []
        self._stopped = True
        self._reason = reason
        self._clear()
        return [{'type': 'incomplete', 'reason': reason, 'at_ms': self._last_ms}]

    def _validate(self, direction, at_ms):
        if type(direction) is not str or direction not in self._directions:
            return 'invalid_direction'
        if type(at_ms) not in (int, float):
            return 'invalid_time'
        try:
            valid = math.isfinite(at_ms) and at_ms >= 0
        except (OverflowError, ValueError):
            valid = False
        if not valid:
            return 'invalid_time'
        if self._last_ms is not None and at_ms < self._last_ms:
            return 'time_reversed'
        self._last_ms = at_ms
        return None

    def _prefix(self, raw, count):
        # Never decrypt the entire unknown/authentication frame to inspect it.
        return bytes(raw[3+i] ^ TABLE[511-2*(i & 255)] ^
                     TABLE[2*raw[2]+1] ^ self._factor for i in range(count))

    def _observe(self, raw, at_ms, sequence):
        size = len(raw) - 3
        if not size:
            return []
        opcode = self._prefix(raw, 1)[0]
        if opcode not in (0xbc, 0xbd, 0x67):
            return []
        if opcode in (0xbc, 0xbd):
            if size < 2:
                return self._stop('malformed_pet_frame')
            actor = self._prefix(raw, 2)[1]
            # Other actor domains are outside this observer, not declared bad.
            if actor not in (0, 1, 2):
                return []
            if size != (31 if opcode == 0xbc else 5):
                return self._stop('malformed_pet_frame')
        else:
            if size != 121:
                return self._stop('malformed_pet_frame')
            _, storage, slot = self._prefix(raw, 3)
            if storage == 1 and slot < 20:
                return []
            if storage != 0 or slot >= 3:
                return self._stop('malformed_pet_frame')
        body = self._prefix(raw, size)
        try:
            parsed = pet_entry(body) if opcode == 0x67 else parse_pet_control(body)
            slot = parsed['slot'] if opcode == 0x67 else parsed['active_slot']
            base = {'direction': 'rx', 'sequence': sequence, 'at_ms': at_ms}
            event = dict(base, type='vitals', opcode=opcode, active_slot=slot,
                         data=body.hex())
            if opcode in (0xbc, 0x67):
                event['stats'] = list(parsed['stats'])
            if opcode == 0xbc:
                event['synergy'] = parsed['synergy']
            elif opcode == 0xbd:
                event.update(index=parsed['index'], value=parsed['value'])
            events = [event]
            if opcode == 0x67:
                # A separate binding event never rewrites prior, unattributed BCs.
                events.append(dict(base, type='identity', active_slot=slot,
                                   resource=parsed['resource'], name=parsed['name'],
                                   level=parsed['level']))
        except Exception:
            # No exception text or bytes can escape through the public result.
            return self._stop('malformed_pet_frame')
        if self._body_bytes + size > MAX_BODY_BYTES:
            return self._stop('body_byte_limit')
        self._body_records += 1
        self._body_bytes += size
        if self._body_records >= MAX_BODY_RECORDS:
            events += self._stop('body_record_limit')
        elif self._body_bytes >= MAX_BODY_BYTES:
            events += self._stop('body_byte_limit')
        return events

    def feed(self, direction, data, at_ms):
        """Observe a write-accepted chunk; this does not establish delivery.

        Invalid inputs stop observation once. Callers must continue forwarding;
        a failed observation must never authorize a write or force a disconnect.
        """
        if self._stopped:
            return []
        error = self._validate(direction, at_ms)
        if error:
            return self._stop(error)
        if type(data) is not bytes:
            return self._stop('invalid_chunk')
        if len(data) > MAX_CHUNK:
            return self._stop('chunk_limit')
        state = self._directions[direction]
        if state['finished']:
            return self._stop('data_after_finish')
        state['bytes'] += len(data)
        if direction == 'tx' and data and not self._early_anchor:
            return self._stop('tx_before_anchor')
        try:
            frames = self._parsers[direction].feed(data)
        except Exception:
            return self._stop('invalid_frame')
        events = []
        for raw in frames:
            state['frames'] += 1
            self._frames += 1
            size = len(raw) - 3
            events.append({'type': 'frame', 'direction': direction,
                           'sequence': state['frames'], 'bytes': size,
                           'at_ms': at_ms})
            if direction == 'rx':
                if not self._early_anchor:
                    if state['frames'] != 1 or size != 1:
                        events += self._stop('missing_early_anchor')
                    else:
                        self._factor = raw[3] ^ TABLE[511] ^ TABLE[2*raw[2]+1] ^ 0x65
                        self._early_anchor = True
                else:
                    events += self._observe(raw, at_ms, state['frames'])
            if not self._stopped and self._frames >= MAX_FRAMES:
                events += self._stop('frame_limit')
            if self._stopped:
                break
        return events

    def finish(self, direction, at_ms):
        """Finish one direction; no payload, key or partial bytes are returned."""
        error = self._validate(direction, at_ms)
        if error:
            return self._stop(error)
        state = self._directions[direction]
        if state['finished']:
            return []
        state['finished'] = True
        residual = len(self._parsers[direction].buffer)
        state['residual_bytes'] = max(state['residual_bytes'], residual)
        events = []
        if residual:
            events += self._stop('truncated_frame')
        elif direction == 'rx' and not self._early_anchor:
            events += self._stop('missing_early_anchor')
        if all(row['finished'] for row in self._directions.values()):
            self._clear()
        events.append({'type': 'finished', 'direction': direction,
                       'at_ms': at_ms, 'residual_bytes': state['residual_bytes']})
        return events

    def summary(self):
        return {'complete': self._early_anchor and not self._stopped and
                all(row['finished'] for row in self._directions.values()),
                'stopped': self._stopped, 'reason': self._reason,
                'early_anchor': self._early_anchor,
                'directions': {key: dict(value) for key, value in self._directions.items()},
                'frames': self._frames, 'body_records': self._body_records,
                'body_bytes': self._body_bytes,
                'scope': 'active_pet_bc_bd_67_only',
                'authentication_verified': False,
                'persistence': 'not_observed'}

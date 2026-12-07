"""Pure, partial 1707 EE state and explicit native counter primitives.

This is NOT a collision/navigation grid. Only channel0 secondary operations are
supported; complete entity lifecycles and player reactions remain outside scope.
Callers own resource provenance, entry identity, actual native call mapping and
once-per-receive-event delivery.
Identical bodies from different receives must each be applied; mode0 is additive.
No IO, resources, configuration, session state or research imports live here.
"""
from dataclasses import dataclass

# Native body limit, pinned to protocol.MAX_FRAME by unit test. Importing
# protocol would read cipher-table.json, violating this module's pure boundary.
MAX_REGION_BODY = 0x15de
MAX_REGION_RECORDS = (MAX_REGION_BODY - 4) // 4
_REGION_KEYS = ('label', 'xmin', 'xmax', 'ymin', 'ymax')
_INC = tuple(bytes((n + visits) & 255 for n in range(256)) for visits in range(256))
_DEC = tuple(bytes(max(0, n - visits) for n in range(256)) for visits in range(256))
PARTIAL_SCOPE = 'shared_primary_channel0_secondary_attributes_partial'
UNIMPLEMENTED = ('channel1_channel2_secondary_counters', 'npc_entity_lifecycle_mapping',
                 'post_update_player_reactions', 'complete_collision', 'region_sync_completion')
_NATIVE_KINDS = ('primary_in', 'primary_out', 'npc_place', 'channel0_switch',
                 'channel0_in', 'channel0_out')


def _integer(value, maximum, name, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Invalid ' + name)


@dataclass(frozen=True, slots=True)
class RegionRecord:
    label: int
    operation: int
    value: int
    opaque: int

    def __post_init__(self):
        for name in ('label', 'operation', 'value', 'opaque'):
            _integer(getattr(self, name), 255, name)

    @property
    def raw(self):
        return bytes((self.label, self.operation, self.value, self.opaque))


@dataclass(frozen=True, slots=True)
class RegionUpdate:
    mode: int
    count: int
    records: tuple[RegionRecord, ...]

    def __post_init__(self):
        _integer(self.mode, 255, 'mode')
        _integer(self.count, MAX_REGION_RECORDS, 'count')
        if type(self.records) is not tuple or len(self.records) != self.count:
            raise ValueError('Invalid record container/count')
        for record in self.records:
            if type(record) is not RegionRecord:
                raise ValueError('Invalid region record')
            record.__post_init__()

    @property
    def body(self):
        return bytes((0xee, self.mode)) + self.count.to_bytes(2, 'little') + b''.join(r.raw for r in self.records)

    @property
    def native_apply(self):
        return self.mode in (0, 1)

    @property
    def mode_reviewed(self):
        return self.mode in (0, 1, 2)

    @property
    def unknown_operation_indices(self):
        return tuple(i for i, r in enumerate(self.records) if r.operation not in (1, 2))

    @property
    def nonzero_opaque_indices(self):
        return tuple(i for i, r in enumerate(self.records) if r.opaque)


def parse_region_update(body):
    """Validate one complete decrypted body, retaining all four record bytes.

    Only exact bytes are accepted. Unknown modes use native clear semantics,
    unknown operations are no-ops, and nonzero opaque bytes are preserved.
    Diagnostics do not declare traffic/session synchronization complete.
    """
    if type(body) is not bytes or not 4 <= len(body) <= MAX_REGION_BODY or body[0] != 0xee:
        raise ValueError('Expected bounded complete EE body')
    count = int.from_bytes(body[2:4], 'little')
    if len(body) != 4 + 4 * count:
        raise ValueError('EE record count/length mismatch')
    return RegionUpdate(body[1], count, tuple(RegionRecord(*body[i:i+4]) for i in range(4, len(body), 4)))


@dataclass(frozen=True, slots=True)
class NativeCounterOperation:
    """One explicit native call, without packet/entity identity or deduplication.

    primary_in/out: value is a raw u8 mask (only low 1/2/4 bits act).
    npc_place: one actual placement's fixed-grid neighbourhood increment.
    channel0_switch: value is the raw u8 switch; no secondary reset/rescan.
    npc_place and channel0_in/out require value=0, not an amount or channel.
    """
    kind: str
    x: int
    y: int
    value: int = 0

    def __post_init__(self):
        if type(self.kind) is not str or self.kind not in _NATIVE_KINDS:
            raise ValueError('Unknown native counter primitive')
        _integer(self.x, 255, 'native x')
        _integer(self.y, 255, 'native y')
        _integer(self.value, 255, 'native value')
        if self.kind in ('npc_place', 'channel0_in', 'channel0_out') and self.value != 0:
            raise ValueError('Unused native value must be zero')


@dataclass(frozen=True, slots=True)
class RegionSnapshot:
    """Detached x-major partial state; primary names denote flag masks 1/2/4.

    channel0 is native cell+0 (switch), NOT primary_1 or a walkability boolean.
    secondary_0 is cell+2. The other two secondary channels are unimplemented.
    No flags/navflags or movement decision can be derived without the missing
    contributors. attributes retain raw unsigned16 values from initialization.
    """
    width: int
    height: int
    channel0: bytes
    primary_1: bytes
    primary_2: bytes
    primary_4: bytes
    attributes: tuple[int, ...]
    secondary_0: bytes
    scope: str = PARTIAL_SCOPE
    unimplemented: tuple[str, ...] = UNIMPLEMENTED


def _compile_visits(regions, height):
    """Compress equal per-cell visit multiplicities, without deduplicating them.

    Within ONE record, repeated writes of the same attribute are identical;
    increments compose modulo256 and decrements compose with a zero floor.
    Thus native ordered rectangle visits equal a transform by visit count.
    Record order is never changed. The original ordered regions remain stored.
    A sweep over at most 255 rectangles avoids packet_count*region_count*area
    Python iterations, including the full-grid repeated-rectangle case.
    """
    boundaries = {}
    for label, x0, x1, y0, y1 in regions:
        columns = boundaries.setdefault(label, {})
        for x in range(x0, x1 + 1):
            points = columns.setdefault(x, {})
            points[y0] = points.get(y0, 0) + 1
            points[y1 + 1] = points.get(y1 + 1, 0) - 1
    result = {}
    for label, columns in boundaries.items():
        spans = []
        for x, points in sorted(columns.items()):
            visits, previous = 0, 0
            for y, delta in sorted(points.items()):
                if visits and previous < y:
                    start, end = x * height + previous, x * height + y
                    if spans and spans[-1][1] == start and spans[-1][2] == visits:
                        spans[-1] = (spans[-1][0], end, visits)
                    else:
                        spans.append((start, end, visits))
                visits += delta
                previous = y
        result[label] = tuple(spans)
    return result


class RegionGrid:
    """Independent partial grid; resources are explicit, copied inputs.

    Dimensions are 1..256, flags are bytes/bytearray/list/tuple of raw u8,
    attributes are list/tuple of raw u16. ordered_regions is a list/tuple of
    at most 255 exact dictionaries with label,xmin,xmax,ymin,ymax integer keys.
    Bounds are inclusive; repeated rectangles and labels remain in order.
    static_label0 skips channel0 initialization even if label0 regions exist.
    All native primitives and channel0_counter require a full 256x256 grid;
    smaller dimensions remain supported only by the existing EE engine.
    """
    __slots__ = ('_width', '_height', '_regions', '_visits', '_channel0',
                 '_primary', '_attributes', '_secondary_0')

    def __init__(self, width, height, flags, attributes, ordered_regions, static_label=0):
        _integer(width, 256, 'width', 1)
        _integer(height, 256, 'height', 1)
        _integer(static_label, 255, 'static label')
        size = width * height
        if type(flags) not in (bytes, bytearray, list, tuple) or len(flags) != size:
            raise ValueError('Invalid flags container/length')
        if type(attributes) not in (list, tuple) or len(attributes) != size:
            raise ValueError('Invalid attributes container/length')
        if type(ordered_regions) not in (list, tuple) or len(ordered_regions) > 255:
            raise ValueError('Invalid ordered region container/count')
        for value in flags:
            _integer(value, 255, 'flag')
        for value in attributes:
            _integer(value, 65535, 'attribute')
        regions = []
        for region in ordered_regions:
            if type(region) is not dict or set(region) != set(_REGION_KEYS):
                raise ValueError('Invalid region fields')
            label, x0, x1, y0, y1 = (region[k] for k in _REGION_KEYS)
            _integer(label, 255, 'region label')
            for value, bound in ((x0, width), (x1, width), (y0, height), (y1, height)):
                _integer(value, bound - 1, 'region coordinate')
            if x0 > x1 or y0 > y1:
                raise ValueError('Reversed region bounds')
            regions.append((label, x0, x1, y0, y1))
        self._width, self._height = width, height
        self._regions = tuple(regions)
        self._visits = _compile_visits(self._regions, height)
        self._channel0 = bytearray(size)
        self._secondary_0 = bytearray(size)
        self._primary = [bytearray(int(bool(f & mask)) for f in flags) for mask in (1, 2, 4)]
        self._attributes = list(attributes)
        for i, value in enumerate(attributes):
            if 101 <= value <= 32767:
                self._primary[2][i] += 1
        if static_label:
            for start, end, visits in self._spans(static_label):
                self._channel0[start:end] = b'\x01' * (end - start)

    def _spans(self, label):
        return self._visits.get(label, ())

    def apply(self, update):
        """Apply one body or validated RegionUpdate, atomically; return packet.

        Validation precedes all writes. Detached working buffers commit together
        only after every record has run, leaving state unchanged on rejection.
        No payload deduplication, reset, enabled-set reconstruction or sends.
        """
        if type(update) is bytes:
            packet = parse_region_update(update)
        elif type(update) is RegionUpdate:
            # Revalidate public dataclasses, including deliberate object-level
            # tampering, before allocating/mutating any working state.
            update.__post_init__()
            packet = update
        else:
            raise ValueError('Expected EE bytes or RegionUpdate')
        primary = [bytearray(channel) for channel in self._primary]
        attributes = self._attributes.copy()
        translation = _INC if packet.native_apply else _DEC
        for record in packet.records:
            if record.operation not in (1, 2):
                continue
            for start, end, visits in self._spans(record.label):
                if record.operation == 1:
                    value = record.value if packet.native_apply else 0
                    attributes[start:end] = [value] * (end - start)
                    if value >= 101:
                        primary[2][start:end] = primary[2][start:end].translate(_INC[visits])
                else:
                    for channel, mask in zip(primary, (1, 2, 4)):
                        if record.value & mask:
                            channel[start:end] = channel[start:end].translate(translation[visits])
        self._primary, self._attributes = primary, attributes
        return packet

    def _native_index(self, x, y):
        if self._width != 256 or self._height != 256:
            raise ValueError('Native counter primitives require a 256x256 grid')
        _integer(x, 255, 'native x')
        _integer(y, 255, 'native y')
        return x * 256 + y

    def apply_native(self, operation):
        """Apply one validated native call atomically; return the operation.

        NPC placement shares all three primary buffers with EE and static data.
        It has no source protection, remove counterpart, identity or deduplication.
        Secondary calls affect channel0 only and require its switch to be nonzero.
        Closing a switch preserves secondary residue; reopening does not rescan.
        Validation and fixed-grid checks precede all writes; detached buffers
        commit only after the single operation completes. No batch/lifecycle API.
        """
        if type(operation) is not NativeCounterOperation:
            raise ValueError('Expected NativeCounterOperation')
        operation.__post_init__()
        index = self._native_index(operation.x, operation.y)
        kind, value = operation.kind, operation.value
        if kind in ('primary_in', 'primary_out', 'npc_place'):
            primary = [bytearray(channel) for channel in self._primary]
            if kind == 'npc_place':
                indices = (x * 256 + y
                           for x in range(max(0, operation.x - 1), min(255, operation.x + 1) + 1)
                           for y in range(max(0, operation.y - 1), min(255, operation.y + 1) + 1))
                mask = 7
            else:
                indices, mask = (index,), value
            for i in indices:
                for channel, bit in zip(primary, (1, 2, 4)):
                    if mask & bit:
                        channel[i] = max(0, channel[i] - 1) if kind == 'primary_out' else (channel[i] + 1) & 255
            self._primary = primary
        elif kind == 'channel0_switch':
            switches = bytearray(self._channel0)
            switches[index] = value
            self._channel0 = switches
        else:
            secondary = bytearray(self._secondary_0)
            if self._channel0[index]:
                secondary[index] = ((secondary[index] + 1) & 255 if kind == 'channel0_in'
                                    else max(0, secondary[index] - 1))
            self._secondary_0 = secondary
        return operation

    def channel0_counter(self, x, y):
        """Return partial current primary_1 OR secondary_0, NOT movement permission.

        This ignores the switch, including when it is closed with residue.
        Coordinates and 256x256 dimensions are strict; unlike the native query's
        out-of-grid return value, invalid coordinates raise ValueError.
        """
        index = self._native_index(x, y)
        return self._primary[0][index] | self._secondary_0[index]

    def snapshot(self):
        return RegionSnapshot(width=self._width, height=self._height,
                              channel0=bytes(self._channel0),
                              primary_1=bytes(self._primary[0]),
                              primary_2=bytes(self._primary[1]),
                              primary_4=bytes(self._primary[2]),
                              attributes=tuple(self._attributes),
                              secondary_0=bytes(self._secondary_0))

"""Explicit, pinned enabled-layer projection; never a complete INA parse.

T295 proves only ob138's 48 enabled layer0 records are complete. Disabled
records are omitted, not zero-filled. The generic INA reader remains strict.
"""
import hashlib
from pathlib import Path
import struct

from an_container import parse_an_container
from ina import FormatError, parse_ina_bytes

PROFILE = 'ob138-enabled-tail-v1'
INA_SHA256 = '33c8862332db2be3d151b484f558bd1e0e56abffab28ad35a7b1e801df56eea3'
AN_SHA256 = 'f1a6b5c909f2f56444da25b5334cadf8fced79a3d706126d8d5357d7142e9d24'


def validate_profile(profile):
    if profile not in (None, PROFILE):
        raise FormatError('Unknown INA enabled projection profile')


def project_ob138_enabled(data, an_data, source='ob138.ina'):
    """Return only source-backed layer0 fields, bound to both original files."""
    if len(data) != 4600 or hashlib.sha256(data).hexdigest() != INA_SHA256:
        raise FormatError('ob138 projection INA source identity mismatch')
    if len(an_data) != 554158 or hashlib.sha256(an_data).hexdigest() != AN_SHA256:
        raise FormatError('ob138 projection AN source identity mismatch')
    version, = struct.unpack_from('<I', data)
    enabled = list(data[4:12])
    names = [data[12+i*50:62+i*50].split(b'\0')[0].decode('cp949') for i in range(8)]
    values = struct.unpack_from('<8I2I8I', data, 412)
    strides, count, directions, banks = list(values[:8]), values[8], values[9], list(values[10:])
    if (version != 0x10000001 or enabled != [1, 0, 0, 0, 0, 0, 0, 0] or
            names[0] != 'ob138' or strides != [48, 0, 0, 0, 0, 0, 0, 0] or
            count != 48 or directions != 1 or banks != [0]*8):
        raise FormatError('ob138 projection header mismatch')
    container = parse_an_container(an_data)
    if container['frame_count'] != 48 or container['marked_seen']:
        raise FormatError('ob138 projection requires 48 ordinary AN frames')
    actions = []
    for aid in range(48):
        offset = 484 + 86*aid
        if struct.unpack_from('<IIi', data, offset) != (aid, 1, 0):
            raise FormatError('ob138 projection action header mismatch')
        step_offset = offset + 12
        events = list(struct.unpack_from('<5h', data, step_offset))
        layer_offset = step_offset + 10
        record = struct.unpack_from('<bhbbbbB', data, layer_offset)
        if record != (0, aid, 0, 0, 0, 0, 32) or events != [-1]*5:
            raise FormatError('ob138 projection enabled record mismatch')
        layer = dict(layer=0, order=[record[0]], frame=record[1], rotation=record[2],
                     raw_aux=list(record[3:6]), flags=record[6])
        actions.append(dict(id=aid, offset=offset, direction_offsets=[0],
                            steps=[dict(offset=step_offset, events=events, layers=[layer])]))
    try:
        parse_ina_bytes(data, source=source)
    except FormatError as exc:
        strict_error = str(exc)
    else:
        raise FormatError('ob138 projection expected an incomplete strict source')
    evidence = dict(profile=PROFILE, source_incomplete=True, disabled_tail_bytes_missing=12,
                    source_bytes=4600, declared_structure_bytes=4612,
                    ina_sha256=INA_SHA256, an_sha256=AN_SHA256, an_bytes=554158,
                    strict_status='parse_failure', strict_error=strict_error,
                    projected_layers=[0], omitted_disabled_layers=list(range(1, 8)),
                    missing_region='action47 layer6 aux1/aux2/aux3/flags and all layer7',
                    disabled_fields='omitted; missing values unknown, never synthesized')
    return dict(kind='enabled_layer_projection', source=Path(source).name, size=len(data),
                enabled=enabled, names=names, strides=strides, banks=banks,
                directions=directions, actions=actions, projection=evidence)


def load_map_ina(name, data, an_data, *, profile=None, source='<bytes>'):
    """Explicit map-only routing. Other names always use the strict reader."""
    validate_profile(profile)
    if profile == PROFILE and name == 'ob138':
        return project_ob138_enabled(data, an_data, source=source)
    return parse_ina_bytes(data, source=source)

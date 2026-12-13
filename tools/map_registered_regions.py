"""Optional, pinned region prefixes for explicitly registered maps.

057's 108 opaque suffix bytes are preserved, not decoded or declared complete.
No IO on import; no registry changes, collision simulation or research imports.
"""
import json
from pathlib import Path
import struct

from map_region_assets import (CIPHER_SHA256, SCT_SHA256, SCT_PLAIN_SHA256,
                               REGION_FIELDS, decode_static_sct, require, sha)

PROFILE = 'registered-map-regions-static-label-v1'
MAP_IDS = ('057', '111', '112', '130', '003', '017', '059', '023', '113', '114', '006', '014', '025', '002', '063')
MANIFEST = Path(__file__).with_name('map-registered-regions.json')
MANIFEST_SHA256 = '4d6caa3277c7d28a2351ddd9f21185701a71dc1b4b77b96e8b1887bf7eda7efe'


# The original fifteen maps keep their historical manifest and cache identities.
FRONTIER = MANIFEST.with_name('map-frontier.json')
FRONTIER_SHA256 = '7ceb64343acec9e8afaf3aa0e9f233a263c29c3b848841be83cb125112d90138'
WALK_IDS = ('015', '021', '031', '033', '035', '036', '038', '050', '052', '060', '066', '067', '081', '082', '083', '084', '085', '086', '087', '131', '160', '161')


TRAVEL = MANIFEST.with_name('map-travel.json')
TRAVEL_SHA256 = '69fff18c853bf61cc1ef772d93d6256eaec8e43534e55679b1a374d52841f066'
TRAVEL_IDS = ('115', '183', '184')
FRONTIER_IDS = WALK_IDS + TRAVEL_IDS


def frontier():
    raw = FRONTIER.read_bytes()
    require(sha(raw) == FRONTIER_SHA256, 'frontier registry identity mismatch')
    specs = json.loads(raw)['maps']
    require(tuple(specs) == WALK_IDS and not set(specs).intersection(MAP_IDS), 'overlapping registries')
    raw = TRAVEL.read_bytes()
    require(sha(raw) == TRAVEL_SHA256, 'travel registry identity mismatch')
    travel = json.loads(raw)['maps']
    require(tuple(travel) == TRAVEL_IDS and not set(travel).intersection(MAP_IDS + WALK_IDS),
            'overlapping travel registry')
    return {**specs, **travel}


def validate_profile(profile, *, map_id=None, ina_profile=None, reference_profile=None):
    require(type(profile) is str and profile == PROFILE, 'unknown registered profile')
    require(type(map_id) is str and map_id in MAP_IDS + FRONTIER_IDS, 'profile requires a registered map')
    require(ina_profile is None and reference_profile is None, 'mixed profiles unsupported')


def prepare(map_id, data, parsed, read, *, profile):
    validate_profile(profile, map_id=map_id)
    if map_id in FRONTIER_IDS:
        manifest, digest = (TRAVEL, TRAVEL_SHA256) if map_id in TRAVEL_IDS else (FRONTIER, FRONTIER_SHA256)
        spec = frontier()[map_id]
    else:
        manifest, digest = MANIFEST, MANIFEST_SHA256
        manifest_raw = manifest.read_bytes()
        require(sha(manifest_raw) == digest, 'registered manifest identity mismatch')
        spec = json.loads(manifest_raw)['maps'][map_id]
    require(type(data) is bytes and len(data) == spec['bytes'] and sha(data) == spec['sha256'],
            'registered map source identity mismatch')
    require(struct.unpack_from('<B4I2H', data) ==
            (spec['header_flag'], 0, 0, spec['width'], spec['height'],
             spec['tile_set'], spec['second_set']), 'registered map header mismatch')
    at = 21 + spec['width'] * spec['height'] * 5
    require(struct.unpack_from('<I', data, at)[0] == spec['name_count'], 'name count mismatch')
    at += 4 + spec['name_count'] * 16
    require(struct.unpack_from('<I', data, at)[0] == spec['object_count'], 'object count mismatch')
    at += 4 + spec['object_count'] * 34
    require(at == spec['tail_offset'], 'registered map boundary mismatch')
    require(type(parsed) is dict and all(type(parsed.get(k)) is int and parsed[k] == spec[k]
            for k in ('header_flag', 'width', 'height', 'tile_set', 'second_set', 'tail_offset')),
            'parsed registered geometry mismatch')
    require(type(parsed.get('objects')) is list and len(parsed['objects']) == spec['object_count']
            and type(parsed.get('tail')) is bytes and parsed['tail'] == data[at:],
            'parsed registered tail/object count mismatch')
    tail = data[at:]
    count = spec['region_count']
    end = 1 + 10 * count
    require(sha(tail) == spec['tail_sha256'] and tail[0] == count and
            len(tail) == end + 1 + spec['suffix_bytes'], 'registered tail identity mismatch')
    regions = []
    for pos in range(1, end, 10):
        values = struct.unpack_from('<5h', tail, pos)
        label, xmin, xmax, ymin, ymax = values
        require(0 <= label <= 255 and 0 <= xmin <= xmax < spec['width'] and
                0 <= ymin <= ymax < spec['height'], 'invalid registered region geometry')
        regions.append(dict(zip(REGION_FIELDS, values)))
    suffix = tail[end + 1:]
    require(tail[end] == spec['background_byte'] and sha(suffix) == spec['suffix_sha256'],
            'registered tail remainder mismatch')
    plain = decode_static_sct(read('script/map.sct'))
    row = spec['sct_row']; expected = bytes.fromhex(row['hex'])
    lines = plain.splitlines(keepends=True)
    require(lines[row['line'] - 1] == expected and
            plain[row['offset']:row['offset'] + len(expected)] == expected and
            [line for line in lines if line.startswith(str(int(map_id)).encode() + b'\t')] == [expected],
            'registered SCT row mismatch')
    fields = expected.rstrip(b'\r\n').split(b'\t')
    require(len(fields) == 8 and fields[5] == b'0', 'registered static label mismatch')
    return dict(schema=1, profile=PROFILE, map=map_id,
        source_sha256={f'map/{map_id}.xmp': sha(data), 'script/map.sct': SCT_SHA256},
        static_label=0, ordered_regions=regions,
        tail=dict(offset=at, bytes=len(tail), sha256=sha(tail), region_count=count,
            background_byte=tail[end], background_offset=at + end,
            suffix_bytes=len(suffix), suffix_sha256=sha(suffix), suffix_hex=suffix.hex(),
            scope='region_prefix_with_opaque_suffix' if suffix else 'region_background_layout'),
        decoder_provenance=dict(cipher_table='gateway/cipher-table.json',
            cipher_table_sha256=CIPHER_SHA256, nonce=123, mix_index=500,
            plain_sha256=SCT_PLAIN_SHA256, profile_manifest='tools/'+manifest.name,
            profile_manifest_sha256=digest),
        scope='region_geometry_and_static_label_only')

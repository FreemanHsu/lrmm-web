"""Finite map176 region geometry/static configuration export (T322).

No EE state, collision simulation, background loading or registry expansion.
Only the complete reviewed XMP and SCT pair qualifies; no research files are
runtime dependencies. Repeated labels and rectangle order remain intact.
"""
import hashlib
import json
from pathlib import Path
import struct

PROFILE = 'xmp176-regions-static-label-v1'
MAP_SHA256 = 'dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428'
SCT_SHA256 = '2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87'
SCT_PLAIN_SHA256 = 'eb79c4e84f414f26f0cd79439ff483286984406414c34126e094ab8cb62e978d'
CIPHER_SHA256 = '6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792'
TAIL_SHA256 = '2199a48a277a04d8d93987f9e4797782b5842168a722060728f0ff45cac8a1db'
REGION_FIELDS = ('label', 'xmin', 'xmax', 'ymin', 'ymax')
SCT_ROW = bytes.fromhex('31373609b0c2ccd8c5e5cbb90930093009330930093109360d0a')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError('Map region metadata: ' + message)


def validate_profile(profile, *, map_id=None, ina_profile=None, reference_profile=None):
    require(profile is None or type(profile) is str and profile == PROFILE, 'unknown profile')
    if profile is not None:
        require(type(map_id) is str and map_id == '176', 'profile requires map 176')
        require(ina_profile is None and reference_profile is None, 'mixed profiles unsupported')


def parse_tail(data, width, height, *, offset):
    """Exact reviewed 176 layout only; not a generic unknown-tail skipper."""
    require(all(type(v) is int for v in (width, height, offset)) and
            (width, height, offset) == (256, 256, 333845), 'tail geometry/offset mismatch')
    require(type(data) is bytes and len(data) == 412 and data[0] == 41,
            'tail count/length mismatch')
    regions = []
    for at in range(1, 411, 10):
        values = struct.unpack_from('<5h', data, at)
        label, xmin, xmax, ymin, ymax = values
        require(0 <= label <= 255 and 0 <= xmin <= xmax < width and
                0 <= ymin <= ymax < height, 'invalid region geometry')
        regions.append(dict(zip(REGION_FIELDS, values)))
    require(data[411] == 0, 'background must be zero')
    require(sha(data) == TAIL_SHA256, 'tail identity mismatch')
    return regions, dict(offset=offset, bytes=len(data), sha256=sha(data),
        region_count=41, background_byte=0, background_offset=offset+411, suffix_bytes=0)


def decode_static_sct(data):
    require(type(data) is bytes and len(data) == 6238 and sha(data) == SCT_SHA256,
            'SCT source identity mismatch')
    table_raw = (Path(__file__).with_name('cipher-table.json')).read_bytes()
    require(sha(table_raw) == CIPHER_SHA256, 'cipher table identity mismatch')
    table = bytes(json.loads(table_raw))
    require(len(table) == 512, 'cipher table size mismatch')
    plain = bytes(v ^ table[511-2*(i & 255)] ^ table[247] ^ table[500]
                  for i, v in enumerate(data))
    require(sha(plain) == SCT_PLAIN_SHA256, 'SCT decoded identity mismatch')
    return plain


def static_label(data):
    plain = decode_static_sct(data)
    lines = plain.splitlines(keepends=True)
    require(len(lines) >= 146 and lines[145] == SCT_ROW and
            plain[4317:4343] == SCT_ROW and
            [line for line in lines if line.startswith(b'176\t')] == [SCT_ROW],
            'SCT 176 row mismatch')
    fields = lines[145].rstrip(b'\r\n').split(b'\t')
    require(len(fields) == 8 and fields[5] == b'0' and fields[6] == b'1',
            'SCT static label field mismatch')
    return int(fields[5])


def prepare(map_id, data, parsed, read, *, profile=None):
    """Return metadata or None. read(relative) reads bytes rooted at data/."""
    validate_profile(profile, map_id=map_id)
    if profile is None:
        return None
    require(type(data) is bytes and len(data) == 334257 and sha(data) == MAP_SHA256,
            'map source identity mismatch')
    require(struct.unpack_from('<B4I2H', data) == (0, 0, 0, 256, 256, 8, 0),
            'map header mismatch')
    at = 21 + 256 * 256 * 5
    require(struct.unpack_from('<I', data, at)[0] == 1 and
            data[at+4:at+20] == b'mo353.XSR\0\0\0\0\0\0\0' and
            struct.unpack_from('<I', data, at+20)[0] == 180, 'map tables mismatch')
    tail_offset = at + 24 + 180 * 34
    expected = dict(header_flag=0, width=256, height=256, tile_set=8,
                    second_set=0, tail_offset=tail_offset)
    require(type(parsed) is dict and all(type(parsed.get(k)) is int and parsed[k] == v
            for k, v in expected.items()), 'parsed map geometry mismatch')
    require(type(parsed.get('objects')) is list and len(parsed['objects']) == 180 and
            type(parsed.get('tail')) is bytes and parsed['tail'] == data[tail_offset:],
            'parsed map tail/object count mismatch')
    regions, tail = parse_tail(data[tail_offset:], 256, 256, offset=tail_offset)
    label = static_label(read('script/map.sct'))
    return dict(schema=1, profile=PROFILE, map='176',
        source_sha256={'map/176.xmp': sha(data), 'script/map.sct': SCT_SHA256},
        static_label=label, ordered_regions=regions, tail=tail,
        # Serialized v1 provenance is part of the published map digest, never a file lookup.
        decoder_provenance=dict(cipher_table='gateway/cipher-table.json',
            cipher_table_sha256=CIPHER_SHA256, nonce=123, mix_index=500,
            plain_sha256=SCT_PLAIN_SHA256),
        scope='region_geometry_and_static_label_only')

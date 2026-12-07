"""Production map AN routing. Marked writes are never converted to RGBA.

Only T284's four pinned, static marked sources are enabled. Ordinary ANs keep
legacy pixel decoding after strict container validation; the sticky marked flag
is checked before any ordinary decoder can see a payload.
"""
import hashlib
from an_container import parse_an_container
from effect import decode_effect_an
from ina import FormatError

MARKED_KIND = 'marked-rgb565-v1'
MARKED_SOURCES = {
    '241c8a381ac553ffe5a71339ccaff360c7e8b3d545afddff83729dcb2be0147e': 'ob881',
    '5bac405b97d775da59a06dda786135d421df197e12e0068efd02eb9849e9a38a': 'ob900',
    '99cbf2739053dcc1ced519526c160d4047c26ee3219a17fb25302b96720b9429': 'ob901',
    '947a7112851b618fac7932906e920d48b8e18e3bd4ad258d97b3fad929653ceb': 'ob902',
}


def decode_map_an(data):
    container = parse_an_container(data)
    if not container['marked_seen']:
        # Import only on this path: pure marked decoding requires no Pillow or
        # local configuration. Exact ordinary RGBA semantics remain decode.py's.
        from decode import decode
        return [None if f['kind'] == 'empty_marker' else
                (*f['anchor'], decode(data[f['payload_offset']:f['next_offset']], *f['dimensions']))
                for f in container['frames']]
    if container['frame_count'] != 1 or container['frames'][0]['kind'] != 'marked':
        raise FormatError('Unsupported mixed or multi-frame marked map AN')
    digest = hashlib.sha256(data).hexdigest()
    name = MARKED_SOURCES.get(digest)
    if name is None:
        raise FormatError('Unsupported marked map AN source identity')
    f = container['frames'][0]
    if name == 'ob902':
        if (f['anchor'] != [-256, -128] or f['dimensions'] != [0, 0] or
                data[f['payload_offset']:f['next_offset']] != b'\0\0'):
            raise FormatError('Pinned zero-extent marked source mismatch')
        pixels, records, stream_hash = [], 0, hashlib.sha256(b'').hexdigest()
    else:
        decoded = decode_effect_an(data)['frames'][0]
        pixels, records = decoded['pixels'], decoded['records']
        stream_hash = decoded['decoded_xy_keep_rgb555_sha256']
    return [dict(render_kind=MARKED_KIND, dx=f['anchor'][0], dy=f['anchor'][1],
                 w=f['dimensions'][0], h=f['dimensions'][1],
                 sparse_frame=dict(pixels=pixels, records=records,
                     payload_bytes=f['payload_bytes'], source_sha256=digest,
                     decoded_xy_keep_rgb555_sha256=stream_hash))]


def map_texture(frame, name, index, mirror, obj, ina):
    """Select an initial frame; reject unsupported marked presentation early."""
    if isinstance(frame, dict):
        if mirror or obj['fade_enabled']:
            raise FormatError('Unsupported marked map mirror/fade combination')
        if (ina['names'][0] != name or ina['directions'] != 1 or
                ina['banks'][0] != 0 or ina['strides'][0] != 1 or
                len(ina['actions']) != 1 or ina['actions'][0]['id'] != 0 or
                len(ina['actions'][0]['steps']) != 1 or obj['action'] != 0 or obj['step'] != 0):
            raise FormatError('Unsupported marked map animation/INA combination')
        layer = ina['actions'][0]['steps'][0]['layers'][0]
        if (layer['frame'] != 0 or layer['rotation'] != 0 or layer['raw_aux'] != [0, 0, 0] or
                layer['flags'] != 32 or layer['order'] != [0]):
            raise FormatError('Unsupported marked map layer combination')
        return dict(frame, source=f'{name}.an', frame=index, mirror=False)
    from PIL import Image
    if frame:
        dx, dy, image = frame
        if mirror:
            dx = -dx-image.width
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    else:
        dx = dy = 0
        image = Image.new('RGBA', (1, 1))
    return dict(dx=dx, dy=dy, image=image, source=f'{name}.an', frame=index, mirror=mirror)


def static_bounds_texture(obj, row, ina, index, mirror):
    """Only the two complete, reviewed placements may omit pixel storage."""
    from map_initial_reference import (manifest, projected_object, texture_contract,
                                       validate_resolution, require)
    m = manifest()
    expected = next((r for r in m['outcomes'] if r['map_id'] == row.get('map_id')
                     and r['object_id'] == obj.get('id')), None)
    require(expected is not None and row == expected and not row['frame_in_bounds'],
            'unverified no-write outcome')
    source = next(o for o in m['objects'] if o['map_id'] == row['map_id'] and o['id'] == obj['id'])
    require(obj == projected_object(source, row), 'unverified no-write placement')
    validate_resolution(obj, row, ina, index, mirror)
    return texture_contract(row)

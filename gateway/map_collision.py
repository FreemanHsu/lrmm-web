"""Entry-owned partial collision projection. No actions or sync-complete claims.

The pinned production manifest validates generated region resources; original
client files and research tools are not runtime dependencies. NPC placements
and EE share RegionGrid primary counters, never a replayed visible-entity set.
"""
import base64
import copy
import hashlib
import json
from pathlib import Path
import struct

from map_regions import RegionGrid, NativeCounterOperation, parse_region_update

PROFILE = 'registered-map-regions-static-label-v1'
SCOPE = 'static_regions_and_observed_npc_primary'
MANIFEST = Path(__file__).resolve().parents[1] / 'tools/map-registered-regions.json'
MANIFEST_SHA256 = '4d6caa3277c7d28a2351ddd9f21185701a71dc1b4b77b96e8b1887bf7eda7efe'
FRONTIER_SHA256 = '7ceb64343acec9e8afaf3aa0e9f233a263c29c3b848841be83cb125112d90138'
TRAVEL_SHA256 = '69fff18c853bf61cc1ef772d93d6256eaec8e43534e55679b1a374d52841f066'
SCT_SHA256 = '2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87'
DECODER = dict(cipher_table='gateway/cipher-table.json',
    cipher_table_sha256='6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792',
    nonce=123, mix_index=500,
    plain_sha256='eb79c4e84f414f26f0cd79439ff483286984406414c34126e094ab8cb62e978d',
    profile_manifest='tools/map-registered-regions.json', profile_manifest_sha256=MANIFEST_SHA256)


def require(condition):
    if not condition:
        raise ValueError('地图碰撞资源不匹配，请重新生成地图资源')


def decode_grid(value, size):
    require(type(value) is str)
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        raise ValueError('Invalid map collision base64') from None
    require(len(raw) == size)
    return raw


def load_collision(data, map_id):
    """Return validated grid/base flags/source hash, or None for old caches."""
    if 'region_metadata' not in data:
        return None
    meta = data['region_metadata']
    raw = MANIFEST.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256)
    specs = json.loads(raw)['maps']
    require(type(map_id) is str)
    decoder = DECODER
    if map_id not in specs:
        if map_id in ('115', '183', '184'):
            extra, digest = MANIFEST.with_name('map-travel.json'), TRAVEL_SHA256
        else:
            extra, digest = MANIFEST.with_name('map-frontier.json'), FRONTIER_SHA256
        raw = extra.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest)
        specs = json.loads(raw)['maps']
        decoder = dict(DECODER, profile_manifest='tools/'+extra.name, profile_manifest_sha256=digest)
    require(map_id in specs)
    spec = specs[map_id]
    require(type(meta) is dict and type(meta.get('schema')) is int and meta['schema'] == 1
            and meta.get('map') == map_id and data.get('map') == map_id
            and meta.get('profile') == PROFILE and type(meta.get('static_label')) is int
            and meta['static_label'] == 0 and meta.get('scope') == 'region_geometry_and_static_label_only'
            and meta.get('source_sha256') == {f'map/{map_id}.xmp': spec['sha256'], 'script/map.sct': SCT_SHA256}
            and meta.get('decoder_provenance') == decoder
            and all(type(data.get(k)) is int and data[k] == 256 for k in ('width', 'height')))
    flags = decode_grid(data.get('flags_b64'), 65536)
    attrs = struct.unpack('<65536H', decode_grid(data.get('metadata_b64'), 131072))
    regions = meta.get('ordered_regions')
    grid = RegionGrid(256, 256, flags, attrs, regions, static_label=0)
    tail = meta.get('tail')
    require(type(tail) is dict and len(regions) == spec['region_count'])
    try:
        suffix = bytes.fromhex(tail['suffix_hex'])
        reconstructed = bytes([len(regions)]) + b''.join(struct.pack('<5h', *(r[k] for k in
            ('label', 'xmin', 'xmax', 'ymin', 'ymax'))) for r in regions) + bytes([spec['background_byte']]) + suffix
    except (KeyError, ValueError, TypeError):
        raise ValueError('Invalid map collision region tail') from None
    require(len(suffix) == spec['suffix_bytes'] and hashlib.sha256(suffix).hexdigest() == spec['suffix_sha256']
            and hashlib.sha256(reconstructed).hexdigest() == spec['tail_sha256'])
    expected = dict(offset=spec['tail_offset'], bytes=len(reconstructed), sha256=spec['tail_sha256'],
        region_count=spec['region_count'], background_byte=spec['background_byte'],
        background_offset=spec['tail_offset'] + 1 + 10 * len(regions),
        suffix_bytes=len(suffix), suffix_sha256=spec['suffix_sha256'], suffix_hex=suffix.hex(),
        scope='region_prefix_with_opaque_suffix' if suffix else 'region_background_layout')
    require(tail == expected)
    return grid, flags, spec['sha256']


class MapCollisionSession:
    def init_map_collision(self):
        self.collision_context = None
        self.collision_grid = None
        self.collision_last_sequence = None

    def _collision_current(self, context=None):
        c = self.collision_context if context is None else context
        return (c is not None and c is self.collision_context and self.epoch == c[0]
                and self.client is c[1] and self.world is c[2]
                and getattr(self.client, 'zone', None) is c[3] and self.entry_generation == c[4])

    def invalidate_map_collision(self):
        self.collision_context = None
        self.collision_grid = None
        self.collision_last_sequence = None

    def _collision_projection(self, grid, revision, observed):
        snapshot = grid.snapshot()
        flags = bytes((base & 248) | int(bool(a)) | (int(bool(b)) << 1) | (int(bool(c)) << 2)
                      for base, a, b, c in zip(self.collision_base_flags,
                          snapshot.primary_1, snapshot.primary_2, snapshot.primary_4))
        projection = dict(schema=1, status='active', map=self.world['map'], epoch=self.epoch,
            entry_generation=self.entry_generation, revision=revision, profile=PROFILE,
            map_sha256=self.collision_map_sha256, width=256, height=256,
            flags_b64=base64.b64encode(flags).decode(),
            metadata_b64=base64.b64encode(struct.pack('<65536H', *snapshot.attributes)).decode(),
            initial_list_observed=observed, complete=False, scope=SCOPE)
        return projection, flags, snapshot.attributes

    def reset_map_collision(self, data):
        loaded = load_collision(data, self.world['map'])
        if loaded is None:
            self.invalidate_map_collision()
            self.world['map_collision'] = dict(schema=1, status='unavailable', reason='region_assets_missing',
                map=self.world['map'], epoch=self.epoch, entry_generation=self.entry_generation, revision=0, complete=False)
            return
        grid, self.collision_base_flags, self.collision_map_sha256 = loaded
        projection, flags, attrs = self._collision_projection(grid, 0, False)
        self.collision_context = (self.epoch, self.client, self.world, self.client.zone, self.entry_generation)
        self.collision_grid = grid
        self.collision_last_sequence = self.skill_rx_seq
        self.width = self.height = 256
        self.flags, self.attrs = flags, attrs
        self.world['map_collision'] = projection
        self.emit('map_collision', collision=dict(projection))

    def observe_map_collision(self, body, entity=None, context=None):
        if not self._collision_current(context) or self.collision_grid is None:
            return False
        sequence = self.skill_rx_seq
        require(type(sequence) is int and sequence >= 0)
        if sequence <= self.collision_last_sequence:
            return False
        if body[0] == 0xee:
            packet = parse_region_update(body)
            operation = None
        elif body[0] == 0x6a and entity is not None and entity['kind'] == 5:
            packet = None
            operation = NativeCounterOperation('npc_place', *entity['cell'])
        else:
            return False
        # RegionGrid's mutations replace detached working buffers. A shallow
        # fork shares only untouched data and avoids recopying compiled geometry.
        # Include projection allocation in the atomic boundary, not only counters.
        grid = copy.copy(self.collision_grid)
        if packet is not None:
            grid.apply(packet)
        else:
            grid.apply_native(operation)
        old = self.world['map_collision']
        projection, flags, attrs = self._collision_projection(grid, old['revision'] + 1,
            old['initial_list_observed'] or packet is not None and packet.mode == 0)
        self.collision_grid, self.collision_last_sequence = grid, sequence
        self.flags, self.attrs = flags, attrs
        self.world['map_collision'] = projection
        self.emit('map_collision', collision=dict(projection))
        if packet is not None and (not packet.mode_reviewed or packet.unknown_operation_indices or packet.nonzero_opaque_indices):
            self.emit('map_collision_diagnostic', mode=packet.mode, unknown_operations=list(packet.unknown_operation_indices[:16]),
                      opaque_records=list(packet.nonzero_opaque_indices[:16]))
        return True

    def collision_move_token(self):
        if self.collision_grid is None:
            return None
        return self.collision_context, self.world.get('map_collision')

    def collision_move_current(self, token):
        if token is None:
            return self.collision_grid is None
        return self._collision_current(token[0]) and self.world.get('map_collision') is token[1]

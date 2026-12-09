"""Fixed 385,422/ef810 export from T860 evidence; no client execution or config IO."""
import hashlib

from ina import FormatError, parse_ina_bytes
from fireball_effect import decode_marked_an, blend_rgb565

PROFILE = 'forest-ef810-rgb565-v2'
RESOURCES = (385, 422)
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
    'data/sprite/ef810.ina': 'c383533704d59106aea10dc4942859f022ca0949b234e0996271aa443573f37c',
    'data/sprite/ef810.an': '8742bd277f552ba3c5d004f73c21598eb5845444a9532f732f3bc735ed0b41b4',
}


def require(condition, message):
    if not condition:
        raise FormatError(message)


def pack_from_sources(sources):
    """All four original files are pinned before parsing; AN6/7 stay unused."""
    require(set(sources) == set(SOURCE_SHA256), 'Expected exactly four ef810 source files')
    for name, expected in SOURCE_SHA256.items():
        require(isinstance(sources[name], bytes), name + ' must be bytes')
        require(hashlib.sha256(sources[name]).hexdigest() == expected, name + ' SHA256 differs')
    # EXE/SCT semantics reuse the byte-pinned T860 generic call-chain and T888 same-column 385/422 mapping.
    # No PE disassembler is needed for this deterministic asset build.
    ina = parse_ina_bytes(sources['data/sprite/ef810.ina'])
    require(ina['directions'] == 1 and ina['enabled'] == [1] + [0]*7
            and ina['names'][0] == 'ef810' and ina['strides'] == [8] + [0]*7
            and ina['banks'] == [0]*8, 'Unexpected ef810 INA header')
    require(len(ina['actions']) == 1 and ina['actions'][0]['id'] == 1,
            'Expected only action1')
    action = ina['actions'][0]
    require(action['direction_offsets'] == [0] and len(action['steps']) == 6,
            'Expected direction0 and six steps')
    for i, step in enumerate(action['steps']):
        require(step['events'] == [-1]*5, 'Unexpected ef810 event')
        for j, layer in enumerate(step['layers']):
            require(layer['order'] == [j] and layer['rotation'] == 0
                    and layer['raw_aux'] == [0]*3
                    and layer['frame'] == (i if j == 0 else -1)
                    and layer['flags'] == (32 if j == 0 else 0), 'Unexpected ef810 layer')
    decoded = decode_marked_an(sources['data/sprite/ef810.an'], max_frames=8, max_pixels=31170)
    require(len(decoded['frames']) == 8 and sum(len(f['pixels']) for f in decoded['frames']) == 31170,
            'Unexpected ef810 frame/pixel count')
    require(all(((color >> shift) & 31) + 31*keep//30 <= 31
                for frame in decoded['frames'] for _, _, keep, color in frame['pixels']
                for shift in (10, 5, 0)), 'Unexpected ef810 channel overflow')
    frames = [{key: frame[key] for key in ('index', 'x', 'y', 'width', 'height', 'pixels')}
              for frame in decoded['frames'][:6]]
    return dict(schema_version=2, profile=PROFILE, resources=list(RESOURCES), effect=810,
                source='ef810', action=1, direction=0, draw_order='before_actor_body',
                offset=[0, 0], tick_ms=25, steps=list(range(6)), period_ms=150,
                clock='per_entity_from_first_effect_draw; persists_across_body_action_changes',
                pixel_fields=['x', 'y', 'keep', 'rgb555'], source_sha256=dict(SOURCE_SHA256),
                frames=frames,
                metadata=dict(recorded_pixels=23334, bounds=[-46, -32, 47, 22],
                              decoded_frame_sha256=[f['decoded_xy_keep_rgb555_sha256']
                                                    for f in decoded['frames'][:6]],
                              evidence='docs/tasks/T860-forest422-effect.md',
                              limitations=['RGB565 only', 'Windows playback not measured',
                                           'Browser integration remains root acceptance']))

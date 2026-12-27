"""Expand pinned field sprites and the three rows of it001 (eight races)."""
from pathlib import Path

from PIL import Image

import build_gameplay_assets as actors
from an_container import parse_an_container
from decode import an
from ina import parse_ina_bytes, resolve

# The companion ANs require destination-dependent RGB565 compositing. As with
# actor 287, export only the independent, ordinary first layer. Pin every omitted
# layer, and never apply this fallback to unidentified multi-layer animations.
BASE_ONLY = {
    285: ('mh124', 'mh248'),
    292: ('mh127', 'mh250', 'mh253'),
    296: ('mh131', 'mh251', 'mh252'),
    318: ('mh127', 'mh250', 'mh253'),
    362: ('mh131', 'mh251', 'mh252'),
    365: ('mh507', 'mh264'),
    366: ('mh508', 'mh248'),
    549: ('mh126', 'mh256'),
    708: ('mh148', 'mh352'),
}
MARKED = {
    'mh248': 'ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b',
    'mh250': '85f35305bbca8a4ef304a497c8a7d1dc456a8384211718c4905dfb268bb8422a',
    'mh251': 'ceaeb3ae450d9b21b5b5d8abd3a7343e077681b3a49bd328667901aca8a0f52d',
    'mh252': 'e910ea44f23b10683b4fe5e0526e8375943ec6e13f2f44e574912ed2feac7baf',
    'mh253': 'a75831d74d389db2fa09609120bbb6cc10276572e25bad11ee5316d218da3ae1',
    'mh256': 'bb5d5d31a37e322515e94b05ba4641439eda296c1dbc430bebb3298b5b21c321',
    'mh264': 'b9e34186e4d7cc4ce5f03956aa4c57eab25a60b14f4f0741ca1540a0090a28d2',
    'mh352': 'bd72e7b5339521a4007970fc341c1ca5a246cac5311c46912fac03353eff3f9e',
}
CORES = {
    'ina': '623033560ad7a356a51d9e5e3777bd6c7837cebe6705e72391f9f5216b91a42e',
    'an': '715749c85b123770b2dfe8c704948cd0a694d974703e17c1d8143b6b1c52787d',
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_actor(kind, sprite, pin):
    name = f'mh{sprite:03d}'
    folder = actors.ROOT / 'sprite'
    require(name == pin['source'], f'{kind}: sprite mapping')
    for ext in ('ina', 'an'):
        require(actors.sha256(folder / f'{name}.{ext}') == pin[ext+'_sha256'], f'{kind}: changed {ext}')
    if kind not in BASE_ONLY:
        require(pin['status'] == 'ok', f'{kind}: unknown format')
        return actors.load_actor(kind, {'sprite': sprite})

    raw = (folder / f'{name}.ina').read_bytes()
    if kind == 708:
        # The exact INA pinned in actors.tsv has 3 zero bytes after its last step.
        require(raw.endswith(b'\0\0\0'), 'mh148 tail')
        raw = raw[:-3]
    spec = parse_ina_bytes(raw)
    expected = BASE_ONLY[kind]
    enabled = [i for i, active in enumerate(spec['enabled']) if active]
    require(enabled == list(range(len(expected))) and expected[0] == name
            and tuple(spec['names'][i] for i in enabled) == expected, f'{kind}: image layers')
    for overlay in expected[1:]:
        path = folder / f'{overlay}.an'
        require(actors.sha256(path) == MARKED[overlay], f'{kind}: changed {overlay}')
        container = parse_an_container(path.read_bytes())
        require(container['marked_seen'] and not container['mixed_kinds'], f'{kind}: overlay type')
    require(not parse_an_container((folder / f'{name}.an').read_bytes())['marked_seen'],
            f'{kind}: marked first layer')
    images = an(name+'.an')
    for action in spec['actions']:
        for direction in range(spec['directions']):
            for i, step in enumerate(action['steps']):
                frame, _ = resolve(spec, action, step, 0, direction)
                require(0 <= frame < len(images), f'{kind}: invalid primary frame {frame}')
                if images[frame] is None:
                    # An explicit transparent frame ends the death animation.
                    require(kind in (285, 366) and action['id'] == 5 and frame in (28, 86)
                            and i == 24 == len(action['steps']) - 1, f'{kind}: unexpected empty frame')
    return name, spec, images, 0


def export_field(kind, sprite, pin, folder):
    loaded = read_actor(kind, sprite, pin)
    pack, stats = actors.export_actor(kind, loaded, folder)
    empty = [28, 86] if kind in (285, 366) else []
    require(stats['clips'] == 48 and stats['empty_source_frames'] == empty, f'{kind}: field clips')
    return pack


def export_cores(folder: Path, races):
    root = actors.ROOT / 'sprite'
    for ext, expected in CORES.items():
        require(actors.sha256(root / f'it001.{ext}') == expected, f'changed it001.{ext}')
    spec = parse_ina_bytes((root / 'it001.ina').read_bytes())
    images = an('it001.an')
    require(spec['directions'] == 1 and spec['names'][0] == 'it001'
            and [a['id'] for a in spec['actions']] == [0, 1, 2] and len(images) == 24, 'it001 shape')
    atlas = Image.new('RGBA', (320, 120))
    frames = []
    for action in spec['actions']:
        require(len(action['steps']) == 8, 'it001 race count')
        for race, step in enumerate(action['steps']):
            frame, flip = resolve(spec, action, step, 0, 0)
            require(frame == len(frames) and not flip, 'it001 action order')
            dx, dy, im = images[frame]
            sx, sy = race * 40, action['id'] * 40
            require(0 < im.width <= 40 and 0 < im.height <= 40, 'it001 size')
            atlas.paste(im, (sx, sy))
            frames.append(dict(sx=sx, sy=sy, dx=dx, dy=dy, w=im.width, h=im.height))
    require(all(0 <= race < 8 for race in races.values()), 'it001 race')
    atlas.save(folder / 'cores.png')
    return dict(atlas='gameplay/cores.png', frames=frames, races=races)

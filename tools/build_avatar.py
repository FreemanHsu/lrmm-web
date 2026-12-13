"""Compile ordinary equipment layers for the four original hero types, entirely offline.

The pixel codec is shared with decode.py; the bounded AN container reader here
uses the explicit client_root, never decode.ROOT/OUT. No network or cache writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

try:  # Also allow `from tools.build_avatar import build_avatar`.
    from .ina import FormatError, duration_ms, parse_ina, resolve
except ImportError:
    from ina import FormatError, duration_ms, parse_ina, resolve

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from protocol import TABLE, crypt


RENDER_PROFILE = 'hair-layer4-v2'
TIGER_WEAPON_SHA256 = (
    '13a46afbf2061c7cbeb7993eba5ec78624b0370d03b77f847485c36d39e56984',
    'ee97d73db41960a41404510700abe8a1058e9bb1688336c290f3690484d0d147',
    '2c65151df2c34c29acfca0ee1617e3349964516e57fde368a6cfe7699a90a2b0',
    'd775317043529e63311cd8f3ccf44f72e3376b2e3418ec1f017cbfcc5929eeb0',
)


def decode_pixels(payload, width, height):
    # Pure validation/imports must not require Pillow or local resource config.
    try:
        from .decode import decode
    except ImportError:
        from decode import decode
    return decode(payload, width, height)


class UnsupportedAppearance(ValueError):
    """The requested input is outside the verified ordinary appearance scope."""


def read_an(path):
    """Strict AN container reader retaining source offsets for review."""
    path = Path(path)
    data = path.read_bytes()
    pos = 0

    def take(size):
        nonlocal pos
        if pos + size > len(data):
            raise FormatError(f'{path.name}: truncated AN at {pos}, need {size}')
        value = data[pos:pos + size]
        pos += size
        return value

    count, = struct.unpack('<I', take(4))
    if not 1 <= count <= 100000:
        raise FormatError(f'{path.name}: invalid frame count {count}')
    frames = []
    for index in range(count):
        offset = pos
        prefix = take(2)
        if prefix == b'\x30\x75':
            frames.append(None)
            continue
        x, y, width, height, size = struct.unpack('<hhHHI', prefix + take(10))
        if not width or not height or width * height > 16777216:
            raise FormatError(f'{path.name}: invalid dimensions at frame {index}')
        if size < 2:
            raise FormatError(f'{path.name}: missing pixel header at frame {index}')
        payload = take(size)
        try:
            image = decode_pixels(payload, width, height)
            if image.size != (width, height):
                raise ValueError('Decoded dimensions differ from AN header')
        except (AssertionError, struct.error, ValueError, IndexError) as exc:
            raise FormatError(f'{path.name}: unsupported/corrupt pixels at frame {index}') from exc
        frames.append({'x': x, 'y': y, 'image': image, 'source_offset': offset})
    if pos != len(data):
        raise FormatError(f'{path.name}: unexpected AN tail: {len(data) - pos} bytes')
    return frames


def _catalog(path):
    rows = crypt(path.read_bytes(), 123, TABLE[500]).decode('gb18030').splitlines()
    result = {}
    for line in rows:
        row = line.split('\t')
        if row[0].isdigit():
            if len(row) < 7:
                raise FormatError('item.sct: incomplete item row')
            item = int(row[0])
            if item in result:
                raise FormatError(f'item.sct: duplicate item {item}')
            result[item] = {'item': item, 'item_type': int(row[5]), 'image_number': int(row[6])}
    return result


def _equipment(catalog, item, kind):
    if type(item) is not int or item < 0:
        raise UnsupportedAppearance(f'{kind}: expected an explicit nonnegative integer item (not bool/None)')
    # The original zero branches bypass the item table; zero is not a catalog row.
    if item == 0:
        return {'item': 0, 'item_type': None, 'image_number': None, 'empty': True}
    if item not in catalog:
        raise UnsupportedAppearance(f'{kind}: item {item!r} is absent from item.sct')
    entry = catalog[item]
    # In 0x418bc4..0x418d02 the weapon bank uses column 6 alone,
    # whereas ordinary visual type 0 armor selects body bank zero.
    # Keep the actual item identity even when two appearances coincide.
    if kind == 'armor' and item in (5905, 5916, 5927, 5938, 6102, 8353, 8364):
        expected = {'item': item, 'item_type': 0, 'image_number': 0}
        if entry != expected:
            raise UnsupportedAppearance(f'armor: unexpected body bank for {item}')
        return entry
    if kind == 'weapon' and any(first <= item < first + 4 for first in (5911, 5922, 5933, 5944, 6108)):
        expected = {'item': item, 'item_type': 0, 'image_number': 3 if 6108 <= item <= 6111 else 1}
        if entry != expected:
            raise UnsupportedAppearance(f'weapon: unexpected weapon bank for {item}')
        return entry
    limit = 28 if kind == 'weapon' else 19
    if entry['item_type'] != 1 or not 1 <= entry['image_number'] <= limit:
        raise UnsupportedAppearance(f'{kind}: unsupported item_type/image_number '
                                    f"{entry['item_type']}/{entry['image_number']}; "
                                    'only nonzero ordinary item_type=1 equipment is verified')
    return entry


def _tint_hair(image, color):
    """Tint a decoded ordinary AN image using the evidenced RGB565 branch.

    decode_pixels expands the source B5 to floor(B5*255/31). Ceil(B8*31/255)
    recovers that exact low-five-bit intensity for all 32 possible values.
    RGB555 display mode and effect AN blend paths are outside this contract.
    """
    from PIL import Image
    if color == 65535:
        return image
    tint = ((color >> 10) & 31, (color >> 5) & 31, color & 31)
    pixels = []
    for red, green, blue, alpha in struct.iter_unpack('4B', image.tobytes()):
        if alpha == 0:
            pixels.append((red, green, blue, alpha))
            continue
        intensity = (blue * 31 + 254) // 255
        r5, g5, b5 = (channel * intensity // 31 for channel in tint)
        output565 = (r5 << 11) | (g5 << 6) | b5
        pixels.append((((output565 >> 11) & 31) * 255 // 31,
                       ((output565 >> 5) & 63) * 255 // 63,
                       (output565 & 31) * 255 // 31, alpha))
    result = Image.new('RGBA', image.size)
    result.putdata(pixels)
    return result


def build_avatar(client_root, output_dir, character_type, weapon_item, armor_item, color=65535):
    """Return actor-shaped metadata and write atlas/avatar/contact-sheet to output_dir.

    `supported` means the ordinary resource combination is compiled; it does not
    claim complete live appearance fidelity (see limitations/unsupported fields).
    """
    if type(character_type) is not int or character_type not in range(4):
        raise UnsupportedAppearance(f'character_type={character_type!r}: expected hero type 0..3')
    if type(color) is not int or not 0 <= color <= 65535:
        raise UnsupportedAppearance(f'color={color!r}: expected an integer in 0..65535 (not bool)')
    root, output = Path(client_root).expanduser(), Path(output_dir).expanduser()
    catalog_path = root / 'data/script/item.sct'
    for kind, item in (('weapon', weapon_item), ('armor', armor_item)):
        if type(item) is not int or item < 0:
            raise UnsupportedAppearance(f'{kind}: expected an explicit nonnegative integer item (not bool/None)')
    # Imported historical appearance records are type 0. For the additional
    # types accept only ordinary slots and independently verified hero masks.
    from equipment_profiles import hero_mask, profile
    for slot, item in ((1, weapon_item), (3, armor_item)):
        if not item or (character_type == 0 and (slot, item) in ((1, 9315), (3, 9001))):
            continue
        rule = profile(item)
        if (not rule or rule['equip_part0'] != slot
                or not hero_mask(character_type) & (1 << rule['equip_type'])):
            raise UnsupportedAppearance(f'Unverified hero, slot and item: {character_type}/{slot}/{item}')
    catalog = _catalog(catalog_path) if weapon_item or armor_item else {}
    weapon = _equipment(catalog, weapon_item, 'weapon')
    armor = _equipment(catalog, armor_item, 'armor')
    from PIL import Image, ImageDraw
    source = f'hg{character_type}00.ina'
    weapon_file = f"hw{character_type}{weapon['image_number'] - 1:02d}.an" if weapon_item else None
    armor_file = f"hb{character_type}{armor['image_number'] if armor_item else 0:02d}.an"
    hair_file = f'hh{character_type}00.an'
    mapping = {
        1: {'file': armor_file, 'timeline_layer': 2, 'directions': list(range(8))},
        2: {'file': f'he{character_type}00.an', 'timeline_layer': 2, 'directions': list(range(8))},
        4: {'file': hair_file, 'timeline_layer': 4, 'directions': list(range(8))},
    }
    if weapon_file is not None:
        mapping[0] = {'file': weapon_file, 'timeline_layer': 2, 'directions': list(range(1, 8))}
        mapping[5] = {'file': weapon_file, 'timeline_layer': 2, 'directions': [0]}
    sprite = root / 'data/sprite'
    if 6108 <= weapon_item <= 6111:
        if (weapon_item != 6108 + character_type or
                hashlib.sha256((sprite / weapon_file).read_bytes()).hexdigest() != TIGER_WEAPON_SHA256[character_type]):
            raise UnsupportedAppearance('Unverified tiger weapon layer')
    ina = parse_ina(sprite / source)
    if ina['directions'] != 8 or [a['id'] for a in ina['actions']] != list(range(9)):
        raise UnsupportedAppearance('Expected a 9-action, 8-direction hero INA')
    assets = {name: read_an(sprite / name) for name in sorted({m['file'] for m in mapping.values()})}
    # Keep source images untouched; only hair layer 4 receives this map (T194/T196).
    tinted_hair = ({index: _tint_hair(frame['image'], color)
                    for index, frame in enumerate(assets[hair_file]) if frame is not None}
                   if color != 65535 else {})
    sources = ([catalog_path] if weapon_item or armor_item else []) + [sprite / source, *(sprite / name for name in assets)]
    clips, render_steps, bounds = [], [], []
    # Resolve through the timeline layer: dynamic layers copy its stride/banks,
    # frame/rotation/flags, while sort order continues to use the target layer.
    for action in ina['actions']:
        for direction in range(8):
            steps = []
            for tick, step in enumerate(action['steps']):
                refs, parts = [], []
                layers = sorted(mapping, key=lambda layer: step['layers'][layer]['order'][direction])
                for layer in layers:
                    spec = mapping[layer]
                    if direction not in spec['directions']:
                        continue
                    timeline_layer = spec['timeline_layer']
                    rec = step['layers'][timeline_layer]
                    if rec['frame'] < 0 or (rec['flags'] & 0xf0) <= 0x10:
                        continue
                    index, mirror = resolve(ina, action, step, timeline_layer, direction)
                    frames = assets[spec['file']]
                    if not 0 <= index < len(frames) or frames[index] is None:
                        raise FormatError(f"{spec['file']}: missing frame {index} at action "
                                          f"{action['id']}, direction {direction}, step {tick}, layer {layer}")
                    frame = frames[index]
                    x, y, image = frame['x'], frame['y'], frame['image']
                    if layer == 4 and color != 65535:
                        image = tinted_hair[index]
                    if mirror:
                        x = -x - image.width
                        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    bbox = image.getchannel('A').getbbox()
                    pixel_bounds = None if bbox is None else [x + bbox[0], y + bbox[1], x + bbox[2], y + bbox[3]]
                    if pixel_bounds is not None:
                        bounds.append(pixel_bounds)
                    refs.append({'layer': layer, 'file': spec['file'], 'frame': index, 'mirror': mirror,
                                 'timeline_layer': timeline_layer, 'order': step['layers'][layer]['order'][direction],
                                 'source_offset': frame['source_offset'], 'source_xy': [frame['x'], frame['y']],
                                 'draw_xy': [x, y], 'size': list(image.size), 'alpha_bounds': pixel_bounds,
                                 'timeline_frame': rec['frame'], 'rotation': rec['rotation'], 'flags': rec['flags']})
                    parts.append((x, y, image))
                if not parts:
                    raise FormatError('Empty avatar step is not supported')
                steps.append({'ms': duration_ms('player', tick), 'source_offset': step['offset'],
                              'refs': refs, 'events': step['events']})
                render_steps.append((steps[-1], parts))
            clips.append({'action': action['id'], 'direction': direction,
                          'direction_offset': action['direction_offsets'][direction],
                          'steps': steps, 'duration_ms': sum(s['ms'] for s in steps)})
    if not bounds:
        raise FormatError('All avatar pixels are transparent')
    left, top = min(b[0] for b in bounds), min(b[1] for b in bounds)
    right, bottom = max(b[2] for b in bounds), max(b[3] for b in bounds)
    # Preserve the browser's usual 160x160 anchor if all nontransparent pixels fit.
    x0, y0, x1, y1 = min(-80, left), min(-120, top), max(80, right), max(40, bottom)
    width, height, anchor = x1 - x0, y1 - y0, [-x0, -y0]
    images, seen = [], {}
    for step, parts in render_steps:
        canvas = Image.new('RGBA', (width, height))
        for x, y, image in parts:
            canvas.alpha_composite(image, (anchor[0] + x, anchor[1] + y))
        digest = hashlib.sha256(canvas.tobytes()).digest()
        if digest not in seen:
            seen[digest] = len(images)
            images.append(canvas)
        step['tile'] = seen[digest]
    weapon_key = Path(weapon_file).stem if weapon_file else 'unarmed'
    key = f'type{character_type}-{Path(armor_file).stem}-{weapon_key}-a{armor_item}-w{weapon_item}'
    if color != 65535:
        key += f'-c{color}-{RENDER_PROFILE}'
    result = {'key': key, 'source': source, 'profile': 'player', 'render_profile': RENDER_PROFILE, 'supported': True,
              'character_type': character_type, 'equipment': {'weapon': weapon, 'armor': armor},
              'color': color,
              'color_rendering': {
                  'layer': 4, 'input_format': 'RGB555',
                  'output_format': 'legacy RGB555' if color == 65535 else 'RGB565 hair; legacy RGB555 untinted layers',
                  'mode': 'original_pixels' if color == 65535 else 'hair_tint',
                  'intensity': 'source_word & 31 (B5)',
                  'formula': 'oC = tC * intensity // 31; output565 = (oR << 11) | (oG << 6) | oB',
                  'png_conversion': 'R/B = channel5 * 255 // 31; G = channel6 * 255 // 63',
                  'sentinel': '65535 preserves legacy decoded RGB555 pixels and cache key',
                  'scope': 'Ordinary AN hair layer 4 only; untinted layers retain legacy RGB555 decoding.'},
              'unsupported': ['appearance_effect_17', 'mounts', 'transformations', 'other_character_types'],
              'limitations': ['Hair tint supports only the RGB565 display branch; RGB555 display mode is unverified.',
                              'Untinted layers retain legacy RGB555 pixels; mixed output is not full original display-mode fidelity.',
                              'Appearance effect 17 (es017) is not decoded or rendered.',
                              'Mount mapping and transformations are not supported.',
                              'Default INA timing (speed=2) is not calibrated to live attack speed.',
                              'Equipment resource mapping only; no claim of complete live appearance fidelity.'],
              'logic_tick_ms': 25, 'timing_basis': '1707 default player speed=2; not runtime calibrated',
              'layer_mapping': {str(k): {**v, 'stride': ina['strides'][v['timeline_layer']],
                                        'banks': ina['banks'][v['timeline_layer']]} for k, v in mapping.items()},
              'source_sha256': {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(sources)},
              'atlas': f'appearance/{key}/atlas.png', 'atlas_columns': 10,
              'tile_width': width, 'tile_height': height, 'anchor': anchor,
              'bounds': {'alpha': [left, top, right, bottom], 'canvas': [x0, y0, x1, y1],
                         'expanded_from_160': (width, height, anchor) != (160, 160, [80, 120])},
              'unique_images': len(images), 'clips': clips}
    atlas = Image.new('RGBA', (width * 10, height * ((len(images) + 9) // 10)))
    for index, image in enumerate(images):
        atlas.alpha_composite(image, ((index % 10) * width, (index // 10) * height))
    # Midpoint of each action/direction; labels stay outside the rendered tile.
    sheet = Image.new('RGB', (width * 8, (height + 22) * 9), '#263338')
    draw = ImageDraw.Draw(sheet)
    for clip in clips:
        tick = len(clip['steps']) // 2
        x, y = clip['direction'] * width, clip['action'] * (height + 22)
        tile = images[clip['steps'][tick]['tile']]
        sheet.paste(tile, (x, y + 22), tile)
        draw.text((x + 4, y + 4), f"A{clip['action']} D{clip['direction']} step {tick}", fill='white')
    output.mkdir(parents=True, exist_ok=True)
    atlas.save(output / 'atlas.png')
    sheet.save(output / 'contact-sheet.png')
    (output / 'avatar.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--character-type', type=int, required=True)
    parser.add_argument('--weapon-item', type=int, required=True)
    parser.add_argument('--armor-item', type=int, required=True)
    parser.add_argument('--color', type=int, default=65535)
    args = parser.parse_args()
    try:
        result = build_avatar(**vars(args))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'avatar build failed: {exc}\n')
    print(json.dumps({k: result[k] for k in ('key', 'supported', 'unique_images', 'tile_width', 'tile_height', 'anchor', 'limitations')}, ensure_ascii=False))


if __name__ == '__main__':
    main()

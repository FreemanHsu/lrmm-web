"""Export the five pinned pasture attack layers. No config or connection required."""
import argparse
import base64
from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile

from an_container import parse_an_container
from build_core_icons import read_monsters
from check_travel_art import EFFECTS, check
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes, resolve
from review_frontier_art import TRAVEL_EFFECTS, registry


def read_pinned(path, expected):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == expected, f'Unsupported source {path.name}')
    return data


def marked_frames(data):
    """Keep zero-size records in place. All other records use the bounded decoder."""
    for frame in parse_an_container(data)['frames']:
        check(frame['kind'] == 'marked', 'Ordinary or mixed bank')
        begin, end = frame['offset'], frame['next_offset']
        w, h = frame['dimensions']
        if not w or not h:
            check((w, h) == (0, 0) and data[begin+14:end] == bytes(2), 'Invalid empty frame')
            pixels = []
        else:
            # Bound each physical frame separately, without raising the shared count cap.
            single = struct.pack('<I', 1) + data[begin:end]
            pixels = decode_marked_an(single, max_frames=1, max_pixels=100000)['frames'][0]['pixels']
        yield struct.pack('<hhHHI', *frame['anchor'], w, h, len(pixels)) + b''.join(
            struct.pack('<HHBH', *pixel) for pixel in pixels)


def encode(rid, ina, data):
    check(ina['enabled'] == [1,1,0,0,0,0,0,0] and ina['directions'] == 8
          and ina['banks'][:2] == [5,5], 'Unsupported banks')
    check([a['id'] for a in ina['actions']] == list(range(6)), 'Unsupported actions')
    frames = list(marked_frames(data))
    check(len(frames) == 5 * ina['strides'][1], 'Incomplete effect bank')
    for action in ina['actions']:
        for step in action['steps']:
            body, effect = step['layers'][:2]
            check(body['order'] == [0]*8 and effect['order'] == [1]*8
                  and body['raw_aux'] == effect['raw_aux'] == [0]*3
                  and body['flags'] == 32 and effect['flags'] == (32 if action['id'] == 2 else 0),
                  'Unexpected effect order or visibility')
    attack = ina['actions'][2]
    timeline = bytearray()
    for direction in range(8):
        for step in attack['steps']:
            pair = []
            for layer in (0, 1):
                ref, flip = resolve(ina, attack, step, layer, direction)
                check(0 <= step['layers'][layer]['frame'] < ina['strides'][layer]
                      and 0 <= ref < 5 * ina['strides'][layer], 'Invalid frame')
                pair.append(ref | (0x8000 if flip else 0))
            timeline.extend(struct.pack('<HH', *pair))
    return (struct.pack('<4sHBB', b'RE01', rid, len(attack['steps']), len(frames))
            + timeline + b''.join(frames))


def export(client):
    source = Path(client) / 'data'
    art = registry(travel=True)
    monsters = read_monsters(read_pinned(source / 'script/monster.sct', art['monster_sct']))
    output = {}
    for rid, effect in EFFECTS.items():
        sprite = monsters[str(rid)]['sprite']
        check(sprite == art['monsters'][str(rid)], 'Changed actor mapping')
        body = f'mh{sprite:03d}'
        folder = source / 'sprite'
        read_pinned(folder / (body+'.an'), art['an'][body])
        ina = parse_ina_bytes(read_pinned(folder / (body+'.ina'), art['ina'][body]))
        check(TRAVEL_EFFECTS[body] == effect and ina['names'][:2] == [body, effect], 'Wrong effect')
        raw = read_pinned(folder / (effect+'.an'), art['an'][effect])
        packed = base64.b64encode(encode(rid, ina, raw))
        output[f'{rid}.js'] = b'document.currentScript.ranchData="' + packed + b'";\n'
    return output


def build(client, folder):
    source, dest = Path(client).resolve(), Path(folder).resolve()
    check(not Path(folder).is_symlink() and not dest.is_relative_to(source)
          and not source.is_relative_to(dest), 'Overlapping directories')
    files = export(source)
    dest.mkdir(parents=True, exist_ok=True)
    check(all(f.name in files and f.is_file() and not f.is_symlink() for f in dest.iterdir()),
          'Unexpected output entry')
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        for name, data in files.items():
            (Path(tmp) / name).write_bytes(data)
        for name in files:
            os.replace(Path(tmp) / name, dest / name)
    return {k: (len(v), sha256(v).hexdigest()) for k, v in files.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    for name, (size, digest) in build(args.client_root, args.output).items():
        print(name, size, digest)

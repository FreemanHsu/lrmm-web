"""Compile the 15 ordinary-channel entries from the pinned 1707 client."""
import argparse
from hashlib import sha256
import io
import os
from pathlib import Path
import sys
import tempfile

from PIL import Image
from an_container import parse_an_container
from build_core_icons import decode_words, require
from fireball_effect import blend_rgb565, decode_marked_an
from ina import parse_ina_bytes, resolve

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from protocol import crypt, TABLE

SCRIPT = '37aeb9a3f2f391ace0ae8ba82da0c2d16611f97ffbbe80317040382bfe986174'
BANK = '47a5907c16a7214ee2c60cca6b879ac9ad01efd9356dacb7924b8db59bee2ca3'
# Fixed opaque UI tile. Marked streams include background-dependent pixels.
MATTE = 0x1987
SIZE = 56


def rgb(word):
    return ((word >> 11) * 255 // 31, ((word >> 5) & 63) * 255 // 63, (word & 31) * 255 // 31)


def sources(client):
    folder = Path(client) / 'data'
    script = (folder/'script/emoticon.sct').read_bytes()
    require(sha256(script).hexdigest() == SCRIPT, 'Unexpected emoticon script')
    rows = crypt(script, 123, TABLE[500]).decode('ascii').splitlines()
    require(rows[:15] == [f'{i+1}\t@{chr(97+i)}' for i in range(15)], 'Changed emote order')
    digest = sha256()
    pairs = []
    for i in range(15):
        name = f'ze{i:03}'
        an, ina = [(folder/'sprite'/(name+suffix)).read_bytes() for suffix in ('.an', '.ina')]
        for raw in (an, ina):
            digest.update(sha256(raw).digest())
        pairs.append((name, an, ina))
    require(digest.hexdigest() == BANK, 'Unexpected emote bank')
    return pairs


def frames(data):
    header = parse_an_container(data)
    require(not header['mixed_kinds'] and not header['tail_bytes'], 'Mixed emote frames')
    if header['marked_seen']:
        decoded = decode_marked_an(data, max_frames=10, max_pixels=50000, max_dimension=SIZE)
        for row in decoded['frames']:
            yield row['x'], row['y'], row['pixels']
    else:
        for row in header['frames']:
            w, h = row['dimensions']
            require(row['kind'] == 'ordinary' and 0 < w <= SIZE and 0 < h <= SIZE, 'Unexpected tile')
            payload = data[row['payload_offset']:row['next_offset']]
            words = decode_words(dict(payload=payload, w=w, h=h))
            yield (*row['anchor'], [(i % w, i // w, 0, v & 0x7fff)
                                    for i, v in enumerate(words) if v is not None])


def sequence(name, data, count):
    sprite = parse_ina_bytes(data)
    require(sprite['enabled'] == [1]+[0]*7 and sprite['names'][0] == name
            and sprite['directions'] == 1 and len(sprite['actions']) == 1, 'Unexpected emote layout')
    action, = sprite['actions']
    indices = []
    for step in action['steps']:
        index, mirror = resolve(sprite, action, step, 0, 0)
        require(action['id'] == 0 and step['layers'][0]['order'] == [0] and
                step['events'] == [-1]*5 and not mirror and 0 <= index < count, 'Unknown emote step')
        indices.append(index)
    return indices


def rules(i, indices):
    name = f'chat-ze{i:02}'
    y = -SIZE*i
    position = lambda j: f'{-SIZE*j}px {y}px'
    selector = f':is(#chat-panel,#chat-bubbles) [data-chat-icon="{i}"]'
    yield f'{selector}::before{{background-position:{position(indices[0])}}}'
    if len(set(indices)) == 1:
        return
    yield f'@keyframes {name}{{'
    for tick, index in enumerate(indices):
        if not tick or index != indices[tick-1]:
            yield f'{tick*100/len(indices):.7f}%{{background-position:{position(index)}}}'
    yield f'100%{{background-position:{position(indices[-1])}}}}}'
    yield '@media (prefers-reduced-motion:no-preference){'
    yield (selector + ':is(:hover,:focus-visible)::before,#chat-panel #chat-length' +
           f'[data-chat-icon="{i}"]::before{{animation:{name} {25*len(indices)}ms step-end 1}}')
    yield (f'#chat-bubbles [data-chat-icon="{i}"]::before{{animation:{name} '
           f'{25*len(indices)}ms step-end infinite}}}}')


def export(client):
    sheet = Image.new('RGB', (SIZE*10, SIZE*15), rgb(MATTE))
    css = ['#chat-panel #chat-gallery:not([hidden]){display:block}',
           ':is(#chat-panel,#chat-bubbles) [data-chat-icon]::before{content:"";display:inline-block;vertical-align:middle;'
           'width:56px;height:56px;background-image:url("icons.png");border-radius:6px}']
    for i, (name, an, ina) in enumerate(sources(client)):
        tiles = list(frames(an))
        for j, (left, top, pixels) in enumerate(tiles):
            for x, y, keep, value in pixels:
                u, v = left + x + 26, top + y + 48
                require(0 <= u < SIZE and 0 <= v < SIZE, 'Emote overflow')
                sheet.putpixel((SIZE*j+u, SIZE*i+v), rgb(blend_rgb565(value, keep, MATTE)))
        css.extend(rules(i, sequence(name, ina, len(tiles))))
    stream = io.BytesIO()
    sheet.save(stream, format='PNG')
    return {'icons.png': stream.getvalue(), 'icons.css': ('\n'.join(css)+'\n').encode('ascii')}


def build(client, folder):
    source, dest = Path(client).resolve(), Path(folder).resolve()
    require(not Path(folder).is_symlink() and not dest.is_relative_to(source)
          and not source.is_relative_to(dest), 'Overlapping directories')
    files = export(source)
    dest.mkdir(parents=True, exist_ok=True)
    require(all(f.name in files and f.is_file() and not f.is_symlink() for f in dest.iterdir()),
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

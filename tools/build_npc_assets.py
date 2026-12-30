"""Export display-only NPCs from the local 1707 client.

npc-placements.json is the published-map subset of s_npc, grouped by map
and sorted by idx. Each row contains [idx, birth_zone_x, birth_zone_y].
N1128 has no client script. An appearance or a script never grants a service.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from effect import decode_effect_an
from ina import parse_ina_bytes, resolve
from sct import crypt, TABLE

PLACEMENTS = Path(__file__).with_name('npc-placements.json')
# Index bytes followed by sorted relative path + SHA256 of each SCT, AN and INA.
SOURCE = '8d1eb5bf5531530b094e3e0927d63452638ed2edb52774e79b384da572dcad01'
LIGHTS = (618, 620)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inputs(client):
    root = Path(client) / 'data'
    index = PLACEMENTS.read_bytes()
    placement = json.loads(index)
    files, people = {}, {}

    def read(name):
        path = root / name
        require(path.is_file() and not path.is_symlink(), 'Missing NPC source ' + name)
        files[name] = path.read_bytes()
        return files[name]

    for group in placement.values():
        for resource, x, y in group:
            require(resource not in people and 0 <= x < 256 and 0 <= y < 256, 'Invalid NPC placement')
            raw = read(f'script/N{resource:04d}.sct')
            # A few scripts have a mismatching header ID. The original filename
            # identifies the resource. Export only its label and visual fields.
            _, name, number, delay, *_ = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()[0].split('\t')
            require(name.strip() and number.isdecimal(), 'Invalid NPC header')
            people[resource] = dict(name=name.strip(), sprite=int(number), pause=3000 if int(delay) else 0)
    sprites = sorted({p['sprite'] for p in people.values()})
    for number in sprites:
        for suffix in ('ina', 'an'):
            read(f'sprite/np{number:03d}.{suffix}')
    digest = sha256(index)
    for name, raw in sorted(files.items()):
        digest.update(name.encode('ascii') + sha256(raw).digest())
    require(digest.hexdigest() == SOURCE, 'Unverified NPC asset set')
    return placement, people, sprites, files


def sheet(number):
    # The three 81-frame aircraft use ~100 MiB decoded. Load only the banks
    # needed by the current map, never all of these on the town entry path.
    if number in (612, 613, 614):
        return f'npc-{number}.png'
    if 574 <= number <= 611:
        return 'npc-towers.png'
    return 'npc-atlas.png'


def light_frames(data):
    # Opaque byte records, not pre-blended art. Retain exact background keep
    # and RGB555 contribution for the existing runtime RGB565 blend.
    from PIL import Image
    for frame in decode_effect_an(data)['frames']:
        image = Image.new('RGBA', (frame['width'], frame['height']))
        pixels = image.load()
        for x, y, keep, word in frame['pixels']:
            pixels[x, y] = (keep, word >> 8, word & 255, 255)
        yield (frame['x'], frame['y'], image)


def compile_sprite(number, files, textures):
    from sprites import an_frames, rgba
    name = f'np{number:03d}'
    source = 'sprite/' + name
    ina = parse_ina_bytes(files[source+'.ina'], source)
    require(ina['enabled'] == [1]+[0]*7 and ina['names'][0] == name, 'Unexpected NPC layers '+name)
    action = ina['actions'][0]
    require(action['id'] == 0, 'Missing NPC idle '+name)
    indices = []
    for step in action['steps']:
        index, mirror = resolve(ina, action, step, 0, 0)
        require(index >= 0 and not mirror and step['layers'][0]['flags'] == 32, 'Unexpected NPC frame '+name)
        indices.append(index)
    raw = files[source+'.an']
    marked = number in LIGHTS
    if marked:
        frames = list(light_frames(raw))
    else:
        frames = an_frames(raw)
    refs = {}
    for index in sorted(set(indices)):
        require(index < len(frames) and frames[index], 'Missing NPC frame '+name)
        frame = frames[index]
        if marked:
            dx, dy, image = frame
        else:
            dx, dy = frame['x'], frame['y']
            image = rgba(frame, (frame['w'], frame['h']))
        # The body pass uses the authored AN anchor. The -7 offset belongs
        # to an earlier pass and would lift the figure off its ground tile.
        refs[index] = len(textures)
        textures.append(dict(dx=dx, dy=dy, w=image.width, h=image.height, image=image))
    return dict(sheet=sheet(number), marked=marked, steps=[refs[i] for i in indices])


def pack(textures, output):
    from PIL import Image
    width, x, y, height = 4096, 0, 0, 0
    for frame in sorted(textures, key=lambda f: -f['h']):
        require(frame['w'] < width, 'NPC frame exceeds sheet width')
        if x + frame['w'] > width:
            x, y, height = 0, y+height+2, 0
        frame.update(sx=x, sy=y)
        x += frame['w'] + 2
        height = max(height, frame['h'])
    require(y+height <= 4096, 'NPC atlas exceeds size budget')
    atlas = Image.new('RGBA', (width, y+height))
    for frame in textures:
        atlas.paste(frame.pop('image'), (frame['sx'], frame['sy']))
    atlas.save(output)
    return dict(width=width, height=y+height, frames=textures)


def build(client, base):
    placement, people, sprites, files = inputs(client)
    groups = defaultdict(list)
    for number in sprites:
        groups[sheet(number)].append(number)
    clips, sheets = {}, {}
    for filename, group in groups.items():
        frames = []
        for number in group:
            clips[number] = compile_sprite(number, files, frames)
        sheets[filename] = pack(frames, base/filename)
    data = dict(version=1, maps=placement, people=people, clips=clips, sheets=sheets)
    from town_assets import attach
    attach(data)
    js = json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('<', '\\u003c')
    (base/'npc-assets.js').write_text('window.NPC_ASSETS='+js+';\n')

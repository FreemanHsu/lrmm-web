"""Publish original shelf slots without granting ownership of display-only goods."""
import json
from pathlib import Path

from PIL import Image
from sprites import png, require, rgba

HERE = Path(__file__).resolve().parent
DISPLAY = HERE / 'town-display.json'


def attach(data):
    catalog = json.loads((HERE.parent / 'server/content/v010.json').read_text())['catalog']
    display = json.loads(DISPLAY.read_text())
    goods = display['goods']
    people = set(map(str, data['people']))
    town = {n['target']: n for n in catalog['town']}
    rows = [row for n in town.values() for row in n.get('lines', ())]
    require(len(town) == len(catalog['town']) and set(display['speech']) <= people,
            'Duplicate contact or orphaned greeting')
    require(set(goods) == {str(row['kind']) for row in rows}, 'Incomplete original shelf')
    for row in rows:
        key = str(row['kind'])
        require(row['price'] > 0 and key in catalog['market']['items'] or
                row['price'] == 0 and goods[key].get('reason'), 'Missing price or stock explanation')
    for n in town.values():
        require([n['id'], *n['foot']] in data['maps'][n['map']], 'Misplaced contact')
    for item in goods.values():
        item.pop('frame', None)
    data.update(town=town, goods=goods, speech=display['speech'])


def shelf_icons(out, data, frames):
    """Keep all prior item coordinates. A separate sheet is only used at the counter."""
    goods = json.loads(DISPLAY.read_text())['goods']
    icons = {kind: row['frame'] for kind, row in goods.items() if 'frame' in row}
    index = {number: i for i, number in enumerate(sorted(set(icons.values())))}
    columns = 24
    atlas = Image.new('RGBA', (columns * 32, 32 * ((len(index) + columns - 1) // columns)))
    positions = {}
    for number, i in index.items():
        frame = frames[number]
        require(frame['kind'] == 'ordinary' and frame['dimensions'] == [30, 30],
                'Unexpected original shelf icon')
        raw = data[frame['payload_offset']:frame['next_offset']]
        x, y = positions[number] = i % columns * 32, i // columns * 32
        icon = rgba(dict(w=30, h=30, payload=raw), (30, 30))
        require(icon.getbbox() is not None, 'Empty shelf icon')
        atlas.paste(icon, (x + 1, y + 1))
    (out / 'shelf.png').write_bytes(png(atlas))
    lines = []
    for kind, number in icons.items():
        x, y = positions[number]
        lines.append(f'.item-icon[data-kind="{kind}"]{{background-image:url(shelf.png);background-position:{-x}px {-y}px}}')
    return lines

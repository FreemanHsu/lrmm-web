"""Resolve the inventory bank of the local 1707 item sprite for published items."""
import json
from pathlib import Path
from PIL import Image
from an_container import parse_an_container
from build_gameplay_assets import rows
from ina import parse_ina_bytes
from sprites import pinned, png, require, rgba


def build(client, base):
    folder = client / 'data/sprite'
    data = pinned(folder / 'it000.an', '1032453d5f6951818d703fb61585cb0c9a1f655d67f9f5742b56a21f0bb89d9e')
    timeline = parse_ina_bytes(pinned(folder / 'it000.ina', 'e1f3107b42a2b8a454d1f662782492ee9612a9ea94c251605f31d4505e8ca6b6'))
    frames = parse_an_container(data)['frames']
    pinned(client / 'data/script/item.sct', '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323')
    lookup = {int(row[0]): divmod(int(row[4]), 10000) for row in rows('item')}
    publication = Path(__file__).resolve().parents[1] / 'server/content/v010.json'
    items = sorted(map(int, json.loads(publication.read_text())['catalog']['market']['items']))
    cols = 24
    atlas = Image.new('RGBA', (cols * 32, 32 * ((len(items) + cols - 1) // cols)))
    css = ['.item-icon{display:inline-block;width:32px;height:32px;flex:none;pointer-events:none;'
           'background-image:url(items.png);background-position:-32px -100%;image-rendering:pixelated}']
    for i, kind in enumerate(items):
        action, tick = lookup[kind]
        step = timeline['actions'][action]['steps'][tick]
        # The first bank contains empty markers. Inventory art is in the second bank.
        frame = frames[timeline['strides'][0] + step['layers'][0]['frame']]
        x, y = i % cols * 32, i // cols * 32
        if frame['kind'] == 'empty_marker':
            # 434 has no image in this bank. Show a distinct text tile.
            css.append(f'.item-icon[data-kind="{kind}"]{{background:#274755;color:#ffdd89;'
                       'font:bold 20px/32px serif;text-align:center}'
                       f'.item-icon[data-kind="{kind}"]::after{{content:"复"}}')
            continue
        require(frame['kind'] == 'ordinary' and frame['dimensions'] == [30, 30], 'Unexpected item frame')
        raw = data[frame['payload_offset']:frame['next_offset']]
        atlas.paste(rgba(dict(w=30, h=30, payload=raw), (30, 30)), (x + 1, y + 1))
        css.append(f'.item-icon[data-kind="{kind}"]{{background-position:{-x}px {-y}px}}')
    out = base / 'ui'
    out.mkdir(exist_ok=True)
    (out / 'items.png').write_bytes(png(atlas))
    from town_assets import shelf_icons
    css.extend(shelf_icons(out, data, frames))
    (out / 'items.css').write_text('\n'.join(css) + '\n')

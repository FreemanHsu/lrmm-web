"""Build the 1707 N-panel backgrounds and ordered, map-local help rectangles."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from build_panel_icons import png, require, rgba
from build_world import ALL_MAP_IDS
from protocol import crypt, TABLE
from research_core_icons import an_frames

# SHA256 of sorted (ASCII map ID, SHA256 of mmNNN.an, SHA256 of NNN.sct).
SOURCE = '2ed928e041460c0b768a7507d33fe3c4528fc0ca44c9e702446e5b410a4416ba'
WIDTH, HEIGHT = 280, 140


def hints(raw):
    rows = []
    for line in crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines():
        left, top, right, bottom, label = line.split('\t')
        l, t, r, b = map(int, (left, top, right, bottom))
        require(0 <= l < r <= WIDTH and 0 <= t < b <= HEIGHT and label.strip(),
                'Invalid minimap hint')
        rows.append([l, t, r, b, label])
    return rows


def assets(client):
    from PIL import Image
    source = Path(client)/'data'
    fingerprint, inputs = hashlib.sha256(), {}
    for key in sorted(ALL_MAP_IDS):
        paths = (source/f'map/mm{key}.an', source/f'script/{key}.sct')
        # These two original maps ship a background without a hint table.
        background, labels = paths
        require(background.is_file() and not background.is_symlink() and not labels.is_symlink(),
                'Missing or unsafe minimap source for '+key)
        no_hints = key in ('183', '184')
        require(not labels.exists() if no_hints else labels.is_file(), 'Unexpected hint source for '+key)
        frame, script = inputs[key] = (background.read_bytes(), b'' if no_hints else labels.read_bytes())
        fingerprint.update(key.encode('ascii') + hashlib.sha256(frame).digest() + hashlib.sha256(script).digest())
    require(fingerprint.hexdigest() == SOURCE, 'Minimap source set changed')

    atlas = Image.new('RGBA', (WIDTH, HEIGHT * len(inputs)))
    maps = {}
    for i, (key, (raw, script)) in enumerate(inputs.items()):
        frame, = an_frames(raw)
        # Dungeon mm frames have top-left offsets, unlike the centered surface maps.
        dungeon = '081' <= key <= '087'
        require((frame['x'], frame['y'], frame['w'], frame['h']) in
                (((0, 0, 276, 138),) if dungeon else
                ((-138, -69, 277, 139), (-139, -69, 279, 139))), 'Unexpected minimap extent')
        y = i * HEIGHT
        atlas.paste(rgba(frame, (frame['w'], frame['h'])), (2, y+1) if dungeon else (139 + frame['x'], y + 69 + frame['y']))
        maps[key] = dict(y=y, hints=hints(script) if script else [])
    data = json.dumps(dict(width=atlas.width, height=atlas.height, maps=maps),
                      ensure_ascii=False, separators=(',', ':'))
    return {'atlas.png': png(atlas), 'maps.js': ('window.MINIMAPS='+data+';\n').encode()}


def build(client):
    files = assets(client)
    output = ROOT/'web/minimap'
    require(output.resolve() == output and not output.is_relative_to(Path(client).resolve()),
            'Unsafe minimap cache directory')
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        for name, data in files.items():
            path = Path(tmp)/name
            path.write_bytes(data)
            path.replace(output/name)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    build(parser.parse_args().client_root)

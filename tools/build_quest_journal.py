"""Read the original QuestLog directory and the supported 1707 task sheets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from build_panel_icons import png, rgba, require
from protocol import crypt, TABLE
from research_core_icons import an_frames

SHEETS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 104, 105, 106, 107,
          109, 110, 111, 112, 113,
          114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127,
          128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143,
          144, 145, 146, 161, 162, 163, 165, 166, 167, 169, 170,
          189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 212, 213, 214, 215)
# QuestLog.sct followed by the selected quNNNN.an files in SHEETS order.
SOURCE = '8a8b3a755ec10b37d755c4be17a4825176da0bc529d997bd17b24608fb2085fd'


def assets(client):
    data = Path(client)/'data'
    paths = [data/'script/QuestLog.sct', *(data/f'interface/qu{i:04d}.an' for i in SHEETS)]
    require(all(p.is_file() and not p.is_symlink() for p in paths), 'Missing original quest resources')
    raw, *frames = (p.read_bytes() for p in paths)
    require(hashlib.sha256(raw+b''.join(frames)).hexdigest() == SOURCE, 'Quest resources changed')
    entries = {}
    for row in crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines():
        key, category, name = row.split('\t')
        require(key == str(int(key)) and key not in entries and category in ('0','1') and name,
                'Invalid quest directory row')
        entries[key] = dict(group=int(category), name=name)
    require(len(entries) == 228, 'Incomplete quest directory')
    files = {}
    for key, blob in zip(SHEETS, frames):
        frame, = an_frames(blob)
        require((frame['x'], frame['y']) == (-152, -126), 'Unexpected quest sheet origin')
        entries[str(key)]['sheet'] = True
        files[f'{key}.png'] = png(rgba(frame, (305, 252)))
    directory = json.dumps(entries, ensure_ascii=False, separators=(',', ':'))
    files['catalog.js'] = ('window.QUEST_CATALOG='+directory+';\n').encode()
    return files


def build(client):
    files = assets(client)
    output = ROOT/'web/quest-journal'
    require(output.resolve() == output and not output.is_relative_to(Path(client).resolve()),
            'Unsafe quest cache directory')
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        for name, data in files.items():
            path = Path(tmp)/name
            path.write_bytes(data)
            path.replace(output/name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    build(parser.parse_args().client_root)

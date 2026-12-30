"""Pinned 1707 interface art. Each name corresponds to one original AN, not a screenshot."""
import hashlib
import json
from pathlib import Path

from PIL import Image
from sct import TABLE, crypt
from sprites import an_frames, png, require, rgba

# Preserve the original spelling, including "sytem", "comfirm" and "cancle".
WINDOWS = """
minimap mainup mainupfaceout mainuphpbar mainupmpbar A_expbar
mainright QSlotNum1 QSlotNum2 outright outleft
maindown maindown_store maindown_master maindown_core maindown_item maindown_skill
maindown_commu maindown_quest maindown_map maindown_sytem
chatoutline chatinput chatallchat chatguildchat chatguildicon chatwhisper outdown
npcwin npcselect shopwin_ shopwin_button_buy shopwin_button_sell selltext
storewin_ storewin_title_warehouse guild_store_tab_item_down guild_store_tab_core_down
A_button_x A_button_comfirm_up7522 A_button_cancle_up7522 A_select_box A_scroll_bar1
A_button_plus A_button_minus A_button_scrolldown A_button_scrollup A_check2
statuswin invenwin monsterinfo skillwin_New QuestLogMain system_window_main MsgBox
MixSkillWindow MixSkillWindow_status MixSkillMasterIcon
""".split()
SOURCES = [f'interface/{name}.an' for name in WINDOWS] + [
    'sprite/et009.an', 'sprite/fi000.an', 'sprite/fi001.an', 'sprite/skill.an', 'script/monster.sct'
]
SOURCE = '106f03785e865cc4bff8a8377384307820fc903284114a66149c851587ee890c'
QUEST_CARDS = (*range(1, 8), 104, 105, 106, 109, 132, 133, *range(138, 146))
QUEST_SOURCE = '01e8c47ad38ecfd8285496a2e2ae17c3ca5de675f3e6b5e9d8102c37858762ee'


def _verified(client, sources, expected):
    root = Path(client) / 'data'
    fingerprint, inputs = hashlib.sha256(), {}
    for name in sorted(sources):
        path = root / name
        require(path.is_file() and not path.is_symlink(), 'Missing interface source ' + name)
        raw = inputs[path.stem] = path.read_bytes()
        fingerprint.update(name.encode('ascii') + hashlib.sha256(raw).digest())
    require(fingerprint.hexdigest() == expected, 'Interface source set changed')
    return inputs


def verified(client):
    return _verified(client, SOURCES, SOURCE)


def quest_art(client):
    """Original reference cards and tab overlays. Quest text stays server-owned."""
    sizes = {f'qu{number:04d}': (305, 252) for number in QUEST_CARDS}
    sizes.update(QTabBarGQHighLight=(315, 23), QTabBarWQHighLight=(315, 23))
    sources = [f'interface/{name}.an' for name in sizes]
    for name, raw in _verified(client, sources, QUEST_SOURCE).items():
        frame, = an_frames(raw)
        yield name + '.png', png(rgba(frame, sizes[name]))


def portraits(heroes, pets, catalog):
    # One cell per published kind. monster.sct column 3 is the portrait, not
    # the world sprite in column 2. They differ for many later companions.
    source = crypt(catalog, 123, TABLE[500]).decode('gb18030', errors='replace')
    indices = {int(row[0]): int(row[3]) for line in source.splitlines()
               if (row := line.split('\t'))[0].isdigit()}
    edition = Path(__file__).resolve().parents[1] / 'server/content/v010.json'
    kinds = json.loads(edition.read_text())['catalog']['companions']['pets']
    cells = dict(enumerate(an_frames(heroes)))
    require(len(cells) == 4, 'Unexpected hero portraits')
    frames = an_frames(pets)
    for key in kinds:
        kind = int(key)
        index = indices[kind]
        require(0 < kind < 2044 and 0 <= index < len(frames), 'Invalid portrait ID')
        cells[kind + 4] = frames[index]
    atlas = Image.new('RGBA', (40 * 32, 40 * (max(cells) // 32 + 1)))
    for slot, frame in cells.items():
        image = rgba(frame, (frame['w'], frame['h']))
        cell = Image.new('RGBA', (40, 40))
        cell.paste(image, (20 + frame['x'], 20 + frame['y']))
        atlas.paste(cell, (slot % 32 * 40, slot // 32 * 40))
    return atlas


def build(client, base):
    inputs = verified(client)
    folder = Path(base) / 'ui'
    folder.mkdir(parents=True, exist_ok=True)
    faces = portraits(inputs.pop('fi000'), inputs.pop('fi001'), inputs.pop('monster'))
    (folder / 'faces.png').write_bytes(png(faces))
    # Action 0 is the full-size quick slot set. The second row is for buffs.
    icons = Image.new('RGBA', (31 * 30, 30))
    for i, frame in enumerate(an_frames(inputs.pop('skill'))[:31]):
        icons.paste(rgba(frame, (30, 30)), (i * 30, 0))
    (folder / 'skills.png').write_bytes(png(icons))
    for name, raw in inputs.items():
        frame, = an_frames(raw)
        data = png(rgba(frame, (frame['w'], frame['h'])))
        (folder / (name + '.png')).write_bytes(data)
    for name, data in quest_art(client):
        (folder / name).write_bytes(data)

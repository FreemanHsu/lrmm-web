#!/usr/bin/env python3
"""Build the 1707 desktop HUD offline from 1024.ace, ordinary AN and fi000.ina.

Install only verified outputs in the ignored cache. The same installer as the
existing skill sheet checks for conflicting manifest entries and local files.
"""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'docs/original-client/tools'))
from interface_index import records as ace_records
from build_panel_icons import install as install_verified, pinned, png, records, require, rgba
from ina import parse_ina_bytes, resolve
from research_core_icons import an_frames

ACE = 'c89cde79af5059c5b219501c5f9d19e1ceb03d83939527a25753a85458419765'
PORTRAIT_INA = '51998bf16c13a13cbd2b4485f6a15afc2bde49ffa7b4bc6dcf309e934127e949'
PORTRAIT_AN = 'fcc14eb8b1337dd8398e596637a0edb73b695be74f3998bb59a6d35b8fe00ee7'
# Panel and child numbers come from the original layout. Zero is the panel.
ART = {
    (0, 0): ('chatoutline', 'd80e8d56c9f4c57c67996b2b8d2ebe4512f7307b5b28a4e01805840d31a374e4'),
    (1, 0): ('chatinput', '02e05e568cd31fee44a26d0ff4132c3a1453d5f0cb3240b4f38383f0dec7f398'),
    (2, 0): ('minimap', 'ec65e7003be14d263d0b8baeb30a9e5a79759bd5afd3283fca3ab910ba928e30'),
    (3, 0): ('mainright', '5f0f7efa809d9e81d0bc94c976e26ed9ee68709d4cc8a0ee1ab3c506f2f460f3'),
    (3, 1): ('QSlotNum1', '55fa7ab42399f06dbde4a711a69284c1cbcdb96c3f70f755a29e39a8a14a9d18'),
    (3, 2): ('QSlotNum2', 'aebbe454ddabe512281992134b8e5cdd60861ea032e3367c7a3386ff5cf31ec8'),
    (3, 13): ('QSlotNum2_up', '648583ee0295bdc092164eab9a29feb434b38764aa010a1e40dd9cb9da07539a'),
    (3, 14): ('QSlotNum1_up', 'e741cecd10498d9f697c8455fb815abe51c96916b8397a23debe0a99109ec59e'),
    (4, 0): ('outright', 'c12445453b84698d1b70bfd990167a2f3ce81a91191a4be360df83858d420546'),
    (4, 1): ('outleft', '5e03e460293803d93ef1c97683bc1357886cf431bb7f82081aef181fe63114eb'),
    (5, 1): ('mainup', 'e4c8164e60be65a1d6bf768a61a4e2e95c471b6144f4fcbd088d9061df6e04d2'),
    (6, 0): ('mainupfaceout', '41b29c09861c40d322fe440094390bb3bda724330a4a0578fc82698b175ebccc'),
    (9, 1): ('mainuphpbar', '5221d207a30b0cb7dafa13d98d6b873200fa26262a3bda2442c21a22930af37f'),
    (9, 2): ('mainupmpbar', 'dbfa4da4f07f6bbbb99ffcf435d4fb31b5051e68f87466bf1f49052cc2b58210'),
    (9, 3): ('A_expbar', 'ec2bb1809d586f635c391d64bc76a12937a438ee8c785b125b893167de506ac3'),
    (10, 0): ('maindown', 'bf71e8c966cafd7df34108d835c0de6d149655c2f09bc7d9952d88f4337e55c9'),
    (10, 1): ('maindown_store', '16136abd99898fe0f8376e805f0b937160e30b6097e31af055dbee1f9cf66617'),
    (10, 2): ('maindown_master', '9e4b5cba5a90afcabbc21341cf3a779b005c180f532a746f1567b67c3bde6801'),
    (10, 3): ('maindown_core', '196aa485254f008da15b4f8c6a57e0708ab3b95328c9751d66376d64b33629ab'),
    (10, 4): ('maindown_item', 'c3adcbbe07051fa4733968da148f22b66eb45a7a7aad754a5344fa4e11990529'),
    (10, 5): ('maindown_skill', '34cf3fc669f408aa41455a6e7bb4ff551ab8d99e857d0cd70dbddfb5e055103f'),
    (10, 6): ('maindown_commu', '7cd0a74d306b45903d0d947e05155b96f9aca3c6c656486e3b72835936807b0c'),
    (10, 7): ('maindown_quest', 'ee193009596988e80ec2c70a7a877a66aa17398bc611ae6f0d868e203f193c2c'),
    (10, 8): ('maindown_map', 'e89bff612e8481263cd65e5a0cd3e26c87244d4009f6e91b1d8b108883cd41c4'),
    (10, 9): ('maindown_sytem', '1d8c87c6a6d16f2194965a85f56679a3668aaeac8315206dceb958e7cfae26be'),
    (11, 0): ('statuswin', 'f5b2dfc4ed068942cd6a70ad7c46e944a0939f43d1775202e7573a0a571d8deb'),
    (13, 0): ('invenwin', '4815da21eef639bea482b97ef8dbbcba421fec754a46b10cd88fb25e7acff10d'),
    (16, 0): ('system_window_main', '0868f56690b66092ebe7f83ce24caf57f3755f76085302fef461243e1b32f0b3'),
    (17, 0): ('npcwin', '57bc44807735a70bb1e0ab06d254ca109ce30724975d2797f18c6e388153ad6b'),
    (17, 3): ('A_scroll_bar1', 'f6834e31d67d5ad33846033479856e7fb89cade3824c5c33208bf304102006c3'),
    (17, 8): ('npcselect', '7bbcd33c1fb50f44caac23f9f1cd04e4893a2bac958e3f1e5e7ca166239fcfe1'),
}


def interface_art(folder):
    layout = {(p, c): (name, bounds) for p, c, _, _, name, bounds
              in ace_records(pinned(folder / '1024.ace', ACE))}
    images = {}
    # The button hitboxes are shorter than the raised artwork. Keep them
    # separate and validate the CSS geometry against the original rectangles.
    for i, x in enumerate((0, 42, 86, 128, 172, 215, 259, 301, 347)):
        size = ((41, 42, 41, 42, 41, 41, 41, 41, 36)[i], 44 if i == 8 else 43)
        require(layout[10, 10+i][1][2:] == (x, 0, *size), 'P10 button bounds')
    for i in range(10):
        require(layout[3, 3+i][1][2:] == (5, 21+i*33, 31, 31), 'P3 slot bounds')
    for i, x in enumerate((517, 583, 649, 713)):
        require(layout[9-i, 0] == ('mainupfaceout', (x, 15, 0, 0, 58, 58)), 'P6–9 bounds')
        for c in range(1, 4):
            require(layout[9-i, c] == layout[9, c], 'P6–9 gauges')
    for child, rect in ((0, (0, 0, 304, 316)), (9, (249, 22, 39, 27)),
                        (16, (29, 78, 227, 109)), (17, (28, 206, 227, 79))):
        require(layout[17, child][1][2:] == rect, 'P17 dialog bounds')
    require(layout[17, 3][0] == layout[17, 6][0], 'P17 scrollbar pair')
    raised = Image.new('RGBA', (383, 57))
    for key, (stem, sha) in ART.items():
        name, (_, _, dx, dy, w, h) = layout[key]
        require(name == stem, f'Unexpected control at {key}')
        frame, = an_frames(pinned(folder / (stem + '.an'), sha))
        image = rgba(frame, (w, h))
        if key[0] == 10 and key[1]:
            raised.paste(image, (dx, 13 + dy))
        else:
            images[stem] = image
    # P11, P13 and P16. Keep dynamic Chinese text, controls and counts
    # in the DOM. Only unlabelled decoration is shared between windows.
    panel = images.pop('statuswin')
    bag = images.pop('invenwin')
    system = images.pop('system_window_main')
    # CSS border-image uses the outside 16 pixels only. Drop all baked
    # attributes and buttons from the centre, including their labels.
    rim = panel.crop((0, 48, 329, 334))
    rim.paste((0, 0, 0, 0), (16, 16, rim.width-16, rim.height-16))
    images.update({
        'window-crest': panel.crop((0, 0, 52, 48)),
        'window-title': panel.crop((151, 22, 159, 48)),
        'window-rim': rim,
        'window-section': system.crop((27, 70, 35, 90)),
        'window-slot': bag.crop((39, 249, 71, 281)),
        'window-coin': bag.crop((57, 444, 88, 464)),
    })
    images['menu-raised'] = raised
    return images


def hero_art(folder):
    # The four face images are indexed by type, not by the hair tint word.
    ina = parse_ina_bytes(pinned(folder / 'fi000.ina', PORTRAIT_INA))
    frames = an_frames(pinned(folder / 'fi000.an', PORTRAIT_AN))
    action, = ina['actions']
    require(ina['enabled'] == [1] + [0]*7 and ina['names'][0] == 'fi000'
            and action['id'] == 0 and len(action['steps']) == len(frames) == 4,
            'Unexpected hero portrait table')
    images = {}
    for i, step in enumerate(action['steps']):
        require(resolve(ina, action, step, 0, 0) == (i, False), 'Unexpected portrait reference')
        images[f'hero-{i}'] = rgba(frames[i], (40, 40))
    return images


def build(client):
    data = client / 'data'
    images = interface_art(data / 'interface')
    images.update(hero_art(data / 'sprite'))
    return {f'native-hud/{name}.png': png(image) for name, image in images.items()}


def install(root, assets, check):
    require(not (root / 'web/native-hud').is_symlink(), 'Refuse symlink cache')
    install_verified(root, assets, check)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--install', action='store_true')
    args = parser.parse_args()
    assets = build(args.client_root.expanduser())
    install(ROOT, assets, args.check)
    print(json.dumps(records(assets), indent=2))

#!/usr/bin/env python3
"""Build pinned 1707 skill and main-menu sprites, with an opt-in manifest delta.

Only reads the specified static resources. No launcher, account, network or user
settings. Use --stage to preview without installing. --install never replaces a
different cache entry. --check compares the two PNGs and manifest records.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from PIL import Image
from build_skill_catalog import build_catalog
from ina import parse_ina_bytes, resolve
from research_core_icons import an_frames, pixels

# game.ace P10.2–5,7–8. The community and mall controls do not mean private
# chat or NPC shop. Keep those buttons text-only on the web.
MENU = (
    (2, 'CHARACTER', 'master', '9e4b5cba5a90afcabbc21341cf3a779b005c180f532a746f1567b67c3bde6801'),
    (3, 'CORE', 'core', '196aa485254f008da15b4f8c6a57e0708ab3b95328c9751d66376d64b33629ab'),
    (4, 'INVEN', 'item', 'c3adcbbe07051fa4733968da148f22b66eb45a7a7aad754a5344fa4e11990529'),
    (5, 'SKILL', 'skill', '34cf3fc669f408aa41455a6e7bb4ff551ab8d99e857d0cd70dbddfb5e055103f'),
    (8, 'MAP', 'map', 'e89bff612e8481263cd65e5a0cd3e26c87244d4009f6e91b1d8b108883cd41c4'),
    (7, 'QUEST', 'quest', 'ee193009596988e80ec2c70a7a877a66aa17398bc611ae6f0d868e203f193c2c'),
)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, '1707 fingerprint mismatch: ' + path.name)
    return data


def menu_ids(raw):
    # Same fixed records as original-client/tools/interface_index.py.
    offset, result = 4, {}
    for panel in range(struct.unpack_from('<I', raw)[0]):
        count = struct.unpack_from('<I', raw, offset + 706)[0]
        for child in range(count + 1):
            if panel == 10 and 2 <= child <= 8:
                uid = raw[offset:offset+200].split(b'\0')[0].decode('ascii')
                name = raw[offset+459:offset+560].split(b'\0')[0].decode('ascii')
                result[child] = uid, name, struct.unpack_from('<ii', raw, offset + 576)
            offset += 710 if child == 0 else 706
    require(offset == len(raw), 'game.ace trailing data')
    return result


def rgba(frame, size):
    require(frame and (frame['w'], frame['h']) == size, 'AN extent mismatch')
    result = Image.new('RGBA', size)
    for x, y, word in pixels(frame):
        result.putpixel((x, y), tuple((word >> bit & 31) * 255 // 31 for bit in (10, 5, 0)) + (255,))
    require(result.getbbox(), 'Empty sprite')
    return result


def png(image):
    data = io.BytesIO()
    image.save(data, format='PNG', compress_level=9)
    return data.getvalue()


def build(client):
    data = client / 'data'
    catalog = build_catalog(data / 'script/skillinfo.sct')['entries']
    sprites = data / 'sprite'
    animations = parse_ina_bytes(pinned(sprites / 'skill.ina',
        'bcf4390d4828ef1c19a5efa3948894d42f0f3c0cfbfcc2432603c50b7d3cc9c1'))
    frames = an_frames(pinned(sprites / 'skill.an',
        '5b2a5d218eee17a178914af652ce09761c65d34f0007f60a4271432abc2d7441'))
    require(animations['enabled'] == [1] + [0]*7 and animations['names'][0] == 'skill'
            and animations['directions'] == 1 and len(frames) == 62
            and [a['id'] for a in animations['actions']] == [0, 1], 'Unexpected skill layers')
    # 1707 client 46ee70–8e and 471e15–2d both draw action 0 at skill ID
    # minus one. 46d7ba–d9 uses action 1 for compact art. Keep the native
    # compact size for the web pickers, with transparent vertical gutters.
    panel = Image.new('RGBA', (31*30, 30+36))
    choices = Image.new('RGBA', (20, 31*48))
    for action, side in zip(animations['actions'], (30, 20)):
        require(len(action['steps']) == 31, 'Unexpected skill count')
        for step, record in enumerate(action['steps']):
            index, flip = resolve(animations, action, record, 0, 0)
            require(not flip and index == action['id']*31 + step, 'Unexpected skill mapping')
            image = rgba(frames[index], (side, side))
            if catalog[str(step+1)]['scope'] != 'character':
                continue
            if action['id'] == 0:
                panel.paste(image, (step*30, 0))
            else:
                choices.paste(image, (0, step*48+14))

    interface = data / 'interface'
    controls = menu_ids(pinned(interface / 'game.ace',
        '1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca'))
    for i, (child, suffix, key, sha) in enumerate(MENU):
        name = 'maindown_' + key + '.an'
        require(controls[child] == ('ID_SUB_MENU_' + suffix, Path(name).stem, (42, 57)), 'Menu control mismatch')
        frame, = an_frames(pinned(interface / name, sha))
        # Remove the baked-in text strip. Preserve original RGB555 pixels.
        panel.paste(rgba(frame, (42, 57)).crop((0, 0, 42, 36)), (i*42, 30))
    return {'gameplay/panel-icons.png': png(panel), 'gameplay/skill-choice.png': png(choices)}


def records(assets):
    return {name: {'bytes': len(blob), 'sha256': digest(blob)} for name, blob in assets.items()}


def install(root, assets, check):
    manifest = root / 'assets-manifest.json'
    web = root / 'web'
    require(not any(p.is_symlink() for p in (manifest, web, web/'gameplay')), 'Refuse symlink targets')
    raw = manifest.read_bytes()
    previous = json.loads(raw)
    files = previous['files']
    new = records(assets)
    missing = []
    for name, record in new.items():
        path = web / name
        require(not path.is_symlink(), 'Refuse symlink: ' + name)
        if name in files:
            require(files[name] == record, 'Manifest conflict: ' + name)
        else:
            require(not check, 'Missing manifest entry: ' + name)
        if path.exists():
            require(path.read_bytes() == assets[name], 'Cache conflict: ' + name)
        else:
            require(not check, 'Missing local sprite: ' + name)
            missing.append(name)
    if check:
        return
    files.update(new)
    after = (json.dumps(previous, ensure_ascii=False, indent=2) + '\n').encode()
    require(manifest.read_bytes() == raw, 'Manifest changed during build')
    for name in missing:
        target = web / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(assets[name])
    if after != raw:
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
            tmp.write(after)
        path = Path(tmp.name)
        try:
            require(manifest.read_bytes() == raw, 'Concurrent manifest change')
            path.chmod(manifest.stat().st_mode & 0o777)
            os.replace(path, manifest)
        finally:
            path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--stage', type=Path, help='New empty directory for PNGs and manifest delta')
    group.add_argument('--check', action='store_true')
    group.add_argument('--install', action='store_true', help='Add two verified files and matching manifest records')
    args = parser.parse_args()
    assets = build(args.client_root)
    if args.stage:
        args.stage.mkdir(parents=True, exist_ok=False)
        for name, data in assets.items():
            path = args.stage / 'web' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (args.stage / 'manifest-delta.json').write_text(json.dumps(records(assets), indent=2)+'\n')
    else:
        install(ROOT, assets, args.check)
    print(json.dumps(records(assets), indent=2))


if __name__ == '__main__':
    main()

"""Build game resources offline or verify an installed Web directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT/'tools'
WORLD = ROOT/'server/world'
WEB = ROOT/'web/assets'
FILES = json.loads((ROOT/'assets-manifest.json').read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checked(root, name):
    path = root/name
    if Path(name).is_absolute() or not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError(f'Unsafe resource path {name}')
    return path


def verify(root):
    classic = json.loads((ROOT/'server/internal/httpapi/classic.json').read_text())
    for name, expected in classic.items():
        if FILES.get(name) != expected:
            raise ValueError(f'Publication and server disagree on {name}')
    for name, expected in FILES.items():
        path = checked(root, name)
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f'Missing or mismatched resource {name}')
    print(f'Checked {len(FILES)} game resources')


def music(client, out):
    catalog = json.loads((TOOLS/'music.json').read_text())
    folder = out/'map-bgm'
    folder.mkdir()
    for track in catalog['tracks']:
        name = track + '.mp3'
        shutil.copyfile(client/'data/bgm'/name, folder/name)
    body = json.dumps(catalog, separators=(',', ':'))
    (folder/'map-bgm-assets.js').write_text('window.MAP_BGM_ASSETS=' + body + ';\n')


def build(client, base, overlay):
    # The image readers bind the client data directory at import time.
    os.environ['LRMM_CLIENT_ROOT'] = str(client)
    sys.path[:0] = [str(TOOLS), str(ROOT), str(WORLD/'v010')]
    import build_interface_assets
    import build_item_icons
    import build_npc_assets
    import build_map_motion
    import build_gear_motion
    import build_hair
    import build_gameplay_assets
    import build_minimap_assets
    import build_world
    import characters
    from assemble import compile_package

    base.mkdir()
    music(client, base)
    characters.build(client, base)
    build_interface_assets.build(client, base)
    build_item_icons.build(client, base)
    build_npc_assets.build(client, base)
    build_map_motion.build(client, base)
    build_gear_motion.build(client, base)
    build_hair.build(client, base, base)
    build_gameplay_assets.build(base)
    (base/'minimap').mkdir()
    for name, data in build_minimap_assets.assets(client).items():
        (base/'minimap'/name).write_bytes(data)
    for key in build_world.ALL_MAP_IDS:
        build_world.build(key, base, region_profile=build_world.registered_regions.PROFILE)
    subprocess.run([sys.executable, '-B', WORLD/'export_frontier.py', client, base], check=True)
    subprocess.run([sys.executable, '-B', WORLD/'v010/export.py', client,
                    '--web', base, '--output', overlay], check=True)
    blob, manifest = compile_package(base, overlay)
    if blob != (ROOT/'server/internal/maps/atlas.json').read_bytes():
        raise ValueError('Movement atlas differs from game server')
    expected = json.loads((WORLD/'v010/manifest.json').read_text())
    if json.loads(json.dumps(manifest)) != expected:
        raise ValueError('Extension manifest mismatch')
    for name in expected['files']:
        target = checked(base, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        checked(overlay, name).replace(target)


def install(source):
    verify(source)
    changes = []
    for name, expected in FILES.items():
        dest = checked(WEB, name)
        if not dest.exists() or digest(dest) != expected:
            changes.append(name)
    if not changes:
        return
    backup = Path(tempfile.mkdtemp(dir=ROOT/'var', prefix='previous-assets-'))
    print(f'Installing {len(changes)} resources. Previous files saved under {backup}')
    for name in changes:
        dest = WEB/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            (backup/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dest, backup/name)
        (source/name).replace(dest)
    verify(WEB)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--client-root', type=Path, help='Client directory containing data/')
    args = parser.parse_args()
    if args.check:
        verify(WEB)
        return
    client = args.client_root.expanduser().resolve()
    if not __debug__ or not (client/'data').is_dir() or ROOT.is_relative_to(client):
        parser.error('Use a separate client directory with data/ and run without -O')
    var = checked(ROOT, 'var')
    var.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=var, prefix='assets-') as tmp:
        base = Path(tmp)/'base'
        build(client, base, Path(tmp)/'extension')
        install(base)


if __name__ == '__main__':
    main()

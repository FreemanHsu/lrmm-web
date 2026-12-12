#!/usr/bin/env python3
"""Extract the 1707 server and character selection screens, offline.

R03 and R05 show the 1024×768 layouts. The ACE child coordinates refer to
the centered 800×600 region. Keep the web buttons and names as live text.
"""
import argparse
import json

from pathlib import Path

from build_native_hud import ROOT, ace_records
from build_panel_icons import install as install_verified, pinned, png, records, require, rgba
from ina import parse_ina_bytes, resolve
from research_core_icons import an_frames

BACKGROUNDS = {
    'et019': ('ff5f15073998e6e2fadfdd385a71f70855a398fd62cef0a1f8d30fc6f945a33c',
              'ef0c9aee665ae12b924b42daf0142211d880680db3225d345b3df23bc3bfab85', 4),
    'et023': ('cab3c97c0a9830f9a1a9073d40099dfb06219f4468907e6c25cb84f19a43496e',
              '094f60c1fa270c2d1b0f2322a1ceaf54d8ea7f9d68c637951bd97e929da7b4c9', 1),
}
SERVER = 'd3095de9de18a86f5abc45d65a62617a36e0f848b94092192b64cb17471de96b'
SELECTION = '240e72db2b07297b904d9401f22db77c45611c53428c4504d0acd4d18ec0bbc7'
PANELS = {
    'ServerSelect': 'a8903078a92c5aff235ce6f1294e8d4c6bab3052b0b67f8fed2dcb4670ac6b9f',
    'in038': '86eeda73e1b1e6092a00619e751d81948f1de1b674eca12b7563c650f36bed7f',
    'in034': 'b72fabf4a8568d25e65f4461311b4334d5b01df059f8bdc23eb686e466ed4f6a',
    'in021': '8dde499f8bd33a74b064d241bb2b0a6fcdebdc3107e1c8d23444f7ee54868abc',
}


def background(folder, stem):
    ina_sha, an_sha, count = BACKGROUNDS[stem]
    ina = parse_ina_bytes(pinned(folder / (stem + '.ina'), ina_sha))
    frames = an_frames(pinned(folder / (stem + '.an'), an_sha))
    action, = ina['actions']
    require(ina['names'][0] == stem and ina['enabled'] == [1] + [0]*7
            and ina['directions'] == 1 and action['id'] == 0
            and len(action['steps']) == len(frames) == count, 'Unexpected entry animation')
    for i, step in enumerate(action['steps']):
        require(resolve(ina, action, step, 0, 0) == (i, False), 'Unexpected background index')
        require(frames[i]['payload'] == frames[0]['payload'], 'Distinct animation frames')
    return rgba(frames[0], (1024, 768))


def build(client):
    ui, sprite = client / 'data/interface', client / 'data/sprite'
    server = dict((c, (name, bounds)) for p, c, _, _, name, bounds in
                  ace_records(pinned(ui / 'ServerSelect.ace', SERVER)) if p == 0)
    selection = dict((c, (name, bounds)) for p, c, _, _, name, bounds in
                     ace_records(pinned(ui / 'selectchr.ace', SELECTION)) if p == 0)
    require(selection[0] == ('in000', (0, 0, 0, 0, 800, 600)), 'Unexpected selection layout')

    def control(layout, child, stem):
        name, (_, _, dx, dy, w, h) = layout[child]
        require(name == stem, f'Expected {stem} at child {child}')
        frame, = an_frames(pinned(ui / (stem + '.an'), PANELS[stem]))
        return rgba(frame, (w, h)), (112+dx, 84+dy)

    server_frame, _ = control(server, 0, 'ServerSelect')
    plaque, _ = control(selection, 16, 'in021')
    workshop = background(sprite, 'et023')
    for child, stem in ((3, 'in034'), (1, 'in038')):
        layer, pos = control(selection, child, stem)
        workshop.alpha_composite(layer, pos)
    # Exclude original baked action labels including character deletion.
    # That operation is intentionally absent. Dynamic web controls occupy
    # the lower band. The server image supplies frame edges only via CSS.
    top = selection[4][1][3] + 84
    return {
        'native-entry/sky.png': png(background(sprite, 'et019')),
        'native-entry/server.png': png(server_frame),
        'native-entry/workshop.png': png(workshop.crop((0, 0, 1024, top))),
        'native-entry/plaque.png': png(plaque),
    }


def install(root, assets, check):
    require(not (root / 'web/native-entry').is_symlink(), 'Refuse symlink cache')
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

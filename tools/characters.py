"""Four character templates, two equipment sets per template."""
import json
import shutil
import tempfile
from pathlib import Path
from PIL import Image
from build_avatar import RENDER_PROFILE, build_avatar
from sprites import an_frames, decode_words, pinned, png, records as ace_records, require, rgba
from ina import parse_ina_bytes, resolve

HEADS = (8569, 10719, 5624, 605)

BACKGROUNDS = {
    'et019': ('ff5f15073998e6e2fadfdd385a71f70855a398fd62cef0a1f8d30fc6f945a33c',
              'ef0c9aee665ae12b924b42daf0142211d880680db3225d345b3df23bc3bfab85', 4),
    'et023': ('cab3c97c0a9830f9a1a9073d40099dfb06219f4468907e6c25cb84f19a43496e',
              '094f60c1fa270c2d1b0f2322a1ceaf54d8ea7f9d68c637951bd97e929da7b4c9', 1),
}

SELECTION = '240e72db2b07297b904d9401f22db77c45611c53428c4504d0acd4d18ec0bbc7'

PANELS = {
    'in038': '86eeda73e1b1e6092a00619e751d81948f1de1b674eca12b7563c650f36bed7f',
    'in034': 'b72fabf4a8568d25e65f4461311b4334d5b01df059f8bdc23eb686e466ed4f6a',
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

def backgrounds(client):
    ui, sprite = client / 'data/interface', client / 'data/sprite'
    selection = dict((c, (name, bounds)) for p, c, _, _, name, bounds in
                     ace_records(pinned(ui / 'selectchr.ace', SELECTION)) if p == 0)
    require(selection[0] == ('in000', (0, 0, 0, 0, 800, 600)), 'Unexpected selection layout')

    def control(layout, child, stem):
        name, (_, _, dx, dy, w, h) = layout[child]
        require(name == stem, f'Expected {stem} at child {child}')
        frame, = an_frames(pinned(ui / (stem + '.an'), PANELS[stem]))
        return rgba(frame, (w, h)), (112+dx, 84+dy)

    workshop = background(sprite, 'et023')
    for child, stem in ((3, 'in034'), (1, 'in038')):
        layer, pos = control(selection, child, stem)
        workshop.alpha_composite(layer, pos)
    top = selection[4][1][3] + 84
    return {
        'native-entry/sky.png': png(background(sprite, 'et019')),
        'native-entry/workshop.png': png(workshop.crop((0, 0, 1024, top))),
    }


def tint_word(word, tint, output_format):
    """4543e0/454610: masked RGB555 channels, low B5 intensity, integer /31.

    These sprite blitters MASK tint bit15, unlike the separate core-icon path.
    65535 is handled by the caller's uncolored branch and is not accepted here.
    """
    require(type(word) is int and 0 <= word <= 65535, 'Invalid source word')
    require(type(tint) is int and 0 <= tint < 65535, 'Invalid explicit tint')
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    r, g, b = ((word & 31) * (tint >> shift & 31) // 31 for shift in (10, 5, 0))
    return (r << 10 | g << 5 | b) if output_format == 'RGB555' else (r << 11 | g << 6 | b)

def pixel(word, output_format):
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    if word is None:
        return (0, 0, 0, 0)
    if output_format == 'RGB555':
        return tuple((word >> s & 31) * 255 // 31 for s in (10, 5, 0)) + (255,)
    return ((word >> 11 & 31) * 255 // 31, (word >> 5 & 63) * 255 // 63,
            (word & 31) * 255 // 31, 255)

def source_color(word, output_format, tint=None):
    """Ordinary sprites: null skips; zero overwrites; 565 green low bit stays 0."""
    require(output_format in ('RGB555', 'RGB565'), 'Unsupported output format')
    if word is None:
        return None
    require(type(word) is int and 0 <= word <= 65535, 'Invalid source word')
    if tint is not None:
        return tint_word(word, tint, output_format)
    if output_format == 'RGB555':
        return word
    return ((word >> 10 & 31) << 11) | ((word >> 5 & 31) << 6) | (word & 31)

def draw_order(step, direction=0):
    """45b900: order 0..7, first matching target layer, even if disabled."""
    return [next((i for i, layer in enumerate(step['layers'])
                  if layer['order'][direction] == order), None) for order in range(8)]

def creation_mapping(ina, character_type):
    require(type(character_type) is int and character_type in range(4), 'Unsupported type')
    require(ina['directions'] == 8 and ina['enabled'] == [0, 0, 1, 0, 1, 0, 0, 0],
            'Unexpected original enabled layers')
    require(ina['names'][2] == f'he{character_type}00' and
            ina['names'][4] == f'hh{character_type}00', 'Unexpected original layer names')
    actions = [a for a in ina['actions'] if a['id'] == 0]
    require(len(actions) == 1, 'Missing or duplicate creation action 0')
    action, step = actions[0], actions[0]['steps'][0]
    mapping = {1: (2, 'hb'), 2: (2, 'he'), 4: (4, 'hh')}
    result = []
    for target in draw_order(step):
        if target not in mapping:
            continue
        timeline, prefix = mapping[target]
        rec = step['layers'][timeline]
        require(rec['frame'] >= 0 and rec['flags'] == 32, 'Unsupported creation visibility/flags')
        require(rec['raw_aux'] == [0, 0, 0], 'Unsupported creation placement offset')
        frame, mirror = resolve(ina, action, step, timeline, 0)
        require(frame == 0 and not mirror, 'Unsupported creation frame/mirror')
        result.append(dict(layer=target, timeline_layer=timeline, frame=frame, mirror=mirror,
                           order=step['layers'][target]['order'][0],
                           an=f'data/sprite/{prefix}{character_type}00.an',
                           stride=ina['strides'][timeline], banks=ina['banks'][timeline],
                           flags=rec['flags'], rotation=rec['rotation'], raw_aux=rec['raw_aux'],
                           tint='avatar_head' if target == 4 else None))
    require({r['layer'] for r in result} == {1, 2, 4}, 'Missing creation layer in draw order')
    return step, result

def compose(parts, bounds, tint, output_format):
    """Ordered opaque overwrite, preserving transparency and the original anchor."""
    left, top, right, bottom = bounds
    width, height = right - left, bottom - top
    require(width > 0 and height > 0, 'Invalid canvas bounds')
    canvas = [None] * (width * height)
    for ref, words in parts:
        x, y = ref['source_xy']
        w, h = ref['w'], ref['h']
        require(len(words) == w * h and left <= x and top <= y and
                x + w <= right and y + h <= bottom, 'Layer outside canvas')
        for i, word in enumerate(words):
            if word is not None:
                canvas[(y - top + i // w) * width + x - left + i % w] = source_color(
                    word, output_format, tint if ref['layer'] == 4 else None)
    return canvas

def compile_packs(client_root, folder, combinations):
    for character_type, weapon, armor, color, basis in combinations:
        with tempfile.TemporaryDirectory(dir=folder, prefix='.build-') as temporary:
            actor = build_avatar(client_root, temporary, character_type, weapon, armor, color)
            actor['build_basis'] = basis
            (Path(temporary) / 'avatar.json').write_text(json.dumps(actor, ensure_ascii=False, indent=2) + '\n')
            shutil.copytree(temporary, folder / actor['key'], dirs_exist_ok=True)

def collect_catalog(folder):
    """Publish only packs rebuilt under the corrected layer/empty contract."""
    catalog = {}
    for path in sorted(folder.glob('*/avatar.json')):
        actor = json.loads(path.read_text())
        if actor.get('render_profile') != RENDER_PROFILE:
            continue
        rendering = actor.get('color_rendering', {})
        color = actor.get('color')
        if type(color) is not int or not 0 <= color <= 65535 or rendering.get('layer') != 4:
            continue
        if rendering.get('mode') != ('original_pixels' if color == 65535 else 'hair_tint'):
            continue
        if color != 65535 and not actor.get('key', '').endswith(f'-c{color}-{RENDER_PROFILE}'):
            continue
        key = f"{actor['character_type']}:{actor['equipment']['weapon']['item']}:{actor['equipment']['armor']['item']}:{actor.get('color',65535)}"
        runtime = {name: actor[name] for name in ('key', 'atlas', 'atlas_columns', 'tile_width', 'tile_height',
                   'anchor', 'character_type', 'equipment', 'limitations', 'supported', 'render_profile', 'color_rendering')}
        runtime['color'] = color
        if 'build_basis' in actor:
            runtime['build_basis'] = actor['build_basis']
        runtime['clips'] = [{k: v for k, v in clip.items() if k in ('action', 'direction', 'duration_ms')} |
                            {'steps': [{'tile': step['tile'], 'ms': step['ms']} for step in clip['steps']]}
                            for clip in actor['clips']]
        catalog[key] = runtime
    return catalog

def build_portraits(client, out, colors):
    portraits = out/'character-creation'
    portraits.mkdir(exist_ok=True)
    for t, tint in colors:
        ina = parse_ina_bytes((client/f'data/sprite/hg{t}00.ina').read_bytes())
        _, refs = creation_mapping(ina, t)
        parts = []
        for ref in refs:
            frame = an_frames((client/ref['an']).read_bytes())[ref['frame']]
            ref.update(w=frame['w'], h=frame['h'], source_xy=[frame['x'], frame['y']])
            parts.append((ref, decode_words(frame)))
        bounds = [min(r['source_xy'][0] for r in refs), min(r['source_xy'][1] for r in refs),
                  max(r['source_xy'][0]+r['w'] for r in refs), max(r['source_xy'][1]+r['h'] for r in refs)]
        left, top, right, bottom = bounds
        image = Image.new('RGBA', (right-left, bottom-top))
        image.putdata([pixel(w, 'RGB565') for w in compose(parts, bounds, tint, 'RGB565')])
        image.save(portraits/f'type{t}-head{tint}-rgb565.png')


def build(client, out):
    (out/'native-entry').mkdir(exist_ok=True)
    for name, data in backgrounds(client).items():
        (out/name).write_bytes(data)
    build_portraits(client, out, enumerate(HEADS))
    folder = out/'appearance'
    folder.mkdir(exist_ok=True)
    compile_packs(client, folder, [(t, w, 0, tint, 'starter') for t,tint in enumerate(HEADS) for w in (0,5911+t)])
    catalog = collect_catalog(folder)
    require(len(catalog) == 8, 'Incomplete character templates')
    (out/'avatar-assets.js').write_text('window.LRMM_AVATARS='+json.dumps(catalog,separators=(',',':'))+';\n')

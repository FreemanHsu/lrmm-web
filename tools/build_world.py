"""XMP map export, matched to 1707 loader and ground drawing code.
Never infer collision from the appearance of an image. Original files stay intact.
"""
import base64, hashlib, json, re, struct
from collections import Counter
from ina import resolve
from ina_enabled_projection import PROFILE, load_map_ina, validate_profile
from map_object_assets import decode_map_an, map_texture, static_bounds_texture
import map_initial_reference as initial_reference
import map_region_assets as region_assets
import map_registered_regions as registered_regions


def xsr_resource(name):
    """Map the reviewed, NUL-fitting XMP name subset to native type-8 assets.

    1707 0x431210 extracts decimal digits before the last dot; 0x431920
    passes that integer to type 8, whose 0x45aed1 path uses ob%03d.ina.
    Keep other native spellings/paths and unterminated 16-byte names unsupported.
    See T283 for pinned code, constants, and server's table-skip behavior.
    """
    match = re.fullmatch(r'(?:mo|ob)([0-9]{1,9})\.xsr', name, re.IGNORECASE)
    if not match:
        raise ValueError(f'Unsupported resource name: {name}')
    return f'ob{int(match[1]):03d}'


def parse_map(data):
    header_flag, z1, z2, width, height, tile_set, second_set = struct.unpack_from('<B4I2H', data)
    if header_flag not in (0,3) or not (0 < width <= 256 and 0 < height <= 256) or width%2 or height%2:
        raise ValueError('Unsupported XMP header or dimensions')
    if len(data) < 21+width*height*5+4: raise struct.error('Truncated XMP cells')
    cells = list(struct.iter_unpack('<BHH', data[21:21+width*height*5]))
    ground = [cells[(x*2+1)*height+y*2+1][2] for x in range(width//2) for y in range(height//2)]
    p = 21+width*height*5
    count, = struct.unpack_from('<I', data, p); p += 4
    names = [data[p+i*16:p+(i+1)*16].split(b'\0')[0].decode('ascii') for i in range(count)]; p += count*16
    count, = struct.unpack_from('<I', data, p); p += 4
    objects = []
    for i in range(count):
        record = data[p:p+34]
        if len(record) != 34: raise ValueError('Truncated object record')
        ref, = struct.unpack_from('<I', record, 5)
        if ref >= len(names): raise ValueError('Object resource reference outside table')
        resource = xsr_resource(names[ref])
        x, y = struct.unpack_from('<ii', record, 11)
        # 0x450ec0 resets direction to zero; 0x44fee3 writes +0x44 (speed), not +0x46.
        action, step, speed = struct.unpack_from('<HHH', record, 19)
        objects.append(dict(id=i, offset=p, resource=resource,
                            x=x, y=y, action=action, step=step, direction=0, speed=speed,
                            # The loader copies byte 28 into its temporary +38, but
                            # 0x431a10 never transfers it to the actual map object.
                            # That object retains constructor 0x450e11's value 1.
                            visible=True, file_visible=bool(record[28]), category=record[30], fade_enabled=bool(record[33]), raw=list(record)))
        p += 34
    return dict(header_flag=header_flag, width=width, height=height, tile_set=tile_set, second_set=second_set,
                cells=cells, ground=ground, objects=objects, tail_offset=p, tail=data[p:])


MAPS = {'057': {'label':'马吉利塔','spawn':[101,85],'pet_spawn':[99,85]},
        '111': {'label':'布迈','spawn':[202,115],'pet_spawn':[201,115]},
        '112': {'label':'象牙海岸','spawn':[25,182],'pet_spawn':[26,182]},
        '130': {'label':'地图130','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '017': {'label':'米格瑞塔东海岸','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '059': {'label':'米格瑞塔','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '023': {'label':'米格瑞塔南部草原','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '114': {'label':'寂静废墟','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '113': {'label':'伊斯凯森林','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '003': {'label':'马吉利塔北部','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '006': {'label':'马吉利塔西海岸','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '002': {'label':'黑尔斯波入口','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '063': {'label':'黑尔斯波','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '025': {'label':'彼斯克罗','reference_profile':initial_reference.PROFILE,'preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}},
        '014': {'label':'伊斯拉布湿地','preview': {
            'purpose':'offline preview only, not server spawn',
            'selection':'nearest-center-clear-3x3', 'blocked_mask':7}}}


# Keep the base preview order and append lazy maps without changing MAPS defaults.
ALL_MAP_IDS = (*MAPS, *registered_regions.FRONTIER_IDS)


def preview_positions(m, spec):
    """Choose offline demonstration cells; never infer a server entry position.

    Existing maps retain their calibrated preview points. Automatic selection uses
    all three collision bits and a clear 3x3 neighborhood for adjacent actors.
    Squared distance to the grid center, then x/y order, makes ties reproducible.
    """
    if 'preview' not in spec:
        return dict(spawn=spec['spawn'], pet_spawn=spec['pet_spawn'])
    policy = spec['preview']
    if policy['selection'] != 'nearest-center-clear-3x3' or policy['blocked_mask'] != 7:
        raise ValueError('Unsupported offline preview policy')
    width, height = m['width'], m['height']
    if len(m['cells']) != width * height:
        raise ValueError('Incomplete preview collision grid')
    candidates = ((x, y) for x in range(1, width-1) for y in range(1, height-1)
                  if all(not (m['cells'][(x+dx)*height+y+dy][0] & 7)
                         for dx in (-1, 0, 1) for dy in (-1, 0, 1)))
    point = min(candidates, key=lambda p: ((2*p[0]-width+1)**2 +
                                         (2*p[1]-height+1)**2, p[0], p[1]),
                default=None)
    if point is None:
        raise ValueError('No clear 3x3 neighborhood for offline preview')
    x, y = point
    return dict(spawn=[x, y], pet_spawn=[x-1, y], preview=dict(policy))

def build(map_id='057', output_dir=None, *, ina_profile=None, reference_profile=None, region_profile=None):
    region_export = registered_regions if region_profile == registered_regions.PROFILE else region_assets
    region_export.validate_profile(region_profile, map_id=map_id, ina_profile=ina_profile,
                                   reference_profile=reference_profile)
    validate_profile(ina_profile)
    initial_reference.validate_profile(reference_profile)
    spec = MAPS.get(map_id)
    if spec is None:
        if map_id not in registered_regions.FRONTIER_IDS or region_export is not registered_regions:
            raise ValueError('Map needs an explicit preview policy')
        spec = dict(label=registered_regions.frontier()[map_id]['label'], preview=MAPS['017']['preview'])
    from decode import ROOT, OUT, tiles
    from pathlib import Path
    OUT = Path(output_dir) if output_dir is not None else OUT
    from PIL import Image
    folder=OUT if map_id=='057' else OUT/'maps'/map_id
    folder.mkdir(parents=True,exist_ok=True)
    prefix='' if map_id=='057' else f'maps/{map_id}/'
    path = ROOT/'map'/f'{map_id}.xmp'; map_data = path.read_bytes(); m = parse_map(map_data)
    regions = region_export.prepare(map_id, map_data, m,
        lambda relative: (ROOT/relative).read_bytes(), profile=region_profile)
    # Only registered 025 needs T306's pinned initial-action projection.
    # The raw audit path (no regions) still rejects the missing actions.
    if regions and 'reference_profile' in spec:
        reference_profile = spec['reference_profile']
    references = initial_reference.prepare(map_id, map_data, m,
        lambda relative: (ROOT/relative).read_bytes(), profile=reference_profile)
    preview = preview_positions(m, spec)
    frames = tiles(f"{m['tile_set']}.tile")
    atlas = Image.new('RGBA', (16*128, ((len(frames)+15)//16)*64))
    for i, frame in enumerate(frames):
        assert frame.width <= 128 and frame.height <= 64
        atlas.alpha_composite(frame, (i%16*128, i//16*64))
    assert all(0 <= n < len(frames) for n in m['ground'])
    atlas.save(folder/'ground-atlas.png')
    cache = {}; textures = []; unique = {}; objects = []; source_paths = {path, ROOT/'tile'/f"{m['tile_set']}.tile"}
    if regions:
        source_paths.add(ROOT/'script/map.sct')
    if references:
        source_paths.update(ROOT/p for p in references['diagnostic']['source_sha256'])
    for original in m['objects']:
        o = references['objects'].get(original['id'], original) if references else original
        name = o['resource']
        if name not in cache:
            ip = ROOT/'objects'/f'{name}.ina'
            ina_data = (references['source_bytes'].get(f'objects/{name}.ina') if references else None)
            if ina_data is None:
                ina_data = ip.read_bytes()
            an_path = ROOT/'objects'/f'{name}.an'
            an_data = references['source_bytes'].get(f'objects/{name}.an') if references else None
            if an_data is None and ina_profile == PROFILE and name == 'ob138':
                an_data = an_path.read_bytes()
            ina = load_map_ina(name, ina_data, an_data, profile=ina_profile, source=str(ip))
            # Every used map object has one enabled image layer in this fixture.
            assert ina['enabled'] == [1,0,0,0,0,0,0,0], name
            if an_data is None:
                an_data = an_path.read_bytes()
            cache[name] = (ina, decode_map_an(an_data))
            source_paths.update([ip, ROOT/'objects'/f'{name}.an'])
        ina, images = cache[name]
        action = next(a for a in ina['actions'] if a['id'] == o.get('effective_action', o['action']))
        step = action['steps'][o['step']]
        assert o['direction'] < ina['directions']
        idx, flip = resolve(ina, action, step, 0, o['direction'])
        row = references['rows'].get(o['id']) if references else None
        if row:
            initial_reference.validate_resolution(o, row, ina, idx, flip)
        no_write = row is not None and not row['frame_in_bounds']
        if no_write:
            texture = static_bounds_texture(o, row, ina, idx, flip)
        else:
            assert 0 <= idx < len(images), (name, idx)
        key = (name, idx, flip)
        if key not in unique:
            unique[key] = len(textures)
            textures.append(texture if no_write else map_texture(images[idx], name, idx, flip, o, ina))
        elif not no_write and isinstance(images[idx], dict):
            # Validate every marked placement; ordinary atlas images (including
            # mirrors) are still materialized only once per unique texture.
            map_texture(images[idx], name, idx, flip, o, ina)
        if o['category'] not in (0,1,2): raise ValueError('Unknown draw category')
        o['texture'] = unique[key]; objects.append(o)
    # Shelf packing retains original anchor offsets, without padding each object to a giant cell.
    x = y = row_h = 0; width = 2048
    for t in textures:
        if 'render_kind' in t: continue
        im = t['image']
        if x+im.width > width: x=0; y+=row_h+2; row_h=0
        t.update(sx=x, sy=y, w=im.width, h=im.height)
        x += im.width+2; row_h=max(row_h,im.height)
    packed = Image.new('RGBA', (width,max(1,y+row_h)))
    for t in textures:
        if 'image' in t: packed.alpha_composite(t.pop('image'), (t['sx'],t['sy']))
    packed.save(folder/'objects-atlas.png')
    flags = bytes(c[0] for c in m['cells'])
    result = dict(map=map_id,label=spec['label'],header_flag=m['header_flag'],width=m['width'],height=m['height'],tile_set=m['tile_set'],
                  flags_b64=base64.b64encode(flags).decode(),
                  metadata_b64=base64.b64encode(struct.pack('<'+str(m['width']*m['height'])+'H',*(c[1] for c in m['cells']))).decode(),
                  ground=m['ground'],textures=textures,objects=objects,
                  **preview,
                  ground_atlas=prefix+'ground-atlas.png',objects_atlas=prefix+'objects-atlas.png')
    if regions:
        result['region_metadata'] = regions
    if references:
        result['initial_reference_projection'] = references['diagnostic']
    projections = {name: ina['projection'] for name, (ina, _) in cache.items() if 'projection' in ina}
    if projections:
        result['ina_projections'] = projections
    (folder/'world.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    (folder/'world-data.js').write_text('window.MAP_WORLDS = window.MAP_WORLDS || {}; window.MAP_WORLDS['+json.dumps(map_id)+'] = '+json.dumps(result,ensure_ascii=False,separators=(',',':'))+';'+('window.MAP_WORLD = window.MAP_WORLDS["057"];' if map_id=='057' else '')+'\n')
    report = dict(map=map_id,header_flag=m['header_flag'],tile_set=m['tile_set'],grid=[m['width'],m['height']],cells=len(flags),flags=dict(Counter(flags)),
                  walkable_channel_0=sum(not (f&1) for f in flags),ground_tiles=len(m['ground']),
                  objects=len(objects),visible_objects=sum(o['visible'] for o in objects),
                  categories=dict(Counter(o['category'] for o in objects)),fade_enabled_objects=sum(o['fade_enabled'] for o in objects),object_resources=len(cache),
                  object_textures=len(textures),object_refs_validated=len(objects),tail_offset=m['tail_offset'],
                  unparsed_tail_bytes=len(m['tail']),
                  source_sha256={str(p.relative_to(ROOT)):
                      (regions['source_sha256'][str(p.relative_to(ROOT))]
                       if regions and str(p.relative_to(ROOT)) in regions['source_sha256']
                       else hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(source_paths)},
                  limitations=['Visual and navigation validation is limited to exported maps','Map objects held at XMP initial action/step',
                               'Fade trigger and 128/255 opacity recovered; Canvas blend differs from native RGB565 rounding; dynamic collision not implemented',
                               'A* / no corner cutting and pet route planning remain preview policies; integer stepping recovered, runtime speed budgets not calibrated'])
    if regions:
        report['region_metadata'] = regions
        report['unparsed_tail_bytes'] = regions['tail']['suffix_bytes']
        report['limitations'].append('Region export covers geometry and static label only; dynamic EE updates and complete collision are not implemented; background rendering is unverified')
        if regions['tail']['suffix_bytes']:
            report['limitations'].append('Opaque bytes after the region table/background byte are preserved without interpretation')
    if projections:
        report['ina_projections'] = projections
    if references:
        report['initial_reference_projection'] = references['diagnostic']
    if 'preview' in preview:
        report.update({key: preview[key] for key in ('spawn', 'pet_spawn', 'preview')})
    (folder/'world-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='source_sha256'},ensure_ascii=False))
    return result

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--map',default='057',choices=MAPS);parser.add_argument('--output-dir');parser.add_argument('--ina-profile', choices=[PROFILE]);parser.add_argument('--reference-profile', choices=[initial_reference.PROFILE]);parser.add_argument('--region-profile', choices=[region_assets.PROFILE,registered_regions.PROFILE]);args=parser.parse_args()
    build(args.map, output_dir=args.output_dir, ina_profile=args.ina_profile, reference_profile=args.reference_profile, region_profile=args.region_profile)

"""Pinned 1707 map.sct column 5 for the base and expansion maps. No audio transcoding.

Explicit local source/output only. No settings, credentials, playback or network.
Original loop_count999 is provenance, not a chosen browser repeat policy.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True
# Supports both the eventual tools/ location and its isolated var candidate.
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / 'gateway/protocol.py').is_file()
            and (p / 'tools/research_inventory.py').is_file())
PROFILE = 'original1707-route-bgm-v4'
# Only these exact rows are exported. The executable and complete map table
# checks below also apply to maps which share a music number.
MAPS = {'002': 4, '003': 4, '006': 4, '014': 4, '017': 4, '023': 2,
        '025': 4, '057': 101, '059': 3, '063': 5,
        '111': 8, '112': 8, '113': 8, '114': 8, '130': 1}
from map_registered_regions import frontier
MAPS.update((k, row['music']) for k, row in frontier().items())
ENTRY = {'server': 6, 'characters': 0}
TRACKS = sorted(set(MAPS.values()) | set(ENTRY.values()))
EVIDENCE_SHA256 = '764e606451aa313dd178252f0249e829e893cd5d77f7128dccd40c38b8db6482'
PINS = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/script/map.sct': '2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87',
    'data/bgm/7.mp3': 'baeba68ce0b0aafb7a4506b17e3dd72099d791b69f9518bde761958b6159830c',
    'data/bgm/9.mp3': '6ce46511155923dd61562a04b730ef6101a54fc73038c6b77213e90ea10f5886',
    'data/bgm/0.mp3': '94a2a1f7993f1ae6c019ff902bed0873810dfd8ca539bc9b88719024159ee1df',
    'data/bgm/1.mp3': 'ccd71c8940142602993652ac9d97693da169071d2d19bb45d431d746d03aa7fc',
    'data/bgm/6.mp3': '85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62',
    'data/bgm/8.mp3': 'a851835fd4ac26eef38514e150ea1a6d7150e08fc8c527adee521df63ed5d52a',
    'data/bgm/2.mp3': '522a20204713ce5326aa2465175437daf4d71cd010c18b1a82f454e22d1f1749',
    'data/bgm/3.mp3': '8da73cf2ca6264c9bb831b916eba874b609c6e9d76bb9730498bd7aeae28b076',
    'data/bgm/4.mp3': '33a917c7100ef94c847bcff115f1549822a230229d4b53f932d736fe2716d7eb',
    'data/bgm/5.mp3': '7853d33e8bcf0b2aab67207d01a2d19faf200c12779903a6b59e7ae5f8190a7b',
    'data/bgm/101.mp3': '85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62',
}
SIZES = {'data/bgm/7.mp3': 576784, 'data/bgm/9.mp3': 1870367, 'MixMaster.exe': 1306624, 'data/script/map.sct': 6238,
         'data/bgm/0.mp3': 2944521,
         'data/bgm/1.mp3': 4194219,
         'data/bgm/6.mp3': 1281779,
         'data/bgm/8.mp3': 3683264,
         'data/bgm/2.mp3': 4102268, 'data/bgm/3.mp3': 3722970,
         'data/bgm/4.mp3': 2934488, 'data/bgm/5.mp3': 3843133,
         'data/bgm/101.mp3': 1281779}
DEPENDENCY_PINS = {
    'tools/research_inventory.py': '36a659f67d1213a41e609cb90b7e1a769326058ae33af028aa20d9fa68d065e8',
    'gateway/protocol.py': 'd020533e47da6110ae1c55d3c4aa90332973c480972efad1176c4682ae591135',
    'gateway/cipher-table.json': '6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792',
}
# Exact bounded EXE windows frozen in T1480; not a configurable map mapping.
WINDOWS = {
    'server_music': (0x497683, 0x4976b5, '4b3fd7dbca34b49740e7bc1ae532377bfaf891436f1bc00644eeba714a008458'),
    'character_music': (0x494fa0, 0x494fd0, '3a63516f416b5cf9249e663df73dec5f44fdde29dbbcefd21bdc4e42ad2eef54'),
    'map_sct_open_decode': (0x425460, 0x425547, '86330d2e781e5ffcb42556a1b67f61882e823e4925aca4dba7ed07429e2b3008'),
    'map_columns_loader': (0x4255a0, 0x42566e, '8ab49a807f1b9cb646e36a3c21e0ee749926fde6c08cce2ec3d8f15c53d73507'),
    'current_map_to_loader': (0x480734, 0x480743, '9a7ffc7421b64b21775b679d11a05e8d13d82e55850de71cacae2f995b0cdbe6'),
    'map_bgm_consumption': (0x42ca65, 0x42cb79, 'a24f89e81da70250447e713791a76902154f16e1b3b6f8751758ad1baf92c25b'),
    'stream_select_and_loop999': (0x454290, 0x4542e6, '1352a386757df0c75b790ea8d1cfd7338fd98042e992b7c25266892752b199b9'),
    'stream_start_close_pause_resume_volume': (0x453d20, 0x453de6, '7a3c35e5df8a2ea422fa51db8da8e9518b9557f0ac3ed36f9746460ba8d75046'),
}
OUTPUT_NAMES = (*(f'{track}.mp3' for track in TRACKS), 'manifest.json', 'map-bgm-assets.js')
LIMITS = (
    'Original Miles loop_count argument is 999; exact exhaustion/counting semantics are not verified and no browser repeat policy is selected.',
    'Gapless playback, encoder padding and browser audio timing are not verified.',
    'Windows playback, output latency and listening comparison are not verified.',
    'Only the checked maps and two entry screens are supported. No substitute music.',
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular_source(path, size=None):
    require(not path.is_symlink() and path.resolve() == path
            and path.is_file(), 'Regular source without symlink required: ' + path.name)
    if size is not None:
        require(path.stat().st_size == size, 'Source size differs: ' + path.name)
    return path.read_bytes()


def build_pack(client_root):
    source = Path(client_root).absolute()
    require(source.resolve() == source and source.is_dir(), 'Exact regular client root required')
    blobs = {}
    for name, pin in PINS.items():
        raw = regular_source(source / name, SIZES[name])
        require(digest(raw) == pin, 'Source SHA differs: ' + name)
        blobs[name] = raw
    for name, pin in DEPENDENCY_PINS.items():
        require(digest(regular_source(ROOT / name)) == pin, 'Reviewed decoder changed: ' + name)
    # Reuse reviewed pure decoders; no settings loader or implicit source lookup.
    sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
    from research_inventory import virtual_read
    from protocol import crypt, TABLE
    exe = blobs['MixMaster.exe']
    for name, (lo, hi, pin) in WINDOWS.items():
        require(digest(virtual_read(exe, lo, hi - lo)) == pin, 'Original code window differs: ' + name)
    require(virtual_read(exe, 0x51c01c, 22) == b'.\\Data\\script\\map.sct\0', 'Original map table path')
    require(virtual_read(exe, 0x51c16c, 18) == b'.\\Data\\BGM\\%d.mp3\0', 'Original music path')
    require(virtual_read(exe, 0x4542cc, 5) == bytes.fromhex('68e7030000'), 'Original loop999 argument')
    for screen, address in [('server', 0x51d694), ('characters', 0x51d658)]:
        path = ('.\\Data\\BGM\\%d.mp3\0' % ENTRY[screen]).encode('ascii')
        require(virtual_read(exe, address, len(path)) == path, 'Entry music path ' + screen)
    rows = [r.split('\t') for r in crypt(blobs['data/script/map.sct'], 123, TABLE[500]).decode('gb18030').splitlines()]
    require(len(rows) == 212 and all(len(r) == 8 for r in rows), 'Complete original map table')
    require([r for r in rows if r[0] == '57'] == [['57', '马吉利塔', '461', '565', '101', '0', '0', '0']], 'Exact unique057 complete row')
    for map_id, track in MAPS.items():
        require([r[4] for r in rows if r[0] == str(int(map_id))] == [str(track)],
                'Expected one matching map.sct music row for ' + map_id)
    tracks, audio = {}, {}
    for track in TRACKS:
        name = f'{track}.mp3'
        path = 'data/bgm/' + name
        audio[name] = blobs[path]
        tracks[str(track)] = dict(src='map-bgm/' + name, sha256=PINS[path], bytes=SIZES[path])
    pack = dict(profile_id=PROFILE, maps=dict(MAPS), entry=dict(ENTRY), tracks=tracks,
                original=dict(volume_max=130, loop_count=999), limits=list(LIMITS))
    return pack, audio


def javascript(pack):
    return ('(function(root){const p=' + json.dumps(pack, ensure_ascii=False, separators=(',', ':'))
            + ';root.MAP_BGM_ASSETS=p;if(typeof module==="object"&&module.exports)module.exports=p;}'
              ')(typeof window==="object"?window:globalThis);\n')


def checked_output(client_root, output_dir):
    source = Path(client_root).absolute()
    requested = Path(output_dir).absolute()
    require(not requested.is_symlink() and requested.resolve() == requested, 'No symlink or alias in output path')
    out = requested
    publish = out == ROOT / 'web/map-bgm'
    require(publish or (out.is_relative_to(ROOT / 'var/t1483') and out != ROOT / 'var/t1483'),
            'Output must be web/map-bgm or isolated var/t1483 child')
    require(publish or not out.exists(), 'Fresh isolated output only')
    require(not out.exists() or out.is_dir(), 'Output directory required')
    require(not out.is_relative_to(source.resolve()) and not source.resolve().is_relative_to(out), 'No original source/output overlap')
    if out.exists():
        require(set(p.name for p in out.iterdir()).issubset(OUTPUT_NAMES), 'Unrelated output entries')
    for name in OUTPUT_NAMES:
        p = out / name
        require(not p.is_symlink() and (not p.exists() or p.is_file()), 'Unsafe output file')
    return out, publish


def build(client_root, output_dir):
    out, publish = checked_output(client_root, output_dir)
    # All provenance gates run before creating a destination or stage directory.
    pack, audio = build_pack(client_root)
    files = {'map-bgm-assets.js': javascript(pack).encode('utf-8'), **audio}
    manifest = dict(profile_id=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=dict(PINS), decoder_sha256=dict(DEPENDENCY_PINS),
                    code_windows={name: dict(start=hex(lo), end_exclusive=hex(hi), sha256=pin)
                                  for name, (lo, hi, pin) in WINDOWS.items()},
                    maps=pack['maps'], entry=pack['entry'], original=pack['original'], limits=pack['limits'],
                    audio_transcoded=False, output_sha256={name: digest(data) for name, data in files.items()})
    files['manifest.json'] = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    checked_output(client_root, output_dir)
    # Exact cache rebuild is a no-op, including modification times.
    if publish and out.exists() and all((out / n).is_file() and (out / n).read_bytes() == data for n, data in files.items()):
        return pack
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.map-bgm-', dir=out.parent))
    try:
        for name, data in files.items():
            (stage / name).write_bytes(data)
        checked_output(client_root, output_dir)
        if publish and out.exists():
            # Like existing fixed asset builders: each file replaces atomically;
            # this is not a claim of a multi-file transactional deployment.
            for name in OUTPUT_NAMES:
                if (out / name).is_file() and (out / name).read_bytes() == files[name]:
                    continue
                os.replace(stage / name, out / name)
        else:
            require(not out.exists(), 'Output appeared during build')
            stage.rename(out)
    finally:
        if stage.exists():
            for p in stage.iterdir():
                p.unlink()
            stage.rmdir()
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    pack = build(args.client_root, args.output_dir)
    print(json.dumps(dict(status='built_fixed_original_map_bgm', profile_id=pack['profile_id'], maps=pack['maps'], audio_transcoded=False)))


if __name__ == '__main__':
    main()

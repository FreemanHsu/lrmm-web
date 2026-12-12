"""Extract the 1707 dialogue-close, own pickup and death sounds without transcoding."""
import argparse
import io
import json
from pathlib import Path
import struct
import sys
import wave

from build_panel_icons import install, pinned, records, require
from research_inventory import virtual_read

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import TABLE, crypt

EXE = '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
SCT = '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872'
# Playback argument, Sound.sct row, PCM sample frames, EXE call site and original WAV.
CUES = {
    16: (8, 5424, 0x48c7d4, '3df4589445a67a672ab9f30a6f0cd38790d0465b0ed19fb7d38d737ed617dcde'),
    31: (20, 8736, 0x40e45b, '63ea9e1813c1e3aa3fd9a48ecafbad2fbef991590719f6769e56768e0128062c'),
    53: (42, 34549, 0x40ddd5, '38d89bb298013ab4f52f336fb7e961a3794b999af5c2f3f8ea2330e4602e66c6'),
}


def files(client):
    exe = pinned(client / 'MixMaster.exe', EXE)
    table = pinned(client / 'data/script/Sound.sct', SCT)
    rows = [tuple(map(int, row.split())) for row in crypt(table, 123, TABLE[500]).splitlines() if row.strip()]
    require(len(rows) == 189, 'Incomplete original Sound.sct')
    sounds, assets = {}, {}
    for cue, (index, frames, address, sha) in CUES.items():
        # Confirm PUSH <id> followed by the original sound dispatcher call.
        # For 6E the owned pet (0..2) and owner (3) branches are separate.
        for site in ((0x40dd35, address) if cue == 53 else (address,)):
            code = b'\x6a' + bytes([cue]) + b'\xe8' + struct.pack('<i', 0x4218e0 - site - 5)
            require(virtual_read(exe, site - 2, len(code)) == code, 'Unexpected 1707 sound call')
        require([r for r in rows if r[1] == cue] == [(index, cue)], 'Wrong loaded effect ID')
        name = f'{cue:04}.wav'
        original = pinned(client / 'data/effect' / name, sha)
        with wave.open(io.BytesIO(original)) as wav:
            require(wav.getparams()[:5] == (1, 2, 22050, frames, 'NONE'), 'Invalid original PCM format')
            require(len(wav.readframes(frames)) == 2 * frames, 'Incomplete PCM')
        assets['field-audio/' + name] = original
        sounds[str(cue)] = dict(id=cue, file=name, sha256=sha, row=index, frames=frames, rate=22050)
    pack = dict(profile='original1707-field-audio-v1', sounds=sounds)
    assets['field-audio/field-audio-assets.js'] = (
        'window.FIELD_AUDIO_ASSETS=' + json.dumps(pack, separators=(',', ':')) + ';\n').encode()
    return assets


def build(client, output, check=False):
    target = Path(output).absolute()
    require(target == ROOT / 'web/field-audio' and not target.is_symlink(), 'Expected the field-audio cache')
    assets = files(Path(client))
    install(ROOT, assets, check)
    return records(assets)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--install', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print(json.dumps(build(args.client_root, ROOT / 'web/field-audio', args.check), indent=2))

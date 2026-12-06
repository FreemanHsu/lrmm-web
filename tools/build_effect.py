"""Export pinned es017 sparse contributions and an explicitly RGB565 reference.

No gateway/config/cache imports. All generated files stay beneath this checkout's
var/effect-build. Logic steps are exported without an invented wall-clock rate.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

from effect import (ES017_AN_SHA256, ES017_INA_SHA256, PROFILE, blend_rgb565,
                    decode_effect_an, parse_effect_ina)
from ina import FormatError

OUTPUT_ROOT = Path(__file__).resolve().parents[1] / 'var/effect-build'
BACKGROUNDS = (0x4208, 0xffff)


def rgb565_to_rgb8(value):
    """Display the final 16-bit reference value; no further image compositing."""
    r, g, b = (value >> 11) & 31, (value >> 5) & 63, value & 31
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


def reference_frame(frame, destination565):
    """Bake only recorded pixels onto a constant RGB565 background."""
    # Check even a completely skipped frame's destination.
    blend_rgb565(0, 0, destination565)
    image = Image.new('RGB', (frame['width'], frame['height']), rgb565_to_rgb8(destination565))
    for x, y, keep, color in frame['pixels']:
        image.putpixel((x, y), rgb565_to_rgb8(blend_rgb565(color, keep, destination565)))
    return image


def reference_contact_sheet(frames):
    # Common logical anchor including original effect offset (0,+85).
    left = min(0, *(f['x'] for f in frames)) - 8
    top = min(0, *(f['y'] + 85 for f in frames)) - 8
    right = max(0, *(f['x'] + f['width'] for f in frames)) + 8
    bottom = max(0, *(f['y'] + 85 + f['height'] for f in frames)) + 8
    pane_width, pane_height = right - left, bottom - top
    cell_width, cell_height = 2 * pane_width + 12, pane_height + 38
    sheet = Image.new('RGB', (5 * cell_width, 56 + 4 * cell_height), '#18222e')
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 8), 'es017 | RGB565 INTEGER REFERENCE | not an original-client screenshot', fill='white')
    draw.text((10, 28), 'Each pair: background 0x4208 / 0xffff. Logical anchor + (0,85). 80 logic steps; timing unknown.', fill='white')
    for i, frame in enumerate(frames):
        cx, cy = (i % 5) * cell_width, 56 + (i // 5) * cell_height
        draw.text((cx + 4, cy + 2), f'Frame {i:02d} | logic {i * 4:02d}-{i * 4 + 3:02d}', fill='white')
        for j, background in enumerate(BACKGROUNDS):
            origin = cx + 4 + j * (pane_width + 4), cy + 22
            pane = Image.new('RGB', (pane_width, pane_height), rgb565_to_rgb8(background))
            pane.paste(reference_frame(frame, background), (frame['x'] - left, frame['y'] + 85 - top))
            sheet.paste(pane, origin)
    return sheet


def build_effect(client_root, output_dir):
    """Build only hash-pinned es017 assets; reject other specimens/profiles."""
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir).resolve()
    if not output_dir.is_relative_to(OUTPUT_ROOT.resolve()):
        raise ValueError(f'Output must stay beneath {OUTPUT_ROOT}')
    if output_dir.is_relative_to(client_root) or client_root.is_relative_to(output_dir):
        raise ValueError('Output must not overlap the read-only client root')
    sprite = client_root / 'data/sprite'
    an_data = (sprite / 'es017.an').read_bytes()
    if hashlib.sha256(an_data).hexdigest() != ES017_AN_SHA256:
        raise FormatError('Unsupported es017 AN SHA-256; specimen is not verified')
    an = decode_effect_an(an_data)
    ina = parse_effect_ina(sprite / 'es017.ina')
    if ina['source_sha256'] != ES017_INA_SHA256:
        raise FormatError('Unsupported es017 INA SHA-256; specimen is not verified')
    action = ina['actions'][0]
    # The SHA pins this mapping; explicitly preserve raw INA alongside its
    # convenient step/frame map rather than substituting an animation timer.
    steps = [dict(logic_step=i, source_offset=s['offset'], frame=s['layers'][0]['frame'])
             for i, s in enumerate(action['steps'])]
    manifest = dict(
        schema_version=1, profile=PROFILE, resource='es017',
        source_sha256={'data/sprite/es017.an': an['source_sha256'],
                       'data/sprite/es017.ina': ina['source_sha256']},
        pixels_file='pixels.json', ina=ina,
        timeline=dict(unit='logic_step', step_count=80, frame_count=20,
                      counter_scope='shared_by_effect_id', wrap_steps=80,
                      milliseconds_per_step=None, steps=steps),
        draw=dict(direction=0, logical_offset=[0, 85],
                  passes=[dict(action=0, position='before_actor', missing=False),
                          dict(action=1, position='after_actor', missing=True, behavior='no-op')],
                  out_of_range_step='no-op',
                  visibility_condition='original object byte +0x268 in {0,2}; business meaning unknown'),
        reference=dict(file='rgb565-reference-contact-sheet.png',
                       kind='RGB565 integer reference, not original-client visual validation',
                       backgrounds565=list(BACKGROUNDS), columns=5, rows=4,
                       conversion='RGB565 final values expanded to RGB8 by bit replication'),
        limitations=['RGB555 runtime branch unverified', 'logic scheduling frequency unknown',
                     'other effect resources unsupported', 'mixed/empty AN frames unsupported',
                     'browser rendering and original-client visual comparison not performed'])
    sheet = reference_contact_sheet(an['frames'])
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'pixels.json').write_text(json.dumps(an, separators=(',', ':')) + '\n')
    (output_dir / 'effect.json').write_text(json.dumps(manifest, indent=2) + '\n')
    sheet.save(output_dir / manifest['reference']['file'])
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    result = build_effect(args.client_root, args.output_dir)
    print(json.dumps(dict(resource=result['resource'], profile=result['profile'],
                          output_dir=str(args.output_dir.resolve()),
                          steps=result['timeline']['step_count'], frames=result['timeline']['frame_count'])))


if __name__ == '__main__':
    main()

"""Fixed skill12/lv1+2 marked resources and original RGB565 word arithmetic."""
import hashlib

from fireball_effect import decode_marked_an, blend_rgb565 as _blend
from ina import FormatError

PROFILE = 'area-heal12-ef120-ef130-ef412-rgb565-v1'
AN_SHA256 = {
    'ef120': '45c85fef967b2a10407293a901b74d48f2ba297aa63dc335fc27fe05c1f9fadc',
    'ef130': '654f18f01f61d95ead541e98b6c62d194871b88aff1417286c3a0b12ffff8f18',
    'ef412': 'b7083a467b1cac9d6c189bf048c93505f1d74efb4f39efe42fcd1a17df73a015',
}
LIMITS = {'ef120': (15, 60_825), 'ef130': (19, 126_588), 'ef412': (6, 643_202)}


def _profile(profile):
    if profile != PROFILE:
        raise FormatError('Unsupported area heal profile')


def decode_area_heal_an(data: bytes, *, resource, profile=PROFILE):
    """Only pinned originals; retain all sparse writes, including keep30/black."""
    _profile(profile)
    if not isinstance(data, bytes):
        raise TypeError('AN input must be bytes')
    if resource not in AN_SHA256 or hashlib.sha256(data).hexdigest() != AN_SHA256[resource]:
        raise FormatError('Unsupported area heal resource or SHA256')
    frames, pixels = LIMITS[resource]
    return dict(profile=PROFILE, **decode_marked_an(data, max_frames=frames, max_pixels=pixels))


def blend_rgb565(source_rgb555, keep, destination565, *, profile=PROFILE):
    """Shift/OR then truncate the word; never saturate individual channels."""
    _profile(profile)
    return _blend(source_rgb555, keep, destination565)

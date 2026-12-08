"""Fixed skill11/lv1 resources; wide decoding requires the exact ef411 source."""
import hashlib

from fireball_effect import decode_marked_an, blend_rgb565 as _blend
from ina import FormatError

PROFILE = 'area-stun11lv1-ef150-ef161-ef411-rgb565-v1'
AN_SHA256 = {
    'ef150': '9cf3dbb6f0cb3fccbaf8a25c0196a7641081a269b53033e06fc9fb60eebe04c1',
    'ef161': '01fc6002b7600c012d73862dc6d149122962d6214a89862e2975efcbb6b57904',
    'ef411': 'b7dd4fd2077c485b98dff5163e564b6b0d605c38a374a50e2d0c6273d80ef810',
}


def _profile(profile):
    if profile != PROFILE:
        raise FormatError('Unsupported area stun profile')


def decode_area_stun_an(data: bytes, *, resource, profile=PROFILE):
    _profile(profile)
    if not isinstance(data, bytes):
        raise TypeError('AN input must be bytes')
    if resource not in AN_SHA256 or hashlib.sha256(data).hexdigest() != AN_SHA256[resource]:
        raise FormatError('Unsupported area stun resource or SHA256')
    frames, pixels, dimension = {'ef150': (18, 155_000, 512), 'ef161': (11, 23_000, 512),
                                 'ef411': (8, 550_000, 712)}[resource]
    return dict(profile=PROFILE, **decode_marked_an(data, max_frames=frames,
                max_pixels=pixels, max_dimension=dimension))


def blend_rgb565(source_rgb555, keep, destination565, *, profile=PROFILE):
    _profile(profile)
    return _blend(source_rgb555, keep, destination565)

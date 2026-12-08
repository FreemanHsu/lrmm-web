"""Fixed T750 stun4/lv6 marked RGB565 profile; no other level is admitted."""
from fireball_effect import decode_marked_an, blend_rgb565 as _blend
from ina import FormatError

PROFILE = 'stun4lv6-ef170-ef171-rgb565-v1'


def _profile(profile):
    if profile != PROFILE:
        raise FormatError('Unsupported stun profile')


def decode_stun_an(data: bytes, *, profile=PROFILE):
    _profile(profile)
    return dict(profile=PROFILE, **decode_marked_an(data, max_frames=26, max_pixels=210_000))


def blend_rgb565(source_rgb555, keep, destination565, *, profile=PROFILE):
    _profile(profile)
    return _blend(source_rgb555, keep, destination565)

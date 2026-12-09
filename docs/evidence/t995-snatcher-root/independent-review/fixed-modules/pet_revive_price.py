"""Bounded single-pet revive prices from T335/T338 evidence; see T343.

Only levels 16/35/38 have the required observed original-kernel integer bases
and complete tax-byte/mode agreement. This is a price rule, not evidence of a
current service quote, affordability, authorization or an actual charge.
"""

PRICE_PROFILE = 't343-original-libm-levels-16-35-38-tax-u8-v1'
_BASE_BY_LEVEL = {16: 1024, 35: 7247, 38: 8901}


def quote(level: int, tax: int) -> dict | None:
    """Return a fresh bounded quote, or None for an unsupported u16 level.

    Both inputs must be exact ints in their wire domains; bool/coercion and
    out-of-range values raise ValueError, including with unsupported levels.
    The caller binds level and tax to current authoritative pet/service data.
    """
    if type(level) is not int or not 0 <= level <= 0xffff:
        raise ValueError('Invalid pet revive price level')
    if type(tax) is not int or not 0 <= tax <= 0xff:
        raise ValueError('Invalid pet revive price tax')
    base = _BASE_BY_LEVEL.get(level)
    if base is None:
        return None
    # Proven equivalent for exactly these 3 bases x all 256 tax bytes; this
    # integer shortcut is not a general replacement for the original x87 rule.
    return {'fee': (base * tax + 50) // 100, 'price_profile': PRICE_PROFILE}

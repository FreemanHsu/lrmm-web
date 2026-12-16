"""Bounded single-pet revive prices from T335/T338 evidence; see T343.

T343 covers every tax byte for levels 16/35/38. T1802 and 8H add tax 100 only
when all twelve integer results agree in the full T338 output replay.
The service, wallet, source pet and real payment are checked separately.
"""

PRICE_PROFILE = 't343-original-libm-levels-16-35-38-tax-u8-v1'
_BASE_BY_LEVEL = {16: 1024, 35: 7247, 38: 8901}
TAX100_PROFILE = 't1802-original-libm-consensus-tax100-v1'
# tools/replay_revive_prices.py reproduces the full T338 output digest.
# Levels 9, 25, 36, 49 differ by one GP across modes and have no quote.
_TAX100_ONLY = {
    1: 1, 2: 5, 3: 15, 4: 32, 5: 55, 6: 88,
    7: 129, 8: 181, 10: 316, 11: 401, 12: 498, 13: 609, 14: 733, 15: 871,
    17: 1191, 18: 1374, 19: 1573, 20: 1788, 21: 2020, 22: 2270, 23: 2536,
    24: 2821, 26: 3446, 27: 3787, 28: 4148, 29: 4528, 30: 4929, 31: 5350,
    32: 5792, 33: 6255, 34: 6740, 37: 8327, 39: 9498, 40: 10119,
    41: 10763, 42: 11432, 43: 12124, 44: 12841, 45: 13584, 46: 14351,
    47: 15144, 48: 15962, 50: 17677,
}


def quote(level: int, tax: int) -> dict | None:
    """Return a fresh bounded quote, or None for an unsupported level/tax pair.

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
        if tax == 100 and level in _TAX100_ONLY:
            return {'fee': _TAX100_ONLY[level], 'price_profile': TAX100_PROFILE}
        return None
    # Proven equivalent for exactly these 3 bases x all 256 tax bytes; this
    # integer shortcut is not a general replacement for the original x87 rule.
    return {'fee': (base * tax + 50) // 100, 'price_profile': PRICE_PROFILE}

"""Original ordinary synthesis base fee, restricted to current tax 100.

T646 MixCore computes 100 * (main level + sub level). T335 proves
GetCurTaxPrice returns the base unchanged at tax 100 for the full u32 domain.
Other taxes remain unsupported here; C2 is not a price quote or authorization.
"""

PRICE_PROFILE = 't646-synthesis-level-sum-tax100-v1'


def quote(main_level, sub_level, tax):
    for value, maximum in ((main_level, 65535), (sub_level, 65535), (tax, 255)):
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError('Invalid synthesis price input')
    if tax != 100 or main_level == 0 or sub_level == 0:
        return None
    return {'fee': 100 * (main_level + sub_level), 'price_profile': PRICE_PROFILE}

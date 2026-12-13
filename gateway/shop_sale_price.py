"""T378/T1797/T1802 reviewed ordinary-item prices; live 9C still owns the sell ratio.

Only this observed configuration profile is enabled. It is not a general
price table or a claim that future server configuration cannot change. The
sale observer must still confirm the exact inventory and actual BE result.
"""
from types import MappingProxyType

EVIDENCE_SHA256 = 'ba0e38436b1e736b7d04a4aa760a158b2633b477f6a377c9cc59b15563ba15d8'
PROFILE = 't378-' + EVIDENCE_SHA256
DAILY_DROP_EVIDENCE_SHA256 = '02f7604cfcf16e7e7ab406d254d01bf7ee7dd9723f058526174e7489c15d46d6'
DAILY_DROP_PROFILE = 't1797-' + DAILY_DROP_EVIDENCE_SHA256
PETAL_EVIDENCE_SHA256 = '4c5125df0b7caa4794b49fb5399bb8258621ddae0a4283f1bdb3506a222b7897'
PETAL_PROFILE = 't1802-' + PETAL_EVIDENCE_SHA256
PRICES = MappingProxyType({
    5904: 550, 5905: 550, 5906: 550, 5907: 550,
    5908: 825, 5909: 825, 5910: 825, 5917: 2750,
    5926: 3000, 5927: 3000, 5928: 3000, 5929: 3000,
    5930: 4500, 5931: 4500, 5932: 4500,
    5933: 5500, 5934: 5500, 5935: 5500, 5936: 5500,
})


def profile(item):
    """Return a copy of the trusted profile; unknown items remain unsupported."""
    if type(item) is not int or item not in PRICES:
        return None
    return dict(item=item, base_price=PRICES[item], max_count=0, duration=0,
                duration_type=0, restrict_type=2,
                price_profile=PETAL_PROFILE if 5926 <= item <= 5936 else
                DAILY_DROP_PROFILE if item == 5917 else PROFILE)

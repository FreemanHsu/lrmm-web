"""T847 fixed delayed HP/MP candidates; neither live approval nor a provider.

Pinned T846 source SHA256:
25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79
Runtime reads no original assets, documentation, SQL, or caller-supplied delay.
Deployment configuration and complete effect-set validation belong to the caller.
"""
import copy

PROFILE_ID = 'ordinary-character-stat-delayed-v1'
# item: (stat index, unsigned addend, original restrict flags, delay ms, label)
_ROWS = {
    164: (10, 30, 0, 252, '一般体力药水'),
    165: (10, 100, 0, 357, '好的体力药水'),
    166: (10, 150, 0, 399, '优质体力药水'),
    167: (11, 50, 0, 357, '一般魔法药水'),
    168: (11, 100, 0, 441, '好的魔法药水'),
    169: (11, 150, 0, 504, '优质魔法药水'),
    186: (10, 300, 0, 441, '白色糕点'),
    187: (11, 50, 0, 336, '绿色糕点'),
    299: (10, 5, 0, 105, '药草'),
    301: (10, 10, 0, 210, '便宜的药水'),
    302: (10, 20, 0, 252, '一般药水'),
    303: (10, 50, 0, 315, '强力药水'),
    304: (10, 100, 0, 378, '特殊药水'),
    305: (10, 250, 0, 441, '超级药水'),
    306: (11, 5, 0, 105, '便宜的魔法药水'),
    307: (11, 20, 0, 231, '一般魔法药水'),
    308: (11, 40, 0, 315, '超级魔法药水'),
    1191: (10, 600, 0, 504, '年糕汤'),
    1192: (11, 100, 0, 420, '鸡蛋'),
    1196: (10, 200, 0, 399, '大力丸'),
    4272: (10, 30, 11, 231, '棒棒糖'),
    4273: (10, 30, 11, 231, '部队令牌'),
    4336: (10, 320, 0, 483, '非凡治疗药水'),
    4337: (11, 80, 0, 399, '非凡魔力药水'),
    4338: (10, 500, 0, 504, '大罐治疗药水'),
    4339: (11, 110, 0, 462, '大罐魔力药水'),
    4366: (10, 15, 0, 210, '简易药水'),
    4367: (10, 30, 0, 252, '一般药水'),
    4368: (10, 60, 0, 315, '强力药水'),
    4370: (10, 240, 0, 441, '超级药水'),
    4372: (10, 480, 0, 525, '蓝色恢复药水'),
    4373: (10, 600, 0, 546, '强力魔力恢复药水'),
    4374: (11, 5, 0, 105, '简易魔法药水'),
    4375: (11, 10, 0, 168, '魔法药水'),
    4376: (11, 20, 0, 231, '强力魔法药水'),
    4377: (11, 40, 0, 315, '特殊魔法药水'),
    4378: (11, 60, 0, 357, '超级魔法药水'),
    4379: (11, 80, 0, 399, '奇妙魔法药水'),
    4380: (11, 100, 0, 441, '蓝色魔力恢复药水'),
    4381: (11, 120, 0, 483, '强力魔力恢复药水'),
    5900: (10, 420, 0, 504, '高级药水(试管)'),
    5901: (11, 90, 0, 399, '高级魔法药水(试管)'),
    5902: (10, 720, 0, 546, '高级药水(长颈瓶)'),
    5903: (11, 150, 0, 483, '高级魔法药水(长颈瓶)'),
    8227: (10, 300, 15, 441, '白色糕点'),
    8228: (11, 50, 15, 336, '绿色糕点'),
    8254: (10, 3000, 0, 441, '煎饼'),
    8255: (10, 9000, 0, 441, '九折盘'),
    8585: (10, 1000, 0, 315, '巧克力蝴蝶领结'),
    8617: (10, 500, 0, 651, '希南简易药水'),
    8618: (10, 1000, 0, 756, '希南一般药水'),
    8619: (10, 2500, 0, 861, '希南强力药水'),
    8620: (10, 5000, 0, 966, '希南特殊药水'),
    8659: (10, 1080, 14, 756, '希南一般药水(活动)'),
    8660: (10, 1320, 14, 861, '希南强力药水(活动)'),
    8661: (10, 1560, 14, 966, '希南特殊药水(活动)'),
}


def delayed_consumable_profile(item):
    """Return an isolated source candidate, or None; never coerce an item ID."""
    if type(item) is not int or item not in _ROWS:
        return None
    index, amount, flags, delay, name = _ROWS[item]
    return copy.deepcopy({
        'profile_id': PROFILE_ID, 'item': item, 'name': name,
        'target': 3, 'quantity': 1, 'stat_index': index,
        'stat': 'hp' if index == 10 else 'mp',
        'maximum_stat': 'max_hp' if index == 10 else 'max_mp',
        'amount': amount, 'client_delay_ms': delay,
        'configuration': {'idx': item, 'type': 2, 'maxCnt': 999,
                          'require_level': 0, 'require_type': 0, 'require_value': 0,
                          'equip_type': 0, 'duration_type': 0, 'restrict_type': flags},
        'effect': {'effective_type': 1, 'effective_sub_type': index,
                   'effective_value': amount},
        'evidence': {'source': 'T846 pinned original tables and client/server binaries',
                     'current_server_row_verified': False,
                     'live_use_verified': False},
    })


def delayed_consumable_profiles():
    """Return all 56 candidates in ID order, not live availability or approval."""
    return [delayed_consumable_profile(item) for item in sorted(_ROWS)]

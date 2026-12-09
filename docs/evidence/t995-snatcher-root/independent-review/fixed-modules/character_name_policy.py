"""T168: fixed-source, local ASCII creation-name validation only.

This deliberately supports less than the original input domain. A pass says
nothing about name availability, Windows non-ASCII behavior, or creation.
Import is inert. Production policies must match the independently verified
canonical digest; a document's own digest is not a trust anchor.
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re


PROFILE = '1707-creation-ascii-alnum-v1'
ALGORITHM = 'case-sensitive-byte-substring-original-order-v1'
CANONICAL_SHA256 = '4597d9cd0bc83c3a49c3e48d06c7bc6ab3729faea4acdc90076bd38eddd5a3c2'
SOURCE_SHA256 = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'mixmaster.fil': '498f36d3a99c43c3d1e31d9bc02ea737906fc245f8625e3ce96ef8ef376cefcb',
    'mixmaster_new.fil': 'f9bcfd1d03c086bf2623e44a86b48e0873191f5cd7d5b5554e6f336bba10a989',
}
COUNTS = {'source_blocked': 7801, 'source_exceptions': 6,
          'ascii_blocked': 12, 'ascii_unique_blocked': 11, 'ascii_exceptions': 0}
_ALNUM = re.compile(rb'[A-Za-z0-9]+')


def canonical_bytes(blocked):
    """Order and duplicate preserving JSON array of lowercase byte hex."""
    return json.dumps([word.hex() for word in blocked],
                      separators=(',', ':')).encode('ascii')


def _check_trusted_entries(blocked):
    if (type(blocked) is not tuple or len(blocked) != 12
            or any(type(word) is not bytes or not _ALNUM.fullmatch(word)
                   for word in blocked)
            or hashlib.sha256(canonical_bytes(blocked)).hexdigest() != CANONICAL_SHA256):
        raise ValueError('名称策略内容未通过固定指纹校验')


@dataclass(frozen=True, slots=True)
class CharacterNamePolicy:
    blocked: tuple[bytes, ...] = field(repr=False)

    def __post_init__(self):
        _check_trusted_entries(self.blocked)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('名称策略包含重复字段')
        result[key] = value
    return result


def load_policy(path):
    """Fail closed on missing, malformed, unsupported or weakened policy files."""
    try:
        with Path(path).open('rb') as source:
            raw = source.read(8193)
        if len(raw) > 8192:
            raise ValueError('名称策略文件过大')
        document = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('名称策略不可用或格式错误') from exc
    fields = {'profile', 'algorithm', 'source_sha256', 'counts',
              'canonical_sha256', 'ascii_blocked_hex'}
    if type(document) is not dict or set(document) != fields:
        raise ValueError('名称策略字段不匹配')
    if (document['profile'] != PROFILE or document['algorithm'] != ALGORITHM
            or document['canonical_sha256'] != CANONICAL_SHA256
            or document['source_sha256'] != SOURCE_SHA256):
        raise ValueError('名称策略版本或来源指纹不匹配')
    counts = document['counts']
    if (type(counts) is not dict or counts != COUNTS
            or any(type(value) is not int for value in counts.values())):
        raise ValueError('名称策略数量不匹配')
    encoded = document['ascii_blocked_hex']
    if (type(encoded) is not list or len(encoded) != 12
            or any(type(word) is not str or not re.fullmatch(r'(?:[0-9a-f]{2}){1,26}', word)
                   for word in encoded)):
        raise ValueError('名称策略词条格式不匹配')
    return CharacterNamePolicy(tuple(bytes.fromhex(word) for word in encoded))


def _validate_ascii_name(name, blocked):
    """Pure matching core; synthetic unit fixtures are not production policies.

    No exception emulation: all six fixed exceptions are non-ASCII. Their
    Windows comparison/loading is unresolved, so this narrowed policy cannot
    grant an exception to any ASCII candidate that hits the block table.
    """
    if type(name) is not str:
        raise ValueError('角色名称必须为字符串')
    if not name.isascii() or not re.fullmatch(r'[A-Za-z0-9]*', name):
        raise ValueError('当前仅支持ASCII字母和数字；其他输入尚未验证')
    if not 2 <= len(name) <= 12:
        raise ValueError('角色名称长度必须为2至12个ASCII字节')
    encoded = name.encode('ascii', 'strict')
    if any(word in encoded for word in blocked):
        raise ValueError('角色名称命中固定原过滤表')
    return encoded


def validate_creation_name(name, policy):
    """Return unchanged, unpadded bytes after fixed-policy local checks only."""
    if type(policy) is not CharacterNamePolicy:
        raise ValueError('需要已验证的固定名称策略')
    # Also reject in-memory construction/mutation that bypassed __post_init__.
    _check_trusted_entries(policy.blocked)
    return _validate_ascii_name(name, policy.blocked)

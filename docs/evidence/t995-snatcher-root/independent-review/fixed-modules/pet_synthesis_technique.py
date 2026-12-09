"""Pure 1707 synthesis techniques: separate 44 snapshot and observed A3 growth.

No inferred zero slot, level/percentage calculation, epoch handling or save claim.
"""
import struct
from pet_synthesis_execution import parse_synthesis_execution_result

TECHNIQUE_COUNT = 10
MAX_EXPERIENCE = 9999


def _techniques(value):
    if (type(value) is not list or len(value) != TECHNIQUE_COUNT
            or any(type(item) is not int or not 0 <= item <= 65535 for item in value)):
        raise ValueError('Invalid synthesis technique snapshot')
    return list(value)


def parse_synthesis_techniques(body):
    """Decode exact 44/0A, preserving all ten wire u16 values (indices 1..10).

    A missing 44 or a 66 record does not establish a preimage. Values above the
    growth cap remain observable; validation rejects executing on such a slot.
    """
    if (not isinstance(body, (bytes, bytearray)) or len(body) != 22
            or body[:2] != b'\x44\x0a'):
        raise ValueError('Invalid synthesis technique packet')
    return list(struct.unpack('<10H', body[2:]))


def validate_synthesis_technique_growth(before, body, *, expected_skill):
    """Return a new snapshot containing only the experience actually sent in A3.

    expected_skill is the current C2 index, 1..10. A short tax rejection leaves
    the validated snapshot unchanged. The adapter still owns all pet/gold/other
    asset evidence, write/receive barriers and outcome attribution. A recovery
    44 replaces current state and cannot confirm an old intent or substitute A3.
    """
    values = _techniques(before)
    if type(expected_skill) is not int or not 1 <= expected_skill <= TECHNIQUE_COUNT:
        raise ValueError('Unsupported synthesis technique index')
    result = parse_synthesis_execution_result(body)
    if result['outcome'] == 'tax_rejected':
        return values
    skill = result['skill']
    if skill != expected_skill:
        raise ValueError('Synthesis technique index differs from C2')
    old, actual = values[skill - 1], result['skill_experience']
    if old > MAX_EXPERIENCE or actual > MAX_EXPERIENCE:
        raise ValueError('Unsupported synthesis technique experience')
    increment = 2 if result['outcome'] == 'success' else 1
    if actual != min(old + increment, MAX_EXPERIENCE):
        raise ValueError('Synthesis technique growth differs from actual A3')
    values[skill - 1] = actual
    return values

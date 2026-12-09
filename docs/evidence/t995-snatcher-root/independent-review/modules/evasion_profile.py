"""Internal fixed self-evasion profile, T442 read-only configuration evidence.

Not a client-supplied permission or a claim of reading live server memory.
Actual MP/99/45 remain authoritative and mismatches must not be retried.
"""
EVIDENCE_SHA256 = '0dca5cf1a92a818b6e816da74f3d0bdb9edf5391f2a660b14a6ffe31bfeb32f8'


def profile():
    return dict(skill=1, level=1, target='self', mp_cost=7, effect=1,
                cooldown_ms=5000, duration_ms=3000)

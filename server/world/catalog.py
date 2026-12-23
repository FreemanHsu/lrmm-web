"""Shared catalog validation for content generation and offline audits."""
BLOCKED = {'310+558': ['365','365'], '287+299': ['335','826'], '833+303': ['831','853']}


def check(ok, context):
    if not ok:
        raise ValueError(context)


def unique(pairs):
    result = {}
    for k,v in pairs:
        check(k not in result, f'duplicate key {k}')
        result[k] = v
    return result

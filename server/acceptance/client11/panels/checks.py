"""Offline checks shared with the panels driver."""
import re


def group(value):
    if not re.fullmatch(r'panels[1-9][0-9]*', value):
        raise ValueError('expected a fresh panels group')
    return value


def detail(row, visible):
    cell = ','.join(map(str, row['cell']))
    assert visible['npc'] == f"{row['npc']} · {row['map']} ({cell})"
    for key in ('dialog', 'objective', 'reward', 'reason'):
        assert visible[key] == (row[key] or '')
    assert visible['submit'] == ['接取任务','交付任务','再次接取' if row['repeat'] else '已完成'][row['state']]
    assert visible['disabled'] == (not row['near'] or row['state'] == 2 and not row['repeat'])
    assert all(not item['overflow'] and item['height'] > 0 for item in visible['layout'])
    assert all(a['bottom'] <= b['top'] + 1 for a,b in zip(visible['layout'], visible['layout'][1:]))


def transition(events):
    assert events and events[0]['level'] == 1
    for prev, now in zip(events, events[1:]):
        assert now['time'] >= prev['time'] and now['xp'] >= prev['xp']
        if now['level'] > prev['level']:
            assert now['level'] == 2 and now['xp'] > prev['xp']
            return [prev, now]
    raise AssertionError('no level transition')


def service(key, row, near):
    assert row['visible'] == [key] and row['pressed'] == [key]
    assert row['approach_disabled'] == near
    assert ('报价有效' if near else '请靠近') in row['quote']
    if not near:
        assert all(row['blocked'])


def category(error):
    """Only return static codes. Playwright messages may include form data."""
    message = str(error).lower()
    for fragment, code in (
        ('cannot read properties of undefined', 'missing-object'),
        ('cannot read properties of null', 'missing-node'),
        ('is not a function', 'not-callable'),
        ('execution context was destroyed', 'context-replaced'),
        ('different context', 'wrong-context'),
        ('target page, context or browser has been closed', 'closed'),
        ('strict mode violation', 'nonunique-selector'),
        ('content security policy', 'script-policy'),
        ('syntaxerror', 'js-syntax'),
        ('referenceerror', 'js-reference'),
        ('typeerror', 'js-type'),
        ('timeout', 'timeout'),
    ):
        if fragment in message:
            return code
    return 'assertion' if isinstance(error, AssertionError) else 'other'

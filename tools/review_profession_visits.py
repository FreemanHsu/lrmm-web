"""Read-only local 9AB/9AC audit. Only aliases, totals and fixed error labels are emitted."""
from collections import Counter
import json

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest


# Separate builds. In 9ac-01, one premature open was rejected before wire dispatch.
RUNS = {
    '9ab-01': ('4d90ef56', 'A', '10w-01/A-final', 1796, 0, (), [155, 103]),
    '9ac-01': ('a7dd2f5f', 'D', '10w-01/D-final', 88, 20, ('hess', 'ditt'), [148, 51]),
    '9ac-02': ('7b1da543', 'D', '9ac-01/D-saved', 93, 4, ('demia',), [132, 82]),
}
GREETINGS = {
    'hess': (322, '芬莉', '她为什么不来呢？我担心她会遇到危险。'),
    'ditt': (269, '迪特', '他似乎是未来的。嗯？我能做些什么呢？'),
    'demia': (207, '波伊', '我真的很想念他。他为什么不来呢？'),
}


def journal(rows):
    views = matching(rows, 'journal')
    check(len(views) == 8, 'journal count')
    for i, (quest, phrases) in enumerate((
        (116, ['当前 33 级', '46 级', '当前 30 级，待复活']),
        (115, ['已完成', '20000 经验', '任务 116']),
        (106, ['全部三类圣物', '祝福项链 ×2、女神的腰带 ×1、精灵的戒指 ×2']),
        (139, ['日志已完成', '核对实际记录']),
    )):
        first, second = views[i], views[i+4]
        for page in (first, second):
            check(page['src'] == f'quest-journal/{quest}.png' and page['center'] and page['fits']
                  and all(p in page['caption'] for p in phrases), 'journal content')
        check(first['caption'] == second['caption'], 'independent journal')
    check([r['kind'] for r in rows if r['kind'] in ('journal', 'audit')] ==
          ['audit'] + ['journal']*4 + ['audit']*3 + ['journal']*4 + ['audit'], 'journal order')


def review(run, build, seat, prior, epoch, moves, visits, destination):
    rows = [json.loads(line) for line in (ROOT/f'multi-{run}/timeline.ndjson').read_text().splitlines()]
    start = one(rows, 'start')
    for file in ('npc-ui.js', 'world-player.js', 'quest-journal.js'):
        check(start['web'][file] == digest(build, 'web/'+file), 'web version')
    check(all(r['seat'] == seat and r['kind'] not in ('pageerror','requestfailed','denied')
              for r in rows), 'seat / errors')
    check([r['epoch'] for r in rows if r.get('ready_edge')] == [epoch, epoch+2], 'entries')
    cycle = ['api/login', 'api/characters/select', 'api/logout']
    talk = ['api/npc/open', 'api/npc/close']
    middle = talk*len(visits)
    if run == '9ac-01':
        middle.insert(2, talk[0])
    requests = [r['path'] for r in matching(rows, 'request')]
    check(requests.count('api/move') == moves and [p for p in requests if p != 'api/move'] ==
          cycle[:2] + middle + cycle[2:] + cycle, 'request sequence')
    replies = matching(rows, 'response')
    check(Counter(r['path'] for r in replies) == Counter(requests), 'response count')
    check([(r['path'],r['status']) for r in replies if r['status'] != 200] ==
          ([(talk[0],409)] if run == '9ac-01' else []), 'response status')
    if seat == 'A':
        journal(rows)
    if run == '9ac-02':
        markers = [r['kind'] for r in rows if r['kind']=='approach' or
                   (r['kind']=='request' and r['path']==talk[0])]
        check(markers == ['approach','approach','request'] and
              all(r['disabled'] for r in matching(rows, 'approach')), 'approach guard')
    dialogs = matching(rows, 'greeting')
    check(len(dialogs) == len(visits), 'greeting count')
    for tag, dialog in zip(visits, dialogs):
        resource, role, text = GREETINGS[tag]
        check(dialog['resource'] == resource and dialog['text'] == text and dialog['choices'] == 0
              and '仅限'+role in dialog['hint'], 'wrong class')
    reference = snapshot(prior)
    baseline = persistent(reference)
    check(baseline['map'] == '057' and baseline['player']['type'] == (0 if seat=='A' else 1), 'role')
    audits = matching(rows, 'audit')
    check([r['tag'] for r in audits] == ['before', *visits, 'after', 'off', 'saved', 'done'], 'sequence')
    for r in audits:
        tag = r['tag']
        s = snapshot(run+'/'+seat+'-'+tag)
        offset = {'off':1,'saved':2,'done':3}.get(tag, 0)
        check(s['epoch'] == r['epoch'] == epoch+offset and s['entry_generation'] == r['entry']
              and not r['pending'] and s['pending'] is None, 'audit binding')
        if offset in (1,3):
            check(s['phase'] == 'offline' and r['connections'] == 0, 'logout')
            continue
        current = persistent(s)
        check(current['player']['cell'] == (destination if tag=='saved' else baseline['player']['cell']),
              'entry cell')
        current['player']['cell'] = baseline['player']['cell']
        check(s['social']['trade'] == 'idle' and s['social']['party_size'] == 0 and
              not s['social']['party_invite'] and not s['social']['offers'], 'social state')
        check(current == baseline and s['world']['synthesis_techniques_complete'] and
              s['world']['synthesis_techniques'] ==
              reference['world']['synthesis_techniques'], 'persistent assets')
        if tag in ('after', 'saved'):
            check(s['latest'][0]['target'] == destination, 'last motion and reentry')
        n = visits.index(tag)+1 if tag in visits else len(visits) if tag=='after' else 0
        for key in ('zone:send:166', 'zone:receive:167'):
            check(s['packet_counts'].get(key,0) == n, 'open/reply count')
    check(one(rows, 'released')['epoch']==epoch+3, 'release')


if __name__ == '__main__':
    try:
        for run, args in RUNS.items():
            review(run, *args)
        print('3 runs, 6 entries, 8 journal views, 3 greetings, 1 pre-send refusal, 3 verified saves')
    except (KeyError, IndexError, TypeError, OSError, ValueError, Mismatch) as error:
        raise SystemExit(str(error) if isinstance(error, Mismatch) else 'Invalid or missing local evidence')

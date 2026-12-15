"""Read-only 10ax roster and local drafts. Never load or print message content."""
from copy import deepcopy
from hashlib import sha256
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_moving_peer import MEET, STEP, audit as prior, pet_vitals, read, rows

RUN = '10ax-01'
VERSION = '3575f508'
TAGS = ('initial', 'draft', 'lost', 'refresh', 'final')
TARGETS = [[125-i,99] for i in range(4)]


def inspect(pages, events, states):
    session = ['api/login','api/characters/select','api/guild/members','api/logout']
    check([p['path'] for p in rows(pages,'request')] ==
          session[:3]+['api/move']+session[3:]+session, 'attempts')
    check([(r['path'],r['status']) for r in rows(pages,'response')] ==
          [(path,200) for path in session*2], 'delivered')
    check(not rows(pages,'failure') and not rows(pages,'denied'), 'guard')
    route, = rows(pages,'route')
    loss, = rows(pages,'lost')
    failed, = rows(pages,'requestfailed')
    check(route['epoch'] == 2109 and route['mono'] < loss['mono'] < failed['mono']
          and loss['status'] == 200 and failed['path'] == 'api/move', 'response')
    check([(q['epoch'],q['entry'],q['revision']) for q in rows(pages,'query')] ==
          [(2109,4,6),(2111,9,14)], 'two independent lists')
    check([(e['epoch'],e['cell']) for e in rows(events,'entry')] == [(2109,MEET),(2111,STEP)], 'entries')
    req, = rows(events,'request')
    check(req['targets'] == TARGETS and req['slots'] == list(range(4))
          and route['actors'] == [dict(slot=i,generation=i,target=t) for i,t in enumerate(TARGETS)], 'walk')
    for kind in ('wire_update','update'):
        echoes = rows(events,kind)
        check(len(echoes) == 4, 'four receipts')
        for i, e in enumerate(echoes):
            check(e['request_id'] == req['id'] and e['epoch'] == req['epoch'] == 2109
                  and e['entry_generation'] == 4 and e['cell'] == MEET and e['target'] == TARGETS[i]
                  and e['slot'] == e['generation'] == i and e['position_valid'] is (i == 0)
                  and not e['position_requires_resync'], 'acknowledgment')
    views = rows(pages,'view')
    check([p['tag'] for p in views] == list(TAGS) and views[1]['mono'] < route['mono']
          and failed['mono'] < views[2]['mono'], 'sample order')
    before = snapshot('7aq-01/A-relog')
    for p in views:
        tag = p['tag']
        after = tag == 'final'
        draft = tag in ('draft','lost')
        blocked = tag in ('lost','refresh')
        check((p['epoch'],p['entry'],p['revision']) == ((2111,9,16) if after else (2109,4,8)), 'scope')
        check(p['count'] == 3 and p['matching'] and p['leader'] == p['online'] == 1
              and not p['messages'] and p['channel'] and p['flat'], 'audience')
        check(p['draft'] == p['filled'] == p['private'] == draft and p['warning'] == blocked
              and p['enabled'] == (tag == 'draft') and p['reader'] == (not blocked), 'draft')
        state = states[tag]
        pet_vitals(state)
        expected = deepcopy(before)
        if after:
            expected['world']['player']['cell'] = STEP
        check((state['epoch'],state['entry_generation']) == (p['epoch'],p['entry']), 'snapshot')
        compare('A',expected,state)
        counts = state['packet_counts']
        sends = {k:n for k,n in counts.items() if k.startswith('zone:send:')}
        allowed = {'zone:send:100':1, 'zone:send:105':1, 'zone:send:200':1}
        if blocked:
            allowed['zone:send:114'] = 1
        check(sends == allowed and counts['zone:receive:200'] == 1, 'no messages')
        actors = state['latest']
        check([a['target'] for a in actors] == (TARGETS if blocked else [STEP if after else MEET]*4)
              and [a['position_valid'] for a in actors] == [True]+[not blocked]*3, 'positions')
    private = rows(pages,'private')
    check([r['tag'] for r in private] == ['lost','refresh','final'], 'chat samples')
    for r in private:
        check(r['warning'] == (r['tag'] != 'final') and not r['enabled']
              and r['held'] == (r['tag'] == 'lost') and r['empty'] != r['held'], 'private draft')


def audit(runtime):
    pages, logs = read(RUN, source=(VERSION, {'A': (3298333819,2109,2113)}))
    start, = rows(pages,'start')
    for path in ('web/chat-ui.js','web/social-contacts.js','web/guild-view.js','web/social-ui.css',
                 'gateway/guild_members.py'):
        folder, file = path.split('/')
        raw = subprocess.check_output(['git','show',VERSION+':'+path],cwd=ROOT.parent)
        check(sha256(raw).hexdigest() == start[folder][file], 'source')
    states = {tag:snapshot(RUN+'/A-'+tag) for tag in TAGS}
    events = logs['A']
    inspect(pages,events,states)
    views = rows(pages,'view')
    for row, field, bad in [
            (views[2],'enabled',True), (views[3],'reader',True), (views[4],'leader',2),
            (views[4],'matching',False), (views[2],'draft',False),
            (rows(pages,'private')[1],'held',True), (rows(events,'update')[1],'position_valid',True),
            (states['lost']['packet_counts'],'zone:send:200',2),
            (states['final']['world']['player'],'cell',MEET),
            (states['initial']['world']['pets']['0:0'],'resource',327),
            (states['final']['world']['pets']['0:0'],'hp',269),
            (states['refresh']['world']['pets']['0:2']['stats'],11,65)]:
        original = row[field]
        row[field] = bad
        try:
            inspect(pages,events,states)
        except Mismatch:
            pass
        else:
            raise Mismatch('negative accepted')
        finally:
            row[field] = original
    print('10ax two roster reads, zero messages, four move receipts, independent return, twelve negatives.')
    if runtime:
        prior(True, tails=dict(A=2113,B=772,C=332,D=279,E=171))


if __name__ == '__main__':
    check(sys.argv[1:] in ([],['--runtime']), 'arguments')
    audit(bool(sys.argv[1:]))

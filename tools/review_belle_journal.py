"""Offline replay of the private 9aq town session. No requests or account output."""
from copy import deepcopy
from hashlib import sha256
import json
import sys

from review_client_saves import ROOT, check, compare, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest

sys.path.insert(0, str(ROOT.parent / 'gateway'))
from quest_guild import HERO_FIELDS, AWARD_TEXT
from quest_guild_hunt import ACCEPT_TEXT

RUN = '9aq-02'
CERTIFICATE = dict(slot=12, item=4417, count=1, option=0, option_level=0,
                   duration=0, synergy=0, synergy_level=0)
BOOK = '34cd28813a38ce713f5a9bb5457df1b8038fc1c2c065365b4ce6a6425d55a023'


def timeline(rows):
    start = one(rows, 'start')
    for name in ('quest-action-ui', 'quest-journal', 'quest-guild-hunt', 'play-shell', 'daily-route'):
        file = name + '.js'
        check(start['web'][file] == digest('4ef9b680', 'web/'+file), 'served build')
    check({r['seat'] for r in rows} == {'D'} and not matching(rows, 'denied'), 'seat')
    login = ['login', 'characters/select']
    paths = login + ['move']*9 + ['npc/open'] + ['npc/select']*4 + ['quests/action'] + [
        'npc/open', 'quests/action', 'npc/close']*2 + ['logout', *login, 'logout']
    for kind in ('request', 'response'):
        check([r['path'] for r in matching(rows, kind)] == ['api/'+p for p in paths], kind)
    check(all(r['status'] == 200 for r in matching(rows, 'response')), 'HTTP')
    check([(r['stage'], r['step'], r['revision']) for r in matching(rows, 'menu')] ==
          [(0, i, n) for n, i in enumerate([1,2,12,22,32], 1)] + [(1,1,7), (2,1,10)], 'menus')
    for i, row in enumerate(matching(rows, 'request', path='api/quests/action')):
        check(one(rows, 'audit', tag='cancel'+str(i))['mono'] < row['mono'] <
              one(rows, 'audit', tag='receipt'+str(i+1))['mono'], 'cancel/send/receipt')
    one(rows, 'arrival', segments=9, target=[67,147])
    one(rows, 'released', epoch=180)
    check([(r['epoch'], r['ready_edge']) for r in rows if 'ready_edge' in r] ==
          [(177,True), (177,True), (177,False), (179,True), (179,False)], 'login/refresh')
    check([(r['tag'],r['entries'],r['routes']) for r in matching(rows, 'book')] ==
          [('initial',1,1), ('first',2,2), ('award',2,1)] +
          [(t,3,2) for t in ('next','refreshbook','final')], 'journal')


def verify_operation(index, world, candidate, op):
    action, quest, rev, state = [('accept',138,5,1), ('submit',138,7,2), ('accept',139,10,1)][index]
    h = world['player']
    expected = dict(quests=world['quests'], inventory=world['inventory'], gold=h['gold'],
                    hero={k:h[k] for k in HERO_FIELDS})
    check(candidate == dict(epoch=177, npc_key=op['npc_key'], revision=rev, expected_resource=250,
                            action=action, expected=expected), 'candidate')
    check(op['epoch']==177 and op['quest']==quest and op['action']==action and
          op['revision']==rev and op['write_started'] is True and op['status']=='confirmed' and
          op['npc_key']=='5:'+str(op['npc']) and op['expected']==expected, 'operation')
    o = op['observed']
    check(o['quest']==dict(quest=quest,state=state), 'log delta')
    if index == 0:
        check(o['dialog'] is None and o['experience'] is None and o['item'] is None, 'silent accept')
    else:
        text = AWARD_TEXT.format(name=h['name']) if index==1 else ACCEPT_TEXT
        check(o['dialog']['text']==text and o['dialog']['npc']==op['npc'], 'dialog')
    if index == 1:
        check(o['item']==CERTIFICATE and o['experience']=='85400', 'rewards')


def review():
    folder = ROOT / ('multi-'+RUN)
    with (folder/'timeline.ndjson').open(encoding='utf8') as stream:
        rows = list(map(json.loads, stream))
    timeline(rows)
    expected = deepcopy(snapshot('8af-01/D-final'))
    w = expected['world']
    check(expected['epoch']==170 and w['quests']=={'1':1} and w['player']['experience']=='84800'
          and set(w['inventory']['pocket'])==set(map(str,range(12))), 'baseline')
    compare('D', expected, snapshot('9aq-01/D-initial'))
    candidate = prior = None
    sent = set()
    for tag, menus, updates in [
            ('initial',0,0), ('near',0,0), ('cancel0',5,0), ('receipt1',6,1), ('first',6,1),
            ('cancel1',7,1), ('receipt2',8,2), ('award',8,2), ('cancel2',9,2), ('receipt3',10,3),
            ('next',10,3), ('refreshbook',10,3), ('final',0,0)]:
        state = snapshot(RUN+'/D-'+tag)
        epoch, entry = (179,9) if tag=='final' else (177,4)
        one(rows, 'audit', tag=tag, epoch=epoch, entry=entry, connections=1, pending=False)
        check((state['epoch'],state['entry_generation'])==(epoch,entry), 'generation')
        motion = state['latest'][0]
        check(motion['position_valid'] and motion['target']==([73,78] if tag=='initial' else [67,147]), 'landing')
        current = state['quest_action']
        if tag.startswith('cancel'):
            candidate = current['candidate']
        if tag.startswith('receipt'):
            prior = current['operation']
            verify_operation(updates-1, w, candidate, prior)
            sent.add(prior['request_id'])
            w['quests']['138'] = min(updates,2)
            if updates==2:
                w['player']['experience'] = '85400'
                w['inventory']['pocket']['12'] = CERTIFICATE
            if updates==3:
                w['quests']['139'] = 1
        if tag=='final':
            w['player']['cell'] = [67,147]
            prior = dict(prior, prior_session=True)
        check(current['operation']==prior, 'receipt continuity')
        compare('D', expected, state)
        counts = state['packet_counts']
        for name, value in [('send:114',0 if tag in ('initial','final') else 9),
                            ('send:166',menus), ('receive:167',menus-int(updates>0)),
                            ('receive:66',updates), ('receive:67',1),
                            ('receive:133',int(updates>=2)), ('receive:182',int(updates>=2))]:
            check(counts.get('zone:'+name,0)==value, 'packet count')
        if tag in ('next','refreshbook','final'):
            check(sha256((folder/f'D-{tag}.png').read_bytes()).hexdigest()==BOOK, 'journal image')
    check(len(sent)==3, 'distinct requests')
    for tag, epoch, entry in [('off',178,5), ('done',180,10)]:
        one(rows, 'audit', tag=tag, epoch=epoch, entry=entry, connections=0, pending=False)
        state = snapshot(RUN+'/D-'+tag)
        check(state['phase']=='offline' and state['pending'] is None and state['epoch']==epoch, 'logout')


if __name__ == '__main__':
    review()
    print('9aq: three previews cancelled, three distinct writes, one certificate, +600 XP, relog OK')

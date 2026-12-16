"""Check the private 9an Debi snapshots offline. No live requests or private output."""
from copy import deepcopy
from hashlib import sha256
import json
import sys

from review_client_saves import ROOT, check, compare, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest

sys.path.insert(0, str(ROOT.parent / 'gateway'))
from quest_action import _ACCEPT_TEXT

RUN = '9an-01'
BOOK = '4643dacd3407db10bb8d8569b277da5ad12cf663b9ab9d2b5f3c373007583065'


def timeline(rows):
    start = one(rows, 'start')
    for name in ('quest-action-ui', 'quest-journal', 'play-shell', 'daily-route', 'frontier'):
        file = name+'.js'
        check(start['web'][file] == digest('f3c8e7c1', 'web/'+file), 'served build')
    check({r['seat'] for r in rows} == {'D'}, 'seat')
    login = ['login', 'characters/select']
    paths = login + ['move']*8 + ['npc/open'] + ['npc/select']*4 + [
        'quests/action', 'npc/close', 'logout', *login, 'logout']
    for kind in ('request', 'response'):
        check([r['path'] for r in matching(rows, kind)] == ['api/'+p for p in paths], kind)
    check(all(r['status'] == 200 for r in matching(rows, 'response')), 'HTTP')
    action = one(rows, 'request', path='api/quests/action')
    check(one(rows, 'audit', tag='cancel')['mono'] < action['mono'] <
          one(rows, 'audit', tag='receipt')['mono'], 'cancel/send/receipt')
    check([(r['step'], r['revision']) for r in matching(rows, 'menu')] ==
          [(n,n) for n in range(1,6)], 'menu')
    one(rows, 'arrival', segments=8, target=[159,93])
    one(rows, 'released', epoch=149)
    check([(r['tag'], r['empty'], r['visible'], r['entries'], r['clues'])
           for r in matching(rows, 'book')] == [('empty', True, False, 0, 0)] +
          [(name, False, True, 1, 3) for name in ('active','refreshbook','saved')], 'journal')
    check([(r['epoch'], r['ready_edge']) for r in rows if 'ready_edge' in r] ==
          [(146,True), (146,True), (146,False), (148,True), (148,False)], 'two logins')


def review():
    folder = ROOT / ('multi-'+RUN)
    with (folder / 'timeline.ndjson').open(encoding='utf8') as stream:
        rows = list(map(json.loads, stream))
    timeline(rows)
    base = snapshot('10ad-02/D-final')
    check(base['epoch'] == 143 and base['world']['quests'] == {} and
          base['world']['player']['cell'] == [117,91], 'baseline')
    candidate = None
    receipt = None
    for tag, epoch, entry, menus, updates in [
            ('empty',146,4,0,0), ('near',146,4,0,0), ('cancel',146,4,5,0),
            ('receipt',146,4,6,1), ('active',146,4,6,1), ('refreshbook',146,4,6,1),
            ('saved',148,9,0,0)]:
        state = snapshot(RUN+'/D-'+tag)
        one(rows, 'audit', tag=tag, epoch=epoch, entry=entry, connections=1, pending=False)
        check((state['epoch'],state['entry_generation']) == (epoch,entry), 'generation')
        expected = deepcopy(base)
        if updates or tag == 'saved':
            expected['world']['quests'] = {'1':1}
        if tag == 'saved':
            # Only the fresh player record persists the new arrival cell.
            expected['world']['player']['cell'] = [159,93]
        compare('D', expected, state)
        counts = state['packet_counts']
        for key, value in [('send:166',menus), ('receive:167',menus),
                           ('receive:66',updates), ('receive:67',1),
                           ('send:114',0 if tag in ('empty','saved') else 8)]:
            check(counts.get('zone:'+key,0) == value, 'packet count')
        op = state['quest_action']['operation']
        if tag == 'cancel':
            candidate = state['quest_action']['candidate']
            check(op is None and candidate['action']=='accept' and candidate['revision']==5
                  and candidate['expected_resource']==210, 'cancel')
        if tag == 'receipt':
            receipt = op
            check(op['action']=='accept' and op['quest']==1 and op['epoch']==146 and
                  op['write_started'] is True and op['status']=='confirmed' and
                  op['revision']==candidate['revision'] and op['npc_key']==candidate['npc_key'] and
                  op['expected']==candidate['expected'] and op['observed']['quest']=={'quest':1,'state':1}
                  and op['observed']['dialog']['text']==_ACCEPT_TEXT, 'accept')
        if tag in ('active','refreshbook','saved'):
            previous = dict(receipt, prior_session=True) if tag=='saved' else receipt
            check(op == previous, 'receipt continuity')
            check(sha256((folder / f'D-{tag}.png').read_bytes()).hexdigest()==BOOK, 'book image')
    for tag, epoch, entry in [('off',147,5), ('done',149,10)]:
        state = snapshot(RUN+'/D-'+tag)
        one(rows, 'audit', tag=tag, epoch=epoch, entry=entry, connections=0, pending=False)
        check(state['phase']=='offline' and state['pending'] is None and
              (state['epoch'], state['entry_generation'])==(epoch,entry), 'logout')


if __name__ == '__main__':
    review()
    print('9an: cancel, one confirmed acceptance, refresh, independent save and logout OK')

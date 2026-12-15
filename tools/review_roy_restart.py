"""Read-only review of the isolated 9AT Roy acceptance and gateway restart."""
from copy import deepcopy
import json

from review_client_saves import ROOT, check, persistent, snapshot
from review_evasion_pair import SESSION, events, matching, one
from quest_guild_late import REPLIES
from quest_guild import HERO_FIELDS
from pet_summon_session import strict_equal


def verify_processes(first, second):
    a, b = [one(rows, 'start') for rows in (first, second)]
    check(a['pid'] != b['pid'] and one(first, 'released')['mono'] < b['mono']
          and a['epoch'] == 200 and b['epoch'] == 203, 'separate gateways')
    check(a['entry_script'] == 'gateway/standalone.py'
          and all(a[k] == b[k] for k in ('entry_script', 'entry_sha', 'web', 'gateway')), 'same code')
    steps = ['api/move']*14 + ['api/npc/open', 'api/npc/select', 'api/npc/select',
                              'api/quests/action', 'api/npc/close']
    for rows, extra, epoch in ((first, steps, 202), (second, [], 205)):
        expected = SESSION[:-1]+extra+SESSION[-1:]
        check(all(r['seat']=='D' and r['kind'] not in ('denied','requestfailed','pageerror') for r in rows)
              and one(rows, 'released')['epoch']==epoch, 'exclusive session')
        for kind in ('request','response'):
            check([r['path'] for r in matching(rows,kind)] == expected, 'unexpected '+kind)
        check(all(r['status']==200 for r in matching(rows,'response')), 'http result')
    check([(r['step'],r['revision']) for r in matching(first,'menu')]==[(1,1),(2,2),(12,3)], 'menu')
    check(one(first,'audit',tag='cancel')['mono'] <
          one(first,'request',path='api/quests/action')['mono'] <
          one(first,'audit',tag='receipt')['mono'], 'cancel then confirm')
    check([(r['tag'],r['entries'],r['routes'],r['prior']) for r in matching(first+second,'book')]==[
        ('initial',3,2,False),('first',4,3,False),('refreshbook',4,3,False),('final',4,3,True)], 'task page')


def verify_receipts(receipts, original):
    check([(e['epoch'],e['id']) for e in receipts]==[(201,286),(201,290),(201,292),(201,297),(204,58)],
          'operation sequence')
    result = original['observed']
    check(original['kind']=='quest_action' and original['epoch']==201 and original['write_started'] is True
          and original['action']=='accept' and original['quest']==143 and original['status']=='confirmed'
          and original['revision']==3 and original['request_id'] and 'prior_session' not in original
          and result['dialog']['npc']==original['npc'] and result['dialog']['text_encoding_valid'] is True
          and result['dialog']['text']==REPLIES[143,'accept']
          and strict_equal(result,dict(quest=dict(quest=143,state=1),dialog=result['dialog'],
                                      consumed=[],item=None,experience=None)), 'original receipt')
    pending = dict(original,status='pending',observed=None)
    expected = [dict(pending,write_started=False), pending, dict(pending,observed=dict(result,dialog=None)),
                original, dict(original,prior_session=True)]
    check(strict_equal([e['state']['operation'] for e in receipts],expected), 'receipt mismatch')


def review():
    def rows(run):
        with (ROOT/f'multi-9at-0{run}'/'timeline.ndjson').open() as stream:
            return list(map(json.loads,stream))

    first, second = rows(1), rows(2)
    verify_processes(first,second)
    copies = {r['tag']:snapshot(f"9at-0{i}/D-{r['tag']}")
              for i,run in enumerate((first,second),1) for r in matching(run,'audit')}
    old = persistent(snapshot('8ai-01/D-final'))
    check(old['map']=='057' and old['player']['cell']==[68,86]
          and old['quests']=={'1':1,'138':2,'139':1} and len(old['pets'])==6
          and all(p['resource']!=61 for p in old['pets'].values()), 'starting save')
    current = dict(old,quests={**old['quests'],'143':1})
    op = copies['receipt']['quest_action']['operation']
    before = dict(quests=old['quests'], inventory=old['inventory'], gold=old['player']['gold'],
                  hero={k:old['player'][k] for k in HERO_FIELDS})
    cancel = copies['cancel']
    npc = cancel['world']['entities'][op['npc_key']]
    check(npc['id']==op['npc'] and npc['resource']==248 and npc['cell']==[145,192]
          and npc['entry_generation']>0 and cancel['quest_action']['operation'] is None
          and strict_equal(op['expected'],before)
          and strict_equal(cancel['quest_action']['candidate'],dict(epoch=201,revision=3,action='accept',
              npc_key=op['npc_key'],expected_resource=248,expected=before)), 'preimage')
    for tag,s in copies.items():
        if tag in ('off','done'):
            check(s['phase']=='offline' and not s['pending'], 'exit')
            continue
        prior = tag=='final'
        started = tag not in ('initial','near','cancel')
        wanted = deepcopy(current if started else old)
        if prior:
            wanted['player']['cell']=[141,188]
        check(strict_equal(persistent(s),wanted) and s['epoch']==(204 if prior else 201)
              and s['entry_generation']==4 and s['social']['trade']=='idle'
              and s['social']['party_op'] is None, 'save or social mismatch')
        if tag!='initial':
            motion = s['latest'][0]
            check(motion['position_valid'] and motion['target']==[141,188], 'landing')
        counts = s['packet_counts']
        count = 0 if prior or tag in ('initial','near') else 4 if started else 3
        check(counts.get('zone:send:166',0)==counts.get('zone:receive:167',0)==count
              and counts.get('zone:receive:66',0)==int(started and not prior)
              and counts['zone:receive:67']==1, 'dialog/log counts')
        if started:
            check(strict_equal(s['quest_action']['operation'],dict(op,prior_session=True) if prior else op),
                  'history on page')
    stream = list(events('D',201,206))
    verify_receipts([r for r in stream if r['type']=='quest_action' and r['state']['operation']], op)
    check([(r['epoch'],r['id'],r['quests']) for r in stream if r['type']=='quests_state' and r['complete']]
          == [(201,62,old['quests']),(201,291,current['quests']),(204,62,current['quests'])], 'log evidence')
    check([r['epoch'] for r in stream if r['type']=='phase' and r['phase']=='offline']==[202,203,205,206],
          'offline epochs')


if __name__=='__main__':
    review()
    print('9AT: one acceptance, refresh, gateway restart, unchanged assets and prior receipt verified')

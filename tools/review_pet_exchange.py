"""Reconcile 8ar-02 on local evidence, no network or game actions."""
from copy import deepcopy
import json

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_tree_contacts import LOG_ROOT


TAGS = ('first', 'npc981', 'npc742', 'refresh', 'off', 'final', 'done')
START, FROM, END = [117,99], [112,107], [112,115]


def verify(rows, states, events, before):
    login = ['api/login','api/characters/select']
    read = ['api/npc/open','api/npc/close']
    expected = login + read + ['api/move']*2 + read + ['api/logout'] + login + ['api/logout']
    check(all(r['seat']=='A' for r in rows), 'seat')
    check([r['path'] for r in rows if r['kind']=='request']==expected, 'request sequence')
    check([(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in expected],
          'response sequence')
    check([r['kind'] for r in rows if r['kind'] not in
           ('request','response','sample','timing','social','audit','read')]==['start','released'], 'lifecycle')
    check([(r['epoch'],r['ready_edge']) for r in rows if 'ready_edge' in r]==
          [(1959,True),(1959,True),(1959,False),(1961,True),(1961,False)], 'refresh and relog')
    check([(r['zone'],r['resource'],r['level'],r['minimum'],r['options'])
           for r in rows if r['kind']=='read']==[('057',rid,33,150,0) for rid in (981,742)], 'page')
    check([r['tag'] for r in rows if r['kind']=='audit']==list(TAGS), 'audit order')
    for row,tag,epoch,entry,count in zip([r for r in rows if r['kind']=='audit'], TAGS,
            (1959,1959,1959,1959,1960,1961,1962), (4,4,4,4,5,9,10), (0,1,2,2,2,0,0), strict=True):
        s = states[tag]
        online = tag not in ('off','done')
        phase = 'online' if online else 'offline'
        for source in (row,s):
            check((source['epoch'],source['entry' if source is row else 'entry_generation'],
                   source['phase'],bool(source['pending']))==(epoch,entry,phase,False),'entry')
        check(row['connections']==int(online), 'connections')
        packets = s['packet_counts']
        check(packets.get('zone:send:166',0)==packets.get('zone:receive:167',0)==count,'dialogue count')
        check(packets.get('zone:send:114',0)==(2 if count==2 else 0),'walk count')
        if not online:
            continue
        baseline = deepcopy(before)
        if tag=='final':
            baseline['world']['player']['cell'] = END
        compare('A',baseline,s)
        check(s['world']['player']['level']==33 and not s['world']['pickup_pending'], 'level or pickup')
        # During the segment the reported origin is not the saved arrival.
        motion = s['latest'][0]
        points = (END,END) if tag=='final' else (FROM,END) if count==2 else (START,START)
        check((motion['cell'],motion['target'])==points,'motion')
    check(len(events)==6,'event count')
    times,requests = [],set()
    for i,(rid,loc,title) in enumerate(((981,[118,93],'宠物升降兑换系统'),(742,[108,119],'原级宠物兑换系统'))):
        pending,received,closed = events[i*3:i*3+3]
        state = states['npc'+str(rid)]
        speakers = [e for e in state['world']['entities'].values() if e['kind']==5 and e['resource']==rid]
        check(len(speakers)==1 and speakers[0]['cell']==loc and speakers[0]['entry_generation']>0, 'speaker')
        check(states[TAGS[i]]['last_event_id'] < pending['id'] < received['id'] <= state['last_event_id']
              < closed['id'] <= states['refresh']['last_event_id'], 'event order')
        request = pending['result']['request_id']
        check(request and request not in requests,'request reused')
        requests.add(request)
        for event,status in ((pending,'pending'),(received,'received')):
            result = event['result']
            check(not event['state']['uncertain'] and (result['request_id'],result['npc'],result['resource'],
                  result['choice'],result['status'])==(request,speakers[0]['id'],rid,1,status),'receipt')
        dialog = received['state']['dialog']
        check(dialog['request_id']==request and dialog['resource']==rid and dialog['npc']==speakers[0]['id']
              and dialog['text_encoding_valid'] and not dialog['options']
              and [item['id'] for item in dialog['items']]==[0], 'menu')
        check(all(part in dialog['text'] for part in (title,before['world']['player']['name'],'33','150级以上')),
              'qualification')
        check(not any(closed['state'].get(k) for k in ('pending','dialog','uncertain')), 'dismissal')
        times.append(round(received['bridge_ms']-pending['bridge_ms'],2))
    return times


def main():
    rows = [json.loads(line) for line in (ROOT/'multi-8ar-02/timeline.ndjson').read_text().splitlines()]
    states = {t:snapshot('8ar-02/A-'+t) for t in TAGS}
    before = snapshot('7ac-01/A-final')
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        events = [e for line in stream if b'"npc_session"' in line[:95] and b'1959' in line[:155]
                  for e in [json.loads(line)] if e['type']=='npc_session' and e['epoch']==1959]
    times = verify(rows,states,events,before)
    for case in range(9):
        r,s,e = deepcopy((rows,states,events))
        if case==0:
            next(x for x in r if x['kind']=='request' and x['path']=='api/npc/close')['path']='api/npc/select'
        elif case==1:
            e[1]['state']['dialog']['text']=''
        elif case==2:
            e[4]['state']['dialog']['options']=[dict(id=2)]
        elif case==3:
            e[4]['result']['choice']=2
        elif case==4:
            s['refresh']['packet_counts']['zone:send:166']+=1
        elif case==5:
            s['final']['world']['player']['gold']-=1
        elif case==6:
            s['final']['world']['pets'].popitem()
        elif case==7:
            s['final']['world']['player']['cell']=FROM
        else:
            s['done']['pending']=True
        try:
            verify(r,s,e,before)
        except Mismatch:
            continue
        raise Mismatch('negative control')
    print('8ar-02 qualification only, reply time (ms)',times,'relog and 9 negative controls OK')


if __name__=='__main__':
    main()

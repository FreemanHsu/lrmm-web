"""Read-only 7at evidence. No raw frames, player names or requests in the report."""
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_east_coast import read, rows, timeline, digest, LOGIN
from review_paired_positions import BW
from review_town_returns import RUNTIME
from review_trade_history import (audit as history, check_runtime, find_receipt, image, packets,
                                  read_record, receipt_path, reconcile_trade, STATES, strict_equal)


RUN = '7at-01'
BASE = '7a5f4db8'
PAUSE = '553215c7b38b7ef727c645078c96ffb1b074d609182a5ea4975d739b9025a195'
END = dict(BW,A=(2165,3422765148),D=(292,518180496),E=(181,340369178))
# Trade visit, entry, opening GP, change, approach segments.
VISITS = {'A':(2161,9,107902677,-1,6),'D':(288,9,1,1,1),'E':(177,4,0,0,0)}
INTENTS = [('A','invite','D',14),('D','accept','A',15),('A','gold','D',17),
           ('A','ready','D',19),('D','ready','A',18),('D','confirm','A',20),('A','confirm','D',21)]


def trip(k, pages):
    epoch, entry, opening, change, legs = VISITS[k]
    events = read(k,BW[k],END[k])
    start, = rows(pages,'start')
    filename = 'tests/browser/pause_trade_read.py' if k=='A' else 'gateway/standalone.py'
    check(start['entry_script']==filename and start['entry_sha']==
          (PAUSE if k=='A' else digest(BASE,filename)), 'reader')
    for folder,file in [('web','social-ui.js'),('web','world-player.js'),('gateway','player_trade.py'),
                        ('gateway','player_trade_session.py'),('gateway','standalone.py')]:
        check(start[folder][file]==digest(BASE,folder+'/'+file),'version')
    path = LOGIN[:2]+['api/move']*legs+LOGIN[2:] if legs else []
    path += LOGIN[:2]+['api/player-trade']*sum(who==k for who,*_ in INTENTS)+LOGIN[2:]+LOGIN
    check([r['path'] for r in rows(pages,'request')]==path and
          [(r['path'],r['status']) for r in rows(pages,'response')]==[(p,200) for p in path],
          'submission count')
    check(not any(r['kind'] in ('denied','failure','requestfailed','consoleerror','pageerror') for r in pages)
          and [r['epoch'] for r in rows(pages,'released')]==[epoch+3],'release')
    check([r['epoch'] for r in rows(events,'entry')]==([epoch-2] if legs else [])+
          [epoch,epoch+2],'independent visits')
    check([(r['epoch'],r['entry']) for r in pages if r.get('ready_edge')]==
          ([(epoch-2,4)] if legs else [])+[(epoch,entry)]*{'A':3,'D':2,'E':1}[k]+
          [(epoch+2,entry+5)],'reload versus fresh login')
    notices = [r for r in rows(pages,'social') if r['event']=='player_trade']
    check([r['trade'] for r in notices]==STATES[k].split() and
          all(r['epoch']==epoch and r['trade_revision']==i for i,r in enumerate(notices,15)),'status order')
    if k=='E':
        check(len(rows(pages,'privacy'))==3 and all(r['idle'] and r['no_price'] for r in rows(pages,'privacy'))
              and all(not r['offers'] and r['trade'] in (None,'idle') for r in rows(pages,'social')),
              'observer')
    data = {r['tag']:snapshot(RUN+'/'+k+'-'+r['tag']) for r in rows(pages,'audit')}
    tags = ['initial']+(['arrived','walkoff'] if legs else [])+['before','offer','locked']
    tags += {'A':['during','afterrefresh'],'D':['during'],'E':['witness']}[k]
    check([r['tag'] for r in rows(pages,'audit')]==
          tags+['after','reload','off','final','last','done'],'complete visit record')
    baseline = snapshot('joint-audit-04/'+k+'-final')
    check(baseline['world']['player']['gold']==opening,'preimage')
    if legs:
        check(data['arrived']['packet_counts']['zone:send:114']==legs and
              [m['target'] for m in data['arrived']['latest'] if m['slot']==0]==[[117,99]],'walk')
    for tag,s in data.items():
        if tag in ('off','done','walkoff'):
            check(s['phase']=='offline' and not s['pending'] and not s['world']['player'],'offline')
            continue
        expect = deepcopy(baseline)
        if not legs or tag not in ('initial','arrived'):
            expect['world']['player']['cell']=[117,99]
        if tag in ('during','afterrefresh','after','reload','final','last'):
            expect['world']['player']['gold']+=change
        check(strict_equal(persistent(expect),persistent(s)),'current assets')
        if tag in ('last','final'):
            check((s['epoch'],s['entry_generation'])==(epoch+2,entry+5),'independent save')
            compare(k,expect,s)
        elif tag not in ('initial','arrived'):
            check((s['epoch'],s['entry_generation'])==(epoch,entry),'same session')
        status = {'offer':'open','locked':'both_ready','during':'confirming' if k=='A' else 'confirmed',
                  'afterrefresh':'confirming','after':'confirmed','reload':'confirmed'}.get(tag,'idle')
        if k=='E':
            status='idle'
        check(s['social']['trade']==status and s['social']['offers']==(status!='idle'),'displayed state')
    packets(k,data)
    return events,data


def interval(pages,events,states):
    first,last = rows(events['A'],'fault')
    check([first['action'],last['action']]==['test_pause_after_trade_balance','test_resume_after_trade_balance']
          and first['epoch']==last['epoch']==2161 and 4000<=last['bridge_ms']-first['bridge_ms']<4100,
          'local pause')
    check(all(not rows(events[s],'fault') for s in 'DE'),'peer interruption')
    mid, = rows(pages,'mid')
    check(mid['seat']=='A' and mid['locked'] is True and mid['actions']==0 and mid['no_commit'] is True
          and mid['status']=='confirming' and mid['other']=='confirmed' and mid['record']=='unconfirmed'
          and mid['message'] is True,'waiting UI')
    a,d = states['A']['during'],states['D']['during']
    refreshed = states['A']['afterrefresh']
    check(a['social']['trade']==refreshed['social']['trade']=='confirming' and
          d['social']['trade']=='confirmed' and
          all(states[k]['after']['social']['trade']=='confirmed' for k in 'AD'),'split result')
    check(abs(a['bridge_ms']-d['bridge_ms'])<2 and first['bridge_ms']<min(a['bridge_ms'],d['bridge_ms'])
          and max(a['bridge_ms'],d['bridge_ms'])<mid['mono']*1000<refreshed['bridge_ms']<last['bridge_ms'],
          'paired audit')
    check([s['social']['trade_revision'] for s in (a,d,refreshed)]==[23,23,23]
          and a['last_event_id']==refreshed['last_event_id']==first['id'],'revision')
    check(any(r.get('ready_edge') and r['epoch']==2161 and r['seat']=='A' and
              refreshed['bridge_ms']<r['mono']*1000<last['bridge_ms'] for r in pages),'ready during pause')
    for s,n in ((a,3),(refreshed,3),(d,4)):
        counts = s['packet_counts']
        check(counts['zone:receive:170']==n and counts['zone:receive:190']==1 and
              counts['zone:send:174']==1,'wire during pause')
    for k,s in [('A',a),('D',d)]:
        paid, = [e for e in rows(events[k],'gold') if e['epoch']==s['epoch']
                 and states[k]['before']['last_event_id']<e['id']<=s['last_event_id']]
        check(paid['gold']==s['world']['player']['gold'] and paid['bridge_ms']<s['bridge_ms'],'balance')
        notice, = [r for r in rows(pages,'social',k) if r['event']=='player_trade' and r['trade']=='confirmed']
        check(notice['mono']*1000>last['bridge_ms'] if k=='A' else
              notice['mono']*1000<d['bridge_ms'],'terminal order')


def controls(pages,events,states):
    # Change detached timing and status evidence only. Never touch a journal.
    for case in range(12):
        p,e,s = deepcopy((pages,events,states))
        mid, = rows(p,'mid')
        a = s['A']['during']
        if case==0: mid['locked']=False
        if case==1: mid['actions']=1
        if case==2: mid['no_commit']=False
        if case==3: mid['record']='confirmed'
        if case==4: s['D']['during']['social']['trade']='confirming'
        if case==5: s['A']['afterrefresh']['social']['trade']='confirmed'
        if case==6: s['A']['afterrefresh']['packet_counts']['zone:send:174']=2
        if case==7: a['packet_counts']['zone:receive:170']=4
        if case==8: a['world']['player']['gold']+=1
        if case==9: a['bridge_ms']+=20
        if case==10: rows(e['A'],'fault')[1]['bridge_ms']-=1000
        if case==11: s['A']['after']['social']['trade']='unconfirmed'
        try:
            interval(p,e,s)
        except Mismatch:
            continue
        raise Mismatch('altered receipt interval accepted')
    print('12 altered interval records rejected.')


def audit(current=False):
    pages = timeline(RUN)
    check([(r['seat'],r['action'],r['to'],r['revision']) for r in rows(pages,'intent')]==INTENTS,
          'intents')
    check([(r['seat'],r['outgoing'],r['incoming'],r['revision']) for r in rows(pages,'reviewed')]==
          [('A',1,0,21),('D',0,1,20)],'confirmation screens')
    events,states = {},{}
    for k in VISITS:
        events[k],states[k] = trip(k,[r for r in pages if r['seat']==k])
    interval(pages,events,states)
    for tag in ('before','offer','locked','after','final'):
        players = {k:states[k][tag]['world']['player'] for k in VISITS}
        for k in VISITS:
            actual = [m for m in states[k][tag]['world']['entities'].values() if m['kind']==3]
            check(len(actual)==2 and all(any(m['name']==p['name'] and m['id']==p['entity_id'] and
                  m['cell']==[117,99] for m in actual) for j,p in players.items() if j!=k),'audience')
    records = []
    for k,old in zip('AD',history()[3],strict=True):
        file = RUNTIME[k]/'player-trade-journal.json'
        check(read_record(receipt_path(file,old))==old,'prior receipt')
        record = find_receipt(file,*VISITS[k][:2],image(states[k]['before']),image(states[k]['after']))
        check(record['owner']==states[k]['before']['world']['player']['name'] and
              record['peer']['name']==states['D' if k=='A' else 'A']['before']['world']['player']['name']
              and record['mine']==dict(items=[],gold=int(k=='A')) and
              record['theirs']==dict(items=[],gold=int(k=='D')),'quote')
        if current:
            check(read_record(file)==record,'live receipt')
        records.append(record)
    report = reconcile_trade(*records,*(states[k]['final']['world'] for k in 'AD'),independent_reentry=True)
    check(report['status']=='confirmed' and report['net_gold_loss']==0 and
          [(s['gold_delta'],s['pocket_changes'],s['equipment_changes']) for s in report['sides']]==
          [(-1,0,0),(1,0,0)],'settled')
    if current:
        check_runtime(RUNTIME['A'],{k:v[0] for k,v in END.items()},member_delivery=True)
        check(not (RUNTIME['E']/'player-trade-journal.json').exists(),'third account')
        check(json.loads((RUNTIME['A']/'fare-journal.json').read_bytes())==
              json.loads((ROOT/'multi-9bp-01/fare-3.json').read_bytes()),'fare')
    print('4 s balance-to-notice pause with refresh. One confirmation each, -1/+1 GP, no fee. Three saves.')
    return pages, events, states


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    controls(*audit(bool(sys.argv[1:])))

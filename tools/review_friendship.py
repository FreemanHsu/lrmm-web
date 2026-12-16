"""Replay private 9BJ/9BK records locally. Never emit player data or request IDs."""
from copy import deepcopy
from hashlib import sha256
import json
import re
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_tree_contacts import LOG_ROOT
from review_tree_survey import versions
from review_trial_menus import anchor


VISIT = '4ba51b60423881c99dcf428d8b6f7703a3e26332'
RETURN = 'cd74da13b6d7a1b1bdd453418f4caf3fee892138'
GOLD = 107905177
START, GATE, LAND, FRIEND, EXIT = [117,99], [155,99], [135,117], [150,110], [137,93]
# epoch, entry map, saved entry cell, observed movement target, walk count, sent/received NPC
SAVES = {
    '9bj-01': {
        'first': (2051,'057',START,START,0,0,0),
        'free': (2051,'057',START,GATE,5,1,1),
        'final': (2053,'057',GATE,GATE,0,0,0)},
    '9bj-02': {
        'first': (2056,'057',GATE,GATE,0,0,0),
        'landing': (2057,'111',LAND,LAND,0,2,1),
        'story': (2057,'111',LAND,FRIEND,2,3,2),
        'friend': (2057,'111',LAND,FRIEND,2,4,3),
        'terms': (2057,'111',LAND,FRIEND,2,5,4),
        'refreshed': (2057,'111',LAND,FRIEND,2,5,4),
        'ride': (2057,'111',LAND,EXIT,5,6,5),
        'stopped': (2057,'111',LAND,EXIT,5,6,5),
        'final': (2059,'111',EXIT,EXIT,0,0,0)},
    '9bk-01': {
        'first': (2062,'111',EXIT,EXIT,0,0,0),
        'ride': (2062,'111',EXIT,EXIT,0,1,1),
        'depart': (2062,'111',EXIT,EXIT,0,1,1),
        'arrived': (2063,'057',GATE,GATE,0,2,1),
        'town': (2063,'057',GATE,GATE,0,2,1),
        'final': (2065,'057',GATE,GATE,0,0,0)},
}
ACTIONS = {
    '9bj-01': 'move move move move move npc/open npc/close',
    '9bj-02': 'npc/open npc/select move move npc/open npc/select npc/select npc/close move move move npc/open npc/close',
    '9bk-01': 'npc/open npc/fare',
}


def timeline(run, rows):
    paid = int(run=='9bk-01')
    revision = RETURN if paid else VISIT
    versions(rows[0],revision)
    for file in ['web/quest-journal.js','web/fare-ui.js','gateway/npc_policy.py','gateway/fare_session.py']:
        folder,name = file.split('/')
        data = subprocess.check_output(['git','show',revision+':'+file],cwd=ROOT.parent)
        check(rows[0][folder][name]==sha256(data).hexdigest(),'build')
    manifest = json.loads(subprocess.check_output(['git','show',revision+':assets-manifest.json'],cwd=ROOT.parent))
    check(rows[0]['web']['npc-assets.js']==manifest['files']['npc-assets.js']['sha256'],'art version')
    first, last = (SAVES[run][k][0] for k in ('first','final'))
    check(rows[0]['kind']=='start' and rows[0]['epoch']==first-1 and
          rows[-1]['kind']=='released' and rows[-1]['epoch']==last+1,'lifetime')
    check(all(r['seat']=='A' and r['kind'] not in ('requestfailed','denied','pageerror')
              for r in rows),'page errors')
    ready = [(s[0],s[1]) for k,s in SAVES[run].items() if k in ('first','landing','refreshed','arrived','final')]
    check([(r['epoch'],r['map']) for r in rows if r.get('ready_edge')]==ready,'ready boundaries')
    actions = 'login characters/select '+ACTIONS[run]+' logout login characters/select logout'
    posts = ['api/'+p for p in actions.split()]
    check([r['path'] for r in rows if r['kind']=='request']==posts and
          [(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in posts],'requests')
    seq = [r['tag'] if r['kind']=='audit' else r['kind'] for r in rows
           if r['kind'] in ('preview','cancel','audit','safety')]
    expected = list(SAVES[run])[:-1]+['off','final','done','safety']
    if paid:
        expected[2:2] = ['preview','cancel','preview']
        check([r['price'] for r in rows if r['kind']=='preview']==[500,500],'amount')
        fare, = [r for r in rows if r.get('path')=='api/npc/fare' and r['kind']=='request']
        check(next(r['mono'] for r in rows if r.get('tag')=='depart') < fare['mono'] <
              next(r['mono'] for r in rows if r.get('tag')=='arrived'),'confirmation order')
    safety, = [r for r in rows if r['kind']=='safety']
    check(seq==expected and all(r['mono']<safety['mono'] for r in rows if r['kind']=='request') and safety['same_other_journals'] is True
          and safety['paid']==safety['verified']==paid,'cancel or journals')
    for row in rows:
        if row['kind']!='audit':
            continue
        tag = row['tag']
        s = snapshot(run+'/A-'+tag)
        check(not s['pending'] and not row['pending'] and s['phase']==row['phase'] and
              s['epoch']==row['epoch'] and s['entry_generation']==row['entry'],'audit')
        if tag in ('off','done'):
            check(s['epoch']==last+(-1 if tag=='off' else 1) and s['phase']=='offline'
                  and row['connections']==0 and s['world']['player'] is None,'exit')
        else:
            check(row['connections']==1,'connection')
            reconcile(s,*SAVES[run][tag])


def reconcile(s,epoch,zone,cell,target,walk,sent,received):
    baseline = snapshot('8bd-02/A-final')
    expected = persistent(baseline)
    check(baseline['epoch']==2048 and expected['player']['gold']==GOLD and
          len(expected['pets'])==23 and len(expected['quests'])==9,'baseline')
    expected['map'] = zone
    expected['player'].update(cell=cell,gold=GOLD-500*int(epoch>=2063))
    check(s['epoch']==epoch and persistent(s)==expected and s['world']['synthesis_techniques_complete']
          and s['world']['synthesis_techniques']==baseline['world']['synthesis_techniques']
          and s['operations']=={'fare_operation':'confirmed'},'save')
    m, = [r for r in s['latest'] if r.get('slot')==0]
    check(m['target']==target and m['position_valid'] is True,'destination')
    changed = int(epoch in (2057,2063))
    keys = ('send:114','send:166','receive:167','receive:176','receive:102','receive:67','receive:66','receive:190')
    check([s['packet_counts'].get('zone:'+k,0) for k in keys]==
          [walk,sent,received,changed,1+changed,1+changed,0,int(epoch==2063)],'counters')


def events():
    kinds = {'phase','npc_session','fare_state','gold','map_leave','protocol'}
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as f:
        # Lower bound before A2050 in this append-only journal.
        f.seek(3160000000)
        f.readline()
        for line in f:
            if not re.search(rb'"epoch":20(?:5[0-9]|6[0-7])[,}]',line[:160]):
                continue
            r = json.loads(line)
            if r['type'] in kinds and 2050<=r['epoch']<=2067:
                yield r
            if r['epoch']==2067 and r['type']=='phase':
                return
    raise Mismatch('shutdown')

SITES = {283:('057',159,101),271:('111',154,106),281:('111',133,89)}
MENUS = {
    (283,1): '1c83401ffe60b47315716e696fea26929fb88aeb36c9e0a1f484329125984731',
    (271,1): '4ce163fee2aa7a0478f6eb5ec0d0d8689bc7504c4e69458c5336222c208cdb7e',
    (271,2): '0901cb0141ffa7fa80e46f4d39fbe2aca93d371606313e726f37b756c5dd8379',
    (271,12): '75242376994532188e7d13527ee929d0b6785d69791f9365b213d3eba33a5dd6',
    (281,1): '1c24764a9c4e3a6e621a93e515c62aa4b63868f12eb391f926cdff2f6b49ef73',
}
CONTACTS = [
    (2051,283,1,1,'9bj-01/A-free'),
    (2056,283,1,1,'9bj-02/A-first'),
    (2057,271,1,1,'9bj-02/A-story'),
    (2057,271,2,2,'9bj-02/A-friend'),
    (2057,271,12,3,'9bj-02/A-terms'),
    (2057,281,1,5,'9bj-02/A-ride'),
    (2062,281,1,1,'9bk-01/A-depart'),
]


def dialogs(log):
    sequence = [r for r in log if r['type']=='npc_session']
    wire = [r for r in log if r['type']=='protocol' and r['role']=='zone' and r['opcode'] in (166,167,176)]
    seen = set()
    for epoch,rid,choice,rev,path in CONTACTS:
        s = snapshot(path)
        npc,generation = anchor(s,rid,SITES[rid])
        a,b = sequence.pop(0),sequence.pop(0)
        d = b['state']['dialog']
        req = d['request_id']
        check(req and req not in seen,'reused request')
        seen.add(req)
        result = dict(request_id=req,npc=npc,resource=rid,choice=choice,
                      requested_revision=None if choice==1 else rev-1,status='pending')
        check(a['result']==result and b['result']==dict(result,status='received') and
              (d['npc'],d['resource'],d['revision'])==(npc,rid,rev),'contact')
        prefix = s['world']['player']['name']+'：'
        check(d['items'][0]['text']==d['text'] and d['items'][1:]==d['options'] and
              all(i['text_encoding_valid'] for i in d['items']),'encoding')
        payload = tuple((i['id'],i['text'].removeprefix(prefix)) for i in d['items'])
        check(sha256(repr(payload).encode()).hexdigest()==MENUS[rid,choice],'menu')
        if rid==271:
            next_choice = {1:[2],2:[12],12:[]}[choice]
            check(d.get('inquiry_choices',[])==next_choice and
                  (not next_choice or d['speaker_generation']==generation),'read choices')
        sent,reply = wire.pop(0),wire.pop(0)
        check(all(r['epoch']==epoch for r in (a,sent,reply,b)) and
              (sent['direction'],sent['opcode'],reply['direction'],reply['opcode'])==('send',166,'receive',167)
              and a['id']<sent['id']<reply['id']<b['id'],'session order')
        if epoch in (2056,2062):
            action,leave = wire.pop(0),wire.pop(0)
            check(action['epoch']==leave['epoch']==epoch and b['id']<action['id']<leave['id'] and
                  (action['direction'],action['opcode'],leave['direction'],leave['opcode'])==
                  ('send',166,'receive',176),'hop')
            if epoch==2056:
                free = sequence.pop(0)
                check(free['epoch']==2056 and b['id']<free['id']<action['id'] and
                      free['result']==dict(result,choice=2,requested_revision=1,
                                           request_id=free['result']['request_id']) and
                      free['result']['request_id'] not in seen,'free choice')
                seen.add(free['result']['request_id'])
                continue
            check(b['id']<s['last_event_id']<action['id'],'preview')
        if rid!=271 or choice==12:
            closed = sequence.pop(0)
            check(closed['epoch']==epoch and closed['result'] is None and
                  not any(closed['state'].values()) and closed['id']>b['id'],'closed')
    check(not sequence and not wire,'extra dialogue')
    return seen


def trip(log,receipt,seen):
    copies = [(ROOT/f'multi-{run}/original-fare.json').read_bytes() for run in SAVES]
    check(len(set(copies))==1,'changed earlier receipt')
    old = json.loads(copies[0])
    before = snapshot('9bk-01/A-depart')
    w = before['world']
    check(receipt['owner']==old['owner']==[2,w['player']['name'],0] and old['operation']['epoch']==1785
          and old['operation']['status']=='confirmed','passenger')
    ring = w['inventory']['pocket']['8']
    check(ring['item']==170 and ring['count']==1,'ring')
    fees = [e for e in log if e['type']=='fare_state']
    check([r['epoch'] for r in fees]==[2057,2062,2062,2062,2063],'offers')
    for row,path,rev in zip(fees[:2],['9bj-02/A-ride','9bk-01/A-depart'],[5,1],strict=True):
        s = snapshot(path)
        npc,_ = anchor(s,281,SITES[281])
        quote = dict(epoch=s['epoch'],entry_generation=s['entry_generation'],npc_key=f'5:{npc}',
                     resource=281,revision=rev,choice=5,price=500,gold=GOLD,ring_slot=8,ring=ring,
                     destination='057',layer=253)
        check(row['fare_candidate']==quote and row['fare_operation']==old['operation'] and
              row['id']<=s['last_event_id'],'offer')
    op = receipt['operation']
    check(receipt['before']==fees[1]['fare_candidate'] and op['request_id'] and op['request_id'] not in seen and
          op==dict(epoch=2062,request_id=op['request_id'],status='confirmed',before_gold=GOLD,
                   after_gold=GOLD-500,charged=True,landed=True,ring_unchanged=True),'receipt')
    for r,status in zip(fees[2:],['pending','transitioning','confirmed'],strict=True):
        check(r['fare_candidate'] is None and
              r['fare_operation']==dict(op,status=status,landed=status=='confirmed',
                                        ring_unchanged=status=='confirmed'),'fare progress')
    check([(r['epoch'],r['gold']) for r in log if r['type']=='gold']==
          [(e,GOLD) for e in [2051,2053,2056,2057,2059,2062]]+
          [(e,GOLD-500) for e in [2062,2063,2065]],'charge')
    check([(r['epoch'],r['previous_epoch'],r['from_map']) for r in log if r['type']=='map_leave']==
          [(2057,2056,'057'),(2063,2062,'111')],'handoffs')
    # This same-server return has a fresh 102 entry. Do not require a 177
    # from the other town pair or infer settlement at the first gold change.
    sequence = []
    for r in log:
        if r['epoch'] not in (2062,2063):
            continue
        if r['type']=='protocol' and r['role']=='zone' and r['opcode'] in (102,166,167,176,177):
            sequence.append(r['opcode'])
        elif r['type']=='fare_state':
            sequence.append('offer' if r['fare_candidate'] else r['fare_operation']['status'])
        elif r['type'] in ('map_leave','gold'):
            sequence.append(r['type'])
    check(sequence==[102,'gold',166,167,'offer',166,'gold','pending',176,'transitioning',
                     'map_leave',102,'gold','confirmed'],'payment order')
    check([(r['epoch'],r['phase']) for r in log if r['type']=='phase']==[
        (e,p) for e in range(2050,2068) for p in
        ('login characters selecting entering online'.split() if e in (2051,2053,2056,2059,2062,2065)
         else ['transitioning','online'] if e in (2057,2063) else ['offline'])],'connections')


def reject(fn,*args):
    try:
        fn(*args)
    except Mismatch:
        return
    raise Mismatch('altered record accepted')


def audit(runtime):
    from review_multiplayer_session import review as measure
    for run in SAVES:
        rows = list(map(json.loads,(ROOT/f'multi-{run}/timeline.ndjson').read_text().splitlines()))
        timeline(run,rows)
        print(run,measure(rows,'A'))
    reject(timeline,'9bk-01',[r for r in rows if r['kind']!='cancel'])
    reject(timeline,'9bk-01',rows[:-2]+[next(r for r in rows if r.get('path')=='api/npc/fare' and
                                               r['kind']=='request')]+rows[-2:])
    log = list(events())
    seen = dialogs(log)
    path = ROOT/'multi-9bk-01/return-receipt.json'
    receipt = json.loads(path.read_bytes())
    trip(log,receipt,seen)
    for key,value in [('after_gold',GOLD),('landed',False),('ring_unchanged',False),('status','pending')]:
        changed = deepcopy(receipt)
        changed['operation'][key] = value
        reject(trip,log,changed,seen)
    reorder = log.copy()
    i,j = [i for i,r in enumerate(log) if r['epoch']==2063 and r['type'] in ('gold','fare_state')]
    reorder[i],reorder[j] = reorder[j],reorder[i]
    reject(trip,reorder,receipt,seen)
    reject(dialogs,log+[next(r for r in log if r.get('opcode')==166)])
    copy = deepcopy(log)
    terms, = [r for r in copy if r['type']=='npc_session' and
              (r['result'] or {}).get('choice')==12 and r['result']['status']=='received']
    terms['state']['dialog']['inquiry_choices'] = [22]
    reject(dialogs,copy)
    state = snapshot('9bk-01/A-final')
    state['world']['inventory']['pocket']['8']['count'] = 0
    reject(reconcile,state,*SAVES['9bk-01']['final'])
    print('9BJ/9BK: six logins, two crossings, three story pages, one settled fare. Ten negatives rejected.')
    if runtime:
        from review_tree_survey import review
        check((LOG_ROOT/'fare-journal.json').read_bytes()==path.read_bytes(),'current receipt')
        review(True,tails=dict(A=2067,B=772,C=332,D=259,E=166))


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit(bool(sys.argv[1:]))
    except Mismatch as exc:
        sys.exit(f'Friendship mismatch: {exc}')
    except (OSError, KeyError, ValueError, IndexError, TypeError, subprocess.SubprocessError):
        sys.exit('Missing or inconsistent local friendship records')

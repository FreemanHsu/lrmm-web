"""Reconcile 10o/10p guild-store reads offline. Only aggregate results leave this tool."""
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_tree_contacts import LOG_ROOT

sys.path.insert(0,str(ROOT.parent/'gateway'))
from guild_store import ledger

# Each entry identifies a login, the last in-game checkpoint and its requests.
# M = walk, L = fetch roster, R = read and request release, B = busy.
RUNS = {
    '10o': {
        'A': [(1727,'read','MMLR'), (1729,'final','LR')],
        'B': [(579,'read','MMMLR'), (581,'final','')],
        'E': [(43,'read','MM'), (45,'final','')],
    },
    '10p': {
        'A': [(1745,'arrive','MMMMMM'), (1747,'still','LR'), (1749,'last','L')],
        'B': [(597,'arrive','MMMMMMM'), (599,'second','LB'), (601,'released','LR'), (603,'last','L')],
    },
}
FOLDERS = dict(A=LOG_ROOT, B=LOG_ROOT/'expansion/account/runtime', E=LOG_ROOT/'client-7-10/outside/runtime')
API = dict(M='api/move', L='api/guild/members', R='api/guild/store', B='api/guild/store')


def audit_journal(records, state, role, action):
    guild = state['world']['player']['guild']
    rows = [r for r in records if r['epoch']==state['epoch']]
    check(len(rows)==int(action in ('R','B')), 'missing or unexpected read')
    if not rows:
        return
    row = rows[0]
    check(row['entry']==state['entry_generation'] and row['slot']=={'A':2,'B':0}[role]
          and row['owner']==state['world']['player']['name'] and row['guild']==guild['id']
          and row['name']==guild['name'], 'journal scope')
    check((row['status'],row['counts'])==(
          ('busy',None) if action=='B' else ('released_request',[0,0])), 'release or busy')


def audit_io(rows, actions):
    expected = ['api/login','api/characters/select',*(API[a] for a in actions),'api/logout']
    for kind in ('request','response'):
        check([e['path'] for e in matching(rows,kind)]==expected, 'unexpected request sequence')
    check(all(e['status']==200 for e in matching(rows,'response')), 'HTTP result')
    req = one(rows,'request',path='api/logout')
    if not actions.endswith(('B','R')):
        return None
    start = one(rows,'request',path=API['R'])['mono']
    end = one(rows,'response',path=API['R'])['mono']
    check(one(rows,'response',path=API['L'])['mono']<start<end<req['mono'], 'list/read order')
    return start,end


def audit_counts(state, actions):
    counts = state['packet_counts']
    # C8 also carries unsolicited status. Only the send count is exact.
    expected = actions.count('L')+actions.count('B')+2*actions.count('R')
    check(counts.get('zone:send:200',0)==expected and
          counts.get('zone:receive:200',0)>=len(actions.strip('M')), 'guild traffic')


def overlap(windows):
    a,b,c = windows[1747],windows[599],windows[601]
    check(a[0]<b[0]<b[1]<a[1]<c[0]<c[1], 'contention and independent re-entry')
    check(windows[1727][1]<windows[579][0]<windows[579][1]<windows[1729][0], 'serial reads')
    return [round(1000*(t-a[0]),1) for t in (*b,a[1],*c)]


def review():
    windows,groups = {},set()
    for run,seats in RUNS.items():
        tag = run+'-01'
        with (ROOT/('multi-'+tag)/'timeline.ndjson').open() as stream:
            timeline = list(map(json.loads,stream))
        check({r['seat'] for r in timeline}==set(seats), 'seat scope')
        build = '69d3ee6e' if run=='10o' else '78c520b4'
        for seat,cycles in seats.items():
            events = [r for r in timeline if r['seat']==seat]
            start = one(events,'start')
            for path in ('gateway/guild_store.py','gateway/guild_members.py','web/social-ui.js'):
                folder,name = path.split('/')
                check(start[folder][name]==digest(build,path), 'version')
            path = FOLDERS[seat]/'guild-store-journal.json'
            records = ledger(json.loads(path.read_text())) if path.exists() else []
            indices = [i for i,r in enumerate(events) if r['kind']=='request' and r['path']=='api/login']
            check(len(indices)==len(cycles), 'login count')
            indices.append(len(events))
            final = snapshot(tag+'/'+seat+'-'+cycles[-1][1])
            saved_cell = final['world']['player']['cell']
            cell = [117,99] if run=='10o' else [125,91 if seat=='A' else 97]
            for i,(epoch,label,actions) in enumerate(cycles):
                part = events[indices[i]:indices[i+1]]
                interval = audit_io(part,actions)
                end = one(part,'audit',tag=label)
                if interval:
                    check(interval[1]<end['mono'], 'response before checkpoint')
                    windows[epoch] = interval
                state = snapshot(tag+'/'+seat+'-'+label)
                check(state['epoch']==end['epoch']==epoch and state['entry_generation']==end['entry'],
                      'checkpoint scope')
                audit_counts(state,actions)
                audit_journal(records,state,seat,actions[-1:])
                player = state['world']['player']
                # The initial world cell is the spawn point. Movement is recorded separately.
                baseline = dict(state,world=dict(state['world'],player=dict(player,cell=saved_cell)))
                guild = compare(seat,baseline,final)
                check(state['social']['trade']=='idle' and not state['social']['party_size'], 'social change')
                groups.add((guild,player['guild']['name']))
                leaders = [m for m in state['latest'] if m['slot']==0]
                check(len(leaders)==1 and leaders[0]['position_valid'] and leaders[0]['target']==cell and
                      (i==0 or leaders[0]['cell']==cell==player['cell']), 'clerk re-entry')
            out = snapshot(tag+'/'+seat+'-out')
            check(out['phase']=='offline' and out['epoch']==one(events,'released')['epoch'], 'release')
    check(len(windows)==6 and len(groups)==1, 'read count or guild')
    return overlap(windows)


if __name__=='__main__':
    try:
        print('5 listings with release requests, 1 busy, 0 outsider reads. Relative ms:', review())
    except (Mismatch,OSError,ValueError,KeyError,IndexError,TypeError):
        raise SystemExit('10o/10p evidence incomplete or changed') from None

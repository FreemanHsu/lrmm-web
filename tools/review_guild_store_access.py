"""Verify 10ad private owner/removed/departed evidence. No connections or raw output."""
from copy import deepcopy
from functools import lru_cache
import json

from review_client_saves import ROOT, check, compare, snapshot
from review_guild_sessions import matching, one
from review_guild_store_reads import audit_journal, audit_io, audit_counts, ledger, LOG_ROOT
from review_remote_appearances import digest


SEATS = {
    'A': ('8ab-02/A-verified', LOG_ROOT, 1873, [117,91]),
    'D': ('8ab-02/D-saved', LOG_ROOT/'client-7-10/founder/runtime', 136, [117,91]),
    'E': ('7s-01/E-final', LOG_ROOT/'client-7-10/outside/runtime', 125, [117,99]),
}
ROSTER_ACTIONS = {1: ('L',''), 2: ('LR','L')}
PHASES = {
    1: (('initial','together','roster'), ('saved',)),
    2: (('together','roster','read','refresh'), ('saved','final')),
}


@lru_cache(None)
def version(path):
    return digest('3be26fd6',path)


def probes(rows, owner):
    # Only run 02 used the JSON spacing of the re-encoded stream.
    streams = [matching(rows,'probe',tag=key) for key in ('catalog','vault')]
    check(all(len(s)==3 for s in streams),'sample count')
    for i,(catalog,vault) in enumerate(zip(*streams)):
        check(catalog['events']==vault['events']>0 and not catalog['snapshot']
              and not catalog['stream_matches'] and not catalog['visible'],'listing exposure')
        check(vault['snapshot']==owner and not vault['visible'] and
              vault['stream_matches']==((2,2,3)[i] if owner else 0),'vault projection')
        mark = one(rows,'role',tag=('read','refresh','final')[i])
        limit = one(rows,'role',tag=('refresh','saved')[i]) if i<2 else one(rows,'released')
        check(mark['mono']<catalog['mono']<=vault['mono']<limit['mono'],'probe order')
    check(streams[0][2]['events']>streams[0][1]['events']>=streams[0][0]['events'],'relog stream')


def permission(row, owner, run):
    tag = row['tag']
    roster = owner and tag in ('roster','read','refresh','final')
    read = owner and tag in ('read','refresh')
    check(not row['overflow'] and not row['stock'] and (tag=='initial' or row['visible']==2),
          'visible during check')
    check(row['former']==(not owner) and row['memberMeta']==owner and
          row['listed']==row['matching']==row['ownLeader']==row['hasView']==roster and
          row['count']==3*roster and row['leaders']==int(roster),'roster projection')
    check(row['controls']==int(roster and not read) and row['empty']==row['released']==read
          and row['counts']==([0,0] if read else None)
          and row['status']==('closed' if read else 'available' if roster else None),'read controls')
    if run==2:
        check(row['denied']==(not owner) and row['header']==roster,'denied vs heading')


def review():
    guilds = set()
    for run,phases in PHASES.items():
        tag = f'10ad-0{run}'
        with (ROOT/('multi-'+tag)/'timeline.ndjson').open() as stream:
            events = list(map(json.loads,stream))
        check({e['seat'] for e in events}==set(SEATS) and
              not any(e['kind'] in ('requestfailed','denied','pageerror') for e in events),'sessions')
        check(len(matching(events,'listing'))==run-1,'listing count')
        for seat,(base,root,first,cell) in SEATS.items():
            rows = [e for e in events if e['seat']==seat]
            owner = seat=='A'
            original = snapshot(base)
            moved = deepcopy(original)
            moved['world']['player']['cell'] = cell
            journal = root/'guild-store-journal.json'
            records = ledger(json.loads(journal.read_text())) if journal.exists() else []
            start = one(rows,'start')
            for path in ('gateway/guild_store.py','gateway/guild_members.py','web/social-ui.js','web/social-ui.css'):
                folder,name = path.split('/')
                check(start[folder][name]==version(path),'session build')
            first += 5*(run-1)
            check(start['epoch']==first-1 and one(rows,'released')['epoch']==first+3,'gateway lifecycle')
            count = 7 if run==1 and seat!='E' else 0
            arrival = one(rows,'arrival')
            check(arrival['segments']==count and arrival['target']==cell,'walk')
            starts = [i for i,e in enumerate(rows) if e['kind']=='request' and e['path']=='api/login']
            check(len(starts)==2,'two logins')
            for cycle,labels in enumerate(phases):
                epoch = first+cycle*2
                segment = rows[starts[cycle]:starts[1] if cycle==0 else None]
                actions = 'M'*count if cycle==0 else ''
                if owner:
                    actions += ROSTER_ACTIONS[run][cycle]
                window = audit_io(segment,actions)
                check([e['tag'] for e in matching(segment,'role')]==list(labels),'observation order')
                for label in labels:
                    row = one(segment,'role',tag=label)
                    permission(row,owner,run)
                    audit = one(segment,'audit',tag=label)
                    st = snapshot(f'{tag}/{seat}-{label}')
                    check(audit['epoch']==row['epoch']==st['epoch']==epoch and
                          audit['entry']==row['entry']==st['entry_generation'] and
                          audit['connections']==1 and not audit['pending'],'connected')
                    baseline = original if run==1 and not cycle else moved
                    guilds.add(compare(seat,baseline,st))
                    if label!='initial':
                        pos = st['latest'][0]
                        check(pos['position_valid'] and pos['target']==cell and
                              pos['cell']==([113,89] if count and not cycle else cell),'last segment')
                audit_counts(st,actions)
                audit_journal(records,st,seat,actions[-1:])
                end = one(segment,'audit',tag='off' if not cycle else 'done')
                check(end['epoch']==epoch+1 and end['phase']=='offline' and
                      not end['pending'] and not end['connections'],'independent logout')
                if window:
                    reply = one(segment,'listing')
                    check(reply['epoch']==epoch and not reply['details'] and reply['status']=='closed'
                          and reply['counts']==[0,0],'actual reply')
                    for role in SEATS:
                        other = [e for e in events if e['seat']==role]
                        a,b,c = [one(other,'role',tag=t) for t in ('roster','read','refresh')]
                        check(a['revision']==b['revision']==c['revision'] and
                              a['mono']<window[0]<window[1]<=reply['mono']<b['mono']<c['mono'],
                              'three-seat interval')
            if run==2:
                probes(rows,owner)
    check(len(guilds)==1 and all(guilds),'guild identity')


if __name__=='__main__':
    review()
    print('10ad: one empty read, three roster queries, no broadcast details, six relogins OK')

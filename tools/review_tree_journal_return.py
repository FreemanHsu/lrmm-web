"""Local read-only review of 9aw-01. No game requests or character data in output."""
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_tree_contacts import LOG_ROOT


def audit():
    with (ROOT/'multi-9aw-01/timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    cycle = ['api/login','api/characters/select','api/logout']
    check(all(r['seat']=='A' and r['kind'] not in ('requestfailed','denied','pageerror')
              for r in rows), 'unexpected client activity')
    check([r['path'] for r in rows if r['kind']=='request']==cycle*2, 'request order')
    check([(r['path'],r['status']) for r in rows if r['kind']=='response']==
          [(path,200) for path in cycle*2], 'responses')
    check(rows[-1]['kind']=='released' and rows[-1]['epoch']==1947, 'gateway release')
    checks = [('first',1944),('refresh',1944),('final',1946)]
    check([(r['tag'],r['epoch'],r['rows'],r['blocked']) for r in rows if r['kind']=='book']==
          [(tag,e,9,True) for tag,e in checks], 'three readings')
    base = snapshot('10al-01-returned/A-result')
    quests = base['world']['quests']
    check(base['epoch']==1940 and len(quests)==9 and quests['2']==2 and
          not set(map(str,range(3,13))).intersection(quests), 'baseline')
    for tag,epoch in checks:
        state = snapshot('9aw-01/A-'+tag)
        check(state['epoch']==epoch, 'independent login')
        compare('A',base,state)
    for tag,epoch in [('off',1945),('done',1947)]:
        state = snapshot('9aw-01/A-'+tag)
        check(state['epoch']==epoch and state['phase']=='offline' and not state['pending']
              and state['world']['player'] is None, 'logout')
    phases, sent = [], []
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            if b'"type":"phase"' not in line[:72] and b'"type":"protocol"' not in line[:72]:
                continue
            row = json.loads(line)
            epoch = row['epoch']
            if not 1943<=epoch<=1948:
                continue
            if row['type']=='phase':
                phases.append((epoch,row['phase'],row.get('reason')))
            elif row['role']=='zone' and row['direction']=='send':
                sent.append((epoch,row['opcode']))
    expected = [
        (1943,'login characters selecting entering reconnecting'),
        (1944,'login characters entering online'), (1945,'offline'),
        (1946,'login characters selecting entering online'), (1947,'offline'), (1948,'offline')]
    check(phases==[(e,p,'TimeoutError' if p=='reconnecting' else None)
                   for e,steps in expected for p in steps.split()], 'phase order')
    check(sent==[(1943,0x64),(1944,0x64),(1944,0x69),(1946,0x64),(1946,0x69)],
          'zone actions')


if __name__=='__main__':
    try:
        audit()
    except (OSError, ValueError, KeyError, IndexError, TypeError, Mismatch):
        sys.exit('9aw-01 missing or inconsistent local evidence')
    print('9aw-01 matched. One entry timeout, three readings, two logouts. No gameplay writes.')

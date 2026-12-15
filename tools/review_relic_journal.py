"""Private replay of 9bh-01. Check captions against independent pocket snapshots."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_tree_contacts import LOG_ROOT
from review_tree_survey import run

REVISION = '09fcedacf506fc68fd7ab5197327013d2b67c5b3'
READINGS = [('first',2022),('refresh',2022),('final',2024)]
CAPTURE = 'b17f153fde83a99649f6f4921e7d5ad1571ff7f69050a0e5e499598845475a26'


def verify(rows, states, base):
    check(all(r['seat']=='A' and r['kind']!='requestfailed' for r in rows), 'activity')
    books = [r for r in rows if r['kind']=='book']
    check([(r['tag'],r['epoch']) for r in books]==READINGS, 'readings')
    check([(r['tag'],r['epoch']) for r in rows if r['kind']=='audit']==
          [*READINGS[:2],('off',2023),READINGS[-1],('done',2025)], 'audit order')
    safety_rows = [r for r in rows if r['kind']=='safety']
    check(len(safety_rows)==1 and rows.index(safety_rows[0]) >
          max(i for i,r in enumerate(rows) if r['kind'] in ('request','audit')), 'safety order')
    safety = safety_rows[0]
    check(safety['same_journals'] is True and
          safety['posts']==['api/login','api/characters/select','api/logout']*2, 'journals')
    for book in books:
        state = states[book['tag']]
        check(state['epoch']==book['epoch'], 'epoch')
        compare('A',base,state)
        w = state['world']
        check(state['packet_counts'].get('zone:receive:67')==1 and
              not state['packet_counts'].get('zone:receive:66') and w['quests'].get('106')==2 and
              '107' not in w['quests'] and len(w['quests'])==book['rows']==9, 'log')
        pocket = w['inventory']['pocket']
        groups = []
        for item in [178,179,180]:
            copies = []
            for key,row in pocket.items():
                if row['item']!=item:
                    continue
                check(key==str(row['slot']) and 0<=row['slot']<80 and row['count']==1, 'slot')
                copies.append(row['slot'])
            groups.append(sorted(copies))
        check(groups==[[5,34],[10],[22,28]] and book['slots']==sum(groups,[]), 'copies')
        check(all(book[k] is True for k in ('blocked','no_followup','same_journals')), 'guard')
        text = book['caption']
        check(text==books[0]['caption'] and all(token in text for token in (
            '日志已完成','未开放交付','脚本中的 15 点奖励未启用',
            '背包保留 · 祝福项链 ×2、女神的腰带 ×1、精灵的戒指 ×2',
            '背包槽 · 项链 5、34，腰带 10，戒指 22、28','脚本将请求扣除 5 件')), 'caption')


def zone():
    phases, sent = [], []
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            if b'"type":"phase"' not in line[:72] and b'"type":"protocol"' not in line[:72]:
                continue
            row = json.loads(line)
            epoch = row['epoch']
            if not 2022<=epoch<=2026:
                continue
            if row['type']=='phase':
                phases.append((epoch,row['phase']))
            elif row['role']=='zone' and row['direction']=='send':
                sent.append((epoch,row['opcode']))
    online = 'login characters selecting entering online'.split()
    check(phases==[(e,p) for e in range(2022,2027)
                   for p in (online if e in (2022,2024) else ['offline'])], 'connections')
    check(sent==[(e,op) for e in (2022,2024) for op in (100,105)], 'zone writes')


def audit():
    rows, states = run('9bh-01',2021,[0,0],REVISION)
    for folder, files in [('web',['quest-journal.js','quest-action-ui.js']),
                          ('gateway',['quest_goddess.py','quest_state.py'])]:
        for name in files:
            data = subprocess.check_output(['git','show',f'{REVISION}:{folder}/{name}'],cwd=ROOT.parent)
            check(rows[0][folder][name]==sha256(data).hexdigest(), 'version')
    base = snapshot('7ak-01/A-final')
    check(base['epoch']==2019, 'baseline')
    verify(rows, states, base)
    for tag,_ in READINGS:
        check(sha256((ROOT/'multi-9bh-01'/f'{tag}.png').read_bytes()).hexdigest()==CAPTURE, 'capture')
    for tag,epoch in [('off',2023),('done',2025)]:
        s = snapshot('9bh-01/A-'+tag)
        check(s['epoch']==epoch and s['phase']=='offline' and s['world']['player'] is None, 'exit')
    zone()
    book = next(r for r in rows if r['kind']=='book')
    for key,value in [('epoch',2024),('slots',[5,10,22]),('rows',10),('blocked',False),
                      ('same_journals',False),('no_followup',False),('caption','')]:
        changed = deepcopy(rows)
        changed[rows.index(book)][key] = value
        try:
            verify(changed,states,base)
        except Mismatch:
            continue
        check(False,'accepted altered journal record')
    print('9bh-01: 3 readings, 5 relics, 2 logins, no delivery. Seven altered records rejected.')


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']), 'arguments')
        audit()
        if sys.argv[1:]:
            from review_tree_survey import review
            from review_trade_history import TAILS
            review(True,tails=dict(TAILS,A=2026,D=251,E=150))
    except Mismatch as exc:
        sys.exit(f'Relic evidence mismatch: {exc}')
    except (ValueError,TypeError,IndexError,KeyError,OSError,subprocess.SubprocessError):
        sys.exit('Missing or invalid local relic evidence')

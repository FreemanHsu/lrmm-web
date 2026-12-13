"""Verify published relations and historical cases, without access to the disk image."""
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / 'docs/evidence'


def table(name):
    with (HERE / (name+'.tsv')).open() as src:
        return list(csv.DictReader(src,delimiter='\t'))


def index(name):
    rows = table(name)
    result = {row['id']: row for row in rows}
    assert len(rows) == len(result)
    return result


def evidence(name):
    return json.loads((EVIDENCE / (name+'.json')).read_text())


def main():
    files, funcs, npcs, quests = map(index, ('scripts','functions','npcs','quests'))
    sites = set()
    counts = Counter()
    by_api = Counter()
    for r in table('calls'):
        f = r['function']
        assert f in funcs
        for pos in r['positions'].split(','):
            key = f, pos, r['api'], r['args']
            assert key not in sites
            sites.add(key)
            counts[f] += 1
            by_api[r['api']] += 1
    assert len(files) == 125 and len(sites) == 46357
    assert by_api == {r['api']:int(r['source_calls'])+int(r['lua51_calls']) for r in table('interfaces')}
    for key,r in funcs.items():
        assert key.split('.')[0] in files and int(r['calls']) == counts[key]
        if r['npc']:
            assert key in npcs[r['npc']]['functions'].split(',')
    for n,r in npcs.items():
        for f in r['functions'].split(','):
            assert funcs[f]['npc'] == n
    logs = {(f+'@'+pos,api,args.split(',')[-1]) for f,pos,api,args in sites
            if api in ('StartQuest','EndQuest') and args.split(',')[-1].isdigit()}
    assert logs == {(ref,api,q) for q,r in quests.items() for col,api in
                    [('start','StartQuest'),('end','EndQuest')] for ref in r[col].split(',') if ref}
    dynamic = index('dynamic')
    assert {(key,row['api']) for key,row in dynamic.items()} == {
        (f+'@'+pos,api) for f,pos,api,args in sites if api in ('StartQuest','EndQuest')
        and not args.split(',')[-1].isdigit()}
    assert all(q in quests for row in dynamic.values() for q in row['candidates'].split(','))
    for q,n,a,b in [(1,210,59,70),(2,251,28,43),(104,263,30,41),(105,220,69,80),
                    (106,217,111,122),(138,250,222,254),(139,250,274,317)]:
        key = npcs[str(n)]['functions']
        assert (key+'@'+str(a),'StartQuest',str(q)) in logs
        assert (key+'@'+str(b),'EndQuest',str(q)) in logs
        if q not in (138,139):
            assert 'AddMoney' in funcs[key]['comment_only']
            assert not any(f==key and api=='AddMoney' for f,_,api,_ in sites)
        if q in (1,104,105,106):
            assert not any(f==key and api=='AddItemCount' for f,_,api,_ in sites)
    for item,pos in [(354,29),(355,30),(356,31),(357,42)]:
        assert ('D114.1',str(pos),'AddItemCount',f'cnum,{item},-1') in sites
    for pos,api,args in [(241,'AddItemCount','4417,1'),(250,'AddHeroExp','600'),
                         (299,'AddItemCount','4418,-10'),(304,'AddHench','101,1'),(313,'AddHeroExp','8000')]:
        assert ('D012.0.1',str(pos),api,'%cnum,'+args) in sites
    assert funcs['D109.1']['gp_text']=='L72=3000'
    accepted = evidence('t609-root-verification')
    assert accepted['raw_consumed_slots']==[13,14,15]
    assert accepted['raw_quest_updates'][0][1]==dict(quest=2,state=1)
    first = evidence('t592-root-verification')
    assert first['full_other_assets_unchanged'] and first['completed_menu_no_repeat']
    assert first['raw_quest_snapshots'][-1][1]['1']==2 and first['quest1_completion_confirmed']
    sql = evidence('t596-root-verification')
    assert sql['quest_log'][0][:2]==[1,2] and sql['hidden_switches']==[[7,1,0],[8,1,0],[1000,1,0]]
    accept = evidence('t610-root-verification')
    assert accept['quest_log'][1][:2]==[2,1] and accept['inventory_gold_sql_match']
    submit = evidence('t615-root-verification-02')
    assert submit['status']=='verified_submission_despite_diagnostic_metadata_failure'
    assert evidence('t630-root-verification-01')['submission_report_sha256']==submit['report_sha256']
    save = evidence('t626-root-verification-01')
    assert save['task2_state']==2 and save['task2_end_count']==save['switch9_count']==1
    assert not save['switch10_present'] and save['full_public_bag_matches']
    base = 't1800-world-loop/'
    guild = next(r for r in evidence(base+'guild-and-supplies')['rows'] if r['action']=='submit')
    assert guild['after']['certificate']==4417 and int(guild['after']['xp'])-int(guild['before']['xp'])==600
    necklace = next(r for r in evidence(base+'second-outing')['observations'] if r.get('action')=='submit')
    assert necklace['confirmed']==dict(quest=104,state=2) and necklace['inventoryAndPlayerUnchanged']
    final = evidence(base+'final-checks')['records']
    submits = {r['quest']:r for r in evidence(base+'world-actions')['records'] + final if r.get('action')=='submit'}
    for q in (105,106,139):
        r = submits[q]
        assert (r['questBefore'],r['questAfter'],r['status'])==(1,2,'confirmed')
        assert r['gold'][0]==r['gold'][1]
        if q != 139:
            assert not r['pocketChanges'] and r['experience'][0]==r['experience'][1]
    assert r['observed']['pet']['resource']==101 and r['observed']['consumed'][0]['count']==10
    assert int(r['experience'][1])-int(r['experience'][0])==8000
    saved = next(r for r in final if r.get('window')==['preexit04','entryverify04'])
    assert all(saved['state']['quests'][str(q)]==2 for q in (1,2,104,105,106,138,139))
    assert {'player','quests','inventory','pets'} <= saved['exactMatchSha256'].keys()
    print(f'OK files={len(files)} functions={len(funcs)} sites={len(sites)} literal_log_sites={len(logs)} cases=7')


if __name__ == '__main__':
    main()

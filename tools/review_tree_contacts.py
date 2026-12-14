"""Read only the 7–10 audit corpus through 9u-02. Print aggregate NPC counts only."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

from review_client_saves import ROOT, Mismatch, check, snapshot

# Explicit runs keep the review independent of subsequent account activity.
RUNS = """
10b-01 10b-02 10c-01 10d-01 10d-02 10d-03 10e-01 10f-01 10f-02 10g-01
10g-02 10h-01 10i-01 10j-01 10k-01 10k-02 10l-01 10m-01 10n-01 10o-01
10p-01 10q-01 10r-01 10s-01 7a-01 7b-02 7c-03 7c-late-01 7d-04 7d-05
7e-01 7f-01 7full-01 7g-01 7h-01 7j-01 7k-01 7l-01 8a-01 8a-02
8a-03 8b-01 8c-04 8d-01 8d-02 8g-01 8g-02 8h-01 8h-02 8t-01
8v-01 8z-01 9a-01 9b-01 9b-02 9c-01 9c-02 9d-01 9e-01 9f-01
9f-02 9g-01 9g-02 9g-03 9h-01 9i-01 9j-01 9k-01 9l-01 9m-01
9m-02 9n-01 9o-01 9p-01 9p-02 9q-01 9r-01 9s-01 9t-01 9u-01
9u-02 9z-01 joint-audit-01 joint-audit-02 joint-audit-03
""".split()
SEATS = 'ABCDE'
LOG_ROOT = Path('/Users/jun/Repos/lrmm-web/var')
CONTROLS = {9:(106,104), 10:(97,98), 32:(103,104), 33:(97,95),
            57:(97,104), 80:(97,101), 90:(100,104)}
CONTACTS = (262, 146, 266, 270, 259, 319, 202, 224, 286, 314)


def near(cell, radius):
    # 057 (100,100) is a dialogue hint, not confirmed placement.
    return (type(cell) is list and len(cell) == 2 and
            all(type(i) is int and abs(i-100) <= radius for i in cell))


def controls():
    with (ROOT.parent/'research/s0/c/npc.csv').open(encoding='utf8') as stream:
        rows = list(csv.DictReader(stream))
    found = {}
    for r in rows:
        if r['birth_zone_idx'] == '57':
            cell = [int(r['birth_zone_x']),int(r['birth_zone_y'])]
            if near(cell,6):
                found[int(r['idx'])] = tuple(cell)
    check(found == CONTROLS, '057 control set')
    check(not any(r['idx']=='146' for r in rows), 'alternate template placement changed')
    source, = [r for r in rows if r['idx']=='262']
    check([source[k] for k in ('type','birth_zone_idx','birth_zone_x','birth_zone_y')] ==
          ['52','0','0','0'], '262 placement changed')
    with (ROOT.parent/'docs/original-client/resources/world-npcs.tsv').open(encoding='utf8') as stream:
        aliases = {r['header_id'] for r in csv.DictReader(stream,delimiter='\t')
                   if r['name']=='阿内斯' and r['sprite']=='31'}
    check(aliases == {'146','262'}, 'alternate template catalog')


def npc_row(entity):
    if entity.get('kind') != 5:
        return None
    check(type(entity['kind']) is int and type(entity.get('id')) is int and entity.get('key') == f"5:{entity['id']}" and
          type(entity.get('entry_generation')) is int and entity['entry_generation'] > 0 and
          type(entity.get('resource')) is int, 'visible NPC identity')
    cell = entity.get('cell')
    check(type(cell) is list and len(cell)==2 and all(type(x) is int and 0<=x<256 for x in cell),
          'visible NPC cell')
    return entity['resource'],tuple(cell)


def sample(state, seat):
    world = state['world']
    if world['map'] != '057' or state['pending'] is not None:
        return None
    motion = next((r for r in state['latest'] if r.get('slot')==0),None)
    if (not motion or motion.get('position_valid') is not True or motion.get('position_requires_resync')
            or not all(near(motion.get(k),16) for k in ('cell','target'))):
        return None
    if seat=='A':
        check(world['quests'].get('2')==2, 'task 2 comparison group')
    occupants = {npc_row(e) for e in world['entities'].values()}
    complete = all((rid,cell) in occupants for rid,cell in CONTROLS.items())
    return complete, motion['target']==motion['cell'], max(abs(i-100) for i in motion['cell'])


def collect(run, rows, regions, summary, observed, load=snapshot, *, contacts=CONTACTS, sightings=None):
    active, tags = set(), set()
    for row in rows:
        seat, kind = row['seat'], row['kind']
        check(seat in tuple(SEATS), 'unknown seat')
        if kind=='start':
            check(seat not in active, 'overlapping run')
            active.add(seat)
        if kind=='released':
            check(seat in active, 'release without start')
            active.remove(seat)
        if kind!='audit' and not row.get('ready_edge'):
            continue
        check(seat in active, 'inactive seat')
        if kind=='audit':
            tag = row['tag']
            check(re.fullmatch('[a-z0-9-]+',tag) and (seat,tag) not in tags, 'audit tag')
            tags.add((seat,tag))
            state = load(f'{run}/{seat}-{tag}')
            world = state['world']
            check((row['phase'],row['epoch'],row['entry'],row['map'])==
                  (state['phase'],state['epoch'],state['entry_generation'],world['map']), 'audit binding')
            summary['audit'] += 1
            if row['phase']!='online':
                continue
        key, zone = (seat,row['epoch']),row['map']
        check(re.fullmatch('[0-9]{3}',zone) and regions.setdefault(key,zone)==zone, 'epoch map')
        if kind!='audit':
            continue
        summary['online'] += 1
        summary['town'] += zone=='057'
        for entity in world['entities'].values():
            if entity['kind']==4 and entity.get('resource')==262:
                summary['monster262'] += 1
            npc = npc_row(entity)
            if npc:
                rid,cell = npc
                summary['npc_rows'] += 1
                if rid in contacts:
                    observed[zone,rid,cell] += 1
                    if sightings is not None:
                        sightings.add((key,zone,rid,cell))
        local = sample(state,seat)
        if local:
            complete, stationary, distance = local
            summary[seat,'near'] += 1
            summary[seat,'controls'] += complete
            if complete and stationary:
                summary[seat,'same'] += 1
                summary[seat,'closest'] = min(summary.get((seat,'closest'),256),distance)
                summary[seat,'epoch',row['epoch'],row['entry']] = 1
    check(not active, 'unfinished run')


def events(regions, *, contacts=CONTACTS, sightings=None):
    # Filter entity records before decoding. Do not load packet bodies, contacts or chat.
    dirs = [LOG_ROOT,LOG_ROOT/'expansion/account/runtime',
            *(LOG_ROOT/'client-7-10'/name/'runtime' for name in ('observer','founder','outside'))]
    counts, observed, entries = Counter(), Counter(), set()
    for seat, folder in zip(SEATS,dirs):
        with (folder/'standalone-events.ndjson').open('rb') as stream:
            for line in stream:
                if not re.match(rb'^\{"id":[0-9]+,"type":"entity",',line):
                    continue
                row = json.loads(line)
                key = seat,row.get('epoch')
                if row.get('type')!='entity' or key not in regions:
                    continue
                npc = npc_row(row['entity'])
                if npc:
                    zone = regions[key]
                    entries.add(key)
                    counts[zone] += 1
                    rid,cell = npc
                    if rid in contacts:
                        observed[zone,rid,cell] += 1
                        if sightings is not None:
                            sightings.add((key,zone,rid,cell))
    return counts, observed, entries


def review():
    controls()
    regions,summary,observed = {},Counter(),Counter()
    check(len(set(RUNS))==len(RUNS)==85, 'run manifest')
    for run in RUNS:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            collect(run,map(json.loads,stream),regions,summary,observed)
    counts,appearances,entries = events(regions)
    check((summary['audit'],summary['online'],len(regions))==(2263,1958,721),'audit coverage')
    check((sum(counts.values()),len(entries),counts['057'])==(6587,559,6114),'event coverage')
    check(all(k in entries for k,v in regions.items() if v=='057'), 'town coverage')
    by_seat = {}
    for seat in SEATS:
        group = {k:summary[seat,k] for k in ('near','controls','same','closest')}
        group['entries'] = sum(isinstance(k,tuple) and k[:2]==(seat,'epoch') for k in summary)
        by_seat[seat] = group
    return dict(audits={k:n for k,n in summary.items() if type(k) is str}, seats=by_seat,
                entries=len(regions),maps=len(set(regions.values())),town_entries=list(regions.values()).count('057'),
                events=sum(counts.values()),event_entries=len(entries),event_maps=len(counts),town_events=counts['057'],
                contacts=[dict(map=z,resource=r,cell=c,rows=observed[z,r,c],events=appearances[z,r,c])
                          for z,r,c in sorted(observed.keys() | appearances.keys())],
                checked_resources=CONTACTS)


if __name__ == '__main__':
    try:
        print(json.dumps(review(),ensure_ascii=False,indent=2))
    except (Mismatch,ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Tree contact review incomplete: '+(str(exc) if isinstance(exc,Mismatch) else type(exc).__name__))

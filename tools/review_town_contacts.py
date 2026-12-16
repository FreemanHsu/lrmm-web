"""Check 057 NPC sightings in 138 completed runs through 7ag-02. No game calls."""
from collections import Counter
import csv
import json
import sys

from review_tree_contacts import collect, controls, events, ROOT, Mismatch, check
from review_tree_hints import RUNS, EXTRA

RECENT = """
10ad-01 10ad-02 10al-01-deposit 10al-01-returned 10al-01-stored
10al-01-visit 10al-01-withdraw 7ac-01 7af-01 7ag-01 7ag-02 7s-01 7t-01
8ab-01 8ab-02 8ae-01 8af-01 8ah-01 8ah-02 8ai-01 8an-01 8ar-01 8ar-02
9am-01 9an-01 9aq-01 9aq-02 9at-01 9at-02 9aw-01
""".split()


def review():
    controls()
    with (ROOT.parent/'research/s0/c/npc.csv').open(encoding='utf8') as stream:
        town = {int(r['idx']):(int(r['birth_zone_x']),int(r['birth_zone_y']))
                for r in csv.DictReader(stream) if r['birth_zone_idx']=='57'}
    check(len(town)==62 and town[215]==(92,196), 'map table')
    runs = RUNS + EXTRA + RECENT
    check(len(set(runs))==len(runs)==138, 'manifest')
    old, recent, summary = {}, {}, Counter()
    contacts, snapshots, changes = range(65536), set(), set()
    for run in runs:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            collect(run, map(json.loads,stream), recent if run in RECENT else old,
                    summary, Counter(), contacts=contacts, sightings=snapshots)
    check(not old.keys() & recent.keys() and len(old)==842 and len(recent)==100, 'visits')
    regions = {k:z for k,z in (old|recent).items() if z=='057'}
    check(len(regions)==587 and recent.items()<=regions.items(), '057 entries')
    _,_,visits = events(regions,contacts=contacts,sightings=changes)
    check(regions.keys()==visits, 'town event coverage')
    samples = {s for s in snapshots if s[1]=='057'}
    for key,zone,rid,cell in samples|changes:
        check(regions.get(key)==zone and town.get(rid)==cell, 'new placement requires review')
    check(samples<=changes and (len(samples),len(changes))==(7378,8312), 'paired NPC observations')
    check(len({s[0] for s in samples})==585, 'paired visits')
    missing = town.keys()-{s[2] for s in changes}
    check(missing=={215,916,933,937,943,949}, 'sighting set changed')
    print('057: 587 visits, 585 paired. 7378 matching sightings, 934 event only.')
    print('No observation through 7ag-02:', sorted(missing))


if __name__=='__main__':
    try:
        review()
    except (Mismatch,ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Town evidence unavailable: '+(str(exc) if isinstance(exc,Mismatch) else type(exc).__name__))

"""10t. Count visible merchants, never infer an interaction from an entity update."""
from collections import Counter
import csv
import json
import sys

from review_tree_contacts import ROOT, RUNS, Mismatch, check, collect, events


def placements():
    with (ROOT.parent/'research/s0/d/npcs.tsv').open(encoding='utf8') as stream:
        merchants = [r for r in csv.DictReader(stream,delimiter='\t') if r['functions'].startswith('D020.')]
    result = {}
    for row in merchants:
        rid = int(row['id'])
        check(row['status']=='verified' and row['functions']==f'D020.0.{rid-289}'
              and row['header']==row['id'] and rid not in result, 'D020 identity')
        result[rid] = (row['zone'].zfill(3),int(row['x']),int(row['y']))
    check(set(result)==set(range(290,295)), 'D020 roster')
    return result


def report(merchants, regions, audits, updates, sightings):
    expected = {(z,r,(x,y)) for r,(z,x,y) in merchants.items()}
    check((audits.keys() | updates.keys()) <= expected, 'unexpected merchant position')
    seen = Counter()
    for key,z,r,c in sightings:
        check(regions.get(key)==z and (z,r,c) in expected, 'unbound sighting')
        seen[z,r,c] += 1
    check(seen.keys()==(audits.keys() | updates.keys()), 'sighting coverage')
    visits = Counter(regions.values())
    return [dict(map=z,resource=r,cell=c,visits=visits[z],visible_visits=seen[z,r,c],
                 snapshot_rows=audits[z,r,c],entity_rows=updates[z,r,c])
            for z,r,c in sorted(expected)]


def review():
    merchants = placements()
    runs = [*RUNS,'9v-01','8w-01','8w-02']
    check(len(runs)==len(set(runs))==88, 'run manifest')
    regions, summary, audits, sightings = {}, Counter(), Counter(), set()
    for run in runs:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            collect(run,map(json.loads,stream),regions,summary,audits,contacts=merchants,sightings=sightings)
    counts, updates, entries = events(regions,contacts=merchants,sightings=sightings)
    check((summary['audit'],summary['online'],len(regions))==(2328,2015,738), 'audit coverage')
    check((sum(counts.values()),len(entries))==(6718,574), 'event coverage')
    return report(merchants,regions,audits,updates,sightings)


if __name__=='__main__':
    try:
        print(json.dumps(review(),indent=2))
    except (Mismatch,ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Trial review incomplete: '+(str(exc) if isinstance(exc,Mismatch) else type(exc).__name__))

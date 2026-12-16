"""Count expedition and seasonal NPC visibility from the local, bounded 7–10 evidence."""
from collections import Counter
import csv
import json
import sys

from review_tree_contacts import ROOT, RUNS, Mismatch, check, collect, events

SAMPLES = RUNS + ('9v-01 8w-01 8w-02 10u-01 9x-01 9aa-01 10w-01 10w-02 '
                  '8x-01 9ab-01 9ac-01 9ac-02').split()
# Include both identifiers in the 1147 / 1800 disagreement. A visible
# resource cannot resolve the header conflict or prove which menu is attached.
CONTACTS = {146,262,1147,1800,1197,1583,555,556,531,*range(351,355),
            *range(543,555),*range(1621,1624),*range(323,331)}


def placements():
    with (ROOT.parent/'research/s0/d/npcs.tsv').open(encoding='utf8') as stream:
        rows = {int(row['id']):row for row in csv.DictReader(stream, delimiter='\t')
                if int(row['id']) in CONTACTS and row['zone'] and int(row['zone'])}
    check(set(rows)=={*range(323,331),1147}, 'original placements')
    for rid,row in rows.items():
        expected = ('D004.0.1',1800,'partial') if rid==1147 else (f'D092.0.{rid-322}',rid,'verified')
        check((row['functions'],int(row['header']),row['status'])==expected, 'header or function')
    return {(row['zone'].zfill(3),rid,(int(row['x']),int(row['y']))) for rid,row in rows.items()}


def review():
    check(len(SAMPLES)==len(set(SAMPLES))==97, 'sample set')
    regions,summary,audits,sightings = {},Counter(),Counter(),set()
    for run in SAMPLES:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            collect(run,map(json.loads,stream),regions,summary,audits,contacts=CONTACTS,sightings=sightings)
    counts,updates,entries = events(regions,contacts=CONTACTS,sightings=sightings)
    check((summary['audit'],summary['online'],len(regions))==(2458,2116,802), 'audit sample')
    check((sum(counts.values()),len(entries))==(7151,621), 'event sample')
    expected = placements()
    seen = Counter()
    for key,zone,rid,cell in sightings:
        check(regions.get(key)==zone and (zone,rid,cell) in expected, 'unexpected location or identity')
        seen[zone,rid,cell] += 1
    check(seen.keys()==(audits.keys()|updates.keys()), 'sightings')
    visits = Counter(regions.values())
    return [dict(map=z,resource=r,entries=visits[z],visible=seen[z,r,c],
                 snapshots=audits[z,r,c],events=updates[z,r,c]) for z,r,c in sorted(expected)]


if __name__=='__main__':
    try:
        print(json.dumps(review()))
    except (KeyError, IndexError, TypeError, OSError, ValueError, Mismatch) as error:
        sys.exit(str(error) if isinstance(error, Mismatch) else 'Invalid or missing local evidence')

"""Read-only extension of the frozen tree contact review through 7r-04."""
from collections import Counter
import json
import sys

from review_tree_contacts import ROOT, RUNS, SEATS, Mismatch, check, collect, controls, events

EXTRA = """
10aa-01 10ab-01 10ab-02 10u-01 10w-01 10w-02 10x-01 10x-02
7p-01 7r-01 7r-02 7r-03 7r-04 8w-01 8w-02 8x-01 9aa-01 9ab-01
9ac-01 9ac-02 9aj-01 9v-01 9x-01
""".split()
GUIDES = {(('B', 700), '015', 224, (168, 123)), (('B', 701), '021', 314, (191, 194)),
          (('B', 703), '031', 266, (96, 191))}


def verify_matches(previous, current, snapshots, updates):
    check(not previous.keys() & current.keys(), 'duplicate visit across samples')
    for key, zone, resource, cell in snapshots | updates:
        check(current.get(key) == zone, 'unbound observation')
        check(resource not in (146, 262), 'possible contact requires individual review')
    check(GUIDES <= snapshots & updates, 'missing paired observation')
    return len(snapshots & updates)


def read(runs):
    regions, summary, counts, seen = {}, Counter(), Counter(), set()
    for run in runs:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            collect(run, map(json.loads, stream), regions, summary, counts, sightings=seen)
    return regions, summary, counts, seen


def review():
    controls()
    check(len(set(RUNS + EXTRA)) == len(RUNS) + len(EXTRA) == 108, 'sample list')
    previous, _, _, _ = read(RUNS)
    current, summary, counts, seen = read(EXTRA)
    updates = set()
    totals, by_npc, visits = events(current, sightings=updates)
    matched = verify_matches(previous, current, seen, updates)
    check((len(previous), len(current), summary['audit'], summary['online']) ==
          (721, 121, 326, 249), 'audit coverage')
    check((sum(totals.values()), len(visits), totals['057']) == (1129, 102, 1039), 'event coverage')
    check(all(k in visits for k, zone in current.items() if zone == '057'), 'missing town visit')
    check(set(counts) == {v[1:] for v in seen} and set(by_npc) == {v[1:] for v in updates},
          'identity coverage')
    return dict(added_runs=len(EXTRA), added_entries=len(current),
                added_maps=sorted(set(current.values()) - set(previous.values())),
                observations={k: n for k, n in summary.items() if type(k) is str},
                town_entries=list(current.values()).count('057'),
                controls={k: sum(summary[s, k] for s in SEATS) for k in ('near', 'controls', 'same')},
                entries_with_controls=sum(isinstance(k, tuple) and k[1] == 'epoch' for k in summary),
                entity_visits=len(visits), entity_rows=sum(totals.values()), town_events=totals['057'],
                paired_contacts=matched, event_only_contacts=len(updates - seen),
                snapshot_only_contacts=len(seen - updates))


if __name__ == '__main__':
    try:
        print(json.dumps(review()))
    except Mismatch as error:
        sys.exit(str(error))
    except (KeyError, IndexError, OSError, TypeError, ValueError):
        sys.exit('Tree contact evidence incomplete')

"""Check primary landings against archived player entries. No connection or write."""
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, snapshot


TRIPS = (
    ('middle', 'passed', '082', '083', 417),
    ('passed', 'nearby', '083', '082', 418),
    ('nearby', 'nearresult', '082', '083', 419),
    ('nearresult', 'backtwo', '083', '082', 420),
    ('cactus', 'twins', '038', '036', 427),
    ('twinread', 'backdesert', '036', '038', 428),
)
CHECK = """
const routes=require('./web/daily-route.js');
const [samples,moved]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
for(const [from,to,cell] of samples){
  const main=routes.edge(from,to),other=routes.edge(from,to,true);
  if(!other?.alternate||!routes.landingMatches(main,to,cell)||
     routes.landingMatches(other,to,cell)||routes.landingMatches(main,from,cell))process.exit(1);
}
if(routes.landingMatches(routes.edge('038','036'),'036',moved))process.exit(1);
"""


def audit():
    rows = {name: snapshot('9l-01/B-' + name) for trip in TRIPS for name in trip[:2]}
    owner = rows['middle']['world']['player']
    samples = []
    for start, end, origin, dest, epoch in TRIPS:
        a, b = rows[start], rows[end]
        for state, zone in ((a, origin), (b, dest)):
            check(state['phase'] == 'online' and state['pending'] is None, 'phase')
            check(state['world']['map'] == zone, 'map')
            player = state['world']['player']
            check(all(player[k] == owner[k] for k in ('name', 'type')), 'role')
        check(a['epoch'] == epoch and b['epoch'] == epoch + 1, 'epoch')
        check(b['entry_generation'] == a['entry_generation'] + 1, 'entry')
        samples.append((origin, dest, b['world']['player']['cell']))

    first, later = rows['twins'], rows['twinread']
    check(all(first[k] == later[k] for k in ('epoch', 'entry_generation')), 'same entry')
    cell = first['world']['player']['cell']
    check(cell == later['world']['player']['cell'], 'changed entry cell')
    moved = next(p for p in later['latest'] if p['slot'] == 0)
    check(moved['position_valid'] and moved['target'] != cell, 'motion control')
    result = subprocess.run(['node', '-e', CHECK], cwd=ROOT.parent, text=True,
                            input=json.dumps([samples, moved['target']]), capture_output=True)
    check(result.returncode == 0, 'landing comparison')
    print('9L primary matched 6/6, alternate rejected 6/6, wrong map rejected 6/6, later target rejected')


if __name__ == '__main__':
    try:
        audit()
    except (Mismatch, OSError, KeyError, TypeError, ValueError, StopIteration):
        sys.exit('9L entry evidence unavailable or inconsistent')

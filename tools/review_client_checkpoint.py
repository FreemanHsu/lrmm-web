"""Read-only comparison of five seats at the December 15 checkpoint.

Optional --runtime checks the five existing event tails and selected historical
journals. It cannot establish server persistence, grant a lease or authorize play.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from review_client_saves import Mismatch, check, persistent, snapshot


# seat, folder, before, last online, exit, last epoch, template, rank, map, position
CASES = (
    ('A', '8ar-02', 'npc742', 'final', 'done', 1961, 0, 12, '057', [112, 115]),
    ('B', '8x-01', 'coast2', 'hold', 'off', 770, 3, 10, '006', [62, 215]),
    ('C', '8x-01', 'coast2', 'hold', 'off', 330, 1, 10, '006', [58, 217]),
    ('Cf', '10w-02', 'finnreload', 'finnagain', 'out2', 322, 2, 0, '057', [96, 108]),
    ('D', '7ac-01', 'return', 'final', 'done', 219, 1, 4, '057', [117, 99]),
    ('E', '7t-01', 'past', 'final', 'off', 138, 1, 4, '057', [117, 99]),
)
TAILS = dict(A=1963, B=772, C=332, D=221, E=140)
PRIOR_EXIT = {'A': 'off', 'D': 'off', 'E': 'before', 'Cf': 'out1'}
# Public totals in the joint review. Raw character and instance keys stay local.
TOTALS = {
    'A': (33, 107905178, 38, 10, 23),
    'B': (43, 286955031, 42, 10, 18),
    'C': (33, 32993852, 13, 3, 7),
    'Cf': (30, 5481626, 15, 2, 8),
    'D': (21, 0, 13, 0, 6),
    'E': (1, 0, 13, 0, 6),
}


def check_seat(case, read=snapshot):
    role, folder, before, final, exit_tag, epoch, template, rank, zone, cell = case

    def load(tag):
        return read(f'{folder}/{role[0]}-{tag}')

    a, b, out = map(load, (before, final, exit_tag))
    relog = role in PRIOR_EXIT
    check(a['epoch'] == epoch - (2 if relog else 0) and b['epoch'] == epoch, 'login boundary')

    def offline(state, expected):
        check(state['epoch'] == expected and state['phase'] == 'offline' and
              state['pending'] is None and state['world']['player'] is None, 'exit')

    offline(out, epoch + 1)
    if relog:
        offline(load(PRIOR_EXIT[role]), epoch - 1)
    else:
        start = load('start')
        origin = persistent(start)
        check(start['epoch'] == epoch - 3 and origin['map'] == '057', 'field departure')
        origin['map'], origin['player']['cell'] = zone, cell
        check(json.dumps(origin, sort_keys=True) == json.dumps(persistent(b), sort_keys=True),
              'field assets')
    baseline = persistent(a)
    current = persistent(b)
    check(current['map'] == zone and current['player']['cell'] == cell, 'map and position')
    # The origin snapshot can retain the pre-walk entry cell. Only the last
    # confirmed owner target may be compared with the next login's entry.
    for state in (a, b):
        motion, = [r for r in state['latest'] if r['slot'] == 0]
        check(motion['position_valid'] is True and not motion.get('position_requires_resync')
              and motion['target'] == cell, 'motion')
    if not relog:
        check(a['entry_generation'] == b['entry_generation'] and
              baseline['player']['cell'] == cell, 'different field entry')
    baseline['player']['cell'] = cell
    check(json.dumps(baseline, sort_keys=True) == json.dumps(current, sort_keys=True), 'assets')
    player = current['player']
    check(player['type'] == template and player['guild']['rank'] == rank and
          player['hp'] == player['max_hp'] > 0, 'role')
    inventory = current['inventory']
    check((player['level'], player['gold'], len(inventory['pocket']), len(inventory['equipment']),
           len(current['pets'])) == TOTALS[role], 'totals')
    world, social = b['world'], b['social']
    check(not world['pickup_pending'] and world['combat']['target'] is None and
          not any(v for obj in (b, world) for k, v in obj.items() if k.endswith('_operation')),
          'open operation')
    receipts = {'A': {'fare_operation': 'confirmed'}, 'B': {'pet_synthesis_operation': 'confirmed'}}
    check(b['operations'] == receipts.get(role, {}), 'receipt')
    check(social['epoch'] == epoch and social['trade'] == 'idle' and social['party_op'] is None and
          not any(social[k] for k in ('blocked', 'party_size', 'party_invite', 'offers', 'charter')), 'social')
    check(social['friends_known'] is (role == 'A') and
          social['friends'] == (1 if role == 'A' else None), 'friend visibility')
    return player


def check_runtime(root, tails=TAILS, *, member_delivery=False):
    dirs = dict(A=root, B=root/'expansion/account/runtime',
                **{k: root/'client-7-10'/folder/'runtime'
                   for k, folder in [('C', 'observer'), ('D', 'founder'), ('E', 'outside')]})
    for seat, path in dirs.items():
        raw = subprocess.check_output(['tail', '-n', '1', path/'standalone-events.ndjson'],
                                      stderr=subprocess.DEVNULL)
        row = json.loads(raw)
        check(row['type'] == 'phase' and row['phase'] == 'offline' and
              row['epoch'] == tails[seat] and not row.get('pending'), 'runtime changed')

    def journal(seat, key):
        return json.loads((dirs[seat]/f'{key}-journal.json').read_bytes())

    for seat in dirs:
        creation = journal(seat, 'character-creation')
        check(creation['phase'] == 'completed' and creation['status'] == 'created_unverified'
              and creation['listed'] is True, 'creation history')
    reward, = journal('A', 'starter-reward')['operations']
    check(reward['delivery']['state'] == 'may_have_sent' and
          reward['persistence']['state'] == 'unverified' and
          all(reward['postcondition'][k]['state'] == 'visible_targets_match'
              for k in ('destination_entry', 'reentry')), 'starter history')
    history = [('A', 12, 0), ('B', 3, 1), ('C', 4, 0)] if member_delivery else [('A', 9, 0), ('B', 3, 1)]
    for seat, count, busy in history:
        store = journal(seat, 'guild-store')
        statuses = [r['status'] for r in store]
        check(len(store) == count and statuses[-1] == 'released_request' and
              statuses.count('busy') == busy and statuses.count('released_request') == count - busy,
              'guild store history')
    for seat in ('A', 'B'):
        check(journal(seat, 'player-trade')['status'] == 'confirmed', 'trade history')
    check([(r['epoch'], r['reply']) for r in journal('A', 'guild-invite')] ==
          [(1717, 0), (1722, None)], 'old invitations')
    print('Five offline tails match. Prior releases and unanswered invitation retained.')
    print('Creation listed, starter targets matched. No independent persistence receipt inferred.')


def audit(read=snapshot, *, cases=CASES):
    players = {case[0]: check_seat(case, read) for case in cases}
    check(len({p['name'] for p in players.values()}) == 6, 'duplicate role')
    # Ex-members can retain a stale guild id. Their rank must not grant access.
    check(players['A']['guild']['id'] and len({players[s]['guild']['id'] for s in 'ABC'}) == 1,
          'active guild')
    print('A/Cf/D/E independent relog. B/C same-entry hold only. Six offline exits.')


def negative_controls(*, cases=CASES):
    from copy import deepcopy
    failures = 0
    for case in cases:
        role, folder, _, final, exit_tag, *_ = case
        prefix = f'{folder}/{role[0]}-'

        def expect_mismatch(tag, path, value):
            nonlocal failures

            def modified(key):
                record = deepcopy(snapshot(key))
                if key == prefix + tag:
                    obj = record
                    for item in path[:-1]:
                        obj = obj[item]
                    obj[path[-1]] = value
                return record
            try:
                check_seat(case, modified)
            except Mismatch:
                failures += 1
                return
            raise Mismatch('missed negative control')
        for path, value in [
                (('world', 'player', 'gold'), -1),
                (('world', 'player', 'guild', 'rank'), 99),
                (('world', 'inventory', 'pocket'), {}),
                (('world', 'pets'), {}),
                (('world', 'pets_snapshot_complete'), False),
                (('world', 'map'), 'invalid'),
                (('social', 'epoch'), -1),
                (('social', 'trade'), 'active'),
                (('pending',), True),
                (('operations',), {'trade': 'unknown'}),
                (('latest', 0, 'position_requires_resync'), True)]:
            expect_mismatch(final, path, value)
        expect_mismatch(exit_tag, ('phase',), 'online')
        if role not in PRIOR_EXIT:
            expect_mismatch('start', ('world', 'player', 'experience'), -1)
        else:
            prior = PRIOR_EXIT[role]
            expect_mismatch(prior, ('pending',), True)
    print(f'{failures} in-memory discrepancies detected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path)
    args = parser.parse_args()
    try:
        audit()
        negative_controls()
        if args.runtime:
            check_runtime(args.runtime)
    except Mismatch as exc:
        sys.exit(f'Checkpoint mismatch: {exc}')
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError, IndexError, RuntimeError):
        sys.exit('Missing or malformed checkpoint evidence')

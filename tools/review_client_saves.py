"""Read-only replay of the 2026-12-14 joint exit audit. Never print snapshot values."""
from itertools import groupby
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1] / 'var'
# Baselines are the last comparable independent logins, before this audit.
ROLES = {
    'A': ('10p-01/A-relog', 12),
    'B': ('9s-01/B-relog', 10),
    'C': ('7g-01/C-relog', 10),
    'Cf': ('joint-audit-01/C-finnagain', 0),
    'D': ('7g-01/D-relog', 4),
    'E': ('10r-01/E-relog', 4),
}
FIELDS = ('inventory', 'pets', 'quests', 'skills', 'skill_points', 'map')


class Mismatch(Exception):
    """Only constant field descriptions and seat aliases may appear in messages."""


def check(condition, field):
    if not condition:
        raise Mismatch(field)


def snapshot(relative):
    return json.loads((ROOT / f'multi-{relative}.json').read_text(encoding='utf8'))


def persistent(state):
    check(state['phase'] == 'online' and state['pending'] is None, 'phase/pending')
    world = state['world']
    check(world['pets_snapshot_complete'] is True, 'incomplete pets')
    result = {key: world[key] for key in FIELDS}
    result['player'] = dict(world['player'])
    result['player'].pop('entity_id')  # A fresh connection may change the local handle.
    return result


def compare(role, baseline, current):
    before, after = persistent(baseline), persistent(current)
    for field in before:
        check(after[field] == before[field], field)
    player = after['player']
    check(player['hp'] == player['max_hp'] and after['map'] == '057', 'HP/map')
    check(player['guild']['rank'] == ROLES[role][1], 'rank')
    social = current['social']
    check(social['epoch'] == current['epoch'], 'social epoch')
    check(social['trade'] == 'idle' and social['party_op'] is None, 'trade/party')
    for field in ('blocked', 'party_size', 'party_invite', 'offers', 'charter'):
        check(not social[field], field)
    known = role in ('A', 'B')
    check(social['friends_known'] is known, 'friend list availability')
    check(social['friends'] == (1 if known else None), 'friend count')
    return player['guild']['id']


def timeline(rows, seat, epochs):
    events = [row for row in rows if row['seat'] == seat]
    cycle = ['api/login', 'api/characters/select', 'api/logout']
    requests = cycle * len(epochs)
    if seat in 'ABC':
        requests.insert(2, 'api/guild/members')
    check([r['path'] for r in events if r['kind'] == 'request'] == requests, 'request order')
    # A page refresh may re-announce readiness within the same connected epoch.
    edges = [(r['epoch'], r['ready_edge']) for r in events if 'ready_edge' in r]
    expected = [(epoch, ready) for epoch in epochs for ready in (True, False)]
    check([edge for edge, _ in groupby(edges)] == expected, 'login boundaries')


def audit():
    members = set()
    for folder, seats in [('joint-audit-03', 'ABCD'), ('8t-01', 'E')]:
        with (ROOT / f'multi-{folder}/timeline.ndjson').open(encoding='utf8') as stream:
            rows = [json.loads(line) for line in stream]
        check({row['seat'] for row in rows} == set(seats), 'seat list')
        for seat in seats:
            roles = [seat, 'Cf'] if seat == 'C' else [seat]
            sessions = {}
            for role in roles:
                before = snapshot(ROLES[role][0])
                tags = ('finn', 'finnagain') if role == 'Cf' else ('start', 'relog')
                pair = [snapshot(f'{folder}/{seat}-{tag}') for tag in tags]
                epochs = [state['epoch'] for state in pair]
                check(before['epoch'] < epochs[0] < epochs[1], 'independent relog')
                for state in pair:
                    guild = compare(role, before, state)
                    if role in ('A', 'B', 'C'):
                        check(bool(guild), 'membership')
                        members.add(guild)
                sessions[role] = epochs
            order = [sessions[role][i] for i in (0, 1) for role in roles]
            check(order == sorted(set(order)), 'slot order')
            timeline(rows, seat, order)
            out = snapshot(f'{folder}/{seat}-out')
            check(out['phase'] == 'offline' and out['epoch'] > order[-1], 'logout')
            check(out['world']['player'] is None and out['pending'] is None, 'logout state')
            print(seat, 'matched', len(order), 'sessions, offline')
    check(len(members) == 1, 'guild identity')
    print('Five accounts, six characters, twelve entries. Saved snapshots only.')


if __name__ == '__main__':
    try:
        audit()
    except Mismatch as exc:
        sys.exit(f'Audit mismatch in {exc}')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        sys.exit('Missing or malformed private audit input')

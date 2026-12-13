"""Read one private ordinary-browser audit. Never infer earned play time from elapsed time."""
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
import math
from pathlib import Path
import re
import sys

SHANGHAI = timezone(timedelta(hours=8))
# Keep a closed list of route names. Never copy arbitrary paths, form fields,
# click coordinates, character names or private chat into the digest.
ROUTES = frozenset('''
move move-actor move-members teleporter attack stop pickup core/pickup resync
pets/summon pets/recall pets/revive/scroll pets/move skill/fireball skill/pet-positive
inventory/use-stat inventory/use-hp shop/open shop/close shop/buy shop/sell/open
shop/sell/one shop/sell/close npc/open npc/close npc/select quests/action fault
storage/open storage/quote storage/purchase storage/pet storage/item storage/detail storage/close
inventory/use-pet-stat inventory/use-return-scroll inventory/use-dye equipment/unequip equipment/equip
skill/self-effect skill/pet-target skills/allocate player/allocate pets/revive/open pets/revive/close
storage/gold inventory/transfer inventory/enchant
pets/synthesis/open pets/synthesis/close pets/synthesis/query pets/synthesis/execute
pets/equipment/equip pets/equipment/unequip pets/revive/all pets/revive/one
inventory/move inventory/synergy-upgrade skills/learn npc/starter-reward
characters/templates characters/create skill/owner-pet-positive skill/monster-stun
'''.split())


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def local(ms):
    return datetime.fromtimestamp(ms / 1000, SHANGHAI).isoformat(timespec='milliseconds')


def samples(rows):
    """Extrema of frame windows, not percentiles of pooled frames."""
    result = {}
    for name in ('p95', 'max', 'heap', 'dom', 'queue', 'updates', 'pickup', 'pets'):
        values = [round(row[name], 2) for row in rows if finite(row.get(name))]
        if values:
            result[name] = dict(first=values[0], last=values[-1], peak=max(values))
    return result


def world(row):
    return (row.get('ready') is True and row.get('visible') is True
            and row.get('stream') == 1 and type(row.get('epoch')) is int
            and row['epoch'] > 0 and type(row.get('entry')) is int
            and row['entry'] > 0 and isinstance(row.get('map'), str)
            and re.fullmatch('[0-9]{3}', row['map']) is not None)


def report(rows):
    # Refuse concatenated runs. Explicit logins are always separate, even within a lease.
    if [r['kind'] for r in rows if r['kind'] in ('lease', 'release')] != ['lease', 'release']:
        raise ValueError('expected one complete lease')
    windows = []
    current = None
    held = False
    previous = -1
    for row in rows:
        if not finite(row['mono']) or row['mono'] < previous:
            raise ValueError('invalid host clock order')
        previous = row['mono']
        kind = row['kind']
        if kind == 'lease':
            held = True
        elif kind == 'release':
            held = False
            current = None
        elif kind == 'request' and row.get('path') == 'login':
            if not held:
                raise ValueError('login outside lease')
            current = {'records': [], 'closed': False, 'reloads': 0, 'errors': 0, 'requests': Counter()}
            windows.append(current)
        elif current is not None:
            if kind == 'request' and row.get('path') in ('logout', 'characters/cancel'):
                current['closed'] = True
                current = None
            elif kind == 'request' and row.get('path') != 'characters/select':
                path = row.get('path')
                current['requests'][path if path in ROUTES else 'other'] += 1
            elif kind == 'performance':
                current['records'].append(row)
            elif kind == 'reload':
                current['reloads'] += 1
            elif kind == 'error':
                current['errors'] += 1
    return [summarize(**window) for window in windows]


def transitions(events):
    # Separate browser phase observations from network timings. A new
    # navigation, losing visibility, or recovery breaks the measurement.
    last = pending = None
    output = []
    for event in events:
        phase = event.get('phase')
        nav = event['navigation']
        if (event.get('visible') is not True or event.get('event') == 'pagehide'
                or phase in ('reconnecting', 'failed', 'offline', 'login', 'selecting')
                or last and last['navigation'] != nav):
            pending = last = None
        if phase == 'transitioning' and last and not pending:
            pending = dict(start=local(event['stamp']), source=last['map'],
                           destination=None, ready_frame_ms=None)
            since = event['stamp']
            output.append(pending)
        # The transport's online notification may follow the scene's ready
        # event within one frame. Neither label replaces the live.ready gate.
        if not world(event) or event.get('event') != 'state' or phase not in ('ready', 'online'):
            continue
        if pending:
            if (event['entry'] != last['entry'] and event['map'] != last['map']
                    and event.get('collision') == 'active'):
                pending.update(destination=event['map'], ready_frame_ms=round(event['stamp'] - since, 2))
            pending = None
        last = event
    return output


def summarize(records, closed, reloads, errors, requests):
    result = dict(exit_requested=closed, reloads=reloads, errors=errors, inputs=0, span_s=0,
                  page_requests=dict(requests))
    if any(not finite(row.get('stamp')) or not finite(row.get('navigation')) for row in records):
        return dict(result, review='incomplete browser clock or legacy recording')
    events = sorted(records, key=lambda row: row['stamp'])
    result['transitions'] = transitions(events)
    actions = [r for r in events if world(r) and r.get('input') in ('pointerdown', 'keydown')
               and r.get('id') not in ('character-login', 'live-connect', 'live-disconnect', 'live-fault')]
    if not actions:
        return dict(result, review='no eligible input')
    start, end = actions[0]['stamp'], actions[-1]['stamp']
    within = [r for r in events if start <= r['stamp'] <= end]
    snapshots = [r for r in within if type(r.get('seq')) is int]
    # 60 seconds flags a gap for human review. Never stitch over gaps or certify activity.
    gaps = [dict(start=local(a['stamp']), seconds=round((b['stamp'] - a['stamp'])/1000, 3))
            for a, b in zip(actions, actions[1:]) if b['stamp'] - a['stamp'] >= 60000]
    changes = []
    last = None
    for r in within:
        state = (r['navigation'], r.get('epoch'), r.get('entry'), r.get('stream'),
                 r.get('ready') is True, r.get('visible') is True, world(r))
        if state != last:
            changes.append(dict(time=local(r['stamp']), navigation_changed=bool(last and state[0] != last[0]),
                                epoch=state[1] if type(state[1]) is int else None,
                                entry=state[2] if type(state[2]) is int else None,
                                stream=state[3] if type(state[3]) is int else None,
                                ready=state[4], visible=state[5], map=r['map'] if state[6] else None))
            last = state
    # Follow the conservative T1801 review convention. Do not credit an
    # overlap between a long input gap and a non-playable loading interval.
    # This is a deduction ledger only. Activity still needs manual review.
    wait_ms = sum((datetime.fromisoformat(b['time']) - datetime.fromisoformat(a['time']))
                  // timedelta(milliseconds=1)
                  for a, b in zip(changes, changes[1:]) if a['map'] is None)
    result['deductions'] = dict(input_gap_s=round(sum(g['seconds'] for g in gaps), 3),
                                unavailable_s=wait_ms / 1000)
    segments = []
    for i in range(int((end - start)//300000) + 1):
        left = start + i * 300000
        inputs = [r for r in actions if left <= r['stamp'] < left + 300000]
        frames = [r for r in snapshots if left <= r['stamp'] < left + 300000]
        segments.append(dict(start=local(left), maps=dict(Counter(r['map'] for r in inputs)),
                             inputs=len(inputs), samples=len(frames), metrics=samples(frames),
                             combat_samples=sum(r.get('combat') is True for r in frames),
                             uncertain_samples=sum(r.get('uncertain') is True for r in frames)))
    result.update(first=local(start), last=local(end), span_s=round((end-start)/1000, 3),
                  inputs=len(actions), gaps=gaps, segments=segments, changes=changes,
                  review='inspect gaps, state changes, gameplay and server evidence separately')
    return result


if __name__ == '__main__':
    raw = Path(sys.argv[1]).read_bytes()
    windows = report([json.loads(line) for line in raw.splitlines()])
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), windows=windows), indent=2))

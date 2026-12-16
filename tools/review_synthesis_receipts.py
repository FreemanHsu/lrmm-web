"""Check three retained test-seat timelines locally. No game, runtime writes or raw output."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from pet_synthesis_execution import parse_synthesis_execution_result
from pet_synthesis_technique import validate_synthesis_technique_growth
from pet_summon_session import strict_equal
from storage_pet import decode_storage_pet, matches_transfer_record


# Fixed evidence only. A future attempt is never counted against these expectations.
# (epoch, reload), ordered (slot, species, level), fee, second technique, product
SAMPLES = (
    ((63, 65), ((0, 29, 20), (2, 208, 16)), 3600, 0, None),
    ((217, 219), ((15, 208, 16), (11, 249, 15)), 3100, 1, None),
    ((308, 310), ((12, 194, 15), (3, 258, 15)), 3000, 2, (3, 263, 18)),
)
KINDS = {'snapshot', 'owner_pets', 'pet_synthesis_operation', 'pet_synthesis_result',
         'pet_synthesis_service', 'gold', 'synthesis_techniques'}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def retained(path):
    epochs = {n: [] for pair, *_ in SAMPLES for n in pair}
    header = re.compile(rb'"epoch":\s*([0-9]+)[,}]')
    with path.open('rb') as stream:
        for line in stream:
            match = header.search(line, 0, 160)
            if not match or int(match[1]) not in epochs:
                continue
            row = json.loads(line)
            if row['type'] in KINDS and row['epoch'] in epochs:
                epochs[row['epoch']].append(row)
    return epochs


def pet_key(slot):
    return f'1:{slot}'


def identity(pet):
    return pet['slot'], pet['resource'], pet['level']


def verify_product(first, restored, product):
    # Only for this known independent reentry. Never weaken source identity.
    for row in first, restored:
        decoded = decode_storage_pet(row['record_hex'], expected_storage=1, expected_slot=product[0])
        check(identity(decoded) == identity(row) == product and decoded['raw_hash'] == row['raw_hash'],
              'product identity')
    before, after = first['record_hex'], restored['record_hex']
    changed = [i for i, (a, b) in enumerate(zip(bytes.fromhex(before), bytes.fromhex(after))) if a != b]
    check(matches_transfer_record(before, after) and changed == [96, 97, 98], 'relogin raw delta')
    def projection(row):
        return {k: v for k, v in row.items() if k not in ('generation', 'origin', 'record_hex', 'raw_hash')}
    check(strict_equal(projection(first), projection(restored)), 'relogin projection')


def verify(rows, reload, sources, fee, skill, product):
    for group in rows, reload:
        check(group and all(a['id'] < b['id'] for a, b in zip(group, group[1:])), 'sequence')
    indices = [i for i, event in enumerate(rows) if event['type'] == 'pet_synthesis_operation']
    check(len(indices) == 2, 'attempt count')
    start, end = indices
    before = {event['type']: event for event in rows[:start]}
    quote = before['pet_synthesis_service']['state']['candidate']
    pending, final = [rows[i]['operation'] for i in indices]
    check(pending['status'] == 'pending' and final['status'] == 'confirmed'
          and pending['epoch'] == final['epoch'] == rows[start]['epoch'], 'status')
    for key, value in pending.items():
        if key not in ('status', 'technique_growth_verified'):
            check(strict_equal(value, final[key]), 'attempt identity')
    check(quote['affordable'] is True and quote['fee'] == pending['fee'] == fee
          and quote['gold'] == pending['gold_before'] == before['gold']['gold'], 'quote')
    pets = before['owner_pets']['pets'].copy()
    for role, source in zip(('main', 'sub'), sources):
        pet = pets[pet_key(source[0])]
        check(identity(pet) == source and all(quote[role + '_' + field]
              == pending[role + '_' + field] == pet[field] for field in ('slot', 'generation')), 'source')
    evidence = final['evidence']
    expected = [dict(kind='removed', slot=s[0]) for s in sources]
    check(evidence['source_effects'] == expected and evidence['gold_observed'] is True
          and evidence['status'] == 'confirmed', 'effects')
    events = [r for r in rows[start+1:] if r['type'] != 'pet_synthesis_service']
    updates = 3 if product else 2
    check([r['type'] for r in events[:updates+4]] == ['owner_pets']*updates +
          ['gold', 'pet_synthesis_operation', 'synthesis_techniques', 'pet_synthesis_result']
          and events[updates+1] is rows[end], 'settlement order')
    check(sum(r['type'] == 'pet_synthesis_result' for r in rows) == 1, 'result count')
    for event, source in zip(events, sources):
        del pets[pet_key(source[0])]
        check(event['opcode'] == 0x91 and strict_equal(event['pets'], pets), 'removal')
    if product:
        key = pet_key(product[0])
        check(events[2]['opcode'] == 0x67 and key not in pets, 'new slot')
        pets[key] = events[2]['pets'][key]
        check(identity(pets[key]) == identity(evidence['new_pet']['projection']['view']) == product
              and strict_equal(events[2]['pets'], pets), 'product')
    else:
        check(evidence['new_pet'] is None, 'unexpected product')
    gold, _, growth, result = events[updates:updates+4]
    check(gold['gold'] == pending['gold_before'] - fee, 'debit')
    wire = bytes.fromhex(result['body_hex'])
    parsed = parse_synthesis_execution_result(wire)
    check(strict_equal(parsed, evidence['result']) and parsed['outcome'] ==
          ('success' if product else 'random_failure') and final['outcome'] ==
          ('success' if product else 'failure'), 'result')
    initial = before['synthesis_techniques']
    check(initial['complete'] is True and initial['values'][1] == skill and
          strict_equal(initial['values'], pending['synthesis_techniques_before']), 'technique before')
    after = validate_synthesis_technique_growth(initial['values'], wire, expected_skill=2)
    check(final['technique_growth_verified'] is True and growth['complete'] is True and
          strict_equal(after, growth['values']) and strict_equal(after, final['synthesis_techniques_after']),
          'technique after')
    # Check the next independent entry before any subsequent gameplay.
    stop = next(i for i, r in enumerate(reload) if r['type'] == 'snapshot')
    login = {r['type']: r for r in reload[:stop+1]}
    original, current = before['snapshot']['state'], login['snapshot']['state']
    for entry in original, current:
        check(entry['phase'] == 'online' and entry['world']['pets_snapshot_complete'] is True
              and entry['world']['synthesis_techniques_complete'] is True, 'entry completeness')
    world = current['world']
    check(rows[start]['epoch'] < reload[stop]['epoch'] and all(
        world['player'][k] == original['world']['player'][k] for k in ('name', 'type')), 'owner')
    check(login['gold']['gold'] == gold['gold'] == world['player']['gold']
          and login['synthesis_techniques']['complete'] is True
          and strict_equal(login['synthesis_techniques']['values'], after)
          and strict_equal(world['synthesis_techniques'], after), 'relogin balance/technique')
    restored = world['pets']
    check(strict_equal(restored, login['owner_pets']['pets']), 'initial pets')
    for slot, *_ in sources:
        key = pet_key(slot)
        if product and slot == product[0]:
            verify_product(pets[key], restored[key], product)
        else:
            check(key not in restored, 'relogin source')


def main(path):
    epochs = retained(path)
    for (a, b), *expected in SAMPLES:
        verify(epochs[a], epochs[b], *expected)
        print(f'{a}/{b} ordered sources, debit, A3, techniques and relogin OK')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Supply the private historical standalone event file.')
    try:
        main(Path(sys.argv[1]))
    except (OSError, KeyError, TypeError, ValueError, IndexError, StopIteration, OverflowError):
        sys.exit('Incomplete or inconsistent local evidence. No recovery or retry attempted.')

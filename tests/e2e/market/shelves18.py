"""Frozen S4 checks. Run this module with a phase 18 v010.json for offline audit."""
import json
from pathlib import Path
import sys

# Preserve both prices of 8344, and the historic weapon order of each tier.
COMMON = (
    (8344, 20), (8345, 20), (431, 30), (8344, 25), (434, 60), (1330, 100), (4338, 45), (4339, 45),
) + tuple((kind, price) for price, kinds in (
    (1250, (262, 242, 8368, 8369, 8371, 8370)),
    (2000, (264, 244, 8390, 8391, 8393, 8392)),
    (3250, (266, 246, 8412, 8413, 8415, 8414)),
    (5000, (268, 248, 198, 208, 228, 218)),
    (7250, (6179, 6180, 6185, 6186, 6187, 6188)),
    (10000, (6245, 6246, 6251, 6252, 6253, 6254)),
    (13250, (6267, 6268, 6273, 6274, 6275, 6276)),
    (17000, (6278, 6279, 6284, 6285, 6286, 6287)),
    (21250, (6300, 6301, 6306, 6307, 6308, 6309)),
) for kind in kinds)

MEDICINE = (
    (4366, 7), (4367, 15), (4374, 10), (4375, 25), (4368, 35),
    (4370, 300), (8617, 300), (8618, 450), (8620, 650), (4376, 50),
    (4379, 400), (4381, 650), (3704, 5000), (3705, 5000),
)
DYE = ((806, 100), (807, 100), (808, 100))
REGIONAL = {'057': MEDICINE + DYE, '059': MEDICINE[:4], '060': MEDICINE[:4],
            '063': MEDICINE[:4], '111': DYE}


def lines(rows, first=0):
    return [dict(slot=i, kind=kind, price=str(price)) for i, (kind, price) in enumerate(rows, first)]


def publication(path):
    market = json.loads(Path(path).read_text())['catalog']['market']
    assert len(COMMON) == 62 and market['shelves'] == lines(COMMON)
    assert set(market['regional']) == set(REGIONAL)
    for zone, extra in REGIONAL.items():
        assert market['regional'][zone] == lines(extra, 62), zone
    return {zone: len(extra) for zone, extra in REGIONAL.items()}


def counter(zone, offer, controls):
    assert offer['map'] == zone and offer['near'] and offer['quote']
    expected = lines(COMMON + REGIONAL[zone])
    assert offer['lines'] == expected
    assert controls == [dict(row, maximum=1 if row['kind'] in (806, 807, 808) else 999)
                        for row in expected]


def inventory(world):
    g = world['game']
    return [{k: v for k, v in x.items() if k != 'name'} for x in g['bag']], g['economy']['vault']


def unchanged(before, after, request, receipt):
    g, h = before['game'], after['game']
    assert request['request_id'] == receipt['request_id']
    assert request['quote'] and request['contact_revision'] > 0
    assert request['asset_version'] == g['version'] == h['version'] - 1 == receipt['version'] - 1
    for key in ('gear', 'bound_bank', 'bank', 'medicine_ready'):
        assert g['economy'][key] == h['economy'][key], key
    for key in ('auto', 'grants'):
        assert g[key] == h[key], key


def added(prior, actual, kind, amount, bound, *, whole_id=None):
    """Predict one small transfer with at most one available merge target."""
    expected = [dict(v) for v in prior]
    same = [v for v in expected if v['kind'] == kind and bool(v.get('bound')) == bound]
    assert len(same) <= 1
    if same:
        same[0]['qty'] += amount
        assert same[0]['qty'] <= 999
    else:
        slot = min(set(range(80)) - {v['slot'] for v in prior})
        uid = actual[-1]['id']
        assert uid and all(v['id'] != uid for v in prior)
        if whole_id is not None:
            assert uid == whole_id
        item = dict(id=uid, kind=kind, qty=amount, slot=slot)
        if bound:
            item['bound'] = True
        expected.append(item)
    assert actual == expected


def purchase(before, after, request, receipt):
    unchanged(before, after, request, receipt)
    assert receipt['replayed'] and request['action'] == 'buy' and request['npc'] == '57'
    assert request['price'] == '125' and request['lines'] == [
        dict(slot=0, qty=2, price='20'), dict(slot=1, qty=3, price='20'), dict(slot=3, qty=1, price='25')]
    prior, vault = inventory(before)
    current, stored = inventory(after)
    assert vault == stored
    balance = int(before['player']['gold'])
    bound = before['game']['economy']['bound_gold']
    binding = balance - bound < 125
    assert int(after['player']['gold']) == balance - 125
    assert after['game']['economy']['bound_gold'] == (max(0, bound - 125) if binding else bound)
    # The S4 starter has exactly one bound stack of each legacy potion. A
    # free purchase creates two distinct stacks in the first two open slots.
    for kind in (8344, 8345):
        base = [v for v in prior if v['kind'] == kind]
        assert len(base) == 1 and base[0].get('bound') and base[0]['qty'] in (9, 10)
    if binding:
        expected = [dict(v, qty=v['qty'] + 3) if v['kind'] in (8344, 8345) else v for v in prior]
        assert current == expected
    else:
        added(prior, current[:-1], 8344, 3, False)
        added(current[:-1], current, 8345, 3, False)
    return binding


def storage(before, after, request, receipt, *, withdraw):
    unchanged(before, after, request, receipt)
    assert before['player']['gold'] == after['player']['gold']
    assert before['game']['economy']['bound_gold'] == after['game']['economy']['bound_gold']
    assert request['npc'] == '84' and request['action'] == ('withdraw' if withdraw else 'deposit')
    amount = 1 if withdraw else 3
    assert request['amount'] == amount
    source, destination = inventory(before)
    remaining, actual = inventory(after)
    if withdraw:
        source, destination, remaining, actual = destination, source, actual, remaining
    # The control selects the first available stack in visible slot order.
    x = min((v for v in source if v['kind'] == 8344 and v['qty'] >= amount), key=lambda v: v['slot'])
    assert x['id'] == request['target']
    expected = [v for v in source if v != x or v['qty'] > amount]
    assert remaining == [dict(v, qty=v['qty'] - amount) if v == x else v for v in expected]
    added(destination, actual, 8344, amount, bool(x.get('bound')),
          whole_id=x['id'] if x['qty'] == amount else None)
    ids = [v['id'] for v in remaining + actual]
    assert len(ids) == len(set(ids))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Supply the phase 18 server/content/v010.json path.')
    print(publication(sys.argv[1]))
